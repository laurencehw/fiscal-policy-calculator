#!/usr/bin/env python3
"""
Keep the part of the IRS's 2017 state table that tests who would itemize.

``fiscal_model/salt_itemizers.py`` learns who itemizes from tax year 2023, when
the deduction for state and local taxes was capped at $10,000. Tax year 2017 is
the last one without a cap. So 2017 shows whether the method finds the people who
would start to itemize if the cap went away. The same table gives the number of
people per return, which the older law's personal exemptions need.

Source: IRS, Statistics of Income Division, Historic Table 2 (individual income
tax returns by state and size of adjusted gross income), tax year 2017::

    https://www.irs.gov/pub/irs-soi/17in54cmcsv.csv

This script reads a public copy of that file with the thousands separators taken
out, because the machine it was written on could not download from irs.gov. The
copy is pinned by its digest. On 2026-12-26 its national totals and its row for
incomes of $500,000 to $1 million were compared with the IRS's own file, 16
columns each, and every figure was the same. ``--compare`` does that for every
figure kept here.

    python scripts/build_soi_2017_itemizers.py                 # fetch, verify, rewrite
    python scripts/build_soi_2017_itemizers.py --check         # fetch, verify, compare
    python scripts/build_soi_2017_itemizers.py --source FILE   # read a downloaded copy
    python scripts/build_soi_2017_itemizers.py --compare FILE  # FILE is the IRS's own
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = (
    PROJECT_ROOT
    / "fiscal_model" / "data_files" / "tax_expenditures" / "soi_2017_state_itemizers.csv"
)

IRS_URL = "https://www.irs.gov/pub/irs-soi/17in54cmcsv.csv"
COPY_URL = (
    "https://raw.githubusercontent.com/Peter-Metz/state_taxdata/HEAD/"
    "state_taxdata/data/17in54cmcsv.csv"
)
COPY_SHA256 = "a05b9007ab83454a3a5d4b86f72a22eee4c396e42b16bca0cd88f63ae5d09e72"

#: Name here -> column of the IRS file. Amounts are in thousands of dollars.
COLUMNS = {
    "returns": "N1",
    "joint_returns": "MARS2",
    "head_of_household_returns": "MARS4",
    "dependents": "NUMDEP",
    "agi": "A00100",
    "itemizing_returns": "N04470",
    "itemized_deductions": "A04470",
    "taxes_paid": "A18300",
    "limited_miscellaneous": "A20800",
    "amt_returns": "N09600",
    "amt": "A09600",
}

#: AGI_STUB -> (floor, ceiling), from the IRS's documentation guide. Stub 0 is the
#: total of the others and is left out.
CLASSES = {
    1: ("", "1"),
    2: ("1", "10000"),
    3: ("10000", "25000"),
    4: ("25000", "50000"),
    5: ("50000", "75000"),
    6: ("75000", "100000"),
    7: ("100000", "200000"),
    8: ("200000", "500000"),
    9: ("500000", "1000000"),
    10: ("1000000", ""),
}

HEADER = f"""\
# Who itemized in 2017, by state and income. It is the last tax year without a cap on state
# and local taxes.
#
# Source: IRS, Statistics of Income Division, Historic Table 2, tax year 2017
#         {IRS_URL}
#         Read from a public copy without thousands separators, downloaded 2026-12-26:
#         {COPY_URL}
#         sha256 {COPY_SHA256}
#         Written by scripts/build_soi_2017_itemizers.py.
#
# Counts are returns, except dependents. Amounts are thousands of dollars.
# "US" is the nation and "OA" is other areas: citizens abroad and the territories.
# taxes_paid             every tax itemized; almost all of it is state and local
# limited_miscellaneous  unreimbursed work costs and the like, a deduction that ended after 2017
"""


def rows_of(payload: bytes) -> list[dict[str, str]]:
    """The kept columns of an IRS file, class by class, numbers without separators."""
    kept = []
    for row in csv.DictReader(io.StringIO(payload.decode("latin-1"))):
        stub = int(row["AGI_STUB"])
        if stub not in CLASSES:
            continue
        floor, ceiling = CLASSES[stub]
        values = {name: str(int(row[column].replace(",", ""))) for name, column in COLUMNS.items()}
        state = row["STATE"].strip()
        kept.append({"state": state, "agi_lower": floor, "agi_upper": ceiling, **values})
    return kept


def render(rows: list[dict[str, str]]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return HEADER + out.getvalue()


def read_copy(source: Path | None) -> bytes:
    if source is not None:
        payload = source.read_bytes()
    else:
        with urllib.request.urlopen(COPY_URL, timeout=60) as response:
            payload = response.read()
    digest = hashlib.sha256(payload).hexdigest()
    if digest != COPY_SHA256:
        raise SystemExit(f"The file's digest is {digest}, expected {COPY_SHA256}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="a downloaded copy")
    parser.add_argument("--check", action="store_true", help="compare without writing")
    parser.add_argument("--compare", type=Path, help="the IRS's own file, to compare in full")
    args = parser.parse_args()

    if args.compare is not None:
        text, name = render(rows_of(args.compare.read_bytes())), "The IRS's file"
    else:
        text, name = render(rows_of(read_copy(args.source))), "The copy"
        if not args.check:
            OUT_PATH.write_text(text, encoding="utf-8", newline="\n")
            print(f"Wrote {OUT_PATH.relative_to(PROJECT_ROOT)}")
            return 0
    if text != OUT_PATH.read_text(encoding="utf-8"):
        print(f"{name} and {OUT_PATH.name} do not have the same figures")
        return 1
    print(f"{name} and {OUT_PATH.name} have the same figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
