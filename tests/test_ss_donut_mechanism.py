"""Lane B3: the Social Security $250K donut priced from the pay above it.

Pre-registration: ``planning/lanes/B3_ss_donut_mechanism.md``. These tests pin
what that file predicted and what it said must not move. The amount of pay comes
from CBO since ``planning/lanes/REVIEW_pay_above_maximum.md``.
"""

from __future__ import annotations

import itertools

import pytest

from fiscal_model import FiscalPolicyScorer
from fiscal_model.payroll import (
    OASDI_EMPLOYER_SHARE,
    PayrollTaxPolicy,
    covered_pay_above,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    earnings_above_maximum,
    ssa_net_compensation,
    ssa_wages_above,
    taxable_maximum,
)
from fiscal_model.policies import PolicyType

# ── The data file is SSA's table ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("year", "earners", "aggregate"),
    [
        # The page totals. 2023's rows sum $0.02 below its printed aggregate,
        # rounding in SSA's own cells, which the data file's header records.
        (2023, 173_670_935, 11_103_241_227_338.01),
        (2025, 175_588_374, 12_266_915_421_173.40),
    ],
)
def test_the_transcription_adds_up_to_ssas_own_totals(year, earners, aggregate):
    rows = ssa_net_compensation(year)
    assert len(rows) == 59
    assert sum(r[1] for r in rows) == earners
    assert sum(r[2] for r in rows) == pytest.approx(aggregate, abs=0.05)


def test_2024_is_not_invented():
    with pytest.raises(ValueError, match="2024"):
        ssa_net_compensation(2024)


def test_wages_above_a_table_boundary_is_exact():
    rows = ssa_net_compensation(2025)
    above = [r for r in rows if r[0] >= 250_000.0]
    exact = (sum(r[2] for r in above) - 250_000.0 * sum(r[1] for r in above)) / 1e9
    assert ssa_wages_above(250_000.0) == pytest.approx(exact, rel=1e-12)
    assert ssa_wages_above(250_000.0) == pytest.approx(1_423.86, abs=0.01)


def test_the_tail_falls_monotonically_through_brackets_and_the_open_top():
    points = [180_000, 250_000, 333_333, 1_000_000, 49_000_000, 50_000_000, 80_000_000]
    values = [ssa_wages_above(t) for t in points]
    assert all(a > b > 0 for a, b in itertools.pairwise(values))


def test_the_backtest_the_lane_reported():
    """Uniform scaling of 2023 to 2025 understates the actual tail by 8.0%."""
    awi = 69_861.77 / 63_932.64
    earners = 175_588_374 / 173_670_935
    predicted = earners * awi * ssa_wages_above(250_000.0 / awi, 2023)
    gap = predicted / ssa_wages_above(250_000.0, 2025) - 1.0
    assert gap == pytest.approx(-0.080, abs=0.001)


# ── The year path ────────────────────────────────────────────────────────


def _donut_wages(year: int, vintage: str) -> float:
    return create_ss_donut_hole(cap_schedule_vintage=vintage).newly_taxed_pay(year)


def test_the_table_spreads_cbos_amount_above_the_maximum():
    """In the table's own year the levels are not moved."""
    assert _donut_wages(2025, "cbo_feb_2024") == pytest.approx(
        earnings_above_maximum(2025, "cbo_feb_2024")
        * ssa_wages_above(250_000.0)
        / ssa_wages_above(176_100.0),
        rel=1e-12,
    )


def test_a_closed_donut_taxes_wages_above_the_cap():
    """Once CBO's maximum passes the threshold the two thresholds coincide."""
    year = 2035
    cap = taxable_maximum(year, "cbo_feb_2026")
    assert cap > 250_000.0
    assert _donut_wages(year, "cbo_feb_2026") == pytest.approx(
        covered_pay_above(year, cap, "cbo_feb_2026"), rel=1e-12
    )
    # One year earlier it is still open, and wages above $250,000 are the base.
    assert taxable_maximum(year - 1, "cbo_feb_2026") < 250_000.0
    assert _donut_wages(year - 1, "cbo_feb_2026") == pytest.approx(
        covered_pay_above(year - 1, 250_000.0, "cbo_feb_2026"), rel=1e-12
    )


def test_the_taxable_maximum_is_cbos_schedule_and_extends_past_it():
    assert taxable_maximum(2025, "cbo_feb_2024") == 176_100.0
    assert taxable_maximum(2034, "cbo_feb_2024") == 242_100.0
    growth = 242_100.0 / taxable_maximum(2033, "cbo_feb_2024")
    assert taxable_maximum(2036, "cbo_feb_2024") == pytest.approx(242_100.0 * growth**2)


# ── The pre-registered figures ───────────────────────────────────────────


def test_the_battery_row_lands_in_its_preregistered_range():
    """From 8.5% to 10.5% over CBO's figure (REVIEW_pay_above_maximum.md).

    The first run gave -1,562.8, before the household file had the IRS's mix of incomes
    (REVIEW_income_mix.md).
    """
    from fiscal_model.validation.specialized_household import validate_payroll_policy

    result = validate_payroll_policy("ss_donut_250k", verbose=False)
    assert result.official_10yr == -1_426.8, "no target is built from the option"
    assert result.model_10yr == pytest.approx(-1_552.5, abs=0.05)
    assert 1.085 <= result.model_10yr / result.official_10yr <= 1.105


def test_the_donut_is_declared_unfitted():
    """And so are the two cap changes, since lane REVIEW-SS-cap."""
    from fiscal_model.validation.specialized_household import validate_payroll_policy

    declared = {
        case: validate_payroll_policy(case, verbose=False).model_parameters[
            "calibrated_to_target"
        ]
        for case in ("ss_donut_250k", "ss_eliminate_cap", "ss_cap_90_pct", "expand_niit")
    }
    assert declared == {
        "ss_donut_250k": False,
        "ss_eliminate_cap": False,
        "ss_cap_90_pct": False,
        "expand_niit": True,
    }


@pytest.mark.usefixtures("february_2026")
def test_the_shipped_preset_on_the_app_window():
    policy = create_ss_donut_hole(start_year=2026)
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy)
    assert result.total_10_year_cost == pytest.approx(-1_744.0, abs=0.05)
    # A path, not a flat annual: it ramps every year.
    path = list(result.final_deficit_effect)
    assert all(a > b for a, b in itertools.pairwise(path))


@pytest.mark.usefixtures("february_2026")
def test_the_offset_is_that_of_ending_the_maximum_once_the_donut_has_closed():
    """By 2035 the maximum has passed $250,000, and the two designs tax the same wages."""
    donut, ended = create_ss_donut_hole(), create_ss_eliminate_cap()
    assert donut.employer_share == OASDI_EMPLOYER_SHARE == 0.5
    assert taxable_maximum(2034) < 250_000 < taxable_maximum(2035)
    assert donut.other_taxes_lost(2035) == pytest.approx(ended.other_taxes_lost(2035))
    # Until then the donut reaches people with higher tax rates.
    assert donut.other_taxes_lost(2026) > ended.other_taxes_lost(2026)
    offset = donut.estimate_behavioral_offset_for_year(100.0, 2030)
    assert offset == pytest.approx(100.0 * donut.other_taxes_lost(2030))
    assert donut.estimate_behavioral_offset_for_year(-100.0, 2030) == pytest.approx(-offset)


def test_a_donut_with_another_component_reads_the_distribution_once():
    """The rate leg has no year path, so the engine grows the whole policy."""
    combined = PayrollTaxPolicy(
        name="donut + rate",
        description="donut and a rate change",
        policy_type=PolicyType.PAYROLL_TAX,
        ss_donut_hole_start=250_000.0,
        ss_rate_change=0.01,
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
    )
    assert not combined.uses_wage_distribution()
    assert not combined.uses_covered_earnings_base()
    # 12.4% of the pay above $250,000 in the first year, and $90B for the point.
    assert combined.estimate_static_revenue_effect(0.0) == pytest.approx(
        0.124 * covered_pay_above(combined.start_year, 250_000.0) + 90.0
    )


def test_an_explicit_annual_still_wins():
    policy = create_ss_donut_hole()
    policy.annual_revenue_change_billions = 266.4
    assert not policy.uses_wage_distribution()
    assert policy.estimate_static_revenue_effect(0.0) == 266.4


# ── The Social Security page does not move ───────────────────────────────


def test_the_social_security_page_export_is_byte_identical():
    """OCACT's figures are read by the Social Security page, never by payroll.py."""
    import json
    from pathlib import Path

    from scripts.export_static import _settled, social_security_payload

    committed = json.loads(
        (Path(__file__).resolve().parents[1] / "site_data" / "social-security.json").read_text(
            encoding="utf-8"
        )
    )
    assert json.loads(json.dumps(_settled(social_security_payload()), allow_nan=False)) == committed


# ── Decision 6 caption ───────────────────────────────────────────────────


@pytest.mark.usefixtures("february_2026")
def test_the_caption_is_computed_from_the_scored_result():
    from fiscal_model.ui.tabs.results_summary import ss_wage_distribution_caption

    policy = create_ss_donut_hole(start_year=2026)
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy)
    text = ss_wage_distribution_caption(policy, result)
    assert "until 2026-11-19" in text and "2,700.0B" in text
    assert r"\$1,744B" in text  # the net computed from this run
    assert r"\$2,934B gross" in text
    assert "40.6%" in text
    assert "In 2035" in text  # the donut closes inside the app's window
    assert "8.8% higher" in text
