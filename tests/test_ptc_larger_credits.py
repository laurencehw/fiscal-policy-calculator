"""Bringing the larger premium credits back: CBO and JCT's own amount for each year."""

from __future__ import annotations

import csv

import pytest

from fiscal_model.edition import COMPARISON_EDITION, on_edition
from fiscal_model.ptc import (
    LARGER_CREDITS_PATH,
    PremiumTaxCreditPolicy,
    baseline_credit_cost,
    create_extend_enhanced_ptc,
    create_let_enhanced_expire,
    create_repeal_ptc,
    larger_credits_cost,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.specialized_benefits import validate_ptc_policy


def _table() -> list[dict[str, int]]:
    with LARGER_CREDITS_PATH.open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return [{name: int(value) for name, value in row.items()} for row in rows]


def test_the_table_adds_up_as_it_is_printed():
    """Publication 61734, Table 1, report p. 13, in millions."""
    table = _table()
    assert [row["fiscal_year"] for row in table] == list(range(2026, 2036))
    for row in table:
        assert row["outlays_millions"] - row["revenues_millions"] == row["deficit_millions"]
    assert sum(row["outlays_millions"] for row in table) == 295_702
    assert sum(row["revenues_millions"] for row in table) == -54_109
    assert sum(row["deficit_millions"] for row in table) == 349_811


@pytest.mark.parametrize("first_year", [2026, 2027])
def test_the_score_is_the_printed_amount_of_each_year(first_year):
    """Ten years from 2027 take the amounts of 2027 on, and don't begin again with the first."""
    with on_edition(COMPARISON_EDITION):
        scorer = FiscalPolicyScorer(start_year=first_year, use_real_data=False)
        result = scorer.score_policy(
            create_extend_enhanced_ptc(start_year=first_year), dynamic=False
        )
    printed = {row["fiscal_year"]: row["deficit_millions"] / 1000 for row in _table()}
    for year, effect in zip(result.years, result.final_deficit_effect, strict=True):
        if year in printed:
            assert effect == pytest.approx(printed[year]), year
    assert not any(result.behavioral_offset)


def test_the_last_amount_grows_as_todays_credits_do():
    growth = baseline_credit_cost(2036) / baseline_credit_cost(2035)
    assert growth > 1
    assert larger_credits_cost(2036) == pytest.approx(43.922 * growth)


def test_the_larger_credits_cost_nothing_while_they_were_the_law():
    assert larger_credits_cost(2025) == 0.0


def test_the_comparison_says_that_it_repeats_the_published_score():
    row = validate_ptc_policy("extend_enhanced_ptc", verbose=False)
    assert row.model_parameters["carried_from_published"] is True
    assert row.model_10yr == pytest.approx(349.811)
    assert validate_ptc_policy("repeal_ptc", verbose=False).model_parameters[
        "carried_from_published"
    ] is False


def test_only_the_extension_repeats_it():
    typed = PremiumTaxCreditPolicy(
        name="Typed",
        description="Typed",
        policy_type=create_extend_enhanced_ptc().policy_type,
        extend_enhanced=True,
        annual_revenue_change_billions=-5.0,
    )
    assert create_extend_enhanced_ptc().repeats_published_extension()
    for policy in (create_repeal_ptc(), create_let_enhanced_expire(), typed):
        assert not policy.repeats_published_extension()
    assert typed.estimate_static_revenue_effect(0) == -5.0
