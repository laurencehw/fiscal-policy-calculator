#!/usr/bin/env python3
"""Validate benchmark miss explanations, number tracing, and coverage.

Prints every problem reported by ``miss_problems()``, every untraced number
from ``untraced_numbers()``, and any coverage gaps from ``coverage_gaps()``,
followed by counts by status and by cause code. Exits 1 on any problem or
untraced number, 0 otherwise (coverage gaps are informational).

Usage:
    python scripts/check_miss_explanations.py
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.miss_explanations import (  # noqa: E402
    MISS_CAUSES,
    STATUSES,
    coverage_gaps,
    load_miss_explanations,
    miss_problems,
    untraced_numbers,
)


def _summaries() -> tuple[str, str]:
    try:
        data = load_miss_explanations()
    except Exception as exc:
        return (
            f"Miss explanations: could not load file ({exc})",
            "Cause counts: unavailable",
        )

    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        return (
            "Miss explanations: entries missing or not a mapping",
            "Cause counts: unavailable",
        )

    status_counts: Counter[str] = Counter()
    cause_counts: Counter[str] = Counter()
    empty_causes = 0

    for entry in entries.values():
        if not isinstance(entry, dict):
            continue
        status_counts[str(entry.get("status"))] += 1
        causes = entry.get("causes")
        if isinstance(causes, list):
            if not causes:
                empty_causes += 1
            for cause in causes:
                if isinstance(cause, dict):
                    cause_counts[str(cause.get("code"))] += 1

    status_parts = [f"{s}={status_counts.get(s, 0)}" for s in STATUSES]
    extra_statuses = sorted(set(status_counts) - set(STATUSES))
    for status in extra_statuses:
        status_parts.append(f"{status}={status_counts[status]}")
    status_parts.append(f"empty_causes={empty_causes}")

    cause_parts = [f"{code}={cause_counts.get(code, 0)}" for code in MISS_CAUSES]
    extra_causes = sorted(set(cause_counts) - set(MISS_CAUSES))
    for code in extra_causes:
        cause_parts.append(f"{code}={cause_counts[code]}")

    return (
        f"Miss explanations: {len(entries)} total ({', '.join(status_parts)})",
        f"Cause counts: {', '.join(cause_parts)}",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.parse_args(argv)

    problems = miss_problems()
    untraced = untraced_numbers()
    gaps = coverage_gaps()

    for problem in problems:
        print(f"ERROR: {problem}")
    for finding in untraced:
        print(f"UNTRACED: {finding}")
    for gap in gaps:
        print(f"COVERAGE GAP: {gap}")

    status_line, cause_line = _summaries()
    print(status_line)
    print(cause_line)
    return 1 if (problems or untraced) else 0


if __name__ == "__main__":
    raise SystemExit(main())
