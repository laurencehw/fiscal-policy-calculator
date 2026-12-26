"""
The 2017-law extension beside the published estimates.

The module repeats amounts CBO and JCT published for each part of the law, and the
Penn Wharton Budget Model's for ending the SALT cap
(``planning/lanes/REVIEW_tcja_extension_scope.md`` and
``planning/lanes/REVIEW_older_figures.md``), so none of these rows is a test of the
calculator. They stay on the scorecard because the comparison is
still worth reading, and they report in the fitted tier through
``carried_from_published``.

Each scenario is scored on the ten fiscal years its published figure covers. The
extension itself starts in fiscal 2026, so a window that opens in 2025 holds one
year of nothing.
"""

from ..edition import COMPARISON_EDITION, on_edition
from ..scoring import FiscalPolicyScorer
from ..tcja import create_tcja_extension, create_tcja_repeal_salt_cap
from .cbo_scores import KNOWN_SCORES
from .core import ValidationResult, build_validation_result, run_years
from .scenarios import TCJA_VALIDATION_SCENARIOS


def _build_policy(scenario: dict):
    if scenario.get("extend_all", True):
        if scenario.get("keep_salt_cap", True):
            return create_tcja_extension(extend_all=True, keep_salt_cap=True)
        return create_tcja_repeal_salt_cap()
    return create_tcja_extension(
        extend_all=False,
        extend_rate_cuts=scenario.get("extend_rates", True),
        extend_standard_deduction=scenario.get("extend_standard_deduction", True),
        keep_exemption_elimination=scenario.get("keep_exemption_elimination", True),
        extend_passthrough=scenario.get("extend_passthrough", True),
        extend_ctc=scenario.get("extend_ctc", True),
        extend_estate=scenario.get("extend_estate", True),
        extend_amt=scenario.get("extend_amt", True),
        keep_salt_cap=scenario.get("keep_salt_cap", True),
    )


@on_edition(COMPARISON_EDITION)
def validate_tcja_extension(
    scenario_id: str = "tcja_full_extension",
    verbose: bool = True,
) -> ValidationResult:
    """Score one 2017-law scenario on the window of its published figure."""
    if scenario_id not in TCJA_VALIDATION_SCENARIOS:
        raise ValueError(
            f"Unknown scenario: {scenario_id}. "
            f"Available: {list(TCJA_VALIDATION_SCENARIOS.keys())}"
        )

    scenario = TCJA_VALIDATION_SCENARIOS[scenario_id]
    expected_10yr = scenario["expected_10yr"]
    first_year = scenario["window_first_year"]
    window = f"FY{first_year}-{first_year + 9}"

    policy = _build_policy(scenario)
    scorer = FiscalPolicyScorer(start_year=first_year, use_real_data=False)
    result = scorer.score_policy(policy, dynamic=False)
    official_source = scenario.get("official_source", "CBO")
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
            "extend_all": scenario.get("extend_all", True),
            "keep_salt_cap": scenario.get("keep_salt_cap", True),
            "scoring_window": window,
            # The amounts come from the same estimates the target comes from.
            "carried_from_published": True,
        },
        notes=scenario.get("notes", ""),
        benchmark_date=score.source_date if score else scenario.get("benchmark_date"),
        benchmark_url=score.source_url if score else scenario.get("benchmark_url"),
        benchmark_kind=scenario.get("benchmark_kind"),
        known_limitations=scenario.get("limitations"),
    )

    if verbose:
        print(f"\n{'='*70}")
        print(f"2017 tax law: {scenario['description']}")
        print(f"{'='*70}")
        print(f"Published ({official_source}), {window}: ${expected_10yr:,.0f}B")
        print(f"Carried here: ${validation_result.model_10yr:,.0f}B")
        print(
            f"Difference: ${validation_result.difference:+,.0f}B "
            f"({validation_result.percent_difference:+.1f}%)"
        )
        print("\nYear-by-year costs:")
        for year, cost in zip(result.years, result.final_deficit_effect, strict=False):
            print(f"  {year}: ${cost:,.0f}B")
        if scenario.get("notes"):
            print(f"\nNotes: {scenario['notes']}")

        print(f"\nBy part, FY{policy.start_year}-{policy.start_year + 9}:")
        for part in policy.get_component_breakdown().values():
            offset_marker = " (raises revenue)" if part["is_offset"] else ""
            print(f"  {part['name']}: ${part['ten_year_cost']:+,.0f}B{offset_marker}")

    return validation_result


def validate_all_tcja(verbose: bool = True) -> list[ValidationResult]:
    """Score every 2017-law scenario."""
    results = []

    if verbose:
        print("\n" + "=" * 70)
        print("2017 TAX LAW EXTENSION BESIDE THE PUBLISHED ESTIMATES")
        print("=" * 70)

    for scenario_id in TCJA_VALIDATION_SCENARIOS:
        try:
            results.append(validate_tcja_extension(scenario_id, verbose=verbose))
        except Exception as exc:
            if verbose:
                print(f"\nError validating {scenario_id}: {exc}")

    if verbose and results:
        print("\n" + "-" * 70)
        print(f"Scenarios: {len(results)}")
        print(
            "The calculator repeats published amounts for each part of the law, so a "
            "close match\nhere is not evidence that it is accurate."
        )

    return results
