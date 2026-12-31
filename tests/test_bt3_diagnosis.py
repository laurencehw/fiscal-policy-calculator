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


def test_the_base_is_cbos_in_every_range_and_year(ranges):
    """BT3 found the ranges 29.8% under, 10.3% over and 2.6% over.

    A class of incomes split by dollars (planning/lanes/REVIEW_income_class_split.md)
    left 8.1%, 0.6% and 0.7% under. Since planning/lanes/REVIEW_income_above_threshold.md
    whole brackets have CBO's own income.
    """
    for label, found in ranges.items():
        assert abs(found["static_gap_percent"]) < 1e-6, label
        for row in found["by_year"]:
            assert row["model_over_cbo"] == pytest.approx(1.0, abs=1e-9), (label, row["year"])


def test_the_gap_at_the_top_is_the_response(ranges):
    """The published figure is 62.4% of CBO's base before anybody responds, and the
    calculator keeps 81.9%.

    With the base short by 30% the two nearly cancelled into BT3's 16.7% low. Nothing
    hides the difference now: two points on the top two brackets score 26% over the
    December 2026 volume. The volumes of 2018 and 2020 have one point on the same
    brackets, and there the calculator is 0.9% and 0.6% over.
    """
    top = ranges["top two brackets (6-7)"]
    assert round(top["total_gap_percent"], 1) == 26.4
    assert round(top["published_over_cbo_static"], 3) == 0.624
    assert round(1.0 - top["model_offset_share"], 3) == 0.819


def test_the_gains_and_dividends_follow_cbo_and_the_response_takes_more():
    """BT3 found the ten years within 1% of CBO and the first three years 14% short.

    Since planning/lanes/REVIEW_gains_on_cbo_path.md the gains grow as CBO's own line does. They
    are 5.3% under it in every year, as the IRS's count for 2022 is under CBO's. That year is the
    last that CBO has as counted (planning/lanes/REVIEW_incomes_of_each_year.md).
    """
    b = capital_gains_and_dividends()
    assert round(b["static_gap_percent"], 1) == -5.3
    for row in b["by_year"]:
        assert row["model_static"] / row["cbo_static"] == pytest.approx(0.947, abs=0.0005), row
    assert round(b["model_offset_share"], 3) == 0.759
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
