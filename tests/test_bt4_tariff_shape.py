"""Lane BT4: the generic tariff shape, and the two not-blind readings."""

from __future__ import annotations

import logging

import pytest

from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.trade import TRADE_BASELINE, TariffPolicy
from fiscal_model.validation.blind_cbo2027 import BLIND_CASES, not_blind_scores
from fiscal_model.validation.cbo_scores import KNOWN_SCORES, CBOScore, ScoreSource, validation_shape
from fiscal_model.validation.core import create_policy_from_score
from fiscal_model.validation.specialized_sectoral import validate_sectoral_policy


def _universal_10_as_a_record() -> CBOScore:
    coverage = TRADE_BASELINE["universal_coverage_rate"]
    return CBOScore(
        policy_id="bt4_identical_inputs",
        name="Universal 10% tariff, identical inputs",
        description="The app factory's inputs written as a score record",
        ten_year_cost=-2_171.1,
        source=ScoreSource.CBO,
        source_date="2025-04",
        source_url="",
        policy_type="tariff",  # type: ignore[arg-type]
        baseline_year=2024,
        budget_window="FY2025-2034",
        tariff_rate_change=0.10,
        tariff_import_base_billions=TRADE_BASELINE["total_imports_billions"] * coverage,
        tariff_retaliation_export_base_billions=TRADE_BASELINE["total_exports_billions"] * coverage,
    )


def test_the_generic_shape_reproduces_the_tariff_runner_on_identical_inputs():
    """First test of the lane: same inputs, same answer, to the cent."""
    policy = create_policy_from_score(_universal_10_as_a_record())
    assert isinstance(policy, TariffPolicy)
    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=False)
    generic = float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)
    runner = float(validate_sectoral_policy("Trade", "trump_universal_10", verbose=False).model_10yr)
    assert generic == pytest.approx(runner, abs=0.005)


def test_no_registered_score_acquired_a_tariff_shape():
    """The generic battery is unchanged: no KNOWN_SCORES row states a tariff rate and base."""
    assert [k for k, s in KNOWN_SCORES.items() if validation_shape(s) == "tariff"] == []


def test_a_tariff_record_without_a_base_has_no_shape():
    record = _universal_10_as_a_record()
    record.tariff_import_base_billions = None
    assert validation_shape(record) is None
    assert create_policy_from_score(record) is None


def test_option_63_is_scored_but_never_blind():
    scores = not_blind_scores()
    assert list(scores) == ["cbo2027_opt63_tariff_2pp_all_goods"]
    assert not set(scores) & {c.case_id for c in BLIND_CASES}
    assert not set(scores) & set(KNOWN_SCORES)


def test_the_two_readings_and_what_they_hide():
    from scripts.bt4_not_blind_readings import compensation_reading, tariff_reading

    logging.disable(logging.WARNING)
    try:
        tariff, comp = tariff_reading(), compensation_reading()
    finally:
        logging.disable(logging.NOTSET)
    assert tariff["model_10yr_billions"] == pytest.approx(450.9, abs=0.05)
    assert tariff["gap_percent"] == pytest.approx(-4.2, abs=0.05)
    # The module's tariff base does not move with the year, so the close total is a net.
    assert max(tariff["model_by_year"]) - min(tariff["model_by_year"]) < 0.01
    assert comp["model_48_2_10yr_billions"] == pytest.approx(3602.8, abs=0.1)
    assert comp["difference_gap_percent"] == pytest.approx(-33.2, abs=0.1)
