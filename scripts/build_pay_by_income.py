#!/usr/bin/env python3
"""
Write ``data_files/payroll/pay_by_income_2023.csv``: wages and S corporation profits on tax
returns, by class of income.

They are two pairs of columns in table 1.4 of the IRS's *Individual Income Tax Returns Complete
Report 2023*. The IRS has that table only as an Excel workbook that scripts are refused, so the
figures come from PolicyEngine's public copy of the IRS's tables on GitHub, at a pinned commit
and with its SHA-256. The copy also has table 1.1, which is on file here
(``data_files/irs_soi/table_1_1_2023.csv``). Nothing is written unless its returns and incomes
agree with that file in every class.

Usage::

    python scripts/build_pay_by_income.py                 # fetch and write
    python scripts/build_pay_by_income.py --check         # fetch, write nothing
    python scripts/build_pay_by_income.py --source-file F # read the copy from F

Plan: planning/lanes/REVIEW_who_pays_payroll.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import math
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

OUT_PATH = PROJECT_ROOT / "fiscal_model" / "data_files" / "payroll" / "pay_by_income_2023.csv"

YEAR = 2023
REPO_COMMIT = "42ed5d45c56df80d754fbe24cce21cfeb8d05cbe"
SOURCE_PATH = "policyengine_us_data/storage/calibration_targets/soi_targets.csv"
DIGEST = "0d60ddbe0b2c0a00d8c0521ab1693e51487595fb941314e114ec52901bba04bb"

#: The copy's names, and the columns of the output that each one fills.
TABLE_1_4 = {
    "employment_income": ("returns_with_wages", "wages_thousands"),
    "s_corporation_net_income": ("returns_with_profits", "profits_thousands"),
}

HEADER = f"""\
# Wages and S corporation profits on tax returns for {YEAR}, by adjusted gross income.
#
# Written by scripts/build_pay_by_income.py. Do not edit it by hand.
# Read by fiscal_model/pay_by_income.py. Plan: planning/lanes/REVIEW_who_pays_payroll.md.
#
# Source: IRS, Statistics of Income, Individual Income Tax Returns Complete Report {YEAR}
#   (Publication 1304), table 1.4, https://www.irs.gov/pub/irs-soi/23in14ar.xls
#   Salaries and wages, and net income from S corporations. A return whose S corporations
#   made a loss is not in the second pair. The IRS's work is in the public domain.
# Read from PolicyEngine's copy of the table at commit {REPO_COMMIT},
#   https://github.com/PolicyEngine/policyengine-us-data/blob/main/{SOURCE_PATH}
#   Its table 1.1 has the same returns and incomes as the IRS's own file here, class by class.
#
# income_floor is the lowest income of the class. The first class has no income or a loss.
"""


def read_source(source_file: Path | None) -> bytes:
    """The copy's bytes. Refuses any other digest."""
    if source_file is not None:
        raw = source_file.read_bytes()
    else:
        url = (
            "https://raw.githubusercontent.com/PolicyEngine/policyengine-us-data/"
            f"{REPO_COMMIT}/{SOURCE_PATH}"
        )
        with urllib.request.urlopen(url, timeout=120) as answer:
            raw = answer.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGEST:
        raise SystemExit(f"SHA-256 mismatch: read {digest}. Nothing was written.")
    return raw


def by_class(
    rows: list[dict[str, str]], table: str, variable: str, count: bool, year: int = YEAR
) -> tuple[dict[float, float], float]:
    """One column of the copy: a value for the lowest income of each class, and the total."""
    classes: dict[float, float] = {}
    total = math.nan
    for row in rows:
        if (
            row["Year"] == str(year)
            and row["SOI table"] == table
            and row["Variable"] == variable
            and row["Count"] == str(count)
            and row["Filing status"] == "All"
            and row["Taxable only"] == "False"
        ):
            low, high = float(row["AGI lower bound"]), float(row["AGI upper bound"])
            if math.isinf(low) and math.isinf(high):
                total = float(row["Value"])
            else:
                classes[low] = float(row["Value"])
    return classes, total


def same_returns_as_on_file(rows: list[dict[str, str]], year: int = YEAR) -> None:
    """Stop unless the copy's table 1.1 is the IRS's file in this repository."""
    from fiscal_model.data.irs_soi import IRSSOIData

    returns, _ = by_class(rows, "Table 1.1", "count", True, year)
    income, _ = by_class(rows, "Table 1.1", "adjusted_gross_income", False, year)
    for bracket in IRSSOIData().get_bracket_distribution(year):
        floor = float(bracket.agi_floor)
        if floor <= 0:
            continue
        same = math.isclose(returns[floor], bracket.num_returns, abs_tol=1.0) and math.isclose(
            income[floor], bracket.total_agi * 1e9, rel_tol=1e-6
        )
        if not same:
            raise SystemExit(f"Table 1.1 for {year} differs in the class from ${floor:,.0f}.")


def build(raw: bytes) -> list[list[str]]:
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    same_returns_as_on_file(rows)
    columns: list[dict[float, float]] = []
    for variable in TABLE_1_4:
        for count in (True, False):
            classes, total = by_class(rows, "Table 1.4", variable, count)
            if not math.isclose(sum(classes.values()), total, rel_tol=1e-5):
                raise SystemExit(f"The classes of {variable} don't add up to their total.")
            thousands = 1.0 if count else 1e3
            columns.append({floor: value / thousands for floor, value in classes.items()})
    return [
        [f"{floor:.0f}", *(f"{column[floor]:.0f}" for column in columns)]
        for floor in sorted(columns[0])
    ]


def render(rows: list[list[str]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["income_floor", *(name for pair in TABLE_1_4.values() for name in pair)])
    writer.writerows(rows)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wages and profits by class of income.")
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
