"""The two proposals on foreign income, against the figures fixed in advance.

``planning/lanes/REVIEW_foreign_income.md`` wrote these down before the module
existed.
"""

from __future__ import annotations

import pytest

from fiscal_model.cbo_revenue_detail import series
from fiscal_model.corporate import ESTIMATED_PAYMENT_SAME_FY_SHARE
from fiscal_model.foreign_income import (
    CREDIT_SHARE_TODAY,
    DEDUCTION_TODAY,
    EXPORT_INCOME,
    FOREIGN_PROFITS,
    ForeignIncomePolicy,
    create_export_deduction_repeal,
    create_foreign_profits_full_rate,
    deduction_cost,
    published_costs,
    tax_due,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

WINDOW = range(2027, 2037)


def _policy(**changes) -> ForeignIncomePolicy:
    return ForeignIncomePolicy(name="probe", description="probe", start_year=2026, **changes)


def _raises(policy) -> list[float]:
    """Revenue by fiscal year over the policy's ten years, $ billions."""
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=True)
    result = scorer.score_policy(policy, dynamic=False)
    return [-float(effect) for effect in result.final_deficit_effect]


# -- the published costs -------------------------------------------------------


def test_jct_rows_add_up_to_its_printed_totals():
    costs = published_costs("jct")
    assert sum(costs[FOREIGN_PROFITS].values()) == pytest.approx(166.8)
    assert sum(costs[EXPORT_INCOME].values()) == pytest.approx(122.1)


def test_treasury_rows_add_up_to_its_printed_totals():
    costs = published_costs("treasury")
    assert sum(costs[FOREIGN_PROFITS][year] for year in WINDOW) == pytest.approx(355.080)
    assert sum(costs[EXPORT_INCOME][year] for year in WINDOW) == pytest.approx(372.310)


@pytest.mark.usefixtures("february_2026")
def test_costs_follow_cbos_corporate_receipts_after_jcts_last_year():
    receipts = series("cbo_feb_2026", "rev_corporate_income")
    for income in DEDUCTION_TODAY:
        ratio = deduction_cost(income, 2036) / deduction_cost(income, 2030)
        assert ratio == pytest.approx(receipts[2036] / receipts[2030])


@pytest.mark.usefixtures("february_2026")
@pytest.mark.parametrize("year", [2025, 2037])
def test_no_cost_is_made_up_outside_the_published_years(year):
    with pytest.raises(ValueError, match=str(year)):
        deduction_cost(FOREIGN_PROFITS, year)


@pytest.mark.usefixtures("february_2026")
def test_jct_and_treasury_agree_on_one_deduction_and_not_the_other():
    treasury = published_costs("treasury")
    ratios = {
        income: sum(treasury[income][year] for year in WINDOW)
        / sum(deduction_cost(income, year) for year in WINDOW)
        for income in DEDUCTION_TODAY
    }
    assert ratios[FOREIGN_PROFITS] == pytest.approx(0.98, abs=0.01)
    assert ratios[EXPORT_INCOME] == pytest.approx(1.39, abs=0.01)


# -- the arithmetic ------------------------------------------------------------


@pytest.mark.parametrize("income", [FOREIGN_PROFITS, EXPORT_INCOME])
def test_keeping_todays_law_changes_nothing(income):
    policy = _policy(
        income=income,
        deduction_share=DEDUCTION_TODAY[income],
        credit_share=CREDIT_SHARE_TODAY,
    )
    assert policy.multiple_of_cost() == pytest.approx(0.0)


@pytest.mark.parametrize("income", [FOREIGN_PROFITS, EXPORT_INCOME])
def test_ending_a_deduction_alone_raises_what_it_costs(income):
    policy = _policy(income=income, credit_share=CREDIT_SHARE_TODAY)
    assert policy.multiple_of_cost() == pytest.approx(1.0)


def test_one_worldwide_pool_raises_less_than_country_by_country():
    worldwide = create_foreign_profits_full_rate().multiple_of_cost()
    by_country = create_foreign_profits_full_rate(country_by_country=True).multiple_of_cost()
    assert worldwide == pytest.approx(0.845, abs=0.001)
    assert by_country == pytest.approx(1.222, abs=0.001)


def test_the_claimed_credits_give_nearly_the_same_multiple():
    """$55.0B was claimed in 2022, when 80% of the foreign tax could be credited."""
    last_tenth = 55.0 / 0.80 * (1.0 - CREDIT_SHARE_TODAY)
    assert 1.0 - last_tenth / deduction_cost(FOREIGN_PROFITS, 2028) == pytest.approx(
        create_foreign_profits_full_rate().multiple_of_cost(), abs=0.06
    )


def test_tax_due_is_never_negative():
    assert tax_due(0.01, 1.0) == 0.0
    assert tax_due(0.01, 1.0, country_by_country=True) >= 0.0


def test_unknown_income_is_refused():
    with pytest.raises(ValueError, match="Unknown income"):
        _policy(income="royalties")


# -- the response and the timing -----------------------------------------------


def test_only_export_income_has_a_response():
    assert create_foreign_profits_full_rate().estimate_behavioral_offset(100.0) == 0.0
    repeal = create_export_deduction_repeal()
    assert repeal.estimate_behavioral_offset(100.0) == pytest.approx(16.8)


def test_the_first_fiscal_year_collects_three_quarters():
    policy = create_foreign_profits_full_rate()
    first = policy.fiscal_year_effect(2026) / deduction_cost(FOREIGN_PROFITS, 2026)
    second = policy.fiscal_year_effect(2027) / deduction_cost(FOREIGN_PROFITS, 2027)
    assert first / second == pytest.approx(ESTIMATED_PAYMENT_SAME_FY_SHARE)


# -- the scores fixed in advance -----------------------------------------------


@pytest.mark.usefixtures("february_2026")
@pytest.mark.parametrize(
    ("policy", "total"),
    [
        (create_foreign_profits_full_rate(), 292.0),
        (create_foreign_profits_full_rate(country_by_country=True), 422.4),
        (create_export_deduction_repeal(), 211.8),
        (create_foreign_profits_full_rate(start_year=2027), 298.7),
        (create_export_deduction_repeal(start_year=2027, first_year_share=1.0), 222.6),
    ],
    ids=["page foreign", "by country", "page export", "row foreign", "row export"],
)
def test_ten_year_scores(policy, total):
    assert sum(_raises(policy)) == pytest.approx(total, abs=0.05)


@pytest.mark.usefixtures("february_2026")
def test_page_scores_by_year():
    assert _raises(create_foreign_profits_full_rate()) == pytest.approx(
        [21.2, 27.5, 28.0, 28.4, 28.8, 29.8, 30.8, 31.7, 32.5, 33.3], abs=0.051
    )
    assert _raises(create_export_deduction_repeal()) == pytest.approx(
        [14.5, 20.1, 20.4, 20.7, 21.0, 21.7, 22.4, 23.1, 23.7, 24.2], abs=0.051
    )


def test_the_figures_the_pages_quote_beside_the_scores():
    foreign = " ".join(PUBLIC_LIMITATIONS["gilti-reform"])
    by_country = sum(_raises(create_foreign_profits_full_rate(country_by_country=True)))
    assert f"about ${by_country:.0f} billion" in foreign
    # JCT's path for CBO's Option 52, first three full years (cbo.gov/budget-options/62999).
    for year, option in {2028: 45.5, 2029: 46.3, 2030: 46.9}.items():
        assert option / deduction_cost(FOREIGN_PROFITS, year) == pytest.approx(1.4, abs=0.05)
    assert "about 1.4 times" in foreign

    export = " ".join(PUBLIC_LIMITATIONS["fdii-repeal"])
    treasury, jct = (
        sum(published_costs(source)[EXPORT_INCOME][year] for year in range(2026, 2031))
        for source in ("treasury", "jct")
    )
    assert f"{treasury / jct - 1:.0%} higher" in export
    response = create_export_deduction_repeal().estimate_behavioral_offset(1.0)
    assert f"takes {response:.0%} off" in export
