#!/usr/bin/env python3
"""Who gets tips or overtime pay, by pay, from the Census Bureau's monthly survey.

Writes ``fiscal_model/data_files/deductions/tips_overtime_by_pay_2025.csv``, which
:mod:`fiscal_model.temporary_deductions` reads. The plan is
``planning/lanes/REVIEW_who_claims_tips_and_overtime.md``.

The Current Population Survey asks a quarter of its households each month what they earn. The files
of 2025 are at https://www2.census.gov/programs-surveys/cps/datasets/2025/basic/ (jan25pub.zip to
dec25pub.zip, 111 MB; October had no survey). They are not in the repository. Unpack them into a
folder of their own and run::

    python -I scripts/build_tips_overtime_by_pay.py <folder>

Employees are ranked by usual weekly pay and cut into 20 groups of the same size. Tips come from the
Treasury's shares for each occupation (``tipped_occupations_2023.csv``). Overtime is what people paid
by the hour get for more than 40 hours at their main job in the week of the survey. Farm workers are
left out. It also prints what the survey makes of a whole year, which sets nothing.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1] / "fiscal_model" / "data_files" / "deductions"
OCCUPATIONS = HERE / "tipped_occupations_2023.csv"
TABLE = HERE / "tips_overtime_by_pay_2025.csv"

GROUPS = 20
KINDS = ("tips", "overtime")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "nov", "dec")
#: First and last column of each item in the public files of 2025, counted from 1.
COLUMNS = {
    "asked": (498, 499),  # PRERELG, 1 for people who are asked about pay
    "major": (486, 487),  # PRMJOCC1, 6 for farming, fishing and forestry
    "occupation": (860, 863),  # PTIO1OCD
    "hourly": (506, 507),  # PEERNHRY, 1 for people paid by the hour
    "wage": (520, 523),  # PTERNHLY, hourly and without overtime pay and tips, in cents
    "pay": (527, 534),  # PTERNWA, weekly, in cents
    "hours": (243, 244),  # PEHRACT1, worked last week at the main job
    "weight": (603, 612),  # PWORWGT, with four decimals
}
FARMING = 6
FULL_WEEK = 40.0
#: The part of an hour's wage that overtime pay adds to it, 29 U.S.C. 207(a).
PREMIUM = 0.5

HEADER = """\
# Employees by usual weekly pay in 2025, in 20 groups of the same size: who gets tips or overtime pay.
#   Written by scripts/build_tips_overtime_by_pay.py. Not fitted to any score.
# Sources: Census Bureau, Current Population Survey, basic monthly files of 2025 without October,
#   https://www2.census.gov/programs-surveys/cps/datasets/2025/basic/ (downloaded 2027-01-02), and
#   tipped_occupations_2023.csv.
# weekly_pay_from: the lowest pay in the group, in dollars. people: in the survey.
# tips: the share with tips in a year, from the Treasury's shares by occupation. tips_of_pay: their tips
#   over their pay.
# overtime: the share paid by the hour who worked more than 40 hours in the week of the survey.
#   overtime_of_pay: half the hourly wage for every hour above 40, over the weekly pay of these people.
"""


def tipped_occupations() -> dict[int, tuple[float, float]]:
    """The share with tips and their tips over wages, by the survey's occupation code."""
    with OCCUPATIONS.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    return {
        int(code): (float(row["with_tips"]) / 100.0, float(row["of_wages"]) / 100.0)
        for row in rows
        for code in row["survey_codes"].split()
    }


def read_survey(folder: Path) -> dict[str, np.ndarray]:
    """The employees who were asked about pay, in all months together."""
    found: dict[str, list[float]] = {name: [] for name in COLUMNS}
    for month in MONTHS:
        with (folder / f"{month}25pub.dat").open(encoding="latin-1") as fh:
            for line in fh:
                item = {name: line[a - 1 : b].strip() for name, (a, b) in COLUMNS.items()}
                if item["asked"] == "1" and float(item["pay"]) > 0.0:
                    for name, value in item.items():
                        found[name].append(float(value))
    return {name: np.array(values) for name, values in found.items()}


def tips_and_premiums(who: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Of each employee: the share with tips and their tips over wages, and a week's extra half."""
    occupations = tipped_occupations()
    nobody = (0.0, 0.0)
    tipped = np.array([occupations.get(int(code), nobody) for code in who["occupation"]])
    above = np.maximum(who["hours"] - FULL_WEEK, 0.0)
    above[(who["hourly"] != 1) | (who["major"] == FARMING)] = 0.0
    return tipped, PREMIUM * who["wage"] / 100.0 * above


def in_a_year(who: dict[str, np.ndarray]) -> dict[str, float]:
    """Millions of people and $ billions in 2025, for the checks in the plan."""
    tipped, premium = tips_and_premiums(who)
    weight, pay = who["weight"] / 1e4 / len(MONTHS), who["pay"] / 100.0
    return {
        "people with tips": float((weight * tipped[:, 0]).sum()) / 1e6,
        "tips": float((weight * tipped.prod(axis=1) * pay).sum()) * 52.0 / 1e9,
        "people with overtime in a week": float(weight[premium > 0.0].sum()) / 1e6,
        "the extra half of overtime pay": float((weight * premium).sum()) * 52.0 / 1e9,
    }


def table_by_pay(who: dict[str, np.ndarray], groups: int = GROUPS) -> list[dict[str, float]]:
    """One line for each group of employees, the lowest paid first."""
    tipped, premium = tips_and_premiums(who)
    weight, pay = who["weight"] / 1e4, who["pay"] / 100.0

    order = np.argsort(pay, kind="stable")
    below = np.empty(len(pay))
    below[order] = (np.cumsum(weight[order]) - weight[order] / 2.0) / weight.sum()
    group = np.minimum((groups * below).astype(int), groups - 1)

    def total(values: np.ndarray) -> np.ndarray:
        return np.bincount(group, weights=weight * values, minlength=groups)

    with_overtime = (premium > 0.0).astype(float)
    people = total(np.ones(len(pay)))
    tips = total(tipped[:, 0])
    overtime = total(with_overtime)
    return [
        {
            "group": number + 1,
            "weekly_pay_from": float(pay[group == number].min()),
            "people": int((group == number).sum()),
            "tips": tips[number] / people[number],
            "tips_of_pay": total(tipped.prod(axis=1) * pay)[number]
            / total(tipped[:, 0] * pay)[number],
            "overtime": overtime[number] / people[number],
            "overtime_of_pay": total(premium)[number] / total(with_overtime * pay)[number],
        }
        for number in range(groups)
    ]


def main(folder: str) -> None:
    who = read_survey(Path(folder))
    for name, value in in_a_year(who).items():
        print(f"{name}: {value:.2f}")
    rows = table_by_pay(who)
    with TABLE.open("w", encoding="utf-8", newline="") as fh:
        fh.write(HEADER)
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            shares = {name: f"{value:.5f}" for name, value in row.items() if name.startswith(KINDS)}
            pay = f"{row['weekly_pay_from']:.0f}"
            writer.writerow({**row, **shares, "weekly_pay_from": pay})


if __name__ == "__main__":
    main(sys.argv[1])
