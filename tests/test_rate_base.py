"""The income that a change of the ordinary rates falls on (``fiscal_model/rate_base.py``).

Plan and outcome: ``planning/lanes/REVIEW_income_above_threshold.md``. Its section 7 lists what
has to hold, and each point has a test here. The working on a page is held by
``tests/test_derivation.py``.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import amt_on_rate_changes, cbo_income_detail
from fiscal_model import cbo_tax_parameters as schedule
from fiscal_model.amt_on_rate_changes import returns_in, years_with_returns
from fiscal_model.baseline import BaselineVintage
from fiscal_model.behavioral_weight import BELOW_THE_TOP
from fiscal_model.edition import EDITIONS
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.rate_base import (
    BRACKETS,
    base_above,
    bracket_factors,
    by_status,
    cbo_income_by_bracket,
    nearest_year,
)
from fiscal_model.salt_itemizers import STATUSES, returns_of_2023
from fiscal_model.scoring_engine import FiscalPolicyScorer
from fiscal_model.validation.core import build_scorer_for_vintage

METHODOLOGY = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
LIVE = "cbo_feb_2026"


def _floors(edition: str, bracket: int, year: int) -> tuple[float, ...]:
    return by_status(schedule.bracket_floors_by_status(edition, bracket, year))


def _same(amount: float) -> tuple[float, ...]:
    return (amount,) * len(STATUSES)


def _rate_change(threshold: float, points: float = 0.01, **kwargs) -> TaxPolicy:
    return TaxPolicy(
        name="test",
        description="more points above an amount",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=points,
        affected_income_threshold=threshold,
        start_year=2026,
        **kwargs,
    )


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    return build_scorer_for_vintage(BaselineVintage(LIVE), start_year=2026)


# -- CBO's brackets set the amounts ----------------------------------------------


@pytest.mark.parametrize("edition", EDITIONS)
def test_whole_brackets_hold_what_cbo_prints(edition):
    """A bracket and all above it, for every bracket, year and edition on file."""
    first, last = years_with_returns(edition)
    assert last - first >= 13
    for year in range(first, last + 1):
        published = cbo_income_by_bracket(edition, year)
        for bracket in BRACKETS:
            found = base_above(edition, year, _floors(edition, bracket, year)).income
            assert found == pytest.approx(sum(published[bracket - 1 :]), rel=1e-6), (year, bracket)


@pytest.mark.parametrize("edition", EDITIONS)
def test_the_brackets_are_the_ones_of_the_law(edition):
    """The tax CBO prints for each is its rate, and they add up to CBO's ordinary income.

    In the two older projections the rates change in 2026, when the 2017 law ended. The
    oldest one does not print the total.
    """
    total = cbo_income_detail.series(edition, "rev_iit_taxable_ordinary")
    assert total or edition == "cbo_feb_2024"
    first, last = years_with_returns(edition)
    for year in range(first, last + 1):
        income = cbo_income_by_bracket(edition, year)
        assert sum(income) == pytest.approx(total.get(year, sum(income)), rel=1e-3), year
        for bracket, amount in zip(BRACKETS, income, strict=True):
            tax = cbo_income_detail.series(edition, f"rev_iit_tax_bracket_{bracket}")[year]
            rate = schedule.ordinary_rate(edition, bracket, year)
            assert tax / amount == pytest.approx(rate, abs=0.001), (year, bracket)


def test_a_point_on_every_rate_is_one_percent_of_cbos_income(scorer, monkeypatch):
    """The same through the engine, before the minimum tax and the timing of payments."""
    monkeypatch.setattr(FiscalPolicyScorer, "share_after_amt", lambda self, policy, year: 1.0)
    policy = _rate_change(0.0)
    policy.calendar_years = True  # type: ignore[attr-defined]
    static = scorer.score_policy(policy).static_revenue_effect
    assert static == pytest.approx(
        [sum(cbo_income_by_bracket(LIVE, year)) / 100.0 for year in range(2026, 2036)], rel=1e-6
    )


def test_two_changes_on_one_floor_add_up(scorer, monkeypatch):
    monkeypatch.setattr(FiscalPolicyScorer, "share_after_amt", lambda self, policy, year: 1.0)
    one, two, three = (
        scorer.score_policy(_rate_change(400_000.0, points)).static_revenue_effect
        for points in (0.01, 0.02, 0.03)
    )
    assert one + two == pytest.approx(three, rel=1e-9)


# -- inside a bracket --------------------------------------------------------------


def test_income_above_a_floor_falls_without_a_jump():
    """One more dollar on the floor takes at most a dollar off each return above it.

    The amounts lie on both sides of every bracket's floor, where one factor gives way to
    the next.
    """
    year, largest_factor = 2026, max(bracket_factors(LIVE, 2026))
    starts = sorted({floor for k in BRACKETS for floor in _floors(LIVE, k, year)})
    amounts = sorted({max(s + step, 0.0) for s in starts for step in (-500.0, -1.0, 0.0, 1.0, 500.0)})
    found = [base_above(LIVE, year, _same(amount)) for amount in amounts]
    for lower, higher, a, b in zip(amounts, amounts[1:], found, found[1:], strict=False):
        lost = a.income - b.income
        assert 0.0 < lost <= a.returns * (higher - lower) / 1e3 * largest_factor * (1 + 1e-9)
        assert b.returns <= a.returns


def test_no_income_lies_above_an_amount_nobody_has():
    assert base_above(LIVE, 2026, _same(1e13)) == (0.0, 0.0, 0.0)


# -- the returns behind it, in the year of the IRS tables ------------------------------


@pytest.mark.parametrize(
    ("threshold", "billions"),
    [(50_000, 6_349), (400_000, 1_605), (1_000_000, 891), (5_000_000, 333)],
)
def test_the_returns_of_2023_above_a_threshold(threshold, billions, monkeypatch):
    """The first table of the plan, before any factor. It is about the returns the IRS counted."""
    monkeypatch.setattr(amt_on_rate_changes, "returns_of", lambda edition, year: returns_of_2023())
    returns = returns_in.__wrapped__(LIVE, 2023)
    above = np.maximum(returns.ordinary.astype(float) - threshold, 0.0)
    assert float(returns.count @ above) / 1e9 == pytest.approx(billions, abs=0.6)


def test_the_returns_come_close_to_cbo_without_a_factor():
    """Within 7% in every bracket and year, and within 1% in the top one's first year."""
    first, last = years_with_returns(LIVE)
    for year in range(first + 1, last + 1):
        assert all(0.93 < factor < 1.03 for factor in bracket_factors(LIVE, year)), year
    assert bracket_factors(LIVE, 2023)[-1] == pytest.approx(0.992, abs=0.001)


def test_the_step_in_2025_is_deductions_the_returns_leave_out():
    """CBO's line has what older people and people with tips, overtime or a new car deduct."""
    deducted = cbo_income_detail.series(LIVE, "rev_iit_additional_deductions")
    assert deducted[2024] == deducted[2029] == 0.0

    def too_much(year: int) -> float:
        returns = returns_in(LIVE, year)
        found = float(returns.count @ returns.ordinary.astype(float)) / 1e9
        return found - sum(cbo_income_by_bracket(LIVE, year))

    in_2026, in_2029 = too_much(2026), too_much(2029)
    assert 0.0 < in_2026 - in_2029 < deducted[2026]
    text = " ".join(METHODOLOGY.read_text(encoding="utf-8").split())
    assert (
        f"In 2026 the returns have ${in_2026:.0f} billion more income than CBO and in 2029 "
        f"${in_2029:.0f} billion more, and CBO counts ${deducted[2026]:.0f} billion of these "
        "deductions in 2026 and none in 2029."
    ) in text


# -- the response ------------------------------------------------------------------------


def test_everybody_above_the_top_floor_responds_like_the_top():
    """There the weight is the rate's own part times how much income lies below the floor."""
    floors = _floors(LIVE, 7, 2026)
    base = base_above(LIVE, 2026, floors)
    returns = returns_in(LIVE, 2026)
    reached = returns.ordinary > np.array(floors)[returns.status]
    whole = sum(
        factor
        * float(
            returns.count[reached]
            @ np.clip(
                returns.ordinary[reached].astype(float) - np.array(start)[returns.status[reached]],
                0.0,
                (np.array(end) - np.array(start))[returns.status[reached]],
            )
        )
        for factor, start, end in zip(
            bracket_factors(LIVE, 2026),
            (_floors(LIVE, k, 2026) for k in BRACKETS),
            (*(_floors(LIVE, k, 2026) for k in list(BRACKETS)[1:]), _same(np.inf)),
            strict=True,
        )
    )
    assert base.weight == pytest.approx(0.37 / 0.63 * whole / 1e9 / base.income, rel=1e-6)


def test_people_below_the_top_bracket_respond_less():
    """Without the top bracket's people the weight is the lower elasticity's alone."""
    everyone = base_above(LIVE, 2026, _same(0.0))
    top = base_above(LIVE, 2026, _floors(LIVE, 7, 2026))
    assert BELOW_THE_TOP == pytest.approx(0.12)
    # Every rate below 37% taken together loses less than the top one alone would.
    assert 0.0 < everyone.weight < 0.37 / 0.63 < top.weight
    assert everyone.weight == pytest.approx(0.147, abs=0.005)


# -- the threshold ---------------------------------------------------------------------------


def test_a_typed_threshold_keeps_its_place(scorer):
    policy = _rate_change(400_000.0)
    amounts = {year: scorer.floors_in_year(policy, year)["single"] for year in (2023, 2026, 2035)}
    assert amounts == pytest.approx({2023: 400_000.0, 2026: 476_373.0, 2035: 616_725.0}, abs=1.0)

    def share_above(year: int) -> float:
        reached = scorer.base_of_rate_change(policy, year).returns
        return reached / base_above(LIVE, year, _same(0.0)).returns

    assert share_above(2035) == pytest.approx(share_above(2023), rel=0.10)


def test_a_bracket_of_the_law_starts_where_cbo_puts_it(scorer):
    policy = _rate_change(
        0.0,
        threshold_by_filing_status=schedule.bracket_floors_by_status(LIVE, 7, 2026),
        threshold_indexation="statutory",
        threshold_bracket_index=7,
    )
    for year in (2026, 2030, 2035):
        assert scorer.floors_in_year(policy, year) == schedule.bracket_floors_by_status(
            LIVE, 7, year
        )


def test_a_year_without_brackets_takes_the_nearest_one():
    first, last = years_with_returns("cbo_feb_2024")
    assert nearest_year("cbo_feb_2024", 2019) == first == 2021
    assert nearest_year("cbo_feb_2024", 2040) == last
    assert nearest_year("cbo_feb_2024", 2030) == 2030


def test_growth_moves_the_floor_the_people_and_the_income():
    """A year that is 10% richer, a tenth of it from more returns, has the same shares."""
    base = base_above(LIVE, 2026, _same(400_000.0))
    per_return = 1.10 / 1.01
    later = base_above(
        LIVE,
        2026,
        _same(400_000.0 * per_return),
        growth=1.10,
        growth_per_return=per_return,
        law_factor=per_return,
    )
    assert later.returns == pytest.approx(base.returns * 1.01, rel=1e-9)
    assert later.income == pytest.approx(base.income * 1.10, rel=1e-9)
    assert later.weight == pytest.approx(base.weight, rel=1e-9)


# -- what the method document prints --------------------------------------------------------------


def test_the_table_in_the_method_document():
    text = METHODOLOGY.read_text(encoding="utf-8")

    def row(label: str) -> list[str]:
        found = re.search(rf"^\| {re.escape(label)} \|(.+)\|$", text, flags=re.MULTILINE)
        assert found, label
        return [cell.strip() for cell in found.group(1).split("|")]

    income = {year: cbo_income_by_bracket(LIVE, year) for year in (2023, 2026, 2035)}
    now = [*income[2026], sum(income[2026])]
    assert row("CBO's income in 2026, billions") == [f"{amount:,.0f}" for amount in now]

    grown = [b / a - 1.0 for a, b in zip(income[2023], income[2035], strict=True)]
    grown.append(sum(income[2035]) / sum(income[2023]) - 1.0)
    assert row("Its growth from 2023 to 2035") == [f"{100 * growth:.0f}%" for growth in grown]

    for year, amounts in income.items():
        factors = bracket_factors(LIVE, year)
        returns = sum(amount / factor for amount, factor in zip(amounts, factors, strict=True))
        everything = [*factors, sum(amounts) / returns]
        assert row(f"Factor for {year}") == [f"{factor:.2f}" for factor in everything]
