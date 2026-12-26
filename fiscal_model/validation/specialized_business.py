"""
Business-side validation runners for corporate and tax expenditure policies.
"""

from ..corporate import CORPORATE_APP_MODE, CORPORATE_MODES
from ..edition import COMPARISON_EDITION, on_edition
from ..scoring import FiscalPolicyScorer
from .cbo_scores import KNOWN_SCORES
from .core import ValidationResult, build_validation_result, run_years
from .scenarios import (
    CORPORATE_VALIDATION_SCENARIOS,
    TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
)


@on_edition(COMPARISON_EDITION)
def validate_corporate_policy(
    scenario_id: str = "biden_corporate_28",
    verbose: bool = True,
    mode: str | None = None,
) -> ValidationResult:
    """
    Validate corporate tax scoring against CBO/Treasury estimates.

    Args:
        scenario_id: Key in ``CORPORATE_VALIDATION_SCENARIOS``.
        verbose: Print the year-by-year breakdown.
        mode: ``fiscal_model.corporate``'s ``CORPORATE_MODE_REPORTED`` (the
            fitted profits aggregate) or ``CORPORATE_MODE_DERIVED`` (SOI's
            published statutory base). ``None`` uses
            :data:`~fiscal_model.corporate.CORPORATE_APP_MODE`, which is what
            the app and the by-construction scorecard score; pass the other one
            to print the Decision 1 comparison, exactly as
            ``validate_amt_policy`` does.
    """
    if scenario_id not in CORPORATE_VALIDATION_SCENARIOS:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. "
            f"Available: {list(CORPORATE_VALIDATION_SCENARIOS.keys())}"
        )

    resolved_mode = mode or CORPORATE_APP_MODE
    if resolved_mode not in CORPORATE_MODES:
        raise ValueError(f"mode must be one of {CORPORATE_MODES}, got {resolved_mode!r}")

    scenario = CORPORATE_VALIDATION_SCENARIOS[scenario_id]
    policy = scenario["policy_factory"]()
    policy.mode = resolved_mode
    expected_10yr = scenario["expected_10yr"]
    scorer = FiscalPolicyScorer(
        start_year=int(scenario.get("window_first_year", 2025)), use_real_data=False
    )
    result = scorer.score_policy(policy, dynamic=False)
    # "CBO/Treasury" was right when both corporate benchmarks were Treasury
    # rows. Three of the five are Tax Foundation's, so a scenario that names its
    # estimator says so rather than being labelled by the registry it lives in.
    official_source = scenario.get("official_source") or "CBO/Treasury"
    score = None
    if scenario.get("score_id"):
        score = KNOWN_SCORES.get(scenario["score_id"])
        if score:
            expected_10yr = score.ten_year_cost
            official_source = score.source.value

    validation_result = build_validation_result(
        policy_id=scenario_id,
        policy_name=scenario["description"],
        official_10yr=expected_10yr,
        official_source=official_source,
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        scored_years=run_years(result),
        model_parameters={
            "rate_change": policy.rate_change,
            "baseline_rate": policy.baseline_rate,
            "corporate_elasticity": policy.corporate_elasticity,
            # Defaults True, so a scenario that says nothing is never reported as
            # a test. Every corporate row says ``False``: the rate change is priced
            # from CBO's receipts.
            "calibrated_to_target": bool(
                scenario.get("calibrated_to_target", True)
            ),
        },
        notes=scenario.get("notes", ""),
        benchmark_date=score.source_date if score else scenario.get("benchmark_date"),
        benchmark_url=score.source_url if score else scenario.get("benchmark_url"),
        benchmark_kind=scenario.get("benchmark_kind"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'='*70}")
        print(f"Corporate Tax Validation: {scenario['description']}")
        print(f"Mode: {resolved_mode}")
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
        for year, revenue in zip(result.years, result.final_deficit_effect, strict=False):
            print(f"  {year}: ${revenue:,.0f}B")
        if scenario.get("notes"):
            print(f"\nNotes: {scenario['notes']}")

        breakdown = policy.get_component_breakdown()
        if breakdown:
            print("\nComponent breakdown (annual):")
            print(f"  Rate change effect: ${breakdown['rate_change_effect']:,.0f}B")
            print(f"  International effect: ${breakdown['international_effect']:,.0f}B")
            print(f"  Behavioral offset: ${breakdown['behavioral_offset']:,.0f}B")
            print(f"  Net effect: ${breakdown['net_effect']:,.0f}B")

    return validation_result


def validate_all_corporate(
    verbose: bool = True,
    mode: str | None = None,
) -> list[ValidationResult]:
    """Run validation against all corporate tax scenarios, in one mode."""
    results = []

    if verbose:
        print("\n" + "=" * 70)
        print("CORPORATE TAX MODEL VALIDATION")
        print("=" * 70)

    for scenario_id in CORPORATE_VALIDATION_SCENARIOS:
        try:
            results.append(
                validate_corporate_policy(scenario_id, verbose=verbose, mode=mode)
            )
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

    return results


@on_edition(COMPARISON_EDITION)
def validate_expenditure_policy(
    scenario_id: str,
    verbose: bool = True,
) -> ValidationResult:
    """Validate tax expenditure scoring against CBO/JCT estimates."""
    if scenario_id not in TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. "
            f"Available: {list(TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE.keys())}"
        )

    scenario = TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE[scenario_id]
    policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
    expected_10yr = scenario["expected_10yr"]
    official_source = scenario.get("source", "CBO/JCT")
    # The policy's own first year, unless the published figure starts later than
    # the policy the page scores.
    first_year = int(scenario.get("window_first_year", policy.start_year))
    result = FiscalPolicyScorer(start_year=first_year, use_real_data=False).score_policy(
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
        scored_years=run_years(result),
        model_parameters={
            "expenditure_type": (
                str(policy.expenditure_type.value)
                if hasattr(policy, "expenditure_type")
                else "unknown"
            ),
            "action": getattr(policy, "action", "unknown"),
            # True when the factory's amount was typed in to reach a figure for
            # the policy. A scenario whose policy is worked out from data says
            # ``False`` (``tests/test_tuned_rows.py`` checks the two against each
            # other).
            "calibrated_to_target": bool(
                scenario.get("calibrated_to_target", True)
            ),
        },
        notes=scenario.get("notes", ""),
        benchmark_date=scenario.get("benchmark_date"),
        benchmark_url=scenario.get("benchmark_url"),
        benchmark_kind=scenario.get("benchmark_kind"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'='*70}")
        print(f"Tax Expenditure Validation: {scenario['description']}")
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


def validate_all_expenditures(verbose: bool = True) -> list[ValidationResult]:
    """Run validation against all tax expenditure scenarios."""
    results = []

    if verbose:
        print("\n" + "=" * 70)
        print("TAX EXPENDITURE MODEL VALIDATION")
        print("=" * 70)

    for scenario_id in TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE:
        try:
            results.append(validate_expenditure_policy(scenario_id, verbose=verbose))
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
        print("KEY CONTEXT: Major Tax Expenditures (JCT, fiscal 2024)")
        print("-" * 70)
        print("Some large ones (yearly cost, JCX-48-24, Table 1):")
        print("  - Lower rates on capital gains and dividends: ~$237B")
        print("  - Employer health insurance: ~$218B")
        print("  - 401(k) and other defined contribution plans: ~$212B")
        print("  - Defined benefit pensions: ~$136B")
        print("  - Charitable contributions: ~$67B")
        print("  - Mortgage interest: ~$25B")
        print("  - SALT (with the $10,000 cap): ~$22B")
        print("The module's own yearly amounts were typed in, and most differ from")
        print("these (docs/VALIDATION.md, section 9).")
        print("")
        print("Base broadening options:")
        print("  - Limit the employer health exclusion (CBO, 2026): ~$826B revenue gain")
        print("  - Repeal the SALT cap (Tax Foundation, 2026): ~$916B cost")
        print("  - Tax gains at death, no exemption (CBO, 2026): ~$758B revenue gain")

    return results
