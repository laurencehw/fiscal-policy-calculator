"""A higher tax on stock buybacks, against the figures fixed in advance.

``planning/lanes/REVIEW_congress_buyback_tax.md`` wrote the page's answer down in section 8,
before anyone's estimate was opened (section 9).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from fiscal_model import buyback_tax as buybacks
from fiscal_model.buyback_tax import BuybackTaxPolicy
from fiscal_model.cbo_revenue_detail import series
from fiscal_model.dynamic_view import run_dynamic_view
from fiscal_model.edition import on_edition
from fiscal_model.policy_status import POLICY_STATUS_MAP
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tariff_model import offset_rate
from fiscal_model.validation.public_limitations import public_limitations_for
from fiscal_model.validation.scorecard import row_for

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

PAGE = buybacks.create_buyback_tax_of_4_percent()
BUDGET = buybacks.create_buyback_tax_of_the_2025_budget()
YEARS = range(2026, 2036)
BUDGET_YEARS = range(2025, 2035)


def _raises(policy: BuybackTaxPolicy, years: range = YEARS) -> float:
    return sum(policy.in_year(year).revenue for year in years)


# --- the registered answers -------------------------------------------------

#: Section 8: the page by fiscal year, $ billions of revenue.
BY_YEAR = (0, 2.2, 16.5, 16.5, 16.9, 17.3, 17.8, 18.4, 19.1, 19.9)


def test_the_page_gives_the_answer_that_was_written_down():
    assert [PAGE.in_year(year).revenue for year in YEARS] == pytest.approx(BY_YEAR, abs=0.05)
    assert _raises(PAGE) == pytest.approx(144.7, abs=0.05)


def test_the_parts_are_the_ones_that_were_written_down():
    parts = [PAGE.in_year(year) for year in YEARS]
    owed, fewer, other_taxes, dividends = (sum(part) for part in zip(*parts, strict=True))
    assert owed == pytest.approx(225.0, abs=0.05)
    assert fewer == pytest.approx(62.6, abs=0.05)
    assert other_taxes == pytest.approx(39.5, abs=0.05)
    assert dividends == pytest.approx(21.7, abs=0.05)
    assert owed - fewer - other_taxes + dividends == pytest.approx(_raises(PAGE))


@pytest.mark.parametrize(("per_point", "expected"), [(0.05, 159.6), (0.10, 130.5), (0.0, 170.3)])
def test_other_sizes_of_the_response(per_point, expected):
    policy = replace(PAGE, fewer_buybacks_per_point=per_point)
    assert _raises(policy) == pytest.approx(expected, abs=0.05)


def test_the_score_without_the_lower_income_taxes(monkeypatch):
    monkeypatch.setattr(buybacks, "offset_rate", lambda year: 0.0)
    assert _raises(PAGE) == pytest.approx(184.2, abs=0.05)
    assert _raises(replace(PAGE, fewer_buybacks_per_point=0.0)) == pytest.approx(225.0, abs=0.05)


# --- what is taxed, and when it is paid -------------------------------------


def test_the_amount_bought_back_comes_from_cbos_receipts():
    receipts = series("cbo_feb_2026", buybacks.RECEIPTS)
    # The tax on 2027 is paid in fiscal 2028.
    assert buybacks.taxed_buybacks(2027) == pytest.approx(receipts[2028] / 0.01)
    # After CBO's last year the amount keeps the growth of that year.
    assert buybacks.taxed_buybacks(2036) == pytest.approx(receipts[2036] ** 2 / receipts[2035] / 0.01)


def test_fiscal_2025_is_the_only_year_from_another_report():
    assert buybacks.taxed_buybacks(2024) == pytest.approx(850)
    with pytest.raises(ValueError, match="no receipts for fiscal year 2024"):
        buybacks.taxed_buybacks(2023)


def test_a_projection_without_a_line_for_the_tax_says_so():
    with on_edition("cbo_jan_2025"), pytest.raises(ValueError, match="no line for the tax on buybacks"):
        PAGE.in_year(2030)
    # A policy can name its own projection, whichever one the site runs on.
    with on_edition("cbo_jan_2025"):
        named = replace(PAGE, edition="cbo_feb_2026").in_year(2030)
    assert named == PAGE.in_year(2030)


def test_the_tax_on_a_year_is_paid_in_the_next_fiscal_year():
    assert PAGE.in_year(2026) == (0, 0, 0, 0)
    first = PAGE.in_year(2027)
    assert first[:3] == (0, 0, 0)
    assert first.from_dividends > 0
    assert PAGE.in_year(2028).owed == pytest.approx(3 * series("cbo_feb_2026", buybacks.RECEIPTS)[2028])


def test_each_point_takes_the_same_share_of_what_is_left():
    year = PAGE.in_year(2030)
    left = (1 - buybacks.FEWER_BUYBACKS_PER_POINT) ** 3
    assert year.lost_to_fewer_buybacks == pytest.approx(0.04 * buybacks.taxed_buybacks(2029) * (1 - left))
    # Other taxes fall with the tax that is paid, so with the part that is left.
    paid = year.owed - year.lost_to_fewer_buybacks
    assert year.lost_in_other_taxes == pytest.approx(paid * offset_rate(2030))


# --- the policy -------------------------------------------------------------


def test_the_scorer_returns_the_years_of_the_calculation():
    result = FiscalPolicyScorer(start_year=2026).score_policy(PAGE)
    assert list(-result.final_deficit_effect) == pytest.approx([PAGE.in_year(year).revenue for year in YEARS])
    assert list(result.static_revenue_effect) == pytest.approx([PAGE.in_year(year).owed for year in YEARS])
    assert list(result.behavioral_offset) == pytest.approx([PAGE.in_year(year).response for year in YEARS])


def test_todays_rate_changes_nothing_and_a_lower_one_costs_money():
    assert _raises(replace(PAGE, new_rate=0.01)) == pytest.approx(0)
    ended = replace(PAGE, new_rate=0.0)
    assert _raises(ended) == pytest.approx(-63.8, abs=0.05)
    year = ended.in_year(2030)
    assert year.owed < 0
    assert year.lost_to_fewer_buybacks == 0
    assert year.lost_in_other_taxes < 0
    assert year.from_dividends < 0


@pytest.mark.parametrize("wrong", [{"new_rate": 4}, {"new_rate": -0.01}, {"fewer_buybacks_per_point": 7.5}])
def test_a_percentage_in_place_of_a_share_is_refused(wrong):
    with pytest.raises(ValueError, match=next(iter(wrong))):
        replace(PAGE, **wrong)


# --- the comparison, and what the page says ---------------------------------


def test_the_comparison_runs_the_2025_budgets_proposal_on_its_own_years():
    row = row_for("jct2024_buyback_tax_4pct")
    assert (row.official_10yr_billions, row.scored_window) == (-79.0, "FY2025-2034")
    assert row.model_10yr_billions == pytest.approx(-_raises(BUDGET, BUDGET_YEARS), abs=0.05)
    assert row.model_10yr_billions == pytest.approx(-170.3, abs=0.05)


def _fall_that_would_raise(target: float) -> float:
    """How much less companies would have to buy back at 4% for ``target`` on the budget's years."""
    low, high = 0.0, 0.9
    for _ in range(50):
        middle = (low + high) / 2
        if _raises(replace(BUDGET, fewer_buybacks_per_point=middle), BUDGET_YEARS) > target:
            low = middle
        else:
            high = middle
    return 1 - (1 - low) ** BUDGET.points


#: What the Joint Committee expected of the 1% in fiscal years 2025 to 2031, $ millions
#: (JCX-18-22, August 9, 2022).
FIRST_POINT_IN_2022 = (8_070, 8_581, 8_882, 8_838, 8_603, 8_500, 8_641)


def test_the_page_quotes_the_calculators_own_figures(monkeypatch):
    said = " ".join(public_limitations_for("stock-buyback-tax-4pct"))
    assert f"My method gives ${_raises(BUDGET, BUDGET_YEARS):.0f}B on those terms" in said
    fall = 1 - (1 - buybacks.FEWER_BUYBACKS_PER_POINT) ** PAGE.points
    assert f"I take {100 * buybacks.FEWER_BUYBACKS_PER_POINT:.1f}%" in said
    assert f"at 4% companies would buy back {100 * fall:.0f}% less" in said
    weak, strong = (_raises(replace(PAGE, fewer_buybacks_per_point=at)) for at in buybacks.FEWER_BUYBACKS_RANGE)
    assert f"At 5% a point the score would be -${weak:.0f}B, and at 10% a point -${strong:.0f}B" in said
    assert f"have to buy back {100 * _fall_that_would_raise(79):.0f}% less" in said
    assert f"for three more points comes to ${79 / 10:.1f}B a year" in said
    first = sum(FIRST_POINT_IN_2022) / len(FIRST_POINT_IN_2022) / 1000
    assert f"the first point alone to bring ${first:.1f}B a year" in said
    assert f"Each $10B of them a year would add ${10 * PAGE.new_rate:.1f}B of tax a year" in said
    monkeypatch.setattr(buybacks, "offset_rate", lambda year: 0.0)
    assert f"Without this step the score would be -${_raises(PAGE):.0f}B" in said


def test_the_methods_document_gives_todays_figures(monkeypatch):
    """The section on the buyback tax in docs/METHODOLOGY.md."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    said = " ".join(path.read_text(encoding="utf-8").replace("**", "").split())
    first, last = (buybacks.taxed_buybacks(year) for year in (2027, 2034))
    assert f"${first:.0f}B in 2027 and ${last:,.0f}B in 2034" in said
    fall = 1 - (1 - buybacks.FEWER_BUYBACKS_PER_POINT) ** PAGE.points
    assert f"takes {100 * buybacks.FEWER_BUYBACKS_PER_POINT:.1f}% for each point, so companies buy back {100 * fall:.1f}% less" in said
    assert f"Dividends rise by {100 * buybacks.MORE_DIVIDENDS_PER_POINT:.1f}% for each point" in said
    assert (
        f"pay {100 * buybacks.DIVIDENDS_PER_TAXED_DOLLAR:.0f} cents of dividends for each dollar of buybacks that "
        f"the tax reaches, and a dollar of dividends brings {100 * buybacks.TAX_GAP_PER_DOLLAR:.1f} cents more"
    ) in said
    assert f"{100 * offset_rate(2028):.1f}% in 2028 and {100 * offset_rate(2035):.1f}% in 2035" in said

    owed, fewer, other_taxes, dividends = (sum(part) for part in zip(*(PAGE.in_year(y) for y in YEARS), strict=True))
    assert (
        f"raises ${_raises(PAGE):.1f}B over FY2026–2035. The added three points on the buybacks that CBO projects "
        f"come to ${owed:.1f}B. Fewer buybacks take off ${fewer:.1f}B, and lower income and payroll taxes "
        f"${other_taxes:.1f}B. The tax on added dividends brings ${dividends:.1f}B. The first full year is 2028, "
        f"with ${PAGE.in_year(2028).revenue:.1f}B."
    ) in said
    weak, strong = (_raises(replace(PAGE, fewer_buybacks_per_point=at)) for at in buybacks.FEWER_BUYBACKS_RANGE)
    assert f"5% a point would give ${weak:.1f}B and one of 10% a point ${strong:.1f}B" in said

    result = FiscalPolicyScorer(start_year=2026).score_policy(PAGE)
    view = next(part for part in run_dynamic_view(PAGE, result) if hasattr(part, "debt_service"))
    assert (
        f"With economic feedback it raises ${-view.dynamic_total:.1f}B: lower interest rates save "
        f"${-view.interest_on_existing_debt:.1f}B on the debt that is there anyway, and the smaller debt "
        f"saves ${-view.debt_service:.1f}B of interest. Output hardly changes."
    ) in said
    assert abs(view.feedback) < 0.05

    row = row_for("jct2024_buyback_tax_4pct")
    assert f"The calculator gives ${-row.model_10yr_billions:.1f}B. The Joint Committee had $79B" in said
    assert f"So the calculator is {row.abs_percent_difference:.1f}% above it" in said
    fall_needed = 100 * _fall_that_would_raise(79)
    assert f"buy back {fall_needed:.0f}% less at 4% than they do now, where the calculator has {100 * fall:.1f}%" in said
    monkeypatch.setattr(buybacks, "offset_rate", lambda year: 0.0)
    assert f"Without the step for other taxes the score would be ${_raises(PAGE):.1f}B" in said


def test_the_page_names_the_bill():
    status = POLICY_STATUS_MAP["4% Tax on Stock Buybacks"]
    assert status.status == "proposed"
    assert "S. 4796" in status.note
    assert not status.pre_2025_law


def test_the_module_reads_no_published_score():
    source = Path(buybacks.__file__).read_text(encoding="utf-8")
    for forbidden in ("cbo_scores", "CBO_SCORE_MAP", "official_10yr", "expected_10yr", "79", "166", "129", "246"):
        assert forbidden not in source, forbidden
