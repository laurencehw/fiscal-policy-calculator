"""
How many children CBO expects in each year, by the ages the child credits use.

The table is CBO's civilian noninstitutional population of January 2026
(``scripts/fetch_cbo_population.py``). CBO updates it on a schedule of its own, so
it does not follow ``LIVE_EDITION``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

TABLE_PATH = Path(__file__).parent / "data_files" / "cbo_population" / "children.csv"


@dataclass(frozen=True)
class Children:
    """Children in one year, in persons."""

    under_1: int
    #: Includes the children under 1.
    under_6: int
    age_6_to_16: int
    age_17: int


@cache
def _table() -> dict[int, Children]:
    with TABLE_PATH.open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return {
            int(row.pop("year")): Children(**{name: int(count) for name, count in row.items()})
            for row in rows
        }


def children(year: int) -> Children:
    """CBO's number of children in ``year``."""
    try:
        return _table()[year]
    except KeyError:
        raise ValueError(f"CBO's population projection does not cover {year}") from None


__all__ = ["Children", "children"]
