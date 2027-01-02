"""
Tests of the "Who pays" calculation against published distribution tables.

Most "Who pays" tables come from running two laws over the household file. Each
table here splits a tax change that the same calculation can run, so the two can
be set side by side. They are from the Joint Committee on Taxation, the Tax
Policy Center, the Treasury and the Penn Wharton Budget Model. Nothing in the
calculator is set to match them. The splits of the first six were not compared
with anything before this module held the published tables. Those of the two for
2026 were worked out and written down before the published table was opened, and
compared with it before it was registered here.

Groups are matched by counting down from the highest incomes. The published
tables are for 2019 to 2026 and the file is for 2023, so one dollar cutoff
would hold different people in each. The lowest group takes whoever is left, so
a difference in the number of people falls there. The groups of a table of
tenths or percentiles are the same parts of the file.

:data:`WITHDRAWN_BENCHMARKS` is the record of the seven tables this module held
until December 2026. See ``planning/lanes/REVIEW_distribution_sources.md``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from fiscal_model.published_distributions import (
    JCT_DEDUCTIONS_2026,
    JCT_LAW_PARTS_2019,
    JCT_SALT_CAP_2019,
    PWBM_MAXIMUM_2019,
    TPC_RESCUE_PLAN_2021,
    TREASURY_PAYROLL_2025,
    IncomeClass,
    Source,
    jct_itemized_deduction,
    jct_law_part,
    jct_salt_cap_repeal,
    number,
    read_table,
)


@dataclass(frozen=True)
class DistributionalBenchmarkRow:
    """One income group of a published table."""

    group_label: str
    #: Every tax unit in the group, whether or not its tax changes. A percentage of all of
    #: them where the table has ``units_are_percent``.
    units: float
    #: The group's part of the whole change. A table's shares add up to 1.
    share_of_total: float


@dataclass(frozen=True)
class DistributionalBenchmark:
    """A published table and the tax change it splits, lowest incomes first."""

    policy_id: str
    policy_name: str
    source: Source
    analysis_year: int
    #: The two laws the table compares, in words.
    laws: str
    rows: tuple[DistributionalBenchmarkRow, ...]
    #: What is ranked and counted. The calculation ranks the same.
    ranking_universe: str = "tax_unit"
    #: Whether the table names its groups by their part of all units, as tenths do.
    units_are_percent: bool = False


def _class_label(income_class: IncomeClass) -> str:
    if income_class.ceiling is None:
        return f"${income_class.floor:,.0f} and over"
    if not income_class.floor:
        return f"Under ${income_class.ceiling:,.0f}"
    return f"${income_class.floor:,.0f} to ${income_class.ceiling:,.0f}"


def _by_income_class(classes: Sequence[IncomeClass]) -> tuple[DistributionalBenchmarkRow, ...]:
    whole = sum(income_class.tax_change_billions for income_class in classes)
    return tuple(
        DistributionalBenchmarkRow(
            group_label=_class_label(income_class),
            units=income_class.units,
            share_of_total=income_class.tax_change_billions / whole,
        )
        for income_class in classes
    )


def _by_fifth() -> tuple[DistributionalBenchmarkRow, ...]:
    """The Tax Policy Center's fifths. Its printed shares leave 1.4 points in no group."""
    *rows, _ = read_table("tpc_2021_rescue_plan.csv")
    whole = sum(number(row["share_pct"]) for row in rows)
    return tuple(
        DistributionalBenchmarkRow(
            group_label=f"{row['fifth'].capitalize()} fifth",
            units=number(row["units_thousands"]) * 1e3,
            share_of_total=number(row["share_pct"]) / whole,
        )
        for row in rows
    )


def _by_percentile() -> tuple[DistributionalBenchmarkRow, ...]:
    """Penn Wharton's groups. The lowest three fifths pay nothing and are one group here."""
    printed = [
        DistributionalBenchmarkRow(
            group_label=row["group"][0].upper() + row["group"][1:],
            units=number(row["percent_of_units"]),
            share_of_total=number(row["share_pct"]) / 100,
        )
        for row in read_table("pwbm_2019_social_security_maximum.csv")
    ]
    lowest = DistributionalBenchmarkRow(
        group_label="Lowest three fifths",
        units=sum(row.units for row in printed[:3]),
        share_of_total=sum(row.share_of_total for row in printed[:3]),
    )
    return (lowest, *printed[3:])


def _by_tenth() -> tuple[DistributionalBenchmarkRow, ...]:
    """The Treasury's tenths, without the families whose income is negative."""
    rows = read_table("treasury_2025_payroll_taxes.csv")
    whole = sum(number(row["payroll_taxes_billions"]) for row in rows)
    return tuple(
        DistributionalBenchmarkRow(
            group_label=f"{row['tenth'].capitalize()} tenth",
            units=100 / len(rows),
            share_of_total=number(row["payroll_taxes_billions"]) / whole,
        )
        for row in rows
    )


DISTRIBUTIONAL_BENCHMARKS: tuple[DistributionalBenchmark, ...] = (
    DistributionalBenchmark(
        policy_id="jct_salt_cap_2019",
        policy_name="End the $10,000 SALT cap",
        source=JCT_SALT_CAP_2019,
        analysis_year=2019,
        laws="no limit on the deduction, against a $10,000 limit",
        rows=_by_income_class(jct_salt_cap_repeal()),
    ),
    DistributionalBenchmark(
        policy_id="jct_2017_rates_2019",
        policy_name="The 2017 law's tax rates",
        source=JCT_LAW_PARTS_2019,
        analysis_year=2019,
        laws="the 2017 law's rates and brackets, against the ones before it",
        rows=_by_income_class(jct_law_part("rates")),
    ),
    DistributionalBenchmark(
        policy_id="jct_2017_child_credit_2019",
        policy_name="The 2017 law's child tax credit",
        source=JCT_LAW_PARTS_2019,
        analysis_year=2019,
        laws="the 2017 law's child credit, against the $1,000 credit before it",
        rows=_by_income_class(jct_law_part("child_credit")),
    ),
    DistributionalBenchmark(
        policy_id="tpc_rescue_plan_2021",
        policy_name="The American Rescue Plan's payments and credits",
        source=TPC_RESCUE_PLAN_2021,
        analysis_year=2021,
        laws=(
            "the $1,400 payments and the 2021 child and earned income credits, against the law "
            "before them"
        ),
        rows=_by_fifth(),
    ),
    DistributionalBenchmark(
        policy_id="pwbm_social_security_maximum_2021",
        policy_name="Raise the Social Security maximum to $300,000",
        source=PWBM_MAXIMUM_2019,
        analysis_year=2021,
        laws="a maximum of $300,000, against $140,900",
        rows=_by_percentile(),
        units_are_percent=True,
    ),
    DistributionalBenchmark(
        policy_id="treasury_payroll_taxes_2025",
        policy_name="Today's payroll taxes",
        source=TREASURY_PAYROLL_2025,
        analysis_year=2025,
        laws="the payroll taxes of 2025, against none",
        rows=_by_tenth(),
        units_are_percent=True,
    ),
    DistributionalBenchmark(
        policy_id="jct_salt_deduction_2026",
        policy_name="End the deduction for state and local taxes",
        source=JCT_DEDUCTIONS_2026,
        analysis_year=2026,
        laws="no deduction, against the one of 2026 with its cap",
        rows=_by_income_class(jct_itemized_deduction("state_local_taxes")),
    ),
    DistributionalBenchmark(
        policy_id="jct_mortgage_interest_2026",
        policy_name="End the deduction for mortgage interest",
        source=JCT_DEDUCTIONS_2026,
        analysis_year=2026,
        laws="no deduction, against the one of 2026",
        rows=_by_income_class(jct_itemized_deduction("mortgage_interest")),
    ),
    DistributionalBenchmark(
        policy_id="jct_gifts_to_charity_2026",
        policy_name="End the deduction for gifts to charity",
        source=JCT_DEDUCTIONS_2026,
        analysis_year=2026,
        laws="no deduction, against those of 2026 for people who itemize and who do not",
        rows=_by_income_class(jct_itemized_deduction("charitable")),
    ),
)


@dataclass(frozen=True)
class WithdrawnBenchmark:
    """A table this module used to hold, and why it is gone."""

    policy_id: str
    cited: str
    #: What the cited document is.
    document: str
    #: The average gap, in share points, that used to be reported against it.
    reported_gap_pp: float


#: Withdrawn on 2026-12-23, after each cited document was opened. The gaps
#: measured nothing real, so they are not comparable with today's.
WITHDRAWN_BENCHMARKS: tuple[WithdrawnBenchmark, ...] = (
    WithdrawnBenchmark(
        "cbo_tcja_2018",
        "CBO 54796",
        "a 2018 budget option about taxing veterans' disability payments",
        0.00,
    ),
    WithdrawnBenchmark(
        "jct_tcja_2019",
        "JCX-68-17",
        "the right document, but its shares are not the ones that were carried here",
        2.10,
    ),
    WithdrawnBenchmark(
        "cbo_arp_2021",
        "CBO 56952",
        "no such page",
        3.72,
    ),
    WithdrawnBenchmark(
        "jct_salt_repeal_2024",
        "JCX-4-24",
        "an amendment to H.R. 7024",
        5.65,
    ),
    WithdrawnBenchmark(
        "jct_corporate_28_2022",
        "JCX-32-21",
        "a description of retirement-plan provisions",
        2.51,
    ),
    WithdrawnBenchmark(
        "cbo_tcja_extension_2026",
        "CBO 60007",
        "a cost estimate for S. 3045, a land exchange",
        0.74,
    ),
    WithdrawnBenchmark(
        "cbo_pl119_21_2026",
        "CBO 61367",
        "the right document and the right figures, but the split compared with it is now the "
        "Treasury's, so nothing of the calculator's is left to test",
        3.96,
    ),
)


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GroupGap:
    """One group's share of the change, published and calculated."""

    group: str
    published_share: float
    model_share: float

    @property
    def gap_pp(self) -> float:
        """The calculated share less the published one, in percentage points."""
        return (self.model_share - self.published_share) * 100


@dataclass(frozen=True)
class BenchmarkComparison:
    """A published table beside the calculator's own split of the same change."""

    benchmark: DistributionalBenchmark
    per_group: tuple[GroupGap, ...]

    @property
    def mean_absolute_share_error_pp(self) -> float:
        """The average gap. It falls as a table is cut into more groups."""
        return sum(abs(row.gap_pp) for row in self.per_group) / len(self.per_group)

    @property
    def largest_gap(self) -> GroupGap:
        return max(self.per_group, key=lambda row: abs(row.gap_pp))

    @property
    def share_to_move_pp(self) -> float:
        """How much of the change is in the wrong group: half the sum of the gaps.

        Unlike the average, it does not depend on how many groups there are.
        """
        return sum(abs(row.gap_pp) for row in self.per_group) / 2

    @property
    def overall_rating(self) -> str:
        gap = self.mean_absolute_share_error_pp
        if gap < 2.0:
            return "excellent"
        if gap < 5.0:
            return "good"
        if gap < 10.0:
            return "acceptable"
        return "needs_improvement"

    def summary(self) -> dict[str, Any]:
        """The comparison as the API, the dashboard and the evidence report give it."""
        source, largest = self.benchmark.source, self.largest_gap
        return {
            "policy_id": self.benchmark.policy_id,
            "policy_name": self.benchmark.policy_name,
            "source": source.publisher,
            "source_document": f"{source.title}, {source.table}",
            "source_url": source.url,
            "analysis_year": self.benchmark.analysis_year,
            "ranking_universe": self.benchmark.ranking_universe,
            "rating": self.overall_rating,
            "mean_absolute_share_error_pp": self.mean_absolute_share_error_pp,
            "largest_gap_group": largest.group,
            "largest_gap_pp": largest.gap_pp,
            "share_to_move_pp": self.share_to_move_pp,
            "groups": [asdict(row) for row in self.per_group],
        }


def compare_distribution(
    model_shares: Sequence[float], benchmark: DistributionalBenchmark
) -> BenchmarkComparison:
    """Set the calculator's shares, lowest incomes first, beside a published table's."""
    return BenchmarkComparison(
        benchmark=benchmark,
        per_group=tuple(
            GroupGap(row.group_label, row.share_of_total, float(share))
            for row, share in zip(benchmark.rows, model_shares, strict=True)
        ),
    )


def format_comparison(comparison: BenchmarkComparison) -> str:
    """The two splits group by group, for a terminal."""
    benchmark = comparison.benchmark
    largest = comparison.largest_gap
    lines = [
        f"=== {benchmark.policy_name} ===",
        f"{benchmark.source.publisher}, {benchmark.source.title}, {benchmark.source.table}",
        f"Compares {benchmark.laws}, in {benchmark.analysis_year}",
        f"Average gap {comparison.mean_absolute_share_error_pp:.2f} pp "
        f"({comparison.overall_rating}); largest {largest.gap_pp:+.1f} pp, {largest.group}; "
        f"{comparison.share_to_move_pp:.1f}% of the change is in a different group",
    ]
    lines += [
        f"  {row.group:<28} published {row.published_share:6.1%}   "
        f"calculated {row.model_share:6.1%}   gap {row.gap_pp:+5.1f} pp"
        for row in comparison.per_group
    ]
    return "\n".join(lines)


def run_distributional_benchmarks(
    model_runner: Callable[[DistributionalBenchmark], Sequence[float]],
) -> list[BenchmarkComparison]:
    """Compare ``model_runner``'s split with every published table."""
    return [
        compare_distribution(model_runner(benchmark), benchmark)
        for benchmark in DISTRIBUTIONAL_BENCHMARKS
    ]


__all__ = [
    "DISTRIBUTIONAL_BENCHMARKS",
    "WITHDRAWN_BENCHMARKS",
    "BenchmarkComparison",
    "DistributionalBenchmark",
    "DistributionalBenchmarkRow",
    "GroupGap",
    "WithdrawnBenchmark",
    "compare_distribution",
    "format_comparison",
    "run_distributional_benchmarks",
]
