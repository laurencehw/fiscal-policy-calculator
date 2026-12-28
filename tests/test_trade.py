"""Tariffs as policies the engine scores (``fiscal_model/trade.py``).

The method underneath has tests of its own in ``test_tariff_model.py``.
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from fiscal_model import tariff_model, trade
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.policies import PolicyType
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import LABEL_BY_PRESET_ID
from fiscal_model.result_views import NAMED_COUNTRIES, tariff_view
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tariff_model import (
    SAME_FISCAL_YEAR,
    TARIFFS,
    TariffChange,
    calendar_year,
)
from fiscal_model.validation.scenarios import TRADE_VALIDATION_SCENARIOS_COMPARE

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


def test_a_live_page_splits_its_score_by_country_and_by_tariff(scorer):
    """Each list adds up to the score. The archived pages, measured from 2024, have none."""
    sellers = tariff_model.load_flows().sellers
    members = set(sellers.name[sellers.european_union.eq("1")])
    several = set()
    for preset_id, factory in PAGES.items():
        policy = _from_2026(factory)
        result = scorer.score_policy(policy, dynamic=False)
        split = tariff_view(policy, result)
        if preset_id not in {*ENDED, "tariff-all-imports-2pt"}:
            assert split is None, preset_id
            continue
        score = float(result.final_deficit_effect.sum())
        assert sum(row["ten_year"] for row in split["by_country"]) == pytest.approx(score)
        names = [row["name"] for row in split["by_country"]]
        assert "European Union" in names and names[-1] == "All other countries"
        assert len(set(names)) == len(names) == NAMED_COUNTRIES + 1
        assert not members & set(names)
        if split["by_tariff"]:
            several.add(preset_id)
            assert sum(row["ten_year"] for row in split["by_tariff"]) == pytest.approx(score)
    assert several == {"tariffs-end-added-since-2025", "tariffs-end-vehicles"}


@pytest.mark.parametrize("preset_id", ["tariffs-end-added-since-2025", "tariff-all-imports-2pt"])
def test_the_split_begins_in_the_year_the_score_does(preset_id):
    """The site's first year moves to 2027 with CBO's next projection.

    The split once took the first year typed in the design, 2026. On a page that starts in
    2027 it would have counted duties from the end of 2026, which the score leaves out.
    """
    policy = PAGES[preset_id]()
    policy.start_year = 2027
    result = FiscalPolicyScorer(start_year=2027, use_real_data=False).score_policy(policy)
    score = float(result.final_deficit_effect.sum())
    for rows in filter(None, tariff_view(policy, result).values()):
        assert sum(row["ten_year"] for row in rows) == pytest.approx(score)


def test_the_page_for_ending_them_all_ends_every_tariff_the_table_holds():
    assert trade.create_end_tariffs_since_2025().change.tariffs == TARIFFS
    single = {
        name
        for preset_id in ("tariffs-end-60-economies", "tariffs-end-metals", "tariffs-end-vehicles")
        for name in ENDED[preset_id]().change.tariffs
    }
    # Wood, Brazil and Canada have no page of their own.
    assert set(TARIFFS) - single == {"wood", "brazil", "canada"}


@pytest.fixture(scope="module")
def methodology():
    """The tariff section of METHODOLOGY.md on one line."""
    text = (Path(__file__).parents[1] / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    section = text.split("\n## Tariff and Trade Policy\n")[1].split("\n## ")[0]
    return " ".join(section.split())


def test_the_methodology_lists_the_ten_scores(methodology):
    number = r"(-?[\d,]+\.\d)"
    rows = re.findall(
        rf"\| `([\w-]+)`(?: \(archived\))? \| {number} \| {number} \| {number} \| {number} \|",
        methodology,
    )
    assert [row[0] for row in rows] == list(PAGES)
    for preset_id, *printed in rows:
        found = _from_2026(PAGES[preset_id]).trade_summary()
        keys = ("duties_owed", "lost_to_response", "lost_in_other_taxes", "net_revenue")
        for figure, key in zip(printed, keys, strict=True):
            assert float(figure.replace(",", "")) == pytest.approx(found[key], abs=0.051), (
                preset_id,
                key,
            )


def test_the_methodology_describes_the_method_as_it_runs(methodology):
    flows = tariff_model.load_flows()
    duties = float((flows.imports * flows.old).sum())
    imports = float(flows.imports.sum())
    assert (
        f"duties were ${duties:.1f}B on ${imports:,.1f}B of imports, or {duties / imports:.1%}"
    ) in methodology
    assert f"{len(flows.goods):,} goods, {len(flows.sellers)} countries" in methodology
    low, high = flows.elasticity.min(), flows.elasticity.max()
    assert (
        f"{low:.2f} to {high:.2f} over {len(flows.elasticity)} industries; "
        f"{tariff_model.mean_elasticity():.2f} on average"
    ) in methodology
    started, new = tariff_model.response_size(2026), tariff_model.response_size(2026, 2026)
    assert (
        f"{started:.2f} in 2026 and 1 from 2034 for the tariffs in force; {new:.2f} in its first year"
    ) in methodology
    first, last = (100 * tariff_model.offset_rate(year) for year in (2026, 2035))
    assert f"{first:.1f}% in 2026, {last:.1f}% in 2035" in methodology
    assert f"{100 * SAME_FISCAL_YEAR:.2f}% of its own calendar year" in methodology
    assert f"{100 * tariff_model.ABSORBED_ABROAD:.0f}% | CBO's tariff model |" in methodology
    a_month = tariff_model.duties_collected(2026) / 12
    assert f"customs duties at ${a_month:.1f}B a month in 2026" in methodology
    assert f"{100 * trade.CONSUMER_SHARE:.0f}% of the duties owed" in methodology
    assert f"{100 * trade.RETALIATION:.0f}% as large" in methodology


#: Tax Foundation's two tables of 23 November 2026, in billions over 2026 to
#: 2035: the duties before anything comes off for other taxes, and the net
#: revenue (https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/).
#: Its net table has one line for wood, solar products, drugs, aircraft and quartz.
_TAX_FOUNDATION_DUTIES = {
    "metals": 459.2,
    "vehicles": 508.7,
    "wood": 23.6,
    "solar": 12.0,
    "drugs": 103.3,
    "aircraft": 28.9,
    "section_122": 28.2,
    "july_2026": 805.6,
    "brazil": 17.7,
    "canada": 30.3,
    "quartz": 0.6,
}
_TAX_FOUNDATION_NET = {"all": 1426.1, "metals": 311.0, "other": 124.0, "section_122": 20.5}


def test_the_gap_on_the_tariffs_both_sources_count():
    """The first comparison's published total covers more tariffs than the page."""
    left_out = ("solar", "drugs", "aircraft", "quartz")
    duties = _TAX_FOUNDATION_DUTIES
    out = sum(duties[name] for name in left_out)
    assert sum(duties.values()) == pytest.approx(2018.1, abs=0.05)
    assert out + duties["section_122"] == pytest.approx(173.0, abs=0.05)
    share = out / (out + duties["wood"])
    both_net = (
        _TAX_FOUNDATION_NET["all"]
        - _TAX_FOUNDATION_NET["section_122"]
        - share * _TAX_FOUNDATION_NET["other"]
    )
    both_duties = sum(duties.values()) - out - duties["section_122"]
    assert both_net == pytest.approx(1299, abs=1)

    rows = TRADE_VALIDATION_SCENARIOS_COMPARE
    ours = {
        name: rows[row]["policy_factory"]().trade_summary(years=range(2026, 2036))
        for name, row in (("all", "tariffs_in_force"), ("metals", "tariffs_metals_in_force"))
    }
    left = {name: abs(row["duties_owed"]) - abs(row["lost_to_response"]) for name, row in ours.items()}
    net = {name: abs(row["net_revenue"]) for name, row in ours.items()}
    scope, on_both, *_ = rows["tariffs_in_force"]["limitations"]
    assert "$173.0B of $2,018.1B" in scope and "about 19%" in scope
    assert net["all"] / both_net - 1 == pytest.approx(0.19, abs=0.005)
    assert "11% more duties" in on_both and "within 2%" in on_both
    assert left["all"] / both_duties - 1 == pytest.approx(0.11, abs=0.005)
    without_metals = (left["all"] - left["metals"]) / (both_duties - duties["metals"])
    assert abs(without_metals - 1) < 0.02
    assert "takes off 24%" in on_both and "about 30%" in on_both
    assert 1 - net["all"] / left["all"] == pytest.approx(0.24, abs=0.005)
    assert 1 - both_net / both_duties == pytest.approx(0.30, abs=0.005)

    counted, taken_off, *_ = rows["tariffs_metals_in_force"]["limitations"]
    assert "$459B" in counted and f"${left['metals']:.0f}B" in counted
    flows = tariff_model.load_flows()
    taxed = tariff_model.rates_in_force()["metals"] > 0
    assert f"${flows.imports_in(2026)[taxed].sum():.0f}B here" in counted
    assert "32%" in taken_off and "24%" in taken_off
    assert 1 - _TAX_FOUNDATION_NET["metals"] / duties["metals"] == pytest.approx(0.32, abs=0.005)
    # The gap note: the duties left explain about four fifths of the gap in the net figures.
    kept = (net["metals"] / left["metals"] + _TAX_FOUNDATION_NET["metals"] / duties["metals"]) / 2
    gap = net["metals"] - _TAX_FOUNDATION_NET["metals"]
    assert kept * (left["metals"] - duties["metals"]) / gap == pytest.approx(0.8, abs=0.03)


def test_the_notes_on_the_other_rows_give_the_calculators_figures():
    """The numbers in the known limits of the tariff rows, worked out again."""
    rows = TRADE_VALIDATION_SCENARIOS_COMPARE
    said = {row: " ".join(spec["limitations"]) for row, spec in rows.items()}

    assert "about two-fifths of its full size in 2026 and reaches it in 2034" in said["tariffs_in_force"]
    assert tariff_model.response_size(2026) == pytest.approx(0.40, abs=0.01)
    assert tariff_model.response_size(2033) < 1 == tariff_model.response_size(2034)

    china = rows["trump_china_60"]["policy_factory"]()
    first, last = (
        abs(tariff_model.yearly(china.change, year, calendar=china.calendar_years).net)
        for year in (2027, 2035)
    )
    assert f"about ${first:.0f}B in 2027 to ${last:.0f}B in 2035" in said["trump_china_60"]

    steel = rows["steel_tariff_25"]["policy_factory"]().change
    assert f"${tariff_model.imports_reached(steel):.0f}B of 2024's here" in said["steel_tariff_25"]

    april = rows["reciprocal_tariffs"]["policy_factory"]().change
    reached = tariff_model.imports_reached(april)
    points = 100 * tariff_model.duty_on_2024_imports(april) / reached
    assert f"average {points:.0f} points on ${reached:,.0f}B of 2024 imports, half" in said["reciprocal_tariffs"]
    assert reached / tariff_model.load_flows().imports.sum() == pytest.approx(0.5, abs=0.005)


def test_the_methodology_gives_the_cost_on_the_other_reading(methodology):
    """The July 2026 tariffs would then reach the goods a page frees from its own."""
    costs = []
    for preset_id in ("tariffs-end-metals", "tariffs-end-vehicles"):
        policy = _from_2026(PAGES[preset_id])
        costs.append(-policy.trade_summary()["net_revenue"])
        policy.change = replace(policy.change, july_2026_follows=True)
        costs.append(-policy.trade_summary()["net_revenue"])
    metals, metals_other, cars, cars_other = costs
    assert f"would cost ${metals_other:.1f}B instead of ${metals:.1f}B" in methodology
    assert f"tariffs ${cars_other:.1f}B instead of ${cars:.1f}B" in methodology
