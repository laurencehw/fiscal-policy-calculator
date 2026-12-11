#!/usr/bin/env python3
"""
Report the CBO 2027 blind test (``fiscal_model/validation/blind_cbo2027.py``).

By default this prints the **archived** result of 2026-12-11: the original
blind reading and, beside it, the corrected-entry reading for the three
surtax rows. Nothing in the default output is recomputed, so the blind
headline cannot move when the engine does.

``--current`` scores every row on the engine in this checkout and prints that
as a separate, dated reading that is **not** the blind test. Rows that have
left the blind battery are marked. Repeat and new designs are never averaged
together, and neither is pooled with any other tier.

Usage:
    python scripts/cbo2027_blind_test.py
    python scripts/cbo2027_blind_test.py --current [--json]
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.blind_cbo2027 import (  # noqa: E402
    RETIRED_FROM_BLIND,
    blind_cases,
    corrected_entry,
    design_group,
    load_archive,
)
from fiscal_model.validation.core import validate_policy  # noqa: E402
from fiscal_model.validation.current_evidence import reform_design  # noqa: E402

GAP_NOTE_THRESHOLD_PCT = 15.0


def _head() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT,
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _summary(rows: list[dict]) -> dict:
    """Full precision throughout; only the display rounds."""
    errors = [abs(r["percent_difference"]) for r in rows if "percent_difference" in r]
    out: dict = {"entered": len(rows), "scored": len(errors)}
    if errors:
        out["mean_abs_error"] = statistics.fmean(errors)
        out["median_abs_error"] = statistics.median(errors)
        out["within_15"] = sum(e <= 15 for e in errors)
        out["within_25"] = sum(e <= 25 for e in errors)
    return out


def _score(case) -> dict:
    result = validate_policy(case.score)
    if result is None:
        return {"error": "no constructible shape"}
    return {
        "model_10yr_billions": float(result.model_10yr),
        "percent_difference": float(result.percent_difference),
        "direction_match": bool(result.direction_match),
    }


def build_current_reading() -> dict:
    """Every row on this checkout's engine. Not the blind test."""
    rows = []
    for case in blind_cases():
        row = {
            "case_id": case.case_id,
            "design": reform_design(case.case_id),
            "group": design_group(case),
            "published_10yr_billions": case.score.ten_year_cost,
            "retired_from_blind": RETIRED_FROM_BLIND.get(case.case_id),
            **_score(case),
        }
        fixed = corrected_entry(case)
        if fixed is not None:
            row["corrected_entry"] = _score(fixed)
        rows.append(row)
    return {
        "status": "current-engine reading; NOT the blind test",
        "model_revision": _head(),
        "repeat_designs_as_entered": _summary([r for r in rows if r["group"] == "repeat"]),
        "new_designs_as_entered": _summary([r for r in rows if r["group"] == "new"]),
        "rows": rows,
    }


def _print_group(rows: list[dict], group: str) -> None:
    for r in rows:
        if r["group"] != group:
            continue
        print(
            f"    {r['case_id']:<46}{r['published_10yr_billions']:>+9.1f}  "
            f"model {r['model_10yr_billions']:+9.1f}  gap {r['percent_difference']:+6.1f}%"
        )


def print_archive() -> None:
    a = load_archive()
    print("=" * 78)
    print(f"CBO 2027 BLIND TEST - {a['volume']}")
    print(
        f"ORIGINAL RESULT, scored {a['scored_on']} at engine pin "
        f"{a['engine_pin'][:10]} (archived; not recomputed)"
    )
    print("=" * 78)
    for group, key in (("repeat", "repeat_designs"), ("new", "new_designs")):
        s = a[key]
        print(f"\n  {group.upper()} DESIGNS ({s['scored']} rows)")
        _print_group(a["rows"], group)
        if group == "repeat":
            print(
                f"    mean {s['mean_abs_error']}%, median {s['median_abs_error']}%, "
                f"{s['within_15']}/{s['scored']} within 15%, "
                f"{s['within_25']}/{s['scored']} within 25%, "
                f"{s['outside_class_band']} outside their class band"
            )
    c = a["corrected_entry_reading"]
    print(f"\n  CORRECTED ENTRY ({c['status']})")
    for group in ("repeat", "new"):
        _print_group(c["rows"], group)
    s = c["repeat_designs"]
    print(
        f"    repeat designs with the two corrected rows: mean {s['mean_abs_error']}%, "
        f"median {s['median_abs_error']}%, {s['within_15']}/14 within 15%, "
        f"{s['within_25']}/14 within 25%, {s['outside_class_band']} outside their class band"
    )
    print("\n  Never pooled: repeat and new designs are not averaged together.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--current", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.current:
        if args.json:
            print(json.dumps(load_archive(), indent=2))
        else:
            print_archive()
        return 0
    reading = build_current_reading()
    if args.json:
        print(json.dumps(reading, indent=2))
        return 0
    print("=" * 78)
    print(f"CURRENT-ENGINE READING at {reading['model_revision'][:10]} - NOT THE BLIND TEST")
    print("=" * 78)
    for r in reading["rows"]:
        tag = "  [retired from blind]" if r["retired_from_blind"] else ""
        print(
            f"  {r['case_id']:<46}{r['published_10yr_billions']:>+9.1f}  "
            f"model {r['model_10yr_billions']:+9.1f}  gap {r['percent_difference']:+6.1f}%{tag}"
        )
        if "corrected_entry" in r:
            c = r["corrected_entry"]
            print(
                f"  {'  corrected entry (AGI column)':<55}  "
                f"model {c['model_10yr_billions']:+9.1f}  gap {c['percent_difference']:+6.1f}%"
            )
    s = reading["repeat_designs_as_entered"]
    print(f"  repeat designs as entered: mean {s['mean_abs_error']:.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
