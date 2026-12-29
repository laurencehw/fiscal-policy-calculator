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
:mod:`fiscal_model.credits_current_law`. Today's credit asks for the Social Security
number of the child and of a parent. The bill asks for any taxpayer number, so it pays
for every child. Nobody works more or less because of the credit, and everybody who
qualifies claims it. The survey does not cover Puerto Rico. The bill lets a family use
the income of one of the two years before, and that is left out too.

Plan: ``planning/lanes/REVIEW_congress_child_credit.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import cache

import numpy as np
import pandas as pd

from . import cbo_population
from .cbo_tax_parameters import CPI_U, price_factor
from .credits_core import CREDIT_MODE_CURRENT_LAW, CreditType, TaxCreditPolicy
from .credits_current_law import (
    CHILD_BANDS,
    Settings,
    calculator_for,
    child_credit_today,
    children_who_count,
    credits_today,
    families_in,
    tax_owed,
    with_projected_children,
)
from .edition import current_edition
from .microsim.engine import MonthlyChildCredit
from .policies import PolicyType
from .receipts_timing import CHILD_CREDIT, PAID_MONTHLY, TimedPart


@dataclass(frozen=True)
class MonthlyCreditTerms:
    """What a bill says, in dollars. The amounts by the month are for one child."""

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

    def stated_for(self, *, amount: int, first_phase_out: int) -> MonthlyCreditTerms:
        """The same dollars, stated for other tax years. They start to rise after these."""
        return replace(self, amount_from=amount, first_from=first_phase_out)

    def in_year(self, year: int) -> MonthlyChildCredit:
        """The credit with ``year``'s amounts, and CBO's births for every child under 6."""
        projected = cbo_population.children(year)
        return MonthlyChildCredit(
            amount=_raised(self.amount, self.amount_from, year, self.amount_step),
            under_6=self.under_6,
            birth=self.birth,
            births=projected.under_1 / projected.under_6,
            kept=self.kept,
            first_married=_raised(self.first_married, self.first_from, year, self.first_step),
            first_unmarried=_raised(self.first_unmarried, self.first_from, year, self.first_step),
            second_married=self.second_married,
            second_unmarried=self.second_unmarried,
            rate=self.phase_out_rate,
        )


def _raised(amount: float, since: int, year: int, step: float) -> float:
    """``amount`` with its increase since ``since``, which is rounded to ``step``."""
    increase = amount * (price_factor(current_edition(), since, year, index=CPI_U) - 1.0)
    return amount + step * math.floor(increase / step + 0.5)


#: H.R. 2763, sec. 2, new sections 24A and 24B. Its base years for prices are 2024 and
#: 2022, whose prices set the amounts of tax years 2025 and 2023.
AMERICAN_FAMILY_ACT = MonthlyCreditTerms(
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


@cache
def _changes(terms: MonthlyCreditTerms, year: int, edition: str) -> pd.DataFrame:
    """``edition`` is the one in use, so that the cache keeps editions apart."""
    families = with_projected_children(families_in(year), year)
    with_dependents = families[families["dependent_count"] > 0]
    law = child_credit_today(year)
    before = calculator_for(year).apply_reform(with_dependents, law)

    children = before[CHILD_BANDS].sum(axis=1)
    counted = children_who_count(before, law)
    today = credits_today(before, law, year, before["dependent_count"] - counted)

    second = np.where(before["married"] == 1, terms.second_married, terms.second_unmarried)
    phased_out = np.ceil((before["agi"] - second).clip(lower=0) / 1000) * 50.0
    for_others = (
        terms.other_dependent * (before["dependent_count"] - children) - phased_out
    ).clip(lower=0)
    monthly = terms.in_year(year).paid_in_the_year(before)
    proposed = monthly + np.minimum(for_others, tax_owed(before))
    return families[["agi", "weight"]].assign(
        tax_change=(today - proposed).reindex(families.index, fill_value=0.0),
        paid_monthly=pd.Series(monthly, index=before.index).reindex(families.index, fill_value=0.0),
    )


@dataclass
class MonthlyChildCreditPolicy(TaxCreditPolicy):
    """A monthly child credit in place of today's credits for dependents."""

    credit_type: CreditType = CreditType.CHILD_TAX_CREDIT
    mode: str = CREDIT_MODE_CURRENT_LAW
    terms: MonthlyCreditTerms = AMERICAN_FAMILY_ACT
    taxable_income_elasticity: float = 0.0
    labor_supply_elasticity: float = 0.0

    def annual_effect(self, year: int) -> float:
        families = self.changes_by_family(year)
        return float((families["tax_change"] * families["weight"]).sum() / 1e9)

    def changes_by_family(self, year: int) -> pd.DataFrame:
        return _changes(self.terms, year, current_edition())[["agi", "weight", "tax_change"]]

    def paid_monthly(self, year: int) -> float:
        """The new credit alone, without today's that it replaces, $B."""
        families = _changes(self.terms, year, current_edition())
        return float((families["paid_monthly"] * families["weight"]).sum() / 1e9)

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        """The new credit is paid as the year runs. Today's was claimed on the return."""
        monthly = -self.paid_monthly(year) * self.get_phase_in_factor(year)
        return (
            TimedPart(PAID_MONTHLY, monthly, 0.0),
            TimedPart(CHILD_CREDIT, static - monthly, response),
        )

    def laws_in(self, year: int) -> tuple[Settings, Settings]:
        proposal: Settings = {
            "ctc_fully_refundable": True,
            "monthly_child_credit": self.terms.in_year(year),
        }
        return child_credit_today(year), proposal


def create_american_family_act_credit(start_year: int = 2026) -> MonthlyChildCreditPolicy:
    """The child credit of the American Family Act."""
    return MonthlyChildCreditPolicy(
        name="American Family Act (Monthly Child Credit)",
        description=(
            "$300 a month for each child aged 6 to 17 and $360 under 6, in 2025 dollars, "
            "fully refundable, in place of today's child credit"
        ),
        policy_type=PolicyType.TAX_CREDIT,
        is_refundable=True,
        make_fully_refundable=True,
        start_year=start_year,
        duration_years=10,
    )


__all__ = [
    "AMERICAN_FAMILY_ACT",
    "MonthlyChildCreditPolicy",
    "MonthlyCreditTerms",
    "create_american_family_act_credit",
]
