"""Keeping P.L. 119-21's four temporary deductions after 2028, family by family.

The claims are the Treasury's counts for tax year 2025, and nothing is fitted to a published score.
So these tests hold the inputs, the law, the timing and the gaps.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import temporary_deductions
from fiscal_model.cbo_income_detail import series
from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_table import HIGHEST_FIFTH_SHARES, table_notes
from fiscal_model.edition import current_edition
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.temporary_deductions import (
    BANDS,
    CLAIMS_TAX_YEAR,
    LAST_CURRENT_LAW_TAX_YEAR,
    LEAST_PAY,
    LIMITS,
    TemporaryDeductionPolicy,
    _by_pay,
    _returns_in,
    _rows,
    arrival,
    car_loans_in,
    claims_growth,
    create_keep_temporary_deduction,
    in_tax_year,
    load_by_pay,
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
    "tips": (34.8, 42.2, 52.0),
    "overtime": (104.3, 125.0, 137.0),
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
        tips = LIMITS["tips"]
        assert tips.left_of(7_000.0, income, alone).tolist() == [7_000, 7_000, 6_000, 0, 0]
        assert tips.left_of(7_000.0, income, couple).tolist() == [7_000] * 4 + [6_000]
        loans = LIMITS["car_loan"]
        above = np.array([100_000.0, 100_001.0, 101_000.0, 101_001.0, 200_001.0])
        assert loans.left_of(1_800.0, above, alone).tolist() == [1_800, 1_600, 1_600, 1_400, 0]
        assert loans.left_of(1_800.0, above, couple).tolist() == [1_800] * 4 + [1_600]

    def test_rounding_leaves_nothing_of_a_deduction_that_is_gone(self):
        """The average claim for car loans is nine steps of the income limit exactly. A trace of it
        made the number of claims depend on the processor."""
        gone = np.array([109_000.0])
        alone = np.zeros(1, dtype=bool)
        for trace in (-1e-11, 0.0, 1e-11):
            assert LIMITS["car_loan"].left_of(1_800.0 + trace, gone, alone).tolist() == [0.0]
        assert LIMITS["car_loan"].left_of(1_801.0, gone, alone).tolist() == [1.0]

    @pytest.mark.parametrize("deduction", DEDUCTIONS)
    def test_nobody_above_the_limits_claims(self, deduction):
        year = in_tax_year(deduction, FIRST)
        income = year.families["agi"].to_numpy(dtype=float)
        couple = year.families["married"].to_numpy() == 1
        if deduction == "senior":
            # 6% of the income above the limit takes away $6,000 a person after another $100,000.
            gone = np.where(couple, 250_000.0, 175_000.0)
        else:
            # What takes away the largest deduction that the law allows.
            limit = LIMITS[deduction]
            gone = np.where(couple, *limit.income) + 1_000 * (
                np.where(couple, *limit.most) / limit.off_per_1000
            )
        assert year.deducted[:, income >= gone].max() == 0.0
        assert year.saved[:, income >= gone].max() == pytest.approx(0.0, abs=1e-6)

    def test_no_claim_is_larger_than_the_law_allows(self):
        """$25,000 of tips on any return. Of overtime $25,000 for a couple and $12,500 for others."""
        income, couple = np.zeros(2), np.array([True, False])
        assert LIMITS["tips"].left_of(30_000.0, income, couple).tolist() == [25_000, 25_000]
        assert LIMITS["overtime"].left_of(30_000.0, income, couple).tolist() == [25_000, 12_500]
        # The largest amount first, and then the income limit.
        above = np.array([400_000.0, 200_000.0])
        assert LIMITS["overtime"].left_of(30_000.0, above, couple).tolist() == [15_000, 7_500]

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


class TestWhoClaimsTipsAndOvertime:
    """Inside a band of income the claims go by each earner's pay."""

    def test_the_treasurys_occupations_are_as_printed(self):
        rows = _rows("tipped_occupations_2023.csv")
        assert len(rows) == len({row["ttoc"] for row in rows}) == 68
        # The table prints 67.4% for all of them. One line repeats a part of another.
        (waxing,) = [row for row in rows if row["ttoc"] == "611"]
        (hair,) = [row for row in rows if row["ttoc"] == "603"]
        assert waxing["soc"] in hair["soc"].split()
        of_all = sum(float(row["of_all_tips"] or 0) for row in rows if row is not waxing)
        assert of_all == pytest.approx(67.4)
        codes = [code for row in rows for code in row["survey_codes"].split()]
        assert len(codes) == len(set(codes)) == 57
        # An occupation without a code in the survey says why it is left out.
        assert all(bool(row["survey_codes"]) != bool(row["left_out"]) for row in rows)
        assert all(0.0 <= float(row["with_tips"] or 0) <= 100.0 for row in rows)

    def test_tips_go_to_low_pay_and_overtime_to_the_middle(self):
        rows = _rows("tips_overtime_by_pay_2025.csv")
        people = [int(row["people"]) for row in rows]
        assert len(rows) == 20
        assert sum(people) == 109_588
        assert min(people) > 5_000
        pay = [float(row["weekly_pay_from"]) for row in rows]
        assert pay == sorted(pay)
        tips, overtime = load_by_pay("tips"), load_by_pay("overtime")
        assert tips.chance[0] == max(tips.chance) > 50 * tips.chance[-1]
        assert 9 <= int(overtime.chance.argmax()) <= 13
        assert overtime.chance.max() > 2 * overtime.chance[-1] > 5 * overtime.chance[0]

    @pytest.mark.parametrize("deduction", ("tips", "overtime"))
    def test_nobody_deducts_more_than_the_pay_allows(self, deduction):
        found = load_by_pay(deduction)
        assert (found.chance > 0.0).all()
        assert found.chance.max() < 1.0
        assert found.share_of_pay.max() <= 1.0 / LEAST_PAY[deduction]

    def test_either_of_a_couple_can_claim(self):
        """The filer and the spouse each have the figures of their own pay."""
        who = _returns_in(CLAIMS_TAX_YEAR)
        filer, spouse = _by_pay(who, "overtime").chance
        wages = who.families["wages"].to_numpy(dtype=float)
        of_spouse = who.families["wages_spouse"].to_numpy(dtype=float)
        assert ((spouse > 0.0) == (of_spouse > 0.0)).all()
        assert ((filer > 0.0) == (wages - of_spouse > 0.0)).all()
        # One who earns the same has the same chance, on a return of one person or of two.
        same = wages == 50_000.0
        if same.any():
            assert len(np.unique(filer[same & (of_spouse == 0.0)])) <= 1

    def test_claims_go_by_pay_and_not_by_the_return(self):
        """More low-paid people have tips, and more people in the middle have overtime."""
        for deduction, higher in (("tips", 0), ("overtime", 1)):
            year = in_tax_year(deduction, CLAIMS_TAX_YEAR)
            families = year.families
            wages = families["wages"].to_numpy(dtype=float)
            filed = families["filing_weight"].to_numpy(dtype=float)
            alone = (families["married"].to_numpy() == 0) & (
                families["agi"].to_numpy(dtype=float) < 100_000.0
            )
            part = []
            for least, most in ((15_000.0, 25_000.0), (55_000.0, 65_000.0)):
                there = alone & (wages >= least) & (wages < most)
                part.append(year.claiming.sum(axis=0)[there].sum() / filed[there].sum())
            assert part[higher] > 2 * part[1 - higher], deduction

    def test_what_the_page_says_of_claims_that_save_nothing(self, monkeypatch):
        """Nearly half of them for tips, and a quarter more cost if only people with taxable income
        had claimed."""
        from fiscal_model.microsim.year_law import calculator_in

        as_it_is = in_tax_year("tips", FIRST)
        nothing = as_it_is.claiming[as_it_is.saved < 1.0].sum() / as_it_is.claiming.sum()
        assert 0.42 < nothing < 0.50

        def with_taxable_income(year):
            who = _returns_in(year)
            if year != CLAIMS_TAX_YEAR:
                return who
            taxed = calculator_in(year).calculate(who.families)["taxable_income"].to_numpy() > 0.0
            return who._replace(number=who.number & taxed)

        monkeypatch.setattr(temporary_deductions, "_returns_in", with_taxable_income)
        temporary_deductions._claims_of_2025.cache_clear()
        try:
            others = in_tax_year("tips", FIRST).cost()
        finally:
            temporary_deductions._claims_of_2025.cache_clear()
        assert 0.22 < others / as_it_is.cost() - 1.0 < 0.28

    def test_the_script_leaves_out_salaries_farms_and_short_weeks(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from build_tips_overtime_by_pay import in_a_year, table_by_pay

        who = {
            # A waiter, a cook with overtime, a farm worker, a nurse, a manager with a salary.
            "occupation": np.array([4110, 9999, 6050, 3255, 10]),
            "major": np.array([3, 3, 6, 2, 1]),
            "hourly": np.array([1, 1, 1, 1, 2]),
            "wage": np.array([1_000, 2_000, 1_500, 4_000, 0]),
            "pay": np.array([30_000, 90_000, 91_000, 160_000, 300_000]),
            "hours": np.array([30, 45, 60, 40, 60]),
            "weight": np.full(5, 1e4),
        }
        low, high = table_by_pay(who, groups=2)
        assert (low["people"], high["people"]) == (2, 3)
        assert low["tips"] == pytest.approx(0.746 / 2)
        assert low["overtime"] == pytest.approx(1 / 2)
        assert low["overtime_of_pay"] == pytest.approx(0.5 * 20 * 5 / 900)
        assert high["overtime"] == high["tips"] == 0.0
        assert in_a_year(who)["the extra half of overtime pay"] == pytest.approx(
            50.0 * 52 / 11 / 1e9
        )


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
        # A couple with $25,000 of tips keeps some of the deduction up to $550,000 of income.
        top = [r for r in table.results if r.income_group.floor >= 500_000]
        assert top
        assert all(abs(r.tax_change_total) < 0.001 * abs(total) for r in top)

    def test_the_notes_say_what_is_assumed_and_what_another_table_has(self):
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
