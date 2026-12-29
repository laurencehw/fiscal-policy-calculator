"""
Tests for macro model adapter module.

Tests cover:
- SimpleMultiplierAdapter and PublishedResponsesAdapter
- MacroScenario creation
- MacroResult properties
- Policy to scenario conversion
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from fiscal_model.economic_feedback import published
from fiscal_model.models import (
    FiscalClosureType,
    FRBUSAdapter,
    MacroResult,
    MacroScenario,
    MonetaryPolicyRule,
    PublishedResponsesAdapter,
    SimpleMultiplierAdapter,
    policy_to_scenario,
)
from fiscal_model.policies import PolicyType, TaxPolicy

#: The series of a run that a page, the API or Ask can show.
RESULT_SERIES = (
    "gdp_level_pct",
    "gdp_growth_ppts",
    "employment_change_millions",
    "unemployment_rate_ppts",
    "short_rate_ppts",
    "long_rate_ppts",
    "revenue_feedback_billions",
    "interest_on_existing_debt_billions",
    "interest_cost_billions",
)


class TestMacroScenario:
    """Test MacroScenario data class."""

    def test_default_scenario(self):
        """Test scenario with defaults."""
        scenario = MacroScenario(
            name="Test",
            description="Test scenario",
        )

        assert scenario.start_year == 2025
        assert scenario.horizon_years == 10
        assert len(scenario.receipts_change) == 10
        assert len(scenario.outlays_change) == 10
        assert np.all(scenario.receipts_change == 0)
        assert np.all(scenario.outlays_change == 0)

    def test_custom_scenario(self):
        """Test scenario with custom values."""
        receipts = np.array([-100.0] * 10)
        outlays = np.array([50.0] * 10)

        scenario = MacroScenario(
            name="Custom",
            description="Custom scenario",
            start_year=2026,
            horizon_years=10,
            receipts_change=receipts,
            outlays_change=outlays,
            fiscal_closure=FiscalClosureType.SPENDING_CUTS,
            monetary_rule=MonetaryPolicyRule.ZERO_LOWER_BOUND,
        )

        assert scenario.start_year == 2026
        assert np.all(scenario.receipts_change == -100.0)
        assert np.all(scenario.outlays_change == 50.0)
        assert scenario.fiscal_closure == FiscalClosureType.SPENDING_CUTS
        assert scenario.monetary_rule == MonetaryPolicyRule.ZERO_LOWER_BOUND

    def test_fiscal_closure_types(self):
        """Test all fiscal closure types."""
        for closure in FiscalClosureType:
            scenario = MacroScenario(
                name=f"Test {closure}",
                description="Test",
                fiscal_closure=closure,
            )
            assert scenario.fiscal_closure == closure

    def test_monetary_policy_rules(self):
        """Test all monetary policy rules."""
        for rule in MonetaryPolicyRule:
            scenario = MacroScenario(
                name=f"Test {rule}",
                description="Test",
                monetary_rule=rule,
            )
            assert scenario.monetary_rule == rule


class TestSimpleMultiplierAdapter:
    """Test SimpleMultiplierAdapter."""

    @pytest.fixture
    def adapter(self):
        """Create adapter with default parameters."""
        return SimpleMultiplierAdapter()

    @pytest.fixture
    def custom_adapter(self):
        """Create adapter with custom parameters."""
        return SimpleMultiplierAdapter(
            spending_multiplier=1.5,
            tax_multiplier=-0.7,
            marginal_tax_rate=0.30,
            multiplier_decay=0.8,
        )

    def test_adapter_properties(self, adapter):
        """Test adapter name and description."""
        assert adapter.name == "Simple Multiplier"
        assert "Keynesian" in adapter.description or "multiplier" in adapter.description.lower()

    def test_tax_cut_scenario(self, adapter, sample_macro_scenario):
        """Test tax cut produces GDP increase."""
        result = adapter.run(sample_macro_scenario)

        assert isinstance(result, MacroResult)
        assert result.scenario_name == sample_macro_scenario.name
        assert result.model_name == adapter.name

        # Tax cut should increase GDP
        assert np.all(result.gdp_level_pct > 0)

        # Employment should increase
        assert np.all(result.employment_change_millions > 0)

        # Revenue feedback should be positive
        assert result.cumulative_revenue_feedback > 0

    def test_spending_scenario(self, adapter, spending_scenario):
        """Test spending increase produces GDP increase."""
        result = adapter.run(spending_scenario)

        # Spending increase should increase GDP
        assert np.all(result.gdp_level_pct > 0)

    def test_gdp_effect_builds_then_fades(self, adapter, sample_macro_scenario):
        """Demand effects build over the first years, then fade as the
        monetary offset closes the output gap. (They used to persist at
        full strength for a decade — the review's full-employment
        demand-arithmetic finding.)"""
        result = adapter.run(sample_macro_scenario)

        assert result.gdp_level_pct[0] > 0
        peak_year = int(np.argmax(result.gdp_level_pct))
        assert peak_year <= 4  # peak lands in the first half of the window
        assert result.gdp_level_pct[-1] < result.gdp_level_pct[peak_year]
        assert result.gdp_level_pct[-1] >= 0

    def test_multiplier_decay(self, adapter, sample_macro_scenario):
        """Test that multiplier effect decays over time."""
        result = adapter.run(sample_macro_scenario)

        # Growth rate should decrease as decay kicks in
        growth_rates = result.gdp_growth_ppts

        # Later growth rates should be smaller (effect decaying)
        assert growth_rates[-1] < growth_rates[0]

    def test_custom_multipliers(self, custom_adapter, sample_macro_scenario):
        """Test that custom multipliers affect results."""
        default_adapter = SimpleMultiplierAdapter()

        default_result = default_adapter.run(sample_macro_scenario)
        custom_result = custom_adapter.run(sample_macro_scenario)

        # Custom has higher tax multiplier, should have larger effect
        assert custom_result.gdp_level_pct[0] != default_result.gdp_level_pct[0]

    def test_interest_rate_effect(self, adapter, sample_macro_scenario):
        """Test interest rate response to deficit."""
        result = adapter.run(sample_macro_scenario)

        # Tax cut increases deficit, should raise rates
        # (But effect depends on crowding out assumptions)
        assert result.long_rate_ppts is not None
        assert len(result.long_rate_ppts) == 10

    def test_result_dataframe(self, adapter, sample_macro_scenario):
        """Test MacroResult to_dataframe method."""
        result = adapter.run(sample_macro_scenario)

        df = result.to_dataframe()

        assert len(df) == 10
        assert "Year" in df.columns
        assert "GDP Level (%)" in df.columns
        assert "Employment (M)" in df.columns
        assert "Revenue Feedback ($B)" in df.columns

    def test_cumulative_properties(self, adapter, sample_macro_scenario):
        """Test cumulative effect properties."""
        result = adapter.run(sample_macro_scenario)

        # Cumulative GDP effect
        manual_sum = float(np.sum(result.gdp_level_pct))
        assert abs(result.cumulative_gdp_effect - manual_sum) < 0.001

        # Cumulative revenue feedback
        feedback_sum = float(np.sum(result.revenue_feedback_billions))
        assert abs(result.cumulative_revenue_feedback - feedback_sum) < 0.001

    def test_baseline_projection(self, adapter):
        """Test baseline economic projection."""
        baseline = adapter.get_baseline()

        assert len(baseline) == 10
        assert "Year" in baseline.columns
        assert "GDP ($T)" in baseline.columns
        assert baseline["GDP ($T)"].iloc[0] > 0

    def test_zero_scenario(self, adapter):
        """Test scenario with no fiscal change."""
        scenario = MacroScenario(
            name="No Change",
            description="Zero fiscal impulse",
        )

        result = adapter.run(scenario)

        # No fiscal change = no GDP effect
        assert np.allclose(result.gdp_level_pct, 0, atol=0.001)
        assert np.allclose(result.employment_change_millions, 0, atol=0.001)


class TestFRBUSAdapter:
    """Test FRBUSAdapter."""

    def test_adapter_properties(self):
        """Test FRBUS adapter properties."""
        adapter = FRBUSAdapter(
            model_path="/tmp/model.xml",
            data_path="/tmp/LONGBASE.TXT",
        )

        assert adapter.name == "FRB/US"
        assert "Federal Reserve" in adapter.description

    def test_run_with_nonexistent_files(self):
        """Test that run raises error with nonexistent model files."""
        adapter = FRBUSAdapter(
            model_path="nonexistent.xml",
            data_path="nonexistent.txt",
        )

        scenario = MacroScenario(name="Test", description="Test")

        with pytest.raises((ImportError, FileNotFoundError)):
            adapter.run(scenario)

    def test_missing_paths_raises_error(self):
        """Test that missing paths raise a clear error."""
        import os
        # Ensure env vars are not set
        env = os.environ.copy()
        os.environ.pop("FRBUS_MODEL_PATH", None)
        os.environ.pop("FRBUS_DATA_PATH", None)
        try:
            with pytest.raises(FileNotFoundError, match="FRBUS_MODEL_PATH"):
                FRBUSAdapter()
        finally:
            os.environ.update(env)


class TestPublishedResponsesAdapter:
    """The engine behind the view with economic feedback (``tests/test_economic_feedback.py``
    has the calculation itself)."""

    @pytest.fixture
    def adapter(self):
        return PublishedResponsesAdapter()

    def test_adapter_properties(self, adapter):
        assert adapter.name == "CBO's published responses"
        assert "CBO has published" in adapter.description

    def test_a_tax_cut_lifts_output_at_first_and_lowers_it_later(self, adapter, sample_macro_scenario):
        """Demand fades within five years. The debt and its interest stay."""
        result = adapter.run(sample_macro_scenario)

        assert result.scenario_name == sample_macro_scenario.name
        assert result.model_name == adapter.name
        assert len(result.years) == sample_macro_scenario.horizon_years
        assert result.gdp_level_pct[0] > 0 > result.gdp_level_pct[-1]
        assert result.employment_change_millions[0] > 0
        assert result.unemployment_rate_ppts[0] < 0
        assert result.revenue_feedback_billions[0] > 0 > result.revenue_feedback_billions[-1]
        assert (result.long_rate_ppts > 0).all()
        assert (np.diff(result.interest_cost_billions) > 0).all()
        assert (result.interest_on_existing_debt_billions > 0).all()

    def test_a_dollar_the_government_spends_moves_output_more_than_a_tax_cut(self, adapter):
        spent = adapter.run(MacroScenario("s", "s", outlays_change=np.full(10, 100.0)))
        cut = adapter.run(MacroScenario("t", "t", receipts_change=np.full(10, -100.0)))
        np.testing.assert_allclose(
            cut.gdp_from_demand_pct, published("spent_broad") * spent.gdp_from_demand_pct
        )
        # More demand means higher short-term rates for some years. After that only the debt
        # counts, which is almost the same.
        assert spent.long_rate_ppts[0] > 1.5 * cut.long_rate_ppts[0]
        assert spent.long_rate_ppts[-1] == pytest.approx(cut.long_rate_ppts[-1], rel=0.05)

    def test_the_parts_of_output_add_up(self, adapter, sample_macro_scenario):
        result = adapter.run(sample_macro_scenario)
        parts = result.gdp_from_demand_pct + result.gdp_from_work_pct + result.gdp_from_capital_pct
        np.testing.assert_allclose(result.gdp_level_pct, parts, atol=1e-12)

    def test_a_channel_of_its_own_joins_the_other_parts(self, adapter):
        """The corporate rate and the write-off of equipment move the stock of capital."""
        channel = np.linspace(0.0, -0.002, 10)
        result = adapter.run(MacroScenario("c", "c", supply_gdp_fraction=channel))
        parts = result.gdp_from_demand_pct + result.gdp_from_work_pct + result.gdp_from_capital_pct
        np.testing.assert_allclose(result.gdp_level_pct - parts, 100 * channel, atol=1e-12)
        assert result.supply_revenue_feedback_billions[-1] < 0
        assert adapter.run(MacroScenario("n", "n")).supply_revenue_feedback_billions is None

    def test_nothing_in_nothing_out(self, adapter):
        result = adapter.run(MacroScenario("n", "n"))
        for series in RESULT_SERIES:
            np.testing.assert_array_equal(getattr(result, series), np.zeros(10), err_msg=series)

    def test_a_change_and_its_opposite_give_almost_opposite_results(self, adapter):
        """Exactly opposite but for the output under the ratio of debt to output. Until December
        2026 ending the Social Security cap lost $177.4B of revenue to lower output, and the
        same change the other way round gained $144.4B."""
        rng = np.random.default_rng(20261228)
        for size in (50.0, 300.0, 1_500.0):
            outlays, receipts = rng.normal(0.0, size, (2, 10))
            one = adapter.run(
                MacroScenario("a", "a", outlays_change=outlays, receipts_change=receipts)
            )
            other = adapter.run(
                MacroScenario("b", "b", outlays_change=-outlays, receipts_change=-receipts)
            )
            for series in RESULT_SERIES:
                there, back = getattr(one, series), getattr(other, series)
                np.testing.assert_allclose(
                    back, -there, atol=0.03 * np.abs(there).max(), err_msg=series
                )

    def test_a_horizon_past_the_projection_is_refused(self, adapter):
        with pytest.raises(ValueError, match="projection has 10 years"):
            adapter.run(MacroScenario("l", "l", horizon_years=12))

    def test_baseline_projection(self, adapter):
        baseline = adapter.get_baseline()
        assert list(baseline["Year"]) == list(range(2026, 2036))
        assert baseline["GDP ($T)"].iloc[0] == pytest.approx(31.8, abs=0.8)
        assert (baseline["Employment (M)"] < baseline["Labor force (M)"]).all()


class TestPolicyToScenario:
    """Test policy to scenario conversion."""

    def test_tax_policy_conversion(self):
        """Test converting tax policy to scenario."""
        policy = TaxPolicy(
            name="Test Tax",
            description="Test",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
        )

        # Mock scoring result
        class MockResult:
            final_deficit_effect = np.array([50.0] * 10)

        scenario = policy_to_scenario(policy, MockResult())

        assert scenario.name == policy.name
        assert len(scenario.receipts_change) == 10
        # Tax policy affects receipts
        assert not np.all(scenario.receipts_change == 0)

    def test_custom_scenario_name(self):
        """Test custom scenario name."""
        policy = TaxPolicy(
            name="Original Name",
            description="Test",
            policy_type=PolicyType.INCOME_TAX,
        )

        class MockResult:
            final_deficit_effect = np.array([0.0] * 10)

        scenario = policy_to_scenario(policy, MockResult(), scenario_name="Custom Name")

        assert scenario.name == "Custom Name"

    def test_scenario_horizon_matches_result(self):
        """Test that scenario horizon matches scoring result."""
        policy = TaxPolicy(
            name="Test",
            description="Test",
            policy_type=PolicyType.INCOME_TAX,
        )

        class MockResult:
            final_deficit_effect = np.array([10.0] * 5)  # 5 years

        scenario = policy_to_scenario(policy, MockResult())

        assert scenario.horizon_years == 5
        assert len(scenario.receipts_change) == 5


class TestMacroResultProperties:
    """Test MacroResult computed properties."""

    @pytest.fixture
    def sample_result(self):
        """Create a sample MacroResult."""
        return MacroResult(
            scenario_name="Test",
            model_name="Test Model",
            years=np.arange(2025, 2035),
            gdp_level_pct=np.array([0.1, 0.2, 0.3, 0.35, 0.38, 0.40, 0.41, 0.42, 0.43, 0.44]),
            gdp_growth_ppts=np.array([0.1, 0.1, 0.1, 0.05, 0.03, 0.02, 0.01, 0.01, 0.01, 0.01]),
            employment_change_millions=np.array([0.1, 0.2, 0.3, 0.35, 0.4, 0.42, 0.43, 0.44, 0.45, 0.46]),
            unemployment_rate_ppts=np.array([-0.05] * 10),
            short_rate_ppts=np.array([0.01] * 10),
            long_rate_ppts=np.array([0.02] * 10),
            revenue_feedback_billions=np.array([10.0] * 10),
            interest_cost_billions=np.array([5.0] * 10),
            interest_on_existing_debt_billions=np.array([2.0] * 10),
        )

    def test_cumulative_gdp_effect(self, sample_result):
        """Test cumulative GDP effect calculation."""
        expected = float(np.sum(sample_result.gdp_level_pct))
        assert abs(sample_result.cumulative_gdp_effect - expected) < 0.001

    def test_cumulative_revenue_feedback(self, sample_result):
        """Test cumulative revenue feedback calculation."""
        expected = float(np.sum(sample_result.revenue_feedback_billions))
        assert abs(sample_result.cumulative_revenue_feedback - expected) < 0.001

    def test_net_budget_effect(self, sample_result):
        """Revenue feedback less both amounts of interest."""
        assert sample_result.net_budget_effect == pytest.approx(100.0 - 50.0 - 20.0)

    def test_an_engine_without_interest_on_the_existing_debt_counts_none(self, sample_result):
        sample_result.interest_on_existing_debt_billions = None
        assert sample_result.cumulative_interest_on_existing_debt == 0.0
        assert sample_result.net_budget_effect == pytest.approx(100.0 - 50.0)


class TestIntegration:
    """Integration tests combining multiple components."""

    def test_full_pipeline(self):
        """Test full pipeline from policy to macro result."""
        # Create policy
        policy = TaxPolicy(
            name="Integration Test",
            description="Test full pipeline",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=-0.02,
        )

        # Mock scoring result (tax cut = deficit increase)
        class MockScoringResult:
            final_deficit_effect = np.array([100.0] * 10)  # $100B/yr deficit increase

        # Convert to scenario
        scenario = policy_to_scenario(policy, MockScoringResult())

        # Run through adapter
        adapter = SimpleMultiplierAdapter()
        result = adapter.run(scenario)

        # Verify results make sense
        assert result.cumulative_gdp_effect > 0  # Tax cut stimulates
        assert result.cumulative_revenue_feedback > 0  # GDP growth generates revenue
        assert result.net_budget_effect != 0  # Some net effect

    def test_comparison_tax_vs_spending(self):
        """Compare tax cut vs spending increase effects."""
        adapter = SimpleMultiplierAdapter(
            spending_multiplier=1.0,
            tax_multiplier=-0.5,
        )

        # Tax cut scenario
        tax_scenario = MacroScenario(
            name="Tax Cut",
            description="$100B tax cut",
            receipts_change=np.array([-100.0] * 10),
        )

        # Equivalent spending increase
        spend_scenario = MacroScenario(
            name="Spending",
            description="$100B spending increase",
            outlays_change=np.array([100.0] * 10),
        )

        tax_result = adapter.run(tax_scenario)
        spend_result = adapter.run(spend_scenario)

        # With these multipliers, spending should have larger GDP effect
        # (spending multiplier 1.0 > tax multiplier magnitude 0.5)
        assert spend_result.cumulative_gdp_effect > tax_result.cumulative_gdp_effect
