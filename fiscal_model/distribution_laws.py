"""
Which two laws a household-level "Who pays" table compares.

A distribution table is a difference between two tax bills: the one under the
law the score starts from, and the one under the proposal. Both are bills of
one year, in that year's dollars. Most proposals start from today's law of the
year, which the household calculator has as its default
(:func:`fiscal_model.microsim.year_law.calculator_in`). Two archived ones start from
the law that applied before 2018: the child-credit extension from its smaller
credit, and the rates-only extension from its brackets.
:func:`policy_to_microsim_law` names both sides.

:func:`fiscal_model.distribution_effects.policy_to_microsim_reforms` states one
side only and returns ``{}`` when the starting law is not today's. See
``planning/lanes/REVIEW_who_pays_tables.md`` and ``REVIEW_who_pays_year.md`` beside it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from .climate import ClimateEnergyPolicy
from .edition import current_edition
from .keep_your_pay import KeepYourPayPolicy
from .pay_by_income import rates_changed
from .payroll import PayrollTaxPolicy
from .policies import CapitalGainsPolicy, IncomeSurtaxPolicy, TaxPolicy
from .tax_exemption import IncomeTaxLimitPolicy

#: The CBO edition whose current law still let the 2017 rates expire, and the
#: first year they would have been gone.
_EXPIRED_RATES_VINTAGE = "cbo_feb_2024"
_EXPIRED_RATES_YEAR = 2026


@dataclass(frozen=True)
class MicrosimLaw:
    """The starting law and the proposal, as household-calculator settings.

    An empty dict means today's law of the year. ``note`` says in one
    sentence what is being compared, where a reader would otherwise guess wrong.
    """

    baseline: dict[str, Any] = field(default_factory=dict)
    reform: dict[str, Any] = field(default_factory=dict)
    note: str = ""


def _income_growth(year: int) -> float:
    """CBO's income per return in ``year`` over that of the household file's year."""
    from .cbo_income_detail import income_per_return_growth
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR

    return income_per_return_growth(current_edition(), FILE_YEAR, year)


def _salt_cap(path: Any, year: int) -> Any:
    """The limit on state and local taxes on ``path`` in ``year``, or ``None`` for no limit."""
    from .tax_expenditures_core import salt_cap_in_year

    return salt_cap_in_year(path, year)


def _salt_cap_words(cap: Any, year: int) -> str:
    if cap is None:
        return "no cap"
    words = f"a {year} cap of ${cap.limitation_amount:,.0f}"
    if cap.threshold_amount is None:
        return words
    return f"{words} that shrinks to ${cap.floor:,.0f} at high incomes"


def _starting_cap(path: Any, year: int) -> dict[str, Any]:
    """The setting for a proposal that starts from the cap on ``path``; none for today's."""
    from .tax_expenditures_core import SaltCapBaseline

    cap = _salt_cap(path, year)
    return {} if cap == _salt_cap(SaltCapBaseline.CURRENT_LAW, year) else {"salt_cap": cap}


def _salt_law(policy: Any, year: int) -> MicrosimLaw | None:
    if policy.action not in ("expand", "eliminate"):
        return None
    if policy.action == "eliminate":
        cap: Any = 0.0
        words = "no deduction at all"
    else:
        cap = None if policy.salt_reform_path is None else _salt_cap(policy.salt_reform_path, year)
        words = _salt_cap_words(cap, year)
    start = _salt_cap_words(_salt_cap(policy.salt_baseline, year), year)
    return MicrosimLaw(
        baseline=_starting_cap(policy.salt_baseline, year),
        reform={"salt_cap": cap},
        note=f"This compares {words} with {start}.",
    )


def _mortgage_law(policy: Any, year: int) -> MicrosimLaw:
    """An end to the deduction for mortgage interest, under one cap on state and local taxes."""
    law = _starting_cap(policy.salt_baseline, year)
    return MicrosimLaw(
        baseline=law,
        reform={**law, "mortgage_interest_limit": 0.0},
        note=(
            "This compares no deduction for mortgage interest with today's. Both sides have "
            f"the {year} cap on state and local taxes."
        ),
    )


def _gift_limit_law(policy: Any, year: int) -> MicrosimLaw:
    """A limit on what a deducted dollar of gifts may save, under one cap on state taxes."""
    law, most = _starting_cap(policy.salt_baseline, year), policy.most_a_gift_may_save()
    return MicrosimLaw(
        baseline=law,
        reform={**law, "charitable_value_cap": float(most)},
        note=(
            "A family that itemizes pays what each deducted dollar of its gifts saves today above "
            f"{most * 100:.0f} cents. Both sides have the {year} cap on state and local taxes."
        ),
    )


def _schedule(edition: str, year: int, raised: float = 1.0) -> dict[str, list[float]]:
    """The rates and brackets of ``year`` in one CBO edition, its floors times ``raised``."""
    from . import cbo_tax_parameters as cbo

    indices = range(1, cbo.BRACKET_COUNT + 1)

    def floors(status: str) -> list[float]:
        return [cbo.bracket_floor(edition, i, status, year) * raised for i in indices]

    return {
        "single": floors("single"),
        "married": floors("joint"),
        "head": floors("head_of_household"),
        "rates": [cbo.ordinary_rate(edition, i, year) for i in indices],
    }


@lru_cache(maxsize=8)
def expired_rate_schedule(year: int) -> dict[str, list[float]]:
    """The pre-2018 rates and brackets, as they would have stood in ``year``.

    CBO's February 2024 edition prints the schedule that would have returned in
    2026 (10, 15, 25, 28, 33, 35 and 39.6 percent) and what it would have been later.
    For an earlier year the bracket floors of 2026 are brought back with the same
    edition's chained CPI, the index the statute uses.
    """
    from . import cbo_tax_parameters as cbo

    printed = max(year, _EXPIRED_RATES_YEAR)
    prices = cbo.price_factor(_EXPIRED_RATES_VINTAGE, printed, year)
    return _schedule(_EXPIRED_RATES_VINTAGE, printed, prices)


def extends_only_the_rates(policy: Any) -> bool:
    """True for a 2017-law extension that keeps the rate cuts and nothing else."""
    from .tcja import TCJAExtensionPolicy

    return isinstance(policy, TCJAExtensionPolicy) and [
        part.key for part in policy.extended_parts()
    ] == ["rate_cuts"]


def scored_by_family(policy: Any) -> bool:
    """Whether the score adds up families, so that its own results are the split."""
    from .credits import TaxCreditPolicy
    from .temporary_deductions import TemporaryDeductionPolicy

    if isinstance(policy, (KeepYourPayPolicy, TemporaryDeductionPolicy)):
        return True
    return isinstance(policy, TaxCreditPolicy) and policy.scores_by_year()


def _credit_law(policy: Any, year: int) -> MicrosimLaw | None:
    if scored_by_family(policy):
        today, proposal = policy.laws_in(year)
        if "ctc_amount" in today:
            credit = f"child credit, which is ${today['ctc_amount']:,.0f} a child"
        else:
            credit = (
                "credit for workers without children, which is at most "
                f"${today['eitc_childless_max_credit']:,.0f}"
            )
        return MicrosimLaw(
            baseline=today,
            reform=proposal,
            note=f"This compares the proposal with today's {credit} in {year}.",
        )
    schedules = policy.credit_schedules()
    if schedules is None:
        return None
    from .credits_microdata import (
        current_law_ctc_schedule,
        current_law_eitc_schedule,
        no_rebate_schedule,
    )
    from .microsim.work_numbers import RULES

    baseline_for_year, reform = schedules
    baseline = baseline_for_year(getattr(policy, "start_year", 2025)).params
    current_law = {
        **current_law_ctc_schedule().params,
        **current_law_eitc_schedule().params,
        **no_rebate_schedule().params,
    }
    if all(current_law.get(key) == value for key, value in baseline.items()):
        # The calculator starts from today's rules on Social Security numbers, on both sides.
        return MicrosimLaw(reform={k: v for k, v in reform.params.items() if k not in RULES})
    note = ""
    if "ctc_amount" in baseline and "ctc_amount" in reform.params:
        note = (
            f"This compares the credit with the ${baseline['ctc_amount']:,.0f} per child "
            "that applied before the 2017 tax law, which is what the score starts from."
        )
    return MicrosimLaw(baseline=dict(baseline), reform=dict(reform.params), note=note)


def _in_dollars_of(year: int, threshold: float) -> float:
    """A threshold typed in the dollars of 2023, which rises with incomes as in its score."""
    return max(0.0, threshold) * _income_growth(year)


def _rate_change_law(policy: TaxPolicy, year: int) -> MicrosimLaw | None:
    """A plain income-tax rate change, on the income its own score uses."""
    from .distribution_effects import policy_to_microsim_reforms

    reform = policy_to_microsim_reforms(policy)
    if "income_rate_change" not in reform:
        return MicrosimLaw(reform=reform) if reform else None
    typed, words = reform["income_rate_change_threshold"], []
    if typed > 0 and not policy.reindexes_threshold():
        threshold = _in_dollars_of(year, typed)
        reform["income_rate_change_threshold"] = threshold
        if round(threshold, -3) != round(typed, -3):
            words.append(
                f"The threshold rises with incomes, as in the score, and is about "
                f"${round(threshold, -3):,.0f} in {year}."
            )
    if not policy.ordinary_income_base:
        reform["income_rate_change_base"] = "agi" if policy.income_measure == "agi" else "taxable"
        words.append(_ON_GAINS_TOO)
    return MicrosimLaw(reform=reform, note=" ".join(words))


_ON_GAINS_TOO = "The added rate also applies to capital gains and dividends above the threshold."


def _surtax_law(policy: IncomeSurtaxPolicy, year: int) -> MicrosimLaw:
    """A surtax with its thresholds of ``year``."""
    return MicrosimLaw(
        reform={
            "income_surtax_steps": tuple(
                (points, floors["joint"], floors["single"])
                for floors, points in policy.steps_in_year(year)
            )
        },
        note=_ON_GAINS_TOO,
    )


def _tax_limit_law(policy: IncomeTaxLimitPolicy, year: int) -> MicrosimLaw:
    """A limit on the income tax, beside today's law of ``year``."""
    from .microsim.engine import IncomeTaxLimit
    from .salt_itemizers import STATUSES

    exemptions = dict(zip(STATUSES, policy.limit.exemptions(year), strict=True))
    return MicrosimLaw(
        reform={
            "income_tax_limit": IncomeTaxLimit(
                rate=policy.limit.rate,
                reach=policy.limit.reach,
                joint=exemptions["joint"],
                head_of_household=exemptions["head_of_household"],
                other=exemptions["single"],
            ),
        },
    )


def _keep_your_pay_law(year: int) -> MicrosimLaw:
    """The Keep Your Pay Act beside today's law of ``year``."""
    from . import keep_your_pay as bill
    from .salt_itemizers import STATUSES

    edition = current_edition()
    childless_today, childless = bill.childless_credit().laws_in(year)
    larger = dict(
        zip(STATUSES, bill.DEDUCTION_AND_RATES.deductions(year, edition), strict=True)
    )
    return MicrosimLaw(
        baseline=childless_today,
        reform={
            **childless,
            "ordinary_schedule": {
                **_schedule(edition, year),
                "rates": list(bill.DEDUCTION_AND_RATES.rates or ()),
            },
            "std_deductions": tuple(
                float(larger[status]) for status in ("single", "joint", "head_of_household")
            ),
            "ctc_fully_refundable": True,
            "monthly_child_credit": bill.CHILD_CREDIT.terms.in_year(year),
        },
    )


def policy_to_microsim_law(policy: Any, year: int | None = None) -> MicrosimLaw | None:
    """The two laws to run for ``policy`` in ``year``, or ``None`` if it has no mapping.

    ``None`` sends the policy to the bracket method. A policy that starts from today's
    law gets an empty ``baseline``. Every amount is in the dollars of ``year``, which is
    the first one that the proposal changes unless the caller names another.
    """
    from .credits import TaxCreditPolicy
    from .tax_expenditures_core import TaxExpenditurePolicy, TaxExpenditureType

    if year is None:
        year = first_year_in_force(policy)
    if isinstance(policy, CapitalGainsPolicy):
        change = float(policy.rate_change or 0.0)
        if not change:
            return None
        return MicrosimLaw(
            reform={
                "capital_gains_rate_change": change,
                "capital_gains_rate_change_threshold": _in_dollars_of(
                    year, float(policy.affected_income_threshold or 0.0)
                ),
            }
        )
    if isinstance(policy, IncomeSurtaxPolicy):
        return _surtax_law(policy, year)
    if isinstance(policy, IncomeTaxLimitPolicy):
        return _tax_limit_law(policy, year)
    if isinstance(policy, KeepYourPayPolicy):
        return _keep_your_pay_law(year)
    if type(policy) is TaxPolicy:
        return _rate_change_law(policy, year)
    if isinstance(policy, TaxCreditPolicy):
        return _credit_law(policy, year)
    if isinstance(policy, TaxExpenditurePolicy):
        if policy.expenditure_type is TaxExpenditureType.SALT:
            law = _salt_law(policy, year)
            if law is not None:
                return law
        elif policy.takes_away_mortgage_interest() and policy.action == "eliminate":
            return _mortgage_law(policy, year)
        elif policy.limits_worth_of_gifts():
            return _gift_limit_law(policy, year)
    if extends_only_the_rates(policy):
        return MicrosimLaw(
            baseline={"ordinary_schedule": expired_rate_schedule(year)},
            note=(
                "This compares today's rates and brackets with the pre-2018 ones. Deductions "
                "and credits are today's on both sides."
            ),
        )
    from .distribution_effects import policy_to_microsim_reforms

    reform = policy_to_microsim_reforms(policy, year)
    return MicrosimLaw(reform=reform) if reform else None


def first_year_in_force(policy: Any) -> int:
    """The first year the proposal changes a tax bill, ``start_year`` for most.

    A proposal to keep a provision after it expires changes nothing until then:
    the raised SALT cap runs through 2029 and the four temporary deductions
    through 2028 whatever year the scoring window opens. A surtax may name a
    first tax year after the first one scored, and a payroll tax rate may rise in
    steps that begin later. Clean-energy credits may end in a later year.
    """
    start = int(getattr(policy, "start_year", 2025) or 2025)
    if isinstance(policy, ClimateEnergyPolicy):
        return policy.ended_from or start
    if isinstance(policy, IncomeSurtaxPolicy):
        return policy.first_taxed_year()
    if isinstance(policy, PayrollTaxPolicy):
        scored = range(start, start + int(policy.duration_years))
        return next((year for year in scored if rates_changed(policy, year)), start)
    reform_path = getattr(policy, "salt_reform_path", None)
    if reform_path is not None:
        for year in range(start, start + int(getattr(policy, "duration_years", 10) or 10)):
            if _salt_cap(policy.salt_baseline, year) != _salt_cap(reform_path, year):
                return year
    from .temporary_deductions import TemporaryDeductionPolicy

    if isinstance(policy, TemporaryDeductionPolicy):
        return policy.first_tax_year()
    return start


__all__ = [
    "MicrosimLaw",
    "expired_rate_schedule",
    "extends_only_the_rates",
    "first_year_in_force",
    "policy_to_microsim_law",
    "scored_by_family",
]
