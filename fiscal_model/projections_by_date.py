"""
GDP, wages, capital gains and consumer prices as CBO projected them on different days.

A published score rests on the projection its authors had. CBO's options of 2018, 2020 and
2022 are older than the projections whose income detail and tax parameters are on file. A
comparison with them takes the amount on file and moves it by what the older projection
expected::

    amount(P, y) = on_file(y) * [X_P(y) / X_P(h)] / [X(y) / X(h)]

``P`` is the older projection, ``h`` the last year that was history when it was made, and
``X`` is GDP for incomes, wages for a payroll tax and consumer prices for the dollar amounts
in the law. Growth is counted from ``h``, so what was later corrected in the past does not
enter.

Capital gains rise and fall on their own, so an older projection gives its own amounts
(:func:`gains_of`).

The projections on file also say how much of all covered earnings is below the Social Security
maximum (:func:`share_below_maximum`), which prices the taxes on pay above it.

The table is written by ``scripts/build_projections_by_date.py``, which names every source.
Plans: ``planning/lanes/REVIEW_older_projections.md``, ``REVIEW_pay_above_maximum.md`` and
``REVIEW_gains_on_cbo_path.md``.
"""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data_files" / "cbo_baseline" / "cbo_projections_by_date.csv"

#: The projections that are older than the ones on file, each with the last year that was
#: history when CBO made it.
LAST_COMPLETED_YEAR = {
    "cbo_apr_2018": 2017,
    "cbo_sep_2020": 2019,
    "cbo_feb_2021": 2020,
    "cbo_jul_2021": 2020,
    "cbo_may_2022": 2021,
}

#: What an older projection is measured against: CBO's income detail and tax parameters of
#: June 2024, and its wages of February 2024.
ON_FILE = "cbo_jun_2024"
WAGES_ON_FILE = "cbo_feb_2024"

#: Of the projection of September 2020 only the gains of 2021 are known, and that CBO let them
#: return step by step to their usual share of GDP by 2030 (publication 56517, p. 23). The share is
#: the one in percent with which the projections of January 2020 and February 2021 both end. That it
#: moves there in a straight line is an assumption.
GAINS_BACK_TO_USUAL = {"cbo_sep_2020": 2030}
USUAL_GAINS_SHARE = 3.55


class ProjectionError(KeyError):
    """A projection or a year that is not on file."""


@cache
def _table() -> dict[tuple[str, str], dict[int, float]]:
    table: dict[tuple[str, str], dict[int, float]] = {}
    with DATA_FILE.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(line for line in handle if not line.startswith("#")):
            path = table.setdefault((row["vintage"], row["variable"]), {})
            path[int(row["year"])] = float(row["value"])
    return table


def _read(projection: str, variable: str) -> dict[int, float]:
    try:
        return _table()[projection, variable]
    except KeyError:
        raise ProjectionError(f"no {variable} on file for the projection {projection!r}") from None


@cache
def _gdp(projection: str) -> dict[int, float]:
    """GDP by calendar year. Only the growth between two years has a meaning.

    Two projections print it by fiscal year, with calendar-year growth for the first years.
    A later year then grows with three quarters of the growth in its own fiscal year and one
    quarter of the growth in the next.
    """
    if (projection, "gdp") in _table():
        return _read(projection, "gdp")
    fiscal = _read(projection, "gdp_fiscal")
    printed = _read(projection, "gdp_growth")

    def growth(year: int) -> float:
        if year in printed:
            return printed[year] / 100
        own = fiscal[year] / fiscal[year - 1] - 1
        return own if year + 1 not in fiscal else 0.75 * own + 0.25 * (fiscal[year + 1] / fiscal[year] - 1)

    level = {min(printed) - 1: 1.0}
    for year in range(min(printed), max(fiscal) + 1):
        level[year] = level[year - 1] * (1 + growth(year))
    return level


@cache
def consumer_prices(projection: str) -> dict[int, float]:
    """Consumer prices by calendar year. Only the growth between two years has a meaning."""
    return _index(projection, "prices", "price_growth")


def gdp_prices(projection: str) -> dict[int, float]:
    """The GDP price index by calendar year. Only the growth between two years has a meaning."""
    return _index(projection, "gdp_prices", "gdp_price_growth")


def _index(projection: str, printed: str, its_growth: str) -> dict[int, float]:
    """The index where CBO printed it, and otherwise one built from its yearly growth."""
    if (projection, printed) in _table():
        return _read(projection, printed)
    growth = _read(projection, its_growth)
    level = {min(growth) - 1: 1.0}
    for year in sorted(growth):
        level[year] = level[year - 1] * (1 + growth[year] / 100)
    return level


def _growth(path: dict[int, float], projection: str, year: int) -> float:
    start = LAST_COMPLETED_YEAR[projection]
    if year not in path or start not in path:
        raise ProjectionError(f"{projection} has no growth from {start} to {year} on file")
    return path[year] / path[start]


def income_factor(projection: str, year: int) -> float:
    """Incomes of ``year`` in an older projection, over the ones on file. Follows GDP."""
    then = _growth(_gdp(projection), projection, year)
    return then / _growth(_gdp(ON_FILE), projection, year)


def law_factor(projection: str, year: int, year_read: int) -> float:
    """A dollar amount in the law of ``year`` under an older projection, over the one on file.

    The law raises such an amount with the prices of the year before. ``year_read`` is the year
    whose amount was read, which is another one where ``year`` is not on file.
    """
    then = _growth(consumer_prices(projection), projection, year - 1)
    return then / _growth(consumer_prices(ON_FILE), projection, year_read - 1)


@cache
def net_gains(projection: str) -> dict[int, float]:
    """Net capital gains by calendar year in one projection, in billions of dollars."""
    known = _read(projection, "net_capital_gains")
    if projection not in GAINS_BACK_TO_USUAL:
        return known
    ((first, amount),) = known.items()
    last = GAINS_BACK_TO_USUAL[projection]
    index = _gdp(projection)
    # A fiscal year has one quarter of the calendar year before and three of its own.
    in_fiscal_year = 0.25 * index[first - 1] + 0.75 * index[first]
    dollars = _read(projection, "gdp_fiscal")[first] / in_fiscal_year
    share = amount / (dollars * index[first])
    step = (USUAL_GAINS_SHARE / 100 - share) / (last - first)
    return {
        year: (share + step * (year - first)) * dollars * index[year]
        for year in range(first, last + 1)
    }


def has_gains(projection: str) -> bool:
    """Whether an older projection's capital gains are on file. Those of July 2021 are not."""
    return projection in LAST_COMPLETED_YEAR and (projection, "net_capital_gains") in _table()


def gains_of(projection: str, year: int) -> float:
    """Net capital gains of ``year`` in one projection of this file, in billions of dollars."""
    path = net_gains(projection)
    if year not in path:
        raise ProjectionError(f"{projection} has no gains of {year} on file")
    return path[year]


def gdp_history_ratio(from_year: int, to_year: int) -> float:
    """GDP of one calendar year over another's, both as CBO's history has them."""
    path = _gdp(ON_FILE)
    return path[to_year] / path[from_year]


@cache
def wages(projection: str) -> dict[int, float]:
    """Wages and salaries by fiscal year, in billions of dollars.

    A projection on file has them itself. An older one gives the growth, and the level is
    history's in the last year that was completed then.
    """
    if projection not in LAST_COMPLETED_YEAR:
        return _read(projection, "wages_fiscal")
    if (projection, "wages_fiscal") in _table():
        path = _read(projection, "wages_fiscal")
    else:
        share = _read(projection, "wages_share_of_gdp")
        gdp = _read(projection, "gdp_fiscal")
        path = {year: gdp[year] * share[year] / 100 for year in gdp}
    history = _read(WAGES_ON_FILE, "wages_fiscal")
    start = LAST_COMPLETED_YEAR[projection]
    return {
        year: history[year] if year <= start else history[start] * path[year] / path[start]
        for year in sorted({*path, *(y for y in history if y <= start)})
    }


def calendar_wages(projection: str) -> dict[int, float]:
    """Wages and salaries by calendar year, in billions. For the projections on file."""
    return _read(projection, "wages_calendar")


def wages_in_2023(projection: str) -> float:
    """Wages and salaries of calendar year 2023, in billions of dollars."""
    source = WAGES_ON_FILE if projection in LAST_COMPLETED_YEAR else projection
    return calendar_wages(source)[2023]


@cache
def share_below_maximum(projection: str) -> dict[int, float]:
    """The part of covered earnings below the Social Security maximum, by calendar year.

    CBO prints it with its long-term projections, for the past and for thirty years ahead.
    The self-employed are in it.
    """
    return {
        year: percent / 100 for year, percent in _read(projection, "share_below_maximum").items()
    }


__all__ = [
    "LAST_COMPLETED_YEAR",
    "ProjectionError",
    "calendar_wages",
    "consumer_prices",
    "gains_of",
    "gdp_history_ratio",
    "gdp_prices",
    "has_gains",
    "income_factor",
    "law_factor",
    "net_gains",
    "share_below_maximum",
    "wages",
    "wages_in_2023",
]
