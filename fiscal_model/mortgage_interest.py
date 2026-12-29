"""
What the deduction for home mortgage interest is worth.

``salt_itemizers`` has the tax returns of 2023 and works out who itemizes under each
year's law. Mortgage interest is one of the "other deductions" there. This module says how
much of them it is, and takes it away.

How it works
------------
1. The IRS says how many itemizers of each income class deduct mortgage interest. Every
   group of itemizers of a class gets that chance of having a mortgage.
2. The interest of those who have one follows a lognormal distribution, one for each class,
   cut off at the return's own other deductions. Its middle is set by
   ``scripts/fit_salt_itemizers.py`` so that each class deducts what the IRS says it did in
   2023. Its spread comes from a survey of homeowners.
3. Interest keeps its share of income after 2023, as the other deductions do.
4. The cost of the deduction is the tax without the interest less the tax with it. A return
   falls back on the standard deduction where that is larger now.

A limit on interest takes away the part above the limit in the same way. A limit on what a dollar
of interest is worth takes away what the return saves above it.

What it leaves out
------------------
* The limit of $750,000 on the loan does not rise with prices, so it will hold back more
  interest every year.
* Since 2026 premiums for mortgage insurance count as interest.

The response of homeowners is in ``tax_expenditures_core``. The plan, the checks against the
Joint Committee's costs and what missed are in ``planning/lanes/REVIEW_mortgage_deduction.md``,
and what the two rules on gifts of 2026 changed is in ``planning/lanes/REVIEW_gift_rules.md``.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING, NamedTuple

import numpy as np
from scipy.special import ndtr, ndtri

from .edition import current_edition
from .salt_itemizers import (
    RestOfLaw,
    YearLaw,
    fitted_column,
    growth_since_2023,
    income_tax,
    law_in,
    other_deductions,
    returns_of_2023,
    who_itemizes,
)

if TYPE_CHECKING:
    from .tax_expenditures_core import SaltCapYear

#: How unequal homeowners' interest is: the spread of its logarithm among homes with a mortgage
#: and a household income of $50,000 to $500,000. American Housing Survey 2023, on file in
#: ``data_files/tax_expenditures/homeowner_interest_2023.csv``.
INTEREST_SPREAD = 0.75

#: Points at which the distribution of interest is read.
_POINTS = 6


class InterestYear(NamedTuple):
    """The deduction in one tax year, in billions of dollars and millions of returns."""

    #: Tax without the interest that is taken away, less tax with it.
    cost: float
    #: Returns that deduct interest, and the interest they deduct.
    returns: float
    interest: float


def _share_below(others: np.ndarray, middle: np.ndarray | float) -> np.ndarray:
    """The share of the uncut distribution of interest that is under a return's own list."""
    return np.maximum(ndtr(np.log(others / middle) / INTEREST_SPREAD), 1e-300)


def _interest_at(
    rank: np.ndarray | float, share_below: np.ndarray, middle: np.ndarray | float
) -> np.ndarray:
    return np.asarray(middle * np.exp(INTEREST_SPREAD * ndtri(rank * share_below)))


def interest_at(
    rank: np.ndarray, others: np.ndarray, middle: np.ndarray | float
) -> np.ndarray:
    """The interest that stands at ``rank``, from 0 to 1, among returns with these deductions.

    ``others`` are the return's own deductions other than taxes, which interest never exceeds.
    """
    return _interest_at(rank, _share_below(others, middle), middle)


def average_interest(others: np.ndarray, middle: np.ndarray | float) -> np.ndarray:
    """The average interest of returns with a mortgage and ``others`` of other deductions."""
    uncut = middle * math.exp(INTEREST_SPREAD**2 / 2.0)
    below = np.log(others / middle) / INTEREST_SPREAD
    return np.asarray(uncut * ndtr(below - INTEREST_SPREAD) / _share_below(others, middle))


def price_interest(
    law: YearLaw,
    cap: SaltCapYear | None,
    *,
    income_growth: float,
    return_growth: float,
    limit: float = 0.0,
    worth_at_most: float | None = None,
    points: int = _POINTS,
) -> InterestYear:
    """What it costs to let returns deduct interest above ``limit`` dollars a year.

    ``law`` and ``cap`` are one year's tax law and its cap on state and local taxes.
    ``income_growth`` and ``return_growth`` are over 2023. With ``worth_at_most`` only what a
    return saves above that share of its interest counts.
    """
    who = returns_of_2023()
    law = law.of(who.status)
    income = who.income * income_growth
    chance = fitted_column("interest_chance")
    middle = fitted_column("interest_middle") * income_growth
    laid_out = who_itemizes(law, who, income, cap, return_growth=return_growth)
    position, weight = np.polynomial.legendre.leggauss(points)

    cost = returns = deducted = 0.0
    for low, high, steps in (
        (laid_out.take_standard, laid_out.would_take_standard, 4),
        (laid_out.would_take_standard, np.ones_like(laid_out.take_standard), 8),
    ):
        others, group = other_deductions(who, laid_out, low, high, steps)
        group = group * chance
        with_interest, _ = income_tax(
            law,
            who,
            income,
            taxes=laid_out.allowed,
            others=others,
            beside_standard=laid_out.gifts_beside,
        )
        # The list that the interest is a part of has all gifts in it.
        share_below = _share_below(others + laid_out.gifts_lost, middle)
        returns += float(group.sum())
        for rank, part in zip((position + 1.0) / 2.0, weight / 2.0, strict=True):
            interest = _interest_at(rank, share_below, middle)
            lost = np.maximum(interest - limit, 0.0)
            without, _ = income_tax(
                law,
                who,
                income,
                taxes=laid_out.allowed,
                others=np.maximum(others - lost, 0.0),
                beside_standard=laid_out.gifts_beside,
            )
            saved = without - with_interest
            if worth_at_most is not None:
                saved = np.maximum(saved - worth_at_most * lost, 0.0)
            cost += part * float((group * saved).sum())
            deducted += part * float((group * interest).sum())
    return InterestYear(
        cost=float(cost) / 1e9, returns=returns / 1e6, interest=float(deducted) / 1e9
    )


def interest_deduction_in(
    year: int,
    cap: SaltCapYear | None,
    *,
    limit: float = 0.0,
    worth_at_most: float | None = None,
    incomes: str | None = None,
    law: RestOfLaw = RestOfLaw.TODAY,
) -> InterestYear:
    """The deduction above a limit in one tax year, on the incomes of one CBO projection.

    ``limit`` and ``worth_at_most`` are read as in :func:`price_interest`, and the other
    arguments as in :func:`fiscal_model.salt_itemizers.deduction_in`.
    """
    incomes = incomes or current_edition()
    law_from = current_edition() if law.is_todays else incomes
    return _interest_deduction(year, cap, limit, worth_at_most, incomes, law, law_from)


@lru_cache(maxsize=1024)
def _interest_deduction(
    year: int,
    cap: SaltCapYear | None,
    limit: float,
    worth_at_most: float | None,
    incomes: str,
    law: RestOfLaw,
    law_from: str,
) -> InterestYear:
    income_growth, return_growth = growth_since_2023(incomes, year)
    return price_interest(
        law_in(year, law_from, law),
        cap,
        income_growth=income_growth,
        return_growth=return_growth,
        limit=limit,
        worth_at_most=worth_at_most,
    )
