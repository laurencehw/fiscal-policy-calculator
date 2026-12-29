#!/usr/bin/env python3
"""
Write ``data_files/cbo_baseline/cbo_projections_by_date.csv``.

GDP, wages and consumer prices as CBO projected them on different days. A published score
rests on the projection its authors had, so a comparison with an older one needs the wages
and incomes of that day (``fiscal_model/projections_by_date.py``). The wages of the
projections on file also price every payroll tax change on the site.

Two kinds of source:

* CBO's data repository on GitHub, at a pinned commit, each file with its SHA-256. The
  quarterly files hold history and projection together. A year is the average of its four
  quarters, which is what CBO prints. For a new edition, add its files to ``DIGESTS`` and
  their months to ``WAGES_BY_QUARTER`` and ``SHARE_BELOW_MAXIMUM``.
* Tables in reports, for the projections that the repository does not have. They are typed
  below with the table and the page.

Usage::

    python scripts/build_projections_by_date.py                 # fetch and write
    python scripts/build_projections_by_date.py --check         # fetch, write nothing
    python scripts/build_projections_by_date.py --source-dir D  # read the files from D

Plan: planning/lanes/REVIEW_older_projections.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = (
    PROJECT_ROOT / "fiscal_model" / "data_files" / "cbo_baseline" / "cbo_projections_by_date.csv"
)

REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"

#: SHA-256 of the bytes raw.githubusercontent.com serves at the pinned commit.
DIGESTS = {
    "historical_economic/quarterly_2022-05.csv":
        "ed06d49482379829658b29fbd4032ca73ad6d0737b04cb3818c789bc56a7257c",
    "historical_economic/quarterly_2024-02.csv":
        "0df6ffb5e38afed00b1a65a12ebc98ae3b142c410afe97854ccd89d8e860fef0",
    "historical_economic/quarterly_2024-06.csv":
        "f65a56ec08297fa1a9190133e8631d88649d2a8ae8b55e68770e4098ed98328d",
    "historical_economic/quarterly_2026-02.csv":
        "e51170462dab40316574a38f691f302794aaa7500f7f89b97d79d4dfa4193934",
    "economic_projections/fiscal_2025-01.csv":
        "2776f4abe4de5582ba1baf626f0ac6efa2ad897967a1009b465d732fa1a5d391",
    "economic_projections/calendar_2025-01.csv":
        "dfe6699335b84dfaaca1ae92ee2671b4e1ed766cf0e7eedfc780897c1ee653e4",
    "long_term_economic/rates_2024-03.csv":
        "e73c334b8ebfa9f41191ce7b3c422fa0396c67e649be101c24f2ac5414491e15",
    "long_term_economic/rates_2025-03.csv":
        "036b02e4834ddeb98780b96452ecdcd77c75b0b41ca32b03aa3b1c2b9d0ffa64",
    "long_term_economic/rates_2026-02.csv":
        "780988645288d40dbb7d4e595f058f89b971cea86c60021be93f35c5257e92f8",
}

#: The first year of the table. Growth is counted from 2017 at the earliest.
FIRST_YEAR = 2017

#: The editions whose wages come from a quarterly file, with the month in its name.
WAGES_BY_QUARTER = {"cbo_feb_2024": "2024-02", "cbo_feb_2026": "2026-02"}

#: The month of the long-term projections (publication 57054) that belong to each edition.
#: Those of 2024 and 2025 came out in March, on the ten-year projections of the winter
#: before. When a new edition has none yet, name the last month there is.
SHARE_BELOW_MAXIMUM = {
    "cbo_feb_2024": "2024-03",
    "cbo_jan_2025": "2025-03",
    "cbo_feb_2026": "2026-02",
}


def _from(first_year: int, values: list[float]) -> dict[int, float]:
    return {first_year + i: value for i, value in enumerate(values)}


#: ``(projection, variable) -> {year: value}``, typed from the table named in the comment.
PRINTED: dict[tuple[str, str], dict[int, float]] = {
    # CBO, The Budget and Economic Outlook: 2018 to 2028 (April 2018, publication 53651),
    # appendix D. Table D-1, p. 140, calendar years: nominal GDP in billions of dollars, and
    # the consumer price index, change from year to year.
    ("cbo_apr_2018", "gdp"): _from(2017, [
        19_391, 20_362, 21_369, 22_247, 23_079, 23_937, 24_857, 25_832, 26_849, 27_866,
        28_957, 30_087,
    ]),
    ("cbo_apr_2018", "price_growth"): _from(2018, [
        2.2, 2.2, 2.4, 2.5, 2.5, 2.4, 2.4, 2.4, 2.4, 2.4, 2.4,
    ]),
    # Table D-2, p. 141, fiscal years: wages and salaries, in billions of dollars.
    ("cbo_apr_2018", "wages_fiscal"): _from(2017, [
        8_257, 8_663, 9_179, 9_653, 10_061, 10_457, 10_868, 11_297, 11_751, 12_218, 12_709,
        13_228,
    ]),
    # CBO, An Update to the Budget Outlook: 2020 to 2030 (September 2020, publication 56517),
    # table 1, pp. 6 and 7: GDP by fiscal year, in billions of dollars.
    ("cbo_sep_2020", "gdp_fiscal"): _from(2019, [
        21_220, 20_649, 20_997, 22_077, 22_975, 23_956, 25_010, 26_130, 27_287, 28_462,
        29_591, 30_732,
    ]),
    # The economic forecast behind it: CBO, An Update to the Economic Outlook: 2020 to 2030
    # (July 2020, publication 56442), table 1, p. 3. It prints 2020, 2021 and 2022 alone and
    # averages for 2023 to 2024 and for 2025 to 2030.
    ("cbo_sep_2020", "gdp_growth"): _from(2020, [-5.1, 4.8, 4.6]),
    ("cbo_sep_2020", "price_growth"): _from(2020, [0.9, 1.2, 1.9, 2.2, 2.2, *[2.2] * 6]),
    ("cbo_sep_2020", "wages_share_of_gdp"): _from(2019, [
        43.4, 44.3, 43.8, 43.7, 43.7, 43.7, *[43.7] * 6,
    ]),
    # CBO, An Update to the Budget and Economic Outlook: 2021 to 2031 (July 2021, publication
    # 57218). Table 1, p. 2: GDP by fiscal year. Table 2, p. 4: nominal GDP and the consumer
    # price index, change from year to year. It prints 2021, 2022 and 2023 alone and averages
    # for 2024 to 2025 and for 2026 to 2031.
    ("cbo_jul_2021", "gdp_fiscal"): _from(2020, [
        21_000, 22_401, 24_323, 25_356, 26_191, 27_076, 28_033, 29_103, 30_195, 31_305,
        32_449, 33_670,
    ]),
    ("cbo_jul_2021", "gdp_growth"): _from(2021, [9.7, 7.2, 3.8]),
    ("cbo_jul_2021", "price_growth"): _from(2021, [3.3, 2.5, 2.3, 2.4, 2.4, *[2.4] * 6]),
}

HEADER = f"""\
# GDP, wages and consumer prices as CBO projected them on different days.
#
# Written by scripts/build_projections_by_date.py. Do not edit it by hand.
# Read by fiscal_model/projections_by_date.py. Plan: planning/lanes/REVIEW_older_projections.md.
#
# Sources, all of them CBO's and in the public domain:
#   cbo_apr_2018  publication 53651, tables D-1 (p. 140) and D-2 (p. 141)
#   cbo_sep_2020  publication 56517, table 1, and publication 56442 (July 2020), table 1
#   cbo_jul_2021  publication 57218, tables 1 and 2
#   the others    https://github.com/US-CBO/cbo-data at commit {REPO_COMMIT},
#                 data/economic/, one file for each month
#
# Variables:
#   gdp                 billions of dollars, calendar year
#   gdp_fiscal          billions of dollars, fiscal year
#   gdp_growth          percent, from the calendar year before
#   wages_fiscal        wages and salaries, billions of dollars, fiscal year
#   wages_calendar      the same for a calendar year
#   wages_share_of_gdp  percent
#   prices              consumer price index (CPI-U), average of the calendar year
#   price_growth        percent, from the calendar year before
#   share_below_maximum percent of the earnings that Social Security covers which are below its
#                       taxable maximum, calendar year. From CBO's long-term projections of
#                       March 2024, March 2025 and February 2026 (publication 57054)
"""


def read_source(path: str, source_dir: Path | None) -> bytes:
    """One pinned file's bytes. Refuses any other digest."""
    if source_dir is not None:
        raw = (source_dir / path.replace("/", "__")).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/data/economic/{path}"
        with urllib.request.urlopen(url, timeout=120) as answer:
            raw = answer.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGESTS[path]:
        raise SystemExit(f"SHA-256 mismatch for {path}: read {digest}. Nothing was written.")
    return raw


def _long(raw: bytes) -> dict[str, dict[str, float]]:
    """CBO's ``date,variable,value`` format as ``{variable: {date: value}}``."""
    out: dict[str, dict[str, float]] = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if (row["value"] or "").strip():
            out.setdefault(row["variable"], {})[row["date"].strip().lower()] = float(row["value"])
    return out


def _year_of_quarters(quarters: dict[str, float], year: int, *, fiscal: bool) -> float | None:
    names = [f"{year}q{q}" for q in (1, 2, 3)]
    names.append(f"{year - 1}q4" if fiscal else f"{year}q4")
    if any(name not in quarters for name in names):
        return None
    return sum(quarters[name] for name in names) / 4


def _years(
    quarters: dict[str, float], first: int, *, fiscal: bool, digits: int
) -> dict[int, float]:
    out = {}
    for year in range(first, 2040):
        value = _year_of_quarters(quarters, year, fiscal=fiscal)
        if value is not None:
            out[year] = round(value, digits)
    return out


def build(raw: dict[str, bytes]) -> dict[tuple[str, str], dict[int, float]]:
    """Every series, printed and fetched."""
    table = {key: dict(values) for key, values in PRINTED.items()}

    may_2022 = _long(raw["historical_economic/quarterly_2022-05.csv"])
    june_2024 = _long(raw["historical_economic/quarterly_2024-06.csv"])
    for projection, quarters, first in (
        ("cbo_may_2022", may_2022, 2021), ("cbo_jun_2024", june_2024, FIRST_YEAR)
    ):
        table[projection, "gdp"] = _years(quarters["gdp"], first, fiscal=False, digits=1)
        table[projection, "prices"] = _years(quarters["cpiu"], first, fiscal=False, digits=3)
    table["cbo_may_2022", "wages_fiscal"] = _years(
        may_2022["wages_and_salaries"], 2021, fiscal=True, digits=1
    )

    for projection, month in WAGES_BY_QUARTER.items():
        wages = _long(raw[f"historical_economic/quarterly_{month}.csv"])["wages_and_salaries"]
        table[projection, "wages_fiscal"] = _years(wages, FIRST_YEAR, fiscal=True, digits=1)
        table[projection, "wages_calendar"] = _years(wages, FIRST_YEAR, fiscal=False, digits=1)

    # The repository has no quarterly file of January 2025, only its yearly tables.
    for variable, kind in (("wages_fiscal", "fiscal"), ("wages_calendar", "calendar")):
        yearly = _long(raw[f"economic_projections/{kind}_2025-01.csv"])["wages_and_salaries"]
        table["cbo_jan_2025", variable] = {
            int(year): round(value, 1) for year, value in yearly.items()
        }

    for projection, month in SHARE_BELOW_MAXIMUM.items():
        rates = _long(raw[f"long_term_economic/rates_{month}.csv"])
        table[projection, "share_below_maximum"] = {
            int(year): value
            for year, value in rates["earnings_below_taxable_max_share"].items()
            if int(year) >= FIRST_YEAR
        }
    return table


def problems_in(table: dict[tuple[str, str], dict[int, float]]) -> list[str]:
    """What must hold in the finished table."""
    problems = []
    for (projection, variable), values in table.items():
        years = sorted(values)
        if years != list(range(years[0], years[-1] + 1)):
            problems.append(f"{projection} {variable}: a year is missing")
        if variable not in ("gdp_growth", "price_growth") and min(values.values()) <= 0:
            problems.append(f"{projection} {variable}: an amount is not positive")
        if variable == "share_below_maximum" and not (
            78 < min(values.values()) <= max(values.values()) < 86
        ):
            problems.append(f"{projection} {variable}: outside every year since 2000")
    # Months apart, the history that both files hold differs by corrections of a few dollars
    # in ten thousand.
    old, new = table["cbo_feb_2024", "wages_fiscal"], table["cbo_feb_2026", "wages_fiscal"]
    for year in range(FIRST_YEAR, 2023):
        if abs(old[year] / new[year] - 1) > 0.001:
            problems.append(f"wages of {year} differ between the two histories")
    return problems


def render(table: dict[tuple[str, str], dict[int, float]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["vintage", "variable", "year", "value"])
    for projection, variable in sorted(table):
        for year, value in sorted(table[projection, variable].items()):
            writer.writerow([projection, variable, year, value])
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write CBO's projections by date.")
    parser.add_argument("--check", action="store_true", help="compare with the file on disk")
    parser.add_argument("--source-dir", type=Path, help="read the files from this folder")
    args = parser.parse_args(argv)

    table = build({path: read_source(path, args.source_dir) for path in DIGESTS})
    problems = problems_in(table)
    for problem in problems:
        print(f"  PROBLEM: {problem}")
    if problems:
        return 1
    text = render(table)
    if args.check:
        same = OUT_PATH.read_text(encoding="utf-8") == text
        print("the file is what the sources give" if same else "the file differs")
        return 0 if same else 1
    OUT_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
