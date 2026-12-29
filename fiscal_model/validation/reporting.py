"""
Reporting helpers for validation results.
"""

import math
from collections import Counter
from functools import cache
from statistics import median

from ..time_utils import utc_now
from .cbo_scores import get_validation_targets
from .core import ValidationResult
from .scorecard import (
    GENERIC_CATEGORY,
    TIER_FITTED,
    TIER_OUT_OF_SAMPLE,
    TIER_RECONSTRUCTION,
    TIER_RETIRED,
    ScorecardEntry,
    tier_of,
)

#: The four kinds of check in the order the report prints them: the scorecard's
#: tier, the name the website uses, and what a small error in that kind means.
KINDS_OF_CHECK: tuple[tuple[str, str, str], ...] = (
    (
        TIER_OUT_OF_SAMPLE,
        "Option checks",
        "Standard CBO, JCT and Treasury options and parts of enacted laws, registered "
        "before they were first scored. No amount was set to reach their figures, but "
        "their misses were studied to improve the model.",
    ),
    (
        TIER_RECONSTRUCTION,
        "Real-policy checks",
        "Proposals, tariffs and laws whose amount is worked out from data or published "
        "inputs.",
    ),
    (
        TIER_FITTED,
        "Tuned to match",
        "The amount repeats a published one or was set from an existing figure for the "
        "policy, so a small error says nothing about accuracy.",
    ),
    (
        TIER_RETIRED,
        "Withdrawn",
        "No document prints the figure for the policy, or another row makes the same "
        "comparison. No average counts these rows.",
    ),
)

_KIND_NAMES = {tier: name for tier, name, _ in KINDS_OF_CHECK}

_MANUSCRIPT_EVIDENCE_BOUNDARIES = [
    "The averages belong to separate kinds of check and should not be combined. The rows tuned to match test nothing.",
    "The household calculation behind the \"Who pays\" tables is compared with eight published tables, five from the Joint Committee on Taxation and one each from the Tax Policy Center, the Treasury and the Penn Wharton Budget Model (scripts/distribution_tests.py).",
    "Income tax rate changes are priced on IRS totals by income class rather than on individual returns. Tax credits are worked out on the Census Bureau's household survey, and Social Security taxes above the maximum on CBO's projection of the pay above it.",
    "A paper should print each point error with the row's known limitations. The table of comparisons is not an uncertainty interval.",
]


@cache
def _option_check_ids() -> frozenset[str]:
    """The options and parts of laws that the general scoring path is tested on."""
    return frozenset(score.policy_id for score in get_validation_targets())


def _kind_of_check(result: ValidationResult) -> str:
    """The scorecard tier a result belongs to, read the way the scorecard reads it."""
    category = GENERIC_CATEGORY if result.policy_id in _option_check_ids() else ""
    return tier_of(ScorecardEntry.from_result(category, result))


def _format_billions(value: float) -> str:
    """Format a billions value for markdown tables, with the sign first."""
    sign = "-" if round(value) < 0 else ""
    return f"{sign}${abs(value):,.0f}B"


def _format_benchmark_label(result: ValidationResult) -> str:
    """Format a compact benchmark label for markdown tables."""
    if result.benchmark_date:
        return f"{result.official_source} ({result.benchmark_date})"
    return result.official_source


def _format_follow_up(result: ValidationResult) -> str:
    """Summarize whether a scenario needs explicit discussion."""
    if result.needs_follow_up:
        return "Yes"
    return "No"


def _results_needing_follow_up(results: list[ValidationResult]) -> list[ValidationResult]:
    """Return scenarios that should be called out in a manuscript appendix."""
    return sorted(
        [result for result in results if result.needs_follow_up],
        key=lambda result: result.abs_percent_difference,
        reverse=True,
    )


def generate_validation_report(results: list[ValidationResult]) -> str:
    """
    Generate a markdown validation report.
    """
    lines = [
        "# Model Validation Report",
        "",
        f"**Date:** {utc_now().strftime('%Y-%m-%d')}",
        f"**Policies Tested:** {len(results)}",
        "",
        "## Summary",
        "",
    ]

    if not results:
        lines.extend(
            [
                "- No validation results were supplied.",
                "",
                "## Current Evidence Boundaries",
                "",
            ]
        )
        lines.extend(f"- {note}" for note in _MANUSCRIPT_EVIDENCE_BOUNDARIES)
        return "\n".join(lines)

    kinds = {result.policy_id: _kind_of_check(result) for result in results}
    direction_ok = sum(1 for result in results if result.direction_match)
    follow_up = _results_needing_follow_up(results)

    lines.extend(
        [
            "| Kind of check | Policies | Mean error | Median error | Within 20% |",
            "|---------------|----------|------------|--------------|------------|",
        ]
    )
    explanations = []
    for tier, name, meaning in KINDS_OF_CHECK:
        rows = [result for result in results if kinds[result.policy_id] == tier]
        if not rows:
            continue
        errors = [result.abs_percent_difference for result in rows]
        accurate = sum(1 for result in rows if result.is_accurate)
        lines.append(
            f"| {name} | {len(rows)} | {math.fsum(errors) / len(rows):.1f}% | "
            f"{median(errors):.1f}% | {accurate} of {len(rows)} |"
        )
        explanations.append(f"- **{name}:** {meaning}")

    lines.extend(
        [
            "",
            "Each kind of check has its own average, and the averages should not be combined.",
            "",
            *explanations,
            "",
            f"- **Direction Match:** {direction_ok}/{len(results)} ({direction_ok/len(results)*100:.0f}%)",
            f"- **Manuscript Checkpoints:** {len(follow_up)} scenario(s) need explicit caveats or follow-up",
            "",
            "## Benchmark Coverage",
            "",
            "| Source | Policies | Benchmark Kind |",
            "|--------|----------|----------------|",
        ]
    )

    for (source, benchmark_kind), count in sorted(
        Counter((result.official_source, result.benchmark_kind) for result in results).items()
    ):
        lines.append(f"| {source} | {count} | {benchmark_kind} |")

    lines.extend(
        [
            "",
            "## Detailed Results",
            "",
            "| Policy | Kind of check | Benchmark | Outside figure | Model | Diff | % Error | Rating | Follow-up |",
            "|--------|---------------|-----------|----------------|-------|------|---------|--------|-----------|",
        ]
    )

    for result in sorted(results, key=lambda item: item.abs_percent_difference):
        lines.append(
            f"| {result.policy_name} | "
            f"{_KIND_NAMES[kinds[result.policy_id]]} | "
            f"{_format_benchmark_label(result)} | "
            f"{_format_billions(result.official_10yr)} | "
            f"{_format_billions(result.model_10yr)} | "
            f"{_format_billions(result.difference)} | "
            f"{result.percent_difference:+.1f}% | "
            f"{result.accuracy_rating} | "
            f"{_format_follow_up(result)} |"
        )

    lines.extend(
        [
            "",
            "## Manuscript Checkpoints",
            "",
            "These are the scenarios that should be explained directly in a paper, appendix, or limitations section rather than left implicit.",
            "",
        ]
    )

    if follow_up:
        for result in follow_up:
            lines.extend(
                [
                    f"### {result.policy_name}",
                    "",
                    f"- **Kind of check:** {_KIND_NAMES[kinds[result.policy_id]]}",
                    f"- **Benchmark:** {_format_benchmark_label(result)}",
                    f"- **Benchmark type:** {result.benchmark_kind}",
                    f"- **Point error:** {result.percent_difference:+.1f}% ({result.accuracy_rating})",
                ]
            )
            if result.notes:
                lines.append(f"- **Context:** {result.notes}")
            for limitation in result.known_limitations:
                lines.append(f"- **Limitation:** {limitation}")
            if result.benchmark_url:
                lines.append(f"- **Source URL:** {result.benchmark_url}")
            lines.append("")
    else:
        lines.extend(
            [
                "- No scenarios crossed the follow-up threshold in this result set.",
                "",
            ]
        )

    lines.extend(
        [
            "## Current Evidence Boundaries",
            "",
        ]
    )
    lines.extend(f"- {note}" for note in _MANUSCRIPT_EVIDENCE_BOUNDARIES)

    lines.extend(
        [
            "",
            "## Interpretation Guide",
            "",
            "| Rating | % Error | Interpretation |",
            "|--------|---------|----------------|",
            "| Excellent | <=5% | Model closely matches the published benchmark |",
            "| Good | 5-10% | Model is reasonably accurate but still worth footnoting in a manuscript |",
            "| Acceptable | 10-20% | Directionally useful, but the appendix should explain model simplifications |",
            "| Poor | >20% | Significant deviation - investigate methodology before relying on the result |",
            "",
            "A rating on a row tuned to match describes how the amount was set, and it is no test of the model.",
        ]
    )

    return "\n".join(lines)
