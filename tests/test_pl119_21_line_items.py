"""
P.L. 119-21 line items: the first sourced line-item block in the calibrated tier.

The targets here are individual rows of JCT's JCX-35-25 table, transcribed with
page references into ``fiscal_model/data_files/validation/pl119_21_jct_line_items.csv``.
These tests guard the two things that make that worth more than a rounded
headline figure: the transcription stays internally consistent with the totals
JCT printed, and every transcribed row is either scored or recorded out of scope
with a reason - never silently dropped.

They also pin that every row is a test. The calculator prices each one with the law's
own amounts, so its gap means something. Until December 2026 six of them repeated what
CBO and JCT had published in 2024 for the same part of the 2017 law.

The scoring window is pinned too. JCT's totals cover FY2025-2034; the scorer's
baseline window is what the model sums over, so building it at 2026 would
silently trade JCT's zero-effect 2025 column for a tenth year of effect in 2035.
"""

import pytest

from fiscal_model import FiscalPolicyScorer
from fiscal_model.law_of_2017 import JOINT_COMMITTEE_ORDER
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.law_of_2025_lines import (
    EnactedEstateExemption,
    EnactedGiftFloor,
    EnactedIncomeTaxPart,
)
from fiscal_model.validation.provenance import LINE_ITEM, LINE_ITEM_DIFFERS
from fiscal_model.validation.specialized_pl119_21 import (
    PL119_21_LINE_ITEMS,
    PL119_21_VINTAGE,
    build_provision_policy,
    describe_line_item_coverage,
    mapped_line_items,
    out_of_scope_line_items,
    reference_line_items,
    validate_all_pl119_21,
    validate_pl119_21_provision,
)


def _by_id():
    return {item.provision_id: item for item in PL119_21_LINE_ITEMS}


# ── The transcription ──────────────────────────────────────────────────────


def test_csv_loaded():
    assert PL119_21_LINE_ITEMS, "pl119_21_jct_line_items.csv failed to load"


def test_every_row_is_accounted_for():
    coverage = describe_line_item_coverage()
    assert coverage["unaccounted"] == []
    assert coverage["total"] == (
        len(coverage["mapped"])
        + len(coverage["out_of_scope"])
        + len(coverage["reference"])
    )


def test_every_row_carries_a_page_reference():
    for item in PL119_21_LINE_ITEMS:
        assert 1 <= item.pdf_page <= 10, item.provision_id


def test_out_of_scope_rows_state_a_reason():
    for item in out_of_scope_line_items():
        assert item.note.strip(), f"{item.provision_id} is out of scope with no reason"


def test_mapped_rows_name_a_module_path():
    for item in mapped_line_items():
        assert item.module_path.startswith("fiscal_model."), item.provision_id


def test_deficit_effect_is_the_negated_revenue_effect():
    """The two sign conventions must never drift apart."""
    for item in PL119_21_LINE_ITEMS:
        expected = -item.revenue_effect_2025_34_millions / 1000.0
        assert item.deficit_effect_10yr_billions == pytest.approx(expected, abs=1e-3)


def test_net_total_matches_cbos_companion_estimate():
    """JCT's net total should be CBO's '$4.5 trillion decrease in revenues'.

    CBO publication 61570 puts P.L. 119-21's revenue effect at -$4.5T over
    2025-2034. JCX-35-25's own NET TOTAL is -$4,474,972M. If the transcription
    of the net total drifts, this catches it.
    """
    net = _by_id()["pl119_21_net_total"]
    assert net.revenue_effect_2025_34_millions == -4_474_972
    assert net.deficit_effect_10yr_billions == pytest.approx(4474.972, abs=0.01)


def test_chapter_5_subtotals_reconcile():
    """Subchapter A terminations plus subchapter B must equal the chapter total.

    The subchapter A figure is the only transcribed number JCT does not print
    (it is the sum of the subchapter's 15 rows), so it is the one most worth
    cross-checking.
    """
    items = _by_id()
    subchapter_a = items[
        "pl119_21_energy_credit_terminations"
    ].revenue_effect_2025_34_millions
    chapter_5 = items["pl119_21_chapter_5_total"].revenue_effect_2025_34_millions
    subchapter_b = chapter_5 - subchapter_a
    # Subchapter B (clean fuel production, carbon sequestration, IDCs, PTP
    # qualifying income, dyed fuel) sums to -43,573M in the printed table.
    assert subchapter_b == pytest.approx(-43_573, abs=5)


def test_reference_rows_are_never_scored():
    scored = {r.policy_id for r in validate_all_pl119_21(verbose=False)}
    for item in reference_line_items():
        assert item.provision_id not in scored
    for item in out_of_scope_line_items():
        assert item.provision_id not in scored


# ── The runner ─────────────────────────────────────────────────────────────


def test_all_mapped_provisions_score():
    results = validate_all_pl119_21(verbose=False)
    assert len(results) == len(mapped_line_items())
    assert all(r.accuracy_rating != "Error" for r in results)


def test_entries_declare_line_item_provenance():
    """Every target is a printed row, and one of them covers something a little different.

    The one for business income also has a smallest deduction of $400 and a wider range in
    which the deduction phases out. The AMT's row was the other one while the calculator
    priced the relief alone.
    """
    labels = {r.policy_id: r.model_parameters["provenance"] for r in validate_all_pl119_21(verbose=False)}
    assert labels.pop("pl119_21_qbi_199a") == LINE_ITEM_DIFFERS
    assert set(labels.values()) == {LINE_ITEM}


def test_every_row_is_priced_and_none_repeats_a_published_amount():
    """Agreeing with a figure you copied proves nothing, so no row may go back to that."""
    results = validate_all_pl119_21(verbose=False)
    assert len(results) == 10
    for result in results:
        assert not result.model_parameters.get("carried_from_published"), result.policy_id
        assert result.model_parameters["calibrated_to_target"] is False, result.policy_id


def test_entries_are_scored_on_the_january_2025_vintage():
    """CBO measured P.L. 119-21 against its January 2025 baseline."""
    assert PL119_21_VINTAGE.value == "cbo_jan_2025"
    for result in validate_all_pl119_21(verbose=False):
        assert result.model_parameters["scoring_vintage"] == "cbo_jan_2025"


def test_entries_are_scored_over_jcts_own_window():
    """The scorer's baseline window must be JCT's FY2025-2034, not FY2026-2035.

    ``ScoringResult.total_10_year_cost`` sums over the *baseline* years, and the
    policy only contributes in years where ``Policy.is_active()``. Building the
    scorer at 2026 would silently trade JCT's zero-effect 2025 column for a
    tenth year of effect in 2035 and inflate every row in the block.

    The estate tax exemption changes in 2026, and the floor under gifts starts then. The other
    parts are measured from tax year 2025, when some of the law's amounts start.
    """
    from fiscal_model.validation.specialized_pl119_21 import _SCORER_START_YEAR

    assert _SCORER_START_YEAR == 2025
    start_in_2026 = {"pl119_21_estate_gift_exemption", "pl119_21_gift_floor"}
    for result in validate_all_pl119_21(verbose=False):
        assert result.model_parameters["scoring_window"] == "FY2025-2034"
        assert result.model_parameters["policy_effective_year"] == (
            2026 if result.policy_id in start_in_2026 else 2025
        )
    # For these two FY2025 is outside the active window, so the first year of the model
    # path must be exactly zero - the column JCT prints as "---".
    for item in mapped_line_items():
        policy = build_provision_policy(item.provision_id)
        starts_in_2025 = item.provision_id not in start_in_2026
        assert policy.is_active(2025) is starts_in_2025, item.provision_id
        assert policy.is_active(2026), item.provision_id


def test_what_the_law_changed_for_2025_and_what_it_only_kept():
    """Its deduction, its child credit and its deduction for older people start with 2025.

    The rates, the end of the exemptions and the deduction for business income were in force
    anyway. The money for 2025 comes back with the returns that are filed in 2026.
    """
    changed = {
        "pl119_21_standard_deduction",
        "pl119_21_personal_exemption_termination",
        "pl119_21_child_tax_credit",
    }
    for item in mapped_line_items():
        policy = build_provision_policy(item.provision_id)
        if isinstance(policy, EnactedIncomeTaxPart):
            (part,) = policy.timed_parts(2025, 0.0, 0.0)
            assert (part.static < 0) is (item.provision_id in changed), item.provision_id
            assert part.static == 0.0 or part.arrival.share == 0.0, item.provision_id


def test_entries_carry_a_jct_page_reference():
    for result in validate_all_pl119_21(verbose=False):
        assert result.model_parameters["jct_document"] == "JCX-35-25"
        assert result.model_parameters["jct_pdf_page"] >= 1


def test_every_scored_provision_has_a_known_limitation():
    """A miss without a stated structural cause is an unexplained miss."""
    for result in validate_all_pl119_21(verbose=False):
        assert result.known_limitations, result.policy_id


def test_directions_match_jct():
    """A provision that JCT scores as a cost must not be modelled as a saving."""
    for result in validate_all_pl119_21(verbose=False):
        assert result.direction_match, (
            f"{result.policy_id}: model {result.model_10yr:+.1f} has the opposite "
            f"sign to JCT's {result.official_10yr:+.1f}"
        )


def test_each_row_is_one_part_of_the_law():
    """Each part in the Committee's order has one row. The estate tax and the floor under gifts
    have rows of their own."""
    policies = [build_provision_policy(item.provision_id) for item in mapped_line_items()]
    parts = [policy.part for policy in policies if isinstance(policy, EnactedIncomeTaxPart)]
    assert sorted(parts) == sorted(JOINT_COMMITTEE_ORDER)
    for alone in (EnactedEstateExemption, EnactedGiftFloor):
        assert sum(isinstance(policy, alone) for policy in policies) == 1


#: JCX-35-25, chapter 4, item C.5, page 4: revenue in fiscal 2026 to 2034, in billions of dollars.
FLOOR_UNDER_GIFTS = (1.346, 7.083, 7.212, 7.364, 7.568, 7.791, 8.017, 8.238, 8.488)


def test_the_floor_under_gifts_is_close_because_two_gaps_cancel():
    """The comparison says so, on the Audit page and in docs/VALIDATION.md."""
    item = _by_id()["pl119_21_gift_floor"]
    assert sum(FLOOR_UNDER_GIFTS) * 1e3 == pytest.approx(item.revenue_effect_2025_34_millions, abs=1)
    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=False)
    scored = scorer.score_policy(build_provision_policy(item.provision_id))
    ours = [-float(effect) for effect in scored.final_deficit_effect][1:]
    assert sum(ours) == pytest.approx(62.4, abs=0.05)
    early = sum(ours[:4]) / sum(FLOOR_UNDER_GIFTS[:4]) - 1
    late = sum(ours[4:]) / sum(FLOOR_UNDER_GIFTS[4:]) - 1
    assert (
        f"The calculator is {early:.0%} higher than the Joint Committee for fiscal 2026 to 2029 "
        f"and {-late:.0%} lower for 2030 to 2034"
    ) in source_for(item.provision_id).offsetting_gaps


def test_the_line_that_sets_an_input_is_never_scored():
    """The deduction for people who do not itemize costs in fiscal 2027 what JCT says it does."""
    item = _by_id()["pl119_21_gifts_without_itemizing"]
    assert item.mapping_status == "out_of_scope"
    assert "GIFTS_COST" in item.note


def test_scoring_an_unmapped_provision_is_refused():
    with pytest.raises(ValueError):
        validate_pl119_21_provision("pl119_21_no_tax_on_tips", verbose=False)
    with pytest.raises(ValueError):
        validate_pl119_21_provision("not_a_provision", verbose=False)


def test_the_energy_terminations_say_why_they_are_not_scored_here():
    """``climate.py`` has each credit's yearly cost, and not the law's dates and steps."""
    note = _by_id()["pl119_21_energy_credit_terminations"].note
    assert "different dates" in note
    assert "repeal_ev_credits" in note
    for item in ("pl119_21_clean_vehicle_credit", "pl119_21_commercial_clean_vehicles_credit"):
        assert "repeal_ev_credits" in _by_id()[item].note, item


def test_senior_deduction_has_no_separate_jct_row():
    """Recorded so nobody goes looking for a line item JCT never printed."""
    note = _by_id()["pl119_21_personal_exemption_termination"].note
    assert "senior deduction" in note
