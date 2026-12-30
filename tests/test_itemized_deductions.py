"""Ending itemized deductions, and limiting what they are worth.

Both are alternatives of option 40 in CBO's volume of December 2026. The designs and the first
two scores were committed before CBO's amounts were opened
(``planning/lanes/REVIEW_end_two_deductions.md``, sections 9 and 10).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest
from scipy.special import ndtri
from scipy.stats import qmc

from fiscal_model.itemized_deductions import (
    HOMEOWNERS_WIN_BACK,
    ItemizedDeductionsPolicy,
    raised_in,
)
from fiscal_model.mortgage_interest import interest_deduction_in
from fiscal_model.policies import PolicyType
from fiscal_model.salt_itemizers import (
    RestOfLaw,
    income_tax,
    law_in,
    returns_of,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures_core import salt_cap_schedule

pytestmark = pytest.mark.usefixtures("february_2026")

FEBRUARY_2026 = "cbo_feb_2026"


def _policy(worth_at_most: float | None) -> ItemizedDeductionsPolicy:
    return ItemizedDeductionsPolicy(
        name="All itemized deductions",
        description="An alternative of option 40",
        policy_type=PolicyType.TAX_DEDUCTION,
        worth_at_most=worth_at_most,
        start_year=2027,
        duration_years=10,
    )


@pytest.mark.parametrize("year", [2027, 2031])
@pytest.mark.parametrize("worth_at_most", [None, 0.22])
def test_the_calculation_agrees_with_a_simulation(year, worth_at_most):
    """Draw taxes, other deductions and gifts for each return, and apply CBO's words to it."""
    who = returns_of(FEBRUARY_2026, year)
    law = law_in(year, FEBRUARY_2026, RestOfLaw.TODAY).of(who.status)
    income = who.income
    slices, draws = income.shape[1], 1_024
    ranks = qmc.Halton(4, scramble=False).random(1 + slices * draws)[1:]
    taxes_draw, others_draw, gifts_draw = ndtri(ranks[:, :3]).T.reshape(3, 1, slices, draws, 1)
    paid = income * np.exp(who.taxes_center + who.taxes_spread * taxes_draw)
    allowed = np.minimum(paid, salt_cap_schedule(year).caps_at(income, who.is_separate))
    spread = who.others_spread
    gives = ranks[:, 3].reshape(1, slices, draws, 1) < who.gift_chance
    gifts = gives * who.gift_share * income * np.exp(spread * gifts_draw - spread**2 / 2)
    others = income * np.exp(who.others_center + spread * others_draw)
    others = np.maximum(others - np.minimum(gifts, law.gift_floor * income), 0.0)
    beside = np.minimum(gifts, law.gift_limit)

    def tax(under, taxes, other, gift):
        return income_tax(under, who, income, taxes=taxes, others=other, beside_standard=gift)[0]

    standard_deduction = (
        law.standard_deduction + who.age_amount * law.age_amount_growth + beside
    )
    itemizes = others + allowed > standard_deduction
    today = tax(law, allowed, others, beside)
    with_standard = tax(law, 0.0, 0.0, beside)
    none = np.zeros_like(law.standard_deduction)
    no_deduction = replace(law, standard_deduction=none, age_amount_growth=none)
    without_any = tax(no_deduction, 0.0, 0.0, 0.0)
    after = with_standard
    if worth_at_most is not None:
        benefit = np.minimum(without_any - today, worth_at_most * (others + allowed))
        after = np.minimum(without_any - benefit, with_standard)
    each = who.count / slices / draws
    drawn = float((each * itemizes * (after - today)).sum()) / 1e9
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
    [(None, -1_203.8, -575.0), (0.22, -408.4, -191.6)],
)
def test_the_scores_of_the_two_alternatives(worth_at_most, ten_years, five_years):
    """-1,183.1 and -397.0 before CBO's amounts were opened, and until the returns had CBO's
    incomes of each year (``planning/lanes/REVIEW_incomes_of_each_year.md``)."""
    result = FiscalPolicyScorer(start_year=2027).score_policy(_policy(worth_at_most))
    assert next(iter(result.years)) == 2027
    assert result.final_deficit_effect.sum() == pytest.approx(ten_years, abs=0.05)
    assert result.final_deficit_effect[:5].sum() == pytest.approx(five_years, abs=0.05)
