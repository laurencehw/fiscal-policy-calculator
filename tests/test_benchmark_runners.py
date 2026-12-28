"""
The calculator's own split of a tax change, beside four published tables.

The readings pinned here are the ones the site reports. They are records and not
targets: nothing in the calculator is set to match a table. If one moves, then the
household file, the tax calculator or the two laws being compared changed. Record
the new figure and the reason in ``docs/CHANGELOG.md``, and never change the
calculator to get an old one back. Today's are from the third run in
``planning/lanes/REVIEW_household_file.md``.
"""

from __future__ import annotations

import pandas as pd
import pytest

from fiscal_model.distribution_engine import tax_changes_by_record
from fiscal_model.distribution_laws import (
    expired_rate_schedule,
    first_year_in_force,
    policy_to_microsim_law,
)
from fiscal_model.distribution_table import SALT_TEST_NOTE
from fiscal_model.microsim.population import without_dependents
from fiscal_model.published_distributions import TREASURY_2025, read_table
from fiscal_model.validation import benchmark_runners
from fiscal_model.validation.benchmark_runners import (
    BENCHMARK_POLICIES,
    default_model_runner,
    shares_by_count,
)
from fiscal_model.validation.cbo_distributions import (
    DISTRIBUTIONAL_BENCHMARKS,
    DistributionalBenchmark,
    DistributionalBenchmarkRow,
    run_distributional_benchmarks,
)


@pytest.fixture(scope="module")
def comparisons():
    found = run_distributional_benchmarks(default_model_runner)
    return {comparison.benchmark.policy_id: comparison for comparison in found}


class TestReadings:
    @pytest.mark.parametrize(
        ("policy_id", "average", "largest", "group", "in_another_group", "rating"),
        [
            ("jct_salt_cap_2019", 3.63, -11.1, "$1,000,000 and over", 12.7, "good"),
            ("jct_2017_rates_2019", 0.23, 0.8, "$75,000 to $100,000", 1.3, "excellent"),
            ("jct_2017_child_credit_2019", 1.36, -6.2, "$200,000 to $500,000", 7.5, "excellent"),
            ("tpc_rescue_plan_2021", 2.82, -5.7, "Highest fifth", 7.1, "good"),
        ],
    )
    def test_the_gap_to_each_published_table(
        self, comparisons, policy_id, average, largest, group, in_another_group, rating
    ):
        comparison = comparisons[policy_id]
        assert comparison.mean_absolute_share_error_pp == pytest.approx(average, abs=0.005)
        assert comparison.largest_gap.group == group
        assert comparison.largest_gap.gap_pp == pytest.approx(largest, abs=0.05)
        assert comparison.share_to_move_pp == pytest.approx(in_another_group, abs=0.05)
        assert comparison.overall_rating == rating

    def test_the_salt_split_gives_too_little_to_the_highest_incomes(self, comparisons):
        """The largest miss of the four, and the one the site states in words."""
        highest = comparisons["jct_salt_cap_2019"].per_group[-1]
        assert highest.published_share == pytest.approx(0.522, abs=5e-4)
        assert highest.model_share == pytest.approx(0.411, abs=5e-4)

    def test_the_salt_pages_quote_this_test_as_it_stands(self, comparisons):
        groups = comparisons["jct_salt_cap_2019"].per_group[:-2]
        assert groups[-1].group == "$200,000 to $500,000"
        calculated = round(100 * sum(row.model_share for row in groups))
        published = round(100 * sum(row.published_share for row in groups))
        assert f"It gives {calculated}% of that tax cut" in SALT_TEST_NOTE
        assert f"gives them {published}%" in SALT_TEST_NOTE
        # And the number of returns that gain, which the published table prints too.
        (repeal,) = BENCHMARK_POLICIES["jct_salt_cap_2019"]
        file = without_dependents(tax_changes_by_record(repeal()))
        gain = file["weight"][file["tax_change"] < -0.01].sum() / 1e6
        *_, total = read_table("jct_2019_salt_cap_repeal.csv")
        assert f"It has {gain:.0f} million families paying less" in SALT_TEST_NOTE
        assert f"Committee has {float(total['returns_millions']):.0f} million" in SALT_TEST_NOTE

    def test_every_table_is_compared(self, comparisons):
        assert list(comparisons) == [b.policy_id for b in DISTRIBUTIONAL_BENCHMARKS]
        assert set(BENCHMARK_POLICIES) == set(comparisons)


class TestTheTwoLaws:
    """Each comparison runs the two laws its table is about, and nothing else."""

    @staticmethod
    def _laws(policy_id: str):
        policies = [create() for create in BENCHMARK_POLICIES[policy_id]]
        return [policy_to_microsim_law(p, first_year_in_force(p)) for p in policies]

    def test_the_salt_table_starts_from_a_10000_dollar_cap(self):
        """The calculator's own cap is $10,000, so the starting law is empty."""
        (law,) = self._laws("jct_salt_cap_2019")
        assert (law.baseline, law.reform) == ({}, {"salt_cap": None})

    def test_the_rates_table_changes_the_rate_schedule_alone(self):
        (law,) = self._laws("jct_2017_rates_2019")
        assert law.baseline == {"ordinary_schedule": expired_rate_schedule()}
        assert law.reform == {}

    def test_the_child_credit_table_goes_from_1000_to_2000_dollars(self):
        (law,) = self._laws("jct_2017_child_credit_2019")
        assert (law.baseline["ctc_amount"], law.reform["ctc_amount"]) == (1_000, 2_000)

    def test_the_rescue_plan_is_a_child_credit_an_earned_income_credit_and_a_payment(self):
        laws = self._laws("tpc_rescue_plan_2021")
        # The credit for workers without children is the 2025 budget's copy of the plan's own.
        assert [law.baseline for law in laws] == [{}, laws[1].baseline, {}]
        assert laws[1].baseline["eitc_childless_max_credit"] == 632
        child, earned_income, payment = (law.reform for law in laws)
        assert (child["ctc_amount"], child["ctc_amount_under_6"]) == (3_000, 3_600)
        assert child["ctc_fully_refundable"] is True
        assert earned_income["eitc_childless_max_credit"] == 1_749
        assert payment["rebate_per_person"] == 1_400


class TestSharesByCount:
    """A small file, worked out by hand."""

    @staticmethod
    def _benchmark(*units: float) -> DistributionalBenchmark:
        return DistributionalBenchmark(
            policy_id="by_hand",
            policy_name="By hand",
            source=TREASURY_2025,
            analysis_year=2025,
            laws="one law, against another",
            rows=tuple(
                DistributionalBenchmarkRow(f"group {i}", count, 1 / len(units))
                for i, count in enumerate(units)
            ),
        )

    @pytest.fixture
    def three_records(self, monkeypatch):
        # Incomes of 100, 50 and 10, standing for 1, 2 and 3 units, in no order.
        frame = pd.DataFrame(
            {"agi": [50.0, 10.0, 100.0], "weight": [2.0, 3.0, 1.0], "tax_change": [-3.0, -1.0, -9.0]}
        )
        monkeypatch.setattr(benchmark_runners, "tax_changes_by_record", lambda policy: frame)
        monkeypatch.setitem(BENCHMARK_POLICIES, "by_hand", (object,))

    def test_groups_are_filled_from_the_highest_income_down(self, three_records):
        # The highest two units: all of the first record and half of the second.
        shares = default_model_runner(self._benchmark(99, 2, 2))
        assert shares == pytest.approx((2 / 18, 4 / 18, 12 / 18))

    def test_only_the_lowest_group_is_short_when_the_file_has_fewer_units(self, three_records):
        benchmark = self._benchmark(99, 2, 2)
        few, many = (shares_by_count(benchmark, [size, 2, 2]) for size in (1, 1_000))
        assert few == many

    def test_several_proposals_are_added_up_return_by_return(self, three_records, monkeypatch):
        monkeypatch.setitem(BENCHMARK_POLICIES, "by_hand", (object, object))
        assert default_model_runner(self._benchmark(99, 2, 2)) == pytest.approx(
            (2 / 18, 4 / 18, 12 / 18)
        )
