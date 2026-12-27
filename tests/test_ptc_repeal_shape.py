"""
What a repeal of IRC section 36B removes — lane W7.

Every figure pinned here is transcribed from a document, and the tests say
which. See ``planning/lanes/W7_ptc_repeal_shape.md``.
"""

from __future__ import annotations

import pytest

from fiscal_model.policies import PolicyType
from fiscal_model.ptc import (
    CBO_OFFSETTING_SHARE,
    PTC_BASELINE_VINTAGE,
    PTC_EXTENSION_GROSS_10YR_BILLIONS,
    PTC_EXTENSION_NET_10YR_BILLIONS,
    PTC_NET_TO_GROSS,
    PremiumTaxCreditPolicy,
    baseline_credit_cost,
    create_extend_enhanced_ptc,
    create_repeal_ptc,
    ptc_baseline_by_fiscal_year,
)
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

# ---------------------------------------------------------------------------
# The transcription
# ---------------------------------------------------------------------------


def test_june_2024_block_reproduces_cbos_printed_window_totals():
    """CBO/JCT pub. 51298 (June 2024) Table 2, report p. 3, FY2025-2034.

    CBO prints $966B of outlays and $176B of revenue reductions. The outlays
    column sums exactly; the revenue column sums to 177 against a printed 176,
    which is CBO's rounding to the billion and is recorded in the data file's
    own header.
    """
    rows = ptc_baseline_by_fiscal_year("cbo_jun_2024")
    window = [row for row in rows if 2025 <= row[0] <= 2034]

    assert len(window) == 10
    assert sum(row[1] for row in window) == pytest.approx(966.0)
    assert sum(row[2] for row in window) == pytest.approx(177.0)
    assert abs(sum(row[2] for row in window) - 176.0) <= 1.0


def test_february_2026_block_reproduces_cbos_printed_window_totals():
    """CBO/JCT pub. 51298 (February 2026) Table 2, page 4 of 5, FY2027-2036.

    CBO prints $878B of outlays and $103B of revenue reductions over its own
    stated 2027-2036 column. Both sums land within CBO's rounding.
    """
    rows = ptc_baseline_by_fiscal_year("cbo_feb_2026")
    window = [row for row in rows if 2027 <= row[0] <= 2036]

    assert len(window) == 10
    assert abs(sum(row[1] for row in window) - 878.0) <= 2.0
    assert abs(sum(row[2] for row in window) - 103.0) <= 1.0


def test_the_two_vintages_are_different_shapes_not_two_speeds():
    """The enhancement lapsed at the end of calendar 2025, and the table prices it.

    On the February 2026 vintage the credit's two legs fall from $105B in FY2026
    to $74B in FY2028 and do not regain the FY2026 level until FY2033. A 4%/yr
    ramp — which is what the module used before this lane — cannot express that.
    """
    assert baseline_credit_cost(2026, "cbo_feb_2026") == pytest.approx(105.0)
    assert baseline_credit_cost(2027, "cbo_feb_2026") == pytest.approx(78.0)
    assert baseline_credit_cost(2028, "cbo_feb_2026") == pytest.approx(74.0)
    assert baseline_credit_cost(2032, "cbo_feb_2026") < 105.0
    assert baseline_credit_cost(2033, "cbo_feb_2026") >= 105.0

    # The June 2024 vintage still has FY2025 — the last full year of the
    # enhancement — inside its window, and even there the credit does not
    # exceed its FY2025 level again until the last year of the window.
    assert baseline_credit_cost(2025, "cbo_jun_2024") == pytest.approx(129.0)
    assert baseline_credit_cost(2027, "cbo_jun_2024") == pytest.approx(101.0)
    assert max(
        baseline_credit_cost(year, "cbo_jun_2024") for year in range(2026, 2034)
    ) < 129.0
    assert baseline_credit_cost(2034, "cbo_jun_2024") == pytest.approx(130.0)


def test_an_untranscribed_vintage_raises_rather_than_falling_back():
    with pytest.raises(KeyError, match="cbo_jan_2025"):
        ptc_baseline_by_fiscal_year("cbo_jan_2025")


def test_extrapolation_holds_the_level_below_and_continues_growth_above():
    """Asymmetric on purpose: the early years carry a policy cliff.

    Continuing FY2026 -> FY2027's -26% backwards would invent a FY2025 credit of
    about $141B where CBO prints $111B of outlays alone. The late years grow
    smoothly, so the last observed rate is continued there — the rule
    ``payroll.covered_earnings`` and ``corporate.cbo_corporate_receipts`` use.
    """
    first = baseline_credit_cost(2026, "cbo_feb_2026")
    assert baseline_credit_cost(2025, "cbo_feb_2026") == pytest.approx(first)
    assert baseline_credit_cost(2019, "cbo_feb_2026") == pytest.approx(first)

    last = baseline_credit_cost(2036, "cbo_feb_2026")
    penultimate = baseline_credit_cost(2035, "cbo_feb_2026")
    growth = last / penultimate
    assert baseline_credit_cost(2037, "cbo_feb_2026") == pytest.approx(last * growth)
    assert growth > 1.0


# ---------------------------------------------------------------------------
# The offsetting-effects ratio
# ---------------------------------------------------------------------------


def test_the_offsetting_share_is_cbos_own_published_net_to_gross():
    """CBO/JCT pub. 60437 (24 June 2024), report p. 3, FY2025-2034.

    "$335 billion ... reflects an estimated $415 billion increase in the cost of
    the premium tax credit ... net of an offsetting increase in revenues."
    """
    assert PTC_EXTENSION_NET_10YR_BILLIONS == 335.0
    assert PTC_EXTENSION_GROSS_10YR_BILLIONS == 415.0
    assert PTC_NET_TO_GROSS == pytest.approx(335.0 / 415.0)
    assert CBO_OFFSETTING_SHARE == pytest.approx(0.192771, abs=1e-6)


def test_the_sourced_offset_supersedes_the_two_unsourced_knobs():
    policy = PremiumTaxCreditPolicy(
        name="Repeal",
        description="Repeal",
        policy_type=PolicyType.TAX_CREDIT,
        repeal_ptc=True,
        # Both would otherwise fire; the sourced share is the whole response.
        coverage_elasticity=0.3,
        adverse_selection_factor=0.1,
        coverage_offset_share=CBO_OFFSETTING_SHARE,
    )

    assert policy.estimate_behavioral_offset(100.0) == pytest.approx(19.2771, abs=1e-3)


def test_the_offset_still_carries_the_static_effects_sign():
    """The contract ``tests/test_offset_sign_contract.py`` enforces module-wide.

    ``scoring_engine`` books ``deficit = -revenue + behavioural``, so a
    same-signed offset erodes the revenue change in both directions.
    """
    policy = create_repeal_ptc()

    assert policy.estimate_behavioral_offset(100.0) > 0.0
    assert policy.estimate_behavioral_offset(-100.0) < 0.0
    assert policy.estimate_behavioral_offset(0.0) == 0.0


def test_no_factory_but_the_repeal_carries_a_coverage_offset_share():
    """Everything else in the module keeps the paths it had.

    Lane HSD/H11 moved the repeal from the transferred ratio to the priced
    composition, so the explicit override field is now ``None`` on the factory
    and the share is resolved from the policy's own window.
    """
    repeal = create_repeal_ptc()
    assert repeal.coverage_offset_share is None
    assert repeal.use_coverage_composition is True
    assert repeal.resolved_offset_share() == pytest.approx(0.123211, abs=1e-6)

    extension = create_extend_enhanced_ptc()
    assert extension.coverage_offset_share is None
    assert extension.use_coverage_composition is False
    assert extension.resolved_offset_share() is None


# ---------------------------------------------------------------------------
# The score
# ---------------------------------------------------------------------------


def test_the_repeal_factory_carries_no_fitted_annual():
    """83.0 was 1100 / (1.10 x sum of 1.04^t) — the target run backwards."""
    policy = create_repeal_ptc()

    assert policy.annual_revenue_change_billions is None
    assert policy.uses_baseline_credit_path() is True
    assert policy.baseline_vintage == PTC_BASELINE_VINTAGE


def test_the_engine_asks_for_the_year_and_does_not_regrow_the_path():
    """The static path must be CBO's cells, not CBO's cells compounded at 4%."""
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    result = scorer.score_policy(create_repeal_ptc(), dynamic=False)

    expected = [
        baseline_credit_cost(year, "cbo_feb_2026") for year in range(2026, 2036)
    ]
    assert list(result.static_revenue_effect) == pytest.approx(expected)
    assert sum(expected) == pytest.approx(959.0)


def test_the_shipped_repeal_score_is_the_path_net_of_the_priced_channels():
    """Was ``-959.0 * PTC_NET_TO_GROSS`` until lane HSD/H11.

    The share is no longer transferred: it is the priced offsetting effects of
    the coverage change this repeal causes, over the credit's own cost on the
    same window. 12.32% on February 2026 over FY2026-2035, against the
    transferred 19.28%.
    """
    from fiscal_model.ptc import repeal_offsetting_share

    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    result = scorer.score_policy(create_repeal_ptc(), dynamic=False)

    share = repeal_offsetting_share(2026, 10, "cbo_feb_2026")
    assert share == pytest.approx(0.123211, abs=1e-6)
    assert float(result.total_10_year_cost) == pytest.approx(-840.84, abs=0.05)
    assert float(result.total_10_year_cost) == pytest.approx(
        -959.0 * (1.0 - share), abs=0.05
    )


def test_the_june_2024_vintage_reproduces_what_the_target_is_a_rounding_of():
    """The lane's own falsification material, pinned so it cannot rot.

    Scored on the vintage and window the carried -$1,100B came from, and with no
    coverage response, the mechanism returns $1,143B — 0.09% from the $1,142B
    PR #122 traced in pub. 51298 Table 2. That is not a validation of the model:
    it is the demonstration that the target is a baseline projection, which is
    why ``benchmark_sources.py`` still declines to adopt it.
    """
    rows = ptc_baseline_by_fiscal_year("cbo_jun_2024")
    gross = sum(row[1] + row[2] for row in rows if 2025 <= row[0] <= 2034)

    assert gross == pytest.approx(1143.0)
    assert abs(gross - 1142.0) / 1142.0 < 0.001

    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=False)
    result = scorer.score_policy(
        create_repeal_ptc(start_year=2025, baseline_vintage="cbo_jun_2024"),
        dynamic=False,
    )
    assert float(result.total_10_year_cost) == pytest.approx(-986.49, abs=0.05)

    # And the falsification test itself: with no coverage response at all, on
    # the target's own vintage and window, the mechanism returns the $1,143B the
    # carried -$1,100B is a rounding of. That must not move under any lane that
    # touches only the coverage response.
    gross_only = create_repeal_ptc(start_year=2025, baseline_vintage="cbo_jun_2024")
    gross_only.coverage_offset_share = 0.0
    demonstration = scorer.score_policy(gross_only, dynamic=False)
    assert float(demonstration.total_10_year_cost) == pytest.approx(-1143.0, abs=0.01)


def test_the_extension_benchmark_is_untouched_by_this_lane():
    """No derived path, and no movement. §1.5 of the lane says why: the only
    published quantity that would drive one is CBO's own score of that same
    policy, which is its target."""
    policy = create_extend_enhanced_ptc()
    assert policy.annual_revenue_change_billions == pytest.approx(-30.5)
    assert policy.uses_baseline_credit_path() is False

    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    result = scorer.score_policy(policy, dynamic=False)
    assert float(result.total_10_year_cost) == pytest.approx(365.7416, abs=0.01)  # lane REVIEW-5: CBO's GDP path, not a flat 4%


# ---------------------------------------------------------------------------
# The Decision 6 caption
# ---------------------------------------------------------------------------


def test_the_caption_carries_the_scored_figures_and_both_documents():
    """Computed from the result, so it cannot drift from the number above it."""
    from fiscal_model.ui.tabs.results_summary import ptc_repeal_baseline_caption

    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    policy = create_repeal_ptc()
    result = scorer.score_policy(policy, dynamic=False)
    note = ptc_repeal_baseline_caption(policy, result)

    assert "959B" in note  # the gross path over the scored window
    assert "841B" in note  # the score above the caption
    assert "74B" in note  # the trough, after the enhancement lapses
    assert "12.3%" in note  # the share priced from this repeal's own coverage
    assert "11.1M" in note  # the subsidized enrolment it is priced against
    assert "2,970" in note  # the employment-based rate
    assert "4,200" in note  # the Medicaid and CHIP rate
    assert "19.3%" in note  # what it netted before, named as history
    assert "51298" in note
    assert "60437" in note
    assert "FY2026-FY2035" in note


def test_the_caption_stays_silent_on_every_other_preset():
    """A note that appears everywhere explains nothing.

    Exactly one shipped preset moved, so exactly one carries this caption. The
    extension routes through the untouched factory and scores to the cent what
    it scored before, so it says nothing.
    """
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.preset_handler import create_policy_from_preset
    from fiscal_model.ui.tabs.results_summary import ptc_repeal_baseline_caption

    scorer = FiscalPolicyScorer(use_real_data=False)
    captioned = []
    for label, data in PRESET_POLICIES.items():
        policy = create_policy_from_preset(data)
        if policy is None:
            continue
        result = scorer.score_policy(policy, dynamic=False, include_uncertainty=False)
        if ptc_repeal_baseline_caption(policy, result):
            captioned.append(label)

    assert len(captioned) == 1, captioned
    assert "Repeal ACA Premium Credits" in captioned[0]
