"""
What the alternative minimum tax (AMT) takes back from a change in the ordinary rates.

A return pays the higher of two taxes: the regular one, and the AMT with its own two rates.
When the ordinary rates go down, the regular tax of some returns falls under their AMT, and
they keep only part of the cut. When the rates go up, a return on the AMT pays nothing more
until its regular tax has caught up.

**The returns** are those that price the deduction for state and local taxes
(:mod:`fiscal_model.salt_itemizers`): the IRS tables of 2023, taken to each year with CBO's
incomes and number of returns. Each return gets the change on its own ordinary income above
the threshold, and the higher of the two taxes is taken again.

**The law** is the one behind the projection in use. The February 2026 projection has the 2025
tax law, whose larger exemption leaves almost nobody on the AMT. The projections before it have
the older law, in which the AMT comes back in 2026.

A surtax is added to both taxes, so the AMT takes nothing back from it.

Plan and checks: ``planning/lanes/REVIEW_income_tax_timing.md``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from . import cbo_income_detail, cbo_tax_parameters
from .salt_itemizers import (
    STATUSES,
    RestOfLaw,
    both_taxes,
    growth_since_2023,
    law_in,
    other_deductions,
    returns_of_2023,
    who_itemizes,
)
from .tax_expenditures_core import SaltCapBaseline, salt_cap_in_year


class Returns(NamedTuple):
    """The returns of one year that have ordinary income, in one row each."""

    #: Position in ``STATUSES``.
    status: np.ndarray
    count: np.ndarray
    #: Taxable income at the ordinary rates, in dollars.
    ordinary: np.ndarray
    #: The AMT's own calculation less the regular tax. Above zero, the return pays the AMT.
    minimum_above: np.ndarray


def law_behind(edition: str) -> tuple[RestOfLaw, SaltCapBaseline]:
    """The income tax of a projection: today's, or the one that ended the 2017 law in 2025."""
    top_rate = cbo_tax_parameters.ordinary_rate(edition, cbo_tax_parameters.BRACKET_COUNT, 2026)
    if top_rate > 0.38:
        return RestOfLaw.ACT_OF_2017_ENDS, SaltCapBaseline.LAPSED_CAP
    return RestOfLaw.TODAY, SaltCapBaseline.CURRENT_LAW


@lru_cache(maxsize=40)
def returns_in(edition: str, year: int) -> Returns:
    """The returns of a tax year under its own law, on one projection."""
    rest, cap = law_behind(edition)
    who = returns_of_2023()
    law = law_in(year, edition, rest).of(who.status)
    income_growth, return_growth = growth_since_2023(edition, year)
    income = who.income * income_growth
    laid_out = who_itemizes(
        law, who, income, salt_cap_in_year(cap, year), return_growth=return_growth
    )
    first, second = laid_out.take_standard, laid_out.would_take_standard
    columns: list[tuple[np.ndarray, ...]] = []
    # Fewer points than for the price of a deduction. For a share they are enough: twice as
    # many change no share by more than a thousandth.
    for low, high, points in (
        (np.zeros_like(first), first, 1),
        (first, second, 2),
        (second, np.ones_like(first), 4),
    ):
        others, count = other_deductions(who, laid_out, low, high, points)
        tax = both_taxes(law, who, income, taxes=laid_out.allowed, others=others)
        ordinary = np.broadcast_to(tax.ordinary, count.shape)
        kept = (count > 0.0) & (ordinary > 0.0)
        columns.append(
            (
                np.broadcast_to(who.status[:, None, None, None], count.shape)[kept],
                count[kept],
                ordinary[kept],
                np.broadcast_to(tax.minimum - tax.regular, count.shape)[kept],
            )
        )
    status, count, ordinary, above = (np.concatenate(parts) for parts in zip(*columns, strict=True))
    return Returns(
        status.astype(np.int8),
        count.astype(np.float32),
        ordinary.astype(np.float32),
        above.astype(np.float32),
    )


def years_with_returns(edition: str) -> tuple[int, int]:
    """The first and the last tax year for which a projection has its number of returns."""
    years = cbo_income_detail.series(edition, "rev_iit_returns_total")
    return min(years), max(years)


def share_after_amt(
    edition: str, year: int, changes: Iterable[tuple[float, Mapping[str, float]]]
) -> float:
    """What is left of a change in the ordinary rates, as a share.

    ``changes`` has the points that are added above each set of floors, all of them parts of
    one proposal. The floors are amounts of ordinary taxable income, one for each filing
    status, in the dollars of ``year``. A year outside the projection takes its nearest one.
    """
    first, last = years_with_returns(edition)
    returns = returns_in(edition, min(max(int(year), first), last))
    added = np.zeros_like(returns.ordinary)
    for points, floors in changes:
        floor = np.array([float(floors[status]) for status in STATUSES], dtype=np.float32)
        added += points * np.maximum(returns.ordinary - floor[returns.status], 0.0)
    before = np.maximum(returns.minimum_above, 0.0)
    after = np.maximum(returns.minimum_above - added, 0.0)
    whole = float(returns.count @ added)
    return 1.0 + float(returns.count @ (after - before)) / whole if whole else 1.0


__all__ = ["Returns", "law_behind", "returns_in", "share_after_amt", "years_with_returns"]
