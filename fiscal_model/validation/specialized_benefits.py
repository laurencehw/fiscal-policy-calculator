"""
Benefit-side validation runners for AMT and premium tax credits.
"""

from ..amt import AMT_MODES, AMT_SCORECARD_MODE
from ..edition import COMPARISON_EDITION, on_edition
from ..scoring import FiscalPolicyScorer
from .core import ValidationResult, build_validation_result
from .scenarios import (
    AMT_VALIDATION_SCENARIOS_COMPARE,
    PTC_VALIDATION_SCENARIOS_COMPARE,
)


@on_edition(COMPARISON_EDITION)
def validate_amt_policy(
    scenario_id: str,
    verbose: bool = True,
    mode: str | None = None,
) -> ValidationResult:
    """
    Validate AMT scoring against CBO/JCT estimates.

    Args:
        scenario_id: Key in ``AMT_VALIDATION_SCENARIOS_COMPARE``.
        verbose: Print the year-by-year breakdown.
        mode: ``fiscal_model.amt``'s ``AMT_MODE_REPORTED`` (the fitted annual),
            ``AMT_MODE_DERIVED`` (the published year-indexed path on the law
            before July 2025) or ``AMT_MODE_CURRENT_LAW`` (what the tax brings
            in on today's law). ``None`` uses the scenario's own
            ``"mode"``, or :data:`~fiscal_model.amt.AMT_SCORECARD_MODE` where
            it names none; ``run_amt_loo`` passes
            :data:`~fiscal_model.amt.AMT_HELD_OUT_MODE` for the rows with a
            fitted annual, so their leave-one-out number is the derived one.
    """
    if scenario_id not in AMT_VALIDATION_SCENARIOS_COMPARE:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. "
            f"Available: {list(AMT_VALIDATION_SCENARIOS_COMPARE.keys())}"
        )

    scenario = AMT_VALIDATION_SCENARIOS_COMPARE[scenario_id]
    resolved_mode = mode or scenario.get("mode") or AMT_SCORECARD_MODE
    if resolved_mode not in AMT_MODES:
        raise ValueError(f"mode must be one of {AMT_MODES}, got {resolved_mode!r}")

    policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
    if hasattr(policy, "mode"):
        policy.mode = resolved_mode
    expected_10yr = scenario["expected_10yr"]
    official_source = scenario.get("source", "CBO/JCT")
    # The policy's own first year, unless the published figure opens earlier.
    result = FiscalPolicyScorer(
        start_year=scenario.get("window_start", policy.start_year), use_real_data=False
    ).score_policy(
        policy,
        dynamic=False,
    )
    validation_result = build_validation_result(
        policy_id=scenario_id,
        policy_name=scenario["description"],
        official_10yr=expected_10yr,
        official_source=official_source,
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters={
            "amt_type": str(policy.amt_type.value) if hasattr(policy, "amt_type") else "unknown",
            "mode": resolved_mode,
            "extend_tcja_relief": getattr(policy, "extend_tcja_relief", False),
            "repeal_individual_amt": getattr(policy, "repeal_individual_amt", False),
            "repeal_corporate_amt": getattr(policy, "repeal_corporate_amt", False),
            "calibrated_to_target": bool(scenario.get("calibrated_to_target", True)),
        },
        notes=scenario.get("notes", ""),
        benchmark_date=scenario.get("benchmark_date"),
        benchmark_url=scenario.get("benchmark_url"),
        benchmark_kind=scenario.get("benchmark_kind"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'='*70}")
        print(f"AMT Validation: {scenario['description']}")
        print(f"{'='*70}")
        print(f"Expected ({official_source}): ${expected_10yr:,.0f}B")
        print(f"Model estimate: ${validation_result.model_10yr:,.0f}B")
        print(
            f"Difference: ${validation_result.difference:+,.0f}B "
            f"({validation_result.percent_difference:+.1f}%)"
        )
        print(f"Direction match: {'Yes' if validation_result.direction_match else 'NO'}")
        print(f"Rating: {validation_result.accuracy_rating}")
        print("\nYear-by-year:")
        for year, cost in zip(result.years, result.final_deficit_effect, strict=False):
            print(f"  {year}: ${cost:,.0f}B")
        if scenario.get("notes"):
            print(f"\nNotes: {scenario['notes']}")

    return validation_result


def validate_all_amt(verbose: bool = True) -> list[ValidationResult]:
    """Run validation against all AMT scenarios."""
    results = []

    if verbose:
        print("\n" + "=" * 70)
        print("AMT MODEL VALIDATION")
        print("=" * 70)

    for scenario_id in AMT_VALIDATION_SCENARIOS_COMPARE:
        try:
            results.append(validate_amt_policy(scenario_id, verbose=verbose))
        except Exception as exc:
            if verbose:
                print(f"\nError validating {scenario_id}: {exc}")

    if verbose and results:
        accurate = sum(1 for result in results if result.is_accurate)
        direction_ok = sum(1 for result in results if result.direction_match)
        print("\n" + "=" * 70)
        print("SUMMARY")
        print("=" * 70)
        print(f"Scenarios tested: {len(results)}")
        print(f"Within 20% accuracy: {accurate}/{len(results)}")
        print(f"Direction match: {direction_ok}/{len(results)}")
        print("\n" + "-" * 70)
        print("KEY CONTEXT: AMT Scoring")
        print("-" * 70)
        print("Today's law (P.L. 119-21 kept the higher exemptions):")
        print("  - ~0.6M returns pay it, ~$7B/year (CBO, February 2026)")
        print("")
        print("The law before July 2025, which two of the rows start from:")
        print("  - $76B in 2026, rising to $108B in 2035 (CBO, January 2025)")
        print("")
        print("Corporate AMT (CAMT from IRA 2022):")
        print("  - 15% book minimum tax on $1B+ corporations")
        print("  - Companies reported $5.4B for tax year 2023 (IRS)")

    return results


@on_edition(COMPARISON_EDITION)
def validate_ptc_policy(
    scenario_id: str,
    verbose: bool = True,
) -> ValidationResult:
    """Validate PTC scoring against CBO estimates."""
    if scenario_id not in PTC_VALIDATION_SCENARIOS_COMPARE:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. "
            f"Available: {list(PTC_VALIDATION_SCENARIOS_COMPARE.keys())}"
        )

    scenario = PTC_VALIDATION_SCENARIOS_COMPARE[scenario_id]
    policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
    expected_10yr = scenario["expected_10yr"]
    official_source = scenario.get("source", "CBO")
    result = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False).score_policy(
        policy,
        dynamic=False,
    )
    validation_result = build_validation_result(
        policy_id=scenario_id,
        policy_name=scenario["description"],
        official_10yr=expected_10yr,
        official_source=official_source,
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters={
            "scenario": (
                str(policy.scenario.value) if hasattr(policy, "scenario") else "unknown"
            ),
            "extend_enhanced": getattr(policy, "extend_enhanced", False),
            "repeal_ptc": getattr(policy, "repeal_ptc", False),
            # True when the amount was typed in to reach a figure for the policy.
            # ``repeal_ptc`` says ``False``: it reads CBO and JCT's own path for
            # what the credit costs.
            "calibrated_to_target": bool(
                scenario.get("calibrated_to_target", True)
            ),
            # A score that repeats the published one is no test of the module.
            "carried_from_published": policy.repeats_published_extension(),
        },
        notes=scenario.get("notes", ""),
        benchmark_date=scenario.get("benchmark_date"),
        benchmark_url=scenario.get("benchmark_url"),
        benchmark_kind=scenario.get("benchmark_kind"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'='*70}")
        print(f"PTC Validation: {scenario['description']}")
        print(f"{'='*70}")
        print(f"Expected ({official_source}): ${expected_10yr:,.0f}B")
        print(f"Model estimate: ${validation_result.model_10yr:,.0f}B")
        print(
            f"Difference: ${validation_result.difference:+,.0f}B "
            f"({validation_result.percent_difference:+.1f}%)"
        )
        print(f"Direction match: {'Yes' if validation_result.direction_match else 'NO'}")
        print(f"Rating: {validation_result.accuracy_rating}")
        print("\nYear-by-year:")
        for year, cost in zip(result.years, result.final_deficit_effect, strict=False):
            print(f"  {year}: ${cost:,.0f}B")
        if scenario.get("notes"):
            print(f"\nNotes: {scenario['notes']}")

    return validation_result


def validate_all_ptc(verbose: bool = True) -> list[ValidationResult]:
    """Run validation against all PTC scenarios."""
    results = []

    if verbose:
        print("\n" + "=" * 70)
        print("PREMIUM TAX CREDIT MODEL VALIDATION")
        print("=" * 70)

    for scenario_id in PTC_VALIDATION_SCENARIOS_COMPARE:
        try:
            results.append(validate_ptc_policy(scenario_id, verbose=verbose))
        except Exception as exc:
            if verbose:
                print(f"\nError validating {scenario_id}: {exc}")

    if verbose and results:
        accurate = sum(1 for result in results if result.is_accurate)
        direction_ok = sum(1 for result in results if result.direction_match)
        print("\n" + "=" * 70)
        print("SUMMARY")
        print("=" * 70)
        print(f"Scenarios tested: {len(results)}")
        print(f"Within 20% accuracy: {accurate}/{len(results)}")
        print(f"Direction match: {direction_ok}/{len(results)}")
        print("\n" + "-" * 70)
        print("KEY CONTEXT: Premium Tax Credits (ACA)")
        print("-" * 70)
        print("The larger credits (2021 act, extended through 2025 by the 2022 act):")
        print("  - Income: 100% of the poverty level and up, with no upper limit")
        print("  - Premium contribution: 0-8.5% of income")
        print("  - 20.9 million people with subsidized coverage in 2025")
        print("")
        print("Since 2026 (the original credits):")
        print("  - Income: 100-400% of the poverty level")
        print("  - 13.4 million people with subsidized coverage in 2026 (CBO, February 2026)")
        print("")
        print("Published estimates:")
        print("  - Keep the larger credits for good: $350B over 2026-2035, with 3.8 million")
        print("    more people insured in 2035 (CBO and JCT, September 2025)")
        print("  - End all the credits: no published score found")

    return results
