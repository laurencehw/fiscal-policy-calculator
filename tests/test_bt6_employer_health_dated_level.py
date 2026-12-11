"""Lane BT6: dated level and anchored medians (planning/lanes/BT6_employer_health_level_dating.md)."""

from __future__ import annotations

import pytest

from fiscal_model.tax_expenditures_core import JCT_TAX_EXPENDITURES
from scripts import bt6_employer_health_dated_level as bt6


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return bt6.readings()


def test_each_reading_lands_inside_its_registered_band(rows):
    for r in rows:
        assert abs(
            r["anchored_and_dated_shortfall_pct"] - r["registered_shortfall_pct"]
        ) <= bt6.REGISTERED_BAND_POINTS, r["row"]


def test_the_three_editions_share_one_shortfall(rows):
    # The lane's falsification condition: more than 10 points apart refutes it.
    got = [r["anchored_and_dated_shortfall_pct"] for r in rows]
    assert max(got) - min(got) < 10.0
    assert all(15.0 < g < 26.0 for g in got)
    # Today's readings are 42 points apart.
    today = [r["today_shortfall_pct"] for r in rows]
    assert max(today) - min(today) > 40.0


def test_either_change_alone_splits_the_editions(rows):
    by_row = {r["row"]: r for r in rows}
    early = by_row["cbo2023_opt6_employer_health_income_only"]
    assert early["anchored_only_shortfall_pct"] > 20.0
    assert early["dated_only_shortfall_pct"] < 0.0


def test_this_is_a_regression_on_both_tier_rows_and_nothing_shipped_moved(rows):
    by_row = {r["row"]: r for r in rows}
    for row_id in (
        "cbo2023_opt6_employer_health_income_only",
        "cbo_opt56_employer_health_income_only",
    ):
        r = by_row[row_id]
        assert abs(r["anchored_and_dated_shortfall_pct"]) > abs(r["today_shortfall_pct"])
    # The reading is taken through patches; the record itself is untouched.
    assert JCT_TAX_EXPENDITURES["employer_health"]["annual_cost"] == 250.0
    assert "level_year" not in JCT_TAX_EXPENDITURES["employer_health"]
