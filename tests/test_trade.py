"""Tariffs as policies the engine scores (``fiscal_model/trade.py``).

The method underneath has tests of its own in ``test_tariff_model.py``.
"""

from __future__ import annotations

import pytest

from fiscal_model import trade
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.policies import PolicyType
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import LABEL_BY_PRESET_ID
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tariff_model import (
    SAME_FISCAL_YEAR,
    TARIFFS,
    TariffChange,
    calendar_year,
)

ENDED = {
    "tariffs-end-added-since-2025": trade.create_end_tariffs_since_2025,
    "tariffs-end-60-economies": trade.create_end_july_2026_tariffs,
    "tariffs-end-metals": trade.create_end_metals_tariffs,
    "tariffs-end-vehicles": trade.create_end_vehicle_tariffs,
}
RAISED = {
    "tariff-all-imports-2pt": trade.create_all_imports_2_points,
    "tariff-universal-10pct": trade.create_trump_universal_10,
    "tariff-china-60pct": trade.create_trump_china_60,
    "tariff-auto-25pct": trade.create_auto_tariff_25,
    "tariff-steel-aluminum-25pct": trade.create_steel_tariff_25,
    "tariff-reciprocal": trade.create_reciprocal_tariffs,
}
PAGES = ENDED | RAISED
WINDOW = range(2026, 2036)


def _from_2026(factory):
    policy = factory()
    policy.start_year = 2026
    return policy


@pytest.fixture(scope="module")
def scorer():
    return FiscalPolicyScorer(start_year=2026, use_real_data=False)


@pytest.mark.parametrize("factory", PAGES.values(), ids=PAGES)
def test_the_engine_scores_what_the_module_works_out(factory, scorer):
    policy = _from_2026(factory)
    result = scorer.score_policy(policy, dynamic=False)
    sign = -1 if policy.ends else 1
    for place, year in enumerate(WINDOW):
        parts = policy.in_year(year)
        assert result.static_revenue_effect[place] == pytest.approx(sign * parts.owed)
        assert result.final_deficit_effect[place] == pytest.approx(-sign * parts.net)
    totals = policy.trade_summary()
    assert float(result.final_deficit_effect.sum()) == pytest.approx(-totals["net_revenue"])
    assert totals["net_revenue"] == pytest.approx(
        totals["duties_owed"] - totals["lost_to_response"] - totals["lost_in_other_taxes"]
    )


@pytest.mark.parametrize("factory", PAGES.values(), ids=PAGES)
def test_the_response_takes_part_of_the_money_and_never_all_of_it(factory):
    """In both directions: the engine takes an offset with the sign of the duties off them."""
    policy = _from_2026(factory)
    for year in WINDOW:
        share = policy.response_share(year)
        assert 0 < share < 1, year
        for duties in (100.0, -100.0):
            offset = policy.estimate_behavioral_offset_for_year(duties, year)
            assert offset == pytest.approx(share * duties)


def test_ending_a_tariff_costs_money_and_raising_one_brings_it_in():
    for factory in ENDED.values():
        assert _from_2026(factory).trade_summary()["net_revenue"] < 0
    for factory in RAISED.values():
        assert _from_2026(factory).trade_summary()["net_revenue"] > 0


def test_a_change_begins_in_the_first_year_of_the_policy():
    policy = trade.create_all_imports_2_points()
    policy.start_year = 2028
    assert policy.in_year(2027).owed == 0
    first = calendar_year(TariffChange("all_imports", rate=0.02, on_top=True, begins=2028), 2028)
    assert policy.in_year(2028).owed == pytest.approx(SAME_FISCAL_YEAR * first.owed)
    policy.calendar_years = True
    assert policy.in_year(2028).owed == pytest.approx(first.owed)


def test_a_base_of_ones_own_scales_every_figure():
    whole = _from_2026(trade.create_trump_china_60).trade_summary()
    policy = _from_2026(trade.create_trump_china_60)
    policy.base_share = 0.25
    quarter = policy.trade_summary()
    for name in ("duties_owed", "net_revenue", "consumer_cost", "retaliation_cost"):
        assert quarter[name] == pytest.approx(whole[name] / 4), name
    with pytest.raises(ValueError, match="base_share"):
        trade.TariffPolicy(name="x", description="x", policy_type=PolicyType.EXCISE_TAX, base_share=-1)


def test_a_readers_own_tariff():
    """On top of the tariffs in force, on every good or on a base of the reader's."""
    all_goods = trade.create_tariff_on_imports(0.02)
    assert all_goods.change == trade.create_all_imports_2_points().change
    china = trade.create_tariff_on_imports(0.02, country="China", import_base_billions=100.0)
    assert china.change.country == "China"
    assert 0 < china.base_share < 1
    nothing = trade.create_tariff_on_imports(0.0, import_base_billions=100.0)
    assert _from_2026(lambda: nothing).trade_summary()["net_revenue"] == pytest.approx(0)
    with pytest.raises(ValueError, match="no country called"):
        trade.create_tariff_on_imports(0.02, country="Atlantis", import_base_billions=100.0)


def test_the_two_assumptions_stay_beside_the_score(monkeypatch):
    policy = _from_2026(trade.create_trump_universal_10)
    before = policy.trade_summary()
    monkeypatch.setattr(trade, "CONSUMER_SHARE", 1.0)
    monkeypatch.setattr(trade, "RETALIATION", 1.0)
    after = policy.trade_summary()
    assert after["net_revenue"] == before["net_revenue"]
    assert after["consumer_cost"] == pytest.approx(after["duties_owed"])
    assert after["retaliation_cost"] > before["retaliation_cost"] > 0
    assert after["household_cost"] == pytest.approx(
        after["consumer_cost"] * 1e9 / trade.HOUSEHOLDS / len(WINDOW)
    )


def test_ending_a_tariff_saves_consumers_money_and_brings_exports_back():
    totals = _from_2026(trade.create_end_tariffs_since_2025).trade_summary()
    for name in ("consumer_cost", "household_cost", "retaliation_cost"):
        assert totals[name] < 0, name


@pytest.mark.parametrize("preset_id", PAGES)
def test_each_page_builds_its_design(preset_id):
    policy = create_policy_from_preset(PRESET_POLICIES[LABEL_BY_PRESET_ID[preset_id]])
    assert isinstance(policy, trade.TariffPolicy)
    assert policy.policy_type is PolicyType.EXCISE_TAX
    assert policy.start_year == APP_DEFAULT_START_YEAR
    assert policy.change == PAGES[preset_id]().change
    assert policy.ends == (preset_id in ENDED)
    assert not policy.calendar_years


def test_the_page_for_ending_them_all_ends_every_tariff_the_table_holds():
    assert trade.create_end_tariffs_since_2025().change.tariffs == TARIFFS
    single = {
        name
        for preset_id in ("tariffs-end-60-economies", "tariffs-end-metals", "tariffs-end-vehicles")
        for name in ENDED[preset_id]().change.tariffs
    }
    # Wood, Brazil and Canada have no page of their own.
    assert set(TARIFFS) - single == {"wood", "brazil", "canada"}
