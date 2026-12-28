#!/usr/bin/env python3
"""
Write ``data_files/economic_feedback/from_cbo_data.csv``.

The view with economic feedback (``fiscal_model/economic_feedback.py``) rests on numbers that
CBO printed, which are in ``published_responses.csv`` beside this file with their pages. Four
inputs are not printed anywhere. They are worked out here from CBO's data repository on
GitHub, at a pinned commit, each file with its SHA-256:

* the labor force and the number of people at work, by fiscal year, for each projection;
* how much unemployment falls when output is 1% higher, from CBO's automatic stabilizers;
* the interest rate on added debt, from CBO's own four scenarios of discretionary spending.

Usage::

    python scripts/build_feedback_inputs.py                 # fetch and write
    python scripts/build_feedback_inputs.py --check         # fetch, write nothing
    python scripts/build_feedback_inputs.py --source-dir D  # read the files from D

Plan: planning/lanes/REVIEW_economic_feedback.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path
from statistics import mean

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = PROJECT_ROOT / "fiscal_model" / "data_files" / "economic_feedback" / "from_cbo_data.csv"

REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"

#: SHA-256 of the bytes raw.githubusercontent.com serves at the pinned commit.
DIGESTS = {
    "budget/automatic_stabilizers/annual_fy_2024-11.csv":
        "74b36bbc068ba0f6bdd99e34466151dc26460990d8d6b42b4a17a3ef4c622dde",
    "budget/ten_year_budget/annual_fy_2026-02.csv":
        "6a2d727e70fb53512e45afdcc8d145f7dc952b2d4e87ca03591cb4e5bd63f0db",
    "economic/economic_projections/fiscal_2024-02.csv":
        "6781e433f38a0e2db09fbc66ca63ae046a3de9e7b9577f1f8dcdbf1f60a7936b",
    "economic/economic_projections/fiscal_2025-01.csv":
        "2776f4abe4de5582ba1baf626f0ac6efa2ad897967a1009b465d732fa1a5d391",
    "economic/economic_projections/fiscal_2026-02.csv":
        "b157c22a34225d153c4182e701163db837bc5129850b4375b2b01015a1833d87",
}

#: The projections, with the month in the name of their file. A new edition needs its own.
PROJECTIONS = {"cbo_feb_2024": "2024-02", "cbo_jan_2025": "2025-01", "cbo_feb_2026": "2026-02"}

#: Names in the output, and CBO's.
PEOPLE = {"labor_force": "labor_force", "employment": "empl_civ_16yo"}

#: The years behind the slope. The unusual years of the pandemic are left out.
SLOPE_YEARS = range(1965, 2020)

HEADER = f"""\
# Inputs of the view with economic feedback that CBO does not print, worked out from its data.
#
# Written by scripts/build_feedback_inputs.py. Do not edit it by hand.
# Read by fiscal_model/economic_feedback.py. Plan: planning/lanes/REVIEW_economic_feedback.md.
#
# Source: https://github.com/US-CBO/cbo-data at commit {REPO_COMMIT}, in the public domain.
#
# Variables:
#   labor_force                  millions of people, fiscal year
#   employment                   millions of people at work, aged 16 and over, fiscal year
#   unemployment_from_output     points of unemployment for output 1% above potential: the line
#                                through zero that fits CBO's two gaps best, {SLOPE_YEARS[0]} to {SLOPE_YEARS[-1]}
#   interest_on_added_debt       percent a year: CBO's debt service in its scenarios of
#                                discretionary spending, over the debt they add at the start of
#                                the year and half of the change in the year, average of 2027 to 2036
"""


def read_source(path: str, source_dir: Path | None) -> bytes:
    """One pinned file's bytes. Refuses any other digest."""
    if source_dir is not None:
        raw = (source_dir / path.replace("/", "__")).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/data/{path}"
        with urllib.request.urlopen(url, timeout=120) as answer:
            raw = answer.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGESTS[path]:
        raise SystemExit(f"SHA-256 mismatch for {path}: read {digest}. Nothing was written.")
    return raw


def by_year(raw: bytes) -> dict[str, dict[int, float]]:
    """CBO's ``date,variable,value`` format as ``{variable: {year: value}}``."""
    out: dict[str, dict[int, float]] = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        value = (row["value"] or "").strip()
        year = "".join(letter for letter in row["date"] if letter.isdigit())
        if value and len(year) == 4:
            out.setdefault(row["variable"], {})[int(year)] = float(value)
    return out


def unemployment_from_output(stabilizers: dict[str, dict[int, float]]) -> float:
    """Points of unemployment for each 1% of output, by least squares.

    The line goes through zero, because both gaps are zero when the economy is at its
    potential. The file has the output gap in dollars, and the size of the economy only
    behind the outlays, which it gives in dollars and in percent.
    """
    outlays = stabilizers["as_outlays_with_stabilizers"]
    percent = stabilizers["as_outlays_with_stabilizers_pct_gdp"]
    output = [
        stabilizers["as_gdp_gap"][year] / (outlays[year] / percent[year]) for year in SLOPE_YEARS
    ]
    without_work = [stabilizers["as_unemployment_gap"][year] for year in SLOPE_YEARS]
    return sum(x * y for x, y in zip(output, without_work, strict=True)) / sum(x * x for x in output)


def interest_rates(budget: dict[str, dict[int, float]]) -> dict[str, dict[int, float]]:
    """The rate each scenario pays in each year, in percent."""
    found = {}
    for name in sorted(budget):
        if not (name.startswith("scen_") and name.endswith("_primary_deficit")):
            continue
        service = budget.get(name.replace("_primary_deficit", "_debt_service"), {})
        added, rates = 0.0, {}
        for year, change in sorted(budget[name].items()):
            if year not in service:
                continue
            on = added + change / 2
            # Amounts are printed in whole millions or billions, so the first small ones say little.
            if abs(service[year]) >= 1.0:
                rates[year] = 100 * service[year] / on
            added += change + service[year]
        found[name.removeprefix("scen_").removesuffix("_primary_deficit")] = rates
    return found


def build(raw: dict[str, bytes]) -> list[tuple[str, str, str, float]]:
    rows: list[tuple[str, str, str, float]] = []
    for projection, month in PROJECTIONS.items():
        series = by_year(raw[f"economic/economic_projections/fiscal_{month}.csv"])
        for name, theirs in PEOPLE.items():
            rows += [
                (projection, name, str(year), round(value, 3))
                for year, value in sorted(series[theirs].items())
                if year >= 2024
            ]
    response = unemployment_from_output(
        by_year(raw["budget/automatic_stabilizers/annual_fy_2024-11.csv"])
    )
    rows.append(("", "unemployment_from_output", "", round(response, 2)))
    rates = interest_rates(by_year(raw["budget/ten_year_budget/annual_fy_2026-02.csv"]))
    every = [rate for scenario in rates.values() for year, rate in scenario.items() if year >= 2027]
    rows.append(("", "interest_on_added_debt", "", round(mean(every), 1)))
    return rows


def render(rows: list[tuple[str, str, str, float]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["projection", "variable", "year", "value"])
    writer.writerows(rows)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Work out the inputs that CBO does not print.")
    parser.add_argument("--check", action="store_true", help="compare with the file on disk")
    parser.add_argument("--source-dir", type=Path, help="read the files from this folder")
    args = parser.parse_args(argv)

    text = render(build({path: read_source(path, args.source_dir) for path in DIGESTS}))
    if args.check:
        same = OUT_PATH.read_text(encoding="utf-8") == text
        print("the file is what the sources give" if same else "the file differs")
        return 0 if same else 1
    OUT_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
