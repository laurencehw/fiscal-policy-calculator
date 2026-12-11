"""Lane BT2: the above-the-cap measurement, and the refutation it records."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.employer_health_above_cap import measure, stated_median_growth

LANE = Path(__file__).resolve().parents[1] / "planning" / "lanes" / "BT2_employer_health_premium_path.md"


@pytest.fixture(scope="module")
def editions():
    return measure()


def test_the_limit_drifts_up_through_the_modules_distribution(editions):
    single = [round(e["tiers"]["single"]["percentile_of_limit_in_model"], 2) for e in editions]
    family = [round(e["tiers"]["family"]["percentile_of_limit_in_model"], 2) for e in editions]
    assert single == [0.48, 0.52, 0.63]
    assert family == [0.31, 0.36, 0.46]
    shares = [round(e["share_of_premium_dollars_above_limit_first_year"], 3) for e in editions]
    assert shares == [0.245, 0.224, 0.175]


def test_cbos_stated_medians_outgrow_the_modules_four_percent():
    g = stated_median_growth()
    assert g["single"]["2024_to_2026_volume"] == pytest.approx(0.095, abs=0.001)
    assert g["family"]["2022_to_2024_volume"] == pytest.approx(0.063, abs=0.001)


def test_the_premium_level_alone_does_not_close_the_gap(editions):
    """The controlled reading is the same in every edition and worse on the two earlier rows."""
    controlled = [e["controlled_reading_10yr_billions"] for e in editions]
    assert max(controlled) - min(controlled) < 2.0
    assert [round(e["gap_percent"], 1) for e in editions] == [-1.3, 12.8, 40.9]
    assert [round(e["controlled_gap_percent"], 1) for e in editions] == [25.4, 30.1, 41.0]


def test_the_lane_doc_quotes_the_measurement(editions):
    text = LANE.read_text(encoding="utf-8")
    for figure in ("$9,092", "$25,836", "$10,637", "$30,225", "-$486.0B", "-$487.3B", "-$487.4B", "24.5%", "17.5%"):
        assert figure in text, figure


def test_the_studied_row_left_the_blind_battery():
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND

    assert "cbo2027_opt41_employer_health_income_only" in RETIRED_FROM_BLIND
