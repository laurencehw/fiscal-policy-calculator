"""
A child credit proposal against today's credit, family by family and year by year.

``TaxCreditPolicy`` scores from here in ``current_law`` mode. Its other two modes
start from older law: ``reported`` repeats an amount fitted to a 2021 estimate,
and ``derived`` compares a proposal with the $1,000 credit that was due back in
2026.

**What is compared.** Today's credit comes from CBO's February 2026 tax
parameters, so it rises with prices: $2,200 a child in 2026, $2,700 in 2035. The
proposal's amounts are the policy's own and stay fixed in dollars. Where today's
amount is larger, the family keeps today's.

**Who is counted.** Families in the Census Bureau's survey (CPS ASEC 2024) at the
Census Bureau's weights, with their 2023 incomes grown by CBO's wages per return.
The rest of the site uses a copy of this file adjusted to IRS totals. That copy
has lost most of the families who file no return, and a refundable credit reaches
them. Published estimates put 28% of children in families that earn too little
for the full credit. This file has 27% to 28% and the adjusted copy 17%
(``planning/lanes/REVIEW_todays_law.md`` §2.1).

**What is left out.** Nobody works more or less because of the credit, and
everyone who qualifies claims it. The file has no self-employment, farm, rental
or pension income, so some working families look poorer than they are.
"""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import cbo_income_detail
from .cbo_tax_parameters import BRACKET_COUNT, bracket_floor, ordinary_rate, parameter
from .credits_core import CTC_CURRENT_LAW
from .credits_microdata import INCOME_COLUMNS, credit_columns

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .credits_core import TaxCreditPolicy
    from .microsim.engine import MicroTaxCalculator

#: The CBO edition that today's law and income growth come from.
VINTAGE = "cbo_feb_2026"
#: The survey asks about income in the calendar year before it.
SURVEY_INCOME_YEAR = 2023

_CHILD_BANDS = ["dependents_under_6", "dependents_6_to_16", "dependents_age_17"]


#: A child credit as ``MicroTaxCalculator`` settings.
Settings = dict[str, float]


def _today(year: int) -> Settings:
    """Today's child credit in ``year``."""
    return {
        "ctc_amount": parameter(VINTAGE, "tp_ctc_per_child", year),
        "ctc_qualifying_age": int(CTC_CURRENT_LAW["qualifying_age"]),
        "ctc_fully_refundable": False,
        "ctc_phaseout_start_single": CTC_CURRENT_LAW["phase_out_start_single"],
        "ctc_phaseout_start_married": CTC_CURRENT_LAW["phase_out_start_married"],
        "actc_max_per_child": parameter(VINTAGE, "tp_ctc_max_refundable", year),
        "actc_earned_threshold": parameter(VINTAGE, "tp_ctc_refund_threshold", year),
        "actc_phasein_rate": parameter(VINTAGE, "tp_ctc_refund_rate", year) / 100.0,
    }


def _at_least(proposal: Settings, today: Settings) -> Settings:
    """``proposal`` with no amount per child below today's."""
    kept = dict(proposal)
    for key in ("ctc_amount", "ctc_amount_under_6", "ctc_protected_amount"):
        kept[key] = max(kept[key], today["ctc_amount"])
    kept["actc_max_per_child"] = max(kept["actc_max_per_child"], today["actc_max_per_child"])
    return kept


def schedules(policy: TaxCreditPolicy, year: int) -> tuple[Settings, Settings]:
    """Today's child credit in ``year`` and the proposal's."""
    today = _today(year)
    return today, _at_least(policy.child_credit_parameters(), today)


def _income_growth(year: int) -> float:
    """CBO's wages per return in ``year`` over the survey year's."""
    wages = cbo_income_detail.series(VINTAGE, "rev_iit_wages")
    returns = cbo_income_detail.series(VINTAGE, "rev_iit_returns_total")
    if year not in wages:
        raise ValueError(f"CBO's wage projection does not cover {year}")
    return (wages[year] / returns[year]) / (
        wages[SURVEY_INCOME_YEAR] / returns[SURVEY_INCOME_YEAR]
    )


@cache
def _families() -> pd.DataFrame:
    """Every family on the survey file, at the Census Bureau's own weights."""
    from .data.cps_asec import load_tax_microdata

    return credit_columns(load_tax_microdata()[0])


def _calculator(year: int) -> MicroTaxCalculator:
    """The household calculator on ``year``'s brackets and standard deductions.

    The file only separates married filers from the rest. The rest here are all
    parents, so they get the head-of-household schedule.
    """
    from .microsim.engine import MicroTaxCalculator

    calculator = MicroTaxCalculator(year=year)
    brackets = range(1, BRACKET_COUNT + 1)
    calculator.brackets_mfj = [bracket_floor(VINTAGE, i, "joint", year) for i in brackets]
    calculator.brackets_single = [
        bracket_floor(VINTAGE, i, "head_of_household", year) for i in brackets
    ]
    calculator.rates_mfj = [ordinary_rate(VINTAGE, i, year) for i in brackets]
    calculator.rates_single = list(calculator.rates_mfj)
    calculator.std_deduction_married = parameter(VINTAGE, "tp_std_deduction_mfj", year)
    calculator.std_deduction_single = parameter(VINTAGE, "tp_std_deduction_hoh", year)
    return calculator


def _credit_for_17_year_olds(before: pd.DataFrame, law: Settings, year: int) -> pd.Series:
    """What today's $500 credit for a 17-year-old is worth to each family.

    The tax form adds it to the child credit, phases the two out together, and
    refunds an unused part up to the child credit's own limits (Schedule 8812).
    So it is worth the two together less the child credit alone.
    """
    children = before["dependents_under_6"] + before["dependents_6_to_16"]
    start = np.where(
        before["married"] == 1,
        law["ctc_phaseout_start_married"],
        law["ctc_phaseout_start_single"],
    )
    phased_out = np.ceil((before["agi"] - start).clip(lower=0) / 1000) * 50.0
    both = (
        law["ctc_amount"] * children
        + parameter(VINTAGE, "tp_ctc_per_other_dependent", year) * before["dependents_age_17"]
    )
    tax = np.maximum(before["income_tax_before_credits"], before["amt_tax"])
    refund_limit = np.minimum(
        law["actc_max_per_child"] * children,
        law["actc_phasein_rate"]
        * (before["wages"] - law["actc_earned_threshold"]).clip(lower=0),
    )

    def usable(credit: pd.Series) -> pd.Series:
        against_tax = np.minimum(credit, tax)
        return against_tax + np.minimum(credit - against_tax, refund_limit)

    return usable((both - phased_out).clip(lower=0)) - usable(before["ctc_value"])


def _changes(proposal: Settings, year: int) -> pd.DataFrame:
    growth = _income_growth(year)
    families = _families()
    families = families.assign(**{name: families[name] * growth for name in INCOME_COLUMNS})
    parents = families[families[_CHILD_BANDS].sum(axis=1) > 0]

    today = _today(year)
    proposal = _at_least(proposal, today)
    calculator = _calculator(year)
    before = calculator.apply_reform(parents, today)
    after = calculator.apply_reform(parents, proposal)
    change = after["final_tax"] - before["final_tax"]
    if proposal["ctc_qualifying_age"] > today["ctc_qualifying_age"]:
        change = change + _credit_for_17_year_olds(before, today, year)
    return families[["agi", "weight"]].assign(
        tax_change=change.reindex(families.index, fill_value=0.0)
    )


@cache
def _annual_effect(proposal: tuple[tuple[str, float], ...], year: int) -> float:
    families = _changes(dict(proposal), year)
    return float((families["tax_change"] * families["weight"]).sum() / 1e9)


def annual_effect(policy: TaxCreditPolicy, year: int) -> float:
    """Revenue against today's credit in ``year``, $B. Negative when it costs money."""
    proposal = tuple(sorted(policy.child_credit_parameters().items()))
    return _annual_effect(proposal, year) * policy.effective_take_up_rate()


def changes_by_family(policy: TaxCreditPolicy, year: int) -> pd.DataFrame:
    """Each family's income, weight and change in tax in ``year``.

    Every family on the file is here, with a change of zero for those without a
    child. ``agi`` is in ``year``'s dollars. A negative ``tax_change`` is a gain.
    """
    families = _changes(policy.child_credit_parameters(), year)
    return families.assign(tax_change=families["tax_change"] * policy.effective_take_up_rate())


__all__ = ["annual_effect", "changes_by_family", "schedules"]
