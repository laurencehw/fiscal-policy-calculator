"""Lane BT4: the generic tariff shape, and the two not-blind readings."""

from __future__ import annotations

import logging

import pytest

from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.trade import TariffPolicy
from fiscal_model.validation.blind_cbo2027 import BLIND_CASES, not_blind_scores
from fiscal_model.validation.cbo_scores import KNOWN_SCORES, CBOScore, ScoreSource, validation_shape
from fiscal_model.validation.core import create_policy_from_score
from fiscal_model.validation.specialized_sectoral import validate_sectoral_policy


def _two_points_as_a_record() -> CBOScore:
    return CBOScore(
        policy_id="bt4_identical_inputs",
        name="Two points on all imports, identical inputs",
        description="The page's design written as a score record",
        ten_year_cost=-470.7,
        source=ScoreSource.CBO,
        source_date="2026-12",
        source_url="",
        policy_type="tariff",  # type: ignore[arg-type]
        baseline_year=2026,
        budget_window="FY2027-2036",
        scoring_window_first_year=2027,
        tariff_rate_change=0.02,
    )


def test_the_generic_shape_reproduces_the_tariff_runner_on_identical_inputs():
    """First test of the lane: same inputs, same answer, to the cent."""
    policy = create_policy_from_score(_two_points_as_a_record())
    assert isinstance(policy, TariffPolicy)
    scorer = FiscalPolicyScorer(start_year=2027, use_real_data=False)
    generic = float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)
    runner = validate_sectoral_policy("Trade", "tariff_all_imports_2_points", verbose=False)
    assert generic == pytest.approx(float(runner.model_10yr), abs=0.005)


def test_no_registered_score_acquired_a_tariff_shape():
    """The generic battery is unchanged: no KNOWN_SCORES row states a tariff rate."""
    assert [k for k, s in KNOWN_SCORES.items() if validation_shape(s) == "tariff"] == []


def test_a_tariff_record_without_a_rate_has_no_shape():
    record = _two_points_as_a_record()
    record.tariff_rate_change = None
    assert validation_shape(record) is None
    assert create_policy_from_score(record) is None


def test_option_63_is_scored_but_never_blind():
    scores = not_blind_scores()
    assert list(scores) == ["cbo2027_opt63_tariff_2pp_all_goods"]
    assert not set(scores) & {c.case_id for c in BLIND_CASES}
    assert not set(scores) & set(KNOWN_SCORES)


def test_the_two_readings():
    from scripts.bt4_not_blind_readings import compensation_reading, tariff_reading

    logging.disable(logging.WARNING)
    try:
        tariff, comp = tariff_reading(), compensation_reading()
    finally:
        logging.disable(logging.NOTSET)
    # 450.9 and -4.2% until 27 December 2026, on imports held at their 2024 level.
    assert tariff["model_10yr_billions"] == pytest.approx(457.1, abs=0.05)
    assert tariff["gap_percent"] == pytest.approx(-2.9, abs=0.05)
    # 3,602.8 and -33.2% until 28 December 2026, on the wages CBO projected in February 2024.
    # 3,640.9 and -32.5% with one rate of 31% for what a payroll tax costs in other taxes.
    assert comp["model_48_2_10yr_billions"] == pytest.approx(3615.7, abs=0.1)
    assert comp["difference_gap_percent"] == pytest.approx(-33.0, abs=0.1)
