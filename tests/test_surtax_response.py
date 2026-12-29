"""A surtax reaches wages and capital gains, and each responds in its own way.

``planning/lanes/REVIEW_congress_surtax.md`` sections 3 and 9 have the rules these
tests hold: which part of the income gets which response, how a surtax with steps is
put together, and how a threshold moves from year to year.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy
from fiscal_model import cbo_tax_parameters as ctp
from fiscal_model.baseline import BaselineVintage, CBOBaseline
from fiscal_model.behavioral_weight import income_above
from fiscal_model.data.capital_gains import CapitalGainsBaseline
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.income_classes import Growth, TaxYear, classes_in, law_in
from fiscal_model.policies import CapitalGainsPolicy, IncomeSurtaxPolicy, SurtaxStep
from fiscal_model.scoring_engine import income_base_ratio, income_per_return_ratio
from fiscal_model.surtax import (
    SurtaxYear,
    as_floors,
    lost_per_dollar,
    people_above,
    share_from_gains,
)

YEAR = 2023
#: The IRS's tables as they are, under the law of their own year.
AS_COUNTED = TaxYear(YEAR, Growth(), law_in("cbo_feb_2026", YEAR))


def _surtax(rate: float = 0.02, threshold: float = 1_000_000.0, **changes) -> TaxPolicy:
    fields = {
        "name": "surtax",
        "description": "a surtax on AGI",
        "policy_type": PolicyType.INCOME_TAX,
        "rate_change": rate,
        "affected_income_threshold": threshold,
        "ordinary_income_base": False,
        "income_measure": "agi",
        "start_year": 2026,
        "duration_years": 10,
    }
    return TaxPolicy(**{**fields, **changes})


def _score(policy: TaxPolicy):
    return FiscalPolicyScorer(start_year=2026, use_real_data=True).score_policy(policy)


def _by_tax_year(policy: TaxPolicy):
    """The score before its money is counted in the fiscal years it arrives in."""
    return _score(policy).tax_years


def _in(year: int, policy: TaxPolicy) -> SurtaxYear:
    """What the surtax falls on in one tax year."""
    return FiscalPolicyScorer(start_year=2026, use_real_data=True).surtax_in_year(policy, year)


def _two_points_on_gains() -> CapitalGainsPolicy:
    return CapitalGainsPolicy(
        name="gains",
        description="two points on every gains rate",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.02,
        start_year=2026,
        duration_years=10,
    )


def _floors(threshold: float, **by_status: float):
    return as_floors({status: by_status.get(status, threshold) for status in FILING_STATUSES})


# ---------------------------------------------------------------------------
# The people above a threshold
# ---------------------------------------------------------------------------


def test_everyone_is_above_a_threshold_of_zero():
    people = people_above(_floors(0.0), "agi", AS_COUNTED)
    agi = sum(cell.total_agi for cell in IRSSOIData().get_bracket_distribution(YEAR))
    gains = sum(
        bracket.realizations_billions
        for bracket in CapitalGainsBaseline().get_brackets_above_threshold(YEAR, 0.0)
    )
    assert people.income == pytest.approx(agi, rel=2e-3)
    assert people.total_gains == pytest.approx(gains, rel=1e-9)


@pytest.mark.parametrize("threshold", [20_000.0, 100_000.0, 1_000_000.0, 10_000_000.0])
def test_gains_above_a_class_boundary_are_those_of_the_gains_pages(threshold):
    """At a boundary of the IRS tables no class is split, so nothing is estimated."""
    here = dict(people_above(_floors(threshold), "agi", AS_COUNTED).gains)
    there = {
        (bracket.statutory_rate, bracket.niit_rate): bracket.realizations_billions
        for bracket in CapitalGainsBaseline().get_brackets_above_threshold(YEAR, threshold)
    }
    assert here == pytest.approx(there, rel=1e-9)


def test_all_the_income_of_the_people_above_is_counted():
    """Not only the part above the threshold: that part plus the threshold of each."""
    floors = {"joint": 2_000_000.0, "separate": 1e6, "head_of_household": 1e6, "single": 1e6}
    split = IRSSOIData().get_filers_by_status_thresholds(
        year=YEAR, thresholds=floors, income_measure="agi"
    )
    expected = split["marginal_income_dollars"] + sum(
        floors[status] * row["num_filers"] for status, row in split["by_status"].items()
    )
    assert people_above(as_floors(floors), "agi", AS_COUNTED).income == pytest.approx(
        expected / 1e9, rel=1e-6
    )


def test_a_higher_threshold_for_couples_leaves_their_gains_below_it_out():
    pooled = people_above(_floors(1_000_000.0), "agi", AS_COUNTED)
    couples_from_two = people_above(_floors(1_000_000.0, joint=2_000_000.0), "agi", AS_COUNTED)
    everyone_from_two = people_above(_floors(2_000_000.0), "agi", AS_COUNTED)
    assert everyone_from_two.total_gains < couples_from_two.total_gains < pooled.total_gains


# ---------------------------------------------------------------------------
# The two responses
# ---------------------------------------------------------------------------


def test_a_small_change_gives_the_formula_the_engine_uses_elsewhere():
    linear = 0.25 * 0.0001 * 0.37 / 0.63
    assert lost_per_dollar(0.37, 0.0001, 0.25) == pytest.approx(0.37 * linear / 0.37, rel=1e-3)


def test_a_large_surtax_loses_more_than_the_formula_for_a_small_one():
    """Each dollar no longer reported loses the surtax too, not only today's rate."""
    linear = 0.25 * 0.10 * 0.37 / 0.63
    assert lost_per_dollar(0.37, 0.10, 0.25) / linear == pytest.approx(1.354, abs=0.001)


def test_no_response_without_an_elasticity():
    assert lost_per_dollar(0.37, 0.10, 0.0) == 0.0
    result = _score(_surtax(taxable_income_elasticity=0.0))
    assert result.behavioral_offset == pytest.approx([0.0] * 10)


@pytest.fixture
def gains_page(monkeypatch) -> CapitalGainsPolicy:
    """Two points on every gain, on the gains of the IRS's tables as they are.

    That is what a surtax falls on outside a run. A change of the gains rates takes the gains of
    the year it is asked about there.
    """
    monkeypatch.setattr(
        CapitalGainsPolicy,
        "brackets_in",
        lambda self, year, use_real_data=True: self.get_brackets(use_real_data=use_real_data),
    )
    return _two_points_on_gains()


def test_gains_respond_as_on_the_capital_gains_pages(gains_page):
    """Of the same gains, two points on all income and two points on every gain lose as much."""
    surtax = _surtax(0.02, 0.0)
    amount = surtax.estimate_static_revenue_effect(0.0)
    for year in (2026, 2027, 2035):
        response = surtax.surtax_response(amount, year)
        assert response is not None
        lost = gains_page.estimate_behavioral_offset(0.0, years_since_start=year - 2026)
        assert response.gains == pytest.approx(lost, rel=1e-6)


def test_the_gains_that_respond_are_the_ones_that_are_taxed():
    """And a change of the gains rates falls on the same ones, in every year of a run."""
    surtax = _surtax(0.02, 0.0)
    result = _by_tax_year(surtax)
    for year in (2027, 2030, 2035):
        in_year = _in(year, surtax)
        classes = classes_in(YEAR, in_year.tax_year.growth)
        taxed = 0.02 * classes.all_gains
        static = float(result.static[year - 2026])
        # A surtax from the first dollar leaves out the losses of the class without income.
        assert static * share_from_gains(in_year) == pytest.approx(taxed, rel=5e-3)
        page = _two_points_on_gains()
        by_rate = _by_tax_year(page)
        everybodys = sum(bracket.realizations_billions for bracket in page.brackets_in(year))
        assert everybodys == pytest.approx(classes.all_gains)
        assert float(by_rate.static[year - 2026]) == pytest.approx(0.02 * classes.all_gains)
        # A surtax from the first dollar loses on them what two points on every gain do.
        assert surtax.surtax_response(static, year).gains == pytest.approx(
            float(by_rate.response[year - 2026])
        )


def test_other_income_keeps_the_response_it_had_on_its_own_part():
    """The old share of the whole amount, times the part that is not gains."""
    points = 0.0001
    surtax = _surtax(points, 1_000_000.0)
    year = 2030
    static = float(_by_tax_year(surtax).static[year - 2026])
    response = surtax.surtax_response(static, year)
    assert response is not None
    in_year = _in(year, surtax)
    gains = share_from_gains(in_year)
    # Everybody up there is in the top bracket, so the paper's formula is enough.
    classes = classes_in(YEAR, in_year.tax_year.growth)
    in_top, below = income_above(
        classes.by_status, in_year.steps[0][0], "agi", in_year.tax_year.law
    )
    assert below.income == 0.0
    kept = in_top.marginal_rate / (1 - in_top.marginal_rate)
    weight = kept * in_top.income / in_top.above
    assert 0.25 < gains < 0.45
    assert response.other_income / static == pytest.approx(0.25 * weight * (1 - gains), rel=2e-3)


def test_the_share_of_gains_counts_every_step_with_its_own_rate():
    lower, higher = _floors(10_000_000.0), _floors(25_000_000.0)
    first, second = (people_above(floors, "agi", AS_COUNTED) for floors in (lower, higher))
    both = SurtaxYear(((lower, 0.05), (higher, 0.03)), "agi", AS_COUNTED)
    assert share_from_gains(both) == pytest.approx(
        (0.05 * first.total_gains + 0.03 * second.total_gains)
        / (0.05 * first.income + 0.03 * second.income)
    )


def test_the_first_year_loses_the_most_on_gains():
    """Sales are brought forward, so fewer are left for the first year."""
    surtax = _surtax(0.05)
    lost = [
        surtax.surtax_response(float(static), year).gains
        for static, year in zip(_by_tax_year(surtax).static, range(2026, 2036), strict=True)
    ]
    assert lost[0] > 1.5 * lost[1]
    assert all(amount > 0 for amount in lost)


def test_the_tax_on_sales_brought_forward_is_that_of_the_capital_gains_pages(gains_page):
    """The first year only, at today's rates, and none of it in the first year's own response."""
    surtax = _surtax(0.02, 0.0)
    amount = surtax.estimate_static_revenue_effect(0.0)
    first = surtax.surtax_response(amount, 2026)
    assert first.tax_on_early_sales == pytest.approx(gains_page.tax_on_early_sales(), rel=1e-6)
    assert first.tax_on_early_sales > 0
    assert first.total == first.gains + first.other_income
    assert surtax.surtax_response(amount, 2027).tax_on_early_sales == 0.0


def test_the_two_parts_add_up_to_the_offset_in_the_result():
    surtax = _surtax(0.05)
    by_tax_year = _by_tax_year(surtax)
    for static, offset, year in zip(
        by_tax_year.static, by_tax_year.response, range(2026, 2036), strict=True
    ):
        assert surtax.surtax_response(float(static), year).total == pytest.approx(float(offset))


def test_a_cut_recovers_some_of_its_cost():
    result = _score(_surtax(-0.02))
    assert all(static < 0 for static in result.static_revenue_effect)
    assert all(offset < 0 for offset in result.behavioral_offset)


@pytest.mark.parametrize("year", IRSSOIData().get_data_years_available())
def test_every_year_of_irs_data_can_be_scored(year):
    """The older app lets a reader pick the year. The IRS table by filing status, which
    says who is above a threshold, is in the repository for the newest one only."""
    result = _score(_surtax(rate=0.05, data_year=year))
    kept = -result.final_deficit_effect.sum() / result.static_revenue_effect.sum()
    # Gains were a larger part of these incomes in some years than in others.
    assert 0.3 < kept < 0.6

    split = classes_in(year, Growth()).by_status
    for index, pooled in enumerate(IRSSOIData().get_bracket_distribution(year)):
        cells = [split[status][index] for status in FILING_STATUSES]
        assert sum(cell.total_agi for cell in cells) == pytest.approx(pooled.total_agi)
        assert sum(cell.num_returns for cell in cells) == pytest.approx(pooled.num_returns)
        assert all(cell.year == year for cell in cells)


def test_a_change_to_ordinary_rates_is_untouched():
    """Gains are not in its base, and everybody above $1 million is in the top bracket."""
    policy = TaxPolicy(
        name="ordinary",
        description="two points on ordinary income",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=1_000_000.0,
        start_year=2026,
        duration_years=10,
    )
    result = _score(policy)
    assert not policy.is_surtax()
    assert policy.surtax_response(1.0, 2026) is None
    years = result.tax_years
    scorer = FiscalPolicyScorer(baseline=result.baseline)
    shares = [
        policy.taxable_income_elasticity * scorer.base_of_rate_change(policy, int(year)).weight
        for year in result.years
    ]
    assert years.response == pytest.approx(years.static * np.array(shares))
    assert 0.22 < min(shares) and max(shares) < 0.24


# ---------------------------------------------------------------------------
# A surtax with steps
# ---------------------------------------------------------------------------


def _stepped(**changes) -> IncomeSurtaxPolicy:
    fields = {
        "name": "two steps",
        "description": "5% above $10 million and 3% more above $25 million",
        "policy_type": PolicyType.INCOME_TAX,
        "rate_change": 0.05,
        "affected_income_threshold": 10_000_000.0,
        "threshold_by_filing_status": {"separate": 5_000_000.0},
        "further_steps": (SurtaxStep(0.03, 25_000_000.0, {"separate": 12_500_000.0}),),
        "threshold_indexation": "nominal",
        "ordinary_income_base": False,
        "income_measure": "agi",
        "start_year": 2026,
        "duration_years": 10,
    }
    return IncomeSurtaxPolicy(**{**fields, **changes})


@pytest.mark.parametrize("indexation", ["income", "nominal", "prices"])
def test_what_a_stepped_surtax_taxes_is_the_sum_of_its_steps(indexation):
    first = _surtax(
        0.05, 10_000_000.0,
        threshold_by_filing_status={"separate": 5_000_000.0}, threshold_indexation=indexation,
    )
    second = _surtax(
        0.03, 25_000_000.0,
        threshold_by_filing_status={"separate": 12_500_000.0}, threshold_indexation=indexation,
    )
    both = _score(_stepped(threshold_indexation=indexation))
    apart = _score(first), _score(second)
    assert both.tax_years.static == pytest.approx(
        sum(step.tax_years.static for step in apart), rel=1e-9
    )
    # The share that is gains, which arrive later, comes from a second count of the same people.
    assert both.static_revenue_effect == pytest.approx(
        sum(step.static_revenue_effect for step in apart), rel=1e-4
    )


def test_people_at_the_top_respond_to_the_whole_rate():
    """Below the second step people face 5 points more, and above it 8, not 5 and 3."""
    first = {"threshold": 10_000_000.0, "threshold_by_filing_status": {"separate": 5_000_000.0}}
    second = {"threshold": 25_000_000.0, "threshold_by_filing_status": {"separate": 12_500_000.0}}

    def lost_on_wages(policy) -> float:
        static = float(_by_tax_year(policy).static[4])
        return policy.surtax_response(static, 2030).other_income

    in_five = lost_on_wages(_surtax(0.05, **first, threshold_indexation="nominal"))
    top_in_five = lost_on_wages(_surtax(0.05, **second, threshold_indexation="nominal"))
    top_in_eight = lost_on_wages(_surtax(0.08, **second, threshold_indexation="nominal"))
    assert lost_on_wages(_stepped()) == pytest.approx(in_five - top_in_five + top_in_eight, rel=1e-6)


def test_a_surtax_without_further_steps_is_the_plain_one():
    plain = _score(_surtax(0.05, threshold_indexation="nominal"))
    stepped = _score(
        _stepped(
            affected_income_threshold=1_000_000.0,
            threshold_by_filing_status=None,
            further_steps=(),
        )
    )
    assert stepped.final_deficit_effect == pytest.approx(plain.final_deficit_effect)


def test_steps_have_to_climb_and_need_all_income():
    with pytest.raises(ValueError, match="higher threshold"):
        _stepped(further_steps=(SurtaxStep(0.03, 9_000_000.0),))
    with pytest.raises(ValueError, match="ordinary_income_base"):
        _stepped(ordinary_income_base=True, income_measure="taxable_income")
    with pytest.raises(ValueError, match="dollars"):
        _stepped(threshold_indexation="statutory", threshold_bracket_index=4)


# ---------------------------------------------------------------------------
# How a threshold moves
# ---------------------------------------------------------------------------


def test_a_price_indexed_threshold_starts_at_the_source_s_amount_and_follows_prices():
    policy = _surtax(
        threshold=100_000.0, threshold_by_filing_status={"joint": 200_000.0},
        threshold_indexation="prices", threshold_schedule_vintage="cbo_feb_2024", start_year=2025,
    )
    assert policy.statutory_thresholds_for_year(2025)["joint"] == 200_000.0
    in_2034 = policy.statutory_thresholds_for_year(2034)
    prices = ctp.price_factor("cbo_feb_2024", 2025, 2034)
    assert 1.15 < prices < 1.30
    assert in_2034["joint"] == pytest.approx(200_000.0 * prices)
    assert in_2034["single"] == pytest.approx(100_000.0 * prices)


def test_a_fixed_threshold_stays_where_the_bill_puts_it():
    policy = _surtax(threshold=1_000_000.0, threshold_indexation="nominal")
    assert set(policy.statutory_thresholds_for_year(2035).values()) == {1_000_000.0}


def test_a_surtax_above_the_standard_deduction_reads_the_law_of_each_year():
    """CBO's own words: the standard deduction, the exemption and the fourth bracket."""
    vintage = "cbo_feb_2024"
    policy = _surtax(
        threshold=109_225.0, threshold_indexation="statutory", threshold_bracket_index=4,
        threshold_schedule_vintage=vintage, start_year=2023,
    )
    in_2023 = policy.statutory_thresholds_for_year(2023)
    assert in_2023 == {
        "joint": 218_450.0, "separate": 109_225.0,
        "head_of_household": 116_150.0, "single": 109_225.0,
    }
    exemption = ctp.parameter(vintage, "tp_personal_exemption", 2027)
    assert exemption > 5_000
    in_2027 = policy.statutory_thresholds_for_year(2027)
    for status, people in (("joint", 2), ("single", 1)):
        suffix = ctp.FILING_STATUS_SUFFIX[status]
        assert in_2027[status] == pytest.approx(
            ctp.parameter(vintage, f"tp_std_deduction_{suffix}", 2027)
            + people * exemption
            + ctp.bracket_floor(vintage, 4, status, 2027)
        )


def test_the_personal_exemption_is_gone_from_an_edition_that_has_abolished_it():
    allowances = ctp.standard_allowances_by_status("cbo_feb_2026", 2030)
    assert allowances["single"] == ctp.parameter("cbo_feb_2026", "tp_std_deduction_single", 2030)


def test_a_threshold_is_compared_with_income_per_return():
    """More returns raise the base and move nobody across a threshold."""
    baseline = CBOBaseline(vintage=BaselineVintage.CBO_FEB_2024).generate()
    total = income_base_ratio(baseline, 2023, 2034, "agi")
    per_return = income_per_return_ratio(baseline, 2023, 2034, "agi")
    returns = baseline.income_base_index(2034, "rev_iit_returns_total") / (
        baseline.income_base_index(2023, "rev_iit_returns_total")
    )
    assert 1.05 < returns < 1.12
    assert per_return == pytest.approx(total / returns)


def test_a_baseline_without_a_count_of_returns_keeps_the_growth_of_the_base():
    class Bare:
        baseline_vintage_key = ""

        @staticmethod
        def nominal_income_index(year: int) -> float:
            return 1.04 ** (year - 2023)

    assert income_per_return_ratio(Bare(), 2023, 2030, "agi") == pytest.approx(1.04**7)
