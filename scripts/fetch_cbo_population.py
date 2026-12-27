#!/usr/bin/env python3
"""
Count the children in CBO's population projection, by the ages the credits use.

The source is the civilian noninstitutional population by single year of age and
sex, in CBO's demographic projections (publication 57059). It is one file of
``US-CBO/cbo-data``, pinned by commit and by the SHA-256 of the bytes that
raw.githubusercontent.com serves, as in ``scripts/fetch_cbo_baseline.py``.
``fiscal_model/cbo_population.py`` reads the table this writes.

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

OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "fiscal_model" / "data_files" / "cbo_population" / "children.csv"
)

REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"
EDITION = "January 2026"
SOURCE_PATH = "data/economic/demographic/population_census_2026-01.csv"
SHA256 = "39e1afe34a6bc6c5286461b26f7e0c343e93b2801687d5c1a304ec787bd8da88"
URL = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/{SOURCE_PATH}"

#: Column name, first age and last age.
BANDS = (
    ("under_1", 0, 0),
    ("under_6", 0, 5),
    ("age_6_to_16", 6, 16),
    ("age_17", 17, 17),
)

HEADER = f"""\
# Children in the civilian noninstitutional population, in persons, by year.
# Written by scripts/fetch_cbo_population.py. Do not edit by hand.
#
# Source: CBO, Demographic Projections, {EDITION} edition
# (https://www.cbo.gov/publication/57059), file {SOURCE_PATH}
# in https://github.com/US-CBO/cbo-data at commit {REPO_COMMIT}.
# SHA-256 {SHA256}. Public domain (17 U.S.C. 105).
# under_6 includes under_1.
"""


def read_source() -> str:
    with urllib.request.urlopen(URL, timeout=120) as response:
        raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"SHA-256 mismatch for {URL}\n  pinned {SHA256}\n  read   {digest}")
    return raw.decode("ascii")


def table(text: str) -> str:
    """The four counts a year, as the text of the CSV."""
    people: dict[tuple[int, int], int] = defaultdict(int)
    for row in csv.DictReader(io.StringIO(text)):
        people[int(row["year"]), int(row["age"].rstrip("+"))] += int(row["number_of_people"])
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["year", *(name for name, _, _ in BANDS)])
    for year in sorted({year for year, _ in people}):
        writer.writerow(
            [year, *(sum(people[year, age] for age in range(low, high + 1))
                     for _, low, high in BANDS)]
        )
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="compare the file with CBO's; write nothing")
    args = parser.parse_args()

    fresh = table(read_source())
    if args.check:
        same = OUTPUT.read_text(encoding="utf-8") == fresh
        print("The table matches CBO's file." if same else "The table differs from CBO's file.")
        return 0 if same else 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(fresh, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
