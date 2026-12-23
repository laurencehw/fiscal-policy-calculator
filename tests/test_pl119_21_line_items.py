"""
P.L. 119-21 line items: the first sourced line-item block in the calibrated tier.

The targets here are individual rows of JCT's JCX-35-25 table, transcribed with
page references into ``fiscal_model/data_files/validation/pl119_21_jct_line_items.csv``.
These tests guard the two things that make that worth more than a rounded
headline figure: the transcription stays internally consistent with the totals
JCT printed, and every transcribed row is either scored or recorded out of scope
with a reason - never silently dropped.

They also pin which rows are tests. The calculator prices the AMT and SALT rows
as enacted, so their gaps mean something. The other six repeat what CBO and JCT
published in 2024 for the same part of the 2017 law, so they report
``carried_from_published`` and count with the tuned rows. If a row moves from one
group to the other, somebody has to say why.

The scoring window is pinned too. JCT's totals cover FY2025-2034; the scorer's
baseline window is what the model sums over, so building it at 2026 would
silently trade JCT's zero-effect 2025 column for a tenth year of effect in 2035.
"""

import pytest

from fiscal_model.tcja import TCJAExtensionPolicy
from fiscal_model.validation.cbo_distributions import CBO_PL119_21_2026
from fiscal_model.validation.provenance import LINE_ITEM
from fiscal_model.validation.specialized_pl119_21 import (
    PL119_21_LINE_ITEMS,
    PL119_21_VINTAGE,
    build_provision_policy,
    describe_line_item_coverage,
    is_carried,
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
    for result in validate_all_pl119_21(verbose=False):
        assert result.model_parameters["provenance"] == LINE_ITEM


def test_only_the_amt_and_salt_rows_are_still_tests():
    """Six rows repeat published amounts and two are priced by a module.

    Neither group is fitted to a JCT row. A carried row still counts with the
    tuned ones, because agreeing with a figure you copied proves nothing.
    """
    results = {r.policy_id: r for r in validate_all_pl119_21(verbose=False)}
    tested = {"pl119_21_amt_exemption", "pl119_21_salt_cap_40k"}
    carried = {
        policy_id
        for policy_id, result in results.items()
        if result.model_parameters["carried_from_published"]
    }
    assert tested <= set(results)
    assert carried == set(results) - tested
    for policy_id in tested:
        assert results[policy_id].model_parameters["calibrated_to_target"] is False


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
    """
    from fiscal_model.validation.specialized_pl119_21 import (
        _POLICY_EFFECTIVE_YEAR,
        _SCORER_START_YEAR,
    )

    assert _SCORER_START_YEAR == 2025
    assert _POLICY_EFFECTIVE_YEAR == 2026
    for result in validate_all_pl119_21(verbose=False):
        assert result.model_parameters["scoring_window"] == "FY2025-2034"
        assert result.model_parameters["policy_effective_year"] == 2026
    # FY2025 is outside every provision's active window, so the first year of
    # the model path must be exactly zero - the column JCT prints as "---".
    for item in mapped_line_items():
        policy = build_provision_policy(item.provision_id)
        assert not policy.is_active(2025), item.provision_id
        assert policy.is_active(2026), item.provision_id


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
    """A carried row extends exactly one part, and no two rows share one."""
    parts = {}
    for item in mapped_line_items():
        policy = build_provision_policy(item.provision_id)
        if not is_carried(item.provision_id):
            assert not isinstance(policy, TCJAExtensionPolicy), item.provision_id
            continue
        extended = [part.key for part in policy.extended_parts()]
        assert len(extended) == 1, f"{item.provision_id} extends {extended}"
        parts[item.provision_id] = extended[0]
    assert len(set(parts.values())) == len(parts) == 6


def test_scoring_an_unmapped_provision_is_refused():
    with pytest.raises(ValueError):
        validate_pl119_21_provision("pl119_21_no_tax_on_tips", verbose=False)
    with pytest.raises(ValueError):
        validate_pl119_21_provision("not_a_provision", verbose=False)


def test_energy_terminations_are_excluded_for_leakage_not_for_a_gap():
    """The reason matters: the climate module *could* score it, and must not."""
    note = _by_id()["pl119_21_energy_credit_terminations"].note
    assert "LEAKAGE" in note
    assert "IRA" in note


def test_senior_deduction_has_no_separate_jct_row():
    """Recorded so nobody goes looking for a line item JCT never printed."""
    note = _by_id()["pl119_21_personal_exemption_termination"].note
    assert "senior deduction" in note


# ── The distributional table ───────────────────────────────────────────────


def test_pl119_21_distributional_benchmark_is_registered():
    from fiscal_model.validation.cbo_distributions import CBO_JCT_BENCHMARKS

    assert CBO_PL119_21_2026 in CBO_JCT_BENCHMARKS
    assert len(CBO_JCT_BENCHMARKS) == 7


def test_pl119_21_distributional_shares_sum_to_minus_one():
    total = sum(row.share_of_total for row in CBO_PL119_21_2026.rows)
    assert total == pytest.approx(-1.0, abs=0.01)


def test_pl119_21_distributional_benchmark_states_its_scope():
    """The benchmark must say it is NOT the law's net distributional effect."""
    notes = CBO_PL119_21_2026.notes
    assert "in-kind" in notes
    assert "-$1,214" in notes or "1,214" in notes


def test_pl119_21_distributional_benchmark_is_mapped():
    from fiscal_model.validation.benchmark_runners import default_model_runner

    result = default_model_runner(CBO_PL119_21_2026)
    assert result is not None, "benchmark is registered but produces no model output"


def test_pl119_21_distributional_comparison_runs():
    from fiscal_model.validation.benchmark_runners import default_model_runner
    from fiscal_model.validation.cbo_distributions import compare_distribution

    comparison = compare_distribution(
        default_model_runner(CBO_PL119_21_2026), CBO_PL119_21_2026
    )
    assert len(comparison.per_group) == 10
    assert comparison.mean_absolute_share_error_pp is not None
    # Observed 3.96pp at the time of writing; the ceiling is deliberately loose
    # because this is a held-out table, not one the engine's shares came from.
    assert comparison.mean_absolute_share_error_pp < 8.0
