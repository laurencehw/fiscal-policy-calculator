"""
CBO's own projection of the individual income tax base, by calendar year.

One reader for the CSV :mod:`scripts.fetch_cbo_income_detail` writes
(``cbo-data`` ``revenue_detail/annual_cy_iit_{edition}.csv``, CBO's *Revenue
Projections, by Category*). Read-only and cached.

**The first year of each edition is counted, and the later ones are projections.** The
file of February 2026 has 2022 as counted, so its 2023 is an estimate that the IRS has
since replaced with a count.

**What is wired as an amount:**

* ``rev_iit_returns_total``, ``rev_iit_agi``, ``rev_iit_taxable_income``, the seven kinds
  of income, the taxed gains and dividends and the shares of the highest incomes. The
  IRS's classes of income get them for each year (:mod:`fiscal_model.income_classes`).
  A surtax, a change of the rates on gains and the returns that might itemize
  (:mod:`fiscal_model.salt_itemizers`) all rest on those classes.
* The income in each tax bracket (``rev_iit_bracket_k``), which a change of the ordinary
  rates falls on (:mod:`fiscal_model.rate_base`). The brackets are never a growth index:
  their numbering changes meaning in CY2026 in the 2024-06 and 2025-01 editions.
* ``rev_iit_tax_amt``, the AMT that a repeal on today's law gives up
  (:mod:`fiscal_model.amt`), and ``rev_iit_ss_benefits``, the benefits that are taxed
  (:mod:`fiscal_model.tax_exemption`).

**What is wired as growth, so that the level cancels:**

* The kinds of income that a survey has move the household file
  (:mod:`fiscal_model.microsim.year_law`).
* ``rev_iit_wages`` and ``rev_iit_returns_total`` move the families of the credits
  scored on today's law (:mod:`fiscal_model.credits_current_law`).
* ``rev_iit_agi`` and ``rev_iit_returns_total`` move a typed threshold.

**What it may be used for.** Like the tax-parameter schedule, this is CBO's own
projection, transcribed; it must never be used to re-fit a constant.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data_files" / "cbo_income_detail"
DETAIL_PATH = DATA_DIR / "cbo_income_detail.csv"
PROVENANCE_PATH = DATA_DIR / "PROVENANCE.csv"

#: ``TaxPolicy.income_measure`` values mapped to the CBO series that projects
#: that base. Anything else reads taxable income, the default measure.
SERIES_BY_INCOME_MEASURE: dict[str, str] = {
    "taxable_income": "rev_iit_taxable_income",
    "agi": "rev_iit_agi",
}
DEFAULT_SERIES = "rev_iit_taxable_income"
#: The number of tax returns, in millions.
RETURNS = "rev_iit_returns_total"


def _data_lines(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.startswith("#"):
                yield line


@lru_cache(maxsize=1)
def _table() -> dict[tuple[str, str], dict[int, float]]:
    if not DETAIL_PATH.exists():
        return {}
    table: dict[tuple[str, str], dict[int, float]] = {}
    for row in csv.DictReader(_data_lines(DETAIL_PATH)):
        key = (row["vintage"], row["variable"])
        table.setdefault(key, {})[int(row["calendar_year"])] = float(row["value"])
    return table


@lru_cache(maxsize=1)
def provenance() -> dict[str, dict[str, str]]:
    """One row per vintage: the edition read and its match grade."""
    if not PROVENANCE_PATH.exists():
        return {}
    return {row["vintage"]: dict(row) for row in csv.DictReader(_data_lines(PROVENANCE_PATH))}


def series_for_income_measure(income_measure: str | None) -> str:
    """The CBO series that projects a policy's income base."""
    return SERIES_BY_INCOME_MEASURE.get(str(income_measure or ""), DEFAULT_SERIES)


def series(vintage: str, variable: str) -> dict[int, float]:
    """``{calendar_year: value}`` for one vintage and variable; empty if absent."""
    return dict(_table().get((str(vintage), str(variable)), {}))


def income_per_return_growth(vintage: str, from_year: int, to_year: int) -> float:
    """Growth of adjusted gross income per return between two years of one edition.

    A threshold in dollars is compared with what one return reports, so this is what
    carries it from one year's incomes to another's. 1.0 when the edition does not
    cover both years.
    """
    income, returns = series(vintage, "rev_iit_agi"), series(vintage, "rev_iit_returns_total")
    if not all(year in income and returns.get(year) for year in (from_year, to_year)):
        return 1.0
    return (income[to_year] / returns[to_year]) / (income[from_year] / returns[from_year])


def match_grade(vintage: str) -> str | None:
    """``exact`` or ``nearest_vintage`` for a transcribed vintage, else ``None``."""
    entry = provenance().get(str(vintage))
    return entry["match"] if entry else None
