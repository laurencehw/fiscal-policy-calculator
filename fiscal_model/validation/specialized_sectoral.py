"""
Sectoral module validation runners — international, trade, pharma, IRS
enforcement, climate/energy.

Phase E, plan §5.3. Five modules ship in the app with presets that carry an
official number in ``CBO_SCORE_MAP``, but until now none of them had a
``validate_all_*`` runner, so the scorecard reported 29 calibrated benchmarks
while the app was quietly scoring 17 more against published figures nobody
checked.

Two things make these runners different from the nine older specialized
suites, and both are deliberate:

**A target a page shows is read, never restated.** The scenario names a
``preset`` key and the runner reads ``CBO_SCORE_MAP[preset]["official_score"]``.
The validation layer therefore cannot drift away from the number the app shows a
user, and adding a runner cannot smuggle in a new target. A row whose page has
moved on to another design carries its own ``expected_10yr`` instead, which
``tests/test_target_revisions.py`` holds to the revision ledger.

**Nothing was retuned to close a gap.** Several of these reconstructions miss
badly. Every one of those is reported as ``Poor`` with a ``known_limitations``
note naming the structural cause. Where the module's amount *was* set by hand
to reach a figure for the policy (the IRA-repeal annual, the carbon tax's
effectiveness factor and the GILTI adjustments), the scenario records
``calibrated_to_target=True``, so the row is not read as a test. Each of those
figures has since been replaced, and the gap is the distance between the old one
and the new. No tariff row carries that flag: they all follow the method CBO
publishes, and nothing in it is set from a published score of a tariff here.

Sign convention: ``CBO_SCORE_MAP`` and ``ScoringResult.total_10_year_cost``
both use deficit effect — negative reduces the deficit — so targets and model
output are directly comparable with no sign flip.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from ..app_data import CBO_SCORE_MAP
from ..edition import COMPARISON_EDITION, on_edition
from ..preset_handler import scored_on_cbo_projection
from ..scoring import FiscalPolicyScorer
from .benchmark_sources import provenance_for
from .core import (
    ValidationResult,
    _infer_benchmark_kind,
    build_validation_result,
    calculate_percent_difference,
)
from .scenarios import (
    BUYBACK_TAX_VALIDATION_SCENARIOS_COMPARE,
    CLIMATE_VALIDATION_SCENARIOS_COMPARE,
    DEDUCTION_VALIDATION_SCENARIOS_COMPARE,
    ENFORCEMENT_VALIDATION_SCENARIOS_COMPARE,
    INTERNATIONAL_VALIDATION_SCENARIOS_COMPARE,
    PHARMA_VALIDATION_SCENARIOS_COMPARE,
    SOCIAL_SECURITY_VALIDATION_SCENARIOS_COMPARE,
    STANDARD_DEDUCTION_VALIDATION_SCENARIOS_COMPARE,
    SURTAX_VALIDATION_SCENARIOS_COMPARE,
    TAX_LIMIT_VALIDATION_SCENARIOS_COMPARE,
    TRADE_VALIDATION_SCENARIOS_COMPARE,
)

logger = logging.getLogger(__name__)

#: Scorecard category → scenario registry. Also the registry the scorecard
#: iterates when wiring ``DEFAULT_RUNNERS``.
SECTORAL_SCENARIO_REGISTRIES: dict[str, dict[str, dict]] = {
    "International": INTERNATIONAL_VALIDATION_SCENARIOS_COMPARE,
    "Trade": TRADE_VALIDATION_SCENARIOS_COMPARE,
    "Pharma": PHARMA_VALIDATION_SCENARIOS_COMPARE,
    "Enforcement": ENFORCEMENT_VALIDATION_SCENARIOS_COMPARE,
    "Climate": CLIMATE_VALIDATION_SCENARIOS_COMPARE,
    "Deductions": DEDUCTION_VALIDATION_SCENARIOS_COMPARE,
    "Social Security": SOCIAL_SECURITY_VALIDATION_SCENARIOS_COMPARE,
    "Surtaxes": SURTAX_VALIDATION_SCENARIOS_COMPARE,
    "Tax Limits": TAX_LIMIT_VALIDATION_SCENARIOS_COMPARE,
    "Standard Deduction": STANDARD_DEDUCTION_VALIDATION_SCENARIOS_COMPARE,
    "Stock Buybacks": BUYBACK_TAX_VALIDATION_SCENARIOS_COMPARE,
}

#: The FY2025-2034 window these targets are quoted for, unless a scenario names
#: another under ``window_first_year``. Both the scorer *and* the policy open on
#: it — see :func:`validate_sectoral_policy`.
#:
#: The scorer's own window does not move most of these rows;
#: ``test_sectoral_scores_do_not_depend_on_the_scorer_start_year`` shows a
#: 2025 policy scores identically on a 2026 window, and names the groups that
#: read a path by year instead (deductions, Social Security, the IRS, drugs,
#: tariffs and the clean-energy credits). What moves the rest is the *gap*
#: between the two: most of these
#: modules contribute a flat annual for each year the policy is active inside
#: the window, so a policy that opens a year after the window is credited with
#: nine of its ten years and the row loses ~10% for a reason that is nothing to
#: do with the module.
_SCORER_START_YEAR = 2025


def official_target_for(scenario: dict) -> float:
    """Return the official 10-year target for a sectoral scenario.

    Read from :data:`fiscal_model.app_data.CBO_SCORE_MAP` via the scenario's
    ``preset`` key so the validation layer and the app can never disagree
    about what a policy's published score is. A scenario no page shows carries
    the figure itself, under ``expected_10yr``.
    """
    preset = scenario.get("preset")
    if (preset is None) == ("expected_10yr" not in scenario):
        raise KeyError(
            "A sectoral scenario names either a preset or an expected_10yr, "
            "never both and never neither."
        )
    if preset is None:
        return float(scenario["expected_10yr"])
    record = CBO_SCORE_MAP.get(preset)
    if record is None:
        raise KeyError(
            f"Preset {preset!r} is not in CBO_SCORE_MAP; a sectoral validation "
            "scenario must point at a preset that carries an official score."
        )
    if "official_score" not in record:
        raise KeyError(f"CBO_SCORE_MAP entry {preset!r} has no 'official_score'.")
    return float(record["official_score"])


@on_edition(COMPARISON_EDITION)
def validate_sectoral_policy(
    category: str,
    scenario_id: str,
    verbose: bool = True,
) -> ValidationResult:
    """Validate one sectoral scenario against its published figure."""
    registry = SECTORAL_SCENARIO_REGISTRIES.get(category)
    if registry is None:
        raise ValueError(
            f"Unknown sectoral category: {category}. "
            f"Available: {list(SECTORAL_SCENARIO_REGISTRIES)}"
        )
    if scenario_id not in registry:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. Available: {list(registry)}"
        )

    scenario = registry[scenario_id]
    official_10yr = official_target_for(scenario)
    policy = scenario["policy_factory"]()

    # Pin the policy to the window its target is quoted for. These factories
    # are shared with the app, and few of them state a year of their own, so
    # without this the scenario inherits whatever ``Policy.start_year``
    # happens to default to — a value the app is entitled to move. Every
    # factory opens on its row's window today, so the assignment is a no-op;
    # ``test_sectoral_factories_open_on_the_validation_window`` is the alarm
    # that fires if one ever stops agreeing, rather than a target quietly
    # losing a year.
    first_year = int(scenario.get("window_first_year", _SCORER_START_YEAR))
    policy.start_year = first_year

    scorer = FiscalPolicyScorer(
        start_year=first_year, use_real_data=scored_on_cbo_projection(policy)
    )
    result = scorer.score_policy(policy, dynamic=False)

    validation_result = build_validation_result(
        policy_id=scenario_id,
        policy_name=scenario["description"],
        official_10yr=official_10yr,
        official_source=scenario["official_source"],
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters={
            "preset": scenario.get("preset"),
            "provenance": provenance_for(scenario_id),
            # False = the module carries no constant fitted to this target, so a
            # miss here is a finding about the module, not a calibration
            # regression. Consumed by the readiness gate.
            "calibrated_to_target": bool(scenario.get("calibrated_to_target", False)),
            "policy_type": getattr(policy.policy_type, "value", str(policy.policy_type)),
        },
        notes=scenario.get("notes", ""),
        benchmark_date=scenario.get("benchmark_date"),
        benchmark_url=scenario.get("benchmark_url"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'=' * 70}")
        print(f"{category} Validation: {scenario['description']}")
        print(f"{'=' * 70}")
        print(f"Preset: {scenario.get('preset', 'none, no page shows this row')}")
        print(
            f"Official ({scenario['official_source']}): "
            f"${official_10yr:,.0f}B  [provenance: {provenance_for(scenario_id)}]"
        )
        print(f"Model estimate: ${validation_result.model_10yr:,.0f}B")
        print(
            f"Difference: ${validation_result.difference:+,.0f}B "
            f"({validation_result.percent_difference:+.1f}%)"
        )
        print(f"Direction match: {'Yes' if validation_result.direction_match else 'NO'}")
        print(f"Rating: {validation_result.accuracy_rating}")
        if not scenario.get("calibrated_to_target", False):
            print(
                "Note: no module constant is fitted to this target — this is an "
                "uncalibrated reconstruction."
            )
        for limitation in validation_result.known_limitations:
            print(f"  - {limitation}")

    return validation_result


def _error_result(
    category: str, scenario_id: str, exc: Exception
) -> ValidationResult:
    """Return a placeholder ``Error`` row for a scenario that failed to score.

    The official target is still readable even when the module blows up, so the
    row keeps its real target and reports a zero model score with an ``Error``
    rating rather than vanishing from the scorecard.
    """
    scenario = SECTORAL_SCENARIO_REGISTRIES[category][scenario_id]
    try:
        official = official_target_for(scenario)
    except Exception:  # pragma: no cover - only if the preset key also broke
        official = 0.0

    return ValidationResult(
        policy_id=scenario_id,
        policy_name=scenario.get("description", scenario_id),
        official_10yr=official,
        official_source=scenario.get("official_source", "unknown"),
        model_10yr=0.0,
        model_first_year=0.0,
        difference=-official,
        # A zero model score against a non-zero target is a 100% miss, not a
        # perfect match. Reporting 0.0 here would let a broken runner count
        # itself inside every accuracy band and drag the tier mean down.
        percent_difference=calculate_percent_difference(0.0, official),
        direction_match=False,
        accuracy_rating="Error",
        model_parameters={
            "preset": scenario.get("preset"),
            "provenance": provenance_for(scenario_id),
            "calibrated_to_target": bool(scenario.get("calibrated_to_target", False)),
            "error": f"{type(exc).__name__}: {exc}",
        },
        notes=f"Scoring raised {type(exc).__name__}: {exc}",
        benchmark_kind=_infer_benchmark_kind(scenario.get("official_source", "unknown")),
        benchmark_date=scenario.get("benchmark_date"),
        benchmark_url=scenario.get("benchmark_url"),
        known_limitations=[
            f"This benchmark could not be scored: {type(exc).__name__}: {exc}",
        ],
    )


def _run_suite(
    category: str,
    verbose: bool,
    banner: str,
) -> list[ValidationResult]:
    """Run every scenario in one sectoral registry."""
    registry = SECTORAL_SCENARIO_REGISTRIES[category]
    results: list[ValidationResult] = []

    if verbose:
        print("\n" + "=" * 70)
        print(banner)
        print("=" * 70)

    for scenario_id in registry:
        try:
            results.append(validate_sectoral_policy(category, scenario_id, verbose=verbose))
        except Exception as exc:
            # Never drop the row. The older suites swallow the exception and
            # return a shorter list, which silently shrinks the calibrated tier
            # and hides the failure from the readiness gate and the API. An
            # explicit Error row keeps one entry per registered scenario, and
            # readiness hard-fails on an Error rating in any tier — which is
            # exactly the right response to a runner that stopped working.
            logger.exception("Sectoral validation failed: %s/%s", category, scenario_id)
            if verbose:
                print(f"\nError validating {scenario_id}: {exc}")
            results.append(_error_result(category, scenario_id, exc))

    if verbose and results:
        accurate = sum(1 for result in results if result.is_accurate)
        direction_ok = sum(1 for result in results if result.direction_match)
        uncalibrated = sum(
            1
            for scenario in registry.values()
            if not scenario.get("calibrated_to_target", False)
        )
        print("\n" + "-" * 70)
        print(f"Scenarios tested: {len(results)}")
        print(f"Within 20%: {accurate}/{len(results)}")
        print(f"Direction match: {direction_ok}/{len(results)}")
        print(f"Uncalibrated reconstructions: {uncalibrated}/{len(registry)}")

    return results


def validate_all_international(verbose: bool = True) -> list[ValidationResult]:
    """Validate the international tax module against its published figures."""
    return _run_suite("International", verbose, "INTERNATIONAL TAX MODULE VALIDATION")


def validate_all_trade(verbose: bool = True) -> list[ValidationResult]:
    """Validate the tariff module against its published figures."""
    return _run_suite("Trade", verbose, "TRADE / TARIFF MODULE VALIDATION")


def validate_all_pharma(verbose: bool = True) -> list[ValidationResult]:
    """Validate the drug-pricing module against its published figures."""
    return _run_suite("Pharma", verbose, "DRUG PRICING MODULE VALIDATION")


def validate_all_enforcement(verbose: bool = True) -> list[ValidationResult]:
    """Validate the IRS enforcement module against its published figures."""
    return _run_suite("Enforcement", verbose, "IRS ENFORCEMENT MODULE VALIDATION")


def validate_all_climate(verbose: bool = True) -> list[ValidationResult]:
    """Validate the climate/energy module against its published figures."""
    return _run_suite("Climate", verbose, "CLIMATE / ENERGY MODULE VALIDATION")


def validate_all_deductions(verbose: bool = True) -> list[ValidationResult]:
    """Validate the temporary-deduction module against CBO's extension costs."""
    return _run_suite("Deductions", verbose, "TEMPORARY DEDUCTION MODULE VALIDATION")


def validate_all_social_security(verbose: bool = True) -> list[ValidationResult]:
    """Validate the OCACT-path Social Security options against CBO's."""
    return _run_suite("Social Security", verbose, "SOCIAL SECURITY OPTION VALIDATION")


def validate_all_surtaxes(verbose: bool = True) -> list[ValidationResult]:
    """Validate surtaxes on all income against outside scores of the same design."""
    return _run_suite("Surtaxes", verbose, "INCOME SURTAX VALIDATION")


def validate_all_tax_limits(verbose: bool = True) -> list[ValidationResult]:
    """Validate a limit on the income tax against an outside score of the same bill."""
    return _run_suite("Tax Limits", verbose, "INCOME TAX LIMIT VALIDATION")


def validate_all_standard_deduction(verbose: bool = True) -> list[ValidationResult]:
    """Validate a larger standard deduction against an outside score of the same bill."""
    return _run_suite("Standard Deduction", verbose, "STANDARD DEDUCTION VALIDATION")


def validate_all_buyback_tax(verbose: bool = True) -> list[ValidationResult]:
    """Validate a higher tax on stock buybacks against the Joint Committee's figure."""
    return _run_suite("Stock Buybacks", verbose, "STOCK BUYBACK TAX VALIDATION")


#: Category → runner, in the order the scorecard should report them.
SECTORAL_RUNNERS: dict[str, Callable[..., list[ValidationResult]]] = {
    "International": validate_all_international,
    "Trade": validate_all_trade,
    "Pharma": validate_all_pharma,
    "Enforcement": validate_all_enforcement,
    "Climate": validate_all_climate,
    "Deductions": validate_all_deductions,
    "Social Security": validate_all_social_security,
    "Surtaxes": validate_all_surtaxes,
    "Tax Limits": validate_all_tax_limits,
    "Standard Deduction": validate_all_standard_deduction,
    "Stock Buybacks": validate_all_buyback_tax,
}


__all__ = [
    "SECTORAL_RUNNERS",
    "SECTORAL_SCENARIO_REGISTRIES",
    "official_target_for",
    "validate_all_buyback_tax",
    "validate_all_climate",
    "validate_all_deductions",
    "validate_all_enforcement",
    "validate_all_international",
    "validate_all_pharma",
    "validate_all_social_security",
    "validate_all_standard_deduction",
    "validate_all_surtaxes",
    "validate_all_tax_limits",
    "validate_all_trade",
    "validate_sectoral_policy",
]
