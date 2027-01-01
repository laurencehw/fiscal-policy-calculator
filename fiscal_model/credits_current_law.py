"""
A credit proposal against today's credit, family by family and year by year.

``TaxCreditPolicy`` scores from here in ``current_law`` mode. Its other two modes
start from older law: ``reported`` repeats an amount fitted to an older estimate,
and ``derived`` compares a child credit with the $1,000 one that was due back in
2026 and an earned income credit with 2024's.

**What is compared.** Today's credits come from CBO's February 2026 tax
parameters, so they rise with prices.

- The child credit is $2,200 a child in 2026 and $2,700 in 2035. A proposal's
  amounts are the policy's own and stay fixed in dollars. Where today's amount is
  larger, the family keeps today's.
- The earned income credit for a worker without children is at most $664 in 2026
  and $800 in 2035. A proposal's amounts rise with prices too, from the year the
  policy states them for.

**Who is counted.** Every family of the household file behind the "Who pays" tables, with
its number and its income of the year (:mod:`fiscal_model.microsim.families_by_year`). The
file sorts the people of the Census Bureau's survey (CPS ASEC 2024) into returns by CBO's
published rules and weights the returns that are filed to the IRS's totals. Among those are
its returns with a child credit and its workers without children who get the earned income
credit. Families that file no return stay in, because a refundable credit reaches them.
Published estimates put 28% of children in families that earn too little for the full
credit. This file has 30% in 2026.

**How they change.** All returns together have CBO's amount of each kind of income in the
year, and the top 1% to 50% of them its shares. There are as many children under 6, from 6
to 16 and aged 17 as CBO projects, 8% fewer in 2035 than in 2026, and as many adults
(``planning/lanes/REVIEW_families_in_credit_scores.md``).

**Who can claim.** Both credits ask for a Social Security number that is valid for work. The
file marks the people who may lack one (:mod:`fiscal_model.microsim.work_numbers`). A proposal
keeps today's rules unless its bill says otherwise. A child who fails them brings the $500
credit for other dependents (``planning/lanes/REVIEW_who_can_claim.md``).

**What is left out.** Nobody works more or less because of the credit, and
everyone who qualifies claims it. The Treasury's rule of December 23, 2026, which ends
refunds for some immigrants who have a number, is not counted while courts look at it.
The tax that a credit comes off is the one of a family with the standard deduction. With
the deductions of the 2025 law and those of people who itemize it would be lower, and a
larger credit that is paid out would cost a little more. Full-time students under 24 get no
credit for workers without children. Half-time students, whom the 2021 law also left out,
are counted as workers.
"""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from . import cbo_income_detail, cbo_population
from .cbo_tax_parameters import (
    BRACKET_COUNT,
    bracket_floor,
    ordinary_rate,
    parameter,
    price_factor,
    years_available,
)
from .credits_core import CTC_CURRENT_LAW, CreditType
from .credits_microdata import CreditSchedule, credit_columns
from .edition import current_edition
from .microsim import work_numbers

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .credits_core import TaxCreditPolicy
    from .microsim.engine import MicroTaxCalculator

#: The survey asks about income in the calendar year before it.
SURVEY_INCOME_YEAR = 2023

CHILD_BANDS = ["dependents_under_6", "dependents_6_to_16", "dependents_age_17"]


#: A credit as ``MicroTaxCalculator`` settings. All are numbers but a monthly credit.
Settings = dict[str, Any]


def child_credit_today(year: int) -> Settings:
    """Today's child credit in ``year``."""
    edition = current_edition()
    return {
        "ctc_amount": parameter(edition, "tp_ctc_per_child", year),
        "ctc_qualifying_age": int(CTC_CURRENT_LAW["qualifying_age"]),
        "ctc_fully_refundable": False,
        "ctc_phaseout_start_single": CTC_CURRENT_LAW["phase_out_start_single"],
        "ctc_phaseout_start_married": CTC_CURRENT_LAW["phase_out_start_married"],
        "actc_max_per_child": parameter(edition, "tp_ctc_max_refundable", year),
        "actc_earned_threshold": parameter(edition, "tp_ctc_refund_threshold", year),
        "actc_phasein_rate": parameter(edition, "tp_ctc_refund_rate", year) / 100.0,
        **work_numbers.number_rules(year),
    }


def _who_count(families: pd.DataFrame, band: str, law: Settings) -> pd.Series:
    """The children of one age ``band`` who meet ``law``'s rules on Social Security numbers."""
    counted = work_numbers.children_who_count(
        families,
        band,
        child_needs_number=law["ctc_child_needs_number"],
        parent_needs_number=law["ctc_parent_needs_number"],
    )
    return pd.Series(counted, index=families.index)


def children_who_count(families: pd.DataFrame, law: Settings) -> pd.Series:
    """The children under 17 of each family who bring ``law``'s child credit."""
    under_6 = _who_count(families, "dependents_under_6", law)
    return under_6 + _who_count(families, "dependents_6_to_16", law)


def _at_least(proposal: Settings, today: Settings, *, any_number: bool) -> Settings:
    """``proposal`` with no amount per child below today's.

    It keeps today's two rules on Social Security numbers, unless ``any_number`` drops them.
    """
    rules = {rule: today[rule] and not any_number for rule in work_numbers.RULES}
    kept = {**proposal, **rules}
    for key in ("ctc_amount", "ctc_amount_under_6", "ctc_protected_amount"):
        kept[key] = max(kept[key], today["ctc_amount"])
    kept["actc_max_per_child"] = max(kept["actc_max_per_child"], today["actc_max_per_child"])
    return kept


def _childless_credit_today(year: int) -> Settings:
    def amount(name: str) -> float:
        return parameter(current_edition(), f"tp_eitc_{name}_0", year)

    return {
        "eitc_childless_max_credit": amount("max_credit"),
        "eitc_childless_phasein_rate": amount("phasein_rate") / 100.0,
        "eitc_childless_phaseout_rate": amount("phaseout_rate") / 100.0,
        "eitc_childless_phaseout_start_single": amount("phaseout_single"),
        "eitc_childless_phaseout_start_married": amount("phaseout_mfj"),
        # The head of the family is at least 25 and under 65.
        "eitc_childless_min_age": 25,
        "eitc_childless_max_age": 65,
        "eitc_childless_min_age_student": 25,
    }


def schedules(policy: TaxCreditPolicy, year: int) -> tuple[Settings, Settings]:
    """Today's credit in ``year`` and the proposal's."""
    edition = current_edition()
    if year not in years_available(edition):
        raise ValueError(f"CBO's tax parameters do not cover {year}")
    if policy.credit_type is CreditType.EARNED_INCOME_CREDIT:
        stated_for = policy.amounts_stated_for or year
        proposal = CreditSchedule(policy.childless_credit_parameters())
        prices = price_factor(edition, stated_for, year)
        return _childless_credit_today(year), proposal.grown(prices).params
    today = child_credit_today(year)
    return today, _at_least(
        policy.child_credit_parameters(), today, any_number=policy.takes_any_number
    )


def income_growth(year: int) -> float:
    """CBO's wages per return in ``year`` over the survey year's.

    Only the older mode in :mod:`fiscal_model.credits_microdata` still raises incomes with it.
    """
    edition = current_edition()
    wages = cbo_income_detail.series(edition, "rev_iit_wages")
    returns = cbo_income_detail.series(edition, "rev_iit_returns_total")
    if year not in wages:
        raise ValueError(f"CBO's wage projection does not cover {year}")
    return (wages[year] / returns[year]) / (
        wages[SURVEY_INCOME_YEAR] / returns[SURVEY_INCOME_YEAR]
    )


@cache
def _families() -> pd.DataFrame:
    """Every family on the household file, whether or not it files a return."""
    from .microsim.population import load_default_population, without_dependents

    families = without_dependents(load_default_population())
    more = ("filing_weight", "gains_at_lower_rates")
    return credit_columns(families).assign(**{name: families[name] for name in more})


def families_in(year: int) -> pd.DataFrame:
    """Every family with its number and its income of ``year``.

    The projection of February 2024 has no table of CBO's outlays on file, which benefits grow
    with, so it stops here.
    """
    from .microsim.families_by_year import without_deductions_in

    return without_deductions_in(_families(), year)


def average_over_children(families: pd.DataFrame, by_band: np.ndarray) -> np.ndarray:
    """What each family's weight is multiplied by, given one number for each age band.

    It is the average over the family's children, so the size of the family makes no
    difference. A family without children keeps its weight.
    """
    children = families[CHILD_BANDS].to_numpy(dtype=float)
    in_family = children.sum(axis=1)
    share = children / np.maximum(in_family, 1.0)[:, None]
    return np.where(in_family > 0, share @ by_band, 1.0)


def numbers_by_age_of_child(families: pd.DataFrame, year: int) -> np.ndarray:
    """One number for each age band, so that it has as many children as CBO expects.

    Three totals to meet settle the three numbers.
    """
    projected = cbo_population.children(year)
    wanted = np.array([projected.under_6, projected.age_6_to_16, projected.age_17], dtype=float)
    children = families[CHILD_BANDS].to_numpy(dtype=float)
    weighted = children * families["weight"].to_numpy(dtype=float)[:, None]
    share = children / np.maximum(children.sum(axis=1), 1.0)[:, None]
    return np.asarray(np.linalg.solve(weighted.T @ share, wanted))


def with_projected_children(families: pd.DataFrame, year: int) -> pd.DataFrame:
    """``families`` reweighted so that each age band has as many children as CBO expects."""
    more = average_over_children(families, numbers_by_age_of_child(families, year))
    return families.assign(weight=families["weight"].to_numpy(dtype=float) * more)


def calculator_for(year: int) -> MicroTaxCalculator:
    """The household calculator on ``year``'s brackets and standard deductions."""
    from .microsim.engine import MicroTaxCalculator

    edition = current_edition()
    calculator = MicroTaxCalculator(year=year)
    brackets = range(1, BRACKET_COUNT + 1)
    calculator.brackets_single, calculator.brackets_mfj, calculator.brackets_head = (
        [bracket_floor(edition, i, status, year) for i in brackets]
        for status in ("single", "joint", "head_of_household")
    )
    calculator.rates_mfj = [ordinary_rate(edition, i, year) for i in brackets]
    calculator.rates_single = list(calculator.rates_mfj)
    for setting, name in (
        ("std_deduction_single", "tp_std_deduction_single"),
        ("std_deduction_married", "tp_std_deduction_mfj"),
        ("std_deduction_head", "tp_std_deduction_hoh"),
        ("additional_deduction_unmarried", "tp_additional_deduction_single_hoh"),
        ("additional_deduction_married", "tp_additional_deduction_mfj_mfs"),
        ("dependent_deduction_floor", "tp_std_deduction_dependent"),
    ):
        setattr(calculator, setting, parameter(edition, name, year))
    return calculator


def calculator_with_earned_income_credit(year: int) -> MicroTaxCalculator:
    """:func:`calculator_for` with ``year``'s earned income credit, whatever the number of children."""
    edition = current_edition()
    calculator = calculator_for(year)
    for children, name in (
        ("0", "0_children"), ("1", "1_child"), ("2", "2_children"), ("3plus", "3plus_children")
    ):
        for ours, cbos, unit in (
            ("max", "max_credit", 1), ("phasein", "phasein_rate", 100),
            ("phaseout_rate", "phaseout_rate", 100),
        ):
            amount = parameter(edition, f"tp_eitc_{cbos}_{children}", year) / unit
            setattr(calculator, f"eitc_{ours}_{name}", amount)
    for ours, cbos in (("single", "single"), ("married", "mfj")):
        for name, children in (("0_children", "0"), ("with_children", "1")):
            start = parameter(edition, f"tp_eitc_phaseout_{cbos}_{children}", year)
            setattr(calculator, f"eitc_phaseout_start_{ours}_{name}", start)
    return calculator


def credits_by_part(
    before: pd.DataFrame, law: Settings, year: int, others: pd.Series | float
) -> tuple[pd.Series, pd.Series]:
    """Today's credits for children and for ``others``: what comes off the tax, and what is paid out.

    ``others`` counts the dependents who bring a $500 credit. The tax form adds it to
    the child credit, phases the two out together, and refunds an unused part up to
    the child credit's own limits (Schedule 8812).
    """
    children = children_who_count(before, law)
    start = np.where(
        before["married"] == 1,
        law["ctc_phaseout_start_married"],
        law["ctc_phaseout_start_single"],
    )
    phased_out = np.ceil((before["agi"] - start).clip(lower=0) / 1000) * 50.0
    for_another = parameter(current_edition(), "tp_ctc_per_other_dependent", year)
    credit = (law["ctc_amount"] * children + for_another * others - phased_out).clip(lower=0)
    refund_limit = np.minimum(
        law["actc_max_per_child"] * children,
        law["actc_phasein_rate"]
        * (calculator_for(year).earned_income(before) - law["actc_earned_threshold"]).clip(min=0),
    )
    against_tax = np.minimum(credit, tax_owed(before))
    return against_tax, np.minimum(credit - against_tax, refund_limit)


def credits_today(
    before: pd.DataFrame, law: Settings, year: int, others: pd.Series | float
) -> pd.Series:
    """What today's credits for children and for ``others`` are worth to each family."""
    against_tax, paid_out = credits_by_part(before, law, year, others)
    return against_tax + paid_out


def tax_owed(before: pd.DataFrame) -> pd.Series:
    """Each family's income tax before credits, or its AMT if that is higher."""
    return np.maximum(before["income_tax_before_credits"], before["amt_tax"])


def _changes(today: Settings, proposal: Settings, year: int) -> pd.DataFrame:
    families = families_in(year)
    child_credit = "ctc_amount" in proposal
    affected = families[families[CHILD_BANDS].sum(axis=1) > 0] if child_credit else families

    calculator = calculator_for(year)
    before = calculator.apply_reform(affected, today)
    after = calculator.apply_reform(affected, proposal)
    change = after["final_tax"] - before["final_tax"]
    if child_credit:
        # A child who is new to the child credit no longer brings the $500 one.
        new = children_who_count(before, proposal) - children_who_count(before, today)
        if proposal["ctc_qualifying_age"] > today["ctc_qualifying_age"]:
            new = new + _who_count(before, "dependents_age_17", proposal)
        change = change + credits_today(before, today, year, new)
        change = change - credits_today(before, today, year, 0.0)
    return families[["agi", "weight"]].assign(
        tax_change=change.reindex(families.index, fill_value=0.0)
    )


_FrozenSettings = tuple[tuple[str, float], ...]


@cache
def _annual_effect(
    edition: str, today: _FrozenSettings, proposal: _FrozenSettings, year: int
) -> float:
    """``edition`` is the one in use. The incomes and tax brackets come from it, so
    the cache has to keep editions apart.
    """
    families = _changes(dict(today), dict(proposal), year)
    return float((families["tax_change"] * families["weight"]).sum() / 1e9)


def annual_effect(policy: TaxCreditPolicy, year: int) -> float:
    """Revenue against today's credit in ``year``, $B. Negative when it costs money."""
    today, proposal = (tuple(sorted(law.items())) for law in schedules(policy, year))
    effect = _annual_effect(current_edition(), today, proposal, year)
    return effect * policy.effective_take_up_rate()


def changes_by_family(policy: TaxCreditPolicy, year: int) -> pd.DataFrame:
    """Each family's income, weight and change in tax in ``year``.

    Every family on the file is here, with a change of zero for those the
    proposal leaves alone. ``agi`` is in ``year``'s dollars. A negative
    ``tax_change`` is a gain.
    """
    families = _changes(*schedules(policy, year), year)
    return families.assign(tax_change=families["tax_change"] * policy.effective_take_up_rate())


__all__ = [
    "CHILD_BANDS",
    "Settings",
    "annual_effect",
    "average_over_children",
    "calculator_for",
    "calculator_with_earned_income_credit",
    "changes_by_family",
    "child_credit_today",
    "children_who_count",
    "credits_by_part",
    "credits_today",
    "families_in",
    "numbers_by_age_of_child",
    "schedules",
    "tax_owed",
    "with_projected_children",
]
