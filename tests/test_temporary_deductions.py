"""Lane BL1: keeping P.L. 119-21's four temporary deductions after 2028.

The claims are Treasury's counts for tax year 2025 and nothing is fitted to a
published score, so these tests pin the inputs, the timing and the misses.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from fiscal_model.cbo_income_detail import series
from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.edition import current_edition
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.temporary_deductions import (
    LAST_CURRENT_LAW_TAX_YEAR,
    TemporaryDeductionPolicy,
    band_values,
    car_loan_interest_by_age,
    claims_growth,
    create_keep_temporary_deduction,
    load_claims,
    marginal_value,
)

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

ROOT = Path(__file__).resolve().parents[1]
DEDUCTIONS = ("tips", "overtime", "senior", "car_loan")

#: (FY2025-2034 cost, FY2026-2035 cost, CBO 61466), $ billions.
EXPECTED = {
    "tips": (37.3, 45.2, 52.0),
    "overtime": (81.6, 97.9, 137.0),
    "senior": (185.2, 220.0, 129.0),
    "car_loan": (12.8, 15.2, 66.0),
}


def _score(deduction: str, start_year: int):
    policy = create_keep_temporary_deduction(deduction, start_year=start_year)
    return FiscalPolicyScorer(start_year=start_year, use_real_data=False).score_policy(
        policy, dynamic=False
    )


@pytest.mark.parametrize("deduction", DEDUCTIONS)
def test_scores_on_both_windows(deduction):
    row, preset, _ = EXPECTED[deduction]
    assert _score(deduction, 2025).total_10_year_cost == pytest.approx(row, abs=0.06)
    assert _score(deduction, 2026).total_10_year_cost == pytest.approx(preset, abs=0.06)


@pytest.mark.parametrize("deduction", DEDUCTIONS)
def test_years_already_in_law_cost_nothing(deduction):
    result = _score(deduction, 2025)
    path = dict(zip(result.years, result.final_deficit_effect, strict=True))
    for year, value in path.items():
        if year <= LAST_CURRENT_LAW_TAX_YEAR:
            assert value == 0.0, year
        else:
            assert value > 0.0, year


@pytest.mark.parametrize("deduction", DEDUCTIONS)
def test_first_fiscal_year_leaves_the_tail_to_the_next(deduction):
    policy = create_keep_temporary_deduction(deduction)
    tail = load_claims()[deduction].next_fiscal_year_share
    assert policy.fiscal_year_cost(2029) == pytest.approx(
        (1.0 - tail) * policy.tax_year_cost(2029)
    )
    assert policy.fiscal_year_cost(2030) == pytest.approx(
        (1.0 - tail) * policy.tax_year_cost(2030) + tail * policy.tax_year_cost(2029)
    )


def test_claims_track_cbos_own_projection_of_the_four_deductions():
    """The check nothing is fitted to: CBO prints the four as one line."""
    cbo = series(current_edition(), "rev_iit_additional_deductions")
    for year in range(2025, 2029):
        model = sum(
            load_claims()[d].total_billions * claims_growth(d, year) for d in DEDUCTIONS
        )
        assert model == pytest.approx(cbo[year], rel=0.025), year


def test_the_errors_have_opposite_signs_so_the_sum_is_not_accuracy():
    errors = {d: row / cbo - 1.0 for d, (row, _, cbo) in EXPECTED.items()}
    assert errors["senior"] > 0.35
    assert all(errors[d] < -0.25 for d in ("tips", "overtime", "car_loan"))


def test_marginal_values_are_income_tax_rates_and_rise_with_income():
    for deduction in DEDUCTIONS:
        values = band_values()[deduction]
        assert values["under_100k"] < values["100k_200k"]
        assert 0.09 < marginal_value(deduction) < 0.15


def test_car_loan_cohorts_run_off_over_the_life_of_the_loan():
    by_age = car_loan_interest_by_age()
    assert by_age[0] == 1.0
    assert by_age[1] == max(by_age)
    assert by_age[-1] == pytest.approx(0.0, abs=0.05)
    # Only post-2024 loans qualify, so claims grow until the pool is full.
    growth = [claims_growth("car_loan", y) for y in range(2025, 2035)]
    assert growth == sorted(growth)
    assert growth[-1] == pytest.approx(growth[-3], rel=0.01)


def test_an_unknown_deduction_is_refused():
    with pytest.raises(ValueError, match="Unknown deduction"):
        create_keep_temporary_deduction("lottery")


@pytest.mark.parametrize("deduction", DEDUCTIONS)
def test_who_gets_it_adds_up_and_nobody_pays_more(deduction):
    policy = create_keep_temporary_deduction(deduction)
    assert isinstance(policy, TemporaryDeductionPolicy)
    table = DistributionalEngine().analyze_policy(policy, group_type=IncomeGroupType.JCT_DOLLAR)
    total = sum(r.tax_change_total for r in table.results)
    assert total == pytest.approx(policy.estimate_static_revenue_effect(0.0), rel=0.02)
    assert all(r.tax_change_total <= 0.0 for r in table.results)
    assert all(r.pct_with_increase == 0.0 for r in table.results)


def test_the_generated_marginal_values_rebuild():
    """The committed file is what the script writes from the committed inputs."""
    path = ROOT / "fiscal_model" / "data_files" / "deductions" / "marginal_values.csv"
    before = path.read_bytes()
    try:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_deduction_inputs.py"), "--offline"],
            check=True,
            capture_output=True,
            cwd=ROOT,
        )
        after = path.read_bytes()
    finally:
        path.write_bytes(before)
    assert after.replace(b"\r\n", b"\n") == before.replace(b"\r\n", b"\n")
