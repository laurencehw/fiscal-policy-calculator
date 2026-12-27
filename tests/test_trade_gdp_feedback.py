"""What the economic view gets from a tariff: its net receipts, as from every other tax.

Until 27 December 2026 the tariff module also reported an economic effect of its own, from
the whole rise in prices. That figure is gone, and the view is the only one the site gives.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model.dynamic_view import build_macro_scenario, run_dynamic_view
from fiscal_model.models.macro_adapter import policy_to_scenario
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.trade import create_all_imports_2_points, create_end_tariffs_since_2025


def _scored(policy):
    policy.start_year = 2026
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    return policy, scorer.score_policy(policy, dynamic=False)


@pytest.mark.parametrize(
    "policy",
    [
        create_all_imports_2_points(),
        create_end_tariffs_since_2025(),
        TaxPolicy(
            name="Test tax",
            description="Test",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
            affected_income_threshold=400_000,
        ),
    ],
    ids=["tariff", "ended-tariffs", "income-tax"],
)
def test_the_model_gets_the_net_receipts(policy):
    policy, result = _scored(policy)
    for scenario in (
        build_macro_scenario(policy, result, False),
        policy_to_scenario(policy, result),
    ):
        np.testing.assert_allclose(scenario.receipts_change, -result.final_deficit_effect)
        assert not scenario.outlays_change.any()


def test_a_tariff_and_its_end_push_the_economy_in_opposite_directions():
    feedback = {}
    for factory in (create_all_imports_2_points, create_end_tariffs_since_2025):
        policy, result = _scored(factory())
        view, _ = run_dynamic_view(policy, result)
        assert view.conventional == pytest.approx(float(result.final_deficit_effect.sum()))
        feedback[factory] = view.feedback
    assert feedback[create_all_imports_2_points] < 0 < feedback[create_end_tariffs_since_2025]
