#!/usr/bin/env python3
"""
Print the "Who pays" calculation beside eight published distribution tables.

    python scripts/distribution_tests.py

A table that prints the number of units in each group is followed by the readings
that depend on a choice in the matching: groups sized by their share of all tax
units instead of by their number, and, for the SALT cap, 10% more units in each
class above $200,000. The choices and the reasons for them are in
``planning/lanes/REVIEW_distribution_sources.md``. The two tables on payroll taxes
name their groups by shares of all families, so there is nothing to choose.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from fiscal_model.microsim.population import without_dependents  # noqa: E402
from fiscal_model.microsim.year_law import FILE_YEAR, households_in  # noqa: E402
from fiscal_model.validation.benchmark_runners import (  # noqa: E402
    default_model_runner,
    shares_by_count,
)
from fiscal_model.validation.cbo_distributions import (  # noqa: E402
    DISTRIBUTIONAL_BENCHMARKS,
    BenchmarkComparison,
    DistributionalBenchmark,
    compare_distribution,
    format_comparison,
)


def _line(label: str, comparison: BenchmarkComparison) -> str:
    largest = comparison.largest_gap
    return (
        f"  {label}: average gap {comparison.mean_absolute_share_error_pp:.2f} pp, "
        f"largest {largest.gap_pp:+.1f} pp ({largest.group}), "
        f"{comparison.share_to_move_pp:.1f}% in a different group"
    )


def _other_readings(benchmark: DistributionalBenchmark) -> list[str]:
    if benchmark.units_are_percent:
        return []
    units = [row.units for row in benchmark.rows]
    families = households_in(max(benchmark.analysis_year, FILE_YEAR))
    in_file = float(without_dependents(families)["weight"].sum())
    by_share = [count * in_file / sum(units) for count in units]
    readings = [("Groups sized by share of units", by_share)]
    if benchmark.policy_id == "jct_salt_cap_2019":
        # The last three classes are the ones above $200,000.
        more_at_top = [*units[:-3], *(count * 1.1 for count in units[-3:])]
        readings.append(("10% more units in each class above $200,000", more_at_top))
    return [
        _line(label, compare_distribution(shares_by_count(benchmark, counts), benchmark))
        for label, counts in readings
    ]


def main() -> int:
    for benchmark in DISTRIBUTIONAL_BENCHMARKS:
        comparison = compare_distribution(default_model_runner(benchmark), benchmark)
        print("\n".join([format_comparison(comparison), *_other_readings(benchmark)]))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
