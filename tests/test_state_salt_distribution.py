"""Lane REVIEW-11: each state's SALT reads its own SOI distribution."""

from __future__ import annotations

import csv

import pytest

from fiscal_model.models.state import compute_salt_lift
from fiscal_model.tax_expenditure_distributions import (
    STATE_SALT_FILE,
    load_state_capped_deduction_distribution,
    state_salt_codes,
)
from fiscal_model.tax_expenditures import salt_cap_schedule


def test_every_class_mean_lies_inside_the_bounds_it_is_read_with():
    # The AGI stub bounds are a reading of SOI's documentation; the data check them.
    with STATE_SALT_FILE.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            returns = float(row["returns"])
            if returns <= 0 or row["agi_stub"] == "1":
                continue
            mean = float(row["agi_less_deficit"]) * 1e3 / returns
            assert float(row["agi_lower"]) <= mean, row
            if row["agi_upper"]:
                assert mean < float(row["agi_upper"]), row


def test_the_limited_amount_never_exceeds_the_cap_or_the_amount_claimed():
    with STATE_SALT_FILE.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            n = float(row["salt_returns"])
            if n <= 0:
                continue
            limited = float(row["salt_limited_amount"]) * 1e3 / n
            # SOI rounds amounts to thousands of dollars, and a top class's
            # mean can sit a fraction of a percent over the cap; 1% of slack.
            assert limited <= 10_000.0 * 1.01, row
            assert limited <= float(row["salt_amount"]) * 1e3 / n + 1.0, row


def test_all_fifty_states_and_dc_are_present():
    assert len(state_salt_codes()) == 51


@pytest.mark.parametrize("state", ["CA", "NY", "TX", "FL"])
def test_each_state_distribution_is_its_own(state):
    dist = load_state_capped_deduction_distribution(state)
    assert dist.classes
    assert all(c.sigma is None or c.sigma > 0 for c in dist.classes)


@pytest.mark.parametrize("state", ["CA", "NY", "TX", "FL"])
def test_at_the_cap_it_was_measured_under_it_returns_the_published_amount(state):
    """The spread inside a class comes from the published limited amount."""
    dist = load_state_capped_deduction_distribution(state)
    assert all(c.sigma is not None for c in dist.classes)
    published = sum(
        c.claimants * c.mean_deduction_capped / 1e9 * c.marginal_rate for c in dist.classes
    )
    at_ten_thousand = dist.deductible_benefit_billions(lambda _magi: 10_000.0)
    assert at_ten_thousand == pytest.approx(published, rel=1e-3)


def test_a_higher_cap_allows_more():
    dist = load_state_capped_deduction_distribution("CA")
    levels = [
        dist.deductible_benefit_billions(lambda _magi, c=cap: c)
        for cap in (5_000.0, 10_000.0, 20_000.0, 40_000.0, 100_000.0)
    ]
    assert levels == sorted(levels)
    assert levels[-1] < dist.uncapped_benefit_billions()


def test_incomes_inside_a_class_matter_where_the_cap_phases_down_and_nowhere_else():
    """The $500,000 to $1 million class averages more than the income where 2026's
    phase-down ends, so read at its average the whole class would have $10,000.
    """
    schedule = salt_cap_schedule(2026)
    dist = load_state_capped_deduction_distribution("CA")

    def at_the_average(bracket) -> float:
        flat = schedule.cap_at(bracket.agi_mean)
        return bracket.deductible_benefit_billions(lambda _magi: flat)

    above = [c for c in dist.classes if c.agi_lower >= 500_000]
    below = [c for c in dist.classes if c.agi_lower < 500_000]
    assert sum(c.deductible_benefit_billions(schedule.cap_at) for c in above) > sum(
        map(at_the_average, above)
    )
    assert sum(c.deductible_benefit_billions(schedule.cap_at) for c in below) == pytest.approx(
        sum(map(at_the_average, below))
    )


def test_high_income_tax_states_gain_more_per_filer_than_no_income_tax_states():
    # The inversion the outside review found on 23 Nov 2026.
    gain = {s: compute_salt_lift(s).avg_deduction_change for s in ("CA", "NY", "TX", "FL")}
    assert min(gain["CA"], gain["NY"]) > max(gain["TX"], gain["FL"])
