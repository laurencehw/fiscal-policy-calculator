#!/usr/bin/env python3
"""
Lane BT6: the employer-health cap with the level dated and the medians anchored.

``planning/lanes/BT6_employer_health_level_dating.md``. A controlled reading for
each *Options* edition's income-tax-only cap; nothing shipped reads this path
and no published score moves.

Two changes are applied together, because lane BT2 measured that either alone
moves the earlier editions in opposite directions:

1. each tier's median premium in the first cap year is set to the limit CBO's
   own text calls the 50th percentile (lane BT2's anchoring, reused);
2. the expenditure level (``annual_cost``, $250B) is treated as a figure for
   ``LEVEL_YEAR`` and carried to the policy's first year on the scored vintage's
   own nominal-GDP path, instead of being stamped at the first year whichever
   year that is.

``LEVEL_YEAR`` is an ASSUMPTION, registered as one: the module's record carries
no year for the $250B. 2024 is the year of the premium distribution's own level
(KFF 2024), which is the only dated quantity the level is multiplied with.

    python scripts/bt6_employer_health_dated_level.py [--json]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fiscal_model import cbo_baseline_data
from fiscal_model import tax_expenditure_distributions as ted
from fiscal_model.tax_expenditure_distributions import (
    PremiumDistribution,
    load_premium_distribution,
)
from fiscal_model.tax_expenditures_core import JCT_TAX_EXPENDITURES
from fiscal_model.validation.core import _resolve_vintage
from scripts.employer_health_above_cap import (
    EDITIONS,
    _anchored,
    _model_total,
    _score,
)

#: Assumed year of the $250B level. See the module docstring.
LEVEL_YEAR = 2024

#: Registered before any module file was opened (percent the reading falls
#: short of the published figure), under the stated ``LEVEL_YEAR`` assumption
#: and "about 4% a year". Band: +/- 5 points.
REGISTERED_SHORTFALL_PCT = {
    "cbo2023_opt6_employer_health_income_only": 19.0,
    "cbo_opt56_employer_health_income_only": 18.0,
    "cbo2027_opt41_employer_health_income_only": 25.0,
}
REGISTERED_BAND_POINTS = 5.0


def level_factor(score, first_year: int) -> float:
    """Nominal GDP in the first cap year over ``LEVEL_YEAR``, on the row's vintage."""
    vintage = _resolve_vintage(score)
    key = getattr(vintage, "value", None) or "cbo_feb_2026"
    gdp = cbo_baseline_data.nominal_gdp_table(key)
    if not gdp or LEVEL_YEAR not in gdp or first_year not in gdp:
        raise SystemExit(f"{key}: no nominal GDP for {LEVEL_YEAR} or {first_year}")
    return float(gdp[first_year]) / float(gdp[LEVEL_YEAR])


def readings() -> list[dict]:
    dist = load_premium_distribution()
    record = JCT_TAX_EXPENDITURES["employer_health"]
    out = []
    for label, row_id, _ in EDITIONS:
        score = _score(row_id)
        caps = dict(score.expenditure_caps_by_tier)
        first = int(score.effective_start_year)
        published = float(score.ten_year_cost)
        today = _model_total(score)
        factor = level_factor(score, first)
        moved = _anchored(dist, caps, first)

        def _moved(moved: PremiumDistribution = moved) -> PremiumDistribution:
            return moved

        with mock.patch.object(ted, "load_premium_distribution", _moved), \
             mock.patch("fiscal_model.tax_expenditures_core.load_premium_distribution", _moved):
            anchored = _model_total(score)
            with mock.patch.dict(record, {"annual_cost": float(record["annual_cost"]) * factor}):
                both = _model_total(score)
        with mock.patch.dict(record, {"annual_cost": float(record["annual_cost"]) * factor}):
            dated_only = _model_total(score)

        def short(value: float, published: float = published) -> float:
            return (abs(published) - abs(value)) / abs(published) * 100.0

        out.append({
            "edition": label,
            "row": row_id,
            "first_year_of_limit": first,
            "level_factor": round(factor, 4),
            "published": round(published, 1),
            "today": round(today, 1),
            "today_shortfall_pct": round(short(today), 1),
            "anchored_only": round(anchored, 1),
            "anchored_only_shortfall_pct": round(short(anchored), 1),
            "dated_only": round(dated_only, 1),
            "dated_only_shortfall_pct": round(short(dated_only), 1),
            "anchored_and_dated": round(both, 1),
            "anchored_and_dated_shortfall_pct": round(short(both), 1),
            "registered_shortfall_pct": REGISTERED_SHORTFALL_PCT[row_id],
        })
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    rows = readings()
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print(f"level year assumed: {LEVEL_YEAR}; shortfall = percent below the published figure "
          "(negative = above)\n")
    print(f"{'edition':27s} {'factor':>6s} {'published':>9s} {'today':>14s} "
          f"{'anchored only':>14s} {'dated only':>14s} {'both':>14s} {'registered':>10s}")
    for r in rows:
        def cell(key: str, r: dict = r) -> str:
            return f"{r[key]:7,.1f} {r[key + '_shortfall_pct']:+5.1f}%"
        print(f"{r['edition']:27s} {r['level_factor']:6.3f} {r['published']:9,.1f} "
              f"{cell('today'):>14s} {cell('anchored_only'):>14s} {cell('dated_only'):>14s} "
              f"{cell('anchored_and_dated'):>14s} {r['registered_shortfall_pct']:9.0f}%")
    spread = [r["anchored_and_dated_shortfall_pct"] for r in rows]
    print(f"\nspread of the anchored-and-dated shortfall across editions: "
          f"{max(spread) - min(spread):.1f} points")
    return 0


if __name__ == "__main__":
    sys.exit(main())
