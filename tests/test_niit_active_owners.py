"""The net investment income tax on active owners' profits (lane REVIEW-typed-in-pages).

The calculator cannot tell which owners work in their business, so it repeats CBO's
December 2026 estimate year by year. These tests hold the transcription to the totals CBO
prints and the score to the transcription.
"""

from __future__ import annotations

import pytest

from fiscal_model.payroll import (
    PayrollTaxPolicy,
    create_expand_niit,
    estimate_payroll_revenue,
    niit_on_active_owners,
    published_niit_on_active_owners,
)
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer


def _policy(**changes) -> PayrollTaxPolicy:
    return PayrollTaxPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.PAYROLL_TAX,
        expand_niit_to_passthrough=True,
        **changes,
    )


def _score(start_year: int):
    return FiscalPolicyScorer(start_year=start_year, use_real_data=False).score_policy(
        create_expand_niit(start_year=start_year), dynamic=False
    )


def test_the_transcription_adds_up_to_the_totals_cbo_prints():
    path = published_niit_on_active_owners()
    assert sorted(path) == list(range(2027, 2037))
    assert sum(path.values()) == pytest.approx(342.2)
    assert sum(path[year] for year in range(2027, 2032)) == pytest.approx(152.2)


def test_the_tax_starts_in_2027_and_keeps_growing_after_cbos_last_year():
    assert niit_on_active_owners(2026) == 0.0
    assert niit_on_active_owners(2027) == 17.9
    growth = niit_on_active_owners(2037) / niit_on_active_owners(2036)
    assert growth == pytest.approx((41.9 / 33.5) ** 0.2)
    assert niit_on_active_owners(2039) == pytest.approx(41.9 * growth**3)


@pytest.mark.parametrize(("start_year", "total"), [(2026, -300.3), (2027, -342.2)])
def test_the_score_repeats_cbos_years(start_year, total):
    result = _score(start_year)
    assert result.total_10_year_cost == pytest.approx(total)
    assert not result.behavioral_offset.any()
    assert list(result.static_revenue_effect) == pytest.approx(
        [niit_on_active_owners(year) for year in range(start_year, start_year + 10)]
    )


def test_the_module_summary_agrees_with_the_engine():
    policy = create_expand_niit(start_year=2026)
    assert estimate_payroll_revenue(policy)["net_effect"] == pytest.approx(300.3)


def test_asked_without_a_year_it_answers_for_the_last_one_scored():
    # The page's own window starts a year before the tax does, so the first
    # year would answer zero for a tax that raises hundreds of billions.
    assert create_expand_niit(start_year=2026).estimate_static_revenue_effect(0.0) == 39.7


def test_combined_with_another_change_it_is_cbos_average_year():
    combined = _policy(ss_rate_change=0.01)
    assert not combined.repeats_cbo_niit_estimate()
    assert combined.estimate_static_revenue_effect(0.0) == pytest.approx(90.0 + 34.22)


def test_an_explicit_annual_still_wins():
    fixed = _policy(annual_revenue_change_billions=25.0)
    assert not fixed.repeats_cbo_niit_estimate()
    assert fixed.estimate_static_revenue_effect(0.0) == 25.0
