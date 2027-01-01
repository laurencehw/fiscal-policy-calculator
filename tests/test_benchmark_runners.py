"""
The calculator's own split of a tax change, beside eight published tables.

The readings pinned here are the ones the site reports. They are records and not
targets: nothing in the calculator is set to match a table. If one moves, then the
household file, the tax calculator or the two laws being compared changed. Record
the new figure and the reason in ``docs/CHANGELOG.md``, and never change the
calculator to get an old one back. The two on payroll taxes are from
``planning/lanes/REVIEW_who_pays_payroll.md`` and the others from
``planning/lanes/REVIEW_who_pays_year.md``, which gave each table the law and the
incomes of its own year.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pandas as pd
import pytest

from fiscal_model.distribution_engine import tax_changes_by_record
from fiscal_model.distribution_laws import expired_rate_schedule, policy_to_microsim_law
from fiscal_model.distribution_table import (
    GIFTS_TEST_NOTE,
    INCOMES_80TH_TO_95TH,
    MAXIMUM_TEST_NOTE,
    MORTGAGE_TEST_NOTE,
    PAYROLL_TEST_NOTE,
    SALT_DEDUCTION_TEST_NOTE,
    SALT_TEST_NOTE,
    table_notes,
)
from fiscal_model.microsim.population import without_dependents
from fiscal_model.payroll import create_ss_eliminate_cap
from fiscal_model.published_distributions import TREASURY_2025, read_table
from fiscal_model.validation import benchmark_runners
from fiscal_model.validation.benchmark_runners import (
    BENCHMARK_DEDUCTIONS,
    BENCHMARK_PAYROLL_TAXES,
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
            ("jct_salt_cap_2019", 3.93, -12.7, "$1,000,000 and over", 13.8, "good"),
            ("jct_2017_rates_2019", 0.48, 1.2, "$75,000 to $100,000", 2.6, "excellent"),
            ("jct_2017_child_credit_2019", 1.39, -6.3, "$200,000 to $500,000", 7.6, "excellent"),
            ("tpc_rescue_plan_2021", 2.65, -5.6, "Highest fifth", 6.6, "good"),
            (
                "pwbm_social_security_maximum_2021",
                3.42,
                7.3,
                "95th to 99th percentile",
                12.0,
                "good",
            ),
            ("treasury_payroll_taxes_2025", 0.71, -1.2, "Second tenth", 3.5, "excellent"),
            ("jct_salt_deduction_2026", 0.68, 2.8, "$1,000,000 and over", 4.1, "excellent"),
            ("jct_mortgage_interest_2026", 0.74, -3.4, "$200,000 to $500,000", 4.5, "excellent"),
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
        """The largest miss of the eight, and one that the site states in words."""
        highest = comparisons["jct_salt_cap_2019"].per_group[-1]
        assert highest.published_share == pytest.approx(0.522, abs=5e-4)
        assert highest.model_share == pytest.approx(0.395, abs=5e-4)

    def test_the_salt_pages_quote_this_test_as_it_stands(self, comparisons):
        groups = comparisons["jct_salt_cap_2019"].per_group[:-2]
        assert groups[-1].group == "$200,000 to $500,000"
        calculated = round(100 * sum(row.model_share for row in groups))
        published = round(100 * sum(row.published_share for row in groups))
        assert f"It gives {calculated}% of that tax cut" in SALT_TEST_NOTE
        assert f"gives them {published}%" in SALT_TEST_NOTE
        # And the number of returns that gain, which the published table prints too.
        (repeal,) = BENCHMARK_POLICIES["jct_salt_cap_2019"]
        file = without_dependents(tax_changes_by_record(repeal(), 2019))
        gain = file["weight"][file["tax_change"] < -0.01].sum() / 1e6
        *_, total = read_table("jct_2019_salt_cap_repeal.csv")
        assert f"It has {gain:.0f} million families paying less" in SALT_TEST_NOTE
        assert f"Committee has {float(total['returns_millions']):.0f} million" in SALT_TEST_NOTE

    @pytest.mark.parametrize(
        ("policy_id", "note", "points"),
        [
            ("jct_salt_deduction_2026", SALT_DEDUCTION_TEST_NOTE, 3),
            ("jct_mortgage_interest_2026", MORTGAGE_TEST_NOTE, 4),
        ],
    )
    def test_the_pages_that_end_a_deduction_quote_their_tests_as_they_stand(
        self, comparisons, policy_id, note, points
    ):
        comparison = comparisons[policy_id]
        highest = comparison.per_group[-2:]
        assert highest[0].group == "$500,000 to $1,000,000"
        calculated = round(100 * sum(row.model_share for row in highest))
        published = round(100 * sum(row.published_share for row in highest))
        assert f"puts {calculated}% of this tax on the 4 million families" in note
        assert f"the Joint Committee puts {published}% on them" in note
        # How many they are, and the income in the file where they start.
        families = sum(row.units for row in comparison.benchmark.rows[-2:])
        assert round(families / 1e6) == 4
        (end,) = BENCHMARK_POLICIES[policy_id]
        file = without_dependents(tax_changes_by_record(end())).sort_values(
            "agi", ascending=False
        )
        start = float(file["agi"][file["weight"].cumsum() >= families].iloc[0])
        assert round(start, -4) == 460_000
        assert "from about $460,000" in note
        assert points - 1 < max(abs(row.gap_pp) for row in comparison.per_group) < points
        assert f"the two shares are within {points} points of each other" in note

    def test_the_page_on_gifts_quotes_its_test_as_it_stands(self, comparisons):
        comparison = comparisons["jct_gifts_to_charity_2026"]
        highest = comparison.per_group[-2:]
        assert highest[0].group == "$500,000 to $1,000,000"
        calculated = round(100 * sum(row.model_share for row in highest))
        published = round(100 * sum(row.published_share for row in highest))
        assert f"{calculated}%" in GIFTS_TEST_NOTE
        assert f"{published}%" in GIFTS_TEST_NOTE
        assert 2 < max(abs(row.gap_pp) for row in comparison.per_group) < 3
        assert "within 3 points" in GIFTS_TEST_NOTE

    def test_the_payroll_pages_quote_their_tests_as_they_stand(self, comparisons):
        maximum = {row.group: row for row in comparisons["pwbm_social_security_maximum_2021"].per_group}
        between = [maximum["80th to 90th percentile"], maximum["90th to 95th percentile"]]
        calculated = round(100 * sum(row.model_share for row in between))
        published = round(100 * sum(row.published_share for row in between))
        assert f"It puts {calculated}% of that tax on families between" in MAXIMUM_TEST_NOTE
        assert f"Penn Wharton puts {published}% on them" in MAXIMUM_TEST_NOTE
        # The incomes at those two percentiles in 2023, which the note raises to its table's year.
        file = without_dependents(BENCHMARK_PAYROLL_TAXES["treasury_payroll_taxes_2025"]())
        ranked = file.sort_values("agi")
        part = ranked["weight"].cumsum() / ranked["weight"].sum()
        at = [float(ranked["agi"][part >= level].iloc[0]) for level in (0.80, 0.95)]
        assert at == pytest.approx(INCOMES_80TH_TO_95TH, abs=1_000)
        eliminate = create_ss_eliminate_cap(start_year=2026)
        notes = table_notes(eliminate, SimpleNamespace(published=None, year=2026))
        assert MAXIMUM_TEST_NOTE.format(low=130_000, high=300_000) in notes
        assert "for incomes from about $130,000 to $300,000 may be too low" in notes[-1]
        # Every tenth of the Treasury's.
        tenths = comparisons["treasury_payroll_taxes_2025"].per_group
        assert len(tenths) == 10
        assert max(abs(row.gap_pp) for row in tenths) < 2
        assert "within 2 points" in PAYROLL_TEST_NOTE

    def test_every_table_is_compared(self, comparisons):
        assert list(comparisons) == [b.policy_id for b in DISTRIBUTIONAL_BENCHMARKS]
        assert {*BENCHMARK_POLICIES, *BENCHMARK_PAYROLL_TAXES, *BENCHMARK_DEDUCTIONS} == set(
            comparisons
        )


class TestTheTwoLaws:
    """Each comparison runs the two laws its table is about, and nothing else."""

    @staticmethod
    def _laws(policy_id: str):
        """The household file starts in 2023, which stands in for the years before it."""
        (year,) = {b.analysis_year for b in DISTRIBUTIONAL_BENCHMARKS if b.policy_id == policy_id}
        assert year < 2023
        return [policy_to_microsim_law(create(), 2023) for create in BENCHMARK_POLICIES[policy_id]]

    def test_the_salt_table_starts_from_a_10000_dollar_cap(self):
        """The cap of 2023 is $10,000, so the starting law is empty."""
        (law,) = self._laws("jct_salt_cap_2019")
        assert (law.baseline, law.reform) == ({}, {"salt_cap": None})

    def test_the_rates_table_changes_the_rate_schedule_alone(self):
        (law,) = self._laws("jct_2017_rates_2019")
        assert law.baseline == {"ordinary_schedule": expired_rate_schedule(2023)}
        assert law.reform == {}

    def test_the_child_credit_table_goes_from_1000_to_2000_dollars(self):
        (law,) = self._laws("jct_2017_child_credit_2019")
        assert (law.baseline["ctc_amount"], law.reform["ctc_amount"]) == (1_000, 2_000)

    def test_the_rescue_plan_is_a_child_credit_an_earned_income_credit_and_a_payment(self):
        laws = self._laws("tpc_rescue_plan_2021")
        # The credit for workers without children is the 2025 budget's copy of the plan's own. It
        # prints $1,749 for 2024, when the credit in law was $632. In 2023 that was $600.
        assert [law.baseline for law in laws] == [{}, laws[1].baseline, {}]
        assert laws[1].baseline["eitc_childless_max_credit"] == 600
        child, earned_income, payment = (law.reform for law in laws)
        assert (child["ctc_amount"], child["ctc_amount_under_6"]) == (3_000, 3_600)
        assert child["ctc_fully_refundable"] is True
        assert earned_income["eitc_childless_max_credit"] == pytest.approx(
            1_749 * 600 / 632, rel=1e-3
        )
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
        monkeypatch.setattr(benchmark_runners, "tax_changes_by_record", lambda policy, year: frame)
        monkeypatch.setitem(BENCHMARK_POLICIES, "by_hand", (object,))

    def test_groups_are_filled_from_the_highest_income_down(self, three_records):
        # The highest two units: all of the first record and half of the second.
        shares = default_model_runner(self._benchmark(99, 2, 2))
        assert shares == pytest.approx((2 / 18, 4 / 18, 12 / 18))

    def test_only_the_lowest_group_is_short_when_the_file_has_fewer_units(self, three_records):
        benchmark = self._benchmark(99, 2, 2)
        few, many = (shares_by_count(benchmark, [size, 2, 2]) for size in (1, 1_000))
        assert few == many

    def test_tenths_and_percentiles_are_parts_of_the_file(self, three_records):
        # Two thirds of all six units are the highest four: all of the first two records and
        # a third of the last.
        tenths = replace(self._benchmark(100 / 3, 200 / 3), units_are_percent=True)
        assert default_model_runner(tenths) == pytest.approx((2 / 18, 16 / 18))

    def test_several_proposals_are_added_up_return_by_return(self, three_records, monkeypatch):
        monkeypatch.setitem(BENCHMARK_POLICIES, "by_hand", (object, object))
        assert default_model_runner(self._benchmark(99, 2, 2)) == pytest.approx(
            (2 / 18, 4 / 18, 12 / 18)
        )
