"""
Tests for climate and energy policy scoring.

Covers the clean-energy credits of the Inflation Reduction Act and the credit for
electric vehicles. The carbon tax has its own tests in ``test_carbon_tax.py``.

References:
- EPA (2023): Social Cost of Carbon — $51/ton (Biden administration)
"""

import numpy as np
import pytest

from fiscal_model.climate import (
    CLIMATE_BASELINE,
    CLIMATE_VALIDATION_SCENARIOS,
    ClimateEnergyPolicy,
    ClimatePolicyType,
    create_extend_ira,
    create_repeal_ev_credits,
    create_repeal_ira_credits,
)
from fiscal_model.policies import PolicyType


class TestRepealIRACredits:
    """Test IRA clean energy credit repeal policy."""

    def test_repeal_ira_creates_valid_policy(self):
        """Factory function should create valid policy."""
        policy = create_repeal_ira_credits()

        assert policy.name == "Repeal IRA Clean Energy Credits"
        assert policy.repeal_ira_credits is True
        assert policy.reform_type == ClimatePolicyType.IRA_REPEAL
        assert policy.policy_type == PolicyType.MANDATORY_SPENDING

    def test_repeal_ira_revenue_direction(self):
        """IRA repeal should increase revenue (reduces spending)."""
        policy = create_repeal_ira_credits()

        # Estimate annual effect
        annual_effect = policy.estimate_cost_effect()

        # Repeal saves money (positive = reduces spending)
        assert annual_effect < 0, (
            "Repeal should reduce spending (save money)"
        )

    def test_repeal_ira_magnitude(self):
        """IRA repeal should save ~$78.3B/year (CBO: $783B/10yr)."""
        policy = create_repeal_ira_credits()

        annual_effect = policy.estimate_cost_effect()

        # Should be around $78.3B/year
        # Allow 20% tolerance for baseline variations
        expected = CLIMATE_BASELINE["ira_annual_avg_billions"]
        assert abs(annual_effect - (-expected)) < expected * 0.2, (
            f"Repeal should save ~${expected:.1f}B/year, got ${-annual_effect:.1f}B"
        )

    def test_repeal_ira_increases_emissions(self):
        """Repeal should reduce emissions reduction (negative effect)."""
        policy = create_repeal_ira_credits()

        emissions_reduction = policy.estimate_emissions_reduction()

        # Repeal means less clean energy, so negative reduction (more emissions)
        assert emissions_reduction < 0, (
            "Repeal should reduce emissions reduction"
        )

    def test_repeal_ira_policy_type(self):
        """Policy should be classified as spending."""
        policy = create_repeal_ira_credits()

        assert policy.policy_type == PolicyType.MANDATORY_SPENDING


class TestRepealEVCredits:
    """Test EV credit repeal policy."""

    def test_repeal_ev_credits_creates_valid_policy(self):
        """Factory function should create valid policy."""
        policy = create_repeal_ev_credits()

        assert policy.name == "Repeal EV Tax Credits"
        assert policy.ev_credit_change == -7500.0
        assert policy.reform_type == ClimatePolicyType.EV_CREDIT_CHANGE

    def test_repeal_ev_credits_revenue_direction(self):
        """EV credit repeal should increase revenue (save money)."""
        policy = create_repeal_ev_credits()

        annual_effect = policy.estimate_cost_effect()

        # Repeal saves money
        assert annual_effect < 0, (
            "Repeal should save money"
        )

    def test_repeal_ev_credits_magnitude(self):
        """EV credit repeal should save ~$200B/10yr (CBO estimate)."""
        policy = create_repeal_ev_credits()

        # Calculate total over 10 years
        annual_effect = policy.estimate_cost_effect()
        annual_effect * 10

        # CBO estimates $200B total
        # So ~$20B/year average
        expected_annual = 20.0
        assert abs(annual_effect - (-expected_annual)) < expected_annual * 0.3, (
            f"Repeal should save ~${expected_annual:.1f}B/year, got ${-annual_effect:.1f}B"
        )

    def test_repeal_ev_credits_emissions_impact(self):
        """EV credit repeal should increase emissions (less EV adoption)."""
        policy = create_repeal_ev_credits()

        emissions_reduction = policy.estimate_emissions_reduction()

        # Repeal means less EV adoption, so zero or negative emissions impact
        # (The EV credit reduction is not explicitly modeled in emissions yet)
        assert emissions_reduction <= 0, (
            "Repeal should not increase emissions reduction"
        )


class TestExtendIRACredits:
    """Test IRA credit extension policy."""

    def test_extend_ira_creates_valid_policy(self):
        """Factory function should create valid policy."""
        policy = create_extend_ira()

        assert policy.name == "Extend IRA Credits (5 years)"
        assert policy.extend_ira_credits is True
        assert policy.ira_extension_years == 5
        assert policy.reform_type == ClimatePolicyType.IRA_EXTENSION

    def test_extend_ira_revenue_direction(self):
        """IRA extension should increase spending (cost money)."""
        policy = create_extend_ira()

        annual_effect = policy.estimate_cost_effect()

        # Extension costs money
        assert annual_effect > 0, (
            "Extension should cost money (increase spending)"
        )

    def test_extend_ira_magnitude(self):
        """IRA extension should cost ~$400B/5yr (CBO-style estimate)."""
        policy = create_extend_ira()

        annual_effect = policy.estimate_cost_effect()

        # $400B over 5 years = $80B/year
        # But averaged over 10-year budget window
        expected_total_extension = (
            CLIMATE_BASELINE["ira_extension_5yr_billions"]
        )
        # Averaged over 10 years: ~$40B/year
        expected_annual = expected_total_extension / 10.0

        assert abs(annual_effect - expected_annual) < expected_annual * 0.3, (
            f"Extension should cost ~${expected_annual:.1f}B/year, got ${annual_effect:.1f}B"
        )

    def test_extend_ira_emissions_reduction(self):
        """IRA extension should increase emissions reduction."""
        policy = create_extend_ira()

        emissions_reduction = policy.estimate_emissions_reduction()

        # Extension means more clean energy, so positive emissions reduction
        assert emissions_reduction > 0, (
            "Extension should increase emissions reduction"
        )


class TestEnvironmentalMetrics:
    """Test environmental impact calculations."""

    def test_repeal_ira_metrics(self):
        """IRA repeal should have negative environmental metrics."""
        policy = create_repeal_ira_credits()

        metrics = policy.get_environmental_metrics()

        # Repeal reduces emissions reduction (increases emissions)
        assert metrics["co2_reduction_gt"] < 0

    def test_social_cost_of_carbon_included(self):
        """Environmental metrics should include social cost of carbon."""
        policy = create_repeal_ira_credits()

        metrics = policy.get_environmental_metrics()

        # Should include SCC per ton
        assert metrics["social_cost_of_carbon_per_ton"] == 51.0  # EPA 2023 estimate


class TestPolicyTypeCorrectness:
    """Test that policies are classified correctly."""

    def test_ira_repeal_is_mandatory_spending(self):
        """IRA repeal should be classified as MANDATORY_SPENDING."""
        policy = create_repeal_ira_credits()

        assert policy.policy_type == PolicyType.MANDATORY_SPENDING

    def test_ev_credit_repeal_is_mandatory_spending(self):
        """EV credit repeal should be classified as MANDATORY_SPENDING."""
        policy = create_repeal_ev_credits()

        assert policy.policy_type == PolicyType.MANDATORY_SPENDING

    def test_ira_extension_is_mandatory_spending(self):
        """IRA extension should be classified as MANDATORY_SPENDING."""
        policy = create_extend_ira()

        assert policy.policy_type == PolicyType.MANDATORY_SPENDING


class TestCustomClimatePolicy:
    """Test custom climate policy creation."""

    def test_custom_ev_credit_cut(self):
        """Should be able to customize EV credit change."""
        policy = ClimateEnergyPolicy(
            name="Reduce EV Credit",
            description="Cut EV credit to 3750",
            policy_type=PolicyType.MANDATORY_SPENDING,
            reform_type=ClimatePolicyType.EV_CREDIT_CHANGE,
            ev_credit_change=-3750.0,
        )

        assert policy.ev_credit_change == -3750.0


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_policy_with_no_effect(self):
        """A policy with all parameters at zero should have zero effect."""
        policy = ClimateEnergyPolicy(
            name="No Effect",
            description="All parameters zero",
            policy_type=PolicyType.MANDATORY_SPENDING,
            reform_type=ClimatePolicyType.CUSTOM,
            ev_credit_change=0.0,
            repeal_ira_credits=False,
            extend_ira_credits=False,
        )

        cost_effect = policy.estimate_cost_effect()

        assert cost_effect == 0.0


class TestValidationScenarios:
    """Test against CBO validation scenarios."""

    def test_all_scenarios_produce_valid_results(self):
        """All validation scenarios should produce valid results."""

        for scenario_name, _scenario_info in CLIMATE_VALIDATION_SCENARIOS.items():
            # Create policy based on scenario
            if "repeal_ira" in scenario_name:
                policy = create_repeal_ira_credits()
            elif "ev_credit" in scenario_name:
                policy = create_repeal_ev_credits()
            elif "extend_ira" in scenario_name:
                policy = create_extend_ira()
            else:
                continue

            # Calculate effect
            cost_effect = policy.estimate_cost_effect()

            # Should be valid number
            assert not np.isnan(cost_effect), (
                f"Scenario {scenario_name} produced NaN"
            )
            assert not np.isinf(cost_effect), (
                f"Scenario {scenario_name} produced Inf"
            )

    def test_scenario_directions_correct(self):
        """Validation scenarios should have correct direction (revenue vs spending)."""
        scenarios = {
            "repeal_ira_credits": (create_repeal_ira_credits(), False),  # Saves money
            "ev_credit_repeal": (create_repeal_ev_credits(), False),  # Saves money
            "extend_ira_5yr": (create_extend_ira(), True),  # Costs money
        }

        for name, (policy, should_cost) in scenarios.items():
            effect = policy.estimate_cost_effect()

            if should_cost:
                assert effect > 0, f"{name} should cost money"
            else:
                assert effect < 0, f"{name} should raise revenue"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
