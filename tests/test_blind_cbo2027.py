"""Structure of the CBO 2027 blind test. No test here scores a row."""

from __future__ import annotations

import re
from pathlib import Path

from fiscal_model.validation.blind_cbo2027 import (
    BLIND_CASES,
    REPEAT_DESIGNS,
    RETIRED_FROM_BLIND,
    STUDY_RECORD,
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



def test_every_row_outside_known_scores_passes_the_entry_checks():
    from fiscal_model.validation.blind_cbo2027 import ENTERED_ON_TAXABLE_INCOME_IN_ERROR
    from fiscal_model.validation.entry_checks import entry_problems
    from fiscal_model.validation.sealed import SEALED_CASES

    for case in (*BLIND_CASES, *SEALED_CASES):
        assert entry_problems(
            case.score,
            entered_on_taxable_income_in_error=ENTERED_ON_TAXABLE_INCOME_IN_ERROR,
        ) == [], case.case_id
    # The three historical rows pass only because they are named as errors.
    for case in BLIND_CASES:
        if case.case_id in ENTERED_ON_TAXABLE_INCOME_IN_ERROR:
            assert entry_problems(case.score), case.case_id


def test_an_omitted_income_base_fails_even_when_a_legacy_lookup_could_answer():
    """The regression for the blind test's entry error. The row spells the base
    out in words, carries an id the old by-id map knows, and omits the choice."""
    from dataclasses import replace

    from fiscal_model.validation.core import _AGI_BASE_POLICY_IDS
    from fiscal_model.validation.entry_checks import entry_problems

    legacy_id = "cbo_opt46_agi_surtax_2pp_100k"
    assert legacy_id in _AGI_BASE_POLICY_IDS
    row = replace(
        KNOWN_SCORES[legacy_id],
        description="Impose a surtax of 2 percentage points on adjusted gross income",
        income_base_column=None,
        agi_base_source_sentence=None,
    )
    assert any("income_base_column" in p for p in entry_problems(row))
    # Declaring taxable income against that text fails too ...
    wrong = replace(row, income_base_column="taxable_income")
    assert any("adjusted gross income" in p for p in entry_problems(wrong))
    # ... and "agi" needs the source's sentence.
    bare = replace(row, income_base_column="agi")
    assert any("sentence" in p for p in entry_problems(bare))
    right = replace(bare, agi_base_source_sentence=row.description)
    assert entry_problems(right) == []


def test_a_declared_row_is_read_from_the_row_not_the_legacy_map():
    from dataclasses import replace

    from fiscal_model.validation.core import agi_base_source_sentence

    legacy = KNOWN_SCORES["cbo_opt46_agi_surtax_2pp_100k"]
    assert agi_base_source_sentence(legacy) is not None
    assert agi_base_source_sentence(replace(legacy, income_base_column="taxable_income")) is None


def test_spending_rows_build_with_the_class_they_declare():
    for case in BLIND_CASES:
        if case.score.policy_type == "spending":
            built = create_policy_from_score(case.score)
            assert built.outlay_account_class == case.score.outlay_account_class
            assert built.outlay_account_class == "grants_and_procurement"


def test_the_original_result_is_archived_and_does_not_move():
    """The blind headline is read from the archive, never recomputed, so a
    model change or a retirement cannot change its 14 rows or its 16.8%."""
    from fiscal_model.validation.blind_cbo2027 import load_archive

    a = load_archive()
    assert a["engine_pin"].startswith("1b09693c")
    repeat = [r for r in a["rows"] if r["group"] == "repeat"]
    assert len(repeat) == 14 == a["repeat_designs"]["scored"]
    assert a["repeat_designs"]["mean_abs_error"] == 16.8
    assert round(sum(r["abs_percent_error"] for r in repeat) / 14, 1) == 16.8
    assert {r["case_id"] for r in a["rows"]} == {c.case_id for c in BLIND_CASES}
    # Retired rows keep their place in the original result.
    assert set(RETIRED_FROM_BLIND) <= {r["case_id"] for r in a["rows"]}
    assert a["corrected_entry_reading"]["repeat_designs"]["mean_abs_error"] == 13.1
    for row, case in zip(a["rows"], BLIND_CASES, strict=True):
        assert row["published_10yr_billions"] == case.score.ten_year_cost


def test_each_retired_row_has_a_plain_reason_and_the_record_of_its_study():
    """Audit prints the reason as a sentence and links the file beside it."""
    root = Path(__file__).resolve().parents[1]
    assert set(STUDY_RECORD) == set(RETIRED_FROM_BLIND)
    for case_id, (_, reason) in RETIRED_FROM_BLIND.items():
        # The page swaps this opening for "Their gaps were" when one study covers several rows.
        assert reason.startswith("Its gap was "), case_id
        assert not re.search(r"\blanes?\b|\bBT\d\b|\.md\b|outturn", reason), case_id
        assert (root / STUDY_RECORD[case_id]).is_file(), case_id


def test_the_site_payload_is_the_archive_and_never_a_fresh_run(monkeypatch):
    """The audit page prints the frozen result: 14 repeat rows at 16.8%, 13.1% beside it."""
    import json

    from fiscal_model.validation import compare
    from scripts import export_static

    def _refuse(*args, **kwargs):
        raise AssertionError("the site payload must not score anything")

    monkeypatch.setattr(compare, "validate_policy", _refuse)
    payload = export_static.cbo2027_blind_payload()
    assert len(payload["rows"]) == 15
    assert payload["repeat_designs"]["scored"] == 14
    assert payload["repeat_designs"]["mean_abs_error"] == 16.8
    assert payload["repeat_designs_corrected"]["mean_abs_error"] == 13.1
    both = [r for r in payload["rows"] if r["corrected_percent_difference"] is not None]
    assert [(r["percent_difference"], r["corrected_percent_difference"]) for r in both] == [
        (32.8, 2.9),
        (29.5, 7.6),
        (10.9, -11.0),
    ]
    assert sum(1 for r in payload["rows"] if r["gap_note"]) == 6
    committed = Path(export_static.__file__).resolve().parents[1] / "site_data" / "validation" / "cbo2027_blind.json"
    assert json.loads(committed.read_text(encoding="utf-8")) == json.loads(json.dumps(payload))
