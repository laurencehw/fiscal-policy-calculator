"""Lane BT5's rows (planning/lanes/BT5_bracket_income_base.md), whose base is now the site's.

The lane priced a rate change on CBO's income by tax bracket behind a switch. Every change
of the ordinary rates is priced on it now (``tests/test_rate_base.py`` has the checks).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import bt5_bracket_income_base as bt5

ROOT = Path(__file__).resolve().parent.parent

#: Today's gaps in percent. The registered ones stay in the script as the lane's record.
GAPS_TODAY = {
    "biden_high_income_tax": -27.5,
    "cbo2019_opt1_all_rates_1pp": 1.1,
    "cbo2019_opt1_top2_brackets_1pp": 0.9,
    "cbo2019_opt1_top4_brackets_1pp": 6.4,
    "cbo2021_opt1_all_rates_1pp": -0.1,
    "cbo2021_opt1_top2_brackets_1pp": 0.6,
    "cbo2021_opt1_top4_brackets_1pp": 6.6,
    "cbo2023_opt13_top4_brackets_2pp": 6.0,
    "cbo_opt45_all_rates_1pp": -6.4,
    "cbo_opt45_top4_brackets_2pp": -3.0,
    "illustrative_1pp_all": -3.2,
}


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return bt5.readings()


def test_every_row_reads_what_it_should(rows):
    assert {r["policy_id"]: r["today_gap_pct"] for r in rows} == GAPS_TODAY
    assert bt5.class_mean(rows) == pytest.approx(5.6, abs=0.05)


def test_the_script_and_the_scorecard_agree(rows):
    from fiscal_model.validation.scorecard import row_for

    for row in rows:
        assert row["today"] == pytest.approx(
            -row_for(row["policy_id"]).model_10yr_billions, abs=0.051
        ), row["policy_id"]


def test_the_2027_readings_are_not_blind():
    """The lane registered 19.0, -1.0 and -0.5 for them, with 3 points of room."""
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND

    got = {r["policy_id"]: r["today_gap_pct"] for r in bt5.not_blind_2027()}
    assert set(got) <= set(RETIRED_FROM_BLIND)
    assert got["cbo2027_opt37_top2_brackets_2pp"] == pytest.approx(26.4, abs=0.1)
    assert got["cbo2027_opt37_top4_brackets_2pp"] == pytest.approx(16.5, abs=0.1)
    assert got["cbo2027_opt37_all_rates_2pp"] == pytest.approx(1.1, abs=0.1)


def test_what_the_pages_and_the_methods_say_on_the_top_brackets():
    """The limitation on the two pages for the top rate, and "The top is the least certain part"."""
    from fiscal_model.validation.blind_cbo2027 import blind_cases
    from fiscal_model.validation.cbo_scores import get_score
    from fiscal_model.validation.core import (
        create_policy_from_score,
        score_built_policy,
        scorer_for,
    )
    from fiscal_model.validation.public_limitations import _TOP_BRACKETS_IN_2026

    newest = {case.case_id: case.score for case in blind_cases()}["cbo2027_opt37_top2_brackets_2pp"]
    scores = {
        "2018": get_score("cbo2019_opt1_top2_brackets_1pp"),
        "2020": get_score("cbo2021_opt1_top2_brackets_1pp"),
        "2026": newest,
    }
    raised, cbo_keeps, we_keep = {}, {}, {}
    for volume, score in scores.items():
        result = score_built_policy(scorer_for(score), create_policy_from_score(score))
        before_anyone_responds = float(result.static_revenue_effect.sum())
        raised[volume] = -result.total_10_year_cost
        cbo_keeps[volume] = f"{-score.ten_year_cost / before_anyone_responds:.0%}"
        we_keep[volume] = f"{raised[volume] / before_anyone_responds:.0%}"

    published = -newest.ten_year_cost
    over = raised["2026"] / published - 1.0
    assert (
        f"raising ${published:.0f}B over 2027 to 2036. The calculator has ${raised['2026']:.0f}B "
        f"for the same change, {over:.0%} more."
    ) in _TOP_BRACKETS_IN_2026
    for volume in ("2018", "2020"):
        assert raised[volume] == pytest.approx(-scores[volume].ten_year_cost, rel=0.02)

    methods = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert (
        f"Its figure is {cbo_keeps['2018']} of what the calculator has before anyone responds in "
        f"the volume of 2018, {cbo_keeps['2020']} in that of 2020 and {cbo_keeps['2026']} in that "
        f"of December 2026. The calculator keeps {we_keep['2018']}, {we_keep['2020']} and "
        f"{we_keep['2026']}, so on the newest one it is {over:.0%} over CBO "
        f"(${raised['2026']:.1f}B against ${published:.1f}B)."
    ) in methods
