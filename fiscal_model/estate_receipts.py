"""
Estate tax proposals priced from CBO's own receipts.

CBO projects what the estate and gift taxes collect on the law in force. A
proposal's starting point is therefore CBO's own figure, and everything above
the exemption in force is already inside it. What CBO does not publish is how
much wealth lies between that exemption and a lower one. That part comes from
the Tax Policy Center's counts of taxable estates at several exemptions.

The arithmetic
--------------
Let ``R`` be CBO's receipts, ``E0`` the exemption in force, ``f`` the share of
the top-rate tax the IRS collects (:attr:`SOIEstateAnchor.effective_rate_factor`)
and ``X(E)`` the total by which estates exceed ``E``. The amount taxed above an
exemption ``E`` is

* ``R / (0.40 f) * X(E) / X(E0)`` when ``E`` is at or above ``E0``, and
* ``R / (0.40 f) + X(E) - X(E0)`` when ``E`` is below it,

and a proposal collects ``f`` times its rate times that amount, summed over its
rate steps. A repeal collects nothing, so it loses exactly ``R``.

Receipts arrive one fiscal year after the death.

Limits
------
Portability between spouses, state death taxes, trusts and valuation rules are
left out. On the counts alone, the July 2025 law's higher exemption costs less
than CBO and JCT say it does, so the wealth between about $7 million and
$15 million is probably understated, and a lower exemption's score with it.
See ``planning/lanes/REVIEW_todays_law.md``.
"""

from __future__ import annotations

import csv
import itertools
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .cbo_revenue_detail import series
from .cbo_tax_parameters import parameter
from .edition import current_edition
from .estate import (
    CURRENT_ESTATE_TAX_RATE,
    ESTATE_BASE_GROWTH_RATE,
    ESTATE_LAW_BEFORE_2025_ACT,
    ESTATE_LAW_CURRENT,
    ESTATE_RECEIPTS_LAG_YEARS,
    soi_estate_anchor,
)

COUNTS_PATH = (
    Path(__file__).resolve().parent
    / "data_files" / "estate" / "tpc_taxable_estates_2026.csv"
)

#: Year of death the counts describe.
COUNTS_YEAR = 2026

RECEIPTS_SERIES = "rev_estate_gift"

#: Exemptions by year of death, from the IRS's own table:
#: https://www.irs.gov/businesses/small-businesses-self-employed/estate-tax
PUBLISHED_EXEMPTIONS: dict[int, float] = {
    2022: 12_060_000.0,
    2023: 12_920_000.0,
    2024: 13_610_000.0,
    2025: 13_990_000.0,
    2026: 15_000_000.0,
    2027: 15_480_000.0,
}


@dataclass(frozen=True)
class StartingLaw:
    """The law a proposal changes, and CBO's receipts under it."""

    #: Last year whose exemption is published. Later ones follow the chained CPI
    #: of the edition in use.
    last_published_exemption: int
    #: Editions to read receipts from. A later one fills years the first lacks.
    #: Without any, receipts come from the edition in use.
    receipts_vintages: tuple[str, ...] = ()
    #: What the exemption is multiplied by after that year.
    then_scaled_by: float = 1.0

    def exemption(self, year: int, *, kept: bool = False) -> float:
        """The exemption for a death in ``year``, dollars.

        ``kept`` leaves out the fall after the last published year, so that only prices
        move it.
        """
        last = self.last_published_exemption
        if year <= last:
            return PUBLISHED_EXEMPTIONS[year]
        # Indexing uses the price level of the year before (sec. 1(f)(3)).
        prices = _chained_cpi(year - 1) / _chained_cpi(last - 1)
        return PUBLISHED_EXEMPTIONS[last] * (1.0 if kept else self.then_scaled_by) * prices

    def editions(self) -> tuple[str, ...]:
        """The projections to read receipts from. The one in use comes first if it is named."""
        in_use = current_edition()
        named = self.receipts_vintages or (in_use,)
        return tuple(sorted(named, key=lambda edition: edition != in_use))

    def receipts(self, fiscal_year: int) -> float:
        """CBO's estate and gift receipts in one fiscal year, $ billions."""
        for vintage in self.editions():
            projected = series(vintage, RECEIPTS_SERIES)
            if fiscal_year in projected:
                return projected[fiscal_year]
        longest = max(
            (series(vintage, RECEIPTS_SERIES) for vintage in self.receipts_vintages),
            key=max,
            default={},
        )
        if longest and fiscal_year > max(longest):
            # The law has ended, so no later projection will cover the year. The receipts keep
            # their average growth over the last three years there are.
            last = max(longest)
            growth = (longest[last] / longest[last - 3]) ** (1 / 3)
            return longest[last] * growth ** (fiscal_year - last)
        raise ValueError(f"CBO's receipts do not cover fiscal year {fiscal_year}")


STARTING_LAWS: dict[str, StartingLaw] = {
    ESTATE_LAW_CURRENT: StartingLaw(last_published_exemption=2027),
    # The doubled exemption was due to halve after 2025. The January 2025
    # projection starts in FY2024; the June 2024 one has the FY2023 actual.
    ESTATE_LAW_BEFORE_2025_ACT: StartingLaw(
        receipts_vintages=("cbo_jan_2025", "cbo_feb_2024"),
        last_published_exemption=2025,
        then_scaled_by=0.5,
    ),
}


def _chained_cpi(year: int) -> float:
    value = parameter(current_edition(), "tp_c_cpi_u", year)
    if value is None:
        raise ValueError(f"CBO's price path does not cover {year}")
    return float(value)


@cache
def taxable_estate_counts(use: str = "point") -> tuple[tuple[float, float], ...]:
    """``(exemption in dollars, taxable estates)`` for deaths in 2026, ascending."""
    with COUNTS_PATH.open(encoding="utf-8") as fh:
        rows = csv.DictReader(line for line in fh if not line.startswith("#"))
        return tuple(
            sorted(
                (float(row["exemption_usd"]), float(row["taxable_estates"]))
                for row in rows
                if row["use"] == use
            )
        )


def _tail_exponent() -> float:
    """Pareto exponent above the highest count, from the IRS mean excess."""
    return 1.0 + 1.0 / soi_estate_anchor().mean_excess_ratio


@cache
def _segments() -> tuple[tuple[float, float, float], ...]:
    """``(lower end, count there, exponent above it)``, lowest first."""
    points = taxable_estate_counts()
    between = [
        (low, count, math.log(count / next_count) / math.log(high / low))
        for (low, count), (high, next_count) in itertools.pairwise(points)
    ]
    return (*between, (*points[-1], _tail_exponent()))


def _scale(year: int) -> float:
    """How much larger estates are in ``year`` than in the counts' year."""
    return (1.0 + ESTATE_BASE_GROWTH_RATE) ** (year - COUNTS_YEAR)


def _in_counts_year(exemption: float, year: int) -> float:
    lowest = taxable_estate_counts()[0][0]
    level = exemption / _scale(year)
    if level < lowest:
        raise ValueError(
            f"The counts start at an exemption of ${lowest:,.0f}, and "
            f"${exemption:,.0f} in {year} is below that"
        )
    return level


def taxable_estates(exemption: float, year: int) -> float:
    """Estates of people who die in ``year`` that exceed ``exemption``."""
    level = _in_counts_year(exemption, year)
    low, count, exponent = [s for s in _segments() if s[0] <= level][-1]
    return count * (level / low) ** -exponent


def wealth_above(exemption: float, year: int) -> float:
    """Total by which those estates exceed ``exemption``, $ billions.

    The count is integrated over every higher exemption: an estate worth ``B``
    is counted at each exemption between ``exemption`` and ``B``, so it adds
    ``B - exemption``.
    """
    if math.isinf(exemption):
        return 0.0
    level = _in_counts_year(exemption, year)
    segments = _segments()
    tops = [low for low, _count, _exponent in segments[1:]] + [math.inf]
    total = 0.0
    for (low, count, exponent), top in zip(segments, tops, strict=True):
        if top <= level:
            continue
        start = max(level, low)
        there = count * (start / low) ** -exponent
        power = 1.0 - exponent
        reach = 0.0 if math.isinf(top) else (top / start) ** power
        total += there * start * (reach - 1.0) / power
    return total * _scale(year) / 1e9


def rate_steps(
    schedule: tuple[tuple[float, float], ...],
) -> list[tuple[float, float]]:
    """Marginal rates as additions: ``45% then 50%`` becomes ``45%, then 5% more``."""
    steps = []
    previous = 0.0
    for floor, rate in sorted(schedule):
        steps.append((floor, rate - previous))
        previous = rate
    return steps


def average_rate(schedule: tuple[tuple[float, float], ...], year: int) -> float:
    """The schedule's average rate on wealth above its first floor."""
    if len(schedule) == 1:
        return schedule[0][1]
    first = min(floor for floor, _rate in schedule)
    taxed = sum(step * wealth_above(floor, year) for floor, step in rate_steps(schedule))
    return taxed / wealth_above(first, year)


def receipts_change(
    starting_law: str,
    schedule: tuple[tuple[float, float], ...],
    fiscal_year: int,
) -> float:
    """Change in estate and gift receipts in one fiscal year, $ billions.

    ``schedule`` is the proposal's ``(floor in dollars, rate above it)`` steps,
    of which the first floor is its exemption.
    """
    law = STARTING_LAWS[starting_law]
    death_year = fiscal_year - ESTATE_RECEIPTS_LAG_YEARS
    now = law.receipts(fiscal_year)
    collected = soi_estate_anchor().effective_rate_factor
    exemption_now = law.exemption(death_year)
    above_now = wealth_above(exemption_now, death_year)
    taxed_now = now / (CURRENT_ESTATE_TAX_RATE * collected)

    def taxed_above(floor: float) -> float:
        above = wealth_above(floor, death_year)
        if floor >= exemption_now:
            return taxed_now * above / above_now
        return taxed_now + above - above_now

    after = sum(
        step * taxed_above(floor) for floor, step in rate_steps(schedule) if step
    )
    return collected * after - now
