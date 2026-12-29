"""Lane BT3: the nested-bracket and gains-and-dividends diagnoses."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from scripts.bt3_nested_brackets import capital_gains_and_dividends, diagnose

LANE = Path(__file__).resolve().parents[1] / "planning" / "lanes" / "BT3_top_of_distribution_base.md"


@pytest.fixture(scope="module")
def ranges():
    logging.disable(logging.WARNING)
    try:
        return diagnose()["ranges"]
    finally:
        logging.disable(logging.NOTSET)


def test_the_base_matches_cbos_bracket_income_once_a_class_is_split_by_dollars(ranges):
    """BT3 found -29.8%, +10.3% and +2.6% and recorded no cause.

    The cause was ``IRSSOIData._shares_above_threshold``, which gave filers
    above a threshold their whole class's average income
    (planning/lanes/REVIEW_income_class_split.md).
    """
    gaps = {label: round(r["static_gap_percent"], 1) for label, r in ranges.items()}
    assert gaps == {"top two brackets (6-7)": -8.1, "next two (4-5)": -0.6, "remaining three (1-3)": -0.7}


def test_what_is_left_at_the_top_is_a_level_and_not_a_growth_rate(ranges):
    by_year = ranges["top two brackets (6-7)"]["by_year"]
    ratios = [row["model_over_cbo"] for row in by_year]
    assert 0.89 < min(ratios) and max(ratios) < 0.935


def test_the_current_gap_at_the_top_is_the_response(ranges):
    """JCT keeps 62.4% of CBO's static base and the calculator keeps 80.3% of its own.

    With the base short by 30% the two nearly cancelled into BT3's 16.7% low. The
    calculator kept 76.0% until people in the bracket below the top one were given
    their own response (planning/lanes/REVIEW_income_tax_timing.md).
    """
    top = ranges["top two brackets (6-7)"]
    assert round(top["total_gap_percent"], 1) == 13.8
    assert round(top["published_over_cbo_static"], 3) == 0.624
    assert round(1.0 - top["model_offset_share"], 3) == 0.803


def test_the_gains_and_dividends_base_matches_and_the_response_does_not():
    b = capital_gains_and_dividends()
    assert abs(b["static_gap_percent"]) < 1.0
    assert round(b["model_offset_share"], 3) == 0.714
    assert round(b["published_implied_offset_share"], 3) == 0.647


def test_the_lane_doc_quotes_the_diagnosis():
    text = LANE.read_text(encoding="utf-8")
    for figure in ("397.3", "565.9", "516.6", "468.4", "2,217.4", "2,161.0", "362.5", "365.4", "88.2", "103.0"):
        assert figure in text, figure


def test_the_four_studied_rows_left_the_blind_battery():
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND

    for case_id in (
        "cbo2027_opt37_all_rates_2pp",
        "cbo2027_opt37_top4_brackets_2pp",
        "cbo2027_opt37_top2_brackets_2pp",
        "cbo2027_opt45_ltcg_qdiv_2pp",
    ):
        assert case_id in RETIRED_FROM_BLIND
