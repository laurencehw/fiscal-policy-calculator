"""Tests for benchmark miss explanations, schema checks, and number tracing."""

from __future__ import annotations

import ast
import copy
import json
from collections.abc import Callable
from typing import Any

import pytest

from fiscal_model.validation import miss_explanations as miss_mod
from fiscal_model.validation.miss_explanations import (
    CAUSE_GAP_KIND,
    DATA_PATH,
    DRAWN_FROM_FIELDS,
    GAP_KIND_DEFINITIONS,
    GAP_KINDS,
    MAX_SHARE_NOTE_LEN,
    MAX_SUMMARY_LEN,
    MISS_CAUSE_DEFINITIONS,
    MISS_CAUSES,
    REPO_ROOT,
    STATUSES,
    TIERS,
    approved_explanations,
    calculator_limits_first,
    explanation_for,
    gap_kinds_for,
    load_miss_explanations,
    miss_problems,
    row_text,
    untraced_numbers,
)
from fiscal_model.validation.scenarios import CAPITAL_GAINS_VALIDATION_SCENARIOS
from fiscal_model.validation.target_revisions import retired_targets


def _valid_data() -> dict[str, Any]:
    """Return a minimal, schema-valid miss-explanations document in memory."""
    return {
        "schema_version": 1,
        "entries": {
            "biden_corporate_28": {
                "tier": "reconstruction",
                "status": "draft",
                "approved_at": None,
                "needs": None,
                "causes": [
                    {
                        "code": "scope_mismatch",
                        "summary": (
                            "Treasury's row raises both the corporate rate to 28 percent "
                            "and the effective GILTI rate to 14 percent, while I score "
                            "only the statutory rate increase."
                        ),
                        "share_note": None,
                        "drawn_from": ["scope_differs", "notes"],
                    }
                ],
            }
        },
    }


# ---------------------------------------------------------------------------
# 1. Committed YAML integrity and draft-only guard
# ---------------------------------------------------------------------------


def test_committed_file_has_no_problems_and_no_untraced_numbers() -> None:
    assert DATA_PATH.is_file()
    assert miss_problems() == []
    assert untraced_numbers() == []

    data = load_miss_explanations()
    entries = data["entries"]
    assert entries
    assert list(entries.keys()) == sorted(entries.keys())
    assert explanation_for("biden_corporate_28") == entries["biden_corporate_28"]
    assert explanation_for("no_such_benchmark_row") is None


#: Entries the owner has not approved. Only the owner moves a row out of this
#: set, so a change here needs the owner's word, not a reviewer's.
#: A new qualifying row arrives as a draft and must be added here until the owner
#: approves it.
STILL_DRAFT: frozenset[str] = frozenset({"repeal_corporate_amt", "repeal_ira_credits"})

#: Everything else was approved on 2026-12-07. The first four are three of lane BL1's four
#: rows and one of lane BL2's two. The next passed 15% when the income-class fix
#: landed (planning/lanes/REVIEW_income_class_split.md). The others were quoted in
#: pull requests 402, 404, 405, 406, 407, 412, 413, 418, 421, 426, 434, 440, 448,
#: 450, 452, 454, 459, 462, 475, 477, 478, 483, 486, 488, 491 and 494, and the owner's merge
#: approved them.
#: ``extend_tcja_amt`` had other words, approved on 2026-12-07, until the row began to be
#: worked out instead of typed in.
APPROVED_LATER = {
    "keep_car_loan_deduction": "2026-12-21",
    "keep_overtime_deduction": "2026-12-21",
    "keep_tips_deduction": "2026-12-21",
    "ss_chained_cpi_cola": "2026-12-21",
    "biden_high_income_tax": "2026-12-22",
    "amt_repeal_current_law": "2026-12-23",
    "biden_corporate_28_fy2022": "2026-12-29",
    "biden_estate_reform": "2026-12-23",
    "cap_charitable": "2027-01-02",
    "cbo2021_opt2_ltcg_qdiv_2pp": "2026-12-29",
    "cbo2023_opt37_ltcg_qdiv_2pp": "2026-12-29",
    "cbo2027_opt40_itemized_worth_22pct": "2026-12-29",
    "cbo_2pp_all_brackets": "2026-12-29",
    "corporate_15_current_law": "2026-12-23",
    "corporate_28_current_law": "2026-12-23",
    "double_enforcement": "2026-12-24",
    "eitc_childless_2021_indexed": "2027-01-01",
    "employer_health_limit_median": "2026-12-23",
    "export_deduction_repeal": "2026-12-23",
    "extend_tcja_amt": "2026-12-25",
    "extend_tcja_exemption": "2026-12-29",
    "foreign_profits_full_rate": "2026-12-23",
    "gains_at_death_no_exemption": "2026-12-23",
    "insulin_private_2022": "2026-12-26",
    "keep_senior_deduction": "2027-01-02",
    "jct2021_bbba_high_income_surcharge": "2026-12-27",
    "jct2024_buyback_tax_4pct": "2026-12-27",
    "pl119_21_estate_gift_exemption": "2026-12-23",
    "pl119_21_full_expensing": "2026-12-27",
    "pl119_21_standard_deduction": "2026-12-29",
    "reciprocal_tariffs": "2026-12-27",
    "salt_cap_repeal_current_law": "2026-12-26",
    "salt_deduction_repeal_current_law": "2026-12-29",
    "ss_cap_90_pct": "2026-12-29",
    "steel_tariff_25": "2026-12-27",
    "tariffs_metals_in_force": "2026-12-27",
    "tcja_full_extension": "2026-12-29",
    "tf2026_agi_surtax_5_10_12": "2026-12-27",
    "yale2025_agi_surtax_10pp": "2026-12-27",
    "cbo_opt47_ltcg_qdiv_2pp": "2026-12-31",
}


def test_only_the_entries_the_owner_approved_are_approved() -> None:
    data = load_miss_explanations()
    drafts = {k for k, e in data["entries"].items() if e["status"] == "draft"}
    assert drafts == STILL_DRAFT, "only the owner approves an explanation"
    for row_id, entry in data["entries"].items():
        if row_id in STILL_DRAFT:
            assert entry["approved_at"] is None, row_id
        else:
            assert entry["status"] == "approved", row_id
            assert entry["approved_at"] == APPROVED_LATER.get(row_id, "2026-12-07"), row_id


def test_a_note_carries_the_group_its_row_is_in() -> None:
    """A row that changes group takes its note along."""
    rows = miss_mod._scorecard_entries_by_id()
    checked = 0
    for row_id, entry in load_miss_explanations()["entries"].items():
        row = rows.get(row_id)
        if row is None:
            assert entry["tier"] == "sealed", row_id
            continue
        if row["target_retired"]:
            group = "retired"
        elif row["category"] == "Generic":
            group = "out_of_sample"
        else:
            group = "fitted" if row["calibrated_to_target"] else "reconstruction"
        assert entry["tier"] == group, row_id
        checked += 1
    assert checked > 40


def _all_strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        out: list[str] = []
        for k, v in obj.items():
            out.extend(_all_strings(k))
            out.extend(_all_strings(v))
        return out
    if isinstance(obj, list):
        out = []
        for item in obj:
            out.extend(_all_strings(item))
        return out
    return []


def test_approved_explanations_exports_only_approved_entries_verbatim() -> None:
    data = load_miss_explanations()
    entries = data["entries"]
    expected_ids = sorted(
        row_id for row_id, entry in entries.items() if entry["status"] == "approved"
    )

    payload = approved_explanations()
    assert payload["schema_version"] == 1
    assert payload["cause_labels"] == MISS_CAUSES
    assert payload["gap_kind_labels"] == GAP_KINDS
    assert payload["gap_kind_definitions"] == GAP_KIND_DEFINITIONS
    assert list(payload["cause_labels"].keys()) == list(MISS_CAUSES.keys())
    assert list(payload["rows"].keys()) == expected_ids
    assert STILL_DRAFT.isdisjoint(payload["rows"].keys())

    all_values = _all_strings(payload)
    for row_id, entry in entries.items():
        needs = entry.get("needs")
        if isinstance(needs, str) and needs.strip():
            assert all(needs not in text for text in all_values), row_id

    for row_id in expected_ids:
        yaml_entry = entries[row_id]
        exported_row = payload["rows"][row_id]
        assert set(exported_row.keys()) == {"tier", "approved_at", "causes", "gap_kinds"}
        assert exported_row["gap_kinds"] == gap_kinds_for(yaml_entry["causes"])
        assert exported_row["tier"] == yaml_entry["tier"]
        assert exported_row["approved_at"] == yaml_entry["approved_at"]
        assert len(exported_row["causes"]) == len(yaml_entry["causes"])
        for exported_cause, yaml_cause in zip(
            exported_row["causes"], calculator_limits_first(yaml_entry["causes"]), strict=True
        ):
            assert set(exported_cause.keys()) == {
                "code",
                "label",
                "gap_kind",
                "summary",
                "share_note",
            }
            assert exported_cause["gap_kind"] == CAUSE_GAP_KIND[yaml_cause["code"]]
            assert exported_cause["code"] == yaml_cause["code"]
            assert exported_cause["label"] == MISS_CAUSES[yaml_cause["code"]]
            assert exported_cause["summary"] == yaml_cause["summary"]
            assert exported_cause["share_note"] == yaml_cause["share_note"]


def test_approved_explanations_raises_value_error_when_record_has_problem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    broken = _valid_data()
    _mutate_approved_without_date(broken)
    monkeypatch.setattr(miss_mod, "load_miss_explanations", lambda: broken)
    with pytest.raises(ValueError, match="requires approved_at"):
        approved_explanations()


# ---------------------------------------------------------------------------
# 2. Vocabulary alignment
# ---------------------------------------------------------------------------


def test_miss_causes_and_definitions_have_same_ten_keys_in_order() -> None:
    assert len(MISS_CAUSES) == 10
    assert list(MISS_CAUSES.keys()) == list(MISS_CAUSE_DEFINITIONS.keys())
    assert list(MISS_CAUSES.keys()) == [
        "scope_mismatch",
        "window_shift",
        "baseline_law",
        "baseline_vintage",
        "base_definition_gap",
        "behavioral_response",
        "timing_or_phase_in",
        "interaction_omitted",
        "target_withdrawn",
        "repeats_another_row",
    ]
    for code, definition in MISS_CAUSE_DEFINITIONS.items():
        assert isinstance(definition, str) and definition.strip(), code
    assert MISS_CAUSES["base_definition_gap"] == "Tax base simplified"
    assert len(TIERS) == 5
    assert STATUSES == ("draft", "approved")
    assert len(DRAWN_FROM_FIELDS) == 9


# ---------------------------------------------------------------------------
# 3. Every miss_problems check fires on an in-memory mutation
# ---------------------------------------------------------------------------


def _mutate_unknown_top_key(doc: dict[str, Any]) -> None:
    doc["unexpected"] = True


def _mutate_unknown_entry_key(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["extra"] = "bad"


def _mutate_unknown_tier(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["tier"] = "unknown_tier"


def _mutate_unknown_status(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["status"] = "pending"


def _mutate_unknown_code(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["code"] = "not_a_cause"


def _mutate_summary_too_long(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "a" * (MAX_SUMMARY_LEN + 1)
    )


def _mutate_share_note_too_long(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["share_note"] = (
        "a" * (MAX_SHARE_NOTE_LEN + 1)
    )


def _mutate_backtick(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Uses `gilti` in a sentence."
    )


def _mutate_underscore(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Uses scope_mismatch in a sentence."
    )


def _mutate_py_extension(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Mentions corporate.py directly."
    )


def _mutate_path_slash(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Mentions CBO/JCT with a slash."
    )


def _mutate_pr_ref(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Changed in PR #122."
    )


def _mutate_branch_word(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Measured on this branch."
    )


def _mutate_revision_word(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "After a target revision."
    )


def _mutate_em_dash(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Treasury includes GILTI \u2014 I leave it out."
    )


def _mutate_en_dash(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Covers FY2025\u20132034."
    )


def _mutate_confidence_interval(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Outside the confidence interval."
    )


def _mutate_out_of_sample(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Scored in the out-of-sample tier."
    )


def _mutate_british_spelling(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Leaves out the behavioural offset."
    )


def _mutate_approved_without_date(doc: dict[str, Any]) -> None:
    entry = doc["entries"]["biden_corporate_28"]
    entry["status"] = "approved"
    entry["approved_at"] = None


def _mutate_draft_with_date(doc: dict[str, Any]) -> None:
    entry = doc["entries"]["biden_corporate_28"]
    entry["status"] = "draft"
    entry["approved_at"] = "2026-12-07"


def _mutate_approved_with_needs(doc: dict[str, Any]) -> None:
    entry = doc["entries"]["biden_corporate_28"]
    entry["status"] = "approved"
    entry["approved_at"] = "2026-12-07"
    entry["needs"] = "Still deciding."


def _mutate_approved_with_no_causes(doc: dict[str, Any]) -> None:
    entry = doc["entries"]["biden_corporate_28"]
    entry["status"] = "approved"
    entry["approved_at"] = "2026-12-07"
    entry["causes"] = []


def _mutate_empty_drawn_from(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["drawn_from"] = []


def _mutate_unknown_drawn_from(doc: dict[str, Any]) -> None:
    doc["entries"]["biden_corporate_28"]["causes"][0]["drawn_from"] = ["made_up"]


def _mutate_draft_no_causes_no_needs(doc: dict[str, Any]) -> None:
    entry = doc["entries"]["biden_corporate_28"]
    entry["causes"] = []
    entry["needs"] = None


@pytest.mark.parametrize(
    ("mutator", "expected_fragment"),
    [
        (_mutate_unknown_top_key, "unknown keys"),
        (_mutate_unknown_entry_key, "unknown keys"),
        (_mutate_unknown_tier, "unknown tier"),
        (_mutate_unknown_status, "unknown status"),
        (_mutate_unknown_code, "unknown cause code"),
        (_mutate_summary_too_long, "1 to 320 characters"),
        (_mutate_share_note_too_long, "1 to 200 characters"),
        (_mutate_backtick, "backtick"),
        (_mutate_underscore, "underscore"),
        (_mutate_py_extension, "'.py'"),
        (_mutate_path_slash, "slash between word characters"),
        (_mutate_pr_ref, "PR reference"),
        (_mutate_branch_word, "'branch'"),
        (_mutate_revision_word, "'revision'"),
        (_mutate_em_dash, "em-dash or en-dash"),
        (_mutate_en_dash, "em-dash or en-dash"),
        (_mutate_confidence_interval, "confidence interval"),
        (_mutate_out_of_sample, "out-of-sample"),
        (_mutate_british_spelling, "British spelling"),
        (_mutate_approved_without_date, "requires approved_at"),
        (_mutate_draft_with_date, "must not set approved_at"),
        (_mutate_approved_with_needs, "needs set to null"),
        (_mutate_approved_with_no_causes, "at least one cause"),
        (_mutate_empty_drawn_from, "non-empty list"),
        (_mutate_unknown_drawn_from, "unknown field"),
        (_mutate_draft_no_causes_no_needs, "non-empty needs"),
    ],
)
def test_miss_problems_catches_each_mutation(
    mutator: Callable[[dict[str, Any]], None],
    expected_fragment: str,
) -> None:
    base = _valid_data()
    assert miss_problems(base) == []

    mutated = copy.deepcopy(base)
    mutator(mutated)
    problems = miss_problems(mutated)
    assert problems, f"expected a problem containing {expected_fragment!r}"
    assert any(expected_fragment in msg for msg in problems), problems


# ---------------------------------------------------------------------------
# 4. Number tracing and row_text
# ---------------------------------------------------------------------------


def test_untraced_numbers_flags_number_not_in_row_text() -> None:
    base = _valid_data()
    assert untraced_numbers(base) == []

    mutated = copy.deepcopy(base)
    mutated["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Treasury's row raises the corporate rate by 999 billion."
    )
    findings = untraced_numbers(mutated)
    assert findings == ["biden_corporate_28: 999 is not in scope_differs, notes"]


def test_untraced_numbers_exempts_years_only_inside_window_present_in_row_text() -> None:
    # FY2025-2034 appears in biden_corporate_28's source_note/sourcing_note,
    # not in notes, so citing FY2025-2034 with drawn_from=["notes"] is exempt.
    valid_window = _valid_data()
    valid_window["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Covers FY2025-2034 for a 28 percent rate."
    )
    valid_window["entries"]["biden_corporate_28"]["causes"][0]["drawn_from"] = [
        "notes"
    ]
    assert untraced_numbers(valid_window) == []

    # A fabricated window not present in the row's text must still be flagged.
    bad_window = copy.deepcopy(valid_window)
    bad_window["entries"]["biden_corporate_28"]["causes"][0]["summary"] = (
        "Covers FY2020-2029 for a 28 percent rate."
    )
    findings = untraced_numbers(bad_window)
    assert "biden_corporate_28: 2020 is not in notes" in findings
    assert "biden_corporate_28: 2029 is not in notes" in findings


def test_row_text_returns_nonempty_text_for_scorecard_sealed_and_retired_rows() -> None:
    scorecard_texts = row_text("biden_corporate_28")
    assert scorecard_texts
    assert "known_limitations" in scorecard_texts
    assert "scope_differs" in scorecard_texts
    assert "source_note" in scorecard_texts

    sealed_texts = row_text("tf3_opt8_cg_top_rate_30")
    assert sealed_texts
    assert "sealed_limitations" in sealed_texts
    assert "$613,700" in sealed_texts["sealed_limitations"]

    retired_texts = row_text("expand_drug_negotiation")
    assert retired_texts
    assert "retired_reason" in retired_texts
    assert "known_limitations" in retired_texts


# ---------------------------------------------------------------------------
# 5. Module purity and checker script
# ---------------------------------------------------------------------------


def test_module_imports_no_engine_streamlit_clock_or_network_at_top_level() -> None:
    source = (
        REPO_ROOT / "fiscal_model" / "validation" / "miss_explanations.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    top_imports: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            top_imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            top_imports.append(node.module or "")
    assert top_imports
    forbidden = ("streamlit", "fiscal_model", "requests", "urllib", "time")
    for name in top_imports:
        assert not any(name.startswith(bad) for bad in forbidden), name


def test_check_script_exits_zero_on_committed_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts.check_miss_explanations import main

    assert main([]) == 0
    captured = capsys.readouterr()
    assert "ERROR:" not in captured.out
    assert "UNTRACED:" not in captured.out
    assert "Miss explanations:" in captured.out
    assert "Cause counts:" in captured.out


# ---------------------------------------------------------------------------
# Gap kinds: the plain-language first layer
# ---------------------------------------------------------------------------


def test_every_cause_code_belongs_to_exactly_one_gap_kind() -> None:
    assert set(CAUSE_GAP_KIND) == set(MISS_CAUSES)
    assert set(CAUSE_GAP_KIND.values()) == set(GAP_KINDS)
    assert list(GAP_KINDS) == list(GAP_KIND_DEFINITIONS)
    assert list(GAP_KINDS.values()) == [
        "Calculator limit",
        "Different scoring rules",
        "Different economics",
        "Different data",
        "Comparison withdrawn",
    ]


def test_gap_kinds_for_is_distinct_and_ordered() -> None:
    causes = [
        {"code": "behavioral_response"},
        {"code": "baseline_vintage"},
        {"code": "window_shift"},
        {"code": "scope_mismatch"},
        {"code": "base_definition_gap"},
    ]
    assert gap_kinds_for(causes) == [
        "calculator_limit",
        "scoring_rules",
        "economics",
        "data",
    ]
    assert gap_kinds_for([]) == []


def test_every_tax_base_note_is_a_calculator_limit() -> None:
    """Owner decision 2026-12-07: a base_definition_gap note is a calculator limit.

    Thirteen notes carried the code that day. Rows come and go, so the test asks
    only that some still do.
    """
    data = load_miss_explanations()
    rows = [
        row_id
        for row_id, entry in data["entries"].items()
        if any(c["code"] == "base_definition_gap" for c in entry["causes"])
    ]
    assert rows, "no note carries the code any more"
    for row_id in rows:
        assert "calculator_limit" in gap_kinds_for(data["entries"][row_id]["causes"]), row_id


def test_a_calculator_limit_is_always_listed_first() -> None:
    payload = approved_explanations()
    for row_id, row in payload["rows"].items():
        kinds = [cause["gap_kind"] for cause in row["causes"]]
        if "calculator_limit" in kinds:
            first_other = next(
                (i for i, k in enumerate(kinds) if k != "calculator_limit"), len(kinds)
            )
            assert "calculator_limit" not in kinds[first_other:], row_id


def _scorecard_row(policy_id: str) -> dict[str, Any]:
    """One row of the exported scorecard, which is what the notes are read beside."""
    entries = json.loads(
        (REPO_ROOT / "site_data/validation/scorecard.json").read_text(encoding="utf-8")
    )["entries"]
    return next(row for row in entries if row["policy_id"] == policy_id)


def _cause(row_id: str, code: str) -> dict[str, Any]:
    """The first cause of a note that carries ``code``."""
    entry = explanation_for(row_id)
    assert entry is not None, row_id
    return next(cause for cause in entry["causes"] if cause["code"] == code)


def test_corporate_28_note_claim_that_the_model_falls_between_tax_foundation_and_pwbm_holds():
    """The biden_corporate_28 note says the rate-only score falls between TF and PWBM."""
    row = _scorecard_row("biden_corporate_28")
    assert row["budget_window"] == "FY2025-2034"
    assert -1093.0 <= row["model_10yr_billions"] <= -935.8


def test_corporate_15_note_describes_a_point_of_cut_as_the_calculator_prices_it() -> None:
    """The note says how much more a point of cut costs than a point of rise brings in.

    Until 2026-12-26 it said that both were priced alike, which stopped being true
    when the response began to follow the new rate.
    """
    cut = _scorecard_row("trump_corporate_15")
    rise = _scorecard_row("biden_corporate_28")
    assert cut["scored_window"] == rise["scored_window"]
    ratio = (cut["model_10yr_billions"] / 6) / (-rise["model_10yr_billions"] / 7)

    note = _cause("trump_corporate_15", "base_definition_gap")
    assert f"about {100 * (ratio - 1):.0f} percent more" in note["summary"]

    # Four published totals over FY2025-2034: two of the rise to 28 percent, which
    # set what a point is worth here, and the two ends of this row's range.
    published = [(935.8, 7), (1093.0, 7)] + [
        (cut[end], 6) for end in ("published_range_high_billions", "published_range_low_billions")
    ]
    for total, points in published:
        assert f"${total / points:.1f} billion" in note["share_note"], total


def test_the_two_penn_wharton_gains_notes_no_longer_blame_a_typed_in_amount() -> None:
    """Both rows read the IRS's gains since 2026-12-28, so no cause may say otherwise.

    The amounts by year that the notes give come from the rows' own texts, which
    tests/test_comparison_reasons.py holds against a run.
    """
    for row_id in ("pwbm_39_with_stepup", "pwbm_39_no_stepup"):
        assert "baseline_realizations_billions" not in CAPITAL_GAINS_VALIDATION_SCENARIOS[row_id]
        causes = explanation_for(row_id)["causes"]
        assert "base_definition_gap" not in {cause["code"] for cause in causes}, row_id
        for cause in causes:
            assert "typed in" not in cause["summary"] + (cause["share_note"] or ""), row_id


def test_a_comparison_withdrawn_as_a_repeat_names_the_one_that_stays() -> None:
    """Its note, its ledger row and the option check have to agree."""
    repeats = {
        target.policy_id: target.repeats for target in retired_targets() if target.repeats
    }
    assert repeats == {"cbo_2pp_all_brackets": "cbo2019_opt2_ltcg_qdiv_2pp"}
    noted = {
        row_id
        for row_id, entry in load_miss_explanations()["entries"].items()
        if any(cause["code"] == "repeats_another_row" for cause in entry["causes"])
    }
    assert noted == set(repeats)
    summary = _cause("cbo_2pp_all_brackets", "repeats_another_row")["summary"]
    stays = _scorecard_row("cbo2019_opt2_ltcg_qdiv_2pp")
    record = " ".join(_scorecard_row("cbo_2pp_all_brackets")["known_limitations"])
    for amount in (stays["model_10yr_billions"], stays["official_10yr_billions"]):
        assert f"${-amount:.1f}B" in summary
        assert f"${-amount:.1f}B" in record


def test_baseline_law_and_vintage_are_separate_kinds() -> None:
    """Owner decision 2026-12-12: baseline law is a judgment, baseline vintage is data."""
    assert CAUSE_GAP_KIND["baseline_law"] == "scoring_rules"
    assert CAUSE_GAP_KIND["window_shift"] == "scoring_rules"
    assert CAUSE_GAP_KIND["baseline_vintage"] == "data"
    assert "window_or_baseline_shift" not in MISS_CAUSES
    codes = [
        cause["code"]
        for entry in load_miss_explanations()["entries"].values()
        if entry["status"] == "approved"
        for cause in entry["causes"]
    ]
    # Ten until 2026-12-23, when the notes on amt_repeal_current_law and
    # pl119_21_estate_gift_exemption were approved with five others, and twelve
    # until 2026-12-26, when the note on illustrative_1pp_all was corrected. Thirteen until
    # 2026-12-27, when the gap of cbo2021_opt1_all_rates_1pp closed and its note came out,
    # and twelve until 2026-12-28, when the same happened to illustrative_1pp_all. Six since
    # later that day, when the rows from CBO's older volumes took the wages and incomes that
    # CBO projected at the time: four notes came out, and a fifth names another cause. Five
    # since the 2017 law is worked out on tax returns, when the note on
    # pl119_21_estate_gift_exemption was corrected. Six since 2026-12-29, when the note on
    # biden_corporate_28_fy2022 was approved, and five later that day, when the one on
    # cbo2023_opt37_ltcg_qdiv_2pp lost its cause and became a draft again. Six since
    # 2027-01-02, when the new note on keep_senior_deduction was approved.
    assert codes.count("baseline_vintage") == 6
    # Five until 2026-12-24, when the notes on the steel tariff, on the 2025
    # budget's money for the IRS and on ending the SALT deduction were rewritten. Two until
    # 2026-12-28, when ending the mortgage interest deduction was worked out on today's law
    # and its note came out.
    assert codes.count("baseline_law") == 1
    # Five on 2026-12-24, when the note on extending the 2017 law's AMT relief was
    # rewritten, and six again when the one on extending the 2017 child credit was
    # approved the next day. Five on 2026-12-27, when the note on the 60% China tariff
    # came out, and one later that day, when the one on the 2017 child credit did and the
    # three on the blind tests lost a difference in years that is not there. None since
    # 2026-12-28, when illustrative_1pp_all moved to its own years and its note came out.
    assert codes.count("window_shift") == 0
