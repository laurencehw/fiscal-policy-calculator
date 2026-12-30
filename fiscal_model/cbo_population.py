"""
How many children and adults CBO expects in each year, by the ages the taxes use.

The tables are CBO's civilian noninstitutional population of January 2026
(``scripts/fetch_cbo_population.py``). CBO updates it on a schedule of its own, so
it does not follow ``LIVE_EDITION``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

FOLDER = Path(__file__).parent / "data_files" / "cbo_population"


@dataclass(frozen=True)
class Children:
    """Children in one year, in persons."""

    under_1: int
    #: Includes the children under 1.
    under_6: int
    age_6_to_16: int
    age_17: int


@dataclass(frozen=True)
class Adults:
    """Adults in one year, in persons."""

    age_18_to_64: int
    age_65_and_over: int


@cache
def _table(name: str) -> dict[int, dict[str, int]]:
    with (FOLDER / name).open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        counted = [{column: int(count) for column, count in row.items()} for row in rows]
    return {row.pop("year"): row for row in counted}


def _in(name: str, year: int) -> dict[str, int]:
    try:
        return _table(name)[year]
    except KeyError:
        raise ValueError(f"CBO's population projection does not cover {year}") from None


def children(year: int) -> Children:
    """CBO's number of children in ``year``."""
    return Children(**_in("children.csv", year))


def adults(year: int) -> Adults:
    """CBO's number of adults in ``year``."""
    return Adults(**_in("adults.csv", year))


__all__ = ["Adults", "Children", "adults", "children"]
