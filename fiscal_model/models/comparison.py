"""
Pilot multi-model comparison services for feasibility work.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_laws import (
    MicrosimLaw,
    policy_to_microsim_law,
    scored_by_family,
)
from fiscal_model.feasibility import DEFAULT_MICRODATA_RELATIVE_PATH
from fiscal_model.keep_your_pay import KeepYourPayPolicy
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.top_tail import augment_top_tail
from fiscal_model.models.olg import PWBMModel

from .base import (
    BaseScoringModel,
    CBOStyleModel,
    ModelResult,
    ScorerCache,
    build_scorer_for_start_year,
    policy_start_year,
)
from .capabilities import missing_from_the_data, tpc_support
from .macro_adapter import policy_to_scenario


class UnsupportedModelPolicyError(ValueError):
    """Raised when a policy cannot yet be represented by a pilot comparison model."""


@dataclass
class ComparisonBundle:
    """Serializable multi-model comparison output."""

    policy_name: str
    results: list[ModelResult] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    # Why each entry in ``errors`` did not run: ``"not_representable"`` for an
    # honest capability skip (``UnsupportedModelPolicyError``), ``"error"`` for
    # a backend that tried and failed.  The two mean different things to the
    # pilot assessment: a skip shrinks coverage, a failure is a defect.
    error_kinds: dict[str, str] = field(default_factory=dict)

    @property
    def max_gap(self) -> float | None:
        if len(self.results) < 2:
            return None
        estimates = [float(result.ten_year_cost) for result in self.results]
        return max(estimates) - min(estimates)

    def to_dataframe(self) -> pd.DataFrame:
        rows = []
        for result in self.results:
            lower = None
            upper = None
            if result.uncertainty_range is not None:
                lower, upper = result.uncertainty_range

            rows.append(
                {
                    "Model": result.model_name,
                    "Policy": result.policy_name,
                    "10-Year Cost": float(result.ten_year_cost),
                    "Methodology": (result.metadata or {}).get("methodology", ""),
                    "Has Distributional Output": result.distributional is not None,
                    "Uncertainty Low": lower,
                    "Uncertainty High": upper,
                }
            )

        return pd.DataFrame(rows)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_name": self.policy_name,
            "results": [
                {
                    "model_name": result.model_name,
                    "policy_name": result.policy_name,
                    "ten_year_cost": float(result.ten_year_cost),
                    "annual_effects": [float(value) for value in result.annual_effects],
                    "uncertainty_range": (
                        [float(result.uncertainty_range[0]), float(result.uncertainty_range[1])]
                        if result.uncertainty_range is not None
                        else None
                    ),
                    "has_distributional_output": result.distributional is not None,
                    "metadata": result.metadata or {},
                }
                for result in self.results
            ],
            "errors": dict(self.errors),
            "error_kinds": dict(self.error_kinds),
            "max_gap": self.max_gap,
        }


def _default_microdata_path() -> Path:
    return Path(__file__).resolve().parents[2] / DEFAULT_MICRODATA_RELATIVE_PATH


def _pad_or_trim(values: Any, length: int) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if len(array) == length:
        return array
    if len(array) == 0:
        return np.zeros(length, dtype=float)
    if len(array) > length:
        return array[:length]
    return np.concatenate([array, np.full(length - len(array), array[-1])])


#: What each ``income_rate_change_base`` taxes, in words.
_RATE_CHANGE_INCOME = {
    "ordinary": "ordinary taxable income",
    "taxable": "taxable income, including capital gains and dividends",
    "agi": "adjusted gross income, including capital gains and dividends",
}


def _headline_population_note(policy: Any) -> str:
    """Whom the headline counts, where that is not the file this model reads."""
    if isinstance(policy, KeepYourPayPolicy):
        return (
            "The headline uses that survey only for the two credits, and before the adjustment, "
            "because they also reach people who file no tax return. It works out the deduction "
            "and the rates on the IRS's tables of 2023 tax returns."
        )
    return (
        "The headline uses the survey before that adjustment, because this credit "
        "also reaches people who file no tax return."
    )


def _rate_change_note(reform: dict[str, Any]) -> str:
    """Which income the pilot applies a rate change to, in one sentence."""
    income = _RATE_CHANGE_INCOME[reform.get("income_rate_change_base", "ordinary")]
    threshold = float(reform.get("income_rate_change_threshold", 0.0) or 0.0)
    if threshold <= 0:
        return f"The rate change applies to all {income}."
    comma = "," if "," in income else ""
    return f"The rate change applies to {income}{comma} above ${threshold:,.0f}."


class TPCMicrosimModel(BaseScoringModel):
    """Pilot microsimulation adapter behind the shared model interface.

    It runs the two laws ``policy_to_microsim_law`` names, the same pair the
    policy's "Who pays" table compares, on one year's returns.
    """

    name = "TPC-Microsim Pilot"
    methodology = (
        "Works out one year's income tax for each household in the Census Bureau's survey "
        "under both laws, assumes that nobody changes what they do, and counts that year's "
        "difference for every year of the window."
    )

    def __init__(
        self,
        *,
        population: pd.DataFrame | None = None,
        microdata_path: str | Path | None = None,
        distribution_engine_cls: Any = DistributionalEngine,
        augment_top_tail_enabled: bool = False,
        augmentation_year: int | None = None,
        top_tail_augmenter: Any = augment_top_tail,
    ):
        self._population = population.copy(deep=True) if population is not None else None
        self._microdata_path = Path(microdata_path).resolve() if microdata_path else _default_microdata_path()
        self._distribution_engine_cls = distribution_engine_cls
        self._augment_top_tail_enabled = augment_top_tail_enabled
        self._augmentation_year = augmentation_year
        self._top_tail_augmenter = top_tail_augmenter

    @property
    def _reads_the_default_population(self) -> bool:
        """Whether the pilot runs on the bundled survey file, matched to IRS totals."""
        return self._population is None and self._microdata_path == _default_microdata_path()

    @staticmethod
    def _report_to_dict(report: Any) -> dict[str, Any]:
        if is_dataclass(report):
            return asdict(report)
        if hasattr(report, "__dict__"):
            return dict(report.__dict__)
        return {"value": str(report)}

    def _load_population(
        self,
        *,
        year: int,
    ) -> tuple[pd.DataFrame, str, dict[str, Any] | None, list[str]]:
        soi_calibrated = False
        if self._population is not None:
            population = self._population.copy(deep=True)
            population_source = "in_memory"
        elif not self._microdata_path.exists():
            raise FileNotFoundError(
                f"Microsim pilot requires built microdata at {self._microdata_path}."
            )
        elif self._reads_the_default_population:
            # The bundled file: read the SOI-calibrated default population
            # every microsim surface reads (R6c). It already carries the SOI
            # top tail, so the pilot's own augmentation is not applied again.
            from fiscal_model.microsim.population import (
                DEFAULT_CALIBRATION_YEAR,
                load_default_population,
            )

            population = load_default_population()
            population_source = f"{self._microdata_path} (SOI-calibrated default)"
            soi_calibrated = True
        else:
            population = pd.read_csv(self._microdata_path)
            population_source = str(self._microdata_path)

        augmentation_report = None
        notes: list[str] = []
        if soi_calibrated:
            notes.append(
                "The survey is adjusted to match the IRS's counts of returns and income "
                f"for {DEFAULT_CALIBRATION_YEAR}."
            )
        elif self._augment_top_tail_enabled:
            augmentation_year = self._augmentation_year or year
            try:
                population, report = self._top_tail_augmenter(
                    population,
                    year=augmentation_year,
                )
                augmentation_report = self._report_to_dict(report)
                synthetic_records = int(augmentation_report.get("synthetic_records", 0) or 0)
                synthetic_agi = float(augmentation_report.get("synthetic_agi_billions", 0.0) or 0.0)
                notes.append(
                    "SOI top-tail augmentation applied before microsim scoring "
                    f"using IRS SOI {augmentation_year}: {synthetic_records:,} "
                    f"synthetic records / ${synthetic_agi:,.0f}B AGI."
                )
            except Exception as exc:
                notes.append(f"Top-tail augmentation unavailable: {exc}")

        return population, population_source, augmentation_report, notes

    def score(self, policy: Any, **kwargs: Any) -> ModelResult:
        del kwargs
        year = int(getattr(policy, "start_year", 2025) or 2025)
        support = tpc_support(policy, year=year)
        if not support.supported:
            raise UnsupportedModelPolicyError(support.reason)

        law = policy_to_microsim_law(policy, year) or MicrosimLaw()
        data_year = int(getattr(policy, "data_year", year) or year)
        population, population_source, augmentation_report, notes = self._load_population(
            year=data_year
        )
        if (
            "salt_cap" in {*law.baseline, *law.reform}
            and "itemized_deductions" not in population.columns
        ):
            # Without itemized deductions the microsim's SALT cap has nothing
            # to act on, so any SALT reform would score exactly $0 -- a fake
            # score that reads as total disagreement with CBO-Style.
            raise UnsupportedModelPolicyError(missing_from_the_data("state and local taxes"))
        calc = MicroTaxCalculator(year=year)
        baseline = calc.apply_reform(population, law.baseline)
        reform = calc.apply_reform(population, law.reform)

        weighted_change = (reform["final_tax"] - baseline["final_tax"]) * baseline["weight"]
        annual_revenue_change = float(weighted_change.sum() / 1e9)
        annual_deficit_effect = -annual_revenue_change
        horizon = max(1, int(getattr(policy, "duration_years", 10) or 10))
        annual_effects = [annual_deficit_effect] * horizon

        if self._reads_the_default_population and scored_by_family(policy):
            notes.append(_headline_population_note(policy))
        if "income_rate_change" in law.reform:
            notes.append(_rate_change_note(law.reform))
        elif law.note:
            notes.append(law.note)
        elif getattr(policy, "rate_change", 0.0) != 0:
            notes.append(
                "This policy's rate change does not map to a microsim reform, so this "
                "figure leaves it out."
            )

        distributional = None
        try:
            analysis = self._distribution_engine_cls(
                data_year=int(getattr(policy, "data_year", 2022) or 2022)
            ).analyze_policy_microsim(
                policy,
                microdata=population,
                group_type=IncomeGroupType.QUINTILE,
                year=year,
            )
            distributional = analysis.to_dataframe()
        except Exception as exc:  # pragma: no cover - fallback path exercised in integration use
            notes.append(f"Distributional output unavailable: {exc}")

        return ModelResult(
            model_name=self.name,
            policy_name=getattr(policy, "name", "Unnamed Policy"),
            ten_year_cost=float(sum(annual_effects)),
            annual_effects=annual_effects,
            distributional=distributional,
            metadata={
                "methodology": self.methodology,
                "population_source": population_source,
                "reforms": dict(law.reform),
                "starting_law": dict(law.baseline),
                "annualization_assumption": "flat_by_year",
                "augmentation": augmentation_report,
                "notes": notes,
                "confidence_label": "pilot",
            },
        )


class PWBMScoringModel(BaseScoringModel):
    """Pilot adapter that combines the existing scorer with the OLG backend."""

    name = "PWBM-OLG Pilot"
    methodology = (
        "Static fiscal path from the core scorer plus the OLG revenue feedback of the "
        "PWBM-style adapter, whose debt stays on its path and so adds no interest."
    )

    def __init__(
        self,
        fiscal_policy_scorer_cls: Any,
        *,
        macro_model: Any | None = None,
        use_real_data: bool = False,
    ):
        self._scorer_cls = fiscal_policy_scorer_cls
        self._scorers: ScorerCache = {}
        self.use_real_data = use_real_data
        self.macro_model = macro_model or PWBMModel()

    def score(self, policy: Any, **kwargs: Any) -> ModelResult:
        del kwargs
        scorer = build_scorer_for_start_year(
            self._scorer_cls,
            start_year=policy_start_year(policy),
            use_real_data=self.use_real_data,
            cache=self._scorers,
        )
        scored_policy = scorer.score_policy(policy, dynamic=False)
        base_deficit = np.asarray(getattr(scored_policy, "final_deficit_effect", []), dtype=float)
        scenario = policy_to_scenario(policy, scored_policy, scenario_name=f"{policy.name} — PWBM Pilot")
        macro_result = self.macro_model.run(scenario)
        revenue_feedback = _pad_or_trim(macro_result.revenue_feedback_billions, len(base_deficit))
        interest_cost = _pad_or_trim(macro_result.interest_cost_billions, len(base_deficit))
        final_deficit = base_deficit - revenue_feedback + interest_cost

        metadata = {
            "methodology": self.methodology,
            "use_real_data": self.use_real_data,
            "macro_model": getattr(self.macro_model, "name", type(self.macro_model).__name__),
        }
        olg_overrides = getattr(macro_result, "olg_overrides", None)
        if olg_overrides is not None:
            metadata["olg_overrides"] = olg_overrides
        confidence_label = getattr(macro_result, "confidence_label", None)
        if confidence_label:
            metadata["confidence_label"] = confidence_label

        return ModelResult(
            model_name=self.name,
            policy_name=getattr(policy, "name", "Unnamed Policy"),
            ten_year_cost=float(final_deficit.sum()),
            annual_effects=final_deficit.tolist(),
            dynamic_effects=macro_result,
            metadata=metadata,
        )


def build_default_comparison_models(
    fiscal_policy_scorer_cls: Any,
    *,
    use_real_data: bool = False,
    microdata_path: str | Path | None = None,
    include_experimental_pwbm: bool = False,
    augment_top_tail_enabled: bool = True,
) -> list[BaseScoringModel]:
    """Build the current default pilot model set for feasibility comparisons.

    PWBM-OLG remains available as an explicit experimental backend, but it is
    not part of the default set until the fiscal-to-OLG adapter clears the
    feasibility sanity bounds.
    """

    models: list[BaseScoringModel] = [
        CBOStyleModel(fiscal_policy_scorer_cls, use_real_data=use_real_data),
        TPCMicrosimModel(
            microdata_path=microdata_path,
            augment_top_tail_enabled=augment_top_tail_enabled,
        ),
    ]
    if include_experimental_pwbm:
        models.append(PWBMScoringModel(fiscal_policy_scorer_cls, use_real_data=use_real_data))
    return models


def compare_policy_models(
    policy: Any,
    models: Iterable[BaseScoringModel],
    *,
    continue_on_error: bool = False,
) -> ComparisonBundle:
    """Run one policy through multiple model backends."""

    bundle = ComparisonBundle(policy_name=getattr(policy, "name", "Unnamed Policy"))
    for model in models:
        try:
            bundle.results.append(model.score(policy))
        except Exception as exc:
            if not continue_on_error:
                raise
            model_name = getattr(model, "name", type(model).__name__)
            bundle.errors[model_name] = str(exc)
            bundle.error_kinds[model_name] = (
                "not_representable"
                if isinstance(exc, UnsupportedModelPolicyError)
                else "error"
            )
    return bundle

