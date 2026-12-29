"""
Which two laws a household-level "Who pays" table compares.

A distribution table is a difference between two tax bills: the one under the
law the score starts from, and the one under the proposal. The household
calculator's own defaults are 2025 rules with the old $10,000 SALT cap, which
is the right starting law for most proposals and the wrong one for a few. The
SALT presets start from the raised cap now in law, the 2021 child credit from
today's, the child-credit extension from the smaller credit that applied before
the 2017 tax law, and the rates-only extension from the pre-2018 brackets.
:func:`policy_to_microsim_law` names both sides.

:func:`fiscal_model.distribution_effects.policy_to_microsim_reforms` states one
side only and returns ``{}`` when the starting law is not the default. Build's
overlap measurement still reads it, because it stacks several proposals on one
starting law. See ``planning/lanes/REVIEW_who_pays_tables.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from .keep_your_pay import KeepYourPayPolicy
from .pay_by_income import rates_changed
from .payroll import PayrollTaxPolicy
from .policies import CapitalGainsPolicy, IncomeSurtaxPolicy, TaxPolicy
from .tax_exemption import IncomeTaxLimitPolicy

#: The CBO edition whose current law still let the 2017 rates expire, and the
#: first year they would have been gone.
_EXPIRED_RATES_VINTAGE = "cbo_feb_2024"
_EXPIRED_RATES_YEAR = 2026
#: The year of the household calculator's own dollar amounts.
_CALCULATOR_LAW_YEAR = 2025


@dataclass(frozen=True)
class MicrosimLaw:
    """The starting law and the proposal, as household-calculator settings.

    An empty dict means the calculator's defaults. ``note`` says in one
    sentence what is being compared, where a reader would otherwise guess wrong.
    """

    baseline: dict[str, Any] = field(default_factory=dict)
    reform: dict[str, Any] = field(default_factory=dict)
    note: str = ""


def _salt_cap(path: Any, year: int) -> Any:
    """The SALT limit on ``path`` in ``year``: dollars, a schedule, or no limit."""
    from .tax_expenditures_core import (
        SALT_CAP_FLOOR,
        SaltCapBaseline,
        raised_cap_schedule,
        salt_cap_schedule,
    )

    if path is SaltCapBaseline.LAPSED_CAP and year > 2025:
        return None
    if path is SaltCapBaseline.RAISED_CAP_PERMANENT:
        schedule = raised_cap_schedule(year)
    elif path is SaltCapBaseline.CURRENT_LAW:
        schedule = salt_cap_schedule(year)
    elif path is SaltCapBaseline.NO_DEDUCTION:
        return 0.0
    else:
        return SALT_CAP_FLOOR
    return SALT_CAP_FLOOR if schedule.threshold_amount is None else schedule


def _salt_cap_words(cap: Any, year: int) -> str:
    if cap is None:
        return "no cap"
    if hasattr(cap, "caps_at"):
        return (
            f"a {year} cap of ${cap.limitation_amount:,.0f} that shrinks to $10,000 at "
            "high incomes"
        )
    return f"a {year} cap of ${cap:,.0f}"


def _salt_law(policy: Any, year: int) -> MicrosimLaw | None:
    if policy.action not in ("expand", "eliminate"):
        return None
    start = _salt_cap(policy.salt_baseline, year)
    if policy.action == "eliminate":
        cap: Any = 0.0
        words = "no deduction at all"
    else:
        cap = None if policy.salt_reform_path is None else _salt_cap(policy.salt_reform_path, year)
        words = _salt_cap_words(cap, year)
    from .tax_expenditures_core import SALT_CAP_FLOOR

    return MicrosimLaw(
        baseline={} if start == SALT_CAP_FLOOR else {"salt_cap": start},
        reform={"salt_cap": cap},
        note=f"This compares {words} with {_salt_cap_words(start, year)}.",
    )


def _mortgage_law(policy: Any, year: int) -> MicrosimLaw:
    """An end to the deduction for mortgage interest, under one cap on state and local taxes."""
    from .tax_expenditures_core import SALT_CAP_FLOOR

    cap = _salt_cap(policy.salt_baseline, year)
    law = {} if cap == SALT_CAP_FLOOR else {"salt_cap": cap}
    return MicrosimLaw(
        baseline=law,
        reform={**law, "mortgage_interest_limit": 0.0},
        note=(
            "This compares no deduction for mortgage interest with today's. Both sides have "
            f"the {year} cap on state and local taxes."
        ),
    )


@lru_cache(maxsize=1)
def expired_rate_schedule() -> dict[str, list[float]]:
    """The pre-2018 rates and brackets, in the calculator's own year's dollars.

    CBO's February 2024 edition prints the schedule that would have returned in
    2026 (10, 15, 25, 28, 33, 35 and 39.6 percent). Its bracket floors are
    brought back to the calculator's year with the same edition's chained CPI,
    the index the statute uses.
    """
    from . import cbo_tax_parameters as cbo

    def cpi(year: int) -> float:
        return cbo.parameter(_EXPIRED_RATES_VINTAGE, "tp_c_cpi_u", year)

    deflator = cpi(_CALCULATOR_LAW_YEAR) / cpi(_EXPIRED_RATES_YEAR)
    indices = range(1, cbo.BRACKET_COUNT + 1)

    def floors(status: str) -> list[float]:
        return [
            cbo.bracket_floor(_EXPIRED_RATES_VINTAGE, i, status, _EXPIRED_RATES_YEAR) * deflator
            for i in indices
        ]

    return {
        "single": floors("single"),
        "married": floors("joint"),
        "head": floors("head_of_household"),
        "rates": [cbo.ordinary_rate(_EXPIRED_RATES_VINTAGE, i, _EXPIRED_RATES_YEAR) for i in indices],
    }


def extends_only_the_rates(policy: Any) -> bool:
    """True for a 2017-law extension that keeps the rate cuts and nothing else."""
    from .tcja import TCJAExtensionPolicy

    return isinstance(policy, TCJAExtensionPolicy) and [
        part.key for part in policy.extended_parts()
    ] == ["rate_cuts"]


def scored_by_family(policy: Any) -> bool:
    """Whether the score adds up families, so that its own results are the split."""
    from .credits import TaxCreditPolicy

    if isinstance(policy, KeepYourPayPolicy):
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


def _rate_change_law(policy: TaxPolicy) -> MicrosimLaw | None:
    """A plain income-tax rate change, on the income its own score uses."""
    from .distribution_effects import policy_to_microsim_reforms

    reform = policy_to_microsim_reforms(policy)
    if "income_rate_change" not in reform or policy.ordinary_income_base:
        return MicrosimLaw(reform=reform) if reform else None
    reform["income_rate_change_base"] = "agi" if policy.income_measure == "agi" else "taxable"
    return MicrosimLaw(
        reform=reform,
        note="The added rate also applies to capital gains and dividends above the threshold.",
    )


def _surtax_law(policy: IncomeSurtaxPolicy, year: int) -> MicrosimLaw:
    """A surtax with thresholds in the dollars of ``year``, on the household file's incomes."""
    from .cbo_income_detail import income_per_return_growth
    from .edition import current_edition
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR

    growth = income_per_return_growth(current_edition(), FILE_YEAR, year)
    steps = policy.steps_in_year(year, growth)
    joint, other = (steps[0][0][status] for status in ("joint", "single"))
    return MicrosimLaw(
        reform={
            "income_surtax_steps": tuple(
                (points, floors["joint"], floors["single"]) for floors, points in steps
            )
        },
        note=(
            "The added rate also applies to capital gains and dividends above the threshold. "
            f"The file holds incomes of {FILE_YEAR}, so I lower the thresholds of {year} by "
            "the growth of income per return between the two years, to about "
            f"${round(joint, -3):,.0f} for a couple and ${round(other, -3):,.0f} for anybody else."
        ),
    )


def todays_law_on_file_incomes(year: int) -> dict[str, Any]:
    """Today's rates, standard deduction and child credit of ``year``, in the file's dollars.

    The household file holds incomes of 2023. Lowering every amount of the law by the
    growth of income per return puts each family where it stands in ``year``.
    """
    from . import cbo_tax_parameters as cbo
    from .cbo_income_detail import income_per_return_growth
    from .edition import current_edition
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR

    edition = current_edition()
    growth = income_per_return_growth(edition, FILE_YEAR, year)
    indices = range(1, cbo.BRACKET_COUNT + 1)

    def amount(name: str) -> float:
        return cbo.parameter(edition, name, year) / growth

    def floors(status: str) -> list[float]:
        return [cbo.bracket_floor(edition, i, status, year) / growth for i in indices]

    return {
        "ordinary_schedule": {
            "single": floors("single"),
            "married": floors("joint"),
            "head": floors("head_of_household"),
            "rates": [cbo.ordinary_rate(edition, i, year) for i in indices],
        },
        "std_deductions": (
            amount("tp_std_deduction_single"),
            amount("tp_std_deduction_mfj"),
            amount("tp_std_deduction_hoh"),
        ),
        "additional_deductions": (
            amount("tp_additional_deduction_single_hoh"),
            amount("tp_additional_deduction_mfj_mfs"),
        ),
        "ctc_amount": amount("tp_ctc_per_child"),
        "actc_max_per_child": amount("tp_ctc_max_refundable"),
        "actc_earned_threshold": amount("tp_ctc_refund_threshold"),
    }


def _tax_limit_law(policy: IncomeTaxLimitPolicy, year: int) -> MicrosimLaw:
    """A limit on the income tax, beside today's law of ``year``."""
    from .cbo_income_detail import income_per_return_growth
    from .edition import current_edition
    from .microsim.engine import IncomeTaxLimit
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR
    from .salt_itemizers import STATUSES

    growth = income_per_return_growth(current_edition(), FILE_YEAR, year)
    exemptions = dict(zip(STATUSES, policy.limit.exemptions(year) / growth, strict=True))
    law = todays_law_on_file_incomes(year)
    return MicrosimLaw(
        baseline=law,
        reform={
            **law,
            "income_tax_limit": IncomeTaxLimit(
                rate=policy.limit.rate,
                reach=policy.limit.reach,
                joint=exemptions["joint"],
                head_of_household=exemptions["head_of_household"],
                other=exemptions["single"],
            ),
        },
        note=_file_incomes_note(year),
    )


def _file_incomes_note(year: int) -> str:
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR

    return (
        f"The file holds incomes of {FILE_YEAR}, so I lower the amounts of today's law and "
        f"of the bill in {year} by the growth of income per return between the two years."
    )


def _keep_your_pay_law(year: int) -> MicrosimLaw:
    """The Keep Your Pay Act beside today's law of ``year``, both in the file's dollars."""
    from . import keep_your_pay as bill
    from .cbo_income_detail import income_per_return_growth
    from .edition import current_edition
    from .microsim.population import DEFAULT_CALIBRATION_YEAR as FILE_YEAR
    from .salt_itemizers import STATUSES

    edition = current_edition()
    growth = income_per_return_growth(edition, FILE_YEAR, year)
    law = todays_law_on_file_incomes(year)
    childless_today, childless = (
        {name: value / growth if value > 100 else value for name, value in side.items()}
        for side in bill.childless_credit().laws_in(year)
    )
    larger = dict(
        zip(STATUSES, bill.DEDUCTION_AND_RATES.deductions(year, edition) / growth, strict=True)
    )
    monthly = bill.CHILD_CREDIT.terms.in_year(year)
    in_file_dollars = {
        name: getattr(monthly, name) / growth
        for name in (
            "amount",
            "kept",
            "first_married",
            "first_unmarried",
            "second_married",
            "second_unmarried",
        )
    }
    return MicrosimLaw(
        baseline={**law, **childless_today},
        reform={
            **law,
            **childless,
            "ordinary_schedule": {
                **law["ordinary_schedule"],
                "rates": list(bill.DEDUCTION_AND_RATES.rates or ()),
            },
            "std_deductions": tuple(
                float(larger[status]) for status in ("single", "joint", "head_of_household")
            ),
            "ctc_fully_refundable": True,
            "monthly_child_credit": monthly._replace(**in_file_dollars),
        },
        note=_file_incomes_note(year),
    )


def policy_to_microsim_law(policy: Any, year: int = 2025) -> MicrosimLaw | None:
    """The two laws to run for ``policy`` in ``year``, or ``None`` if it has no mapping.

    ``None`` sends the policy to the bracket method. A policy whose starting
    law is the calculator's default gets an empty ``baseline``.
    """
    from .credits import TaxCreditPolicy
    from .tax_expenditures_core import TaxExpenditurePolicy, TaxExpenditureType

    if isinstance(policy, CapitalGainsPolicy):
        change = float(policy.rate_change or 0.0)
        if not change:
            return None
        return MicrosimLaw(
            reform={
                "capital_gains_rate_change": change,
                "capital_gains_rate_change_threshold": max(
                    0.0, float(policy.affected_income_threshold or 0.0)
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
        return _rate_change_law(policy)
    if isinstance(policy, TaxCreditPolicy):
        return _credit_law(policy, year)
    if isinstance(policy, TaxExpenditurePolicy):
        if policy.expenditure_type is TaxExpenditureType.SALT:
            law = _salt_law(policy, year)
            if law is not None:
                return law
        elif policy.takes_away_mortgage_interest() and policy.action == "eliminate":
            return _mortgage_law(policy, year)
    if extends_only_the_rates(policy):
        return MicrosimLaw(
            baseline={"ordinary_schedule": expired_rate_schedule()},
            note=(
                "This compares today's rates and brackets with the pre-2018 ones, holding "
                "deductions and credits at 2025 law."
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
    steps that begin later.
    """
    start = int(getattr(policy, "start_year", 2025) or 2025)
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
    from .temporary_deductions import LAST_CURRENT_LAW_TAX_YEAR, TemporaryDeductionPolicy

    if isinstance(policy, TemporaryDeductionPolicy):
        return max(start, LAST_CURRENT_LAW_TAX_YEAR + 1)
    return start


__all__ = [
    "MicrosimLaw",
    "expired_rate_schedule",
    "extends_only_the_rates",
    "first_year_in_force",
    "policy_to_microsim_law",
    "scored_by_family",
]
