"""The deduction for gifts to charity, and a limit on what it is worth.

The method, the ranges set before the first run and what came out are in
``planning/lanes/REVIEW_gift_limit.md``.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from typing import NamedTuple

import numpy as np
import pytest
from scipy.special import ndtr, ndtri
from scipy.stats import qmc

from fiscal_model import charitable_gifts
from fiscal_model.charitable_gifts import (
    GIFTS_AT_MOST,
    GIVING_FALLS_BY,
    gift_deduction_in,
    lists_of_itemizers,
    part_that_is_gifts,
)
from fiscal_model.itemized_deductions import raised_in
from fiscal_model.policies import PolicyType
from fiscal_model.receipts_timing import ITEMIZED_DEDUCTIONS
from fiscal_model.salt_itemizers import (
    RestOfLaw,
    Returns,
    YearLaw,
    class_floors,
    income_tax,
    law_in,
    returns_of,
    returns_of_2023,
    who_itemizes,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditure_distributions import load_deduction_distribution
from fiscal_model.tax_expenditures_core import (
    OffsetDirection,
    TaxExpenditurePolicy,
    TaxExpenditureType,
    salt_cap_schedule,
)
from fiscal_model.tax_expenditures_factory import create_cap_charitable_deduction

pytestmark = pytest.mark.usefixtures("february_2026")

FEBRUARY_2026 = "cbo_feb_2026"


class Drawn(NamedTuple):
    """Tax returns drawn one by one, each with its own list of deductions."""

    who: Returns
    law: YearLaw
    #: How many returns one draw stands for.
    each: np.ndarray
    itemizes: np.ndarray
    gives: np.ndarray
    #: How far a return's gifts are from the middle of its group, in standard deviations.
    gifts_draw: np.ndarray
    #: State and local taxes, and the other deductions before the floor takes ``lost`` from them.
    taxes: np.ndarray
    lists: np.ndarray
    lost: np.ndarray
    #: The deduction for gifts of somebody who takes the standard deduction.
    beside: np.ndarray


def _first_true(enough, like: np.ndarray, low: float, high: float) -> np.ndarray:
    """The smallest factor for which ``enough`` holds, for each group of returns."""
    low, high = np.full_like(like, low), np.full_like(like, high)
    for _ in range(50):
        middle = np.sqrt(low * high)
        holds = enough(middle)
        low, high = np.where(holds, low, middle), np.where(holds, middle, high)
    return high


def drawn_returns(year: int, draws: int = 256) -> Drawn:
    """Draw taxes, other deductions and gifts for each return, and say who itemizes.

    No list has gifts of more than 60% of income. What that takes from the longest lists of a
    group goes to its others, until the lists add up to what they would without the limit.
    """
    who = returns_of(FEBRUARY_2026, year)
    law = law_in(year, FEBRUARY_2026, RestOfLaw.TODAY).of(who.status)
    income, spread = who.income, who.others_spread
    slices = income.shape[1]
    ranks = qmc.Halton(4, scramble=False).random(1 + slices * draws)[1:]
    taxes_draw, lists_draw, gifts_draw = ndtri(ranks[:, :3]).T.reshape(3, 1, slices, draws, 1)
    gives = ranks[:, 3].reshape(1, slices, draws, 1) < who.gift_chance
    paid = income * np.exp(who.taxes_center + who.taxes_spread * taxes_draw)
    taxes = np.minimum(paid, salt_cap_schedule(year).caps_at(income, who.is_separate))
    gifts = gives * who.gift_share * income * np.exp(spread * gifts_draw - spread**2 / 2)
    lost, beside = np.minimum(gifts, law.gift_floor * income), np.minimum(gifts, law.gift_limit)
    instead = law.standard_deduction + who.age_amount * law.age_amount_growth + beside
    first = income * np.exp(who.others_center + spread * lists_draw)
    itemizes = np.maximum(first - lost, 0.0) + taxes > instead

    # A few hundred draws miss the far end of the lists, so their total is the expected one.
    with np.errstate(divide="ignore"):
        needed = np.log(np.maximum(instead + lost - taxes, 0.0) / income) - who.others_center
    average = income * np.exp(who.others_center + spread**2 / 2)
    total = (average * ndtr(spread - needed / spread)).sum(axis=2, keepdims=True)
    ceiling = GIFTS_AT_MOST * income / part_that_is_gifts(who)

    def reaches(factor: np.ndarray) -> np.ndarray:
        lists = itemizes * np.minimum(factor * first, ceiling)
        return lists.sum(axis=2, keepdims=True) >= total * (1 - 1e-12)

    lists = np.minimum(_first_true(reaches, total, 1.0, 1e8) * first, ceiling)
    each = who.count / slices / draws
    return Drawn(who, law, each, itemizes, gives, gifts_draw, taxes, lists, lost, beside)


def _simulated(year: int, limit: float, *, gifts_of_their_own: bool = False) -> dict[str, float]:
    """The limit applied to each drawn return, a 32nd of its gifts at a time.

    ``at_once`` is what the limit would take if all gifts of a return counted together.
    """
    drawn = drawn_returns(year)
    who, law, income = drawn.who, drawn.law, drawn.who.income
    gifts = drawn.gives * part_that_is_gifts(who) * drawn.lists
    if gifts_of_their_own:
        # The same gifts in every group, but not tied to the length of a return's list.
        total = (drawn.itemizes * gifts).sum(axis=2, keepdims=True)
        most = np.minimum(GIFTS_AT_MOST * income, drawn.lists)
        own = drawn.gives * np.exp(who.others_spread * drawn.gifts_draw) * income

        def reaches(factor: np.ndarray) -> np.ndarray:
            given = drawn.itemizes * np.minimum(factor * own, most)
            return given.sum(axis=2, keepdims=True) >= total * (1 - 1e-12)

        gifts = np.minimum(_first_true(reaches, total, 1e-9, 1e9) * own, most)
    deducted = np.maximum(gifts - law.gift_floor * income, 0.0)
    nothing = np.zeros_like(law.standard_deduction)
    itemized = replace(law, standard_deduction=nothing, age_amount_growth=nothing)

    def tax(others: np.ndarray) -> np.ndarray:
        return income_tax(itemized, who, income, taxes=drawn.taxes, others=others)[0]

    instead, _ = income_tax(
        law, who, income, taxes=0.0, others=0.0, beside_standard=drawn.beside
    )
    rest = drawn.lists - gifts
    without = before = tax(rest)
    above, parts = np.zeros_like(before), 32
    for i in range(1, parts + 1):
        after = tax(rest + deducted * i / parts)
        above += np.maximum(before - after - limit * deducted / parts, 0.0)
        before = after
    to_standard = np.maximum(instead - before, 0.0)
    taken = drawn.itemizes * np.minimum(above, to_standard)
    at_once = drawn.itemizes * np.minimum(
        np.maximum(without - before - limit * deducted, 0.0), to_standard
    )
    last = (before - tax(rest + deducted + 100.0)) / 100.0
    dearer = np.where(taken > 1.0, np.maximum(last - limit, 0.0) / (1.0 - last), 0.0)
    less = GIVING_FALLS_BY * dearer * gifts
    in_all = np.minimum(above + limit * np.minimum(less, deducted), to_standard)

    def add_up(amount: np.ndarray) -> float:
        return float((drawn.each * amount).sum()) / 1e9

    return {
        "taken": add_up(taken),
        "response": add_up(drawn.itemizes * in_all - taken),
        "returns": add_up(1e3 * (taken > 1.0)),
        "given": add_up(drawn.itemizes * gifts),
        "deducted": add_up(drawn.itemizes * deducted),
        "at_once": add_up(at_once),
    }


def _in_year(year: int, limit: float = 0.0):
    return gift_deduction_in(year, salt_cap_schedule(year), worth_at_most=limit)


@pytest.mark.parametrize(("year", "limit"), [(2026, 0.28), (2031, 0.28), (2026, 0.0)])
def test_the_calculation_agrees_with_a_simulation(year, limit):
    calculated, drawn = _in_year(year, limit), _simulated(year, limit)
    for name in ("taken", "response", "given", "deducted"):
        assert getattr(calculated, name) == pytest.approx(drawn[name], rel=0.01), name
    assert calculated.returns == pytest.approx(drawn["returns"], rel=0.05)


def test_a_limit_on_each_dollar_takes_more_than_one_on_all_of_them_together():
    """Together, the dollars that save less than 28 cents would pay for those that save more."""
    drawn = _simulated(2026, 0.28)
    assert drawn["at_once"] == pytest.approx(0.864 * drawn["taken"], rel=0.01)


def test_gifts_that_had_nothing_to_do_with_the_rest_of_a_list_would_raise_about_6_percent_more():
    """The page names this beside its score, because I found no table of it."""
    more = []
    for year in (2026, 2031):
        tied, own = _simulated(year, 0.28), _simulated(year, 0.28, gifts_of_their_own=True)
        assert own["given"] == pytest.approx(tied["given"])
        more.append((own["taken"] + own["response"]) / (tied["taken"] + tied["response"]) - 1)
    assert sum(more) / 2 == pytest.approx(0.06, abs=0.005)


def test_an_end_to_the_deduction_takes_all_that_it_is_worth():
    """$66.7 billion in 2026. A higher limit takes less, and no gift saves 45 cents on the dollar."""
    taken = [_in_year(2026, limit).taken for limit in (0.0, 0.10, 0.22, 0.28, 0.35, 0.45)]
    assert taken[0] == pytest.approx(66.7, abs=0.05)
    assert taken == sorted(taken, reverse=True)
    assert taken[-1] == 0.0
    assert _in_year(2026).response == 0.0


@pytest.mark.parametrize("limit", [0.0, 0.22, 0.28])
def test_gifts_are_a_part_of_all_itemized_deductions(limit):
    for year in (2026, 2031):
        assert _in_year(year, limit).taken < raised_in(year, worth_at_most=limit)


def test_the_gifts_of_2023_are_the_irss():
    """From $75,000 up each class of income has the IRS's gifts, and the lists their number."""
    who = returns_of_2023()
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY).of(who.status)
    laid_out = who_itemizes(law, who, who.income, salt_cap_schedule(2023))
    part, floors = part_that_is_gifts(who) * who.gift_chance, np.array(class_floors())
    gifts, returns = np.zeros(len(floors)), np.zeros(len(floors))
    for others, group in lists_of_itemizers(who, laid_out, who.income):
        gifts += (part * (others + laid_out.gifts_lost) * group).sum((1, 2, 3)) / 1e9
        returns += np.broadcast_to(group, others.shape).sum((1, 2, 3))
    itemize = (laid_out.returns * (1 - laid_out.take_standard)).sum((1, 2, 3))
    assert returns == pytest.approx(itemize, rel=1e-6)
    irs = {
        row.agi_lower: row.amount_billions
        for row in load_deduction_distribution("charitable").brackets
    }
    for floor in sorted({floor for floor in floors if floor >= 75_000}):
        assert gifts[floors == floor].sum() == pytest.approx(irs[floor], rel=0.004), floor


def test_nobody_deducts_gifts_of_more_than_60_percent_of_their_income():
    """The law's limit. Without it the curve behind the lists passes it at the top."""
    who = returns_of(FEBRUARY_2026, 2026)
    law = law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY).of(who.status)
    laid_out = who_itemizes(law, who, who.income, salt_cap_schedule(2026))
    part, most = part_that_is_gifts(who), 0.0
    for others, _ in lists_of_itemizers(who, laid_out, who.income):
        most = max(most, float((part * (others + laid_out.gifts_lost) / who.income).max()))
    assert most == pytest.approx(GIFTS_AT_MOST, abs=1e-9)
    # How much of the lists of the people who give is gifts, as the plan and the methods say.
    floors = np.array(class_floors())
    shares = [part[floors == floor].max() for floor in sorted({f for f in floors if f >= 200_000})]
    assert shares[:2] == pytest.approx([0.40, 0.46], abs=0.006)
    assert min(shares[2:]) == pytest.approx(0.54, abs=0.005)
    assert max(shares[2:]) == pytest.approx(0.72, abs=0.005)


def test_the_deduction_costs_what_the_methods_say_beside_the_joint_committee():
    """$350.8 billion over fiscal 2026 to 2030. JCX-56-26 has $406.7 billion, with the deduction
    for people who don't itemize in it."""
    worth = {year: _in_year(year).taken for year in range(2025, 2031)}
    first = ITEMIZED_DEDUCTIONS.share
    fiscal = sum(first * worth[y] + (1 - first) * worth[y - 1] for y in range(2026, 2031))
    assert fiscal == pytest.approx(350.8, abs=0.05)
    who = returns_of(FEBRUARY_2026, 2026)
    for lowest, highest, billions in ((1e6, np.inf, 41.1), (5e5, 1e6, 7.0)):
        inside = (who.income >= lowest) & (who.income < highest)
        of_class = charitable_gifts.price_gifts(
            law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY),
            replace(who, count=who.count * inside),
            salt_cap_schedule(2026),
        )
        assert of_class.taken == pytest.approx(billions, abs=0.05)


# --- the page ------------------------------------------------------------------------------


def _page(start_year: int = 2026):
    policy = create_cap_charitable_deduction(start_year=start_year)
    return policy, FiscalPolicyScorer(start_year=start_year).score_policy(policy)


def test_the_score_is_the_limit_of_each_year_and_what_people_no_longer_give():
    policy, result = _page()
    assert result.final_deficit_effect.sum() == pytest.approx(-122.55, abs=0.05)
    assert policy.annual_revenue_change_billions is None
    assert policy.resolved_offset_direction() is OffsetDirection.MAGNIFY
    for year in (2026, 2030, 2035):
        gifts = _in_year(year, 0.28)
        static = policy.estimate_static_revenue_effect(0.0, year=year)
        assert static == pytest.approx(gifts.taken)
        # A dollar that is not given is taxed at the 28 cents that it would have saved. One in a
        # hundred would have saved nothing.
        assert gifts.response == pytest.approx(0.989 * 0.28 * gifts.less_given, rel=2e-3)
        assert policy.estimate_behavioral_offset_for_year(static, year) == pytest.approx(
            -gifts.response
        )
    assert _in_year(2026, 0.28).taken == pytest.approx(9.1, abs=0.05)
    assert _in_year(2026, 0.28).returns == pytest.approx(2.3, abs=0.05)


def test_giving_less_never_takes_more_than_the_deduction_is_worth(monkeypatch):
    """Gifts under the floor save nothing, nor do any where the standard deduction is cheaper."""
    monkeypatch.setattr(charitable_gifts, "GIVING_FALLS_BY", 50.0)
    charitable_gifts._gift_deduction.cache_clear()
    try:
        for limit in (0.15, 0.28):
            gifts = _in_year(2026, limit)
            assert gifts.taken < gifts.taken + gifts.response < 66.8
    finally:
        charitable_gifts._gift_deduction.cache_clear()


def test_a_limit_and_an_end_written_by_hand():
    """The first got the response of a limit in dollars, and the second added up $70B a year."""
    by_hand = partial(
        TaxExpenditurePolicy,
        name="Gifts",
        description="Written without the factory",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.CHARITABLE,
        start_year=2026,
    )
    scorer = FiscalPolicyScorer(start_year=2026)
    limit = scorer.score_policy(by_hand(action="cap", cap_rate=0.28))
    assert limit.final_deficit_effect.sum() == pytest.approx(-122.55, abs=0.05)

    ended = by_hand(action="eliminate")
    assert ended.resolved_offset_magnitude() == 0.0
    result = scorer.score_policy(ended)
    assert result.final_deficit_effect.sum() == pytest.approx(-709.8, abs=0.05)
    assert ended.estimate_static_revenue_effect(0.0, year=2030) == _in_year(2030).taken


@pytest.mark.parametrize(("response", "ten_years"), [(0.1, -106.4), (0.79, -134.2)])
def test_the_score_with_the_low_and_the_high_response(monkeypatch, response, ten_years):
    """The page names both. They are the ends of CRS's range, in table 3 of R40518."""
    monkeypatch.setattr(charitable_gifts, "GIVING_FALLS_BY", response)
    charitable_gifts._gift_deduction.cache_clear()
    try:
        _, result = _page()
    finally:
        charitable_gifts._gift_deduction.cache_clear()
    assert result.final_deficit_effect.sum() == pytest.approx(ten_years, abs=0.05)
