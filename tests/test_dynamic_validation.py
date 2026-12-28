"""The engine behind economic feedback beside what CBO prints, and what holds for any change.

``tests/test_economic_feedback.py`` sets it beside CBO's estimates for three laws. Until
December 2026 this file tested another engine, whose numbers were set to resemble FRB/US, with
ranges so wide that hardly any answer could fail them.
"""

import numpy as np
import pytest

from fiscal_model.economic_feedback import output_by_quarter
from fiscal_model.models import MacroScenario, PublishedResponsesAdapter


def _run(*, outlays: float = 0.0, receipts: float = 0.0):
    """Ten years of the same change, in billions of dollars a year."""
    scenario = MacroScenario(
        name="x",
        description="x",
        start_year=2026,
        outlays_change=np.full(10, outlays),
        receipts_change=np.full(10, receipts),
    )
    return PublishedResponsesAdapter().run(scenario)


def test_a_dollar_of_purchases_adds_what_cbo_prints():
    """Working paper 2026-01: $1.15 over four quarters (p. 6), $0.50 over eight, and between
    $0.17 and $0.83 if households and companies respond less or more (table 1, p. 7)."""
    path = output_by_quarter()
    assert path[:4].sum() == pytest.approx(1.15)
    assert path.sum() == pytest.approx(0.50)
    assert 0.17 < path.sum() < 0.83


@pytest.mark.parametrize(("outlays", "receipts"), [(100.0, 0.0), (0.0, -100.0), (300.0, 100.0)])
def test_more_debt_raises_rates_and_shrinks_the_stock_of_capital(outlays, receipts):
    result = _run(outlays=outlays, receipts=receipts)
    assert (result.long_rate_ppts > 0).all()
    assert (result.investment_pct < 0).all()
    assert (np.diff(result.capital_stock_pct) < 0).all()
    assert result.gdp_level_pct[-1] < 0


@pytest.mark.parametrize(("outlays", "receipts"), [(100.0, 0.0), (0.0, -100.0)])
def test_interest_costs_more_than_the_economy_gives_back(outlays, receipts):
    """CBO's finding for the 2025 law. Nobody works more in these two."""
    result = _run(outlays=outlays, receipts=receipts)
    interest = result.interest_cost_billions.sum() + result.interest_on_existing_debt_billions.sum()
    assert interest > 10 * abs(result.cumulative_revenue_feedback)
    assert result.net_budget_effect < 0


def test_purchases_paid_for_by_taxes_add_to_output_and_hardly_to_debt():
    """All of the purchases are spent, and 42% of the taxes would have been."""
    paid, borrowed = _run(outlays=100.0, receipts=100.0), _run(outlays=100.0)
    np.testing.assert_allclose(
        paid.gdp_from_demand_pct, (1.0 - 0.42) * borrowed.gdp_from_demand_pct
    )
    assert paid.gdp_level_pct[0] > 0
    # What is left at the end comes from the years in which demand kept interest rates up.
    assert abs(paid.gdp_level_pct[-1]) < 0.2 * abs(borrowed.gdp_level_pct[-1])
    assert abs(paid.interest_cost_billions.sum()) < 0.02 * borrowed.interest_cost_billions.sum()


def test_the_steps_scale_with_the_change():
    """Ten times the money does ten times as much, but for output under the ratio of debt."""
    small, large = _run(receipts=-10.0), _run(receipts=-100.0)
    for series in ("gdp_level_pct", "long_rate_ppts", "revenue_feedback_billions", "interest_cost_billions"):
        ten_times = 10 * getattr(small, series)
        np.testing.assert_allclose(
            getattr(large, series), ten_times, atol=0.01 * np.abs(ten_times).max(), err_msg=series
        )


@pytest.mark.parametrize("a_year", [-5_000.0, -0.001, 0.001, 5_000.0])
def test_very_small_and_very_large_changes_settle(a_year):
    result = _run(receipts=a_year)
    for series in (
        "gdp_level_pct",
        "employment_change_millions",
        "short_rate_ppts",
        "long_rate_ppts",
        "revenue_feedback_billions",
        "interest_on_existing_debt_billions",
        "interest_cost_billions",
    ):
        assert np.isfinite(getattr(result, series)).all(), series
    assert np.sign(result.long_rate_ppts[-1]) == -np.sign(a_year)
