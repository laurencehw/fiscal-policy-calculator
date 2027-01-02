"""Keeping P.L. 119-21's four temporary deductions after 2028, family by family.

The claims are the Treasury's counts for tax year 2025, and nothing is fitted to a published score.
So these tests hold the inputs, the law, the timing and the gaps.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model.cbo_income_detail import series
from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_table import HIGHEST_FIFTH_SHARES, table_notes
from fiscal_model.edition import current_edition
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.temporary_deductions import (
    BANDS,
    CLAIMS_TAX_YEAR,
    INCOME_LIMITS,
    LAST_CURRENT_LAW_TAX_YEAR,
    TemporaryDeductionPolicy,
    arrival,
    car_loans_in,
    claims_growth,
    create_keep_temporary_deduction,
    in_tax_year,
    load_claims,
    older_people_counted,
    one_years_loans,
)

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

DEDUCTIONS = ("tips", "overtime", "senior", "car_loan")
COUNTED_IN_BANDS = ("tips", "overtime", "car_loan")
FIRST = LAST_CURRENT_LAW_TAX_YEAR + 1

#: (FY2025-2034 cost, FY2026-2035 cost, CBO 61466), $ billions.
EXPECTED = {
    "tips": (38.4, 46.7, 52.0),
    "overtime": (81.6, 97.9, 137.0),
    "senior": (154.7, 182.3, 129.0),
    "car_loan": (10.6, 12.5, 66.0),
}


def _score(deduction: str, start_year: int):
    policy = create_keep_temporary_deduction(deduction, start_year=start_year)
    return FiscalPolicyScorer(start_year=start_year, use_real_data=False).score_policy(
        policy, dynamic=False
    )


def _band(income: np.ndarray) -> np.ndarray:
    return np.searchsorted([100_000.0, 200_000.0], income, side="right")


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
    result = _score(deduction, 2026)
    path = dict(zip(result.years, result.final_deficit_effect, strict=True))
    tail = 1.0 - arrival(current_edition(), deduction).share
    first, second = (in_tax_year(deduction, year).cost() for year in (FIRST, FIRST + 1))
    assert path[FIRST] == pytest.approx((1.0 - tail) * first)
    assert path[FIRST + 1] == pytest.approx((1.0 - tail) * second + tail * first)


def test_what_arrives_late_comes_from_how_the_joint_committees_estimate_ends():
    """With these shares its last two fiscal years follow from the two last tax years."""
    shares = {d: arrival(current_edition(), d).share for d in DEDUCTIONS}
    assert shares == {"tips": 0.37, "overtime": 0.65, "senior": 0.56, "car_loan": 0.52}
    for deduction in COUNTED_IN_BANDS:
        last, after = load_claims()[deduction].last_fiscal_years or (0.0, 0.0)
        late = 1.0 - shares[deduction]
        whole = after / late
        growth = claims_growth(deduction, 2028) / claims_growth(deduction, 2027)
        assert (1.0 - late) * whole + late * whole / growth == pytest.approx(last, rel=0.01)


@pytest.mark.parametrize("deduction", DEDUCTIONS)
def test_a_window_that_opens_in_2029_has_nothing_from_the_year_before(deduction):
    policy = create_keep_temporary_deduction(deduction)
    assert not policy.is_active(LAST_CURRENT_LAW_TAX_YEAR)
    assert policy.is_active(FIRST)


@pytest.mark.parametrize("deduction", COUNTED_IN_BANDS)
def test_the_file_has_the_treasurys_claims_of_2025(deduction):
    """Its number of returns in each band, and its average claim."""
    claims, year = load_claims()[deduction], in_tax_year(deduction, CLAIMS_TAX_YEAR)
    band = _band(year.families["agi"].to_numpy(dtype=float))
    found = np.bincount(band, weights=year.claiming.sum(axis=0), minlength=3) / 1e6
    assert found == pytest.approx(
        [claims.claimants_millions * claims.band_shares[name] for name in BANDS]
    )
    assert year.claims() == pytest.approx(claims.total_billions)


def test_older_people_claim_what_the_treasury_counted():
    """What the law gives the people on the file is 5% under the Treasury's count."""
    claims = load_claims()["senior"]
    year = in_tax_year("senior", CLAIMS_TAX_YEAR)
    assert older_people_counted(current_edition()) == pytest.approx(1.051, abs=0.002)
    assert year.claims() == pytest.approx(claims.total_billions)
    # The bands are not set to the Treasury's. They come out within four points of them.
    returns = np.bincount(
        _band(year.families["agi"].to_numpy(dtype=float)),
        weights=year.claiming.sum(axis=0),
        minlength=3,
    )
    assert returns / returns.sum() == pytest.approx(
        [claims.band_shares[name] for name in BANDS], abs=0.04
    )


def test_claims_track_cbos_own_projection_of_the_four_deductions():
    """The check nothing is fitted to: CBO prints the four as one line. Mine are 2% to 3% under."""
    cbo = series(current_edition(), "rev_iit_additional_deductions")
    for year in range(CLAIMS_TAX_YEAR, LAST_CURRENT_LAW_TAX_YEAR + 1):
        model = sum(in_tax_year(deduction, year).claims() for deduction in DEDUCTIONS)
        assert -0.035 < model / cbo[year] - 1.0 < 0.0, year


def test_the_gaps_have_opposite_signs_so_the_sum_is_not_accuracy():
    gaps = {d: row / cbo - 1.0 for d, (row, _, cbo) in EXPECTED.items()}
    assert gaps["senior"] == pytest.approx(0.199, abs=0.01)
    assert all(gaps[d] < -0.2 for d in ("tips", "overtime", "car_loan"))


class TestTheLaw:
    def test_income_limits_take_whole_steps(self):
        """26 U.S.C. 224(b)(2) and 163(h)(4)(C)(ii). A part of $1,000 counts for car loans alone."""
        income = np.array([150_000.0, 150_999.0, 160_500.0, 300_000.0, 310_000.0])
        alone, couple = np.zeros(5, dtype=bool), np.ones(5, dtype=bool)
        tips = INCOME_LIMITS["tips"]
        assert tips.left_of(7_000.0, income, alone).tolist() == [7_000, 7_000, 6_000, 0, 0]
        assert tips.left_of(7_000.0, income, couple).tolist() == [7_000] * 4 + [6_000]
        loans = INCOME_LIMITS["car_loan"]
        above = np.array([100_000.0, 100_001.0, 101_000.0, 101_001.0, 200_001.0])
        assert loans.left_of(1_800.0, above, alone).tolist() == [1_800, 1_600, 1_600, 1_400, 0]
        assert loans.left_of(1_800.0, above, couple).tolist() == [1_800] * 4 + [1_600]

    @pytest.mark.parametrize("deduction", DEDUCTIONS)
    def test_nobody_above_the_limits_claims(self, deduction):
        year = in_tax_year(deduction, FIRST)
        income = year.families["agi"].to_numpy(dtype=float)
        couple = year.families["married"].to_numpy() == 1
        if deduction == "senior":
            # 6% of the income above the limit takes away $6,000 a person after another $100,000.
            gone = np.where(couple, 250_000.0, 175_000.0)
        else:
            limit = INCOME_LIMITS[deduction]
            each = load_claims()[deduction].average_deduction_dollars * 1.5
            # A few claims are larger than one and a half times the average after a few years.
            gone = 20_000 + np.where(couple, limit.couple, limit.other) + each / limit.off_per_1000 * 1_000
        assert year.deducted[:, income > gone].max() == 0.0
        assert year.saved[:, income > 500_000].max() == pytest.approx(0.0, abs=1e-6)

    def test_the_limits_stay_in_dollars_so_they_take_more_away(self):
        """The law's amounts for older people are not raised with prices."""
        per_return = []
        for year in (FIRST, 2035):
            claims = in_tax_year("senior", year)
            older = (claims.families[["age_head", "age_spouse"]].to_numpy() >= 65).any(axis=1)
            filed = claims.families["filing_weight"].to_numpy(dtype=float)
            per_return.append(claims.claims() * 1e9 / filed[older].sum())
        assert per_return[1] < 0.95 * per_return[0]

    def test_a_social_security_number_is_needed_except_for_car_loans(self):
        for deduction in DEDUCTIONS:
            year = in_tax_year(deduction, FIRST)
            without = year.families["filer_without_number"].to_numpy() != 0
            assert without.any()
            claims = year.claiming[:, without].sum()
            assert (claims > 0.0) == (deduction == "car_loan"), deduction

    def test_who_needs_pay_for_it(self):
        """Overtime is for employees. Tips count in a person's own business too, 26 U.S.C. 224(c),
        and a car loan needs no pay, 163(h)(4)."""
        for deduction, alone in (("tips", True), ("overtime", False), ("car_loan", True)):
            year = in_tax_year(deduction, CLAIMS_TAX_YEAR)
            wages, own = (
                year.families[name].to_numpy(dtype=float) for name in ("wages", "self_employment")
            )
            claims = year.claiming.sum(axis=0)
            assert (claims[(wages <= 0.0) & (own > 7_000.0)].sum() > 0.0) == alone, deduction
            nothing = claims[(wages <= 0.0) & (own <= 0.0)].sum()
            assert (nothing > 0.0) == (deduction == "car_loan"), deduction

    @pytest.mark.parametrize("deduction", DEDUCTIONS)
    def test_a_deduction_raises_nobodys_tax(self, deduction):
        year = in_tax_year(deduction, FIRST)
        assert year.saved.min() >= -0.01
        # No more returns claim than there are, and a family saves less than it deducts.
        filed = year.families["filing_weight"].to_numpy(dtype=float)
        assert (year.claiming.sum(axis=0) <= filed + 1e-6).all()
        assert (year.saved <= 0.5 * year.deducted + 0.01).all()


def test_car_loans_run_off_over_the_life_of_the_loan():
    loans = one_years_loans()
    interest = [number * each for number, each in loans]
    assert loans[0] == (1.0, 1.0)
    assert interest[1] == max(interest)
    assert interest[-1] == pytest.approx(0.0, abs=0.05)
    # A loan made in December costs its first interest in January, and the last payments fall in
    # the first seven months of a calendar year.
    assert [round(number * 11) for number, _ in loans] == [11, 12, 12, 12, 12, 12, 7]
    # Only loans made after 2024 count, so claims grow until the pool is full. Then the amount of a
    # new loan grows with prices.
    growth = [claims_growth("car_loan", year) for year in range(2025, 2036)]
    assert growth == sorted(growth)
    assert growth[-1] / growth[-2] == pytest.approx(1.023, abs=0.005)
    assert len(car_loans_in(2027)) == 3
    assert car_loans_in(2027)[2] == pytest.approx(loans[2])


def test_every_car_loan_is_a_claim_of_its_own():
    """As many new loans every year. Above the income limit a family can save on its newest loan
    and on no other, and then only that one counts as a saving."""
    year = in_tax_year("car_loan", FIRST)
    numbers = [number for number, _ in car_loans_in(FIRST)]
    claims = load_claims()["car_loan"].claimants_millions
    assert year.claiming.sum(axis=1) / 1e6 == pytest.approx([claims * n for n in numbers])
    saves = (year.saved > 0.01) & (year.claiming > 0.0)
    assert (saves[1] & ~saves[-1]).any()
    families = create_keep_temporary_deduction("car_loan").changes_by_family(FIRST)
    own = year.families["claimed"].to_numpy() == 0
    less = families.loc[families["tax_change"] < -0.01, "weight"].sum()
    assert less == pytest.approx((year.claiming * saves)[:, own].sum())
    assert families["weight"].sum() == pytest.approx(year.families.loc[own, "weight"].sum())


def test_tips_and_overtime_grow_with_wages():
    wages = series(current_edition(), "rev_iit_wages")
    for deduction in ("tips", "overtime"):
        assert claims_growth(deduction, 2030) == pytest.approx(wages[2030] / wages[2025])


def test_an_unknown_deduction_is_refused():
    with pytest.raises(ValueError, match="Unknown deduction"):
        create_keep_temporary_deduction("lottery")


class TestWhoGetsIt:
    @pytest.mark.parametrize("deduction", DEDUCTIONS)
    def test_the_table_adds_up_and_nobody_pays_more(self, deduction):
        policy = create_keep_temporary_deduction(deduction)
        assert isinstance(policy, TemporaryDeductionPolicy)
        table = DistributionalEngine().analyze_policy(
            policy, group_type=IncomeGroupType.JCT_DOLLAR, year=FIRST
        )
        total = sum(r.tax_change_total for r in table.results)
        # The returns that dependents file for themselves are left out of every table.
        assert total == pytest.approx(policy.estimate_static_revenue_effect(0.0), rel=0.02)
        assert all(r.tax_change_total <= 0.0 for r in table.results)
        assert all(r.pct_with_increase == 0.0 for r in table.results)
        top = [r for r in table.results if r.income_group.floor >= 500_000]
        assert top
        assert all(r.tax_change_total == pytest.approx(0.0, abs=1e-9) for r in top)

    def test_the_notes_say_what_is_assumed_and_where_the_top_is_low(self):
        for deduction in DEDUCTIONS:
            policy = create_keep_temporary_deduction(deduction)
            table = DistributionalEngine().analyze_policy(
                policy, group_type=IncomeGroupType.QUINTILE, year=FIRST, equal_count=True
            )
            notes = " ".join(table_notes(policy, table))
            assert ("I assume" in notes) == (deduction != "senior")
            families = policy.changes_by_family(FIRST)
            on_the_table = -float((families["weight"] * families["tax_change"]).sum()) / 1e9
            of_dependents = 1.0 - on_the_table / in_tax_year(deduction, FIRST).cost()
            said = (0.0, 0.01) if "less than 1% of this tax cut" in notes else (0.005, 0.015)
            assert said[0] < of_dependents < said[1], deduction
            assert ("Tax Policy Center" in notes) == (deduction in HIGHEST_FIFTH_SHARES)
            if deduction in HIGHEST_FIFTH_SHARES:
                _, calculated = HIGHEST_FIFTH_SHARES[deduction]
                assert round(table.results[-1].share_of_total_change * 100) == calculated
