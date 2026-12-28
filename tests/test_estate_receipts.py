"""Estate proposals priced from CBO's receipts (lane REVIEW-todays-law)."""

from __future__ import annotations

import math

import pytest

from fiscal_model import cbo_revenue_detail
from fiscal_model.estate import (
    ESTATE_LAW_BEFORE_2025_ACT,
    ESTATE_LAW_CURRENT,
    ESTATE_MODE_RECEIPTS,
    EstateTaxPolicy,
    create_biden_estate_proposal,
    create_eliminate_estate_tax,
    create_for_the_99_5_percent_act,
    estimate_estate_revenue,
)
from fiscal_model.estate_receipts import (
    STARTING_LAWS,
    average_rate,
    taxable_estate_counts,
    taxable_estates,
    wealth_above,
)
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _policy(**kwargs) -> EstateTaxPolicy:
    return EstateTaxPolicy(
        **{
            "name": "probe",
            "description": "probe",
            "policy_type": PolicyType.ESTATE_TAX,
            "mode": ESTATE_MODE_RECEIPTS,
            "start_year": 2026,
            "planning_elasticity": 0.0,
            "gift_shifting_elasticity": 0.0,
            **kwargs,
        }
    )


def _score(policy: EstateTaxPolicy, first_year: int):
    return FiscalPolicyScorer(start_year=first_year, use_real_data=False).score_policy(
        policy, dynamic=False
    )


# ---------------------------------------------------------------------------
# The pre-registered scores
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("factory", "first_year", "expected"),
    [
        (create_biden_estate_proposal, 2026, -431.7),
        (create_eliminate_estate_tax, 2026, 352.0),
        (create_eliminate_estate_tax, 2027, 402.7),
        (create_for_the_99_5_percent_act, 2022, -331.0),
    ],
)
def test_scores_match_the_pre_registration(factory, first_year, expected):
    assert _score(factory(), first_year).total_10_year_cost == pytest.approx(expected, abs=0.1)


def test_repeal_loses_exactly_what_cbo_projects():
    result = _score(create_eliminate_estate_tax(), 2026)
    printed = cbo_revenue_detail.series("cbo_feb_2026", "rev_estate_gift")
    by_year = dict(zip(result.years, result.final_deficit_effect, strict=True))
    # The tax on 2025 deaths arrives in FY2026, before the repeal reaches it.
    assert by_year[2026] == 0.0
    for year in range(2027, 2036):
        assert by_year[year] == pytest.approx(printed[year])


# ---------------------------------------------------------------------------
# The arithmetic
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("law", [ESTATE_LAW_CURRENT, ESTATE_LAW_BEFORE_2025_ACT])
def test_keeping_the_starting_law_changes_nothing(law):
    path = _policy(starting_law=law).receipts_path()
    assert [effect for _year, effect in path] == pytest.approx([0.0] * 10, abs=1e-9)


def test_a_higher_rate_alone_scales_cbos_receipts():
    effect = _policy(rate_change=0.04).receipts_effect(2030)
    printed = cbo_revenue_detail.series("cbo_feb_2026", "rev_estate_gift")[2030]
    assert effect == pytest.approx(0.10 * printed)


def test_raising_the_exemption_never_loses_more_than_the_tax_collects():
    printed = cbo_revenue_detail.series("cbo_feb_2026", "rev_estate_gift")[2030]
    losses = [
        -_policy(new_exemption=exemption).receipts_effect(2030)
        for exemption in (20e6, 40e6, 100e6, 1e9)
    ]
    assert losses == sorted(losses)
    assert 0.0 < losses[0] < losses[-1] < printed


def test_a_schedule_with_one_rate_is_the_plain_policy():
    plain = _policy(new_exemption=3.5e6, new_rate=0.45)
    schedule = _policy(rate_schedule=((3.5e6, 0.45), (50e6, 0.45)))
    assert schedule.receipts_effect(2030) == pytest.approx(plain.receipts_effect(2030))
    assert average_rate(schedule.rate_schedule, 2029) == pytest.approx(0.45)


def test_the_responses_come_off_the_static_effect():
    result = _score(create_biden_estate_proposal(), 2026)
    static = float(result.static_revenue_effect.sum())
    # 45% leaves 55 cents where 40% left 60, at 0.16, and a tenth moves into gifts.
    kept = 1.0 - ((1.0 - (0.55 / 0.60) ** 0.16) + 0.10)
    assert -result.total_10_year_cost == pytest.approx(static * kept)
    summary = estimate_estate_revenue(create_biden_estate_proposal())
    assert summary["net_effect"] == pytest.approx(-result.total_10_year_cost)


# ---------------------------------------------------------------------------
# The counts and the exemptions
# ---------------------------------------------------------------------------


def test_the_curve_runs_through_the_published_counts():
    for exemption, count in taxable_estate_counts():
        assert taxable_estates(exemption, 2026) == pytest.approx(count)
    for exemption, most in taxable_estate_counts("check"):
        assert taxable_estates(exemption, 2026) <= most


def test_the_total_above_an_exemption_falls_as_it_rises():
    totals = [wealth_above(e, 2026) for e in (2e6, 3.5e6, 5.17e6, 10e6, 15e6, 50e6)]
    assert totals == sorted(totals, reverse=True)
    assert wealth_above(math.inf, 2026) == 0.0


def test_an_exemption_below_the_lowest_count_is_refused():
    with pytest.raises(ValueError, match="counts start at"):
        wealth_above(1_000_000, 2026)


def test_exemptions_by_year_of_death():
    today = STARTING_LAWS[ESTATE_LAW_CURRENT]
    before = STARTING_LAWS[ESTATE_LAW_BEFORE_2025_ACT]
    assert today.exemption(2025) == before.exemption(2025) == 13_990_000
    assert today.exemption(2026) == 15_000_000
    assert today.exemption(2027) == 15_480_000
    assert today.exemption(2035) == pytest.approx(18.30e6, abs=0.01e6)
    assert before.exemption(2026) == pytest.approx(7.19e6, abs=0.01e6)


def test_years_cbo_does_not_project_are_refused():
    with pytest.raises(ValueError, match="do not cover fiscal year 2040"):
        STARTING_LAWS[ESTATE_LAW_CURRENT].receipts(2040)


# ---------------------------------------------------------------------------
# What each mode accepts
# ---------------------------------------------------------------------------


def test_options_that_need_another_mode_are_refused():
    with pytest.raises(ValueError, match="receipts mode only"):
        _policy(mode="reported", rate_schedule=((3.5e6, 0.45),))
    with pytest.raises(ValueError, match="today's law keeps the larger exemption already"):
        _policy(extend_tcja_exemption=True)
    with pytest.raises(ValueError, match="starting_law must be one of"):
        _policy(starting_law="last_year")


def test_a_policy_built_without_a_mode_is_unchanged():
    """Tailor and the bill tracker build these."""
    plain = EstateTaxPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.ESTATE_TAX,
        new_exemption=3_500_000,
        start_year=2026,
    )
    assert not plain.scores_by_year()
    assert _score(plain, 2026).total_10_year_cost != pytest.approx(
        _score(_policy(new_exemption=3_500_000), 2026).total_10_year_cost, rel=0.01
    )
