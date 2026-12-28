#!/usr/bin/env python3
"""
Write ``data_files/tax_expenditures/homeowner_interest_2023.csv``: how unequal homeowners'
mortgage interest is, by household income.

The source is the national public use file of the American Housing Survey for 2023, by the Census
Bureau and the Department of Housing and Urban Development. A home's yearly interest is what is
still owed on all its loans times the rate of the first mortgage. The file has its quartiles in
each class of income and the spread of its logarithm, taken from the middle half: the distance
between the first and the third quartile over what it is in a normal distribution.

``fiscal_model/mortgage_interest.py`` uses the spread and nothing else. The amounts are too low to
use, because the homes in the survey add up to two thirds of the interest that homeowners pay.

Usage::

    python scripts/build_homeowner_interest.py                 # fetch (129 MB) and write
    python scripts/build_homeowner_interest.py --check         # fetch, write nothing
    python scripts/build_homeowner_interest.py --source-file F # read the survey's zip file from F

Plan: planning/lanes/REVIEW_mortgage_deduction.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import math
import sys
import urllib.request
import zipfile
from collections.abc import Iterator
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = (
    PROJECT_ROOT / "fiscal_model" / "data_files" / "tax_expenditures"
    / "homeowner_interest_2023.csv"
)

SOURCE_URL = (
    "https://www2.census.gov/programs-surveys/ahs/2023/"
    "AHS%202023%20National%20PUF%20v1.1%20CSV.zip"
)
DIGEST = "720aaa18198f23f1d25b19630ba97105394f653f32acf6e3f907235bd2d73ac0"

#: Where each class of household income starts, in dollars of 2023.
FLOORS = (15_000, 30_000, 50_000, 75_000, 100_000, 200_000, 500_000)
#: The third quartile of a normal distribution with a spread of one.
_UPPER_QUARTILE = 0.6744897501960817
_COLUMNS = (
    "income_lower", "income_upper", "homes_in_sample", "homes", "lower_quartile", "median",
    "upper_quartile", "spread",
)

HEADER = f"""\
# What homeowners with a mortgage pay in interest a year, by household income, 2023.
# Source: American Housing Survey 2023, national public use file, version 1.1.
#   {SOURCE_URL}
#   SHA-256 {DIGEST}
# Written by scripts/build_homeowner_interest.py, which says how. Do not edit by hand.
# homes: homes in the nation, by the survey's weights. The quartiles are dollars a year.
# spread: of the logarithm, from the middle half of the homes in the class.
"""


def read_source(source_file: Path | None) -> bytes:
    """The survey's zip file. Refuses any other digest."""
    if source_file is not None:
        raw = source_file.read_bytes()
    else:
        with urllib.request.urlopen(SOURCE_URL, timeout=600) as answer:
            raw = answer.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGEST:
        raise SystemExit(f"SHA-256 mismatch: read {digest}. Nothing was written.")
    return raw


def _table(archive: zipfile.ZipFile, name: str, columns: tuple[str, ...]) -> Iterator[list[str]]:
    """Some columns of one file, without the quotation marks around codes."""
    with archive.open(name) as fh:
        lines = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"))
        heading = next(lines)
        places = [heading.index(column) for column in columns]
        for line in lines:
            yield [line[place].strip("'") for place in places]


def interest_of_homes(raw: bytes) -> np.ndarray:
    """``(household income, weight, yearly interest)`` of each home with a mortgage."""
    archive = zipfile.ZipFile(io.BytesIO(raw))
    first_mortgage: dict[str, tuple[int, float]] = {}
    for home, line, rate in _table(archive, "mortgage.csv", ("CONTROL", "MORTLINE", "INTRATE")):
        mortgage = (int(line), float(rate))
        if mortgage[1] > 0 and mortgage < first_mortgage.get(home, (math.inf, 0.0)):
            first_mortgage[home] = mortgage
    rows = []
    columns = ("CONTROL", "TENURE", "HINCP", "WEIGHT", "TOTBALAMT")
    for home, tenure, income, weight, owed in _table(archive, "household.csv", columns):
        if tenure == "1" and float(owed) > 0 and home in first_mortgage:
            rate = first_mortgage[home][1] / 100
            rows.append((float(income), float(weight), float(owed) * rate))
    return np.array(rows)


def quartiles(values: np.ndarray, weights: np.ndarray) -> list[float]:
    order = np.argsort(values)
    reached = np.cumsum(weights[order]) / weights.sum()
    return [float(values[order][np.searchsorted(reached, share)]) for share in (0.25, 0.5, 0.75)]


def build(raw: bytes) -> list[list[str]]:
    income, weight, interest = interest_of_homes(raw).T
    rows = []
    for floor, ceiling in zip(FLOORS, (*FLOORS[1:], math.inf), strict=True):
        inside = (income >= floor) & (income < ceiling)
        lower, middle, upper = quartiles(interest[inside], weight[inside])
        rows.append(
            [
                str(floor),
                "" if math.isinf(ceiling) else str(ceiling),
                str(int(inside.sum())),
                f"{weight[inside].sum():.0f}",
                f"{lower:.0f}",
                f"{middle:.0f}",
                f"{upper:.0f}",
                f"{math.log(upper / lower) / (2 * _UPPER_QUARTILE):.3f}",
            ]
        )
    return rows


def render(rows: list[list[str]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(_COLUMNS)
    writer.writerows(rows)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="How unequal homeowners' interest is.")
    parser.add_argument("--check", action="store_true", help="compare with the file on disk")
    parser.add_argument("--source-file", type=Path, help="read the survey's zip file from here")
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
