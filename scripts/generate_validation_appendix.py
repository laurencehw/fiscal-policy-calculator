#!/usr/bin/env python3
"""
Generate a manuscript-facing validation appendix in markdown.

It covers every comparison on the scorecard, the one that
``scripts/run_validation_dashboard.py`` prints, and gives each kind of check its
own average. It takes about 25 seconds.

Usage:
    python scripts/generate_validation_appendix.py
    python scripts/generate_validation_appendix.py --output docs/validation_appendix_generated.md
"""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.core import ValidationResult  # noqa: E402
from fiscal_model.validation.reporting import generate_validation_report  # noqa: E402
from fiscal_model.validation.scorecard import DEFAULT_RUNNERS  # noqa: E402


def collect_validation_results() -> list[ValidationResult]:
    """Every comparison on the scorecard, in alphabetical order."""
    results = [
        result for runner in DEFAULT_RUNNERS.values() for result in runner(verbose=False)
    ]
    return sorted(results, key=lambda result: result.policy_name.lower())


def main() -> int:
    """Generate the appendix and print it or write it to disk."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path for the generated markdown appendix.",
    )
    args = parser.parse_args()

    report = generate_validation_report(collect_validation_results())

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"Wrote validation appendix to {args.output}")
    else:
        print(report)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
