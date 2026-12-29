"""
Performance benchmarks — ensure all preset policies score within acceptable time.
"""
import time

import pytest

from fiscal_model import FiscalPolicyScorer
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.preset_handler import create_policy_from_preset


class TestScoringPerformance:
    """Verify that policy scoring completes within acceptable time bounds."""

    @pytest.fixture
    def scorer(self):
        return FiscalPolicyScorer(use_real_data=False)

    def test_all_presets_score_under_2s_total(self, scorer):
        """All preset policies combined should score in under 2 seconds.

        That is once the taxes of every household are worked out for the pages that need
        them, which the engine then keeps. The first run does that and isn't timed: how long
        it takes depends on what ran before it.
        """

        def score_all() -> int:
            scored = 0
            for name, preset_data in PRESET_POLICIES.items():
                if name == "Custom Policy":
                    continue
                policy = create_policy_from_preset(preset_data)
                if policy is not None:
                    scorer.score_policy(policy)
                    scored += 1
            return scored

        score_all()
        start = time.perf_counter()
        scored = score_all()
        elapsed = time.perf_counter() - start
        assert elapsed < 2.0, f"Scoring {scored} presets took {elapsed:.2f}s (limit: 2.0s)"

    def test_single_policy_under_100ms(self, scorer):
        """A single simple tax policy should score in under 100ms.

        The first score in a process also reads the tables, once. Which test pays for that
        depends on how the files are spread over the workers, so it stays out of the time.
        """
        from fiscal_model import PolicyType, TaxPolicy

        policy = TaxPolicy(
            name="Test",
            description="test",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
            affected_income_threshold=400_000,
        )
        scorer.score_policy(policy)

        start = time.perf_counter()
        scorer.score_policy(policy)
        elapsed = time.perf_counter() - start

        assert elapsed < 0.1, (
            f"Single policy took {elapsed:.3f}s (limit: 0.1s)"
        )

    def test_the_view_with_economic_feedback_under_200ms(self, scorer):
        """Once the household file is read, the view adds next to nothing."""
        from fiscal_model import PolicyType, TaxPolicy
        from fiscal_model.dynamic_view import run_dynamic_view

        policy = TaxPolicy(
            name="Test",
            description="test",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
            affected_income_threshold=400_000,
        )

        result = scorer.score_policy(policy)
        run_dynamic_view(policy, result)

        start = time.perf_counter()
        run_dynamic_view(policy, result)
        elapsed = time.perf_counter() - start

        assert elapsed < 0.2, f"The view took {elapsed:.3f}s (limit: 0.2s)"
