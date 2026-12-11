#!/usr/bin/env python3
"""
Report the CBO 2027 blind test (``fiscal_model/validation/blind_cbo2027.py``).

Repeat designs and new designs are summarised separately and never averaged
together; neither is pooled with the 44-row pre-registered tier or the sealed
Tax Foundation rows. Rows whose scoring is still off are listed as entered.

Usage:
    python scripts/cbo2027_blind_test.py
    python scripts/cbo2027_blind_test.py --json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.blind_cbo2027 import (  # noqa: E402
    ENGINE_PIN,
    VOLUME,
    blind_cases,
    design_group,
    load_classification,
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
    scored = [r for r in rows if "abs_percent_error" in r]
    errors = sorted(r["abs_percent_error"] for r in scored)
    out: dict = {"entered": len(rows), "scored": len(scored)}
    if scored:
        n = len(errors)
        out["mean_abs_error"] = round(sum(errors) / n, 1)
        out["median_abs_error"] = round(
            errors[n // 2] if n % 2 else (errors[n // 2 - 1] + errors[n // 2]) / 2, 1
        )
        out["within_15"] = sum(e <= 15 for e in errors)
        out["within_25"] = sum(e <= 25 for e in errors)
    return out


def build_report() -> dict:
    rows = []
    for case in blind_cases():
        row = {
            "case_id": case.case_id,
            "design": reform_design(case.case_id),
            "group": design_group(case),
            "name": case.score.name,
            "published_10yr_billions": case.score.ten_year_cost,
            "source": case.score.source.value,
            "page": case.read_from,
            "scoring_enabled": case.scoring_enabled,
            "limitations": list(case.limitations),
        }
        if case.scoring_enabled:
            result = validate_policy(case.score)
            if result is None:
                row["error"] = "no constructible shape"
            else:
                row["model_10yr_billions"] = round(result.model_10yr, 1)
                row["percent_difference"] = round(result.percent_difference, 1)
                row["abs_percent_error"] = round(abs(result.percent_difference), 1)
                row["direction_match"] = bool(result.direction_match)
                row["needs_gap_note"] = row["abs_percent_error"] >= GAP_NOTE_THRESHOLD_PCT
        rows.append(row)
    verdicts = Counter(r["verdict"] for r in load_classification())
    options_runnable = len({
        r["option"] for r in load_classification() if r["verdict"] == "runnable"
    })
    return {
        "volume": VOLUME,
        "engine_pin": ENGINE_PIN,
        "run_at_commit": _head(),
        "classification": {
            "options": len({r["option"] for r in load_classification()}),
            "options_with_a_runnable_row": options_runnable,
            "lines": dict(verdicts),
        },
        "repeat_designs": _summary([r for r in rows if r["group"] == "repeat"]),
        "new_designs": _summary([r for r in rows if r["group"] == "new"]),
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = build_report()
    if args.json:
        print(json.dumps(report, indent=2, default=lambda o: o.item()))
        return 0
    c = report["classification"]
    print("=" * 78)
    print(f"CBO 2027 BLIND TEST - {report['volume']}")
    print(f"engine pin {report['engine_pin'][:10]}, run at {report['run_at_commit'][:10]}")
    print("=" * 78)
    print(
        f"  {c['options']} options classified; {c['options_with_a_runnable_row']} "
        f"have a runnable row; {len(report['rows'])} rows entered."
    )
    for group in ("repeat", "new"):
        s = report[f"{group}_designs"]
        print(f"\n  {group.upper()} DESIGNS ({s['entered']} rows, {s['scored']} scored)")
        for r in report["rows"]:
            if r["group"] != group:
                continue
            if "abs_percent_error" in r:
                tail = (
                    f"model {r['model_10yr_billions']:+9.1f}  "
                    f"gap {r['percent_difference']:+6.1f}%"
                    + ("" if r["direction_match"] else "  WRONG SIGN")
                )
            else:
                tail = "entered, not yet scored"
            print(f"    {r['case_id']:<46}{r['published_10yr_billions']:>+9.1f}  {tail}")
        if s.get("mean_abs_error") is not None:
            print(
                f"    mean {s['mean_abs_error']}%, median {s['median_abs_error']}%, "
                f"{s['within_15']}/{s['scored']} within 15%, "
                f"{s['within_25']}/{s['scored']} within 25%"
            )
    print("\n  Never pooled: repeat and new designs are not averaged together.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
