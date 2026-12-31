"""The limit on the income tax of S. 4083, the Working Americans' Tax Cut Act."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from fiscal_model import tax_exemption
from fiscal_model.cbo_income_detail import series
from fiscal_model.cbo_tax_parameters import bracket_floor, ordinary_rate, parameter
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.edition import current_edition
from fiscal_model.salt_itemizers import FIT_YEAR, STATUSES, returns_of, returns_of_2023
from fiscal_model.tax_exemption import (
    WORKING_AMERICANS_LIMIT,
    ChildCredit,
    TaxLimit,
    tax_cut,
    untaxed_benefits,
)

_WHERE = {status: STATUSES.index(status) for status in STATUSES}


def _ordinary_tax(income: float, suffix: str, status: str, year: int) -> float:
    """Today's income tax on wages, for someone who takes the standard deduction."""
    edition = current_edition()
    taxable = max(income - parameter(edition, f"tp_std_deduction_{suffix}", year), 0.0)
    floors = [bracket_floor(edition, index, status, year) for index in range(1, 8)]
    ceilings = [*floors[1:], np.inf]
    return sum(
        ordinary_rate(edition, index, year) * max(min(taxable, ceiling) - floor, 0.0)
        for index, (floor, ceiling) in enumerate(zip(floors, ceilings, strict=True), start=1)
    )


# ── the bill's own numbers ───────────────────────────────────────────────


def test_the_exemptions_are_the_bills():
    in_2026 = WORKING_AMERICANS_LIMIT.exemptions(2026)
    assert in_2026[_WHERE["single"]] == pytest.approx(46_000)
    assert in_2026[_WHERE["separate"]] == pytest.approx(46_000)
    assert in_2026[_WHERE["joint"]] == pytest.approx(92_000)
    assert in_2026[_WHERE["head_of_household"]] == pytest.approx(64_400)


def test_the_exemptions_rise_with_prices(february_2026):
    limit = WORKING_AMERICANS_LIMIT
    raised = limit.exemptions(2027) / limit.exemptions(2026)
    assert raised == pytest.approx(np.full(4, 328.701 / 319.205), rel=1e-6)
    by_2035 = limit.exemptions(2035)[_WHERE["single"]]
    assert 55_000 < by_2035 < 59_000


@pytest.mark.parametrize(
    ("suffix", "status"),
    [("single", "single"), ("mfj", "joint"), ("hoh", "head_of_household")],
)
def test_the_limit_ends_where_todays_tax_catches_up(suffix, status):
    """At 175% of the exemption the limit and today's tax are about equal, so the bill
    gives nobody a jump in tax."""
    exemption = WORKING_AMERICANS_LIMIT.exemptions(2026)[_WHERE[status]]
    top = WORKING_AMERICANS_LIMIT.reach * exemption
    most = WORKING_AMERICANS_LIMIT.rate * (top - exemption)
    assert most == pytest.approx(_ordinary_tax(top, suffix, status, 2026), rel=0.05)


@pytest.mark.parametrize("year", [2026, 2030, 2036])
def test_the_minimum_tax_stays_below_the_limit(year):
    """The alternative minimum tax would put back what the limit takes off, if it were
    higher. Its exemption is above most of the reach, and past it the limit is higher."""
    edition = current_edition()
    exemptions = WORKING_AMERICANS_LIMIT.exemptions(year)
    for status, suffix in (("single", "single"), ("head_of_household", "hoh"), ("joint", "mfj")):
        exemption = exemptions[_WHERE[status]]
        incomes = np.linspace(exemption, WORKING_AMERICANS_LIMIT.reach * exemption, 200)
        minimum = 0.26 * np.maximum(
            incomes - parameter(edition, f"tp_amt_exemption_{suffix}", year), 0.0
        )
        assert (minimum <= WORKING_AMERICANS_LIMIT.rate * (incomes - exemption) + 1e-6).all()


# ── the parts of the calculation ─────────────────────────────────────────


def test_benefits_left_out_of_income_follow_section_86():
    """A single person with $20,000 of benefits.

    With $10,000 of other income nothing is taxed. With $30,000 the formula taxes half of
    $9,000 and 85% of the $6,000 above the higher line. With $100,000 it taxes 85%.
    """
    taxed = {10_000.0: 0.0, 30_000.0: 4_500.0 + 5_100.0, 100_000.0: 17_000.0}
    for other, amount in taxed.items():
        left_out = untaxed_benefits(np.array([other + amount]), 20_000.0, couple=False)
        assert left_out[0] == pytest.approx(20_000.0 - amount, abs=60)


def test_the_return_with_the_largest_benefits_is_in_the_top_third(monkeypatch):
    """The same weights can add up to a last digit more when they are added one by one.

    The last rank was then above 1, and the return with the largest benefits was in no third.
    """
    drawn = (np.random.default_rng(seed).uniform(0.1, 5.0, 60) for seed in range(100))
    weights = next(each for each in drawn if np.cumsum(each)[-1] > each.sum())
    benefits = np.linspace(1_000.0, 60_000.0, len(weights))
    returns = pd.DataFrame(
        {"weight": weights, "social_security": benefits, "age_head": 70, "married": 1}
    )
    alone = returns.assign(married=0)
    monkeypatch.setattr(
        "fiscal_model.microsim.population.load_filed_returns",
        lambda: pd.concat([returns, alone], ignore_index=True),
    )

    _, averages = tax_exemption.survey_benefits.__wrapped__()
    top = np.cumsum(weights) / np.cumsum(weights)[-1] > 2 / 3
    assert top[-1]
    assert averages[:, 2] == pytest.approx(np.average(benefits[top], weights=weights[top]))


def test_a_lower_tax_takes_part_of_the_child_credit_away():
    """Two children, 2026: a $4,400 credit, of which $3,400 can be a refund."""
    credit = ChildCredit.of(2026)
    income, children, start = np.array([60_000.0]), np.array([2.0]), np.array([200_000.0])
    used, refund = credit.split(np.array([3_948.0]), income, children, start)
    assert (used[0], refund[0]) == (3_948.0, pytest.approx(452.0))
    used, refund = credit.split(np.array([0.0]), income, children, start)
    assert (used[0], refund[0]) == (0.0, pytest.approx(3_400.0))


def test_a_refund_needs_earnings():
    credit = ChildCredit.of(2026)
    _, refund = credit.split(
        np.array([0.0]), np.array([10_000.0]), np.array([2.0]), np.array([200_000.0])
    )
    assert refund[0] == pytest.approx(0.15 * 7_500)


# ── the returns behind it ────────────────────────────────────────────────


def test_todays_tax_is_the_irs_tables():
    """The tax after credits of 2023, by filing status, is the IRS table's within 1%.

    On the returns that the IRS counted. A score takes the incomes that CBO projects.
    """
    who = returns_of_2023()
    credits = np.array(tax_exemption.share_of_other_credits(current_edition()))
    after = np.array(
        tax_exemption._run(FIT_YEAR, None, credits, 0.0, counted=True).tax_after_credits
    )
    table = IRSSOIData().get_bracket_distribution_by_status(FIT_YEAR)
    for status, index in _WHERE.items():
        printed = sum(cell.total_tax for cell in table[status] if cell.agi_floor >= 15_000)
        assert after[who.status == index].sum() == pytest.approx(printed, rel=0.01), status


@pytest.mark.parametrize("year", [2026, 2035])
def test_taxed_benefits_are_cbos(year):
    """The number of returns with benefits is set so that their taxed part is CBO's."""
    edition = current_edition()
    who = returns_of(edition, year)
    joint = who.status == _WHERE["joint"]
    taxed = 0.0
    for kind in tax_exemption._kinds(who, year):
        for group in np.flatnonzero(kind.benefits):
            amount = kind.benefits[group] * tax_exemption._benefits_growth(edition, year)
            left_out = untaxed_benefits(
                who.income[group, :, 0, 0], amount, couple=bool(joint[group])
            )
            each = who.count[group, 0, 0, 0] / who.income.shape[1]
            taxed += float((each * kind.share[group] * (amount - left_out)).sum()) / 1e9
    assert taxed == pytest.approx(series(edition, "rev_iit_ss_benefits")[year], rel=0.02)


def test_every_return_is_counted_once():
    for year in (2026, 2035):
        who = returns_of(current_edition(), year)
        shares = sum(kind.share for kind in tax_exemption._kinds(who, year))
        assert shares == pytest.approx(np.ones(len(who.status)))
        assert all((kind.share >= -1e-12).all() for kind in tax_exemption._kinds(who, year))


# ── what a limit does ────────────────────────────────────────────────────


def test_a_limit_that_reaches_nobody_costs_nothing():
    nobody = TaxLimit(1.0, 1.0, 1.0, rate=1.0, reach=1.0, amounts_for=2026)
    result = tax_cut(2026, nobody)
    assert result.cost == 0.0
    assert result.winners == 0.0


def test_a_higher_exemption_costs_more_and_reaches_more_people():
    lower = TaxLimit(30_000.0, 2.0, 1.4, rate=0.255, reach=1.75, amounts_for=2026)
    small, large = tax_cut(2026, lower), tax_cut(2026, WORKING_AMERICANS_LIMIT)
    assert 0.0 < small.cost < large.cost
    assert small.winners < large.winners
    assert small.below_exemption < large.below_exemption < large.within_reach
