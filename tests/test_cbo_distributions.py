"""
The eight published tables that test the "Who pays" calculation, and the arithmetic.

The figures come from the documents. ``test_benchmark_runners.py`` holds what the
calculator gets on each of them.
"""

from __future__ import annotations

import json

import pytest

from fiscal_model.published_distributions import read_table
from fiscal_model.validation.cbo_distributions import (
    DISTRIBUTIONAL_BENCHMARKS,
    WITHDRAWN_BENCHMARKS,
    compare_distribution,
    format_comparison,
    run_distributional_benchmarks,
)

BY_ID = {benchmark.policy_id: benchmark for benchmark in DISTRIBUTIONAL_BENCHMARKS}
RESCUE_PLAN = BY_ID["tpc_rescue_plan_2021"]


def _published(benchmark) -> list[float]:
    return [row.share_of_total for row in benchmark.rows]


def _moved(benchmark, points: float) -> list[float]:
    """The published shares with ``points`` moved from the highest group to the lowest."""
    shares = _published(benchmark)
    shares[0] += points / 100
    shares[-1] -= points / 100
    return shares


class TestTables:
    def test_nine_tables_from_four_publishers(self):
        assert list(BY_ID) == [
            "jct_salt_cap_2019",
            "jct_2017_rates_2019",
            "jct_2017_child_credit_2019",
            "tpc_rescue_plan_2021",
            "pwbm_social_security_maximum_2021",
            "treasury_payroll_taxes_2025",
            "jct_salt_deduction_2026",
            "jct_mortgage_interest_2026",
            "jct_gifts_to_charity_2026",
        ]
        publishers = {b.source.publisher for b in DISTRIBUTIONAL_BENCHMARKS}
        assert publishers == {
            "Joint Committee on Taxation",
            "Penn Wharton Budget Model",
            "U.S. Treasury, Office of Tax Analysis",
            "Urban-Brookings Tax Policy Center",
        }

    @pytest.mark.parametrize("benchmark", DISTRIBUTIONAL_BENCHMARKS, ids=lambda b: b.policy_id)
    def test_each_says_what_it_compares_and_where_it_is_from(self, benchmark):
        assert "against" in benchmark.laws
        assert benchmark.ranking_universe == "tax_unit"
        assert benchmark.source.url.startswith("https://")
        assert benchmark.source.table
        assert sum(_published(benchmark)) == pytest.approx(1.0)
        assert all(row.units > 0 for row in benchmark.rows)

    @pytest.mark.parametrize(
        ("policy_id", "groups", "lowest", "highest"),
        [
            ("jct_salt_cap_2019", 7, 0.0, 40.4 / 77.4),
            ("jct_2017_rates_2019", 11, 0.0, 29_540 / 198_418),
            ("jct_2017_child_credit_2019", 11, 82 / 66_406, 0.0),
            ("tpc_rescue_plan_2021", 5, 23.3 / 98.6, 8.8 / 98.6),
            ("pwbm_social_security_maximum_2021", 7, 0.0, 0.02),
            ("treasury_payroll_taxes_2025", 10, 6.0 / 1606.8, 545.7 / 1606.8),
            ("jct_salt_deduction_2026", 12, 0.0, 1_334 / 58_636),
            ("jct_mortgage_interest_2026", 12, 0.0, 4_949 / 52_991),
            ("jct_gifts_to_charity_2026", 12, 0.0, 42_801 / 77_028),
        ],
    )
    def test_shares_are_the_printed_dollars(self, policy_id, groups, lowest, highest):
        shares = _published(BY_ID[policy_id])
        assert len(shares) == groups
        assert shares[0] == pytest.approx(lowest)
        assert shares[-1] == pytest.approx(highest)

    def test_a_table_of_percentiles_covers_everybody(self):
        by_part = [b for b in DISTRIBUTIONAL_BENCHMARKS if b.units_are_percent]
        assert len(by_part) == 2
        for benchmark in by_part:
            assert sum(row.units for row in benchmark.rows) == pytest.approx(100)

    def test_the_treasurys_dollars_are_its_printed_shares(self):
        printed = [float(row["share_pct"]) for row in read_table("treasury_2025_payroll_taxes.csv")]
        dollars = [
            float(row["payroll_taxes_billions"])
            for row in read_table("treasury_2025_payroll_taxes.csv")
        ]
        # The families with negative incomes are in the total and in no tenth.
        assert [100 * amount / 1610.4 for amount in dollars] == pytest.approx(printed, abs=0.06)

    def test_group_names_give_their_income_range(self):
        names = [row.group_label for row in BY_ID["jct_salt_cap_2019"].rows]
        assert names[0] == "Under $50,000"
        assert names[3] == "$100,000 to $200,000"
        assert names[-1] == "$1,000,000 and over"
        assert RESCUE_PLAN.rows[-1].group_label == "Highest fifth"


class TestWithdrawn:
    """The seven tables this module held until December 2026."""

    def test_the_record_is_kept_and_none_of_them_is_still_compared(self):
        withdrawn = {benchmark.policy_id for benchmark in WITHDRAWN_BENCHMARKS}
        assert withdrawn == {
            "cbo_tcja_2018",
            "jct_tcja_2019",
            "cbo_arp_2021",
            "jct_salt_repeal_2024",
            "jct_corporate_28_2022",
            "cbo_tcja_extension_2026",
            "cbo_pl119_21_2026",
        }
        assert not withdrawn & set(BY_ID)

    def test_each_says_what_the_cited_document_really_is(self):
        for benchmark in WITHDRAWN_BENCHMARKS:
            assert benchmark.cited.startswith(("CBO ", "JCX-"))
            assert benchmark.document
            assert benchmark.reported_gap_pp >= 0


class TestComparison:
    def test_the_published_shares_match_themselves(self):
        comparison = compare_distribution(_published(RESCUE_PLAN), RESCUE_PLAN)
        assert comparison.mean_absolute_share_error_pp == 0
        assert comparison.share_to_move_pp == 0
        assert comparison.overall_rating == "excellent"

    def test_the_three_ways_a_gap_is_measured(self):
        comparison = compare_distribution(_moved(RESCUE_PLAN, 6.0), RESCUE_PLAN)
        # Two of five groups are 6 points off, and 6% of the change is misplaced.
        assert comparison.mean_absolute_share_error_pp == pytest.approx(12 / 5)
        assert comparison.share_to_move_pp == pytest.approx(6.0)
        assert abs(comparison.largest_gap.gap_pp) == pytest.approx(6.0)
        assert comparison.per_group[0].gap_pp == pytest.approx(6.0)
        assert comparison.per_group[-1].gap_pp == pytest.approx(-6.0)

    @pytest.mark.parametrize(
        ("moved", "rating"),
        [
            (4.9, "excellent"),
            (5.1, "good"),
            (12.4, "good"),
            (12.6, "acceptable"),
            (24.9, "acceptable"),
            (25.1, "needs_improvement"),
        ],
    )
    def test_ratings_change_at_averages_of_2_5_and_10_points(self, moved, rating):
        # With five groups the average gap is two fifths of the points moved.
        comparison = compare_distribution(_moved(RESCUE_PLAN, moved), RESCUE_PLAN)
        assert comparison.overall_rating == rating

    def test_a_split_with_the_wrong_number_of_groups_is_refused(self):
        with pytest.raises(ValueError):
            compare_distribution([0.5, 0.5], RESCUE_PLAN)

    def test_the_summary_can_be_written_as_json(self):
        comparison = compare_distribution(_moved(RESCUE_PLAN, 6.0), RESCUE_PLAN)
        summary = json.loads(json.dumps(comparison.summary()))
        assert summary["policy_id"] == "tpc_rescue_plan_2021"
        assert summary["source"] == "Urban-Brookings Tax Policy Center"
        assert summary["source_document"].endswith("Table T21-0039")
        assert summary["source_url"] == RESCUE_PLAN.source.url
        assert summary["mean_absolute_share_error_pp"] == pytest.approx(2.4)
        assert [group["group"] for group in summary["groups"]] == [
            row.group_label for row in RESCUE_PLAN.rows
        ]
        assert sum(group["model_share"] for group in summary["groups"]) == pytest.approx(1.0)

    def test_the_printed_comparison_names_its_source_and_every_group(self):
        text = format_comparison(compare_distribution(_moved(RESCUE_PLAN, 6.0), RESCUE_PLAN))
        assert "Urban-Brookings Tax Policy Center" in text
        assert "Average gap 2.40 pp (good)" in text
        assert all(row.group_label in text for row in RESCUE_PLAN.rows)

    def test_every_table_is_run(self):
        found = run_distributional_benchmarks(_published)
        assert [comparison.benchmark for comparison in found] == list(DISTRIBUTIONAL_BENCHMARKS)
        assert all(c.mean_absolute_share_error_pp == 0 for c in found)
