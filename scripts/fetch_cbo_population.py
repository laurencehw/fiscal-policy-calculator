#!/usr/bin/env python3
"""
Count the children and the adults in CBO's population projection, by the ages the taxes use.

The source is the civilian noninstitutional population by single year of age and
sex, in CBO's demographic projections (publication 57059). It is one file of
``US-CBO/cbo-data``, pinned by commit and by the SHA-256 of the bytes that
raw.githubusercontent.com serves, as in ``scripts/fetch_cbo_baseline.py``.
``fiscal_model/cbo_population.py`` reads the two tables this writes.

CBO updates these projections on a schedule of their own, so they do not follow
``LIVE_EDITION``. ``docs/BASELINE_ROLLOVER.md`` lists them with the other inputs of
that kind.

    python scripts/fetch_cbo_population.py            # fetch, check and write
    python scripts/fetch_cbo_population.py --check    # fetch and compare, write nothing
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "fiscal_model" / "data_files" / "cbo_population"

REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"
EDITION = "January 2026"
SOURCE_PATH = "data/economic/demographic/population_census_2026-01.csv"
SHA256 = "39e1afe34a6bc6c5286461b26f7e0c343e93b2801687d5c1a304ec787bd8da88"
URL = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/{SOURCE_PATH}"

#: More than any age in the file, whose last one stands for everybody of that age or more.
NO_LIMIT = 200

#: The columns of each table: name, first age and last age.
TABLES = {
    "children.csv": (
        ("under_1", 0, 0),
        ("under_6", 0, 5),
        ("age_6_to_16", 6, 16),
        ("age_17", 17, 17),
    ),
    "adults.csv": (
        ("age_18_to_64", 18, 64),
        ("age_65_and_over", 65, NO_LIMIT),
    ),
}

#: What the first and the last line above a table say.
TITLES = {"children.csv": "Children", "adults.csv": "Adults"}
NOTES = {"children.csv": "# under_6 includes under_1.\n", "adults.csv": ""}

HEADER = f"""\
# {{title}} in the civilian noninstitutional population, in persons, by year.
# Written by scripts/fetch_cbo_population.py. Do not edit by hand.
#
# Source: CBO, Demographic Projections, {EDITION} edition
# (https://www.cbo.gov/publication/57059), file {SOURCE_PATH}
# in https://github.com/US-CBO/cbo-data at commit {REPO_COMMIT}.
# SHA-256 {SHA256}. Public domain (17 U.S.C. 105).
"""


def read_source() -> str:
    with urllib.request.urlopen(URL, timeout=120) as response:
        raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"SHA-256 mismatch for {URL}\n  pinned {SHA256}\n  read   {digest}")
    return raw.decode("ascii")


def table(text: str, name: str) -> str:
    """The counts of each year in one of :data:`TABLES`, as the text of the CSV."""
    bands = TABLES[name]
    people: dict[tuple[int, int], int] = defaultdict(int)
    for row in csv.DictReader(io.StringIO(text)):
        people[int(row["year"]), int(row["age"].rstrip("+"))] += int(row["number_of_people"])
    out = io.StringIO()
    out.write(HEADER.format(title=TITLES[name]) + NOTES[name])
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["year", *(column for column, _, _ in bands)])
    for year in sorted({year for year, _ in people}):
        writer.writerow(
            [year, *(sum(people.get((year, age), 0) for age in range(low, high + 1))
                     for _, low, high in bands)]
        )
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="compare the files with CBO's; write nothing")
    args = parser.parse_args()

    source = read_source()
    fresh = {FOLDER / name: table(source, name) for name in TABLES}
    if args.check:
        different = [
            path.name for path, text in fresh.items() if path.read_text(encoding="utf-8") != text
        ]
        print(f"{', '.join(different)}: not what CBO's file gives." if different
              else "The tables match CBO's file.")
        return 1 if different else 0
    for path, text in fresh.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
