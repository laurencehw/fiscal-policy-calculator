"""Lane BT4: two readings of CBO's 2026 volume that the blind test could not express.

Neither figure is blind: both published numbers were read before these rows
existed. Neither row is in the blind battery or in any tier.

* Option 63, two points on all imported goods, through the generic tariff
  shape added in this lane. Since 27 December 2026 the scorecard has the same
  comparison as a row (``tariff_all_imports_2_points``), and both give the same
  score (``tests/test_bt4_tariff_shape.py``).
* Alternative 48.2, a 2% payroll tax on all compensation, as arithmetic on the
  scored 48.1 row: each year's result is scaled by the ratio of a wider base to
  covered earnings, where the addition is CBO's own February 2026 projection of
  compensation of employees less wages and salaries. No module reads that base.

    python scripts/bt4_not_blind_readings.py [--json]
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.payroll import covered_earnings_to_wages  # noqa: E402
from fiscal_model.validation.blind_cbo2027 import blind_cases, not_blind_scores  # noqa: E402
from fiscal_model.validation.core import (  # noqa: E402
    _resolve_vintage,
    _resolve_window_start,
    build_scorer_for_vintage,
    create_policy_from_score,
)

CBO_ECONOMIC_FILE = (
    PROJECT_ROOT / "fiscal_model" / "data_files" / "cbo_baseline" / "sources" / "cbo-data"
    / "data__economic__economic_projections__fiscal_2026-02.csv"
)
#: CBO option 48, alternative 2, fiscal 2027-2036 (JCT), and the two alternatives' difference.
PUBLISHED_48_2 = 3_689.9
PUBLISHED_48_1 = 2_732.6


def _cbo_series(variable: str) -> dict[int, float]:
    out: dict[int, float] = {}
    with CBO_ECONOMIC_FILE.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["variable"] == variable:
                out[int(row["date"])] = float(row["value"])
    return out


def _run(score):
    vintage = _resolve_vintage(score)
    scorer = build_scorer_for_vintage(vintage, start_year=_resolve_window_start(score))
    return scorer.score_policy(create_policy_from_score(score), dynamic=False)


def tariff_reading() -> dict[str, object]:
    score = next(iter(not_blind_scores().values()))
    result = _run(score)
    model = -float(result.total_10_year_cost)
    published = -float(score.ten_year_cost)
    imports = _cbo_series("imports")
    years = [int(y) for y in result.years]
    return {
        "row": score.policy_id,
        "model_by_year": [-float(v) for v in result.final_deficit_effect],
        "model_10yr_billions": model,
        "published_10yr_billions": published,
        "gap_percent": (model / published - 1.0) * 100.0,
        "cbo_nipa_imports_goods_and_services_first_last": [imports[years[0]], imports[years[-1]]],
    }


def compensation_reading() -> dict[str, object]:
    score = next(c.score for c in blind_cases() if c.case_id == "cbo2027_opt48_new_payroll_2pct")
    result = _run(score)
    years = [int(y) for y in result.years]
    wages, compensation = _cbo_series("wages_and_salaries"), _cbo_series("compensation")
    by_year = [-float(v) for v in result.final_deficit_effect]
    # The factor of the day of this reading, on the wages of February 2024.
    covered = [wages[y] * covered_earnings_to_wages("cbo_feb_2024") for y in years]
    supplements = [compensation[y] - wages[y] for y in years]
    scaled = [m * (c + s) / c for m, c, s in zip(by_year, covered, supplements, strict=True)]
    model_48_1, model_48_2 = sum(by_year), sum(scaled)
    return {
        "covered_earnings_10yr_billions": sum(covered),
        "supplements_10yr_billions": sum(supplements),
        "supplements_over_wages": sum(supplements) / sum(wages[y] for y in years),
        "model_48_1_10yr_billions": model_48_1,
        "model_48_2_10yr_billions": model_48_2,
        "model_difference_10yr_billions": model_48_2 - model_48_1,
        "published_48_2_10yr_billions": PUBLISHED_48_2,
        "published_difference_10yr_billions": PUBLISHED_48_2 - PUBLISHED_48_1,
        "gap_percent_48_2": (model_48_2 / PUBLISHED_48_2 - 1.0) * 100.0,
        "difference_gap_percent": ((model_48_2 - model_48_1) / (PUBLISHED_48_2 - PUBLISHED_48_1) - 1.0) * 100.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    t, c = tariff_reading(), compensation_reading()
    if args.json:
        print(json.dumps({"tariff": t, "compensation": c}, indent=2))
        return 0
    print("NOT BLIND. Both published figures were read before these rows existed.\n")
    print("Option 63, +2 points on all imported goods, on top of the tariffs in force")
    print("  by year: " + " ".join(f"{v:.1f}" for v in t["model_by_year"]))
    print(f"  calculator {t['model_10yr_billions']:,.1f}  published {t['published_10yr_billions']:,.1f}  ({t['gap_percent']:+.1f}%)")
    lo, hi = t["cbo_nipa_imports_goods_and_services_first_last"]
    print(f"  CBO's projected imports of goods and services: ${lo:,.0f}B in 2027, ${hi:,.0f}B in 2036\n")
    print("Alternative 48.2, 2% on all compensation (48.1 scaled by a wider base)")
    print(f"  covered earnings {c['covered_earnings_10yr_billions']:,.0f}; compensation less wages {c['supplements_10yr_billions']:,.0f} "
          f"({c['supplements_over_wages']:.1%} of wages)")
    print(f"  calculator {c['model_48_2_10yr_billions']:,.1f}  published {c['published_48_2_10yr_billions']:,.1f}  ({c['gap_percent_48_2']:+.1f}%)")
    print(f"  difference between the alternatives: calculator {c['model_difference_10yr_billions']:,.1f}  "
          f"published {c['published_difference_10yr_billions']:,.1f}  ({c['difference_gap_percent']:+.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
