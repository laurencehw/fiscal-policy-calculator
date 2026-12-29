"""Lane REVIEW-SS-cap: raising or removing the Social Security taxable maximum.

Pre-registration: ``planning/lanes/REVIEW_social_security_cap.md``. These tests
pin what §3 of that file predicted, and the parts of the band rule the three
shipped designs never reach.
"""

from __future__ import annotations

import math

import pytest

import api
from fiscal_model import FiscalPolicyScorer
from fiscal_model.distribution_effects import _payroll_exposure_per_return
from fiscal_model.payroll import (
    OASDI_EMPLOYER_SHARE,
    PayrollTaxPolicy,
    covered_pay_above,
    create_ss_cap_90_percent,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    earnings_above_maximum,
    social_security_earnings,
    ssa_wages_above,
    taxable_maximum,
)
from fiscal_model.policies import PolicyType
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.validation.scenarios import PAYROLL_TAX_VALIDATION_SCENARIOS
from fiscal_model.validation.specialized_household import validate_payroll_policy

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _policy(**changes) -> PayrollTaxPolicy:
    return PayrollTaxPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.PAYROLL_TAX,
        employer_share=OASDI_EMPLOYER_SHARE,
        **changes,
    )


def _score(policy) -> float:
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
    return scorer.score_policy(policy, dynamic=False).total_10_year_cost


# ── §3.1: the two validation rows ────────────────────────────────────────


@pytest.mark.parametrize(
    ("case", "official", "registered", "gap_pct"),
    [
        ("ss_eliminate_cap", -1_893.3, -2_091.0, 10.4),
        ("ss_cap_90_pct", -727.6, -955.3, 31.3),
    ],
)
def test_each_row_lands_on_its_registered_figure(case, official, registered, gap_pct):
    """The first run on CBO's pay above the maximum (REVIEW_pay_above_maximum.md).

    With SSA's wage table alone they were 6.1% under and 13.0% over.
    """
    result = validate_payroll_policy(case, verbose=False)
    assert result.official_10yr == official
    assert result.model_10yr == pytest.approx(registered, abs=0.05)
    over = (result.model_10yr / result.official_10yr - 1.0) * 100.0
    assert over == pytest.approx(gap_pct, abs=0.05)


@pytest.mark.parametrize(
    ("case", "start_year", "vintage"),
    [
        # CBO's December 2026 volume covers FY2027-2036 on February 2026's
        # baseline; the December 2024 one covers FY2025-2034 on February 2024's.
        ("ss_eliminate_cap", 2027, "cbo_feb_2026"),
        ("ss_cap_90_pct", 2025, "cbo_feb_2024"),
    ],
)
def test_each_row_is_scored_on_its_sources_own_decade(case, start_year, vintage):
    scenario = PAYROLL_TAX_VALIDATION_SCENARIOS[case]
    policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
    assert (policy.start_year, policy.duration_years) == (start_year, 10)
    assert policy.cap_schedule_vintage == vintage
    assert policy.annual_revenue_change_billions is None


# ── §3.4: the two shipped proposals ──────────────────────────────────────


@pytest.mark.parametrize(
    ("preset_id", "total", "path"),
    [
        (
            "ss-cap-eliminate",
            -2_003.8,
            [98.0, 176.0, 186.7, 195.8, 203.6, 211.5, 219.7, 228.2, 237.3, 247.0],
        ),
        (
            "ss-cap-90pct",
            -1_022.5,
            [48.8, 90.0, 95.5, 100.2, 104.1, 108.1, 112.2, 116.5, 121.1, 126.0],
        ),
    ],
)
def test_each_proposal_lands_on_its_path(preset_id, total, path):
    """What each year brings in, counted when it is paid.

    The scores were -1,714.8 and -875.1 while SSA's wage table alone set the pay above the
    maximum (``planning/lanes/REVIEW_pay_above_maximum.md``), -1,766.2 and -902.8 while the
    first fiscal year took nine months of a year's tax
    (``planning/lanes/REVIEW_payroll_arrival.md``), and -2,023.4 and -835.8 while one rate
    stood for what everybody loses in other taxes
    (``planning/lanes/REVIEW_payroll_offset.md``).
    """
    policy, use_real_data = api._build_preset_policy(resolve_preset(preset_id), start_year=2026)
    assert policy.start_year == 2026
    result = api.FiscalPolicyScorer(
        start_year=policy.start_year, use_real_data=use_real_data
    ).score_policy(policy, dynamic=False)
    assert result.total_10_year_cost == pytest.approx(total, abs=0.05)
    assert [-float(x) for x in result.final_deficit_effect] == pytest.approx(path, abs=0.05)


def test_the_offset_goes_by_whose_next_dollar_owes_the_tax():
    """Without a maximum everybody's does. With one at 90%, most of the tax is owed beyond it."""
    raised, ended = create_ss_cap_90_percent(), create_ss_eliminate_cap()
    for policy in (raised, ended):
        assert policy.employer_share == OASDI_EMPLOYER_SHARE
        share = policy.other_taxes_lost(policy.start_year)
        assert policy.estimate_behavioral_offset(100.0) == pytest.approx(100.0 * share)
        assert policy.estimate_behavioral_offset(-100.0) == pytest.approx(-100.0 * share)
    assert raised.other_taxes_lost(2030) < 0.7 * ended.other_taxes_lost(2030)


# ── The new maximum ──────────────────────────────────────────────────────


def test_the_90_percent_maximum_is_the_level_cbos_option_states():
    """$305,100 in 2024, a fixed multiple of current law's maximum after that."""
    policy = create_ss_cap_90_percent(cap_schedule_vintage="cbo_feb_2024")
    assert taxable_maximum(2024, "cbo_feb_2024") == 168_600
    assert policy.get_effective_ss_cap(2024) == pytest.approx(305_100)
    for year in range(2025, 2036):
        ratio = policy.get_effective_ss_cap(year) / taxable_maximum(year, "cbo_feb_2024")
        assert ratio == pytest.approx(305_100 / 168_600)


# ── The base is a band, and it has a sign ────────────────────────────────


@pytest.mark.parametrize("year", [2025, 2030, 2036])
def test_removing_the_maximum_taxes_every_wage_above_it(year):
    cap = taxable_maximum(year)
    assert create_ss_eliminate_cap().newly_taxed_pay(year) == pytest.approx(
        covered_pay_above(year, cap)
    )
    # A donut that starts at the maximum is the same tax.
    assert create_ss_donut_hole(threshold=cap).newly_taxed_pay(year) == pytest.approx(
        create_ss_eliminate_cap().newly_taxed_pay(year)
    )


def test_a_change_in_the_maximum_alone_is_scored():
    """It returned exactly zero until this lane: the static path had no branch."""
    raised = _policy(ss_cap_change=50_000.0)
    above = earnings_above_maximum(2025)
    left = ssa_wages_above(226_100.0) / ssa_wages_above(176_100.0)
    assert raised.newly_taxed_pay(2025) == pytest.approx(above * (1.0 - left))
    assert _score(raised) < -100.0


def test_a_lower_maximum_is_a_tax_cut():
    lowered = _policy(ss_cap_change=-50_000.0)
    below = social_security_earnings(2025) - earnings_above_maximum(2025)
    part = (ssa_wages_above(126_100.0) - ssa_wages_above(176_100.0)) / (
        ssa_wages_above(0.0) - ssa_wages_above(176_100.0)
    )
    assert lowered.newly_taxed_pay(2025) == pytest.approx(-below * part)
    assert lowered.newly_taxed_pay(2025) < 0
    assert _score(lowered) > 100.0


def test_a_maximum_set_in_dollars_turns_into_a_cut_once_current_law_passes_it():
    """``ss_new_cap`` is not indexed. CBO's maximum passes $250,000 in 2035."""
    fixed = _policy(ss_new_cap=250_000.0, start_year=2026)
    assert taxable_maximum(2034) < 250_000.0 < taxable_maximum(2035)
    assert fixed.newly_taxed_pay(2034) > 0
    assert fixed.newly_taxed_pay(2035) < 0


def test_a_raised_maximum_and_a_donut_tax_each_wage_once():
    year = 2030
    together = _policy(ss_cover_90_pct=True, ss_donut_hole_start=1_000_000.0)
    assert together.newly_taxed_pay(year) == pytest.approx(
        create_ss_cap_90_percent().newly_taxed_pay(year)
        + create_ss_donut_hole(threshold=1_000_000.0).newly_taxed_pay(year)
    )
    # A donut that starts under the raised maximum leaves no gap at all.
    assert create_ss_cap_90_percent().get_effective_ss_cap(year) > 250_000.0
    closed = _policy(ss_cover_90_pct=True, ss_donut_hole_start=250_000.0)
    assert closed.newly_taxed_pay(year) == pytest.approx(
        create_ss_eliminate_cap().newly_taxed_pay(year)
    )
    # And removing the maximum already reaches everything a donut would.
    removed = _policy(ss_eliminate_cap=True, ss_donut_hole_start=400_000.0)
    assert removed.newly_taxed_pay(year) == pytest.approx(
        create_ss_eliminate_cap().newly_taxed_pay(year)
    )


def test_the_three_designs_are_ordered():
    for year in range(2025, 2037):
        eliminated = create_ss_eliminate_cap().newly_taxed_pay(year)
        assert create_ss_cap_90_percent().newly_taxed_pay(year) < eliminated
        assert create_ss_donut_hole().newly_taxed_pay(year) <= eliminated


# ── "Who pays" reads the same maximum as the score ───────────────────────


def test_the_tax_on_one_return_is_the_band_it_earns_in():
    year = 2027
    law = taxable_maximum(year)
    raised = create_ss_cap_90_percent()
    new = raised.get_effective_ss_cap(year)
    top = _payroll_exposure_per_return(raised, 5_000_000.0, year)
    assert _payroll_exposure_per_return(raised, law, year) == 0.0
    assert _payroll_exposure_per_return(raised, law + 10_000.0, year) == pytest.approx(1_240.0)
    assert top == pytest.approx(0.124 * (new - law))
    assert _payroll_exposure_per_return(create_ss_eliminate_cap(), 1_000_000.0, year) == (
        pytest.approx(0.124 * (1_000_000.0 - law))
    )


def test_a_lower_maximum_shows_up_as_a_tax_cut():
    """The table's own path read any lower cap as no change until this lane."""
    year = 2027
    lowered = _policy(ss_cap_change=-50_000.0)
    law, new = taxable_maximum(year), lowered.get_effective_ss_cap(year)
    assert new < law
    assert _payroll_exposure_per_return(lowered, 60_000.0, year) == 0.0
    assert _payroll_exposure_per_return(lowered, 1_000_000.0, year) == pytest.approx(
        -0.124 * (law - new)
    )


def test_a_donut_above_a_raised_maximum_leaves_the_gap_untaxed():
    year = 2027
    both = _policy(ss_cover_90_pct=True, ss_donut_hole_start=1_000_000.0)
    law, new = taxable_maximum(year), both.get_effective_ss_cap(year)
    band = 0.124 * (new - law)
    assert _payroll_exposure_per_return(both, 900_000.0, year) == pytest.approx(band)
    assert _payroll_exposure_per_return(both, 1_100_000.0, year) == pytest.approx(
        band + 0.124 * 100_000.0
    )


# ── Nothing about the pair is fitted ─────────────────────────────────────


def test_no_payroll_constant_restates_either_target():
    """Both factories used to carry their target over ten as an annual."""
    from fiscal_model import payroll

    assert "eliminate_cap_annual" not in payroll.CBO_PAYROLL_ESTIMATES
    assert "cover_90_annual" not in payroll.CBO_PAYROLL_ESTIMATES
    assert not hasattr(payroll, "SSA_COVERED_WAGES_ABOVE_BILLIONS")
    for case in ("ss_eliminate_cap", "ss_cap_90_pct"):
        target = PAYROLL_TAX_VALIDATION_SCENARIOS[case]["expected_10yr"]
        restated = [
            key
            for key, value in payroll.CBO_PAYROLL_ESTIMATES.items()
            if math.isclose(abs(value), abs(target), rel_tol=1e-3)
            or math.isclose(abs(value) * 10, abs(target), rel_tol=1e-3)
        ]
        assert not restated, (case, restated)
