#!/usr/bin/env python3
"""
Write ``data_files/irs_soi/income_by_kind.csv``: what the income of each class consists of.

A surtax reaches all the income of people with high incomes, and CBO projects every kind of
income apart. This file says how much of each kind the IRS counted in each class of income
(*Individual Income Tax Returns Complete Report*, table 1.4), for the years of the other tables
in that folder. Two or more columns of the table go into one kind where CBO has one line for them.

Like ``build_pay_by_income.py`` it reads PolicyEngine's public copy of the IRS's tables, at a
pinned commit and with its SHA-256, and writes nothing unless the copy's table 1.1 agrees with
the one on file, year by year and class by class.

Usage::

    python scripts/build_income_by_kind.py                 # fetch and write
    python scripts/build_income_by_kind.py --check         # fetch, write nothing
    python scripts/build_income_by_kind.py --source-file F # read the copy from F

Plan: planning/lanes/REVIEW_surtax_incomes_by_kind.md.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_pay_by_income import (  # noqa: E402
    REPO_COMMIT,
    SOURCE_PATH,
    by_class,
    read_source,
    same_returns_as_on_file,
)

OUT_PATH = PROJECT_ROOT / "fiscal_model" / "data_files" / "irs_soi" / "income_by_kind.csv"

YEARS = (2021, 2022, 2023)

#: For each kind, the columns of table 1.4 that are added and those that are taken off.
KINDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "wages": (("employment_income", "unemployment_compensation"), ()),
    "business": (
        (
            "business_net_profits",
            "partnership_and_s_corp_income",
            "rent_and_royalty_net_income",
            "estate_income",
        ),
        (
            "business_net_losses",
            "partnership_and_s_corp_losses",
            "rent_and_royalty_net_losses",
            "estate_losses",
        ),
    ),
    "interest": (("taxable_interest_income", "ordinary_dividends"), ("qualified_dividends",)),
    "qualified_dividends": (("qualified_dividends",), ()),
    "capital_gains": (
        ("capital_gains_gross", "capital_gains_distributions"),
        ("capital_gains_losses",),
    ),
    "pensions": (("taxable_pension_income", "ira_distributions"), ()),
    "social_security": (("taxable_social_security",), ()),
}

HEADER = f"""\
# What the income on tax returns consists of, by adjusted gross income, for 2021 to 2023.
#
# Written by scripts/build_income_by_kind.py. Do not edit it by hand.
# Read by fiscal_model/income_classes.py. Plan: planning/lanes/REVIEW_surtax_incomes_by_kind.md.
#
# Source: IRS, Statistics of Income, Individual Income Tax Returns Complete Report (Publication
#   1304), table 1.4 of each year, such as https://www.irs.gov/pub/irs-soi/23in14ar.xls
#   The IRS's work is in the public domain.
# Read from PolicyEngine's copy of the tables at commit {REPO_COMMIT},
#   https://github.com/PolicyEngine/policyengine-us-data/blob/main/{SOURCE_PATH}
#   Its table 1.1 has the same returns and incomes as the IRS's own files here, class by class.
#
# Thousands of dollars, after losses. The kinds follow the lines of CBO's projection:
#   wages                wages, salaries and unemployment benefits
#   business             sole proprietors, partnerships, S corporations, rents, royalties, estates
#   interest             taxable interest, and dividends that are not qualified
#   qualified_dividends  dividends taxed at the rates on gains
#   capital_gains        net gains and capital gain distributions
#   pensions             the taxed part of pensions and of withdrawals from retirement accounts
#   social_security      the taxed part of Social Security benefits
# Left out: farms, sales of business property, other income, and the adjustments that are taken
#   off before adjusted gross income.
# income_floor is the lowest income of the class. The first class has no income or a loss.
"""


def build(raw: bytes) -> list[list[str]]:
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    lines: list[list[str]] = []
    for year in YEARS:
        same_returns_as_on_file(rows, year)
        columns: dict[str, dict[float, float]] = {}
        for name in {name for parts in KINDS.values() for names in parts for name in names}:
            classes, total = by_class(rows, "Table 1.4", name, False, year)
            if not math.isclose(sum(classes.values()), total, rel_tol=1e-5):
                raise SystemExit(f"The classes of {name} don't add up to their total in {year}.")
            columns[name] = classes
        for floor in sorted(columns["employment_income"]):
            amounts = (
                sum(columns[name][floor] for name in added)
                - sum(columns[name][floor] for name in taken_off)
                for added, taken_off in KINDS.values()
            )
            lines.append(
                [str(year), f"{floor:.0f}", *(f"{amount / 1e3:.0f}" for amount in amounts)]
            )
    return lines


def render(rows: list[list[str]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["tax_year", "income_floor", *KINDS])
    writer.writerows(rows)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="What each class of income consists of.")
    parser.add_argument("--check", action="store_true", help="compare with the file on disk")
    parser.add_argument("--source-file", type=Path, help="read PolicyEngine's copy from here")
    args = parser.parse_args(argv)

    text = render(build(read_source(args.source_file)))
    if args.check:
        same = OUT_PATH.read_text(encoding="utf-8") == text
        print("the file is what the source gives" if same else "the file differs")
        return 0 if same else 1
    OUT_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
