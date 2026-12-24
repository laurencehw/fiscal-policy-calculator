#!/usr/bin/env python3
"""
Print the calculator's estimates of IRS money beside CBO's.

    python scripts/irs_funding_tests.py

First the eight readings of CBO's method on the three cases that choose between them,
then the chosen reading on six other estimates, year by year.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from fiscal_model.enforcement import cbo_estimate  # noqa: E402
from fiscal_model.validation.irs_funding_cases import (  # noqa: E402
    ALL_READINGS,
    SETTLING_CASES,
    TEST_CASES,
    average_gap,
    closest_reading,
    gap,
    passes,
    revenue_by_year,
)


def main() -> int:
    print("Average gap on the three cases in CBO's February 2024 report")
    for reading in sorted(ALL_READINGS, key=lambda r: average_gap(SETTLING_CASES, r)):
        gaps = "  ".join(f"{gap(case, reading):+7.1%}" for case in SETTLING_CASES)
        tests = average_gap(TEST_CASES, reading)
        print(f"  {average_gap(SETTLING_CASES, reading):6.1%}  ({gaps})  six tests {tests:6.1%}")
        print(f"          {reading}")

    chosen = closest_reading()
    print(f"\nThe closest, {chosen}, beside CBO, $ billions")
    for case in (*SETTLING_CASES, *TEST_CASES):
        ours = revenue_by_year(case, chosen)
        theirs = cbo_estimate(case.estimate)["revenue"]
        print(f"\n{case.title}: {sum(ours.values()):.1f} against {case.printed:.1f}, "
              f"{gap(case, chosen):+.1%}")
        for label, path in (("CBO", theirs), ("here", ours)):
            print(f"  {label:<5}" + "".join(f"{path[year]:8.1f}" for year in sorted(path)))

    print(f"\nSix tests: average gap {average_gap(TEST_CASES, chosen):.1%}, "
          f"{'inside' if passes(chosen) else 'OUTSIDE'} the plan's limits")
    return 0 if passes(chosen) else 1


if __name__ == "__main__":
    raise SystemExit(main())
