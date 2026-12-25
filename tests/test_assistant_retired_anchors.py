"""A withdrawn target must never reach one of Ask's answers.

Until October 2026 Ask answered from every record behind the accuracy checks,
including targets that had been withdrawn because no document prints them. A
3-point cut in every rate was answered with $600 billion, scaled from one of
those, where the calculator said $3,855 billion.
"""

from __future__ import annotations

import pytest

from fiscal_model.assistant.benchmarks import (
    ALL_EARNINGS,
    ALL_INCOME,
    CAPITAL_GAINS,
    CORPORATE_RATE,
    ORDINARY_RATES,
    build_capability_gate,
    published_scores,
    rate_level_scores_nearby,
    retired_policy_ids,
)
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.preregistered import live_cases, retired_cases

PR_162_RETIRED = {
    "illustrative_500k_2pp",
    "medicare_surcharge_2pp",
    "illustrative_top_rate_5pp",
    "warren_ultramillionaire_surtax_3pp",
}


def test_retired_set_is_derived_from_the_manifest() -> None:
    expected = {c.policy_id for c in retired_cases()} - set(live_cases())
    assert retired_policy_ids() == expected
    assert PR_162_RETIRED <= retired_policy_ids()


def test_no_withdrawn_target_is_among_the_scores_ask_can_list() -> None:
    retired = retired_policy_ids()
    assert retired, "the manifest has retired rows; the set must not be empty"
    assert not retired & {score.policy_id for score in published_scores()}
    for kind in (ORDINARY_RATES, ALL_INCOME, CAPITAL_GAINS, ALL_EARNINGS, CORPORATE_RATE):
        for rate_change in (-0.10, -0.03, 0.02, 0.026, 0.08):
            for level in (0.0, 20_000.0, 100_000.0, 400_000.0, 609_350.0, 2_000_000.0):
                nearby = rate_level_scores_nearby(kind, rate_change, level)
                assert not retired & {score["policy_id"] for score in nearby}


@pytest.mark.parametrize("retired_id", sorted(PR_162_RETIRED))
def test_retired_rows_are_still_in_known_scores(retired_id: str) -> None:
    """A withdrawn target keeps its record and its scorecard entry."""
    assert retired_id in KNOWN_SCORES


def test_a_three_point_cut_leads_with_the_calculators_figure() -> None:
    gate = build_capability_gate(
        policy_type="income_tax",
        rate_change=-0.03,
        income_threshold=0.0,
        engine_estimate_billions=4126.0,
    )
    assert gate["headline_estimate_billions"] == 4126.0
    assert [score["policy_id"] for score in gate["closest_published_scores"]] == [
        "cbo2027_opt37_all_rates_2pp"
    ]
