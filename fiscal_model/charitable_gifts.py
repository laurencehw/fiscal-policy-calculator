"""
What the deduction for gifts to charity is worth, and what a limit on its worth raises.

``salt_itemizers`` has the tax returns of 2023 and works out who itemizes under each year's law.
Gifts are one of the "other deductions" there. This module says how much of them they are.

How it works
------------
1. The IRS says how many itemizers of each income class deduct gifts, and how much. That share of
   every group of a class gives. Their gifts are the same part of their other deductions as in the
   class.
2. Nobody deducts gifts of more than 60% of their income, as the law says. The distribution of
   deductions behind the returns has such a long tail that it gives some of the highest incomes
   more than that. :func:`lists_of_itemizers` cuts those lists and raises the others of the same
   group, so that the number of itemizers and the total of their lists stay the same.
3. Gifts come off after the other deductions. What a part of them saves is the tax of the itemized
   return before it less the tax after it.
4. A limit on what a dollar of gifts may save takes what is above it. The gifts are cut where the
   return's income leaves the brackets above the limit, and the part that saves less gives nothing
   back. A return switches to the standard deduction where that is cheaper then.
5. Where the last dollar saves more than the limit it costs more to give than today, and people
   give less. Each deducted dollar that is not given is taxed at the limit's rate, and nobody pays
   more than with the standard deduction.

What it leaves out
------------------
* Gains are a fixed share of the income of a class. Somebody who lives on gains alone saves 20
  cents on a dollar of gifts, and a limit above that takes nothing from them.
* The lower limits on gifts of shares and on gifts to private foundations.
* The deduction for gifts of people who take the standard deduction stays as it is.
* A group of returns has one average for the floor under gifts and for the gifts that count beside
  the standard deduction. That adds 45,000 returns in 2026, and 0.1% to the amount.
* The ceiling also cuts the lists of the people who give nothing. Without that, ending all itemized
  deductions would raise 0.9% more.

The plan, the ranges, and the check against the Joint Committee's costs are in
``planning/lanes/REVIEW_gift_limit.md``.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from functools import lru_cache
from typing import TYPE_CHECKING, NamedTuple

import numpy as np
from scipy.special import ndtr, ndtri

from .data.irs_soi import IRSSOIData
from .edition import current_edition
from .salt_itemizers import (
    FIT_YEAR,
    RestOfLaw,
    Returns,
    WhoItemizes,
    YearLaw,
    both_taxes,
    by_group,
    class_floors,
    income_tax,
    law_in,
    returns_of,
    who_itemizes,
)
from .tax_expenditure_distributions import load_deduction_distribution

if TYPE_CHECKING:
    from .tax_expenditures_core import SaltCapYear

#: Cash gifts can be deducted up to this share of adjusted gross income, 26 U.S.C. 170(b)(1)(G).
#: The limits for shares and for gifts to private foundations are lower.
GIFTS_AT_MOST = 0.60

#: How much less people give, in percent, where giving costs them one percent more. The middle
#: value of Congressional Research Service, R40518, "Charitable Contributions: The Itemized
#: Deduction Cap and Other FY2011 Budget Options", p. 27, which is on a limit of 28%. Its table 3
#: (p. 9) has 0.1 and 0.79 as the low and the high one.
GIVING_FALLS_BY = 0.5

#: Points at which the lists of one group are read: where only the state and local taxes make a
#: return itemize, above that, and at the ceiling.
_POINTS = (4, 16, 1)


class GiftYear(NamedTuple):
    """A limit on the worth of gifts in one tax year, in billions of dollars and millions of returns."""

    #: What the limit takes from the gifts that are made today.
    taken: float
    #: The tax on the gifts that are no longer made.
    response: float
    #: Returns that pay more.
    returns: float
    #: Gifts of the people who itemize, and the part of them that they deduct.
    given: float
    deducted: float
    #: How much less is given.
    less_given: float


@lru_cache(maxsize=1)
def gifts_over_lists() -> tuple[np.ndarray, np.ndarray]:
    """Floors of the IRS's income classes, and gifts over all deductions but taxes in each."""
    itemized = IRSSOIData().get_itemized_deductions(FIT_YEAR)
    floors = np.array(sorted(set(class_floors())))
    other = np.array([itemized[floor] for floor in floors])
    gifts = np.zeros(len(floors))
    for item, total, sign in (("salt_limited", other, -1.0), ("charitable", gifts, 1.0)):
        # This table has finer classes than the one with all deductions.
        for part in load_deduction_distribution(item).brackets:
            if part.agi_lower >= floors[0]:
                place = int(np.searchsorted(floors, part.agi_lower, side="right")) - 1
                total[place] += sign * part.amount_billions * 1e9
    return floors, gifts / other


def part_that_is_gifts(who: Returns) -> np.ndarray:
    """Which part of their list the people who give have in gifts, for each group of returns."""
    floors, share = gifts_over_lists()
    of_class = share[np.searchsorted(floors, np.array(class_floors()))]
    return np.minimum(by_group(of_class) / who.gift_chance, 1.0)


def _raised_by(
    laid_out: WhoItemizes, spread: np.ndarray, ceiling: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """``(by how much lists rise, the rank from which they stand at the ceiling)``.

    The lists of the itemizers add up to the same total as without the ceiling.
    """
    itemizes_from = ndtri(laid_out.take_standard)
    average = np.exp(laid_out.log_others + spread**2 / 2.0)
    total = average * ndtr(spread - itemizes_from)
    low, high = np.zeros_like(average), np.full_like(average, 20.0)
    with np.errstate(divide="ignore"):
        from_center = np.log(ceiling) - laid_out.log_others
    for _ in range(50):
        raised = (low + high) / 2.0
        reached = np.maximum((from_center - raised) / spread, itemizes_from)
        below = np.exp(raised) * average * (ndtr(reached - spread) - ndtr(itemizes_from - spread))
        enough = below + ceiling * ndtr(-reached) >= total
        low, high = np.where(enough, low, raised), np.where(enough, raised, high)
    return np.exp(high), ndtr(np.maximum((from_center - high) / spread, itemizes_from))


def lists_of_itemizers(
    who: Returns, laid_out: WhoItemizes, income: np.ndarray
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """``(other deductions, returns)`` of the people who itemize, none with gifts above the ceiling.

    Gifts are in the deductions without the part under the floor.
    """
    ceiling = GIFTS_AT_MOST * income / part_that_is_gifts(who)
    raised, reached = _raised_by(laid_out, who.others_spread, ceiling)
    itemizes, without_taxes = laid_out.take_standard, laid_out.would_take_standard
    edges = (itemizes, np.minimum(without_taxes, reached), reached, np.ones_like(reached))
    for low, high, points in zip(edges[:-1], edges[1:], _POINTS, strict=True):
        position, weight = np.polynomial.legendre.leggauss(points)
        rank = np.clip(low + (high - low) * (position + 1.0) / 2.0, 1e-15, 1.0 - 1e-15)
        others = raised * np.exp(laid_out.log_others + who.others_spread * ndtri(rank))
        others = np.minimum(others, ceiling)
        yield (
            np.maximum(others - laid_out.gifts_lost, 0.0),
            laid_out.returns * (high - low) * weight / 2.0,
        )


def price_gifts(
    law: YearLaw, who: Returns, cap: SaltCapYear | None, *, worth_at_most: float = 0.0
) -> GiftYear:
    """What a limit on the worth of gifts raises. A limit of zero ends their deduction.

    ``law``, ``who`` and ``cap`` are one year's tax law, its returns and its cap on state and
    local taxes. ``worth_at_most`` is the most that a deducted dollar of gifts may save. The
    limit counts dollar by dollar, as it was proposed: gifts come off after the other
    deductions, and a dollar that saves less gives nothing back for one that saves more.
    """
    law, income = law.of(who.status), who.income
    part, floor = part_that_is_gifts(who), law.gift_floor * income
    laid_out = who_itemizes(law, who, income, cap)
    with_standard, _ = income_tax(
        law, who, income, taxes=0.0, others=0.0, beside_standard=laid_out.gifts_beside
    )

    nothing = np.zeros_like(law.standard_deduction)
    itemized_only = replace(law, standard_deduction=nothing, age_amount_growth=nothing)
    above_the_limit = [i for i, rate in enumerate(law.rates) if rate > worth_at_most]
    line = law.brackets[above_the_limit[0]] if above_the_limit else np.inf

    def tax(others: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The income above the limit's brackets, and the tax."""
        ordinary, regular, minimum = both_taxes(
            itemized_only, who, income, taxes=laid_out.allowed, others=others
        )
        return np.maximum(ordinary - line, 0.0), np.maximum(regular, minimum)

    sums = np.zeros(6)
    for others, group in lists_of_itemizers(who, laid_out, income):
        group = group * who.gift_chance
        given = part * (others + laid_out.gifts_lost)
        deducted = np.maximum(given - floor, 0.0)
        without_gifts, above = np.maximum(others - deducted, 0.0), np.zeros_like(others)
        in_reach, today = tax(without_gifts)
        so_far = np.zeros_like(others)
        # Twice, because in the top bracket a dollar takes off less than a dollar of income.
        for everything in (False, False, True):
            up_to = deducted if everything else np.minimum(so_far + in_reach, deducted)
            before = today
            in_reach, today = tax(without_gifts + up_to)
            above += np.maximum(before - today - worth_at_most * (up_to - so_far), 0.0)
            so_far = up_to
        at_most = np.maximum(with_standard - today, 0.0)
        taken = np.minimum(above, at_most)
        last_dollar = (today - tax(others + 100.0)[1]) / 100.0
        dearer = np.maximum(last_dollar - worth_at_most, 0.0) / (1.0 - last_dollar)
        less = GIVING_FALLS_BY * np.where(taken > 1.0, dearer, 0.0) * given
        # Gifts under the floor save nothing, nor do any where the standard deduction is cheaper.
        on_less = worth_at_most * np.minimum(less, deducted)
        response = np.minimum(above + on_less, at_most) - taken
        for i, each in enumerate(
            (taken, response, 1e3 * (taken > 1.0), given, deducted, less)
        ):
            sums[i] += float((group * each).sum())
    return GiftYear(*(sums / 1e9))


def gift_deduction_in(
    year: int,
    cap: SaltCapYear | None,
    *,
    worth_at_most: float = 0.0,
    incomes: str | None = None,
    law: RestOfLaw = RestOfLaw.TODAY,
) -> GiftYear:
    """:func:`price_gifts` in one tax year, on the incomes of one CBO projection.

    The other arguments are read as in :func:`fiscal_model.salt_itemizers.deduction_in`.
    """
    incomes = incomes or current_edition()
    law_from = current_edition() if law.is_todays else incomes
    return _gift_deduction(year, cap, worth_at_most, incomes, law, law_from)


@lru_cache(maxsize=1024)
def _gift_deduction(
    year: int,
    cap: SaltCapYear | None,
    worth_at_most: float,
    incomes: str,
    law: RestOfLaw,
    law_from: str,
) -> GiftYear:
    return price_gifts(
        law_in(year, law_from, law), returns_of(incomes, year), cap, worth_at_most=worth_at_most
    )


__all__ = [
    "GIFTS_AT_MOST",
    "GIVING_FALLS_BY",
    "GiftYear",
    "gift_deduction_in",
    "gifts_over_lists",
    "lists_of_itemizers",
    "part_that_is_gifts",
    "price_gifts",
]
