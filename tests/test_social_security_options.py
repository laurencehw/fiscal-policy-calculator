"""Lane BL2: Social Security options in dollars, on the actuaries' own paths.

Nothing is fitted to a published score, so these tests pin the arithmetic, the
scores and the misses, and check the trust fund line against the ledger.
"""

from __future__ import annotations

import pytest

from fiscal_model.package_interactions import INTERACTION_CHANNELS
from fiscal_model.preset_ids import PRESET_ID_BY_LABEL
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.social_security.options import (
    BUILD_ID_TO_PROVISION,
    UNMAPPED_BUILD_IDS,
    SocialSecurityBenefitPolicy,
    calendar_year_change,
    create_ss_chained_cpi_cola,
    create_ss_cover_state_local,
    create_ss_payroll_rate_13_4,
    create_ss_retirement_age_68,
    fiscal_year_change,
    package_solvency,
)
from fiscal_model.social_security.trust_fund import (
    load_baseline,
    load_provision_paths,
    project,
    provisions_by_id,
)


def _score(policy, start_year=2026):
    policy.start_year = start_year
    return FiscalPolicyScorer(start_year=start_year, use_real_data=False).score_policy(
        policy, dynamic=False
    )


#: FY2026-2035, $ billions. The two that raise payroll taxes take off what other taxes lose
#: (planning/lanes/REVIEW_payroll_offset.md) and are counted when employers pay the tax
#: (planning/lanes/REVIEW_payroll_arrival.md).
PRESET_SCORES = [
    (create_ss_chained_cpi_cola, -209.7),
    (create_ss_cover_state_local, -130.6),
    (create_ss_payroll_rate_13_4, -394.4),
    (create_ss_retirement_age_68, -128.0),
]


@pytest.mark.parametrize(("factory", "expected"), PRESET_SCORES)
def test_scores_on_the_app_window(february_2026, factory, expected):
    result = _score(factory())
    assert result.total_10_year_cost == pytest.approx(expected, abs=0.06)
    # Every one of them phases in, so the deficit effect never shrinks.
    path = list(result.final_deficit_effect)
    assert path == sorted(path, reverse=True)


@pytest.mark.parametrize(
    ("factory", "model", "cbo", "gap"),
    [
        (create_ss_chained_cpi_cola, -245.3, -204.2, 0.201),
        (create_ss_cover_state_local, -147.5, -148.8, -0.009),
    ],
)
def test_benchmark_rows_start_when_cbos_options_do(february_2026, factory, model, cbo, gap):
    total = _score(factory(years_early=2), 2025).total_10_year_cost
    assert total == pytest.approx(model, abs=0.06)
    assert total / cbo - 1.0 == pytest.approx(gap, abs=0.001)


def test_a_benefit_options_fiscal_years_blend_two_calendar_years():
    path = load_provision_paths()["A3"].change_cost_rate
    payroll = {row.year: row.taxable_payroll for row in load_baseline()}
    _, cost = fiscal_year_change("A3", 2030)
    expected = (0.75 * path[2030] * payroll[2030] + 0.25 * path[2029] * payroll[2029]) / 100.0
    assert cost == pytest.approx(expected)


def test_a_payroll_options_first_step_is_the_actuaries_calendar_year():
    path = load_provision_paths()["E1.10"].change_income_rate
    payroll = {row.year: row.taxable_payroll for row in load_baseline()}
    income, cost = calendar_year_change("E1.10", 2030)
    assert income == pytest.approx(path[2030] * payroll[2030] / 100.0)
    assert cost == pytest.approx(0.0, abs=2.0)
    policy = create_ss_payroll_rate_13_4()
    assert policy.estimate_static_revenue_effect(0.0, year=2030) == pytest.approx(income)
    assert calendar_year_change("E1.10", 2026) == (0.0, 0.0)


def test_payroll_options_take_the_offset_and_benefit_options_do_not(february_2026):
    rate = _score(create_ss_payroll_rate_13_4())
    share = rate.behavioral_offset.sum() / rate.static_revenue_effect.sum()
    # Social Security tax on lower pay is in the actuaries' path already.
    assert share == pytest.approx(0.186, abs=0.001)
    cola = _score(create_ss_chained_cpi_cola())
    assert cola.behavioral_offset.sum() == pytest.approx(0.0)


def test_an_unknown_provision_is_refused():
    policy = create_ss_chained_cpi_cola()
    with pytest.raises(ValueError, match="Unknown OCACT provision"):
        SocialSecurityBenefitPolicy(
            name="x", description="x", policy_type=policy.policy_type, ocact_provision="Z9"
        )


def test_the_map_points_at_real_ids_and_real_provisions():
    catalog = set(INTERACTION_CHANNELS) | set(PRESET_ID_BY_LABEL.values())
    assert set(BUILD_ID_TO_PROVISION) | set(UNMAPPED_BUILD_IDS) <= catalog
    assert set(BUILD_ID_TO_PROVISION.values()) <= set(provisions_by_id())


def test_every_benefit_cut_in_build_is_counted_or_named_as_left_out():
    """The trust-fund line may be silent about a Social Security row only by mistake."""
    benefits = {i for i, channels in INTERACTION_CHANNELS.items() if "social_security_benefits" in channels}
    assert benefits <= set(BUILD_ID_TO_PROVISION) | set(UNMAPPED_BUILD_IDS)
    assert not set(BUILD_ID_TO_PROVISION) & set(UNMAPPED_BUILD_IDS)
    assert set(UNMAPPED_BUILD_IDS) <= benefits


def test_the_trust_fund_line_is_the_ledgers_answer():
    donut = package_solvency(["ss-donut-250k", "corporate-28pct"])
    assert donut.depletion_year == project(["E2.5"]).depletion_year == 2057
    both = package_solvency(["ss-chained-cpi-cola", "social-security-retirement-age"])
    assert both.provision_ids == ("A3",)
    assert both.uncounted_ids == ("social-security-retirement-age",)
    assert both.depletion_year == 2034
