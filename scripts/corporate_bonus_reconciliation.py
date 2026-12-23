"""Reconcile the 15% corporate preset's bundled depreciation leg (review task 03).

Outside review, 12 Dec 2026: the Trump Corporate 15% preset scores +$1,230.2B
on FY2026-2035 where Tailor's rate-only run scores +$941.7B. This script runs
the preset's own factory twice, identical except for
``extend_bonus_depreciation``, through the scorer the site export uses, and
prints each leg year by year beside what current law already contains.

Those two figures are on CBO's February 2024 receipts. Since 2026-12-23 a
current score reads February 2026's, and so does a rerun of this script.

Nothing here changes a score. It prints:

1. the static rate leg, the depreciation leg, the behavioral offset and the
   conventional result, by fiscal year, for both runs;
2. the fixed -$28B/yr the depreciation leg books, and where it comes from
   (``CorporateTaxPolicy._estimate_bonus_depreciation_effect``: no source);
3. JCT's JCX-35-25 line for P.L. 119-21's permanent 100% expensing
   (``pl119_21_full_expensing``), which is already in the current-law
   baseline, so extending bonus depreciation has no incremental effect on it;
4. the published conventional range for the rate cut alone ($595.0B PWBM,
   $673.1B Tax Foundation, both FY2025-2034), with the catalog's rounded
   $673.0B list price named as the same figure.

    python scripts/corporate_bonus_reconciliation.py
    python scripts/corporate_bonus_reconciliation.py --json
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

JCT_FILE = ROOT / "fiscal_model" / "data_files" / "validation" / "pl119_21_jct_line_items.csv"


def _jct_full_expensing() -> dict[str, Any]:
    with JCT_FILE.open(encoding="utf-8") as fh:
        lines = [line for line in fh if not line.startswith("#")]
    for row in csv.DictReader(lines):
        if row.get("provision_id") == "pl119_21_full_expensing":
            return dict(row)
    raise SystemExit("pl119_21_full_expensing not found in pl119_21_jct_line_items.csv")


def _run(bonus: bool) -> dict[str, Any]:
    import api
    from fiscal_model.preset_ids import resolve_preset

    label = resolve_preset("corporate-15pct")
    policy, real = api._build_preset_policy(label)
    policy = dataclasses.replace(policy, extend_bonus_depreciation=bonus)
    scorer = api.FiscalPolicyScorer(
        start_year=max(int(policy.start_year), api.APP_DEFAULT_START_YEAR), use_real_data=real
    )
    r = scorer.score_policy(policy, dynamic=False)
    years = [int(y) for y in r.baseline.years][: len(r.final_deficit_effect)]

    def arr(x: Any) -> list[float]:
        return [float(v) for v in np.asarray(x, dtype=float)]

    return {
        "extend_bonus_depreciation": bonus,
        "label": label,
        "mode": getattr(policy, "mode", None),
        "start_year": int(policy.start_year),
        "years": years,
        "static_revenue_effect": arr(r.static_revenue_effect),
        "behavioral_offset": arr(r.behavioral_offset),
        "final_deficit_effect": arr(r.final_deficit_effect),
        "ten_year": float(np.sum(r.final_deficit_effect)),
        "depreciation_leg_per_year": float(policy._estimate_bonus_depreciation_effect()),
    }


def build() -> dict[str, Any]:
    bundled = _run(True)
    rate_only = _run(False)
    diff = [
        a - b
        for a, b in zip(
            bundled["final_deficit_effect"], rate_only["final_deficit_effect"], strict=True
        )
    ]
    return {
        "bundled": bundled,
        "rate_only": rate_only,
        "difference_by_year": diff,
        "difference_ten_year": bundled["ten_year"] - rate_only["ten_year"],
        "jct_full_expensing": _jct_full_expensing(),
        "published_rate_only": {
            "low": {
                "billions": 595.0,
                "producer": "Penn Wharton Budget Model",
                "window": "FY2025-2034",
            },
            "high": {"billions": 673.1, "producer": "Tax Foundation", "window": "FY2025-2034"},
            "catalog_list_price": {
                "billions": 673.0,
                "note": "the Tax Foundation figure, rounded in fiscal_model/app_data.py",
            },
        },
    }


def _fmt(x: float) -> str:
    return f"{x:+,.1f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    out = build()
    if args.json:
        print(json.dumps(out, indent=2))
        return 0
    b, r = out["bundled"], out["rate_only"]
    print(
        f"Preset: {b['label']}  mode={b['mode']}  start={b['start_year']}  (deficit convention, $B)"
    )
    print(f"{'FY':>6} {'bundled':>10} {'rate-only':>10} {'diff':>9}")
    for i, y in enumerate(b["years"]):
        print(
            f"{y:>6} {_fmt(b['final_deficit_effect'][i]):>10} {_fmt(r['final_deficit_effect'][i]):>10} {_fmt(out['difference_by_year'][i]):>9}"
        )
    print(
        f"{'10-yr':>6} {_fmt(b['ten_year']):>10} {_fmt(r['ten_year']):>10} {_fmt(out['difference_ten_year']):>9}"
    )
    print()
    print(
        f"Static revenue (rev. convention): bundled {_fmt(sum(b['static_revenue_effect']))}, rate-only {_fmt(sum(r['static_revenue_effect']))}"
    )
    print(
        f"Behavioral offset:                bundled {_fmt(sum(b['behavioral_offset']))}, rate-only {_fmt(sum(r['behavioral_offset']))}"
    )
    print(
        f"Depreciation leg booked: {b['depreciation_leg_per_year']:+.1f}/yr revenue, unsourced (corporate.py _estimate_bonus_depreciation_effect)"
    )
    j = out["jct_full_expensing"]
    print()
    print("Current law already contains permanent 100% expensing:")
    print(
        f"  JCX-35-25 {j['chapter'].split(':')[0]} item {j['jct_item']}: {j['provision']} ({j['effective']}), "
        f"{float(j['deficit_effect_10yr_billions']):+,.2f}B deficit effect FY2025-2034. Already law, so an extension adds nothing on current law."
    )
    p = out["published_rate_only"]
    print()
    print(
        f"Published rate-only range: {_fmt(p['low']['billions'])} ({p['low']['producer']}) to "
        f"{_fmt(p['high']['billions'])} ({p['high']['producer']}), both {p['high']['window']}; "
        f"catalog list price {_fmt(p['catalog_list_price']['billions'])} is the Tax Foundation figure rounded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
