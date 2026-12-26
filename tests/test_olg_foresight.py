"""
The path after a reform: what the economy does, and what the reform is worth to each generation.

Everyone knows the prices and taxes to come from the day the reform starts.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from fiscal_model.models.olg import OLGModel, OLGParameters, calibrate_beta


@pytest.fixture(scope="module")
def model() -> OLGModel:
    return OLGModel()


@pytest.fixture(scope="module")
def tax_cut(model):
    return model.analyze_policy({"tau_k": 0.20})


def test_a_path_without_a_reform_stays_where_it_is(model):
    start = model.get_baseline()
    path = model.analyze_policy({}).transition
    assert path.converged
    assert np.allclose(path.K_path, start.K, rtol=1e-9)
    assert np.allclose(path.debt_path, start.debt, rtol=1e-9)
    assert np.allclose(path.tau_l_path, start.tau_l, rtol=1e-9)
    assert np.abs(path.cohort_welfare_pct).max() < 1e-6


def test_a_two_generation_path_follows_the_textbook_recursion():
    """
    Two generations, log utility, and a capital tax paid back through lower taxes on wages.

    The young save β/(1+β) of what they take home, whatever the return will be, so the path
    can be worked out one year at a time.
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
    result = OLGModel(params).analyze_policy({"tau_k": 0.30})

    capital = [result.baseline.K]
    for _ in range(params.transition_years - 1):
        wage = 0.65 * capital[-1] ** 0.35
        interest = 0.35 * capital[-1] ** -0.65 - 0.05
        take_home = wage + 0.30 * interest * capital[-1]
        capital.append(params.beta / (1.0 + params.beta) * take_home / params.growth_factor)
    assert result.transition.converged
    assert np.allclose(result.transition.K_path, capital, rtol=1e-7)


@pytest.mark.parametrize(
    "reform",
    [
        {"tau_k": 0.35},
        {"ss_replacement_rate": 0.45},
        {"tau_k": 0.60, "ss_replacement_rate": 0.0},
        {"tau_k": 0.05, "ss_replacement_rate": 0.80, "tau_ss": 0.20},
    ],
)
def test_the_accounts_add_up_in_every_year(model, reform):
    """All output goes somewhere, and taxes less benefits cover the rest of the budget."""
    path = model.analyze_policy(reform).transition
    assert np.abs(path.unexplained_output).max() < 1e-6

    # Add up what every person alive in a year pays, less the benefits they receive.
    p, plans = model.params, path.plans
    year = path.plan_start[:, None] + np.arange(p.n_cohorts)
    counted = plans.alive & (year < p.transition_years)
    paid = np.bincount(
        year[counted], weights=plans.net_taxes[counted] * p.cohort_sizes[plans.stage[counted]]
    )
    needed = path.gov_spending_path + path.debt_path * (1.0 + path.r_path - p.growth_factor)
    assert np.allclose(paid, needed, rtol=1e-6)


@pytest.mark.parametrize(
    "reform",
    [
        {"tau_k": 0.35},
        {"tau_k": 0.25},
        {"ss_replacement_rate": 0.5},
        {"tau_ss": 0.10, "ss_replacement_rate": 0.3},
    ],
)
def test_the_path_ends_at_the_long_run(model, reform):
    result = model.analyze_policy(reform)
    path = result.transition
    assert path.K_path[0] == pytest.approx(result.baseline.K)
    assert path.K_path[-1] == pytest.approx(result.reform.K, rel=1e-3)
    end = result.gdp_transition_pct_change()[-1]
    assert end == pytest.approx(result.long_run_gdp_pct_change, abs=0.02)


def test_the_path_follows_every_generation_with_foresight(tax_cut):
    path = tax_cut.transition
    assert path.expectations == "perfect_foresight"
    assert path.converged
    p = OLGParameters()
    # Every generation alive at the start, plus every one that turns 21 in the window.
    assert len(path.cohort_birth_years) == p.n_cohorts + p.transition_years - 1
    assert np.all(np.diff(path.cohort_birth_years) == 1)
    assert path.cohort_birth_years[0] == 2026 - 21 - (p.n_cohorts - 1)


def test_capital_builds_up_over_decades_not_years(tax_cut):
    gdp = tax_cut.gdp_transition_pct_change()
    long_run = tax_cut.long_run_gdp_pct_change
    assert long_run > 0
    # Savers build capital generation by generation.
    assert gdp[5] < 0.5 * long_run
    assert gdp[30] > 0.75 * long_run


@pytest.mark.parametrize("rate", [0.05, 0.20, 0.25, 0.35, 0.40, 0.60])
def test_later_generations_lose_from_a_lower_capital_tax_and_gain_from_a_higher_one(model, rate):
    """
    The page said the opposite until December 2026. Nobody held the government's debt in that
    version, so a cut that lowered interest rates saved taxpayers money that nobody lost.
    """
    path = model.analyze_policy({"tau_k": rate}).transition
    born = path.cohort_birth_years
    direction = np.sign(rate - model.params.capital_tax_rate)
    assert np.all(direction * path.cohort_welfare_pct[born >= 2000] > 0)
    # People who are already retired hold much of the capital.
    assert np.all(direction * path.cohort_welfare_pct[born <= 1961] < 0)


@pytest.mark.parametrize(
    "assumption",
    [
        {"sigma": 1.0},
        {"sigma": 3.0},
        {"delta": 0.04},
        {"pop_growth": 0.0024},
        {"initial_debt_gdp": 0.0},
        {"ss_replacement_rate": 0.0},
    ],
    ids=lambda assumption: next(iter(assumption)) + "=" + str(next(iter(assumption.values()))),
)
def test_that_direction_does_not_hang_on_one_assumption(assumption):
    """Change an assumption, set the capital stock back to 3.0 times GDP and look again."""
    params = OLGParameters(**assumption)
    params = replace(params, beta=calibrate_beta(params))
    worth = OLGModel(params).analyze_policy({"tau_k": 0.25}).transition.cohort_welfare_pct
    assert worth[-1] < 0
    assert worth[0] > 0


def test_olg_view_reports_welfare_by_birth_year():
    from fiscal_model.result_views import olg_view

    view = olg_view(0.20, 0.124, 0.40)
    assert view["expectations"] == "perfect_foresight"
    assert view["path_converged"] is True
    rows = view["welfare_by_birth_year"]
    assert rows and all(set(r) == {"born", "pct"} for r in rows)
