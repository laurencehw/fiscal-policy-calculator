"""Treasury's 39.6 percent proposal, priced on the law it was written against.

Reports; changes no score. ``biden_high_income_tax`` is the one option check
whose source sets a rate *level*. It is scored as the gap between 39.6 percent
and the statutory rates of early 2024, bracket by bracket and year by year
(``fiscal_model/validation/source_law.py``; the rule was fixed in
``preregistered.RATE_LEVEL_SHAPE_RULE`` before the first run). This prints

* the points added and the revenue, year by year, beside Treasury's own path;
* the two timing readings that were considered and not taken;
* the shape the row had until December 2026, 2.6 points above the floor in all
  ten years; and
* what "39.6 percent above $400,000" is worth on today's law if it is read
  literally, beside the calculator's preset, which adds 2.6 points to all income
  above $400,000.

    python scripts/treasury_top_rate_row.py [--json]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.baseline import APP_DEFAULT_START_YEAR, BaselineVintage  # noqa: E402
from fiscal_model.policies import PolicyPackage, PolicyType, TaxPolicy  # noqa: E402
from fiscal_model.validation.cbo_scores import get_score  # noqa: E402
from fiscal_model.validation.core import (  # noqa: E402
    build_scorer_for_vintage,
    create_policy_from_score,
    score_built_policy,
)
from fiscal_model.validation.source_law import (  # noqa: E402
    build_rate_level_package,
    points_added_by_bracket,
    taxable_income_growth,
)

ROW = "biden_high_income_tax"
FIRST_YEAR = 2025
TODAY = "cbo_feb_2026"
SOI_YEAR = 2023

#: Treasury's estimate by fiscal year, $ millions raised. *Budget of the U.S.
#: Government, Fiscal Year 2025*, Table S-6, "Increase the top marginal income
#: tax rate for high-income earners". The ten years sum to the 245,924 the Green
#: Book prints. It also books 9,871 in FY2024, before the window, because the
#: proposal reached back to the start of tax year 2024. Read after the first run
#: of the row and used only to print beside it.
TREASURY_BY_YEAR = {
    2025: 75_419,
    2026: 31_189,
    2027: 13_798,
    2028: 14_939,
    2029: 15_859,
    2030: 16_818,
    2031: 17_833,
    2032: 18_885,
    2033: 19_997,
    2034: 21_187,
}


def _record():
    score = get_score(ROW)
    if score is None:
        raise SystemExit(f"{ROW}: no score record")
    return score


def by_year(result) -> list[dict]:
    return [
        {
            "fiscal_year": int(year),
            "static": round(float(static), 2),
            "response": round(float(response), 2),
            "net": round(-float(net), 2),
        }
        for year, static, response, net in zip(
            result.years,
            result.static_revenue_effect,
            result.behavioral_offset,
            result.final_deficit_effect,
            strict=True,
        )
    ]


def row_as_scored() -> dict:
    score = _record()
    scorer = build_scorer_for_vintage(BaselineVintage(score.scoring_vintage), start_year=FIRST_YEAR)
    result = score_built_policy(scorer, create_policy_from_score(score))
    years = by_year(result)
    for entry in years:
        points = points_added_by_bracket(
            score.scoring_vintage, score.raises_rate_to, entry["fiscal_year"]
        )
        entry["points"] = {k: round(100 * points[k], 1) for k in (5, 6, 7)}
        entry["treasury"] = round(TREASURY_BY_YEAR[entry["fiscal_year"]] / 1000.0, 1)
    total = -float(result.total_10_year_cost)
    published = -float(score.ten_year_cost)
    return {
        "published": published,
        "raised": round(total, 2),
        "gap_pct": round(100.0 * (total - published) / published, 1),
        "static": round(float(result.static_revenue_effect.sum()), 2),
        "response": round(float(result.behavioral_offset.sum()), 2),
        "years": years,
    }


def readings_not_taken() -> dict[str, float]:
    """The same row under the timing and shape choices that were not registered."""
    score = _record()
    scorer = build_scorer_for_vintage(BaselineVintage(score.scoring_vintage), start_year=FIRST_YEAR)

    def raised(built) -> float:
        return round(-float(score_built_policy(scorer, built).total_10_year_cost), 2)

    overlap = build_rate_level_package(
        score,
        first_fiscal_year=FIRST_YEAR,
        tax_years_for=lambda fy: ((fy - 1, 0.25), (fy, 0.75)),
    )
    earlier = build_rate_level_package(
        score, first_fiscal_year=FIRST_YEAR, tax_years_for=lambda fy: ((fy - 1, 1.0),)
    )
    flat = create_policy_from_score(replace(score, raises_rate_to=None))
    return {
        "a quarter of the year before, three quarters of the year": raised(overlap),
        "tax years 2024-2033 for fiscal years 2025-2034": raised(earlier),
        "2.6 points above the floor in all ten years (the old shape)": raised(flat),
    }


def todays_law() -> dict[str, float]:
    """The preset's 2.6 points, and a literal 39.6 percent, above the same floor.

    The preset's floor is $400,000 in the dollars of the IRS year the base is
    read from, growing with incomes. The literal reading uses the same floor, so
    the two differ only in the points they add below the top bracket.
    """
    start = APP_DEFAULT_START_YEAR
    scorer = build_scorer_for_vintage(BaselineVintage(TODAY), start_year=start)
    preset = TaxPolicy(
        name="2.6 points above $400,000",
        description="the calculator's preset",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.026,
        affected_income_threshold=400_000.0,
        start_year=start,
        duration_years=10,
    )
    literal = PolicyPackage(name="39.6 percent above $400,000", description="literal reading")
    for year in range(start, start + 10):
        record = replace(
            _record(),
            scoring_vintage=TODAY,
            income_threshold=400_000.0 * taxable_income_growth(TODAY, SOI_YEAR, year),
            income_threshold_by_filing_status=None,
            income_threshold_year=None,
        )
        for change in build_rate_level_package(
            record, first_fiscal_year=year, fiscal_years=1
        ).policies:
            literal.add_policy(change)

    def raised(built) -> float:
        return round(-float(score_built_policy(scorer, built).total_10_year_cost), 2)

    return {
        "2.6 points on all income above $400,000 (the preset)": raised(preset),
        "39.6 percent on all income above $400,000 (read literally)": raised(literal),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)

    row = row_as_scored()
    not_taken = readings_not_taken()
    today = todays_law()
    if args.json:
        print(json.dumps({"row": row, "not_taken": not_taken, "todays_law": today}, indent=2))
        return 0

    print("Treasury, FY2025 Green Book: top rate to 39.6 percent, FY2025-2034, $ billions\n")
    print(
        f"{'year':>6s} {'points added in the':>27s} {'before':>9s} {'response':>9s} "
        f"{'raised':>8s} {'Treasury':>9s}"
    )
    print(f"{'':>6s} {'5th / 6th / 7th bracket':>27s} {'response':>9s}")
    for entry in row["years"]:
        points = " / ".join(f"{entry['points'][k]:.1f}" for k in (5, 6, 7))
        print(
            f"{entry['fiscal_year']:>6d} {points:>27s} {entry['static']:9.1f} "
            f"{entry['response']:9.1f} {entry['net']:8.1f} {entry['treasury']:9.1f}"
        )
    print(
        f"{'total':>6s} {'':>27s} {row['static']:9.1f} {row['response']:9.1f} "
        f"{row['raised']:8.1f} {row['published']:9.1f}"
    )
    print(f"\nTreasury's estimate {row['published']:.1f}; gap {row['gap_pct']:+.1f}%")
    print("\nReadings considered and not taken")
    for label, value in not_taken.items():
        gap = 100.0 * (value - row["published"]) / row["published"]
        print(f"  {label:62s} {value:8.1f} ({gap:+.1f}%)")
    print("\nOn today's law, FY2026-2035")
    for label, value in today.items():
        print(f"  {label:62s} {value:8.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
