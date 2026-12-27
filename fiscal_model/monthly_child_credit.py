"""
A child credit paid by the month, against today's credit.

The American Family Act (H.R. 2763 and S. 1393 of the 119th Congress) ends today's
child credit and pays one by the month: $300 for a child aged 6 to 17, a fifth more
under 6, and eight times the amount for the month of birth. All of it is refundable.

**How a family is worked out.** The monthly amount shrinks by a twelfth of 5% of the
income above a first threshold, until $166.67 a child is left or the second threshold
is reached, and by another twelfth of 5% above the second. A year is twelve such
months. A birth adds the difference between a month with one and a month without, and
each child under 6 stands for CBO's share of them who are under one.

**What it is compared with.** Today's child credit and today's $500 credit for every
other dependent, as the tax form pays them. The bill keeps the $500 one, apart from the
17-year-olds, who move to the new credit. It ends today's credit, so a family can get
less than it does now. The factory for the 2021 credit instead lets a family keep
today's amount where that is larger.

**Whose children.** The families, incomes, tax brackets and number of children of
:mod:`fiscal_model.credits_current_law`. Nobody works more or less because of the
credit, and everybody who qualifies claims it. The survey does not cover Puerto Rico
and does not say who has a Social Security number. The bill lets a family use the
income of one of the two years before, and that is left out too.

Plan: ``planning/lanes/REVIEW_congress_child_credit.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd

from . import cbo_population
from .cbo_tax_parameters import CPI_U, price_factor
from .credits_core import CREDIT_MODE_CURRENT_LAW, CreditType, TaxCreditPolicy
from .credits_current_law import (
    CHILD_BANDS,
    calculator_for,
    child_credit_today,
    credits_today,
    families_in,
    tax_owed,
    with_projected_children,
)
from .edition import current_edition
from .policies import PolicyType


@dataclass(frozen=True)
class MonthlyChildCredit:
    """A bill's terms, in dollars. The amounts by the month are for one child."""

    #: For a child aged 6 to 17. It rises with the CPI-U after ``amount_from``, and the
    #: increase is rounded.
    amount: float
    amount_from: int
    amount_step: float
    #: Multiples of the amount: for a child under 6, and for the month of birth.
    under_6: float
    birth: float
    #: The first phase-out leaves this much a month, which is not indexed.
    kept: float
    #: Where the phase-outs start for a couple and for an unmarried parent. The first
    #: rises with the CPI-U after ``first_from``, and the second is not indexed.
    first_married: float
    first_unmarried: float
    first_from: int
    first_step: float
    second_married: float
    second_unmarried: float
    #: Of the income above a threshold, by the year.
    phase_out_rate: float
    #: The credit for every other dependent, by the year.
    other_dependent: float

    def monthly_amount(self, year: int) -> float:
        """The amount for a child aged 6 to 17 in ``year``."""
        return _raised(self.amount, self.amount_from, year, self.amount_step)

    def first_thresholds(self, year: int) -> tuple[float, float]:
        """Where the first phase-out starts in ``year``, for a couple and a parent."""
        return (
            _raised(self.first_married, self.first_from, year, self.first_step),
            _raised(self.first_unmarried, self.first_from, year, self.first_step),
        )


def _raised(amount: float, since: int, year: int, step: float) -> float:
    """``amount`` with its increase since ``since``, which is rounded to ``step``."""
    increase = amount * (price_factor(current_edition(), since, year, index=CPI_U) - 1.0)
    return amount + step * math.floor(increase / step + 0.5)


#: H.R. 2763, sec. 2, new sections 24A and 24B. Its base years for prices are 2024 and
#: 2022, whose prices set the amounts of tax years 2025 and 2023.
AMERICAN_FAMILY_ACT = MonthlyChildCredit(
    amount=300.0,
    amount_from=2025,
    amount_step=10.0,
    under_6=1.2,
    birth=8.0,
    kept=166.67,
    first_married=150_000.0,
    first_unmarried=112_500.0,
    first_from=2023,
    first_step=5_000.0,
    second_married=400_000.0,
    second_unmarried=300_000.0,
    phase_out_rate=0.05,
    other_dependent=500.0,
)


def credit_in_a_year(families: pd.DataFrame, terms: MonthlyChildCredit, year: int) -> np.ndarray:
    """The monthly credit each family gets in ``year``, in dollars for the whole year."""
    under_6 = families["dependents_under_6"].to_numpy(dtype=float)
    children = families[CHILD_BANDS].to_numpy(dtype=float).sum(axis=1)
    married = families["married"].to_numpy() == 1
    income = families["agi"].to_numpy(dtype=float)
    first = np.where(married, *terms.first_thresholds(year))
    second = np.where(married, terms.second_married, terms.second_unmarried)
    a_month = terms.phase_out_rate / 12.0

    def paid(allowance: np.ndarray) -> np.ndarray:
        first_reduction = np.minimum(
            np.minimum(
                a_month * np.maximum(0.0, income - first), allowance - terms.kept * children
            ),
            a_month * (second - first),
        )
        second_reduction = a_month * np.maximum(0.0, income - second)
        return np.asarray(np.maximum(0.0, allowance - first_reduction - second_reduction))

    amount = terms.monthly_amount(year)
    allowance = amount * (children - under_6 + terms.under_6 * under_6)
    month = paid(allowance)
    month_with_a_birth = paid(allowance + amount * (terms.birth - terms.under_6))
    projected = cbo_population.children(year)
    births = under_6 * projected.under_1 / projected.under_6
    return np.asarray(12.0 * month + births * (month_with_a_birth - month))


@cache
def _changes(terms: MonthlyChildCredit, year: int, edition: str) -> pd.DataFrame:
    """``edition`` is the one in use, so that the cache keeps editions apart."""
    families = with_projected_children(families_in(year), year)
    with_dependents = families[families["dependent_count"] > 0]
    law = child_credit_today(year)
    before = calculator_for(year).apply_reform(with_dependents, law)

    children = before[CHILD_BANDS].sum(axis=1)
    under_17 = children - before["dependents_age_17"]
    today = credits_today(before, law, year, before["dependent_count"] - under_17)

    second = np.where(before["married"] == 1, terms.second_married, terms.second_unmarried)
    phased_out = np.ceil((before["agi"] - second).clip(lower=0) / 1000) * 50.0
    for_others = (
        terms.other_dependent * (before["dependent_count"] - children) - phased_out
    ).clip(lower=0)
    proposed = credit_in_a_year(before, terms, year) + np.minimum(for_others, tax_owed(before))
    return families[["agi", "weight"]].assign(
        tax_change=(today - proposed).reindex(families.index, fill_value=0.0)
    )


@dataclass
class MonthlyChildCreditPolicy(TaxCreditPolicy):
    """A monthly child credit in place of today's credits for dependents."""

    credit_type: CreditType = CreditType.CHILD_TAX_CREDIT
    mode: str = CREDIT_MODE_CURRENT_LAW
    terms: MonthlyChildCredit = AMERICAN_FAMILY_ACT
    taxable_income_elasticity: float = 0.0
    labor_supply_elasticity: float = 0.0

    def annual_effect(self, year: int) -> float:
        families = self.changes_by_family(year)
        return float((families["tax_change"] * families["weight"]).sum() / 1e9)

    def changes_by_family(self, year: int) -> pd.DataFrame:
        return _changes(self.terms, year, current_edition())


def create_american_family_act_credit() -> MonthlyChildCreditPolicy:
    """The child credit of the American Family Act, from 2026."""
    return MonthlyChildCreditPolicy(
        name="American Family Act (Monthly Child Credit)",
        description=(
            "$300 a month for each child aged 6 to 17 and $360 under 6, in 2025 dollars, "
            "fully refundable, in place of today's child credit"
        ),
        policy_type=PolicyType.TAX_CREDIT,
        is_refundable=True,
        make_fully_refundable=True,
        start_year=2026,
        duration_years=10,
    )


__all__ = [
    "AMERICAN_FAMILY_ACT",
    "MonthlyChildCredit",
    "MonthlyChildCreditPolicy",
    "create_american_family_act_credit",
    "credit_in_a_year",
]
