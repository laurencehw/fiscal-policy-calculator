"""Lane BT1 step 1: the reconciliation table is a measurement, and it moves nothing."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.gains_at_death_reconciliation import TREASURY_2014, reconciliation

LANE = Path(__file__).resolve().parents[1] / "planning" / "lanes" / "BT1_gains_at_death_level.md"


def test_the_two_constructions_and_their_ratio():
    r = reconciliation(2025)
    assert r["stock"]["accrued_gains_billions"] == pytest.approx(52_768, abs=1)
    assert r["construction_estate_flow"]["gains_at_death_billions"] == pytest.approx(196.2, abs=0.05)
    assert r["construction_estate_flow"]["estates_billions"] == pytest.approx(545, abs=1)
    assert r["construction_stock_times_mortality"]["gains_at_death_billions"] == pytest.approx(1396.7, abs=0.1)
    assert r["ratio_of_the_two_flows"] == pytest.approx(7.12, abs=0.01)


def test_treasurys_flow_sits_between_the_two_constructions():
    t = reconciliation(2025)["treasury_2014_check"]
    low = t["model_estates_estate_flow_in_2010_billions"]
    high = t["model_estates_stock_times_mortality_in_2010_billions"]
    assert low < TREASURY_2014["net_worth_75_plus_billions"] < high
    assert TREASURY_2014["net_worth_75_plus_billions"] / low == pytest.approx(3.4, abs=0.05)
    assert t["gain_share_of_net_worth_75_plus"] == pytest.approx(0.319, abs=0.001)
    assert t["taxable_gains_ex_residence_all_ages_billions"] == pytest.approx(194, abs=1)


def test_the_lane_doc_quotes_the_figures_the_script_prints():
    text = LANE.read_text(encoding="utf-8")
    for figure in ("$52,768B", "$545B", "$4,515B", "$196.2B", "$1,396.7B", "**7.12**", "$234B", "$1,938B", "$599B", "$575,126"):
        assert figure in text, figure


def test_the_studied_row_left_the_blind_battery_and_kept_its_archived_number():
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND, load_archive

    assert "cbo2027_opt47_gains_at_death" in RETIRED_FROM_BLIND
    row = next(r for r in load_archive()["rows"] if r["case_id"] == "cbo2027_opt47_gains_at_death")
    assert row["percent_difference"] == pytest.approx(48.3, abs=0.05)
