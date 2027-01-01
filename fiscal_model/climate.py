"""
Climate & Energy Policy Revenue Module

Models the budget effects of changes to the clean-energy tax credits of the Inflation
Reduction Act (IRA) of 2022: ending or extending all of them, and ending the credit for
electric vehicles. The amounts are typed in. The carbon tax has a module of its own,
``carbon_tax.py``.

Key estimates:
- IRA clean energy credits total: $783B over ten years, typed in. No CBO or JCT
  document prints it. Tax Foundation's May 2025 estimate of full repeal is $851B
  over 2025-2034.
- EV credit repeal: saves ~$200B/10yr
- IRA extension beyond 2032: costs ~$400B additional

References:
- EPA (2023): Social Cost of Carbon — $51/ton (Biden administration)
"""

from dataclasses import dataclass
from enum import Enum

from .policies import Policy, PolicyType


class ClimatePolicyType(Enum):
    IRA_REPEAL = "ira_repeal"
    IRA_EXTENSION = "ira_extension"
    EV_CREDIT_CHANGE = "ev_credit_change"
    CLEAN_ENERGY_STANDARD = "clean_energy_standard"
    CUSTOM = "custom"


# Baseline data calibrated to CBO/JCT and EPA estimates
CLIMATE_BASELINE = {
    # IRA clean energy credits. Typed in; no document prints the total
    # (`repeal_ira_credits` in validation/benchmark_sources.py records the search).
    "ira_total_10yr_billions": 783.0,       # Total IRA clean energy credits over 10 years
    "ira_ev_credits_10yr_billions": 200.0,  # EV tax credits (30D, 45W)
    "ira_renewable_10yr_billions": 250.0,   # Renewable energy PTC/ITC (45, 48)
    "ira_manufacturing_10yr_billions": 100.0,  # Clean manufacturing credits (45X, 48C)
    "ira_other_10yr_billions": 233.0,       # Other credits (45Q, 45V, 45Z, etc.)
    "ira_annual_avg_billions": 78.3,        # Average annual IRA credit cost

    # IRA extension beyond 2032
    "ira_extension_5yr_billions": 400.0,    # Cost of 5-year extension beyond 2032

    # U.S. emissions baseline
    "us_co2_emissions_gt_per_year": 5.0,    # U.S. CO2 emissions (gigatons/year)
    "us_co2_emissions_tons_per_year": 5.0e9,  # Same in metric tons

    # Social cost of carbon (EPA 2023, Biden administration)
    "social_cost_of_carbon_per_ton": 51.0,  # $/ton CO2

    # EV credits
    "ev_credit_per_vehicle": 7500.0,        # Current per-vehicle credit ($7,500)
    "ev_sales_millions_per_year": 1.5,      # Current annual EV sales (millions)
    "ev_sales_growth_rate": 0.15,           # 15% annual growth in EV adoption

    # Clean energy standard
    "electricity_sector_emissions_gt": 1.6,   # Electricity sector CO2 (GT/year)
    "ces_compliance_cost_per_ton": 30.0,      # Avg compliance cost under CES
}


@dataclass
class ClimateEnergyPolicy(Policy):
    """
    Climate and energy policy.

    Models fiscal effects from clean energy credits and EV subsidies. Includes
    environmental metrics (emissions reduction, social cost of carbon).
    """
    reform_type: ClimatePolicyType = ClimatePolicyType.CUSTOM

    # EV credit change
    ev_credit_change: float = 0.0            # Change in per-vehicle credit (current $7,500)

    # IRA credit controls
    repeal_ira_credits: bool = False          # Repeal all IRA clean energy credits
    extend_ira_credits: bool = False          # Extend IRA credits beyond 2032
    ira_extension_years: int = 5             # How many years to extend

    # Environmental output toggle
    include_emissions_impact: bool = True    # Include CO2/environmental metrics

    def __post_init__(self):
        # Set policy_type based on reform_type before calling super
        if self.reform_type == ClimatePolicyType.CLEAN_ENERGY_STANDARD:
            self.policy_type = PolicyType.EXCISE_TAX
        else:
            self.policy_type = PolicyType.MANDATORY_SPENDING
        super().__post_init__()

    def estimate_cost_effect(self, baseline_cost: float = 0.0) -> float:
        """
        Estimate annual budgetary impact.

        Returns:
            Billions per year. Negative = increases revenue / reduces deficit.
            Positive = increases spending / increases deficit.
        """
        total = 0.0

        # IRA repeal saves money (positive = deficit reduction in spending terms)
        if self.repeal_ira_credits:
            total -= CLIMATE_BASELINE["ira_annual_avg_billions"]

        # IRA extension costs money (only during extension years, not full window)
        if self.extend_ira_credits:
            # Extension cost is spread over extension years, then averaged over budget window
            annual_extension_cost = (
                CLIMATE_BASELINE["ira_extension_5yr_billions"]
                / max(1, self.duration_years)
            )
            total += annual_extension_cost

        # EV credit change (reduction saves, increase costs)
        if self.ev_credit_change != 0:
            total += self._estimate_ev_credit_impact()

        return total

    def _estimate_ev_credit_impact(self) -> float:
        """
        Estimate annual budgetary impact of EV credit changes.

        Returns:
            Billions per year. Positive = costs money. Negative = saves money.
        """
        base = CLIMATE_BASELINE
        current_credit = base["ev_credit_per_vehicle"]
        new_credit = current_credit + self.ev_credit_change

        if new_credit < 0:
            new_credit = 0.0

        # Average EV sales over budget window (growing market)
        avg_sales = base["ev_sales_millions_per_year"]
        growth = base["ev_sales_growth_rate"]
        total_sales = 0.0
        for yr in range(self.duration_years):
            total_sales += avg_sales * (1 + growth) ** yr
        avg_annual_sales = total_sales / self.duration_years

        # Change in credit cost
        credit_change_per_vehicle = new_credit - current_credit
        annual_cost_change = credit_change_per_vehicle * avg_annual_sales * 1e6 / 1e9

        return annual_cost_change

    def estimate_emissions_reduction(self) -> float:
        """
        Estimate total CO2 emissions reduction over the budget window.

        Returns:
            Gigatons of CO2 reduced over the full budget window.
        """
        if not self.include_emissions_impact:
            return 0.0

        total_reduction_gt = 0.0

        # IRA repeal increases emissions (less clean energy investment)
        if self.repeal_ira_credits:
            # IRA estimated to reduce emissions by ~1 GT over 10 years
            total_reduction_gt -= 1.0

        # IRA extension further reduces emissions
        if self.extend_ira_credits:
            # Proportional to extension length relative to original 10-year window
            total_reduction_gt += 1.0 * (self.ira_extension_years / 10.0)

        return total_reduction_gt

    def get_environmental_metrics(self) -> dict:
        """
        Get environmental impact metrics.

        Returns:
            Dict with CO2 reduction and social benefit.
        """
        base = CLIMATE_BASELINE

        co2_reduction_gt = self.estimate_emissions_reduction()
        co2_reduction_tons = co2_reduction_gt * 1e9

        # Social benefit of emissions reduction
        social_benefit_billions = (
            co2_reduction_tons * base["social_cost_of_carbon_per_ton"] / 1e9
        )

        return {
            "co2_reduction_gt": round(co2_reduction_gt, 2),
            "co2_reduction_pct": round(
                co2_reduction_gt / (base["us_co2_emissions_gt_per_year"] * self.duration_years) * 100,
                1,
            ) if co2_reduction_gt != 0 else 0.0,
            "social_benefit_billions": round(social_benefit_billions, 1),
            "social_cost_of_carbon_per_ton": base["social_cost_of_carbon_per_ton"],
        }


# Factory functions

def create_repeal_ira_credits() -> ClimateEnergyPolicy:
    """Full repeal of IRA clean energy credits (saves ~$783B/10yr)."""
    return ClimateEnergyPolicy(
        name="Repeal IRA Clean Energy Credits",
        description=(
            "Repeal all IRA clean energy tax credits including EV, renewable, "
            "and manufacturing credits. Estimated: +\\$783B/10yr savings."
        ),
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.IRA_REPEAL,
        repeal_ira_credits=True,
    )


def create_repeal_ev_credits() -> ClimateEnergyPolicy:
    """Repeal EV tax credits only (saves ~$200B/10yr)."""
    return ClimateEnergyPolicy(
        name="Repeal EV Tax Credits",
        description=(
            "Repeal EV purchase credits (Section 30D, 45W) while keeping other "
            "IRA clean energy provisions. Estimated: +\\$200B/10yr savings."
        ),
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.EV_CREDIT_CHANGE,
        ev_credit_change=-7500.0,  # Eliminate the full $7,500 credit
    )


def create_extend_ira() -> ClimateEnergyPolicy:
    """Extend IRA clean energy credits 5 years beyond 2032 (costs ~$400B)."""
    return ClimateEnergyPolicy(
        name="Extend IRA Credits (5 years)",
        description=(
            "Extend all IRA clean energy tax credits 5 years beyond their 2032 "
            "expiration. Estimated: +\\$400B/5yr additional cost."
        ),
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.IRA_EXTENSION,
        extend_ira_credits=True,
        ira_extension_years=5,
    )


# Validation scenarios
CLIMATE_VALIDATION_SCENARIOS = {
    "repeal_ira_credits": {
        "description": "Full repeal of IRA clean energy credits",
        "expected_10yr": 783.0,
        "source": "the typed-in total above; unpublished",
    },
    "ev_credit_repeal": {
        "description": "Repeal EV credits only",
        "expected_10yr": 200.0,
        "source": "CBO (2024)",
    },
    "extend_ira_5yr": {
        "description": "Extend IRA credits 5 years beyond 2032",
        "expected_10yr": -400.0,
        "source": "CBO-style estimate",
    },
}
