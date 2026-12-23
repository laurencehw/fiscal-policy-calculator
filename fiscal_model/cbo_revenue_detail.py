"""
CBO's own projection of federal receipts by source, by fiscal year.

One reader for the CSV :mod:`scripts.fetch_cbo_revenue_detail` writes
(``cbo-data`` ``revenue_detail/annual_fy_{edition}.csv``, CBO's *Revenue
Projections, by Category*). Read-only and cached.

**What is wired.** ``rev_estate_gift``, by :mod:`fiscal_model.estate_receipts`,
and ``rev_corporate_income``, by :mod:`fiscal_model.foreign_income` and
:mod:`fiscal_model.corporate`. Everything else is transcribed and unread.

**What it may be used for.** Like the income detail and the tax-parameter
schedule, this is CBO's own projection, transcribed; it must never be used to
re-fit a constant.
"""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data_files" / "cbo_revenue_detail"
DETAIL_PATH = DATA_DIR / "cbo_revenue_detail.csv"
PROVENANCE_PATH = DATA_DIR / "PROVENANCE.csv"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


@cache
def _table() -> dict[tuple[str, str], dict[int, float]]:
    table: dict[tuple[str, str], dict[int, float]] = {}
    for row in _rows(DETAIL_PATH):
        key = (row["vintage"], row["variable"])
        table.setdefault(key, {})[int(row["fiscal_year"])] = float(row["value"])
    return table


@cache
def provenance() -> dict[str, dict[str, str]]:
    """One row per vintage: the edition read and its match grade."""
    return {row["vintage"]: row for row in _rows(PROVENANCE_PATH)}


def series(vintage: str, variable: str) -> dict[int, float]:
    """``{fiscal_year: $ billions}`` for one vintage and variable; empty if absent."""
    return dict(_table().get((str(vintage), str(variable)), {}))
