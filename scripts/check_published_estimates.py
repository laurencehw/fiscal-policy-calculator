#!/usr/bin/env python3
"""Validate the published estimates ledger and its carried-over sources.

Prints every problem reported by ``ledger_problems()`` and
``carried_over_problems()``, followed by a one-line count of records by
verification status. Exits 1 if any problem is found, 0 otherwise.

Usage:
    python scripts/check_published_estimates.py
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.published_estimates import (  # noqa: E402
    VERIFICATION_STATUSES,
    carried_over_problems,
    ledger_problems,
    load_ledger,
)


def _status_summary() -> str:
    try:
        ledger = load_ledger()
    except Exception as exc:
        return f"Published estimates: could not load ledger ({exc})"

    counts: Counter[str] = Counter()
    total = 0
    for records in ledger.values():
        for record in records:
            total += 1
            prov = record.get("provenance") if isinstance(record, dict) else None
            status = prov.get("verification_status") if isinstance(prov, dict) else None
            counts[str(status)] += 1

    parts = [f"{status}={counts.get(status, 0)}" for status in VERIFICATION_STATUSES]
    extra = sorted(set(counts) - set(VERIFICATION_STATUSES))
    for status in extra:
        parts.append(f"{status}={counts[status]}")
    return f"Published estimates: {total} total ({', '.join(parts)})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.parse_args(argv)

    problems = ledger_problems() + carried_over_problems()
    for problem in problems:
        print(f"ERROR: {problem}")
    print(_status_summary())
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
