"""
Core macro adapter types shared across macroeconomic model backends.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Optional

import numpy as np
import pandas as pd

from fiscal_model.economic_feedback import Economy, Proposal

if TYPE_CHECKING:
    from fiscal_model.household_response import Response


class FiscalClosureType(Enum):
    """
    Fiscal closure assumptions for long-run sustainability.

    These determine how debt is stabilized in the long run.
    """

    LUMP_SUM_TAXES = "lump_sum"           # Adjust lump-sum taxes
    INCOME_TAX_RATE = "income_tax"        # Adjust income tax rate
    SPENDING_CUTS = "spending_cuts"       # Cut spending proportionally
    DEBT_ACCUMULATION = "debt_accumulate"  # Let debt grow (no closure)
    SURPLUS_RATIO = "surplus_ratio"       # Target deficit/surplus ratio


class MonetaryPolicyRule(Enum):
    """Monetary policy reaction function."""

    TAYLOR_RULE = "taylor"       # Standard Taylor rule
    ZERO_LOWER_BOUND = "zlb"     # At effective lower bound
    INTEREST_RATE_PEG = "peg"    # Fixed interest rate path
    OPTIMAL_CONTROL = "optimal"  # Fed optimal policy


@dataclass
class MacroScenario:
    """
    Defines a macroeconomic scenario for fiscal policy analysis.

    Contains paths for receipts, outlays, and closure assumptions.
    """

    name: str
    description: str

    # Simulation period
    start_year: int = 2025
    horizon_years: int = 10

    # Fiscal paths (billions, by year relative to baseline)
    # Positive = higher than baseline
    receipts_change: np.ndarray | None = None  # Federal revenue change
    outlays_change: np.ndarray | None = None   # Federal spending change

    # Closure assumptions
    fiscal_closure: FiscalClosureType = FiscalClosureType.LUMP_SUM_TAXES
    closure_start_year: int = 2035  # When closure kicks in

    # Monetary policy
    monetary_rule: MonetaryPolicyRule = MonetaryPolicyRule.TAYLOR_RULE
    fed_accommodates: bool = False  # If True, Fed doesn't offset fiscal

    # Debt dynamics
    initial_debt_gdp: float = 1.0  # Starting debt-to-GDP ratio
    target_debt_gdp: float | None = None  # Long-run target

    # Supply side (lane SUPPLY, planning/lanes/SUPPLY_corporate_capital_channel.md).
    # Output change from the capital stock, as a fraction of GDP by year, and
    # the vintage's own nominal GDP path in $B to price it. ``None`` for every
    # policy the channel does not cover, which leaves an adapter demand-only.
    supply_gdp_fraction: np.ndarray | None = None
    baseline_nominal_gdp: np.ndarray | None = None

    # What ``PublishedResponsesAdapter`` reads (planning/lanes/REVIEW_economic_feedback.md):
    # the spending and the work behind the paths above, and the projection they run on.
    proposal: Proposal | None = None
    economy: Economy | None = None
    response: Optional["Response"] = None

    def __post_init__(self):
        if self.receipts_change is None:
            self.receipts_change = np.zeros(self.horizon_years)
        if self.outlays_change is None:
            self.outlays_change = np.zeros(self.horizon_years)


@dataclass
class MacroResult:
    """
    Results from a macroeconomic model simulation.

    Contains output paths and key summary statistics.
    """

    scenario_name: str
    model_name: str

    # Years
    years: np.ndarray

    # GDP effects (percent change from baseline)
    gdp_level_pct: np.ndarray   # Cumulative GDP level change
    gdp_growth_ppts: np.ndarray  # Change in growth rate (ppts)

    # Employment effects
    employment_change_millions: np.ndarray
    unemployment_rate_ppts: np.ndarray

    # Interest rates (percentage points from baseline)
    short_rate_ppts: np.ndarray  # Federal funds rate
    long_rate_ppts: np.ndarray   # 10-year Treasury

    # Fiscal feedback
    revenue_feedback_billions: np.ndarray  # Additional revenue from GDP
    interest_cost_billions: np.ndarray     # Interest on the added debt

    # Investment and capital
    investment_pct: np.ndarray | None = None
    capital_stock_pct: np.ndarray | None = None

    # The part of ``revenue_feedback_billions`` that comes from the supply
    # channel (lane SUPPLY), by year. ``None`` when the run had none.
    supply_revenue_feedback_billions: np.ndarray | None = None

    # What a change in interest rates costs on the debt that is there anyway. ``None`` from a
    # model that does not work it out.
    interest_on_existing_debt_billions: np.ndarray | None = None

    # Hours worked, and the parts of ``gdp_level_pct``, where the model has them.
    hours_pct: np.ndarray | None = None
    gdp_from_demand_pct: np.ndarray | None = None
    gdp_from_work_pct: np.ndarray | None = None
    gdp_from_capital_pct: np.ndarray | None = None

    # What the scenario assumed about spending and work. ``None`` when it named neither.
    response: Optional["Response"] = None

    @property
    def cumulative_gdp_effect(self) -> float:
        """Total GDP effect over horizon (percent-years)."""
        return float(np.sum(self.gdp_level_pct))

    @property
    def cumulative_revenue_feedback(self) -> float:
        """Total revenue feedback over horizon (billions)."""
        return float(np.sum(self.revenue_feedback_billions))

    @property
    def cumulative_interest_on_existing_debt(self) -> float:
        """Total cost of changed interest rates on the debt that is there anyway (billions)."""
        cost = self.interest_on_existing_debt_billions
        return 0.0 if cost is None else float(np.sum(cost))

    @property
    def net_budget_effect(self) -> float:
        """Net effect including revenue feedback and both kinds of interest."""
        interest = float(np.sum(self.interest_cost_billions))
        return (
            self.cumulative_revenue_feedback - self.cumulative_interest_on_existing_debt - interest
        )

    def to_dataframe(self) -> pd.DataFrame:
        """Convert results to DataFrame."""
        table = pd.DataFrame({
            "Year": self.years,
            "GDP Level (%)": self.gdp_level_pct,
            "GDP Growth (ppts)": self.gdp_growth_ppts,
            "Employment (M)": self.employment_change_millions,
            "Unemployment (ppts)": self.unemployment_rate_ppts,
            "Short Rate (ppts)": self.short_rate_ppts,
            "Long Rate (ppts)": self.long_rate_ppts,
            "Revenue Feedback ($B)": self.revenue_feedback_billions,
        })
        if self.interest_on_existing_debt_billions is not None:
            table["Interest on Existing Debt ($B)"] = self.interest_on_existing_debt_billions
        table["Interest on Added Debt ($B)"] = self.interest_cost_billions
        return table


class MacroModelAdapter(ABC):
    """
    Abstract interface for macroeconomic model adapters.

    Implementations connect to specific models (FRB/US, USMM, etc.)
    and translate fiscal scenarios into model inputs/outputs.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Model name (e.g., 'FRB/US', 'USMM')."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief description of the model methodology."""

    @abstractmethod
    def run(self, scenario: MacroScenario) -> MacroResult:
        """
        Run a macroeconomic simulation.

        Args:
            scenario: MacroScenario with fiscal paths and assumptions

        Returns:
            MacroResult with output paths
        """

    @abstractmethod
    def get_baseline(self) -> pd.DataFrame:
        """
        Get the baseline economic projection.

        Returns:
            DataFrame with baseline GDP, employment, rates, etc.
        """


__all__ = [
    "FiscalClosureType",
    "MacroModelAdapter",
    "MacroResult",
    "MacroScenario",
    "MonetaryPolicyRule",
]
