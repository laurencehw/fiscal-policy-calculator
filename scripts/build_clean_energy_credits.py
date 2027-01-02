#!/usr/bin/env python3
"""
Read what each clean-energy credit costs from two of the Treasury's lists of tax breaks.

The Treasury's Office of Tax Analysis prints what every tax break costs in each fiscal year and
publishes the tables as spreadsheets. Two of its lists are read, by the law they rest on:

* ``july_2024``: the list for fiscal 2026, published on November 27, 2024. It is the last one
  before the law of July 2025, so it has the credits as the 2022 law wrote them;
* ``july_2026``: the list for fiscal 2028, published on December 11, 2026, on today's law.

For each credit and year the script writes three amounts, in millions of dollars as printed:

* ``companies``: the income tax that companies do not pay (Table 2a);
* ``people``: the income tax that people do not pay, as the total of Table 1 less Table 2a;
* ``payments``: what the Treasury pays out to owners who owe no tax (Table 5).

Both spreadsheets are pinned by the SHA-256 of their bytes. Before anything is written, each line
has to carry the name that is expected under its number, its years have to add up to the ten-year
total beside them, and people's part has to agree with the table for people (Table 2b) but for
rounding. In the older list the two differ in eight places, by $5 million to $20 million.

    python scripts/build_clean_energy_credits.py                     # fetch, check and write
    python scripts/build_clean_energy_credits.py --check             # compare with the file on disk
    python scripts/build_clean_energy_credits.py --folder DOWNLOADS  # read copies from a folder

Method: ``planning/lanes/REVIEW_clean_energy_credits.md``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple

import openpyxl

FILE = (
    Path(__file__).resolve().parents[1]
    / "fiscal_model"
    / "data_files"
    / "energy"
    / "clean_energy_credits.csv"
)

_FOLDER = "https://home.treasury.gov/system/files/131"

#: What the Treasury calls each credit that the 2022 law created, extended or changed, by the
#: name that this calculator gives it. A line is read only if its printed name starts like this,
#: with "credit" for "credits": the tables of one list do not agree on that.
NAMES: dict[str, str] = {
    "electricity_by_output": "Energy production credit",
    "electricity_by_investment": "Energy investment credit",
    "running_nuclear_plants": "Zero-emission nuclear power production credit",
    "clean_fuel": "Clean fuel production credit",
    "hydrogen": "Clean hydrogen production credit",
    "vehicles": "Tax credit for clean vehicles",
    "charging_stations": "Tax credit for refueling property",
    "commercial_buildings": "Allowance of deduction for certain energy efficient commercial",
    "new_homes": "Credit for construction of new energy efficient homes",
    "existing_homes": "Credit for energy efficiency improvements to existing homes",
    "home_power": "Credit for residential energy efficient property",
    "factories_by_investment": "Advanced energy property credit",
    "factories_by_output": "Advanced manufacturing production credit",
    "stored_carbon": "Carbon oxide sequestration credit",
}


class TreasuryList(NamedTuple):
    """One of the lists: where it stands, and the number of each credit's line in it."""

    url: str
    sha256: str
    lines: dict[str, int]


def _numbered(*numbers: int) -> dict[str, int]:
    return dict(zip(NAMES, numbers, strict=True))


LISTS: dict[str, TreasuryList] = {
    "july_2024": TreasuryList(
        f"{_FOLDER}/Tax-Expenditures-FY2026.xlsx",
        "2001aeb3aabf5fbc56a4127a9495076d1c79d6b6101ac123803f5a14791c8b08",
        _numbered(22, 23, 25, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 45),
    ),
    "july_2026": TreasuryList(
        f"{_FOLDER}/Tax-Expenditures-FY2028.xlsx",
        "941f377cbc70eeaa9b170b5cbb9d9b52b09162d4b3be0f3bd8aaae7a0b684db0",
        _numbered(22, 23, 25, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 44),
    ),
}

TOTALS, COMPANIES, PEOPLE, PAYMENTS = "Table 1", "Table 2a", "Table 2b", "Table 5"

#: The tables print to the nearest $10 million. So ten years may miss their total by half of that
#: each, and two parts may miss their sum by a step or two.
ROUNDING_OF_TEN_YEARS = 60.0
ROUNDING_OF_TWO_PARTS = 20.0

NOTES = """\
# What each clean-energy credit of the 2022 law costs, by fiscal year, in millions of dollars
# Written by scripts/build_clean_energy_credits.py. Do not edit by hand.
# Read by fiscal_model/climate.py. Plan: planning/lanes/REVIEW_clean_energy_credits.md.
# Source: U.S. Treasury, Office of Tax Analysis, Tax Expenditures. The list "july_2024" is the one
#   for fiscal 2026 (November 27, 2024), on the law of July 31, 2024, and "july_2026" the one
#   for fiscal 2028 (December 11, 2026), on the law of July 31, 2026.
#   https://home.treasury.gov/policy-issues/tax-policy/tax-expenditures
# companies and people: income tax that is not paid (Table 1 and Table 2a). payments: what the
#   Treasury pays out to owners who owe no tax (Table 5). line: the line's number in the list.
"""

#: One table of one list: amounts by line number and year, and the printed name and ten-year total.
Table = dict[int, tuple[str, dict[int, float], float]]


def read_bytes(source: TreasuryList, folder: Path | None) -> bytes:
    """The spreadsheet's bytes, from the web or from a folder of copies. Refuses any other digest."""
    if folder is None:
        with urllib.request.urlopen(source.url, timeout=120) as answer:
            raw = answer.read()
    else:
        raw = (folder / source.url.rsplit("/", 1)[1]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != source.sha256:
        raise SystemExit(f"SHA-256 mismatch for {source.url}\n  pinned {source.sha256}\n  read   {digest}")
    return raw


def _years(cells: list[Any]) -> dict[int, int]:
    """Column by fiscal year, if this is the row that heads the years."""
    return {int(cell): index for index, cell in enumerate(cells) if str(cell or "").isdigit() and len(str(cell)) == 4}


def read_table(sheet: Any) -> Table:
    """Every numbered line of a table."""
    columns: dict[int, int] = {}
    found: Table = {}
    for row in sheet.iter_rows(values_only=True):
        cells = list(row)
        if not columns:
            years = _years(cells)
            columns = years if len(years) >= 10 else {}
            continue
        number, name = str(cells[0] or "").strip(), str(cells[1] or "").strip()
        amounts = {year: cells[index] for year, index in columns.items()}
        if number.isdigit() and all(isinstance(amount, int | float) for amount in amounts.values()):
            total = float(cells[max(columns.values()) + 1])
            found[int(number)] = (name, {year: float(amount) for year, amount in amounts.items()}, total)
    return found


def read_list(source: TreasuryList, folder: Path | None) -> dict[str, Table]:
    book = openpyxl.load_workbook(io.BytesIO(read_bytes(source, folder)), read_only=True, data_only=True)
    return {
        wanted: read_table(next(sheet for sheet in book.worksheets if sheet.title.startswith(wanted)))
        for wanted in (TOTALS, COMPANIES, PEOPLE, PAYMENTS)
    }


def _line(table: Table, number: int, credit: str, where: str) -> dict[int, float]:
    """A line's amounts by year, if it is the credit's line and adds up."""
    name, amounts, total = table[number]
    if not name.replace("credits", "credit").startswith(NAMES[credit]):
        raise SystemExit(f"{where}, line {number}: expected {NAMES[credit]!r}, found {name!r}")
    last_ten = [amounts[year] for year in sorted(amounts)[-10:]]
    if abs(sum(last_ten) - total) > ROUNDING_OF_TEN_YEARS:
        raise SystemExit(f"{where}, line {number}: the years add to {sum(last_ten)}, the total is {total}")
    return amounts


def rows_of(name: str, folder: Path | None) -> list[list[str]]:
    source = LISTS[name]
    tables = read_list(source, folder)
    rows = []
    for credit, number in source.lines.items():
        total, companies, people = (
            _line(tables[table], number, credit, f"{name}, {table}") for table in (TOTALS, COMPANIES, PEOPLE)
        )
        # Most of these lines have no payments and are then not in the table.
        none = dict.fromkeys(total, 0.0)
        payments = (
            _line(tables[PAYMENTS], number, credit, f"{name}, {PAYMENTS}") if number in tables[PAYMENTS] else none
        )
        for year in sorted(total):
            persons = total[year] - companies[year]
            if persons != people[year]:
                print(f"{name}, line {number}, {year}: people {people[year]:.0f}, total less companies {persons:.0f}")
            if abs(persons - people[year]) > ROUNDING_OF_TWO_PARTS:
                raise SystemExit(f"{name}, line {number}, {year}: the two parts do not add up")
            amounts = [f"{amount:.0f}" for amount in (companies[year], persons, payments[year])]
            rows.append([name, str(number), credit, str(year), *amounts])
    return rows


def build(folder: Path | None) -> str:
    out = io.StringIO()
    out.write(NOTES)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["law_of", "line", "credit", "fiscal_year", "companies", "people", "payments"])
    for name in LISTS:
        writer.writerows(rows_of(name, folder))
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description="What each clean-energy credit costs, by fiscal year.")
    parser.add_argument("--check", action="store_true", help="compare with the file on disk")
    parser.add_argument("--folder", type=Path, help="read the spreadsheets from copies in this folder")
    args = parser.parse_args()

    text = build(args.folder)
    if args.check:
        same = FILE.exists() and FILE.read_text(encoding="utf-8") == text
        print("The file matches." if same else "The file on disk is different.")
        return 0 if same else 1
    FILE.write_text(text, encoding="utf-8")
    print(f"Wrote {FILE.relative_to(FILE.parents[3])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
