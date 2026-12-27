"""Lane BT3, diagnosis A: the three nested bracket designs against CBO's own base.

Reports; changes no score. All three alternatives of CBO's 2026-volume option 37
add two points on one baseline, so differences between them isolate bracket
ranges. CBO's *Revenue Projections, by Category* (February 2026 edition, already
transcribed in ``cbo_income_detail.csv``) publishes ordinary taxable income by
statutory bracket and calendar year, which is the same base before anyone
responds: two points on brackets ``a..b`` raise ``0.02 x sum(rev_iit_bracket_a..b)``.

For each range and year the script prints the calculator's static base (from
differences of the three scored designs) beside CBO's, then the ten-year totals
with the calculator's behavioural offset and the published figure. Years are
matched one to one, as ``scripts/ordinary_base_decomposition.py`` does; the
published figures are fiscal years and include responses, so the last column is
an implied offset and not an error.

    python scripts/bt3_nested_brackets.py [--json]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.blind_cbo2027 import blind_cases  # noqa: E402
from fiscal_model.validation.core import (  # noqa: E402
    _resolve_vintage,
    _resolve_window_start,
    build_scorer_for_vintage,
    create_policy_from_score,
)
from scripts.ordinary_base_decomposition import _bracket_income  # noqa: E402

RATE = 0.02
DESIGNS = {
    "all": "cbo2027_opt37_all_rates_2pp",
    "top4": "cbo2027_opt37_top4_brackets_2pp",
    "top2": "cbo2027_opt37_top2_brackets_2pp",
}
#: range label -> (brackets, design it is read from, design subtracted)
RANGES = {
    "top two brackets (6-7)": ((6, 7), "top2", None),
    "next two (4-5)": ((4, 5), "top4", "top2"),
    "remaining three (1-3)": ((1, 2, 3), "all", "top4"),
}


def _scored() -> dict[str, dict]:
    cases = {c.case_id: c.score for c in blind_cases()}
    out = {}
    for key, case_id in DESIGNS.items():
        score = cases[case_id]
        vintage = _resolve_vintage(score)
        scorer = build_scorer_for_vintage(vintage, start_year=_resolve_window_start(score))
        policy = create_policy_from_score(score)
        result = scorer.score_policy(policy, dynamic=False)
        static, lost = _by_tax_year(scorer, policy, result)
        out[key] = {
            "years": [int(y) for y in result.years],
            "static": static,
            "behavioural": lost,
            "total": -float(result.total_10_year_cost),
            "published": -float(score.ten_year_cost),
            "vintage": vintage.value if vintage is not None else "cbo_feb_2026",
        }
    return out


def _by_tax_year(scorer, policy, result) -> tuple[list[float], list[float]]:
    """The static effect and the response, by tax year and before the minimum tax.

    CBO's series are taxable income of a calendar year, so the base beside them is the
    calculator's for the same tax year, before its money is counted by fiscal year and
    before the alternative minimum tax takes part of it back.
    """
    years = result.tax_years
    left = [scorer.share_after_amt(policy, int(year)) for year in result.years]
    static = [float(v) / share for v, share in zip(years.static, left, strict=True)]
    return static, [float(v) for v in years.response]


def diagnose() -> dict[str, object]:
    scored = _scored()
    brackets = _bracket_income()
    years = scored["all"]["years"]
    vintage = scored["all"]["vintage"]
    ranges = {}
    for label, (ks, minuend, subtrahend) in RANGES.items():
        def series(field: str, minuend: str = minuend, subtrahend: str | None = subtrahend) -> list[float]:
            top = scored[minuend][field]
            low = scored[subtrahend][field] if subtrahend else [0.0] * len(top)
            return [a - b for a, b in zip(top, low, strict=True)]

        model_static = series("static")
        cbo_static = [RATE * sum(brackets[(vintage, y, k)] for k in ks) for y in years]
        published = scored[minuend]["published"] - (scored[subtrahend]["published"] if subtrahend else 0.0)
        total = scored[minuend]["total"] - (scored[subtrahend]["total"] if subtrahend else 0.0)
        ranges[label] = {
            "by_year": [
                {"year": y, "model_static": m, "cbo_static": c, "model_over_cbo": m / c}
                for y, m, c in zip(years, model_static, cbo_static, strict=True)
            ],
            "model_static_10yr": sum(model_static),
            "cbo_static_10yr": sum(cbo_static),
            "static_gap_percent": (sum(model_static) / sum(cbo_static) - 1.0) * 100.0,
            "model_growth_first_to_last": (model_static[-1] / model_static[0]) ** (1 / (len(years) - 1)) - 1.0,
            "cbo_growth_first_to_last": (cbo_static[-1] / cbo_static[0]) ** (1 / (len(years) - 1)) - 1.0,
            "model_offset_share": sum(series("behavioural")) / sum(model_static),
            "model_total_10yr": total,
            "published_10yr": published,
            "published_over_cbo_static": published / sum(cbo_static),
            "total_gap_percent": (total / published - 1.0) * 100.0,
        }
    return {"vintage": vintage, "years": years, "ranges": ranges}


def capital_gains_and_dividends() -> dict[str, object]:
    """Diagnosis B: the 2026-volume gains-and-dividends row against CBO's own taxable base."""
    import csv

    from scripts.ordinary_base_decomposition import DATA_DIR

    score = next(c.score for c in blind_cases() if c.case_id == "cbo2027_opt45_ltcg_qdiv_2pp")
    vintage = _resolve_vintage(score)
    scorer = build_scorer_for_vintage(vintage, start_year=_resolve_window_start(score))
    policy = create_policy_from_score(score)
    result = scorer.score_policy(policy, dynamic=False)
    model_static, lost = _by_tax_year(scorer, policy, result)
    years = [int(y) for y in result.years]
    key = vintage.value if vintage is not None else "cbo_feb_2026"
    base: dict[int, float] = {}
    with (DATA_DIR / "cbo_income_detail.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(line for line in fh if not line.startswith("#")):
            if row["vintage"] == key and row["variable"] == "rev_iit_taxable_capgains_divs":
                base[int(row["calendar_year"])] = float(row["value"])
    cbo_static = [RATE * base[y] for y in years]
    total = -float(result.total_10_year_cost)
    published = -float(score.ten_year_cost)
    return {
        "by_year": [
            {"year": y, "model_static": m, "cbo_static": c}
            for y, m, c in zip(years, model_static, cbo_static, strict=True)
        ],
        "model_static_10yr": sum(model_static),
        "cbo_static_10yr": sum(cbo_static),
        "static_gap_percent": (sum(model_static) / sum(cbo_static) - 1.0) * 100.0,
        "model_static_first_three_years": sum(model_static[:3]),
        "cbo_static_first_three_years": sum(cbo_static[:3]),
        "model_offset_share": sum(lost) / sum(model_static),
        "published_implied_offset_share": 1.0 - published / sum(cbo_static),
        "model_total_10yr": total,
        "published_10yr": published,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    d = diagnose()
    b = capital_gains_and_dividends()
    if args.json:
        print(json.dumps({"brackets": d, "capital_gains_and_dividends": b}, indent=2))
        return 0
    for label, r in d["ranges"].items():
        print(f"\n{label}")
        print("  year   model static   CBO static   model/CBO")
        for row in r["by_year"]:
            print(f"  {row['year']}   {row['model_static']:>10.1f}   {row['cbo_static']:>10.1f}   {row['model_over_cbo']:>8.3f}")
        print(f"  ten years: model static {r['model_static_10yr']:,.1f}, CBO static {r['cbo_static_10yr']:,.1f} "
              f"({r['static_gap_percent']:+.1f}%); growth {r['model_growth_first_to_last']:.1%} vs {r['cbo_growth_first_to_last']:.1%} a year")
        print(f"  model offset {r['model_offset_share']:.1%} -> total {r['model_total_10yr']:,.1f}; "
              f"published {r['published_10yr']:,.1f} = {r['published_over_cbo_static']:.1%} of CBO static; total gap {r['total_gap_percent']:+.1f}%")
    print("\ncapital gains and qualified dividends, +2 points")
    print(f"  ten years: model static {b['model_static_10yr']:,.1f}, CBO static {b['cbo_static_10yr']:,.1f} ({b['static_gap_percent']:+.1f}%)")
    print(f"  first three years: model {b['model_static_first_three_years']:,.1f}, CBO {b['cbo_static_first_three_years']:,.1f}")
    print(f"  model offset {b['model_offset_share']:.1%} -> total {b['model_total_10yr']:,.1f}; "
          f"published {b['published_10yr']:,.1f} implies {b['published_implied_offset_share']:.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
