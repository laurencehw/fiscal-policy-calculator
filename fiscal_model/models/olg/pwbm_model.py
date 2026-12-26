"""
PWBMModel: the generational model behind the interface that the macro models share.

An experiment in the style of the Penn Wharton Budget Model, and not a copy of it. It turns a
scenario of yearly receipts and outlays into a change in the tax on capital income or in
Social Security benefits, runs ``OLGModel`` and reports the result as a ``MacroResult``. No
page shows it. To study a tax or a benefit, call ``OLGModel.analyze_policy`` with the rate
itself, which skips the rough translation.

Usage
-----
    from fiscal_model.models.olg import PWBMModel
    from fiscal_model.models import MacroScenario
    import numpy as np

    scenario = MacroScenario(
        name="Higher corporate tax",
        description="About $135 billion more in receipts a year",
        receipts_change=np.array([135.0] * 10),
    )
    result = PWBMModel().run(scenario)
    print(f"GDP in the long run: {result.olg_result.long_run_gdp_pct_change:+.2f}%")
    print(f"GDP over ten years:  {result.cumulative_gdp_effect:+.2f}%-years")
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..macro_adapter import (
    MacroModelAdapter,
    MacroResult,
    MacroScenario,
)
from .model import CONFIDENCE_LABEL, OLGModel, OLGPolicyResult
from .parameters import OLGParameters
from .solver import SteadyState

#: Revenue from each dollar of GDP. Assumption, at Trabandt and Uhlig's average U.S. tax on
#: labor income for 1995 to 2007 (NBER working paper 15343).
_REVENUE_PER_DOLLAR_OF_GDP = 0.28

#: Receipts that one point on the capital tax is taken to raise, as a share of GDP, and the
#: smallest change in receipts that moves the rate at all. In the model a point raises
#: about 0.27% of GDP before anything responds.
_RECEIPTS_PER_POINT = 0.003
_SMALLEST_RECEIPTS = 0.003

#: Benefits as a share of GDP, and the smallest change in outlays that moves them.
_BENEFITS_SHARE = 0.05
_SMALLEST_OUTLAYS = 0.001


def _pad_to_horizon(values: np.ndarray, horizon: int) -> np.ndarray:
    """Return a fixed-horizon array by trimming or extending the final value."""
    array = np.asarray(values, dtype=float)
    if len(array) == horizon:
        return array
    if len(array) == 0:
        return np.zeros(horizon, dtype=float)
    if len(array) > horizon:
        return array[:horizon]
    return np.concatenate([array, np.full(horizon - len(array), array[-1])])


@dataclass
class OLGMacroResult(MacroResult):
    """
    A ``MacroResult`` with the full result of the generational model beside it.

      olg_result        starting point, long run, path and accounts
      confidence_label  goes with every result of this model
      olg_overrides     the rates that the scenario was turned into
    """
    olg_result: OLGPolicyResult | None = None
    confidence_label: str = CONFIDENCE_LABEL
    olg_overrides: dict | None = None


class PWBMModel(MacroModelAdapter):
    """
    The generational model as a ``MacroModelAdapter``.

    The translation from a scenario to the model's rates is rough:

      * Receipts that change by more than 0.3% of GDP a year on average move the tax on
        capital income, one point for each 0.3% of GDP, within 5% to 60%.
      * Outlays that change by more than 0.1% of GDP a year on average move the Social
        Security benefit, within 0% to 80% of the average wage.
      * Anything smaller changes nothing.

    Parameters
    ----------
    params : OLGParameters | None
        Inputs of the generational model.
    baseline_gdp_billions : float
        GDP in dollars, to turn shares of GDP into dollars and back.
    """

    CONFIDENCE_LABEL = CONFIDENCE_LABEL

    def __init__(
        self,
        params: OLGParameters | None = None,
        baseline_gdp_billions: float = 30_000.0,
    ):
        self._params = params or OLGParameters()
        self._baseline_gdp = baseline_gdp_billions
        self._model = OLGModel(self._params)

    @property
    def name(self) -> str:
        return "PWBM-OLG"

    @property
    def description(self) -> str:
        return (
            f"Overlapping-generations model with {self._params.n_cohorts} age groups, in the "
            f"style of the Penn Wharton Budget Model. {self.CONFIDENCE_LABEL}."
        )

    # ------------------------------------------------------------------
    # MacroModelAdapter interface
    # ------------------------------------------------------------------

    def run(self, scenario: MacroScenario) -> OLGMacroResult:
        """
        Turn the scenario into rates, run the model and report the years of the scenario.

        The full result of the model is attached as ``olg_result``.
        """
        n = scenario.horizon_years
        overrides = self._scenario_to_olg_overrides(scenario)
        olg_result = self.analyze_policy_olg(
            reform_overrides=overrides,
            policy_name=scenario.name,
            start_year=scenario.start_year,
        )

        if overrides:
            gdp_pct = _pad_to_horizon(olg_result.gdp_transition_pct_change(), n)
            rate_ppts = _pad_to_horizon(
                (olg_result.transition.r_path - olg_result.baseline.r) * 100.0, n
            )
        else:
            gdp_pct, rate_ppts = np.zeros(n), np.zeros(n)

        return OLGMacroResult(
            scenario_name=scenario.name,
            model_name=self.name,
            years=np.arange(scenario.start_year, scenario.start_year + n),
            gdp_level_pct=gdp_pct,
            gdp_growth_ppts=np.diff(gdp_pct, prepend=0.0),
            # Half a point of jobs, on 160 million, and half a point off the unemployment
            # rate for each point of GDP.
            employment_change_millions=gdp_pct / 100.0 * 0.5 * 160.0,
            unemployment_rate_ppts=-0.5 * gdp_pct,
            short_rate_ppts=rate_ppts,
            # Long rates are taken to move four fifths as much.
            long_rate_ppts=0.8 * rate_ppts,
            revenue_feedback_billions=(
                gdp_pct / 100.0 * self._baseline_gdp * _REVENUE_PER_DOLLAR_OF_GDP
            ),
            # The model's tax on wages keeps debt on its starting path, so no reform adds
            # to what has to be paid interest on.
            interest_cost_billions=np.zeros(n),
            olg_result=olg_result,
            confidence_label=self.CONFIDENCE_LABEL,
            olg_overrides=dict(overrides),
        )

    def get_baseline(self) -> pd.DataFrame:
        """The starting point as ten equal years, for the interface. The model has no forecast."""
        r_pct = self._model.get_baseline().r * 100.0
        gdp_trillions = self._baseline_gdp / 1000.0
        return pd.DataFrame({
            "Year": np.arange(2025, 2035),
            "GDP ($T)": np.full(10, gdp_trillions),
            "Real GDP ($T)": np.full(10, gdp_trillions),
            "Unemployment (%)": np.full(10, 4.2),
            "Fed Funds (%)": np.full(10, r_pct),
            "10Y Rate (%)": np.full(10, r_pct + 0.5),
            "Core PCE (%)": np.full(10, 2.5),
        })

    # ------------------------------------------------------------------
    # The generational model itself
    # ------------------------------------------------------------------

    def analyze_policy_olg(
        self,
        reform_overrides: dict | None = None,
        policy_name: str = "Reform",
        start_year: int = 2026,
    ) -> OLGPolicyResult:
        """Run the model on rates rather than on a scenario. See ``OLGModel.analyze_policy``."""
        return self._model.analyze_policy(
            reform_overrides, policy_name=policy_name, start_year=start_year
        )

    def get_olg_baseline(self) -> SteadyState:
        """The model's starting point."""
        return self._model.get_baseline()

    # ------------------------------------------------------------------
    # From a scenario to rates
    # ------------------------------------------------------------------

    def _scenario_to_olg_overrides(self, scenario: MacroScenario) -> dict:
        """The rates that stand in for a scenario. The class docstring has the rules."""
        p = self._params
        overrides: dict = {}

        receipts = float(np.mean(scenario.receipts_change)) / self._baseline_gdp
        if abs(receipts) > _SMALLEST_RECEIPTS:
            points = receipts / _RECEIPTS_PER_POINT
            overrides["tau_k"] = float(np.clip(p.capital_tax_rate + 0.01 * points, 0.05, 0.60))

        outlays = float(np.mean(scenario.outlays_change)) / self._baseline_gdp
        if abs(outlays) > _SMALLEST_OUTLAYS:
            larger = outlays / _BENEFITS_SHARE * p.ss_replacement_rate
            overrides["ss_replacement_rate"] = float(
                np.clip(p.ss_replacement_rate + larger, 0.0, 0.80)
            )

        return overrides
