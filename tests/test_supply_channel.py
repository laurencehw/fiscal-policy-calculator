"""Lane SUPPLY: the corporate capital channel in the dynamic view.

``planning/lanes/SUPPLY_corporate_capital_channel.md`` section 4.
"""

from __future__ import annotations

import ast
import inspect

import numpy as np
import pytest

from fiscal_model import cbo_tax_parameters as ctp
from fiscal_model import supply_channel
from fiscal_model.corporate import CorporateTaxPolicy
from fiscal_model.economic_feedback import feedback_per_dollar
from fiscal_model.edition import on_edition
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")
#: First year of the ten they are for.
FIRST_YEAR = 2026


@pytest.fixture(scope="module")
def baseline():
    with on_edition("cbo_feb_2026"):
        return FiscalPolicyScorer(start_year=FIRST_YEAR).baseline


def _corp(rate_change: float, **kwargs) -> CorporateTaxPolicy:
    from fiscal_model.policies import PolicyType

    return CorporateTaxPolicy(
        name="c",
        description="c",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=rate_change,
        start_year=FIRST_YEAR,
        **kwargs,
    )


def test_a_rise_lowers_output_a_cut_raises_it_and_zero_is_zero(baseline):
    rise = supply_channel.corporate_supply_path(_corp(0.07), baseline)
    cut = supply_channel.corporate_supply_path(_corp(-0.06), baseline)
    assert rise is not None and cut is not None
    assert np.all(rise < 0) and np.all(cut > 0)
    assert supply_channel.corporate_supply_path(_corp(0.0), baseline) is None


def test_the_preregistered_long_run_figure(baseline):
    """Section 3: the 28% preset reaches -0.29% of GDP by FY2035."""
    path = supply_channel.corporate_supply_path(_corp(0.07), baseline)
    assert path[-1] * 100 == pytest.approx(-0.288, abs=0.001)


#: The two earlier editions publish no ``tp_emtr_capital_housing`` row (only
#: its debt, equity and land-inclusive variants), so ``s`` cannot be read back
#: on the same definitions and the channel stays off there. Recorded in the
#: lane's outturn as not predicted.
VINTAGES_WITHOUT_HOUSING_EMTR = {"cbo_feb_2024", "cbo_jan_2025"}


@pytest.mark.parametrize("vintage", ctp.schedule_vintages())
def test_the_c_corp_share_is_a_share_in_every_year(vintage):
    years = supply_channel.emtr_years(vintage)
    if vintage in VINTAGES_WITHOUT_HOUSING_EMTR:
        assert years == ()
        return
    assert len(years) >= 10, years
    for year in years:
        share = supply_channel.c_corp_capital_share(vintage, year)
        assert share is not None and 0.0 < share < 1.0, (vintage, year, share)


def test_a_sunset_lets_output_decay_back(baseline):
    path = supply_channel.corporate_supply_path(_corp(0.07, duration_years=3), baseline)
    assert path[2] < 0
    assert abs(path[-1]) < abs(path[2])


def test_the_module_types_no_level_and_reads_no_target():
    source = inspect.getsource(supply_channel)
    body = source.split('"""', 2)[-1]
    for forbidden in ("cbo_scores", "preregistered", "CBO_SCORE_MAP", "official_10yr"):
        assert forbidden not in body, forbidden
    floats = {
        node.value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Constant) and isinstance(node.value, float)
    }
    assert floats <= {0.0, 1.0, 100.0}, floats


def test_one_stock_of_all_capital_gives_the_corporate_path_back(baseline):
    """The channel with stocks of their own is the same channel (the plan on bonus depreciation, section 14)."""
    policy = _corp(0.07)
    alpha, wear, stock = supply_channel._capital_calibration()
    vintage = supply_channel._vintage(baseline)
    rises = []
    for year in (int(year) for year in baseline.years):
        rate = supply_channel._emtrs(vintage, year)[0]
        share = supply_channel.c_corp_capital_share(vintage, year)
        rises.append(share * supply_channel.required_return() / (alpha / stock) * rate * 0.07 / 0.21 / (1 - rate))
    gdp = np.asarray(baseline.real_gdp, dtype=float)
    growth = float(np.mean(gdp[1:] / gdp[:-1] - 1))
    everything = supply_channel.OwnCapital(stock, wear, np.array(rises))
    path = supply_channel.own_stock_path([everything], growth)
    assert path == pytest.approx(supply_channel.corporate_supply_path(policy, baseline), abs=1e-12)
    assert supply_channel.supply_path(policy, baseline) == pytest.approx(path, abs=1e-12)


def test_only_policies_that_change_the_cost_of_capital_get_a_path(baseline):
    from fiscal_model.bonus_depreciation import BonusDepreciationPolicy
    from fiscal_model.policies import PolicyType, TaxPolicy

    wages = TaxPolicy(name="t", description="t", policy_type=PolicyType.INCOME_TAX, rate_change=0.02)
    assert supply_channel.supply_path(wages, baseline) is None
    writeoff = BonusDepreciationPolicy(name="b", description="b", start_year=2027)
    path = supply_channel.supply_path(writeoff, baseline)
    assert path is not None and path[0] == 0
    assert np.all(np.diff(path) < 0)


def test_only_a_corporate_rate_change_gets_a_supply_path(baseline):
    from fiscal_model.policies import PolicyType, TaxPolicy

    income = TaxPolicy(
        name="t",
        description="t",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=400_000,
    )
    assert supply_channel.corporate_supply_path(income, baseline) is None


#: (conventional, feedback, dynamic total), $B, as pre-registered in
#: ``planning/lanes/REVIEW_corporate_receipts.md`` section 4.1 on CBO's February
#: 2026 receipts. This lane's own section 3 figures were on February 2024's:
#: (-968.8, -248.8, -923.7) and (941.7, 215.2, 924.4). The supply part does not
#: read receipts and did not move. The rise to 28% read (-899.6, -237.2, -845.9)
#: until ``REVIEW_dynamic_borrowing_term.md`` and (-899.6, -230.7, -852.5) until
#: ``REVIEW_economic_feedback.md``, the cut to 15% (874.4, 205.7, 847.1). That lane
#: expected totals of 1.00 to 1.20 times the score and about -1,010 for the rise.
PREDICTED = {
    "Raise the Corporate Rate to 28%": (-899.6, -114.2, -1026.4),
    # Rate-only since 2026-12-12 (bonus depreciation is already law under
    # P.L. 119-21).
    "Cut the Corporate Rate to 15%": (874.4, 97.7, 1014.4),
}


@pytest.mark.parametrize(("stem", "figures"), sorted(PREDICTED.items()))
def test_the_presets_land_on_their_preregistration(stem, figures):
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy, _scorer_for
    from fiscal_model.dynamic_view import run_dynamic_view

    label = next(name for name in PRESET_POLICIES if stem in name)
    policy, use_real = _build_preset_policy(label, PRESET_POLICIES[label], start_year=FIRST_YEAR)
    result = _scorer_for(policy, use_real).score_policy(policy, dynamic=False)
    view, _ = run_dynamic_view(policy, result)
    conventional, feedback, total = figures
    assert view.conventional == pytest.approx(conventional, abs=1.0)
    assert view.feedback == pytest.approx(feedback, abs=1.0)
    assert view.dynamic_total == pytest.approx(total, abs=1.0)


def test_the_simple_multiplier_stays_demand_only(baseline):
    from fiscal_model.models.macro_adapter import MacroScenario, SimpleMultiplierAdapter

    plain = MacroScenario(name="p", description="p", receipts_change=np.full(10, 100.0))
    with_supply = MacroScenario(
        name="p",
        description="p",
        receipts_change=np.full(10, 100.0),
        supply_gdp_fraction=np.full(10, -0.01),
        baseline_nominal_gdp=np.full(10, 30_000.0),
    )
    adapter = SimpleMultiplierAdapter()
    np.testing.assert_allclose(
        adapter.run(plain).revenue_feedback_billions,
        adapter.run(with_supply).revenue_feedback_billions,
    )


def test_the_view_adds_the_capital_of_companies_to_output():
    from fiscal_model.models.macro_adapter import MacroScenario, PublishedResponsesAdapter

    adapter = PublishedResponsesAdapter()
    plain = MacroScenario(name="p", description="p", receipts_change=np.full(10, 100.0))
    with_supply = MacroScenario(
        name="p",
        description="p",
        receipts_change=np.full(10, 100.0),
        supply_gdp_fraction=np.full(10, -0.01),
        baseline_nominal_gdp=np.full(10, 30_000.0),
    )
    alone, both = adapter.run(plain), adapter.run(with_supply)
    # A loss of 1% of output. The smaller economy borrows more, so rates and capital give way a
    # little too.
    gap = both.gdp_level_pct - alone.gdp_level_pct
    assert np.all(gap <= -1.0) and np.all(gap > -1.15)
    # The part of the feedback that comes from this channel, at the rate of all the rest.
    gdp = FiscalPolicyScorer(start_year=both.years[0]).baseline.nominal_gdp
    np.testing.assert_allclose(
        both.supply_revenue_feedback_billions, -0.01 * feedback_per_dollar() * np.asarray(gdp)
    )
    assert alone.supply_revenue_feedback_billions is None
    # Companies' capital changes no number of jobs.
    np.testing.assert_allclose(both.employment_change_millions, alone.employment_change_millions)


def test_the_caption_takes_every_figure_from_the_run():
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy, _scorer_for
    from fiscal_model.dynamic_view import run_dynamic_view

    label = next(name for name in PRESET_POLICIES if "Raise the Corporate Rate to 28%" in name)
    policy, use_real = _build_preset_policy(label, PRESET_POLICIES[label], start_year=FIRST_YEAR)
    result = _scorer_for(policy, use_real).score_policy(policy, dynamic=False)
    _, macro = run_dynamic_view(policy, result)
    caption = supply_channel.supply_feedback_caption(macro, policy)
    assert caption is not None
    assert "changes the capital of C corporations" in caption
    total = float(np.sum(macro.revenue_feedback_billions))
    channel = float(np.sum(macro.supply_revenue_feedback_billions))
    assert total < channel < 0.0 or channel < total < 0.0
    for amount in (channel, total):
        assert f"-${-amount:,.1f}B" in caption
    without = total - channel
    assert f"{'-' if without < 0 else ''}${abs(without):,.1f}B" in caption


def test_no_caption_without_a_supply_channel():
    from fiscal_model.models.macro_adapter import MacroScenario, PublishedResponsesAdapter

    plain = MacroScenario(name="p", description="p", receipts_change=np.full(10, 100.0))
    assert supply_channel.supply_feedback_caption(PublishedResponsesAdapter().run(plain), policy=None) is None
