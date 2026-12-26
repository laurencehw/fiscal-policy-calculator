"""
The generational model in one object: where it starts, a reform, the path and who pays.

Usage
-----
    from fiscal_model.models.olg import OLGModel

    model = OLGModel()
    start = model.get_baseline()

    # The tax on capital income goes from 30% to 35%.
    result = model.analyze_policy({"tau_k": 0.35}, policy_name="Capital tax at 35%")
    print(result.summary())
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .generational_accounting import GenerationalAccounts, generational_accounts
from .parameters import OLGParameters
from .solver import OLGSolver, SteadyState, TransitionPath

#: Goes with every result of this model.
CONFIDENCE_LABEL = "Model estimate with wide uncertainty"


@dataclass
class OLGPolicyResult:
    """Where the economy starts, where a reform leads, the path between them and who pays."""

    baseline: SteadyState
    reform: SteadyState
    transition: TransitionPath
    gen_accounts: GenerationalAccounts
    policy_name: str = "Reform"
    confidence_label: str = CONFIDENCE_LABEL

    # --- The long run -------------------------------------------------------------------

    @property
    def long_run_gdp_pct_change(self) -> float:
        """Change in GDP in the long run, in percent."""
        return (self.reform.Y / self.baseline.Y - 1.0) * 100.0

    @property
    def long_run_capital_pct_change(self) -> float:
        """Change in the capital stock in the long run, in percent."""
        return (self.reform.K / self.baseline.K - 1.0) * 100.0

    @property
    def long_run_wage_pct_change(self) -> float:
        """Change in the wage before tax in the long run, in percent."""
        return (self.reform.w / self.baseline.w - 1.0) * 100.0

    @property
    def long_run_interest_rate_change(self) -> float:
        """Change in the return before tax in the long run, in percentage points."""
        return (self.reform.r - self.baseline.r) * 100.0

    # --- The path -----------------------------------------------------------------------

    def gdp_transition_pct_change(self) -> np.ndarray:
        """Change in GDP in each year of the path, in percent of GDP without the reform."""
        return (self.transition.Y_path / self.baseline.Y - 1.0) * 100.0

    def year_10_gdp_effect(self) -> float:
        """Change in GDP in the tenth year, in percent."""
        path = self.gdp_transition_pct_change()
        return float(path[min(9, len(path) - 1)])

    def year_30_gdp_effect(self) -> float:
        """Change in GDP in the thirtieth year, in percent."""
        path = self.gdp_transition_pct_change()
        return float(path[min(29, len(path) - 1)])

    # --- Reports ------------------------------------------------------------------------

    def summary(self) -> str:
        """The main results in plain text."""
        start, end, accounts = self.baseline, self.reform, self.gen_accounts
        new_worker = accounts.to_pct_lifetime_earnings(accounts.newborn_burden_change)
        everyone = accounts.to_pct_lifetime_earnings(accounts.weighted_burden_change())
        return "\n".join(
            [
                f"Generational model: {self.policy_name}",
                f"[{self.confidence_label}]",
                "",
                "In the long run:",
                f"  GDP             {self.long_run_gdp_pct_change:+.2f}%",
                f"  Capital stock   {self.long_run_capital_pct_change:+.2f}%",
                f"  Wages           {self.long_run_wage_pct_change:+.2f}%",
                f"  Return          {self.long_run_interest_rate_change:+.2f} points",
                f"  Tax on wages    from {100 * start.wage_tax_total:.1f}% to "
                f"{100 * end.wage_tax_total:.1f}%, payroll tax included",
                "",
                "On the way there:",
                f"  GDP in year 10  {self.year_10_gdp_effect():+.2f}%",
                f"  GDP in year 30  {self.year_30_gdp_effect():+.2f}%",
                "",
                "Taxes less benefits over the rest of life, in percent of a new worker's",
                "lifetime earnings:",
                f"  Aged 21 when the reform starts  {new_worker:+.2f}",
                f"  Average over everyone alive     {everyone:+.2f}",
            ]
        )

    def to_transition_dataframe(self) -> pd.DataFrame:
        """The path, one row for each year. Amounts are in the model's own units."""
        path = self.transition
        return pd.DataFrame(
            {
                "Year": path.years,
                "K": path.K_path,
                "L": path.L_path,
                "Y": path.Y_path,
                "r (%)": path.r_path * 100.0,
                "w": path.w_path,
                "tau_l (%)": path.tau_l_path * 100.0,
                "Debt": path.debt_path,
                "GDP_pct_change": self.gdp_transition_pct_change(),
            }
        )


class OLGModel:
    """
    The generational model for one set of inputs.

    The starting point is worked out once and kept. A reform takes well under a second.
    """

    CONFIDENCE_LABEL = CONFIDENCE_LABEL

    def __init__(self, params: OLGParameters | None = None):
        self.params = params or OLGParameters()
        self.solver = OLGSolver(self.params)
        self._baseline: SteadyState | None = None

    def get_baseline(self) -> SteadyState:
        """The economy before any reform."""
        if self._baseline is None:
            self._baseline = self.solver.solve_steady_state()
        return self._baseline

    def analyze_policy(
        self,
        reform_overrides: Mapping[str, float] | None = None,
        policy_name: str = "Reform",
        start_year: int = 2026,
    ) -> OLGPolicyResult:
        """
        What a reform does in the long run, on the way there and to each generation.

        Parameters
        ----------
        reform_overrides : mapping, optional
            New rates as fractions: ``tau_k`` for the tax on capital income, ``tau_ss`` for
            the payroll tax and ``ss_replacement_rate`` for the benefit as a share of the
            average wage. The general tax on wages balances the budget and can't be set.
        policy_name : str
            Shown in the summary.
        start_year : int
            The first year of the reform.

        Raises ``ValueError`` for a rate the model doesn't have, and ``NoLongRunError`` (a
        ``ValueError`` too) when nobody could live with the settings.
        """
        settings = self.params.reformed_settings(reform_overrides)
        start = self.get_baseline()
        end = self.solver.solve_steady_state(settings, debt=start.debt)
        path = self.solver.solve_transition(start, end, settings, start_year=start_year)
        return OLGPolicyResult(
            baseline=start,
            reform=end,
            transition=path,
            gen_accounts=generational_accounts(self.params, start, path),
            policy_name=policy_name,
        )
