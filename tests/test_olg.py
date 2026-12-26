"""
Tests for the generational model: its inputs, its starting point and its long runs.

``tests/test_olg_foresight.py`` covers the path after a reform and what it does to each
generation. The figures in ``PLANNED`` were written down in
``planning/lanes/REVIEW_generational_model.md`` before the code that has to reproduce them.
"""

from __future__ import annotations

import csv
import itertools
import re
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import numpy as np
import pytest

from fiscal_model.cbo_tax_parameters import parameter as cbo_parameter
from fiscal_model.constants import CAPITAL_SHARE
from fiscal_model.models import MacroScenario
from fiscal_model.models.olg import (
    NoLongRunError,
    OLGModel,
    OLGParameters,
    OLGSolver,
    PWBMModel,
    calibrate_beta,
    factor_prices,
    output,
)
from fiscal_model.models.olg.government import Economy, economy_at
from fiscal_model.models.olg.household import (
    LifePlans,
    consumption_equivalent,
    lifetime_utility,
    plan_lives,
)
from fiscal_model.models.olg.parameters import default_earnings_profile

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def model() -> OLGModel:
    return OLGModel()


# ---------------------------------------------------------------------------
# The inputs
# ---------------------------------------------------------------------------


def test_the_discount_factor_is_the_one_that_meets_the_target():
    """The input holds four decimals of what the calibration finds. Nothing else is tuned."""
    params = OLGParameters()
    exact = calibrate_beta(params)
    assert round(exact, 4) == params.beta
    start = OLGModel(replace(params, beta=exact)).get_baseline()
    assert start.capital_output_ratio == pytest.approx(3.0, abs=1e-6)


def test_the_calibration_works_for_other_inputs():
    """Another target, and another view of how people save, each needs its own factor."""
    for params, target in (
        (OLGParameters(), 2.5),
        (OLGParameters(sigma=2.0), 3.0),
        (OLGParameters(pop_growth=0.0024), 3.0),
    ):
        beta = calibrate_beta(params, target)
        start = OLGModel(replace(params, beta=beta)).get_baseline()
        assert start.capital_output_ratio == pytest.approx(target, abs=1e-6)


def test_a_target_out_of_reach_is_refused():
    with pytest.raises(ValueError, match="No discount factor"):
        calibrate_beta(OLGParameters(), 30.0)


def test_the_earnings_curve_against_published_earnings():
    """
    How far the assumed curve is from what full-time workers earn, as its docstring says.

    Median weekly earnings, third quarter of 2026: https://www.bls.gov/news.release/wkyeng.t03.htm.
    The first band starts at 20 in the source and at 21 here.
    """
    published = {(21, 24): 802, (25, 34): 1173, (35, 44): 1414, (45, 54): 1407, (55, 64): 1376}
    years = {band: band[1] - band[0] + 1 for band in published}
    average = sum(published[band] * years[band] for band in published) / sum(years.values())

    curve = default_earnings_profile(44)
    gap = {
        band: 100 * (curve[band[0] - 21 : band[1] - 20].mean() / (published[band] / average) - 1)
        for band in published
    }
    assert curve.mean() == pytest.approx(1.0)
    assert 21 + int(np.argmax(curve)) == 47
    assert gap[(21, 24)] == pytest.approx(20, abs=1.0)
    assert all(abs(gap[band]) <= 2.05 for band in ((25, 34), (35, 44), (45, 54)))
    assert gap[(55, 64)] == pytest.approx(-5, abs=0.5)


def test_the_capital_share_is_the_one_the_corporate_channel_uses():
    """The Parameters page and METHODOLOGY both say so."""
    assert OLGParameters().alpha == CAPITAL_SHARE


def test_inputs_that_make_no_sense_are_refused():
    with pytest.raises(ValueError, match="retire"):
        OLGParameters(retirement_age_cohort=55)
    with pytest.raises(ValueError, match="earnings_profile"):
        OLGParameters(earnings_profile=np.ones(10))
    with pytest.raises(FrozenInstanceError):
        OLGParameters().beta = 0.96


def test_a_reform_can_only_move_the_three_rates(model):
    with pytest.raises(ValueError, match="balances the budget"):
        model.analyze_policy({"tau_l": 0.25})
    with pytest.raises(ValueError, match="tau_corporate"):
        model.analyze_policy({"tau_corporate": 0.28})


# ---------------------------------------------------------------------------
# Households
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def uneven_years() -> tuple[OLGParameters, Economy, LifePlans]:
    """Three generations that live through a capital stock that swings from year to year."""
    params = OLGParameters()
    capital = params.labor * 5.4 * (1.0 + 0.2 * np.sin(np.arange(params.n_cohorts)))
    economy = economy_at(params, params.settings, capital)
    plans = plan_lives(
        params,
        economy,
        met=np.tile(np.arange(params.n_cohorts), (3, 1)),
        first_stage=np.array([0, 20, 50]),
        savings=np.array([0.0, 2.0, 3.0]),
    )
    return params, economy, plans


def _income(params: OLGParameters, economy: Economy, plans: LifePlans) -> np.ndarray:
    """Wages after tax while working and the benefit after, year by year."""
    earnings = np.append(params.earnings_profile, np.zeros(2 * params.n_cohorts))
    working = plans.stage < params.retirement_age_cohort
    after_tax = economy.wage * (1.0 - economy.wage_tax_total) * earnings[plans.stage]
    return np.where(plans.alive, np.where(working, after_tax, economy.benefit), 0.0)


def test_a_plan_keeps_to_its_budget_in_every_year(uneven_years):
    """Savings grow by the return and by income less spending, and nothing is left at the end."""
    params, economy, plans = uneven_years
    kept = economy.gross_return * plans.savings + _income(params, economy, plans) - plans.spending
    later = np.append(plans.savings[:, 1:], np.zeros((3, 1)), axis=1) * (1.0 + params.wage_growth)
    assert np.allclose(kept, later, atol=1e-10)
    assert np.allclose(plans.savings[:, 0], [0.0, 2.0, 3.0])


def test_no_other_plan_with_the_same_budget_is_better(uneven_years):
    """Move spending between any two years at the market's price: the person is worse off."""
    params, economy, plans = uneven_years
    growth = (1.0 + params.wage_growth) ** np.arange(params.n_cohorts)
    for row, first_stage in enumerate((0, 20, 50)):
        left = params.n_cohorts - first_stage
        spending = (plans.spending[row] * growth)[:left]
        best = lifetime_utility(spending, params.sigma, params.beta)
        for early, late in itertools.combinations(range(left), 2):
            for saved in (0.01, -0.01):
                other = spending.copy()
                other[early] -= saved
                other[late] += saved * np.prod(economy.gross_return[early + 1 : late + 1])
                assert lifetime_utility(other, params.sigma, params.beta) < best


def test_net_taxes_are_taxes_less_the_benefit(uneven_years):
    params, economy, plans = uneven_years
    before_tax = economy.wage * np.append(params.earnings_profile, np.zeros(11))
    by_hand = (
        economy.wage_tax_total * before_tax
        + 0.30 * economy.interest_rate * plans.savings[0]
        - np.where(plans.stage[0] < 44, 0.0, economy.benefit)
    )
    assert np.allclose(plans.net_taxes[0], by_hand)


def test_lifetime_utility_by_hand():
    spending = np.array([1.0, 2.0])
    assert lifetime_utility(spending, sigma=2.0, beta=0.9) == pytest.approx(-(1.0 + 0.9 / 2.0))
    assert lifetime_utility(spending, sigma=1.0, beta=0.9) == pytest.approx(0.9 * np.log(2.0))
    alive = np.array([True, False])
    assert lifetime_utility(spending, sigma=2.0, beta=0.9, alive=alive) == pytest.approx(-1.0)


@pytest.mark.parametrize("sigma", [1.0, 1.5, 3.0])
def test_a_reform_worth_three_percent_of_spending_reads_three_percent(sigma):
    spending = np.linspace(1.0, 2.0, 40)
    assert consumption_equivalent(1.03 * spending, spending, sigma, 1.02) == pytest.approx(0.03)
    assert consumption_equivalent(spending, spending, sigma, 1.02) == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------------------
# The firm
# ---------------------------------------------------------------------------


class TestFirm:

    def test_factor_prices_cobb_douglas(self):
        """r = α·Y/K − δ, w = (1−α)·Y/L."""
        alpha, delta, tfp = 0.35, 0.05, 1.0
        K, L = 3.0, 1.0
        r, w = factor_prices(K, L, alpha, delta, tfp)
        Y = output(K, L, alpha, tfp)
        assert abs(r - (alpha * Y / K - delta)) < 1e-10
        assert abs(w - ((1 - alpha) * Y / L)) < 1e-10

    def test_output_constant_returns(self):
        """Y(λK, λL) = λ·Y(K, L) for any λ > 0."""
        alpha = 0.35
        K, L = 2.0, 1.5
        lam = 2.5
        Y1 = output(K, L, alpha)
        Y2 = output(lam * K, lam * L, alpha)
        assert abs(Y2 / Y1 - lam) < 1e-10

    def test_r_decreases_with_K(self):
        """Higher K (given L) → lower r (diminishing returns to capital)."""
        alpha, delta = 0.35, 0.05
        L = 1.0
        r_lo, _ = factor_prices(1.0, L, alpha, delta)
        r_hi, _ = factor_prices(5.0, L, alpha, delta)
        assert r_lo > r_hi

    def test_w_increases_with_K(self):
        """Higher K → higher wage (capital complements work)."""
        alpha, delta = 0.35, 0.05
        L = 1.0
        _, w_lo = factor_prices(1.0, L, alpha, delta)
        _, w_hi = factor_prices(5.0, L, alpha, delta)
        assert w_hi > w_lo

    def test_positive_r_for_reasonable_K(self):
        """Net return r should be positive for K/Y ≈ 3."""
        K, L = 3.0, 1.0
        r, _ = factor_prices(K, L, 0.35, 0.05)
        # α·Y/K = α / (K/Y) ≈ 0.35/3 ≈ 0.117; r = 0.117 - 0.05 = 0.067
        assert r > 0.0


# ---------------------------------------------------------------------------
# The budget
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("debt", [None, 40.0])
def test_the_tax_on_wages_balances_the_budget(debt):
    """What the taxes collect is what the government spends, less what it can borrow."""
    params = OLGParameters()
    economy = economy_at(params, params.settings, params.labor * np.array([2.0, 5.0, 9.0]), debt)
    wages = economy.wage * params.labor
    collected = (
        economy.wage_tax * wages
        + 0.124 * wages
        + 0.30 * economy.interest_rate * (economy.capital + economy.debt)
    )
    interest = economy.interest_rate * economy.debt
    new_debt = (params.growth_factor - 1.0) * economy.debt
    spent = economy.purchases + economy.benefits_paid + interest
    assert np.allclose(collected, spent - new_debt)
    assert np.allclose(collected, economy.revenue)


def test_a_payroll_tax_only_takes_the_place_of_the_general_tax():
    params = OLGParameters()
    capital = params.labor * np.array([2.0, 5.0, 9.0])
    before = economy_at(params, params.settings, capital)
    after = economy_at(params, params.reformed_settings({"tau_ss": 0.20}), capital)
    assert np.allclose(before.wage_tax - after.wage_tax, 0.20 - 0.124)
    assert np.allclose(before.wage_tax_total, after.wage_tax_total)


# ---------------------------------------------------------------------------
# The starting point
# ---------------------------------------------------------------------------


def test_the_starting_point_meets_its_targets(model):
    start = model.get_baseline()
    assert start.capital_output_ratio == pytest.approx(3.0, abs=0.001)
    assert start.debt_gdp == pytest.approx(0.99)
    assert start.labor_share == pytest.approx(0.65)
    assert start.gov_spending / start.Y == pytest.approx(0.175)
    # 0.35 / 3.0 - 0.05: with this capital stock no other return is possible.
    assert 100 * start.r == pytest.approx(6.67, abs=0.005)
    assert 100 * start.wage_tax_total == pytest.approx(30.5, abs=0.05)


def test_every_dollar_of_output_goes_somewhere(model):
    """Output is spent by households, bought by the government or invested."""
    start = model.get_baseline()
    assert abs(start.unexplained_output) < 1e-9
    held = start.assets_path @ model.params.cohort_sizes
    assert held == pytest.approx(start.K + start.debt)


def test_nobody_has_to_borrow(model):
    assert model.get_baseline().assets_path[1:].min() > 0


def test_a_two_generation_economy_has_the_textbook_capital_stock():
    """
    With two generations, log utility and no government the answer is known: the young save
    β/(1+β) of their wage, and that is all the capital there is a year later.
    """
    params = OLGParameters(
        n_cohorts=2,
        retirement_age_cohort=1,
        earnings_profile=np.array([1.0]),
        sigma=1.0,
        beta=0.96,
        capital_tax_rate=0.0,
        ss_payroll_rate=0.0,
        ss_replacement_rate=0.0,
        gov_spending_gdp=0.0,
        initial_debt_gdp=0.0,
    )
    saved = params.beta / (1.0 + params.beta)
    by_hand = (saved * (1.0 - params.alpha) / params.growth_factor) ** (1.0 / (1.0 - params.alpha))
    assert OLGModel(params).get_baseline().K == pytest.approx(by_hand, rel=1e-12)


def test_an_economy_that_nobody_could_live_in_is_an_error():
    """A government that buys 90% of output would have to tax wages at more than 100%."""
    with pytest.raises(NoLongRunError):
        OLGModel(OLGParameters(gov_spending_gdp=0.9)).get_baseline()


# ---------------------------------------------------------------------------
# Reforms
# ---------------------------------------------------------------------------

#: Written down before the code, from a separate calculation: GDP and capital in the long
#: run (percent), the return (points), GDP in years 10 and 30 (percent), and what the reform
#: is worth to people born in 1960, 1980, 2005 and 2040 (percent of spending).
PLANNED = {
    "capital tax 35%": (
        {"tau_k": 0.35},
        (-0.96, -2.72, 0.21, -0.51, -0.88),
        (-1.22, -0.68, 0.63, 0.42),
    ),
    "capital tax 25%": (
        {"tau_k": 0.25},
        (0.87, 2.51, -0.19, 0.48, 0.81),
        (1.22, 0.65, -0.71, -0.50),
    ),
    "benefits 35%": (
        {"ss_replacement_rate": 0.35},
        (1.06, 3.06, -0.23, 0.62, 1.00),
        (-3.74, -0.77, 0.76, 0.99),
    ),
    "benefits 45%": (
        {"ss_replacement_rate": 0.45},
        (-1.04, -2.94, 0.23, -0.60, -0.98),
        (3.72, 0.72, -0.80, -1.04),
    ),
    "payroll tax 14.4%": ({"tau_ss": 0.144}, (0, 0, 0, 0, 0), (0, 0, 0, 0)),
}


@pytest.mark.parametrize("name", PLANNED)
def test_the_code_reproduces_the_plan(model, name):
    reform, economy, generations = PLANNED[name]
    result = model.analyze_policy(reform)
    assert (
        result.long_run_gdp_pct_change,
        result.long_run_capital_pct_change,
        result.long_run_interest_rate_change,
        result.year_10_gdp_effect(),
        result.year_30_gdp_effect(),
    ) == pytest.approx(economy, abs=0.02)

    born = result.transition.cohort_birth_years.tolist()
    worth = [result.transition.cohort_welfare_pct[born.index(y)] for y in (1960, 1980, 2005, 2040)]
    assert worth == pytest.approx(generations, abs=0.02)


def test_every_setting_the_page_allows_has_one_long_run(model):
    """Capital tax from 5% to 60% and benefits from 0% to 80%: one answer, and nobody borrows."""
    start = model.get_baseline()
    for capital_tax, benefit in itertools.product((0.05, 0.3, 0.6), (0.0, 0.4, 0.8)):
        reform = {"tau_k": capital_tax, "ss_replacement_rate": benefit}
        settings = model.params.reformed_settings(reform)
        assert len(model.solver.long_run_capital(settings, start.debt)) == 1, reform

        result = model.analyze_policy(reform)
        assert result.transition.converged, reform
        assert abs(result.long_run_gdp_pct_change) < 20, reform
        assert result.transition.plans.savings.min() > -1e-9, reform


def test_the_general_tax_on_wages_can_fall_below_zero(model):
    """With no benefits and a 60% capital tax, part of the payroll tax is paid back."""
    end = model.analyze_policy({"tau_k": 0.60, "ss_replacement_rate": 0.0}).reform
    assert 100 * end.tau_l == pytest.approx(-2.5, abs=0.05)
    assert 0 < end.wage_tax_total < end.tau_ss


def test_the_reports_of_a_reform(model):
    result = model.analyze_policy({"tau_k": 0.35}, policy_name="Capital tax at 35%")
    text = result.summary()
    assert "Capital tax at 35%" in text
    assert "uncertainty" in text
    assert "GDP             -0.96%" in text
    assert "from 30.5% to 28.5%" in text

    table = result.to_transition_dataframe()
    assert len(table) == model.params.transition_years
    assert table["Year"].iloc[0] == 2026
    assert table["GDP_pct_change"].iloc[9] == pytest.approx(result.year_10_gdp_effect())


# ---------------------------------------------------------------------------
# Who pays, by age
# ---------------------------------------------------------------------------


def test_the_accounts_without_a_reform_by_hand(model):
    """The oldest pay tax on their last savings and get one more benefit. The youngest have it all ahead."""
    start = model.get_baseline()
    accounts = model.analyze_policy({}).gen_accounts
    last_year = 0.30 * start.r * start.assets_path[-1] - start.ss_benefit
    assert accounts.lifetime_burden_baseline[-1] == pytest.approx(last_year)

    weight = (1.015 / (1.0 + start.r)) ** np.arange(55)
    assert accounts.newborn_burden_baseline == pytest.approx(start.net_taxes_path @ weight)
    earned = start.w * model.params.earnings_profile @ weight[:44]
    assert accounts.baseline_lifetime_earnings_pv == pytest.approx(earned)
    assert np.allclose(accounts.burden_change, 0.0, atol=1e-9)


def test_a_higher_capital_tax_moves_the_bill_from_new_workers_to_savers(model):
    """New workers pay less, because the tax on wages falls. People near retirement pay more."""
    accounts = model.analyze_policy({"tau_k": 0.35}).gen_accounts
    table = accounts.to_dataframe().set_index("age")
    assert list(table.index) == list(range(21, 76))
    assert table["change_pct_earnings"].loc[21] < -0.5
    assert table["change_pct_earnings"].loc[60] > 0.5
    assert np.allclose(table["reform_burden"] - table["baseline_burden"], table["burden_change"])
    average = np.average(table["burden_change"], weights=table["cohort_size"])
    assert accounts.weighted_burden_change() == pytest.approx(average)
    assert accounts.generational_imbalance == pytest.approx(
        table["burden_change"].loc[21] / table["baseline_burden"].loc[21]
    )


# ---------------------------------------------------------------------------
# The model behind the interface of the macro models
# ---------------------------------------------------------------------------


def _scenario(receipts: float = 0.0, outlays: float = 0.0, years: int = 10) -> MacroScenario:
    return MacroScenario(
        name="Test",
        description="Test scenario",
        receipts_change=np.full(years, receipts),
        outlays_change=np.full(years, outlays),
        horizon_years=years,
    )


def test_more_receipts_become_a_higher_capital_tax():
    """$135 billion a year is 0.45% of a $30 trillion GDP, or a point and a half on the rate."""
    result = PWBMModel().run(_scenario(receipts=135.0))
    assert result.olg_overrides == {"tau_k": pytest.approx(0.315)}
    assert "uncertainty" in result.confidence_label

    # Dollars follow from the change in GDP, on the GDP the adapter was given.
    assert result.gdp_level_pct[0] == pytest.approx(0.0, abs=1e-9)
    assert result.gdp_level_pct[-1] < -0.1
    dollars = result.gdp_level_pct / 100 * 30_000 * 0.28
    assert np.allclose(result.revenue_feedback_billions, dollars)
    assert np.allclose(result.interest_cost_billions, 0.0)


def test_more_outlays_become_a_larger_benefit():
    result = PWBMModel().run(_scenario(outlays=150.0))
    assert result.olg_overrides == {"ss_replacement_rate": pytest.approx(0.44)}
    assert result.gdp_level_pct[-1] < 0


def test_a_scenario_too_small_for_the_model_changes_nothing():
    result = PWBMModel().run(_scenario(receipts=10.0))
    assert result.olg_overrides == {}
    for amounts in (result.gdp_level_pct, result.short_rate_ppts, result.revenue_feedback_billions):
        assert np.allclose(amounts, 0.0)


def test_a_long_scenario_keeps_the_last_year_of_the_path():
    result = PWBMModel().run(_scenario(receipts=135.0, years=90))
    assert len(result.years) == len(result.gdp_level_pct) == 90
    assert np.allclose(result.gdp_level_pct[75:], result.gdp_level_pct[74])


def test_the_adapters_baseline_table():
    table = PWBMModel().get_baseline()
    assert len(table) == 10
    assert table["Year"].iloc[0] == 2025
    assert np.allclose(table["GDP ($T)"], 30.0)
    assert np.allclose(table["Fed Funds (%)"], 6.67, atol=0.005)


# ---------------------------------------------------------------------------
# What the site and the API show
# ---------------------------------------------------------------------------


def test_every_generations_slider_corner_finds_a_steady_state():
    """The API takes a capital tax of 5-60%, a payroll tax of 0-20% and benefits of 0-80%."""
    from fiscal_model.result_views import olg_view

    for tau_k, tau_ss, rep in itertools.product([0.05, 0.3, 0.6], [0.0, 0.124, 0.2], [0.0, 0.4, 0.8]):
        view = olg_view(tau_k, tau_ss, rep)
        if not view["changed"]:
            continue
        assert view["converged"], (tau_k, tau_ss, rep, view["solver_status"])
        assert view["long_run"]["gdp_pct"] > -50, (tau_k, tau_ss, rep)
    # A capital-tax cut raises long-run output.
    assert olg_view(0.05, 0.124, 0.4)["long_run"]["gdp_pct"] > 0


def test_olg_view_generational_accounts_in_pct_lifetime_earnings():
    """olg_view exposes generational burden changes in % of baseline lifetime earnings."""
    from fiscal_model.result_views import olg_view

    view = olg_view(0.35, 0.124, 0.4)
    accounts = view["accounts"]
    assert accounts is not None
    assert accounts["newborn_burden_change_pct"] is not None
    assert accounts["weighted_burden_change_pct"] is not None
    assert accounts["shift_to_young_pct"] is not None
    assert all("change_pct" in row and row["change_pct"] is not None for row in accounts["by_age"])


def test_olg_view_shows_the_tax_on_wages_that_balances_the_budget(model):
    """The general tax and the payroll tax together. Only a real change moves it."""
    from fiscal_model.result_views import olg_view

    start = model.get_baseline().wage_tax_total
    higher_capital_tax = olg_view(0.35, 0.124, 0.40)["long_run"]
    assert higher_capital_tax["wage_tax_rate_baseline"] == pytest.approx(start)
    assert higher_capital_tax["wage_tax_rate_reform"] < start - 0.01

    higher_payroll_tax = olg_view(0.30, 0.15, 0.40)
    assert higher_payroll_tax["changed"] is True
    assert higher_payroll_tax["long_run"]["wage_tax_rate_reform"] == pytest.approx(start)
    assert higher_payroll_tax["long_run"]["gdp_pct"] == pytest.approx(0.0, abs=1e-6)
    assert max(abs(row["pct"]) for row in higher_payroll_tax["welfare_by_birth_year"]) < 1e-6
    assert max(abs(row["change_pct"]) for row in higher_payroll_tax["accounts"]["by_age"]) < 1e-6


def test_olg_view_without_a_long_run_says_so(monkeypatch):
    from fiscal_model.result_views import olg_view

    def none_found(*args, **kwargs):
        raise NoLongRunError("No long run for these settings.")

    monkeypatch.setattr(OLGModel, "analyze_policy", none_found)
    view = olg_view(0.35, 0.124, 0.40)
    assert view["changed"] is True
    assert view["converged"] is False
    assert view["solver_status"] == "no_long_run"
    assert "long_run" not in view


def test_olg_view_keeps_the_long_run_when_it_finds_no_path(monkeypatch):
    """What each generation gains or pays depends on the years between, so it stays blank."""
    from fiscal_model.result_views import olg_view

    monkeypatch.setattr("fiscal_model.models.olg.solver._MAX_ROUNDS", 2)
    view = olg_view(0.35, 0.124, 0.40)
    assert view["converged"] is True
    assert view["long_run"]["gdp_pct"] == pytest.approx(PLANNED["capital tax 35%"][1][0], abs=0.02)
    assert view["path_converged"] is False
    assert view["path_settles"] is False
    assert view["welfare_by_birth_year"] is None
    assert view["accounts"] is None


def test_the_older_apps_tab_shows_the_same_results():
    from streamlit.testing.v1 import AppTest

    def page():
        import streamlit as st

        from fiscal_model.ui.tabs.generational_analysis import render_generational_analysis_tab

        render_generational_analysis_tab(st, {"scored": True}, run_id="test")

    app = AppTest.from_function(page, default_timeout=60).run()
    app.slider(key="olg_tau_k").set_value(35).run()
    app.button(key="olg_run_button").click().run()
    assert not app.exception
    shown = {metric.label: metric.value for metric in app.metric}
    assert shown["Long-run GDP"] == f"{PLANNED['capital tax 35%'][1][0]:+.2f}%"
    assert shown["K/Y ratio (baseline)"] == "3.00"


# ---------------------------------------------------------------------------
# The separate two-parameter model for the classroom
# ---------------------------------------------------------------------------


def test_simple_olg_calibrated_gdp_interest_debt_and_tau_k():
    """SimpleOLGModel calibrates TFP to initial GDP, a positive real r, the app's debt/GDP, and charges tau_k."""
    from fiscal_model.models.olg.simple import SimpleOLGModel

    model = SimpleOLGModel()
    from fiscal_model.constants import GDP_RATIOS

    assert model.params.initial_debt_gdp == GDP_RATIOS["debt_to_gdp"]

    base = model.run()
    assert base.gdp_path[0] == pytest.approx(model.params.initial_gdp, rel=1e-4)
    assert base.interest_path[0] > 0.0

    tax_hike = model.run(capital_tax_change=0.10)
    # No savings response is modelled (no sourced elasticity), so capital is unchanged...
    assert tax_hike.capital_path[-1] == pytest.approx(base.capital_path[-1])
    # ...but the capital tax now reaches the generational accounts.
    assert np.nanmean(tax_hike.net_tax_rate) > np.nanmean(base.net_tax_rate)


# ---------------------------------------------------------------------------
# What the website's page says in its own words
# ---------------------------------------------------------------------------

GENERATIONS_PAGE = REPO / "web/app/generations/page.tsx"


def _page_text() -> str:
    text = re.sub(r"\{\"\s*\"\}|<[^>]+>", " ", GENERATIONS_PAGE.read_text(encoding="utf-8"))
    return re.sub(r"\s+", " ", text.replace("&apos;", "'"))


def test_the_page_prints_the_models_own_figures(model):
    start = model.get_baseline()
    p = model.params
    text = _page_text()
    assert round(start.capital_output_ratio, 2) == 3.0
    assert "capital is worth three times a year's GDP" in text
    assert f"the government owes {start.debt_gdp:.0%} of GDP and buys {p.gov_spending_gdp:.1%} of it" in text
    assert f"a retired person gets {p.ss_replacement_rate:.0%} of the average wage" in text
    assert f"The {p.capital_tax_rate:.0%} tax on capital income" in text
    assert f"growth of {p.growth_factor - 1:.0%} a year" in text
    assert f"The debt grows {p.growth_factor - 1:.0%} a year whatever you choose" in text
    assert f"government pays {start.r * start.debt / start.Y:.1%} of GDP in interest" in text
    assert f"Auerbach-Kotlikoff model of {p.n_cohorts} generations (ages 21 to 75)" in text
    assert f"the {p.transition_years} years on the way there" in text


def _worth_to_a_new_worker(params: OLGParameters, economy: Economy, before: Economy) -> float:
    """What a whole life in one economy is worth against another, in percent of spending."""
    ages = params.n_cohorts
    growth = (1.0 + params.wage_growth) ** np.arange(ages)

    def spending(prices: Economy) -> np.ndarray:
        everywhere = np.zeros((1, ages), dtype=int)
        plans = plan_lives(params, prices, everywhere, np.zeros(1, dtype=int), np.zeros(1))
        return plans.spending * growth

    change = consumption_equivalent(spending(economy), spending(before), params.sigma, params.beta)
    return float(change[0]) * 100.0


def test_the_tax_on_wages_decides_when_later_generations_go_against_the_economy(model):
    """
    ``againstTheEconomy`` in web/lib/olg.ts gives one reason when GDP goes one way and people
    born later the other: the tax on wages. It has to hold wherever the page can say it.
    """
    p = model.params
    start = model.get_baseline()
    before = economy_at(p, p.settings, np.array([start.K]), start.debt)
    against = 0
    for capital_tax, benefit in itertools.product(range(5, 61, 5), range(0, 81, 10)):
        settings = p.reformed_settings(
            {"tau_k": capital_tax / 100, "ss_replacement_rate": benefit / 100}
        )
        after = OLGSolver(p).solve_steady_state(settings, start.debt)
        economy = economy_at(p, settings, np.array([after.K]), start.debt)
        everything = _worth_to_a_new_worker(p, economy, before)
        if (after.Y - start.Y) * everything >= 0:
            continue
        against += 1
        only_the_tax = _worth_to_a_new_worker(p, replace(before, wage_tax=economy.wage_tax), before)
        all_but_the_tax = _worth_to_a_new_worker(
            p, replace(economy, wage_tax=before.wage_tax), before
        )
        assert only_the_tax * everything > 0, (capital_tax, benefit)
        assert all_but_the_tax * everything < 0, (capital_tax, benefit)
    assert against > 10


def test_a_generation_can_pay_less_tax_and_still_lose(model):
    """The note under the bars by age: people of 40, with a benefit of 35%."""
    result = model.analyze_policy({"ss_replacement_rate": 0.35})
    path = result.transition
    welfare = dict(zip(path.cohort_birth_years.tolist(), path.cohort_welfare_pct, strict=True))
    assert result.gen_accounts.burden_change[40 - 21] < 0
    assert welfare[2026 - 40] < 0
    component = (REPO / "web/components/Generations.tsx").read_text(encoding="utf-8")
    assert "With a benefit of 35% instead of 40%" in component
    assert "people of 40 pay less and still lose" in re.sub(r"\s+", " ", component)


def test_the_capital_tax_hardly_moves_gdp_when_people_put_off_spending_half_as_readily():
    """How readily they do is one over sigma, and the discount factor is set again."""
    params = OLGParameters()
    less = replace(params, sigma=2 * params.sigma)
    model = OLGModel(replace(less, beta=calibrate_beta(less)))
    for rate in (0.25, 0.35):
        change = model.analyze_policy({"tau_k": rate})
        assert abs(change.long_run_gdp_pct_change) < 0.05


# ---------------------------------------------------------------------------
# What the methodology notes print
# ---------------------------------------------------------------------------

#: The changes in the notes' two tables, by what their first cell says.
CHANGES = {
    "Tax on capital 25%": {"tau_k": 0.25},
    "Tax on capital 35%": {"tau_k": 0.35},
    "Benefit 35% of the average wage": {"ss_replacement_rate": 0.35},
    "Benefit 45% of the average wage": {"ss_replacement_rate": 0.45},
}

#: The rows of the notes' last table: inputs that differ, and capital as a multiple of GDP.
ASSUMPTIONS = {
    "As built": ({}, None),
    "Capital stock 2.5 times GDP": ({}, 2.5),
    "Capital stock 3.5 times GDP": ({}, 3.5),
    "Risk aversion 1.0": ({"sigma": 1.0}, 3.0),
    "Risk aversion 2.0": ({"sigma": 2.0}, 3.0),
    "Risk aversion 3.0": ({"sigma": 3.0}, 3.0),
    "Tax on capital 15% at the start": ({"capital_tax_rate": 0.15}, 3.0),
    "Tax on capital 20% at the start": ({"capital_tax_rate": 0.20}, 3.0),
    "Tax on capital 36% at the start": ({"capital_tax_rate": 0.36}, 3.0),
    "Population grows 0.2% a year": ({"pop_growth": 0.002}, 3.0),
    "Population grows 1.0% a year": ({"pop_growth": 0.010}, 3.0),
    "Wages grow 1.0% a year": ({"wage_growth": 0.010}, 3.0),
    "Wages grow 2.0% a year": ({"wage_growth": 0.020}, 3.0),
    "The same earnings at every age": ({"earnings_profile": np.ones(44)}, 3.0),
    "People live to 85": ({"n_cohorts": 65}, 3.0),
    "No government debt": ({"initial_debt_gdp": 0.0}, 3.0),
    "Debt 50% of GDP": ({"initial_debt_gdp": 0.5}, 3.0),
    "Debt 150% of GDP": ({"initial_debt_gdp": 1.5}, 3.0),
    "Capital's share 0.30": ({"alpha": 0.30}, 3.0),
    "Capital's share 0.40": ({"alpha": 0.40}, 3.0),
    "Depreciation 5.5% a year": ({"delta": 0.055}, 3.0),
}


@pytest.fixture(scope="module")
def notes() -> str:
    text = (REPO / "docs/METHODOLOGY.md").read_text(encoding="utf-8")
    return text.split("\n## Overlapping Generations Model\n", 1)[1].split("\n## ", 1)[0]


def _table(notes: str, header: str) -> dict[str, list[str]]:
    """The cells of each row of a table after the first one, by what the first one says."""
    assert notes.count(header) == 1, header
    lines = notes[notes.index(header) :].splitlines()[2:]
    rows = {}
    for line in itertools.takewhile(lambda line: line.startswith("|"), lines):
        first, *others = (cell.strip() for cell in line.strip("|").split("|"))
        rows[first] = others
    return rows


def _cbo(variable: str, year: int) -> float:
    """One figure from CBO's February 2026 baseline, in billions of dollars."""
    kind = "economic" if variable == "nominal_gdp" else "budget"
    path = REPO / f"fiscal_model/data_files/cbo_baseline/cbo_{kind}_baseline.csv"
    with path.open(encoding="utf-8", newline="") as lines:
        rows = csv.DictReader(line for line in lines if not line.startswith("#"))
        for row in rows:
            if (row["vintage"], row["variable"]) == ("cbo_feb_2026", variable) and int(
                row["fiscal_year"]
            ) == year:
                return float(row["value"])
    raise KeyError((variable, year))


def _signed(value: float) -> str:
    """A change as the notes print it: +0.87, −0.96, or 0.00 with no sign."""
    text = f"{value:+.2f}".replace("-", "−")
    return "0.00" if text[1:] == "0.00" else text


def _gain_by_birth_year(result) -> dict[int, float]:
    path = result.transition
    return dict(zip(path.cohort_birth_years.tolist(), path.cohort_welfare_pct, strict=True))


def test_the_notes_say_what_goes_into_the_model(model, notes):
    p = model.params
    values = {name: cells[0] for name, cells in _table(notes, "| Input | Value |").items()}
    peak = 21 + int(np.argmax(p.earnings_profile))
    assert values == {
        "Capital stock": "3.0 times GDP",
        "Discount factor": f"{p.beta}",
        "Capital's share of output": f"{p.alpha}",
        "Depreciation": f"{p.delta:.0%} a year",
        "Government purchases": f"{p.gov_spending_gdp:.1%} of GDP",
        "Government debt": f"{p.initial_debt_gdp:.0%} of GDP",
        "Payroll tax, both shares": f"{p.ss_payroll_rate:.1%}",
        "Social Security benefit": f"{p.ss_replacement_rate:.0%} of the average wage",
        "Tax on capital income, corporate and individual together": f"{p.capital_tax_rate:.0%}",
        "Growth of wages": f"{p.wage_growth:.1%} a year",
        "Growth of the population": f"{p.pop_growth:.1%} a year",
        "Risk aversion: how strongly people resist uneven spending": f"{p.sigma}",
        "Earnings by age": f"a curve that peaks at {peak}",
    }
    text = " ".join(notes.split())
    debt = _cbo("debt_held_by_public", 2025) / _cbo("nominal_gdp", 2025)
    assert f"CBO, February 2026: {debt:.1%} at the end of fiscal 2025" in text
    marginal = [cbo_parameter("cbo_feb_2026", "tp_emtr_capital_overall", y) for y in (2026, 2036)]
    assert "new investment at {:.0f}% in 2026 and {:.0f}% in 2036".format(*marginal) in text


def test_the_notes_describe_the_starting_point(model, notes):
    p, start = model.params, model.get_baseline()
    text = " ".join(notes.split())
    spending = (p.beta * (1 + start.r * (1 - p.capital_tax_rate))) ** (1 / p.sigma) - 1
    patient = OLGSolver(replace(p, beta=0.96)).solve_steady_state().capital_output_ratio
    peak = 21 + int(np.argmax(p.earnings_profile))
    for sentence in (
        f"model of {p.n_cohorts} age groups, from 21 to {20 + p.n_cohorts}. "
        f"People work until {21 + p.retirement_age_cohort}",
        f"the path to it over {p.transition_years} years",
        f"Y = K^{p.alpha} × L^{1 - p.alpha:.2f}",
        f"r = {p.alpha} × Y / K − {p.delta:.0%}",
        f"grows {p.pop_growth:.1%} a year and wages {p.wage_growth:.1%}, so the whole economy "
        f"grows {p.growth_factor - 1:.1%} a year",
        f"a discount factor of {p.beta} and a risk aversion of {p.sigma}, spending grows",
        f"[{p.beta} × (1 + r × (1 − capital tax rate))]^(1/{p.sigma})",
        f"That is {spending:.1%} a year at the starting point",
        f"Earnings rise with age until {peak} and then fall",
        f"With 0.96, the value used until December 2026, it would be {patient:.1f} times GDP",
        f"(r − {p.growth_factor - 1:.1%}) × debt",
        f"The debt grows {p.growth_factor - 1:.1%} a year whatever a reform does",
        f"the same return as capital earns, {start.r:.1%} after inflation",
        f"Consumption is {start.consumption / start.Y:.1%} of GDP, purchases "
        f"{start.gov_spending / start.Y:.1%} and investment {start.investment / start.Y:.1%}",
    ):
        assert sentence in text, sentence

    gdp = {year: _cbo("nominal_gdp", year) for year in (2026, 2036)}
    benefits = [_cbo("social_security_gross", year) / gdp[year] for year in gdp]
    interest = [_cbo("net_interest", year) / gdp[year] for year in gdp]
    assert _table(notes, "| | Model | For comparison |") == {
        "Social Security benefits": [
            f"{start.ss_outlays / start.Y:.1%} of GDP",
            "CBO, February 2026: {:.1%} in 2026 and {:.1%} in 2036".format(*benefits),
        ],
        "Taxes on wages, payroll tax included": [
            f"{start.wage_tax_total:.1%}",
            "28% on average from 1995 to 2007, in Trabandt and Uhlig",
        ],
        "Interest on the debt": [
            f"{start.r * start.debt_gdp:.1%} of GDP",
            "CBO, February 2026: {:.1%} in 2026 and {:.1%} in 2036".format(*interest),
        ],
    }


def test_the_notes_say_what_each_change_does(model, notes):
    economy = _table(notes, "| Change | GDP, year 10 |")
    people = _table(notes, "| Change | Born 1960 |")
    assert list(economy) == list(people) == list(CHANGES)
    for name, reform in CHANGES.items():
        result = model.analyze_policy(reform)
        assert economy[name] == [
            _signed(result.year_10_gdp_effect()),
            _signed(result.year_30_gdp_effect()),
            _signed(result.long_run_gdp_pct_change),
            _signed(result.long_run_capital_pct_change),
            _signed(result.long_run_interest_rate_change),
            f"{result.reform.wage_tax_total:.1%}",
        ]
        gain = _gain_by_birth_year(result)
        oldest = min(gain)
        other_sign = [year for year in sorted(gain) if gain[year] * gain[oldest] < 0]
        assert other_sign == list(range(other_sign[0], max(gain) + 1))
        shown = [_signed(gain[year]) for year in (1960, 1980, 2005, 2040)]
        assert people[name] == [*shown, str(other_sign[0])]


def test_the_notes_explain_why_later_generations_lose_from_a_lower_tax_on_capital(model, notes):
    p, start = model.params, model.get_baseline()
    result = model.analyze_policy({"tau_k": 0.25})
    settings = p.reformed_settings({"tau_k": 0.25})
    before = economy_at(p, p.settings, np.array([start.K]), start.debt)
    after = economy_at(p, settings, np.array([result.reform.K]), start.debt)

    wage = _worth_to_a_new_worker(p, replace(before, wage=after.wage), before)
    returns = replace(before, interest_rate=after.interest_rate, settings=settings)
    saving = _worth_to_a_new_worker(p, returns, before)
    tax = _worth_to_a_new_worker(p, replace(before, wage_tax=after.wage_tax), before)
    together = _worth_to_a_new_worker(p, after, before)
    rise = 100 * (result.reform.wage_tax_total - start.wage_tax_total)
    gain = _gain_by_birth_year(result)
    youngest = min(2026 - year for year in gain if gain[year] > 0)
    text = " ".join(notes.split())
    for sentence in (
        f"the tax on wages rises by {rise:.1f} points",
        f"the higher wage alone is worth {wage:.1f}% of lifetime spending and the higher return "
        f"after tax {saving:.1f}%, while the higher tax on wages costs {-tax:.1f}%",
        f"All of it together is a loss of {-together:.1f}%",
        f"People of {youngest} and older in 2026 gain",
    ):
        assert sentence in text, sentence


def test_the_notes_show_how_far_the_results_depend_on_the_assumptions(notes):
    printed = _table(notes, "| Assumption | GDP, tax on capital 5 points lower / higher |")
    assert list(printed) == list(ASSUMPTIONS)
    furthest = {"tax on capital, GDP": (0.0, ""), "benefit, new worker": (0.0, "")}
    built = None
    for name, (inputs, target) in ASSUMPTIONS.items():
        p = replace(OLGParameters(), **inputs)
        if target is not None:
            p = replace(p, beta=calibrate_beta(p, target))
        solver = OLGSolver(p)
        start = solver.solve_steady_state()
        before = economy_at(p, p.settings, np.array([start.K]), start.debt)
        gdp, worth = [], []
        for reform in (
            {"tau_k": p.capital_tax_rate - 0.05},
            {"tau_k": p.capital_tax_rate + 0.05},
            {"ss_replacement_rate": 0.35},
            {"ss_replacement_rate": 0.45},
        ):
            settings = p.reformed_settings(reform)
            end = solver.solve_steady_state(settings, start.debt)
            after = economy_at(p, settings, np.array([end.K]), start.debt)
            gdp.append((end.Y / start.Y - 1) * 100)
            worth.append(_worth_to_a_new_worker(p, after, before))
        assert printed[name] == [
            f"{_signed(gdp[0])} / {_signed(gdp[1])}",
            f"{_signed(worth[0])} / {_signed(worth[1])}",
            f"{_signed(gdp[2])} / {_signed(gdp[3])}",
            f"{_signed(worth[2])} / {_signed(worth[3])}",
        ], name
        # The sentence under the table: the direction for new workers is the same in each row.
        assert worth[0] < 0 < worth[1], name
        assert worth[3] < 0 < worth[2], name
        built = built or (gdp[0], worth[2])
        for what, value, usual in zip(furthest, (gdp[0], worth[2]), built, strict=True):
            furthest[what] = max(furthest[what], (abs(value - usual), name))
    assert furthest["tax on capital, GDP"][1] == "Risk aversion 3.0"
    assert furthest["benefit, new worker"][1] == "People live to 85"


def test_the_notes_say_that_an_account_can_point_the_other_way(model, notes):
    """The accounts leave out what a reform does to wages and returns."""
    text = " ".join(notes.split())
    accounts = model.analyze_policy({}).gen_accounts
    share = accounts.to_pct_lifetime_earnings(accounts.newborn_burden_baseline)
    assert f"a new worker's account is {share:.1f}% of that" in text

    result = model.analyze_policy({"ss_replacement_rate": 0.35})
    gain = _gain_by_birth_year(result)
    change = result.gen_accounts.burden_change
    ages = [21 + i for i in range(len(change)) if change[i] < 0 and gain[2026 - 21 - i] < 0]
    assert ages == list(range(ages[0], ages[-1] + 1))
    assert f"to 35%, people of {ages[0]} to {ages[-1]} pay less and still lose" in text


def test_the_notes_give_todays_size_beside_the_old_one(model, notes):
    """The old figures come from code that is gone. Today's have to be the model's own."""
    text = " ".join(notes.split())
    higher_tax = model.analyze_policy({"tau_k": 0.35})
    lower_benefit = _gain_by_birth_year(model.analyze_policy({"ss_replacement_rate": 0.35}))
    assert f"lowers it by {-higher_tax.long_run_gdp_pct_change:.2f}% in this one" in text
    assert f"people born in 2040, and is worth {lower_benefit[2040]:.2f}% now" in text


def test_the_notes_describe_the_classrooms_simpler_model(notes):
    from fiscal_model.models.olg.simple import OLGParams

    simple = OLGParams()
    assert (simple.initial_gdp, simple.initial_capital_gdp_ratio) == (29_000.0, 3.0)
    text = " ".join(notes.split())
    assert "starts from a GDP of $29 trillion and a capital stock of three times that" in text
