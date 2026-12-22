#!/usr/bin/env python3
"""
Lane BT5: the ordinary-rate rows on today's SOI base and on CBO's bracket income.

``planning/lanes/BT5_bracket_income_base.md``. Reports; the path it reads is
opt-in (``TaxPolicy.static_base_source="cbo_bracket_income"``) and nothing
shipped sets it, so no published score moves.

For each of the eleven out-of-sample ordinary-rate rows it prints the published
figure, today's score and the score with the static base read from CBO's
*Revenue Projections, by Category* bracket series. A row the series cannot
price (a dollar threshold, or a window the edition only partly covers) keeps
today's number and says so.

USAGE
-----
    python scripts/bt5_bracket_income_base.py
    python scripts/bt5_bracket_income_base.py --json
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

from fiscal_model.policies import TaxPolicy  # noqa: E402
from fiscal_model.validation.cbo_scores import get_score  # noqa: E402
from fiscal_model.validation.core import (  # noqa: E402
    _resolve_vintage,
    _resolve_window_start,
    build_scorer_for_vintage,
    create_policy_from_score,
    score_built_policy,
)
from scripts.ordinary_base_decomposition import ORDINARY_ROWS  # noqa: E402

#: The gaps registered before any module file was opened (percent, signed:
#: positive = calculator above the published figure). ``None`` = registered as
#: unchanged. Band on each moved row: +/- 3 points.
REGISTERED_GAP_PCT: dict[str, float | None] = {
    "biden_high_income_tax": None,
    "cbo2019_opt1_all_rates_1pp": None,
    "cbo2019_opt1_top2_brackets_1pp": None,
    "cbo2019_opt1_top4_brackets_1pp": None,
    "cbo2021_opt1_all_rates_1pp": 22.0,
    "cbo2021_opt1_top2_brackets_1pp": 10.2,
    "cbo2021_opt1_top4_brackets_1pp": 24.1,
    "cbo2023_opt13_top4_brackets_2pp": 9.1,
    "cbo_opt45_all_rates_1pp": 4.3,
    "cbo_opt45_top4_brackets_2pp": 3.3,
    "illustrative_1pp_all": 23.9,
}
REGISTERED_BAND_POINTS = 3.0


#: The three option-37 rows of the 2027 volume, retired from the blind battery
#: by lane BT3, so these readings are NOT blind. Registered: top two near 19%
#: high, top four near 1% low, all rates near 0.5% low.
NOT_BLIND_2027 = (
    "cbo2027_opt37_top2_brackets_2pp",
    "cbo2027_opt37_top4_brackets_2pp",
    "cbo2027_opt37_all_rates_2pp",
)


def reading(policy_id: str, score=None) -> dict:
    score = score or get_score(policy_id)
    if score is None:
        raise SystemExit(f"{policy_id}: no score record")
    scorer = build_scorer_for_vintage(
        _resolve_vintage(score), start_year=_resolve_window_start(score)
    )
    policy = create_policy_from_score(score)
    today = -float(score_built_policy(scorer, policy).total_10_year_cost)
    published = -float(score.ten_year_cost)

    priced = False
    opt_in = today
    # A row that sets a rate level is a package of one-year changes above the
    # source's own dollar amounts, so the bracket series cannot price it.
    eligible = isinstance(policy, TaxPolicy) and (
        policy.threshold_bracket_index is not None or not policy.affected_income_threshold
    )
    if eligible:
        # A fresh build, not ``dataclasses.replace``: scoring fills caches on
        # the policy that its own constructor then refuses.
        alt = create_policy_from_score(score)
        alt.static_base_source = "cbo_bracket_income"
        priced = scorer._cbo_bracket_income_by_year(alt) is not None
        opt_in = -float(scorer.score_policy(alt, dynamic=False).total_10_year_cost)

    def gap(value: float) -> float:
        return 100.0 * (value - published) / published

    return {
        "policy_id": policy_id,
        "published": round(published, 1),
        "today": round(today, 1),
        "today_gap_pct": round(gap(today), 1),
        "priced_on_bracket_income": priced,
        "bracket_income": round(opt_in, 1),
        "bracket_income_gap_pct": round(gap(opt_in), 1),
        "registered_gap_pct": REGISTERED_GAP_PCT.get(policy_id),
    }


def readings() -> list[dict]:
    return [reading(pid) for pid in ORDINARY_ROWS]


def not_blind_2027() -> list[dict]:
    from fiscal_model.validation.blind_cbo2027 import blind_cases

    scores = {c.case_id: c.score for c in blind_cases()}
    return [reading(case_id, scores[case_id]) for case_id in NOT_BLIND_2027]


def class_means(rows: list[dict]) -> tuple[float, float]:
    n = len(rows)
    return (
        sum(abs(r["today_gap_pct"]) for r in rows) / n,
        sum(abs(r["bracket_income_gap_pct"]) for r in rows) / n,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    rows = readings()
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print(f"{'row':34s} {'published':>9s} {'today':>8s} {'gap':>7s} "
          f"{'bracket':>8s} {'gap':>7s} {'registered':>10s}")
    for r in rows:
        registered = (
            "unchanged" if r["registered_gap_pct"] is None else f"{r['registered_gap_pct']:+.1f}%"
        )
        mark = "" if r["priced_on_bracket_income"] else "  (kept on SOI base)"
        print(f"{r['policy_id']:34s} {r['published']:9,.1f} {r['today']:8,.1f} "
              f"{r['today_gap_pct']:+6.1f}% {r['bracket_income']:8,.1f} "
              f"{r['bracket_income_gap_pct']:+6.1f}% {registered:>10s}{mark}")
    before, after = class_means(rows)
    print(f"\nclass mean absolute gap: today {before:.1f}%, on bracket income {after:.1f}%")
    print("\n2027 volume, option 37 (not blind: retired by lane BT3)")
    for r in not_blind_2027():
        print(f"{r['policy_id']:34s} {r['published']:9,.1f} {r['today']:8,.1f} "
              f"{r['today_gap_pct']:+6.1f}% {r['bracket_income']:8,.1f} "
              f"{r['bracket_income_gap_pct']:+6.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
