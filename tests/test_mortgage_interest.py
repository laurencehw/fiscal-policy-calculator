"""
What the deduction for home mortgage interest is worth.

The module learns from tax year 2023 and from a survey how unequal homeowners' interest is.
The first tests hold it to that. The others set it beside what it was not told: the Joint
Committee's costs and the limits that the Congressional Research Service priced. They are the
checks of ``planning/lanes/REVIEW_mortgage_deduction.md``. Where the method is off, a test
holds the size of the gap, so that the texts that name it stay true.
"""

from __future__ import annotations

import csv
import os
from collections.abc import Callable
from functools import partial
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import newton

from fiscal_model import mortgage_interest
from fiscal_model.cbo_income_detail import series
from fiscal_model.itemized_deductions import HOMEOWNERS_WIN_BACK
from fiscal_model.mortgage_interest import (
    INTEREST_SPREAD,
    average_interest,
    interest_deduction_in,
    price_interest,
)
from fiscal_model.receipts_timing import ITEMIZED_DEDUCTIONS
from fiscal_model.salt_itemizers import (
    FIT_PATH,
    RestOfLaw,
    fitted_column,
    law_in,
    price_deduction,
    returns_of,
    returns_of_2023,
)
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures_core import (
    CapUnit,
    SaltCapBaseline,
    TaxExpenditurePolicy,
    TaxExpenditureType,
    salt_cap_in_year,
    salt_cap_schedule,
)
from fiscal_model.tax_expenditures_factory import create_eliminate_mortgage_deduction
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE
from scripts import build_homeowner_interest
from scripts.fit_salt_itemizers import read_classes

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

FEBRUARY_2026 = "cbo_feb_2026"
JUNE_2024 = "cbo_feb_2024"


def _today(year: int, limit: float = 0.0):
    path = SaltCapBaseline.CURRENT_LAW if year > 2024 else SaltCapBaseline.PERMANENT_10K
    return interest_deduction_in(
        year, salt_cap_in_year(path, year), limit=limit, incomes=FEBRUARY_2026
    )


def _if_the_2017_law_had_ended(year: int):
    """The law of 2024, in which the older rates and standard deduction return in 2026."""
    if year < 2026:
        cap = salt_cap_in_year(SaltCapBaseline.PERMANENT_10K, year)
        return interest_deduction_in(year, cap, incomes=JUNE_2024)
    cap = salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, year)
    return interest_deduction_in(year, cap, incomes=JUNE_2024, law=RestOfLaw.ACT_OF_2017_ENDS)


def _by_fiscal_year(cost: Callable[[int], float], first: int, last: int) -> list[float]:
    """The costs of tax years as the scores count them, with a share of each a year later."""
    own = ITEMIZED_DEDUCTIONS.share
    return [(1 - own) * cost(year - 1) + own * cost(year) for year in range(first, last + 1)]


# ---------------------------------------------------------------------------
# What it was told
# ---------------------------------------------------------------------------


def test_2023_comes_out_as_the_irs_counted_it():
    """IRS Table 2.1 for 2023: 11.5 million returns deduct $169.5 billion of interest."""
    classes = read_classes()
    interest = sum(income_class.interest for income_class in classes)
    returns = sum(
        income_class.interest_chance * income_class.table_1_2["all"]["itemizing"]
        for income_class in classes
    )
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY)
    cap = salt_cap_in_year(SaltCapBaseline.PERMANENT_10K, 2023)
    ours = price_interest(law, returns_of_2023(), cap)
    assert interest / 1e9 == pytest.approx(169.5, abs=0.05)
    assert ours.interest == pytest.approx(interest / 1e9, rel=0.002)
    assert ours.returns == pytest.approx(returns / 1e6, rel=0.002)
    assert ours.returns == pytest.approx(11.5, abs=0.05)


def test_the_fit_has_a_chance_and_a_middle_for_every_income_class():
    chance = fitted_column("interest_chance")[..., 0, 0, 0].reshape(-1, 4)
    middle = fitted_column("interest_middle")[..., 0, 0, 0].reshape(-1, 4)
    assert chance.shape == middle.shape == (15, 4)
    # One figure for a class, whatever the filing status.
    assert (chance == chance[:, :1]).all()
    assert (middle == middle[:, :1]).all()
    assert (0.2 < chance).all() and (chance < 0.9).all()
    # Middles are near each other above $75,000 of income, where gifts and taxes are not.
    upper = middle[7:, 0]
    assert upper.max() / upper.min() < 4
    assert FIT_PATH.exists()


def test_the_spread_is_what_the_housing_survey_has():
    """The middle half of homeowners, in the classes from $50,000 to $500,000 of income."""
    with build_homeowner_interest.OUT_PATH.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    spreads = [
        float(row["spread"])
        for row in rows
        if float(row["income_lower"]) >= 50_000 and float(row["income_upper"] or 1e9) <= 500_000
    ]
    assert len(spreads) == 4
    assert np.mean(spreads) == pytest.approx(INTEREST_SPREAD, abs=0.015)
    assert max(spreads) - min(spreads) < 0.04


def test_the_survey_file_comes_from_the_survey(tmp_path):
    """Needs the survey's zip file: AHS_2023_ZIP=<file> (``--source-file`` of the script)."""
    source = os.environ.get("AHS_2023_ZIP")
    if not source:
        pytest.skip("the American Housing Survey's file is not here")
    raw = build_homeowner_interest.read_source(Path(source))
    text = build_homeowner_interest.render(build_homeowner_interest.build(raw))
    assert text == build_homeowner_interest.OUT_PATH.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# How the calculation behaves
# ---------------------------------------------------------------------------


def test_nobody_deducts_more_interest_than_other_deductions():
    others = np.array([2_000.0, 10_000.0, 40_000.0, 1e6])
    average = average_interest(others, 12_000.0)
    assert (average < others).all()
    assert (np.diff(average) > 0).all()
    # Without a list to cut it off, the average is that of the whole distribution.
    assert average_interest(np.array([1e9]), 12_000.0)[0] == pytest.approx(
        12_000 * np.exp(INTEREST_SPREAD**2 / 2)
    )


def test_finer_steps_change_nothing():
    finer = price_interest(
        law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY),
        returns_of(FEBRUARY_2026, 2026),
        salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, 2026),
        points=24,
    )
    assert _today(2026).cost == pytest.approx(finer.cost, rel=1e-3)
    assert _today(2026).interest == pytest.approx(finer.interest, rel=1e-3)


def test_a_higher_limit_raises_less():
    costs = [_today(2027, limit).cost for limit in (0.0, 5_000.0, 10_000.0, 20_000.0, 50_000.0)]
    assert costs == sorted(costs, reverse=True)
    assert _today(2027, 1_000_000.0).cost == pytest.approx(0.0, abs=0.01)


def test_the_cost_follows_the_cap_on_state_and_local_taxes():
    """The cap is $10,000 again in 2030, so fewer people itemize and interest is worth less."""
    assert _today(2025).cost > 1.4 * _today(2024).cost
    assert _today(2030).cost < 0.75 * _today(2029).cost
    assert _today(2030).returns < 0.6 * _today(2029).returns
    assert _today(2036).cost > _today(2030).cost


# ---------------------------------------------------------------------------
# What others say about the deduction
# ---------------------------------------------------------------------------


def test_the_cost_is_under_the_joint_committees():
    """JCX-56-26, Table 1, p. 25, fiscal years 2026-2030.

    It was 9.8% under while the calculator left out the two rules on gifts, and above the
    Committee's in the last year. It was 19.0% under until the returns had CBO's incomes of each
    year, and 22.7% under while a quarter of each tax year came a year later.
    """
    joint_committee = [52.9, 53.4, 54.0, 54.8, 37.5]
    ours = _by_fiscal_year(lambda year: _today(year).cost, 2026, 2030)
    assert sum(ours) == pytest.approx(196.7, abs=0.05)
    assert sum(ours) / sum(joint_committee) - 1 == pytest.approx(-0.221, abs=0.0005)
    gaps = [mine / theirs - 1 for mine, theirs in zip(ours, joint_committee, strict=True)]
    assert gaps == pytest.approx([-0.27, -0.27, -0.25, -0.23, -0.05], abs=0.006)
    # All of one sign, so the comparison with Tax Foundation no longer speaks of gaps that cancel.
    assert source_for("eliminate_mortgage").offsetting_gaps == ""
    # The record of the comparison quotes these gaps.
    record = TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE["eliminate_mortgage"]
    limits = " ".join(record["limitations"])
    smallest, *_, largest = sorted(round(-100 * gap) for gap in gaps[:4])
    assert f"is {smallest}% to {largest}% under JCT's" in limits
    assert f"and {round(-100 * gaps[4])}% under it for fiscal 2030" in limits


def test_fewer_returns_deduct_interest_than_the_joint_committee_counts():
    """JCX-56-26, Table 3: 17.8 million returns save $53.0 billion in 2026.

    Here 8% fewer do, and each of them saves a fifth less.
    """
    ours = _today(2026)
    assert ours.returns == pytest.approx(16.35, abs=0.005)
    assert ours.returns / 17.8 - 1 == pytest.approx(-0.08, abs=0.005)
    assert 1e3 * ours.cost / ours.returns == pytest.approx(2_328, abs=1)
    assert (ours.cost / ours.returns) / (53.0 / 17.8) - 1 == pytest.approx(-0.22, abs=0.005)


def test_the_cost_on_the_law_of_2024():
    """JCX-48-24 (December 2024), Table 1, p. 31: fiscal 2024, and 2026-2028."""
    first, *last = (
        _by_fiscal_year(lambda year: _if_the_2017_law_had_ended(year).cost, 2024, 2024)
        + _by_fiscal_year(lambda year: _if_the_2017_law_had_ended(year).cost, 2026, 2028)
    )
    assert first / 24.8 - 1 == pytest.approx(0.064, abs=0.0006)
    assert sum(last) == pytest.approx(216.9, abs=0.05)
    assert sum(last) / (94.4 + 117.8 + 119.5) - 1 == pytest.approx(-0.346, abs=0.0005)


@pytest.mark.parametrize(
    ("limit", "ours", "published"),
    [(10_000.0, 0.633, 368 / 495), (20_000.0, 0.350, 240 / 495)],
)
def test_a_limit_keeps_less_of_the_money_than_the_budget_labs_model_says(limit, ours, published):
    """CRS IF13190, Table 2, fiscal 2026-2035, from the Budget Lab at Yale's public model."""

    def ten_years(amount: float) -> float:
        return sum(_by_fiscal_year(lambda year: _today(year, amount).cost, 2026, 2035))

    share = ten_years(limit) / ten_years(0.0)
    assert share == pytest.approx(ours, abs=0.001)
    assert share < published


# ---------------------------------------------------------------------------
# The policy
# ---------------------------------------------------------------------------


def test_ending_the_deduction_raises_what_it_costs_each_year():
    policy = create_eliminate_mortgage_deduction(start_year=2027)
    assert policy.scores_by_year()
    assert policy.own_edition() == FEBRUARY_2026
    for year in (2027, 2030, 2036):
        assert policy.estimate_static_revenue_effect(0.0, year=year) == _today(year).cost


def test_the_score_is_a_seventh_under_tax_foundations():
    """The ten tax years 2027 to 2036, less the share that Poterba and Sinai find is lost.

    It was 0.5% over while the calculator left out the two rules on gifts, because a gap up to
    2029 and one of the other sign after it cancelled. It was 10.6% under until the returns had
    CBO's incomes of each year.
    """
    policy = create_eliminate_mortgage_deduction(start_year=2027)
    raised = [policy.estimate_static_revenue_effect(0.0, year=year) for year in range(2027, 2037)]
    score = sum(raised) - policy.estimate_behavioral_offset(sum(raised))
    assert score == pytest.approx(316.2, abs=0.05)
    assert score / 367.9 - 1 == pytest.approx(-0.140, abs=0.0006)

    # The Joint Committee's fiscal years turned into tax years, from its $53.0 billion for 2026.
    theirs = [53.0]
    for cost in (53.4, 54.0, 54.8, 37.5):
        theirs.append((cost - 0.25 * theirs[-1]) / 0.75)
    ours = [_today(year).cost for year in range(2026, 2031)]
    assert sum(ours[1:4]) / sum(theirs[1:4]) - 1 == pytest.approx(-0.24, abs=0.005)
    assert ours[4] / theirs[4] - 1 == pytest.approx(-0.026, abs=0.005)


def _page() -> str:
    return " ".join(PUBLIC_LIMITATIONS["mortgage-deduction-eliminate"])


def test_the_page_quotes_the_published_scores_beside_its_own():
    own = FiscalPolicyScorer(start_year=2026).score_policy(create_eliminate_mortgage_deduction())
    record = source_for("eliminate_mortgage")
    assert (
        f"has ${-record.published_10yr_billions:.0f}B over fiscal 2026 to 2035, where this page "
        f"has ${-own.final_deficit_effect.sum():.0f}B" in _page()
    )
    policy = create_eliminate_mortgage_deduction(start_year=2027)
    raised = sum(policy.estimate_static_revenue_effect(0.0, year=y) for y in range(2027, 2037))
    score = raised - policy.estimate_behavioral_offset(raised)
    assert f"has $368B over 2027 to 2036, and for those years the calculator gives ${score:.0f}B" in _page()


def test_on_the_2017_law_extended_it_is_close_to_the_budget_labs_figure():
    """Yale's Budget Lab, June 6, 2025, Table 2: $323 billion over fiscal 2026 to 2035.

    A reading and no comparison on the site: planning/lanes/REVIEW_end_two_deductions.md,
    sections 15 and 16, where the range written down first missed it.
    """
    cost = {
        year: interest_deduction_in(
            year,
            salt_cap_in_year(SaltCapBaseline.PERMANENT_10K, year),
            incomes="cbo_jan_2025",
            law=RestOfLaw.ACT_OF_2017_STAYS,
        ).cost
        for year in range(2026, 2036)
    }
    # The change starts in January 2026, and part of 2035's money comes after the window.
    before_the_response = sum(cost.values()) - (1 - ITEMIZED_DEDUCTIONS.share) * cost[2035]
    assert before_the_response == pytest.approx(369.0, abs=0.05)
    score = (1 - HOMEOWNERS_WIN_BACK) * before_the_response
    assert score == pytest.approx(315.5, abs=0.05)
    assert f"it gives ${score:.0f}B for fiscal 2026 to 2035, and Yale's Budget Lab has $323B" in _page()


def test_the_page_says_how_far_todays_cost_is_under_the_joint_committees():
    joint_committee = [52.9, 53.4, 54.0, 54.8, 37.5]
    ours = _by_fiscal_year(lambda year: _today(year).cost, 2026, 2030)
    to_2029 = sum(ours[:4]) / sum(joint_committee[:4]) - 1
    assert to_2029 == pytest.approx(-0.25, abs=0.01)
    assert "For fiscal 2026 to 2029 it puts the cost of the deduction about a quarter below" in _page()
    assert f"and for 2030 {round(100 * (1 - ours[4] / joint_committee[4]))}% below" in _page()


def test_how_much_larger_the_score_would_be_on_cbos_itemized_deductions(monkeypatch):
    """The page says it: about 42%.

    CBO expects itemized deductions to grow faster than incomes after 2029. Here everybody's
    mortgage interest and other deductions are scaled, year by year, until all deductions grow
    as CBO projects. No score is made this way.
    """
    cbo = series(FEBRUARY_2026, "rev_iit_itemized_deductions")

    def all_deductions(year: int, scale: float) -> float:
        cap = salt_cap_in_year(SaltCapBaseline.PERMANENT_10K, 2023) if year == 2023 else salt_cap_schedule(year)
        result = price_deduction(
            law_in(year, FEBRUARY_2026, RestOfLaw.TODAY),
            returns_of(FEBRUARY_2026, year),
            cap,
            others_factor=scale,
        )
        return result.taxes_allowed + result.other_deductions

    in_2023 = all_deductions(2023, 1.0)

    def interest(year: int, scale: float) -> float:
        with monkeypatch.context() as patched:
            patched.setattr(
                mortgage_interest,
                "who_itemizes",
                partial(mortgage_interest.who_itemizes, others_factor=scale),
            )
            patched.setattr(
                mortgage_interest,
                "fitted_column",
                lambda name: fitted_column(name) * (scale if name == "interest_middle" else 1.0),
            )
            return price_interest(
                law_in(year, FEBRUARY_2026, RestOfLaw.TODAY),
                returns_of(FEBRUARY_2026, year),
                salt_cap_schedule(year),
            ).cost

    page = on_cbos_deductions = 0.0
    for year in range(2026, 2036):
        scale = newton(
            lambda x, year=year: all_deductions(year, x) / in_2023 - cbo[year] / cbo[2023],
            1.0,
            x1=1.1,
            tol=1e-3,
        )
        page += _today(year).cost
        on_cbos_deductions += interest(year, scale)
    larger = on_cbos_deductions / page - 1
    assert larger == pytest.approx(0.4215, abs=0.001)
    assert f"this score would be about {100 * larger:.0f}% larger" in _page()


def _limit_on_interest(**kwargs) -> TaxExpenditurePolicy:
    return TaxExpenditurePolicy(
        name="A limit on mortgage interest",
        description="",
        policy_type=create_eliminate_mortgage_deduction().policy_type,
        expenditure_type=TaxExpenditureType.MORTGAGE_INTEREST,
        action="cap",
        start_year=2027,
        **kwargs,
    )


def test_a_limit_in_dollars_of_interest_is_worked_out_on_returns_too():
    policy = _limit_on_interest(cap_amount=10_000)
    assert policy.takes_away_mortgage_interest() and policy.scores_by_year()
    for year in (2027, 2033):
        assert policy.estimate_static_revenue_effect(0.0, year=year) == _today(year, 10_000).cost


@pytest.mark.parametrize(
    "kwargs", [{"cap_rate": 0.28}, {"cap_amount": 1_000, "cap_unit": CapUnit.BENEFIT_DOLLARS}, {}]
)
def test_other_limits_are_other_reforms(kwargs):
    policy = _limit_on_interest(**kwargs)
    assert not policy.takes_away_mortgage_interest()
    assert policy.own_edition() is None
