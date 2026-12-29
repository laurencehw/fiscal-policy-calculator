"""
Changes to all itemized deductions at once: an end to them, or a limit on what they are worth.

These are two alternatives of option 40 in CBO's volume of December 2026. No page uses them. They
stand beside CBO's estimates in the option checks, because they show how well the tax returns of
:mod:`fiscal_model.salt_itemizers` follow a change that reaches everybody who itemizes.

How it works
------------
1. **An end to itemizing.** Each return that itemizes today takes the standard deduction instead.
   Gifts of up to $1,000 beside it are no itemized deduction, so they stay.
2. **A limit on the benefit.** What a return's deductions are worth is its tax without any deduction
   less its tax today. What is above the limit's share of the deductions is taken away. A return
   takes the standard deduction, which has no limit, where that is cheaper now.
3. **Homeowners respond** as when mortgage interest alone meets the same change
   (``tax_expenditures_core.OFFSET_MAGNITUDES``). No response is counted for state and local taxes
   or for gifts.
4. Deductions grow with incomes. ``others_factor`` scales the ones other than state and local
   taxes, to see how much their growth matters.

Both designs were written down from CBO's page, and both scores were committed, before CBO's
amounts were opened (``planning/lanes/REVIEW_end_two_deductions.md``, sections 9 and 10).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from .edition import current_edition
from .mortgage_interest import interest_deduction_in
from .receipts_timing import ITEMIZED_DEDUCTIONS, TimedPart
from .salt_itemizers import (
    RestOfLaw,
    growth_since_2023,
    income_tax,
    law_in,
    other_deductions,
    returns_of_2023,
    who_itemizes,
)
from .tax_expenditures_core import OFFSET_MAGNITUDES, TaxExpenditureType, salt_cap_schedule
from .yearly_policy import YearlyTaxPolicy

#: The part of what the change raises on mortgage interest that homeowners win back.
HOMEOWNERS_WIN_BACK = OFFSET_MAGNITUDES[(TaxExpenditureType.MORTGAGE_INTEREST, "eliminate")].share


def raised_in(
    year: int, *, worth_at_most: float | None = None, others_factor: float = 1.0
) -> float:
    """What a change raises in one tax year if nobody responds, in billions of dollars.

    ``worth_at_most`` limits the benefit of itemized deductions to this share of their amount.
    ``None`` ends them. The incomes and the law are those of the projection in use.
    """
    return _raised(year, worth_at_most, others_factor, current_edition())


@lru_cache(maxsize=256)
def _raised(year: int, worth_at_most: float | None, others_factor: float, edition: str) -> float:
    who = returns_of_2023()
    income_growth, return_growth = growth_since_2023(edition, year)
    income = who.income * income_growth
    law = law_in(year, edition, RestOfLaw.TODAY).of(who.status)
    laid_out = who_itemizes(
        law,
        who,
        income,
        salt_cap_schedule(year),
        return_growth=return_growth,
        others_factor=others_factor,
    )
    no_standard = np.zeros_like(law.standard_deduction)
    no_deduction = replace(law, standard_deduction=no_standard, age_amount_growth=no_standard)
    tax_without_any, _ = income_tax(no_deduction, who, income, taxes=0.0, others=0.0)
    tax_with_standard, _ = income_tax(
        law, who, income, taxes=0.0, others=0.0, beside_standard=laid_out.gifts_beside
    )

    raised = 0.0
    for low, high, points in (
        (laid_out.take_standard, laid_out.would_take_standard, 4),
        (laid_out.would_take_standard, np.ones_like(laid_out.take_standard), 8),
    ):
        others, group = other_deductions(who, laid_out, low, high, points)
        today, _ = income_tax(
            law,
            who,
            income,
            taxes=laid_out.allowed,
            others=others,
            beside_standard=laid_out.gifts_beside,
        )
        after = np.broadcast_to(tax_with_standard, today.shape)
        if worth_at_most is not None:
            allowed_benefit = worth_at_most * (others + laid_out.allowed)
            above_limit = np.maximum(tax_without_any - today - allowed_benefit, 0.0)
            after = np.minimum(today + above_limit, after)
        raised += float((group * (after - today)).sum())
    return raised / 1e9


@dataclass
class ItemizedDeductionsPolicy(YearlyTaxPolicy):
    """An end to itemized deductions, or a limit on what they are worth."""

    #: The most that a dollar of deductions may save. ``None`` ends itemizing.
    worth_at_most: float | None = None

    def in_tax_year(self, year: int) -> TimedPart:
        on_interest = interest_deduction_in(
            year, salt_cap_schedule(year), worth_at_most=self.worth_at_most
        )
        return TimedPart(
            ITEMIZED_DEDUCTIONS,
            raised_in(year, worth_at_most=self.worth_at_most),
            HOMEOWNERS_WIN_BACK * on_interest.cost,
        )


__all__ = ["HOMEOWNERS_WIN_BACK", "ItemizedDeductionsPolicy", "raised_in"]
