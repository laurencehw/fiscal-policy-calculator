"""
The Ask capability gate: uncalibrated engine runs must answer with the
nearest validated benchmark, not with a raw number nobody has checked.

Acceptance criterion from ``planning/redesign/REDESIGN_PLAN.md`` §9.3: a
"score a 25% corporate rate" question comes back within ~2x of the
interpolated official anchors, and never 5x off.

Since the CBO Options battery landed (Phase B), a +4pp corporate request is
*bracketed* by two official scores -- CBO Option 64 at +1pp (-$136B) and
Treasury's 21%->28% at +7pp (-$1,347B) -- so rule 4 in
``fiscal_model/assistant/benchmarks`` interpolates between them (-$741B)
instead of scaling the single 28% anchor through the origin (-$770B). Two real
anchors bracketing the request is the better of the two rules, and the 4%
change leaves the §9.3 criterion comfortably satisfied.
"""

from __future__ import annotations

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.assistant.benchmarks import (
    DIVERGENCE_LIMIT,
    MAX_INCOME_THRESHOLD_FACTOR,
    build_capability_gate,
    candidate_anchors,
    interpolate_from_anchors,
    rate_level_scores_nearby,
)
from fiscal_model.assistant.tools import AssistantTools
from fiscal_model.policies import PolicyType, SpendingPolicy, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer

# Treasury FY2025 Green Book, corporate rate 21% -> 28%.
CORPORATE_28_OFFICIAL = -1347.0
# CBO, Options for Reducing the Deficit: 2025-2034, option 64: 21% -> 22%.
CORPORATE_22_OFFICIAL = -135.7
# CBO, Options for Reducing the Deficit: 2025-2034, option 45, second
# alternative: 2 points in the four highest brackets, which start at $103,350
# for single filers.
CBO_TOP_FOUR_OFFICIAL = -569.5
# +4pp is bracketed by the two, so the gate interpolates rather than scaling.
CORPORATE_25_ANCHORED = CORPORATE_22_OFFICIAL + (
    CORPORATE_28_OFFICIAL - CORPORATE_22_OFFICIAL
) * ((0.04 - 0.01) / (0.07 - 0.01))


@pytest.fixture(scope="module")
def tools() -> AssistantTools:
    scorer = FiscalPolicyScorer()
    return AssistantTools(
        scorer=scorer,
        baseline=scorer.baseline,
        cbo_score_map=CBO_SCORE_MAP,
        presets=PRESET_POLICIES,
        policy_types=PolicyType,
        tax_policy_cls=TaxPolicy,
        spending_policy_cls=SpendingPolicy,
    )


# ---------------------------------------------------------------------------
# Anchor selection and interpolation
# ---------------------------------------------------------------------------


class TestAnchorSelection:
    def test_corporate_increase_anchors_on_the_same_direction_score(self):
        anchors = candidate_anchors("corporate_tax", 0.04)
        assert anchors, "no corporate anchor found"
        # Ordered nearest-first on rate change: +1pp (CBO Option 64) then +7pp.
        assert anchors[0].policy_id == "cbo_opt64_corporate_rate_1pp"
        assert "biden_corporate_28" in {a.policy_id for a in anchors}
        # The 2017 cut runs off a 35% base; it must not be mixed in.
        assert all(a.rate_change > 0 for a in anchors)

    def test_corporate_cut_anchors_on_the_2017_cut(self):
        anchors = candidate_anchors("corporate_tax", -0.05)
        assert anchors[0].policy_id == "tcja_2017_corporate"

    def test_income_anchor_prefers_the_nearest_threshold(self):
        top_four = candidate_anchors("income_tax", 0.02, 150_000)
        all_filers = candidate_anchors("income_tax", 0.01, 0)
        assert [a.policy_id for a in top_four] == ["cbo_opt45_top4_brackets_2pp"]
        assert all_filers[0].income_threshold == 0

    @pytest.mark.parametrize(
        "threshold", [250_000, 400_000, 500_000, 1_000_000, 10_000_000]
    )
    def test_a_far_threshold_is_not_scaled_to_a_high_income_question(self, threshold):
        """No score adds points above these incomes, so there is no anchor.

        Treasury's 39.6% proposal used to be the anchor for every threshold
        above $203K, $10 million included.
        """
        assert candidate_anchors("income_tax", 0.05, threshold) == []

    def test_every_income_anchor_starts_within_the_limit(self):
        for threshold in range(0, 2_000_000, 12_500):
            for anchor in candidate_anchors("income_tax", 0.02, threshold):
                low, high = sorted((anchor.income_threshold or 0.0, float(threshold)))
                assert high == low or high <= low * MAX_INCOME_THRESHOLD_FACTOR * 1.0001

    def test_a_capital_gains_request_keeps_its_anchor_at_any_threshold(self):
        """That path prices the change on ordinary income, so it needs one."""
        for threshold in (0, 400_000, 1_000_000, 5_000_000):
            assert candidate_anchors("capital_gains_tax", 0.05, threshold)

    @pytest.mark.parametrize("threshold", [0, 100_000, 400_000, 1_000_000])
    def test_a_rate_level_is_never_an_anchor(self, threshold):
        """What a level raises depends on the law it was scored against."""
        for anchor in candidate_anchors("income_tax", 0.026, threshold):
            assert anchor.raises_rate_to is None

    def test_a_rate_level_nearby_is_reported_with_its_reason(self):
        (nearby,) = rate_level_scores_nearby("income_tax", 0.026, 400_000)
        assert nearby["policy_id"] == "biden_high_income_tax"
        assert nearby["official_ten_year_billions"] == -245.9
        # The two top rates are read from CBO's schedule, not typed.
        assert "39.6% in 2026, where today's has 37.0%" in nearby["why_not_comparable"]
        assert rate_level_scores_nearby("income_tax", 0.026, 0) == []
        assert rate_level_scores_nearby("income_tax", -0.026, 400_000) == []
        assert rate_level_scores_nearby("corporate_tax", 0.026, 400_000) == []

    def test_unparameterised_family_has_no_anchor(self):
        assert candidate_anchors("estate_tax", 0.05) == []
        assert candidate_anchors("corporate_tax", 0.0) == []

    def test_interpolates_between_two_bracketing_anchors(self):
        anchors = candidate_anchors("corporate_tax", 0.04)
        interp = interpolate_from_anchors(anchors, 0.04)
        assert interp is not None
        assert interp["estimate_ten_year_billions"] == pytest.approx(
            CORPORATE_25_ANCHORED, abs=1.0
        )
        assert "linear interpolation" in interp["method"]
        assert set(interp["anchors_used"]) == {
            "cbo_opt64_corporate_rate_1pp",
            "biden_corporate_28",
        }

    def test_scaling_through_the_origin(self):
        """Outside the anchors' range there is nothing to interpolate between,
        so the nearest anchor is scaled through the origin."""
        anchors = candidate_anchors("corporate_tax", 0.10)
        interp = interpolate_from_anchors(anchors, 0.10)
        assert interp is not None
        assert interp["estimate_ten_year_billions"] == pytest.approx(
            CORPORATE_28_OFFICIAL * (0.10 / 0.07), abs=1.0
        )
        assert "scaling through the origin" in interp["method"]
        assert interp["anchors_used"] == ["biden_corporate_28"]


# ---------------------------------------------------------------------------
# Gate payload
# ---------------------------------------------------------------------------


class TestGatePayload:
    def test_uncalibrated_path_leads_with_the_anchor(self):
        gate = build_capability_gate(
            policy_type="income_tax",
            rate_change=0.02,
            income_threshold=150_000,
            engine_estimate_billions=-649.0,
            calibrated=False,
        )
        assert gate["estimate_basis"] == "official_benchmark_interpolation"
        assert gate["headline_estimate_billions"] == pytest.approx(CBO_TOP_FOUR_OFFICIAL, abs=1.0)
        assert gate["uncalibrated_model_estimate_billions"] == -649.0
        assert gate["official_benchmark_anchors"]
        assert "uncalibrated model estimate" in gate["capability_note"]

    def test_high_income_question_gets_the_calculators_own_figure(self):
        gate = build_capability_gate(
            policy_type="income_tax",
            rate_change=0.026,
            income_threshold=400_000,
            engine_estimate_billions=-418.1,
            calibrated=False,
        )
        assert gate["estimate_basis"] == "uncalibrated_model_only"
        assert gate["headline_estimate_billions"] == -418.1
        assert gate["benchmark_interpolation"] is None
        assert "no official score behind it" in gate["capability_note"]
        assert "why_not_comparable" in gate["capability_note"]
        assert [s["policy_id"] for s in gate["published_scores_not_comparable"]] == [
            "biden_high_income_tax"
        ]

    def test_calibrated_path_keeps_the_module_number_when_it_agrees(self):
        gate = build_capability_gate(
            policy_type="corporate_tax",
            rate_change=0.04,
            income_threshold=0.0,
            engine_estimate_billions=-798.4,
            calibrated=True,
        )
        assert gate["estimate_basis"] == "calibrated_module"
        assert gate["headline_estimate_billions"] == -798.4
        assert gate["engine_vs_anchor_ratio"] < DIVERGENCE_LIMIT

    def test_calibrated_path_defers_to_the_anchor_when_it_diverges(self):
        gate = build_capability_gate(
            policy_type="corporate_tax",
            rate_change=0.04,
            income_threshold=0.0,
            engine_estimate_billions=-4_100.0,  # the old, pre-fix behaviour
            calibrated=True,
        )
        assert gate["estimate_basis"] == "official_benchmark_interpolation"
        assert gate["headline_estimate_billions"] == pytest.approx(
            CORPORATE_25_ANCHORED, abs=1.0
        )
        assert "capability_warning" in gate

    def test_no_anchor_is_labelled_rather_than_invented(self):
        gate = build_capability_gate(
            policy_type="estate_tax",
            rate_change=0.05,
            income_threshold=0.0,
            engine_estimate_billions=-5_000.0,
            calibrated=False,
        )
        assert gate["estimate_basis"] == "uncalibrated_model_only"
        assert gate["official_benchmark_anchors"] == []
        assert gate["benchmark_interpolation"] is None
        assert "no official score" in gate["capability_note"].lower()


# ---------------------------------------------------------------------------
# Tool output shape (the contract the model sees)
# ---------------------------------------------------------------------------


class TestToolOutputShape:
    GATE_KEYS = (
        "estimate_basis",
        "headline_estimate_billions",
        "official_benchmark_anchors",
        "benchmark_interpolation",
        "capability_note",
        "raw_engine_estimate_billions",
    )

    def test_every_scored_hypothetical_carries_the_gate(self, tools):
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Top rate +2pp above 400K",
                "policy_type": "income_tax",
                "rate_change": 0.02,
                "affected_income_threshold": 400_000,
            },
        )
        assert "error" not in result, result
        for key in self.GATE_KEYS:
            assert key in result, f"missing gate key {key!r}"
        assert result["ten_year_deficit_impact_billions"] == (
            result["headline_estimate_billions"]
        )

    def test_corporate_25_percent_is_within_2x_of_the_official_anchors(self, tools):
        """The §9.3 sanity case."""
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Corporate rate to 25%",
                "policy_type": "corporate_tax",
                "rate_change": 0.04,
            },
        )
        assert "error" not in result, result

        headline = result["headline_estimate_billions"]
        anchored = result["benchmark_interpolation"]["estimate_ten_year_billions"]
        assert anchored == pytest.approx(CORPORATE_25_ANCHORED, abs=1.0)

        # Right direction (raises revenue -> reduces the deficit).
        assert headline < 0
        ratio = abs(headline / anchored)
        assert 1 / DIVERGENCE_LIMIT <= ratio <= DIVERGENCE_LIMIT, (
            f"headline ${headline:,.0f}B vs anchor ${anchored:,.0f}B (ratio {ratio:.2f})"
        )

        anchor_names = [a["name"] for a in result["official_benchmark_anchors"]]
        assert any("28%" in name for name in anchor_names), anchor_names

    def test_a_high_income_question_leads_with_the_calculator(self, tools):
        """2.6 points above $400,000 under today's law is not Treasury's 2024
        proposal, so the answer is the calculator's figure, with Treasury's
        beside it and the reason they differ."""
        tools.reset_provenance()
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Restore the 39.6% top rate",
                "policy_type": "income_tax",
                "rate_change": 0.026,
                "affected_income_threshold": 400_000,
            },
        )
        assert result["estimate_basis"] == "uncalibrated_model_only"
        assert result["headline_estimate_billions"] == pytest.approx(
            result["raw_engine_estimate_billions"], abs=0.1
        )
        (treasury,) = result["published_scores_not_comparable"]
        assert treasury["official_ten_year_billions"] == -245.9
        # An answer may cite Treasury's figure, so its source is on record.
        assert any(
            record["publisher"] == "U.S. Treasury"
            for record in tools.provenance[-1]["sources"]
        )

    @pytest.mark.parametrize("ordinary", [True, False])
    def test_the_stated_gap_between_the_two_bases_is_the_models_own(self, tools, ordinary):
        """The note says a surtax on all income scores roughly 1.6x an
        ordinary-rate change at $400,000."""
        estimate = {
            base: tools.dispatch(
                "score_hypothetical_policy",
                {
                    "name": "Two points above 400K",
                    "policy_type": "income_tax",
                    "rate_change": 0.02,
                    "affected_income_threshold": 400_000,
                    "ordinary_income_base": base,
                },
            )
            for base in (True, False)
        }
        ratio = (
            estimate[False]["raw_engine_estimate_billions"]
            / estimate[True]["raw_engine_estimate_billions"]
        )
        assert ratio == pytest.approx(1.6, abs=0.05)
        note = estimate[ordinary]["income_base_note"]
        assert ("roughly 1.6x" if ordinary else "roughly two thirds") in note

    def test_uncalibrated_income_path_quotes_the_cbo_anchor(self, tools):
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Two points above 150K",
                "policy_type": "income_tax",
                "rate_change": 0.02,
                "affected_income_threshold": 150_000,
            },
        )
        assert result["estimate_basis"] == "official_benchmark_interpolation"
        assert result["headline_estimate_billions"] == pytest.approx(CBO_TOP_FOUR_OFFICIAL, abs=1.0)
        # The raw engine run is reported, but explicitly as uncalibrated.
        assert "uncalibrated_model_estimate_billions" in result
        assert result["raw_engine_estimate_billions"] != (
            result["headline_estimate_billions"]
        )
        assert "uncalibrated" in result["scoring_path"]

    def test_provenance_carries_citable_anchor_sources(self, tools):
        tools.reset_provenance()
        tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Corporate rate to 25%",
                "policy_type": "corporate_tax",
                "rate_change": 0.04,
            },
        )
        sources = tools.provenance[-1]["sources"]
        assert sources, "no source records recorded for the scoring tool"
        assert any("Corporate" in record["title"] for record in sources)
        assert any(record["publisher"] for record in sources)
