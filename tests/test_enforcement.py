"""
Tests for ``fiscal_model/enforcement.py``: extra money for the IRS, on CBO's method.

The plan is ``planning/lanes/REVIEW_irs_funding.md``.
"""

import dataclasses

import numpy as np
import pytest

from fiscal_model.dynamic_view import build_macro_scenario
from fiscal_model.enforcement import (
    BENCHMARK_RETURN,
    CBO_FEB_2024,
    CBO_FEB_2026,
    ENFORCEMENT,
    MODERNIZATION,
    SERVICES,
    SUPPORT,
    IRSEnforcementPolicy,
    Reading,
    _trained_share,
    appropriations,
    cbo_estimate,
    create_budget_2025_irs_funding,
    create_high_income_enforcement,
    create_ira_enforcement,
    create_irs_funding_restored,
    last_year,
    lasting_money,
    proposal,
    revenue_path,
    share_collected,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.irs_funding_cases import (
    SETTLING_CASES,
    TEST_CASES,
    average_gap,
    closest_reading,
    gap,
    passes,
)


def _policy(**kwargs) -> IRSEnforcementPolicy:
    kwargs.setdefault("name", "IRS money")
    kwargs.setdefault("description", "test")
    return IRSEnforcementPolicy(**kwargs)


def _revenue(policy: IRSEnforcementPolicy, years: range) -> list[float]:
    return [policy.revenue_in(year) for year in years]


class TestPublishedFigures:
    """The transcribed files add up to the totals their documents print."""

    @pytest.mark.parametrize("case", [*SETTLING_CASES, *TEST_CASES], ids=lambda c: c.estimate)
    def test_yearly_revenue_adds_up_to_the_printed_total(self, case):
        total = sum(cbo_estimate(case.estimate)["revenue"].values())
        # The July 2020 report prints yearly figures to $0.1B. Its $40B case prints a
        # total of 103.1, and its years add up to 103.5.
        assert total == pytest.approx(case.printed, abs=0.41)

    def test_the_2022_law(self):
        assert sum(cbo_estimate("law_2022")["money"].values()) == pytest.approx(79.6)

    def test_the_senate_bill(self):
        amounts = {account: sum(path.values()) for account, path in proposal("s_4298").items()}
        assert amounts == pytest.approx(
            {ENFORCEMENT: 45.6, SUPPORT: 25.4, SERVICES: 9.6, MODERNIZATION: 3.1}, abs=0.051
        )

    def test_the_2025_budget(self):
        plan = proposal("budget_fy2025")
        assert sum(plan["net_deficit"].values()) == pytest.approx(-236.710, abs=0.002)
        assert sum(plan["receipts"].values()) == pytest.approx(-341.0, abs=0.05)


class TestTheMethod:
    def test_money_below_the_base_brings_in_the_benchmark_return(self):
        revenue = revenue_path(
            {2024: 0.5},
            {2024: 0.0},
            range(2024, 2025),
            edition=CBO_FEB_2024,
            reading=Reading(),
            all_trained=True,
        )
        assert revenue[2024] == pytest.approx(0.5 * BENCHMARK_RETURN * share_collected(0))

    def test_every_dollar_of_revenue_is_collected_once(self):
        assert sum(share_collected(later) for later in range(200)) == pytest.approx(1.0)
        assert all(share_collected(n) > share_collected(n + 1) > 0 for n in range(1, 20))

    def test_new_staff_take_three_years(self):
        steady = dict.fromkeys(range(2027, 2032), 5.0)
        assert [_trained_share(steady, year) for year in steady] == [0.25, 0.75, 1.0, 1.0, 1.0]

    def test_a_second_dollar_brings_in_less_than_the_first(self):
        years = range(2027, last_year(CBO_FEB_2026) + 1)
        five, ten = (
            _policy(money={ENFORCEMENT: dict.fromkeys(years, amount)}, already_in_law={})
            for amount in (5.0, 10.0)
        )
        for year in years:
            assert five.revenue_in(year) < ten.revenue_in(year) < 2.0 * five.revenue_in(year)

    def test_services_and_technology_raise_the_return_on_audits(self):
        years = range(2027, 2035)
        audits = {ENFORCEMENT: dict.fromkeys(years, 5.0)}
        alone = _policy(money=audits)
        helped = _policy(money={**audits, SERVICES: dict.fromkeys(years, 2.0)})
        assert sum(_revenue(helped, years)) > sum(_revenue(alone, years))

    def test_services_alone_bring_in_nothing(self):
        """Without extra money for audits there is no return for them to raise."""
        years = range(2027, 2035)
        policy = _policy(money={SERVICES: dict.fromkeys(years, 5.0)}, already_in_law={})
        assert _revenue(policy, years) == [0.0] * len(years)

    def test_taking_money_back_loses_what_giving_it_brings_in(self):
        years = range(2026, last_year(CBO_FEB_2026) + 1)
        path = dict.fromkeys(range(2026, 2031), 4.0)
        given = _policy(money={ENFORCEMENT: path}, already_in_law={})
        taken = _policy(
            money={ENFORCEMENT: {year: -amount for year, amount in path.items()}},
            already_in_law={ENFORCEMENT: path},
        )
        assert _revenue(taken, years) == pytest.approx([-x for x in _revenue(given, years)])
        assert min(_revenue(given, years)) > 0

    def test_money_taken_back_in_full_leaves_nothing(self):
        """0.1 + 0.2 less 0.3 is not zero to a computer, and it has to be here.

        Half of what earlier work would still bring in is lost once the money has run
        out, so a leftover of 1e-17 would keep the other half.
        """
        years = range(2026, last_year(CBO_FEB_2026) + 1)
        exact, uneven = (
            _policy(
                money={ENFORCEMENT: {2029: -0.3, 2030: -0.3}},
                already_in_law={ENFORCEMENT: dict.fromkeys(range(2026, 2031), amount)},
            )
            for amount in (0.3, 0.1 + 0.2)
        )
        assert _revenue(uneven, years) == pytest.approx(_revenue(exact, years))

    def test_more_cannot_be_taken_back_than_there_is(self):
        years = range(2027, last_year(CBO_FEB_2026) + 1)
        law = {ENFORCEMENT: dict.fromkeys(range(2027, 2031), 2.0)}
        all_of_it, too_much = (
            _policy(
                money={ENFORCEMENT: dict.fromkeys(range(2027, 2031), -amount)},
                already_in_law=law,
            )
            for amount in (2.0, 9.0)
        )
        assert _revenue(all_of_it, years) == _revenue(too_much, years)

    def test_the_two_editions_of_cbos_projection(self):
        for edition in (CBO_FEB_2024, CBO_FEB_2026):
            assert 8.0 < appropriations(edition, (ENFORCEMENT, SUPPORT), 2024) < 11.0
        assert sum(lasting_money(CBO_FEB_2024)[ENFORCEMENT].values()) > sum(
            lasting_money(CBO_FEB_2026)[ENFORCEMENT].values()
        )

    def test_unknown_accounts_are_refused(self):
        with pytest.raises(ValueError, match="audits"):
            _policy(money={"audits": {2027: 1.0}})

    def test_years_after_cbos_projection_are_refused(self):
        with pytest.raises(ValueError, match="stops in 2036"):
            create_high_income_enforcement().revenue_in(2037)


class TestAgainstCBO:
    """The figures ``scripts/irs_funding_tests.py`` prints."""

    def test_the_default_reading_is_the_one_closest_to_the_report(self):
        assert closest_reading() == Reading()
        assert average_gap(SETTLING_CASES, Reading()) == pytest.approx(0.047, abs=0.001)

    def test_the_six_estimates_the_module_was_not_built_from(self):
        gaps = {case.estimate: gap(case, Reading()) for case in TEST_CASES}
        assert gaps == pytest.approx(
            {
                "add_20b": 0.186,
                "add_40b": 0.274,
                "law_2022": 0.037,
                "hr_23": 0.057,
                "sa_1226": 0.067,
                "hr_6126": 0.155,
            },
            abs=0.001,
        )
        assert average_gap(TEST_CASES, Reading()) == pytest.approx(0.129, abs=0.001)
        assert passes(Reading())


FACTORIES = {
    "2022 law": (create_ira_enforcement, 2026),
    "2025 budget": (create_budget_2025_irs_funding, 2025),
    "Senate bill": (create_irs_funding_restored, 2026),
    "$5B a year": (create_high_income_enforcement, 2026),
}


class TestScores:
    @pytest.fixture(params=FACTORIES, name="scored")
    def _scored(self, request):
        factory, first_year = FACTORIES[request.param]
        policy = factory()
        assert policy.start_year == first_year
        scorer = FiscalPolicyScorer(start_year=first_year, use_real_data=False)
        return policy, scorer.score_policy(policy)

    def test_the_money_is_spending_and_the_tax_is_revenue(self, scored):
        policy, result = scored
        money = [
            sum(path.get(year, 0.0) for path in policy.money.values()) for year in result.years
        ]
        revenue = [policy.revenue_in(year) for year in result.years]
        assert sum(money) > 40.0
        assert result.static_spending_effect == pytest.approx(money)
        assert result.static_revenue_effect == pytest.approx(revenue)
        assert result.final_deficit_effect == pytest.approx(np.subtract(money, revenue))

    def test_there_is_no_separate_behavioral_response(self, scored):
        """CBO's return already allows for how taxpayers adapt."""
        _, result = scored
        assert not np.any(result.behavioral_offset)

    def test_the_dynamic_view_sees_both_sides(self, scored):
        policy, result = scored
        scenario = build_macro_scenario(policy, result, is_spending_policy=False)
        assert scenario.outlays_change == pytest.approx(result.static_spending_effect)
        assert scenario.receipts_change == pytest.approx(result.static_revenue_effect)

    @pytest.mark.parametrize(
        ("name", "ten_years"),
        [
            ("2022 law", -133.4),
            ("2025 budget", -165.5),
            ("Senate bill", -103.7),
            ("$5B a year", -84.8),
        ],
    )
    def test_ten_year_scores(self, name, ten_years):
        factory, first_year = FACTORIES[name]
        result = FiscalPolicyScorer(start_year=first_year, use_real_data=False).score_policy(
            factory()
        )
        assert result.total_10_year_cost == pytest.approx(ten_years, abs=0.05)

    def test_the_senate_bills_amounts_are_spent_a_year_later(self):
        bill = proposal("s_4298")
        policy = create_irs_funding_restored()
        for account, path in policy.money.items():
            assert path == {year + 1: amount for year, amount in bill[account].items()}
        assert min(policy.money[ENFORCEMENT]) == 2027

    def test_the_2025_budget_starts_from_the_law_it_continued(self):
        """Its money before 2030 is not for audits, and the 2022 law's ends in 2029."""
        policy = create_budget_2025_irs_funding()
        assert min(policy.money[ENFORCEMENT]) == 2030
        assert max(policy.already_in_law[ENFORCEMENT]) == 2029

    def test_the_choice_of_reading_moves_a_score(self):
        """So the pages give a range. The first reading is the one CBO's table favors."""
        policy = create_irs_funding_restored()
        other = dataclasses.replace(policy, reading=Reading(bases_rise=False))
        years = range(2026, 2036)
        assert sum(_revenue(other, years)) < sum(_revenue(policy, years))
