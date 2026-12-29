"""
The macro adapter behind the view with economic feedback.

It runs :func:`fiscal_model.economic_feedback.work_through`, a chain of responses that the
Congressional Budget Office has published, on the paths of a scenario.
"""

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from fiscal_model.economic_feedback import (
    Economy,
    Proposal,
    economy_of,
    published,
    work_through,
)

from .macro_adapter_core import MacroModelAdapter, MacroResult, MacroScenario

if TYPE_CHECKING:
    from fiscal_model.baseline import BaselineProjection


class PublishedResponsesAdapter(MacroModelAdapter):
    """Demand, work, interest rates, capital and the budget, from CBO's published responses."""

    @property
    def name(self) -> str:
        return "CBO's published responses"

    @property
    def description(self) -> str:
        return "Works through the responses that CBO has published, step by step"

    def run(self, scenario: MacroScenario) -> MacroResult:
        """Run the five steps.

        :func:`fiscal_model.dynamic_view.build_macro_scenario` gives a scenario its
        ``proposal`` and ``economy``. One that has only receipts and outlays is taken as a
        broad change of taxes and as purchases, with nobody working more or less, on today's
        projection.
        """
        economy = scenario.economy or _economy_now(scenario)
        proposal = scenario.proposal or _bare_proposal(scenario)
        answer = work_through(economy, proposal)
        channel = answer.revenue_from_own_channel
        return MacroResult(
            scenario_name=scenario.name,
            model_name=self.name,
            years=np.arange(scenario.start_year, scenario.start_year + len(answer.output)),
            gdp_level_pct=answer.output,
            gdp_growth_ppts=np.diff(answer.output, prepend=0.0),
            employment_change_millions=answer.jobs,
            unemployment_rate_ppts=answer.unemployment,
            short_rate_ppts=answer.funds_rate,
            long_rate_ppts=answer.long_rate,
            revenue_feedback_billions=answer.revenue,
            interest_cost_billions=answer.interest_on_added_debt,
            interest_on_existing_debt_billions=answer.interest_on_existing_debt,
            investment_pct=answer.investment,
            capital_stock_pct=answer.capital,
            hours_pct=answer.hours,
            gdp_from_demand_pct=answer.output_from_demand,
            gdp_from_work_pct=answer.output_from_work,
            gdp_from_capital_pct=answer.output_from_capital,
            supply_revenue_feedback_billions=channel if np.any(channel) else None,
            response=scenario.response,
        )

    def get_baseline(self) -> pd.DataFrame:
        """CBO's projection for the ten years from 2026."""
        projection = _projection(2026)
        economy = economy_of(projection)
        return pd.DataFrame(
            {
                "Year": projection.years,
                "GDP ($T)": economy.gdp / 1000.0,
                "Debt ($T)": economy.debt / 1000.0,
                "Labor force (M)": economy.labor_force,
                "Employment (M)": economy.employment,
            }
        )


def _projection(first_year: int) -> "BaselineProjection":
    from fiscal_model.scoring_engine import FiscalPolicyScorer

    return FiscalPolicyScorer(start_year=first_year).baseline


def _economy_now(scenario: MacroScenario) -> Economy:
    economy = economy_of(_projection(scenario.start_year))
    years = scenario.horizon_years
    if years > len(economy.gdp):
        raise ValueError(f"the projection has {len(economy.gdp)} years, the scenario {years}")
    return economy._replace(
        gdp=economy.gdp[:years],
        debt=economy.debt[:years],
        labor_force=economy.labor_force[:years],
        employment=economy.employment[:years],
    )


def _bare_proposal(scenario: MacroScenario) -> Proposal:
    outlays = np.asarray(scenario.outlays_change, dtype=float)
    receipts = np.asarray(scenario.receipts_change, dtype=float)
    channel = scenario.supply_gdp_fraction
    return Proposal(
        deficit=outlays - receipts,
        demand=published("spent_purchases") * outlays - published("spent_broad") * receipts,
        hours=np.zeros(len(outlays)),
        output=np.zeros(len(outlays)) if channel is None else 100.0 * np.asarray(channel, dtype=float),
    )


__all__ = ["PublishedResponsesAdapter"]
