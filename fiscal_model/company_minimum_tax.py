"""
The 15% minimum tax on large companies (CAMT), and what it brings in under today's law.

Since 2023 a company whose profits average more than $1 billion a year pays at least 15% of the
profit it reports to its shareholders, after some adjustments. Ending the tax costs what it would
have brought in.

What is known
-------------
The IRS has counted one year. For tax year 2023 companies reported $5.4 billion of this tax
(``data_files/corporate/minimum_tax_2023.csv``), and some small ones did so by mistake. When
Congress passed it, the Joint Committee on Taxation expected $34.7 billion in the first fiscal year
and $222.2 billion over 2022 to 2031. The Treasury expected about $250 billion over 2025 to 2034 in
September 2024. Both are scores of the tax, made before these returns had been counted, and set
nothing here.

Every other year
----------------
The tax stays the same share of companies' profits as in 2023, and CBO projects the profits. That
the share stays is an assumption. What companies print in their annual reports does not show a
rise: $1.09 billion for 2023, $1.14 billion for 2024 and $0.97 billion for 2025, from the seven to
nine that print an amount (Ethington, Hoopes and Thornock, Tax Policy Network, July 13, 2026).

CBO's profits are for fiscal years. A tax year takes three quarters of its own fiscal year and a
quarter of the next. Three quarters of a year's tax arrive in the fiscal year with the same number,
as for the corporate rate.

What is left out
----------------
- What a company pays can be taken off its regular tax in later years. The IRS has not counted a
  year with such a credit, so none is here, and ending the tax costs less than this says.
- The 2025 law lets companies write off research at once. That lowers their regular tax and brings
  more of them under this one.
- Treasury notices of 2025 and 2026 eased the tax. They came after the year that the IRS counted.

The plan with its sources is ``planning/lanes/REVIEW_last_typed_amounts.md``.
"""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path

from .cbo_baseline_data import economic_tables, series
from .corporate import ESTIMATED_PAYMENT_SAME_FY_SHARE
from .edition import EDITIONS, current_edition

DATA_PATH = Path(__file__).resolve().parent / "data_files" / "corporate" / "minimum_tax_2023.csv"

#: The first tax year of the minimum tax, and the only one that the IRS has counted.
FIRST_TAX_YEAR = 2023


@cache
def amounts_of_2023() -> dict[str, float]:
    """The lines of the two IRS documents, in billions of dollars."""
    with DATA_PATH.open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return {row["line"]: float(row["amount_thousands"]) / 1e6 for row in rows}


def tax_of_2023() -> float:
    """What companies reported on their returns for tax year 2023, in billions of dollars."""
    return amounts_of_2023()["table_11"]


def company_profits(tax_year: int, edition: str | None = None) -> float:
    """Companies' profits in a calendar year, from two of CBO's fiscal years, in billions."""
    table = economic_tables()[edition or current_edition()]["corporate_profits"]
    this, following = series(table, tax_year, 2)
    return float(0.75 * this + 0.25 * following)


def share_of_profits(edition: str | None = None) -> float:
    """The tax of 2023 as a share of that year's profits.

    Each projection's tables open three years before it does, so the one after February 2026 will
    not have 2023. The newest one that has it stands in.
    """
    for name in (edition or current_edition(), *reversed(EDITIONS)):
        if FIRST_TAX_YEAR in economic_tables()[name]["corporate_profits"]:
            return tax_of_2023() / company_profits(FIRST_TAX_YEAR, name)
    raise KeyError("no projection of CBO's on file has companies' profits of 2023")


def owed(tax_year: int, edition: str | None = None) -> float:
    """The minimum tax for one tax year, in billions of dollars."""
    if tax_year < FIRST_TAX_YEAR:
        return 0.0
    return share_of_profits(edition) * company_profits(tax_year, edition)


def receipts(
    fiscal_year: int, *, from_tax_year: int = FIRST_TAX_YEAR, edition: str | None = None
) -> float:
    """What the tax on ``from_tax_year`` and the years after it brings in during one fiscal year."""
    same_year = ESTIMATED_PAYMENT_SAME_FY_SHARE
    parts = ((fiscal_year, same_year), (fiscal_year - 1, 1.0 - same_year))
    return sum(share * owed(year, edition) for year, share in parts if year >= from_tax_year)
