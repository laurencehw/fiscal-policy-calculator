#!/usr/bin/env python3
"""
Lane BT5's rows today, beside the gaps that the lane registered for them.

``planning/lanes/BT5_bracket_income_base.md`` priced a change of the ordinary rates on
CBO's income by tax bracket, behind a switch that no page used. Since
``planning/lanes/REVIEW_income_above_threshold.md`` that income is what every such change
is priced on, and the switch is gone. This prints the eleven option checks on ordinary
rates and the three options of CBO's 2027 volume that BT5 read. Reports; changes no score.

The registered gaps are the lane's record. Today's differ from them because of what has
changed since: how strongly people below the top bracket respond, the minimum tax, the
fiscal year in which the money arrives, and the incomes behind the older options.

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

from fiscal_model.validation.cbo_scores import get_score  # noqa: E402
from fiscal_model.validation.core import (  # noqa: E402
    create_policy_from_score,
    score_built_policy,
    scorer_for,
)
from scripts.ordinary_base_decomposition import ORDINARY_ROWS  # noqa: E402

#: The gaps registered before any module file was opened (percent, signed:
#: positive = calculator above the published figure). ``None`` = registered as
#: unchanged, because no bracket series could price the row then.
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
    "cbo2027_opt37_top2_brackets_2pp": 19.0,
    "cbo2027_opt37_top4_brackets_2pp": -1.0,
    "cbo2027_opt37_all_rates_2pp": -0.5,
}

#: The three option-37 rows of the 2027 volume, retired from the blind battery
#: by lane BT3, so these readings are NOT blind.
NOT_BLIND_2027 = (
    "cbo2027_opt37_top2_brackets_2pp",
    "cbo2027_opt37_top4_brackets_2pp",
    "cbo2027_opt37_all_rates_2pp",
)


def reading(policy_id: str, score=None) -> dict:
    score = score or get_score(policy_id)
    if score is None:
        raise SystemExit(f"{policy_id}: no score record")
    result = score_built_policy(scorer_for(score), create_policy_from_score(score))
    today = -float(result.total_10_year_cost)
    published = -float(score.ten_year_cost)
    return {
        "policy_id": policy_id,
        "published": round(published, 1),
        "today": round(today, 1),
        "today_gap_pct": round(100.0 * (today - published) / published, 1),
        "registered_gap_pct": REGISTERED_GAP_PCT[policy_id],
    }


def readings() -> list[dict]:
    return [reading(pid) for pid in ORDINARY_ROWS]


def not_blind_2027() -> list[dict]:
    from fiscal_model.validation.blind_cbo2027 import blind_cases

    scores = {c.case_id: c.score for c in blind_cases()}
    return [reading(case_id, scores[case_id]) for case_id in NOT_BLIND_2027]


def class_mean(rows: list[dict]) -> float:
    return sum(abs(r["today_gap_pct"]) for r in rows) / len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    rows, later = readings(), not_blind_2027()
    if args.json:
        print(json.dumps(rows + later, indent=2))
        return 0

    def show(r: dict) -> None:
        registered = r["registered_gap_pct"]
        then = "unchanged" if registered is None else f"{registered:+.1f}%"
        print(
            f"{r['policy_id']:34s} {r['published']:9,.1f} {r['today']:8,.1f} "
            f"{r['today_gap_pct']:+6.1f}% {then:>10s}"
        )

    print(f"{'row':34s} {'published':>9s} {'today':>8s} {'gap':>7s} {'registered':>10s}")
    for r in rows:
        show(r)
    print(f"\naverage gap of the {len(rows)}: {class_mean(rows):.1f}%")
    print("\n2027 volume, option 37 (not blind: retired by lane BT3)")
    for r in later:
        show(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
