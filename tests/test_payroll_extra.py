"""
Focused coverage for remaining payroll policy branches.
"""

from __future__ import annotations

import pytest

from fiscal_model.payroll import (
    SOCIAL_SECURITY_PARAMS,
    PayrollTaxPolicy,
    covered_pay_above,
    create_biden_payroll_proposal,
    create_expand_niit,
    create_medicare_rate_increase,
    create_ss_cap_90_percent,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    create_ss_rate_increase,
    earnings_above_maximum,
    estimate_payroll_revenue,
    ssa_wages_above,
    taxable_maximum,
)
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer


@pytest.mark.usefixtures("february_2026")
def test_get_effective_ss_cap_branches():
    eliminate_cap = PayrollTaxPolicy(
        name="Eliminate",
        description="Eliminate",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_eliminate_cap=True,
    )
    new_cap = PayrollTaxPolicy(
        name="New cap",
        description="New cap",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_new_cap=250_000,
    )
    cover_90 = PayrollTaxPolicy(
        name="90 pct",
        description="90 pct",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_cover_90_pct=True,
    )
    shifted_cap = PayrollTaxPolicy(
        name="Shifted cap",
        description="Shifted cap",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_cap_change=10_000,
    )

    # Every branch but ``ss_new_cap`` moves with CBO's published maximum:
    # $176,100 in 2025 and $184,500 in 2026.
    assert eliminate_cap.get_effective_ss_cap(2026) is None
    assert new_cap.get_effective_ss_cap(2026) == 250_000
    assert cover_90.get_effective_ss_cap(2026) == pytest.approx(184_500 * 305_100 / 168_600)
    assert shifted_cap.get_effective_ss_cap(2025) == pytest.approx(186_100)
    assert shifted_cap.get_effective_ss_cap(2026) == pytest.approx(184_500 * 186_100 / 176_100)
    # A policy that leaves the cap alone reads the current-law one.
    assert create_ss_donut_hole().get_effective_ss_cap(2026) == taxable_maximum(2026) == 184_500


def test_covered_pay_above_a_level():
    # In the table's own year its levels are not moved, and CBO sets the amount.
    assert covered_pay_above(2025, 250_000) == pytest.approx(
        earnings_above_maximum(2025) * ssa_wages_above(250_000) / ssa_wages_above(176_100)
    )
    # Higher levels leave strictly less above them.
    above = [
        covered_pay_above(2030, level)
        for level in (176_100, 250_000, 305_000, 375_000, 400_000, 500_000, 2_000_000)
    ]
    assert above == sorted(above, reverse=True)
    assert min(above) > 0
    # And a fixed level holds more wages every year.
    path = [covered_pay_above(year, 250_000) for year in range(2025, 2037)]
    assert path == sorted(path)


def test_a_donut_in_a_combined_policy_reads_the_wage_distribution():
    policy = PayrollTaxPolicy(
        name="Combined",
        description="Combined",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_donut_hole_start=500_000,
        ss_rate_change=0.01,
        medicare_rate_change=0.005,
        expand_niit_to_passthrough=True,
    )

    effect = policy.estimate_static_revenue_effect(0)
    expected_donut = (
        covered_pay_above(policy.start_year, 500_000)
        * SOCIAL_SECURITY_PARAMS["rate_combined"]
    )
    expected_total = expected_donut + 90.0 + 70.0 + 34.22

    assert effect == pytest.approx(expected_total)


def test_estimate_static_revenue_effect_prefers_calibrated_value():
    policy = PayrollTaxPolicy(
        name="Calibrated",
        description="Calibrated",
        policy_type=PolicyType.PAYROLL_TAX,
        annual_revenue_change_billions=12.5,
        ss_eliminate_cap=True,
    )

    assert policy.estimate_static_revenue_effect(0) == 12.5


def test_estimate_behavioral_offset_sign_and_avoidance_branches():
    # A donut or a cap change on its own takes the income-and-payroll offset
    # rule (tests/test_ss_donut_mechanism.py, tests/test_ss_cap_mechanism.py).
    # One combined with a rate change still takes this high-avoidance branch.
    high_avoidance = PayrollTaxPolicy(
        name="Uncapped with a higher rate",
        description="Uncapped with a higher rate",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_eliminate_cap=True,
        ss_rate_change=0.01,
        labor_supply_elasticity=0.1,
        tax_avoidance_elasticity=0.15,
    )
    low_avoidance = PayrollTaxPolicy(
        name="Medicare",
        description="Medicare",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=high_avoidance.payroll_tax_type.MEDICARE,
        labor_supply_elasticity=0.1,
        tax_avoidance_elasticity=0.15,
    )

    # The offset carries the *same* sign as the static effect, matching
    # ``TaxPolicy.estimate_behavioral_offset``. The engine computes
    # ``deficit = -revenue + behavioral``, so a same-signed offset erodes the
    # revenue effect. This module returned the opposite sign until 2026-09-05,
    # which made a payroll tax increase raise more than its own static effect.
    # These two assertions pinned that, so they were pinning the defect.
    assert high_avoidance.estimate_behavioral_offset(100.0) == pytest.approx(25.0)
    assert low_avoidance.estimate_behavioral_offset(-100.0) == pytest.approx(-17.5)


def test_factory_helpers_use_window_average_annuals():
    # Lanes B3, REVIEW-SS-cap and REVIEW-typed-in-pages: the donuts, the cap
    # changes and the NIIT carry no annual. The first two are priced from the pay
    # above the maximum year by year, and the NIIT repeats CBO's path.
    for policy in (
        create_ss_cap_90_percent(),
        create_ss_donut_hole(),
        create_ss_eliminate_cap(),
        create_biden_payroll_proposal(),
    ):
        assert policy.annual_revenue_change_billions is None, policy.name
        assert policy.uses_wage_distribution(), policy.name
    assert create_expand_niit().annual_revenue_change_billions is None

    ss_rate = create_ss_rate_increase(0.01)
    medicare_rate = create_medicare_rate_increase(0.005)
    biden = create_biden_payroll_proposal()

    assert ss_rate.name == "SS Rate +1.0pp"
    assert ss_rate.annual_revenue_change_billions == pytest.approx(90.0)
    assert medicare_rate.payroll_tax_type.name == "MEDICARE"
    assert medicare_rate.annual_revenue_change_billions == pytest.approx(70.0)
    assert biden.name == "Biden SS Tax Above $400K"
    assert biden.ss_donut_hole_start == 400_000


def test_reference_payroll_policies_reproduce_their_recorded_10yr_totals():
    """FY2025-2034 totals for the donut and the 90 percent cap.

    Both are figures on CBO Option 62's own baseline, where the targets are -1,426.8
    and -727.6. CBO's window for elimination and for the
    NIIT is FY2027-2036, so those rows are pinned in tests/test_ss_cap_mechanism.py
    and tests/test_niit_active_owners.py.

    They were -1,670.4756 and -804.1347 until December 28, 2026, when the rate of 31% that
    every payroll page lost to other taxes gave way to the rates of the people who owe the
    tax (planning/lanes/REVIEW_payroll_offset.md). Then they were -1,397.4473 and
    -847.4710, until the tax was counted when it is paid
    (planning/lanes/REVIEW_payroll_arrival.md), and -1,342.8535 and -821.8422, until the
    pay above the maximum came from CBO (planning/lanes/REVIEW_pay_above_maximum.md). The
    household file says what else those people pay, so it moves them by less than 1%. They were
    -1,562.8486 and -955.2337 until it had the IRS's amount of each kind of income
    (planning/lanes/REVIEW_income_mix.md), and -1,552.4787 and -953.7530 until the other
    income of those people came from CBO's incomes of each year
    (planning/lanes/REVIEW_incomes_of_each_year.md).
    """
    scorer = FiscalPolicyScorer(use_real_data=False)
    cases = [
        (create_ss_donut_hole(cap_schedule_vintage="cbo_feb_2024"), -1552.8664),
        (create_ss_cap_90_percent(cap_schedule_vintage="cbo_feb_2024"), -955.8424),
    ]
    for policy, expected in cases:
        result = scorer.score_policy(policy)
        assert result.total_10_year_cost == pytest.approx(expected, rel=1e-6)


def test_estimate_payroll_revenue_leaves_window_averages_flat():
    policy = PayrollTaxPolicy(
        name="Revenue summary",
        description="Revenue summary",
        policy_type=PolicyType.PAYROLL_TAX,
        annual_revenue_change_billions=100.0,
        labor_supply_elasticity=0.1,
        tax_avoidance_elasticity=0.15,
    )

    result = estimate_payroll_revenue(policy)

    assert result["annual_static"] == 100.0
    assert result["ten_year_static"] == pytest.approx(1000.0)
    # Same-signed offset, subtracted rather than added; ``net_effect`` is the
    # same 825.0 it always was.
    assert result["behavioral_offset"] == pytest.approx(175.0)
    assert result["net_effect"] == pytest.approx(825.0)
