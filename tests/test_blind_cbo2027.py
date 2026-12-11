"""Structure of the CBO 2027 blind test. No test here scores a row."""

from __future__ import annotations

from fiscal_model.validation.blind_cbo2027 import (
    BLIND_CASES,
    REPEAT_DESIGNS,
    VINTAGE,
    WINDOW_FIRST_YEAR,
    design_group,
    load_classification,
)
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.core import create_policy_from_score
from fiscal_model.validation.current_evidence import reform_design


def test_every_option_in_the_volume_has_a_verdict_and_a_reason():
    rows = load_classification()
    assert {int(r["option"]) for r in rows} == set(range(1, 65))
    for r in rows:
        assert r["verdict"] in {"runnable", "not_runnable"}
        assert r["reason"].strip()


def test_runnable_lines_are_exactly_the_entered_rows():
    runnable = {r["case_id"] for r in load_classification() if r["verdict"] == "runnable"}
    assert runnable == {c.case_id for c in BLIND_CASES}


def test_rows_are_never_pooled_with_the_scorecard():
    for case in BLIND_CASES:
        assert case.case_id not in KNOWN_SCORES
        assert case.score.assistant_anchor_eligible is False


def test_window_and_vintage_are_the_preregistered_ones():
    for case in BLIND_CASES:
        assert case.score.scoring_window_first_year == WINDOW_FIRST_YEAR == 2027
        assert case.score.scoring_vintage == VINTAGE == "cbo_feb_2026"
        assert case.score.ten_year_cost < 0  # the volume lists only reductions


def test_every_row_is_expressible_by_an_existing_shape():
    for case in BLIND_CASES:
        assert create_policy_from_score(case.score) is not None, case.case_id


def test_design_groups():
    new = {c.case_id for c in BLIND_CASES if design_group(c) == "new"}
    assert new == {"cbo2027_opt38_agi_surtax_300k_2pp"}
    for case in BLIND_CASES:
        if design_group(case) == "repeat":
            assert reform_design(case.case_id) in REPEAT_DESIGNS
    assert len(REPEAT_DESIGNS) == 22
