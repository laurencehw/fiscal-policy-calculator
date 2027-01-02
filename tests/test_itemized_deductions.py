"""Ending itemized deductions, and limiting what they are worth.

Both are alternatives of option 40 in CBO's volume of December 2026. The designs and the first
two scores were committed before CBO's amounts were opened
(``planning/lanes/REVIEW_end_two_deductions.md``, sections 9 and 10).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import brentq

from fiscal_model.cbo_income_detail import series
from fiscal_model.itemized_deductions import (
    HOMEOWNERS_WIN_BACK,
    ItemizedDeductionsPolicy,
    raised_in,
)
from fiscal_model.mortgage_interest import interest_deduction_in
from fiscal_model.policies import PolicyType
from fiscal_model.receipts_timing import ITEMIZED_DEDUCTIONS, TimedPart
from fiscal_model.salt_itemizers import (
    RestOfLaw,
    income_tax,
    law_in,
    price_deduction,
    returns_of,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures_core import salt_cap_schedule
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scorecard import row_for
from tests.test_charitable_gifts import drawn_returns

pytestmark = pytest.mark.usefixtures("february_2026")

FEBRUARY_2026 = "cbo_feb_2026"
METHODS = Path(__file__).resolve().parents[1] / "docs/METHODOLOGY.md"


def _policy(worth_at_most: float | None, start_year: int = 2027) -> ItemizedDeductionsPolicy:
    return ItemizedDeductionsPolicy(
        name="All itemized deductions",
        description="An alternative of option 40",
        policy_type=PolicyType.TAX_DEDUCTION,
        worth_at_most=worth_at_most,
        start_year=start_year,
        duration_years=10,
    )


def _drawn(year: int, worth_at_most: float | None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Apply CBO's words to returns that are drawn one by one (``test_charitable_gifts.py``).

    The answer has each draw's income, how many returns it stands for, and what it pays more.
    """
    drawn = drawn_returns(year, 1_024)
    who, law, income, taxes = drawn.who, drawn.law, drawn.who.income, drawn.taxes
    others = np.maximum(drawn.lists - drawn.lost, 0.0)

    def tax(under, allowed, other, gift):
        return income_tax(under, who, income, taxes=allowed, others=other, beside_standard=gift)[0]

    today = tax(law, taxes, others, drawn.beside)
    with_standard = tax(law, 0.0, 0.0, drawn.beside)
    none = np.zeros_like(law.standard_deduction)
    no_deduction = replace(law, standard_deduction=none, age_amount_growth=none)
    without_any = tax(no_deduction, 0.0, 0.0, 0.0)
    after = with_standard
    if worth_at_most is not None:
        benefit = np.minimum(without_any - today, worth_at_most * (others + taxes))
        after = np.minimum(without_any - benefit, with_standard)
    return np.broadcast_arrays(income, drawn.each, drawn.itemizes * (after - today))


@pytest.mark.parametrize("year", [2027, 2031])
@pytest.mark.parametrize("worth_at_most", [None, 0.22])
def test_the_calculation_agrees_with_a_simulation(year, worth_at_most):
    _, returns, more = _drawn(year, worth_at_most)
    drawn = float((returns * more).sum()) / 1e9
    assert raised_in(year, worth_at_most=worth_at_most) == pytest.approx(drawn, rel=0.02)


def test_a_limit_at_nothing_is_an_end_to_itemizing():
    for year in (2027, 2030, 2036):
        assert raised_in(year, worth_at_most=0.0) == pytest.approx(raised_in(year))
        cap = salt_cap_schedule(year)
        assert interest_deduction_in(year, cap, worth_at_most=0.0) == pytest.approx(
            interest_deduction_in(year, cap)
        )


def test_a_higher_limit_raises_less():
    limits = (0.0, 0.10, 0.22, 0.28, 0.35)
    raised = [raised_in(2027, worth_at_most=limit) for limit in limits]
    assert raised == sorted(raised, reverse=True)
    # No deduction saves 45 cents on the dollar, so a limit there takes nothing.
    assert raised_in(2027, worth_at_most=0.45) == pytest.approx(0.0, abs=1e-6)
    cap = salt_cap_schedule(2027)
    assert interest_deduction_in(2027, cap, worth_at_most=0.45).cost == pytest.approx(0.0, abs=1e-6)


def test_homeowners_win_back_a_part_of_what_the_change_takes_from_interest():
    assert HOMEOWNERS_WIN_BACK == pytest.approx(1 - 61.9 / 72.4)
    cap = salt_cap_schedule(2028)
    ends, limits = _policy(None).in_tax_year(2028), _policy(0.22).in_tax_year(2028)
    interest = interest_deduction_in(2028, cap)
    assert ends.response == pytest.approx(HOMEOWNERS_WIN_BACK * interest.cost)
    assert ends.static == pytest.approx(raised_in(2028))
    # A dollar of interest saves at most 35 to 37 cents, so a limit at 22 leaves most of it.
    assert 0.0 < limits.response < 0.2 * ends.response


@pytest.mark.parametrize(
    ("worth_at_most", "ten_years", "five_years"),
    [(None, -1_362.3, -644.5), (0.22, -471.1, -219.0)],
)
def test_the_scores_of_the_two_alternatives(worth_at_most, ten_years, five_years):
    """-1,183.1 and -397.0 before CBO's amounts were opened. They moved with the incomes of each
    year (``planning/lanes/REVIEW_incomes_of_each_year.md``) and again when gifts were held to 60%
    of income, as the law says (``planning/lanes/REVIEW_gift_limit.md``)."""
    result = FiscalPolicyScorer(start_year=2027).score_policy(_policy(worth_at_most))
    assert next(iter(result.years)) == 2027
    assert result.final_deficit_effect.sum() == pytest.approx(ten_years, abs=0.05)
    assert result.final_deficit_effect[:5].sum() == pytest.approx(five_years, abs=0.05)


# --- what the records of the two comparisons say -------------------------------------------


def _record(policy_id: str) -> str:
    return " ".join(row_for(policy_id).known_limitations)


def test_what_other_limits_raise_is_what_the_record_says():
    def ten_years(limit: float) -> float:
        result = FiscalPolicyScorer(start_year=2026).score_policy(_policy(limit, 2026))
        return -float(result.final_deficit_effect.sum())

    said = _record("cbo2027_opt40_itemized_worth_22pct")
    # Penn Wharton's two limits over fiscal 2026 to 2035, Tax Foundation's over calendar years.
    assert f"the calculator has ${ten_years(0.32):.1f}B and ${ten_years(0.24):.1f}B" in said
    parts = [_policy(0.28).in_tax_year(year) for year in range(2027, 2037)]
    raised = sum(part.static - part.response for part in parts)
    assert f"where the calculator has ${raised:.1f}B" in said

    # The same in words, in the methods document and on the page about gifts.
    document = (Path(__file__).parents[1] / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    share = f"{1 - 169.0 / raised:.0%} below the calculator's ${raised:.1f}B."
    assert f"Tax Foundation has $169.0B over calendar 2027 to 2036, {share}" in document
    assert "about a third above the calculator's" in " ".join(document.split())
    for limit, penn_wharton in ((0.32, 110.4), (0.24, 475.3)):
        assert penn_wharton / ten_years(limit) == pytest.approx(4 / 3, abs=0.05)
    page = " ".join(PUBLIC_LIMITATIONS["charitable-deduction-cap"])
    assert "a third less than CBO for a limit of 22%, and a third more than Tax Foundation" in page
    cbo = row_for("cbo2027_opt40_itemized_worth_22pct")
    assert cbo.model_10yr_billions / cbo.official_10yr_billions == pytest.approx(2 / 3, abs=0.02)
    assert raised / 169.0 == pytest.approx(4 / 3, abs=0.02)


def test_nearly_all_of_a_limit_comes_from_the_top_5_percent():
    """Penn Wharton's averages for 2027 under a limit of 24%, by rank of income.

    The page is https://budgetmodel.wharton.upenn.edu/blog/BE2025-1/. It does not say how many
    families are in its groups, so the calculator's share is taken for 140 to 190 million.
    """
    share_and_average = ((0.001, 90_535), (0.009, 9_190), (0.04, 2_680), (0.05, 255), (0.10, 50))
    paid = [share * average for share, average in share_and_average]
    assert "the top 5% of incomes pay 94% of the money" in _record(
        "cbo2027_opt40_itemized_worth_22pct"
    )
    assert sum(paid[:3]) / sum(paid) == pytest.approx(0.94, abs=0.005)

    income, returns, more = (values.ravel() for values in _drawn(2027, 0.24))
    order = np.argsort(-income, kind="stable")
    counted, raised = np.cumsum(returns[order]), np.cumsum((returns * more)[order])
    for families in (140e6, 190e6):
        assert np.interp(0.05 * families, counted, raised) / raised[-1] > 0.9


def test_the_scores_with_cbos_amounts_of_itemized_deductions():
    """Everybody's other deductions raised until all deductions are what CBO projects."""
    projected = series(FEBRUARY_2026, "rev_iit_itemized_deductions")

    def factor(year: int) -> float:
        law, cap = law_in(year, FEBRUARY_2026, RestOfLaw.TODAY), salt_cap_schedule(year)

        def missing(others_factor: float) -> float:
            priced = price_deduction(
                law, returns_of(FEBRUARY_2026, year), cap, others_factor=others_factor
            )
            return priced.taxes_allowed + priced.other_deductions - projected[year]

        return brentq(missing, 0.5, 2.5, xtol=1e-7)

    factors = {year: factor(year) for year in range(2026, 2037)}

    def score(worth_at_most: float | None) -> float:
        policy = _policy(worth_at_most)
        own_response = {year: policy.in_tax_year(year).response for year in factors}

        def on_cbos_amounts(year: int) -> TimedPart:
            scale = factors[year]
            raised = raised_in(year, worth_at_most=worth_at_most, others_factor=scale)
            return TimedPart(ITEMIZED_DEDUCTIONS, raised, own_response[year] * scale)

        policy.in_tax_year = on_cbos_amounts
        result = FiscalPolicyScorer(start_year=2027).score_policy(policy)
        return -float(result.final_deficit_effect.sum())

    methods = " ".join(METHODS.read_text(encoding="utf-8").split())
    ended, limited = score(None), score(0.22)
    over = ended / -row_for("cbo2027_opt40_end_itemized_deductions").official_10yr_billions - 1
    assert f"the calculator would have ${ended:,.1f}B, {over:.0%} more than CBO's" in _record(
        "cbo2027_opt40_end_itemized_deductions"
    )
    assert f"the calculator would have ${limited:,.1f}B" in _record(
        "cbo2027_opt40_itemized_worth_22pct"
    )
    assert f"the first score would be −${ended:,.1f}B and the second −${limited:,.1f}B" in methods
