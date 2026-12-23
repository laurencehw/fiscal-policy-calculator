"""
Regression tests that score key policies and verify they match
CBO/JCT estimates within tolerance.

Uses FiscalPolicyScorer(use_real_data=False) for consistency across
environments (avoids dependency on external data files).

These are *calibrated reference policies* (the green-tier core), so the bands
are tight — roughly ±5% around the known-good fallback-data output — to catch
silent drift. NOTE: the fallback-data scores differ from the real-data
calibration figures quoted in CLAUDE.md (e.g. TCJA scores ~$4,060B here vs the
~$4,580B real-data figure); these tests lock the reproducible offline value, not
the headline calibration number. Genuinely out-of-sample scenarios keep wider
bands elsewhere (see test_cold_holdout.py).
"""

import pytest

from fiscal_model.amt import create_repeal_corporate_amt
from fiscal_model.corporate import create_biden_corporate_rate_only
from fiscal_model.credits import create_biden_ctc_2021
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tcja import create_tcja_extension


@pytest.fixture
def scorer():
    """Create a scorer with fallback data for consistent results."""
    return FiscalPolicyScorer(use_real_data=False)


class TestTCJAExtensionCBORange:
    """The 2017-law extension repeats CBO's published path for the same parts.

    CBO's total for the individual and estate provisions is $3,423B over
    2025-2034. The proposal starts in 2026, so the $7B CBO books in 2025 is not
    in the score.
    """

    def test_tcja_extension_cbo_range(self, scorer):
        policy = create_tcja_extension(extend_all=True)
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost == pytest.approx(3_423.0 - 7.0, abs=0.5)

    def test_tcja_extension_is_positive_cost(self, scorer):
        """TCJA extension increases the deficit (positive cost)."""
        policy = create_tcja_extension(extend_all=True)
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost > 0, (
            "TCJA extension should increase the deficit"
        )

    def test_tcja_extension_annual_costs_grow(self, scorer):
        """Annual costs should generally increase over the 10-year window."""
        policy = create_tcja_extension(extend_all=True)
        result = scorer.score_policy(policy)
        # First year cost should be less than last year cost
        assert result.final_deficit_effect[0] < result.final_deficit_effect[-1], (
            "TCJA annual costs should grow over time"
        )


class TestBidenCorporateRateCBORange:
    """Biden corporate rate increase 21->28% on the app default.

    The band moved on 2026-09-11 when ``CORPORATE_APP_MODE`` flipped
    ``reported`` -> ``derived`` (``planning/lanes/R5_h3b_corporate.md``): the
    factory's default mode now prices the rate change against CBO's own
    projected corporate receipts path rather than the fitted profits aggregate,
    so the fallback-data regression value went **-$1,397B -> -$1,293B**. The
    credit-factor lane then scaled the rate channel so a +1pp step matches the
    mean implied share of Tax Foundation and PWBM, the two rate-only houses no
    scorecard row targets (JCT Options held out), taking the same factory
    **-$1,293B -> -$955B** (``planning/lanes/BET2_corporate_credit_factor.md``).
    On 2026-12-23 the default receipts moved from CBO's February 2024 projection
    to its February 2026 one, taking it **-$955B -> -$881B**
    (``planning/lanes/REVIEW_corporate_receipts.md``). The band keeps its old
    relative width (~±5%) around the new centre. The February 2024 figure has
    its own test below, and the ``reported`` one is pinned in
    ``tests/test_corporate_derived.py::test_reported_mode_pins``, so all three
    remain checkable.
    """

    def test_biden_corporate_cbo_range(self, scorer):
        policy = create_biden_corporate_rate_only()
        result = scorer.score_policy(policy)
        total = result.total_10_year_cost
        # Revenue raiser: total_10_year_cost should be negative (reduces deficit)
        assert -925 <= total <= -837, (
            f"Biden corporate {total:.0f}B outside regression band [-925, -837]"
        )

    def test_on_the_february_2024_receipts(self, scorer):
        """The older comparison rows still name this edition."""
        policy = create_biden_corporate_rate_only(receipts_vintage="cbo_feb_2024")
        total = scorer.score_policy(policy).total_10_year_cost
        assert -1005 <= total <= -905, (
            f"Biden corporate {total:.0f}B outside regression band [-1005, -905]"
        )

    def test_biden_corporate_reduces_deficit(self, scorer):
        """Raising corporate rate should reduce the deficit (negative cost)."""
        policy = create_biden_corporate_rate_only()
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost < 0, (
            "Corporate rate increase should reduce the deficit"
        )


class TestBidenCTC2021CBORange:
    """Biden CTC 2021 (ARP-style permanent; fallback-data regression value ~$1,600B)."""

    def test_biden_ctc_cbo_range(self, scorer):
        policy = create_biden_ctc_2021()
        result = scorer.score_policy(policy)
        total = result.total_10_year_cost
        # Window-average annual calibration (no growth/behavioral double-count).
        assert 1520 <= total <= 1680, (
            f"Biden CTC {total:.0f}B outside regression band [1520, 1680]"
        )

    def test_biden_ctc_increases_deficit(self, scorer):
        """CTC expansion should increase the deficit (positive cost)."""
        policy = create_biden_ctc_2021()
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost > 0, (
            "CTC expansion should increase the deficit"
        )


class TestRepealCorporateAMTCBORange:
    """Repealing corporate AMT (fallback-data regression value ~$220B)."""

    def test_repeal_corporate_amt_cbo_range(self, scorer):
        policy = create_repeal_corporate_amt()
        result = scorer.score_policy(policy)
        total = result.total_10_year_cost
        assert 210 <= total <= 232, (
            f"Repeal corporate AMT {total:.0f}B outside regression band [210, 232]"
        )

    def test_repeal_corporate_amt_increases_deficit(self, scorer):
        """Repealing corporate AMT should increase the deficit."""
        policy = create_repeal_corporate_amt()
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost > 0, (
            "Repealing corporate AMT should increase the deficit"
        )
