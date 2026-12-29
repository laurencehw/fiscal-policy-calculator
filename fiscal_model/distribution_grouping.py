"""
Grouping helpers for distributional analysis.
"""

import numpy as np
import pandas as pd

from .data.irs_soi import TaxBracketData
from .distribution_core import IncomeGroup, IncomeGroupType

TOP_INCOME_BREAKOUT_THRESHOLDS = [
    ("Bottom 80%", 0, 170_000),
    ("80th-90th Percentile", 170_000, 215_000),
    ("90th-95th Percentile", 215_000, 335_000),
    ("95th-99th Percentile", 335_000, 800_000),
    ("Top 1% (excl. 0.1%)", 800_000, 3_500_000),
    ("Top 0.1%", 3_500_000, None),
]


def get_group_thresholds(
    group_type: IncomeGroupType,
    custom_brackets: list[tuple[float, float | None]] | None = None,
) -> list[tuple[str, float, float | None]]:
    """Return threshold definitions for a supported group type."""
    if group_type == IncomeGroupType.QUINTILE:
        return [
            ("Lowest Quintile", 0, 35_000),
            ("Second Quintile", 35_000, 65_000),
            ("Middle Quintile", 65_000, 105_000),
            ("Fourth Quintile", 105_000, 170_000),
            ("Top Quintile", 170_000, None),
        ]
    if group_type == IncomeGroupType.DECILE:
        return [
            ("1st Decile", 0, 15_000),
            ("2nd Decile", 15_000, 28_000),
            ("3rd Decile", 28_000, 42_000),
            ("4th Decile", 42_000, 55_000),
            ("5th Decile", 55_000, 72_000),
            ("6th Decile", 72_000, 92_000),
            ("7th Decile", 92_000, 118_000),
            ("8th Decile", 118_000, 155_000),
            ("9th Decile", 155_000, 220_000),
            ("10th Decile", 220_000, None),
        ]
    if group_type == IncomeGroupType.JCT_DOLLAR:
        return [
            ("Less than $10K", 0, 10_000),
            ("$10K-$20K", 10_000, 20_000),
            ("$20K-$30K", 20_000, 30_000),
            ("$30K-$40K", 30_000, 40_000),
            ("$40K-$50K", 40_000, 50_000),
            ("$50K-$75K", 50_000, 75_000),
            ("$75K-$100K", 75_000, 100_000),
            ("$100K-$200K", 100_000, 200_000),
            ("$200K-$500K", 200_000, 500_000),
            ("$500K-$1M", 500_000, 1_000_000),
            ("$1M and over", 1_000_000, None),
        ]
    if group_type == IncomeGroupType.CUSTOM:
        if custom_brackets is None:
            raise ValueError("custom_brackets required for CUSTOM group type")
        return [
            (
                f"${floor/1e3:.0f}K-${ceiling/1e3:.0f}K" if ceiling else f"${floor/1e3:.0f}K+",
                floor,
                ceiling,
            )
            for floor, ceiling in custom_brackets
        ]
    raise ValueError(f"Unknown group type: {group_type}")


def generate_synthetic_brackets(data_year: int) -> list[TaxBracketData]:
    """Generate synthetic bracket data based on typical IRS distributions."""
    synthetic_data = [
        (1, 5_000, 8.5, 25, 5, 0.3),
        (5_000, 10_000, 10.2, 76, 20, 0.8),
        (10_000, 15_000, 10.8, 135, 45, 2.1),
        (15_000, 20_000, 9.5, 166, 68, 3.8),
        (20_000, 25_000, 8.2, 184, 82, 5.2),
        (25_000, 30_000, 7.3, 201, 96, 7.1),
        (30_000, 40_000, 12.5, 437, 230, 18.5),
        (40_000, 50_000, 10.1, 455, 265, 24.2),
        (50_000, 75_000, 18.2, 1140, 720, 75.0),
        (75_000, 100_000, 12.8, 1100, 750, 90.5),
        (100_000, 200_000, 21.5, 3050, 2200, 310.0),
        (200_000, 500_000, 8.5, 2550, 2000, 380.0),
        (500_000, 1_000_000, 1.8, 1200, 1000, 250.0),
        (1_000_000, 1_500_000, 0.42, 510, 430, 120.0),
        (1_500_000, 2_000_000, 0.18, 310, 270, 78.0),
        (2_000_000, 5_000_000, 0.25, 750, 660, 195.0),
        (5_000_000, 10_000_000, 0.065, 450, 400, 125.0),
        (10_000_000, None, 0.045, 850, 780, 260.0),
    ]

    brackets = []
    for floor, ceiling, returns_m, agi_b, taxable_b, tax_b in synthetic_data:
        brackets.append(
            TaxBracketData(
                year=data_year,
                agi_floor=floor,
                agi_ceiling=ceiling,
                num_returns=int(returns_m * 1e6),
                total_agi=agi_b,
                taxable_income=taxable_b,
                total_tax=tax_b,
            )
        )

    return brackets


def aggregate_brackets_into_groups(
    brackets: list[TaxBracketData],
    thresholds: list[tuple[str, float, float | None]],
    total_returns: int,
) -> list[IncomeGroup]:
    """Aggregate IRS brackets into income groups.

    Brackets that straddle a group boundary are pro-rated by dollar
    overlap (uniform-within-bracket approximation). The previous
    all-or-nothing rule (``overlap_fraction > 0.5 or bracket_floor >=
    floor``) dumped a straddling bracket wholesale into *every* group it
    touched — the SOI $100K-$200K bracket landed in both the middle and
    fourth quintiles, double-counting returns/AGI and producing per-group
    averages outside the group's own range (middle-quintile "avg AGI"
    above its $105K ceiling), which made %-of-income columns
    non-monotonic for broad tax changes.
    """
    groups = []

    for name, floor, ceiling in thresholds:
        group_returns = 0.0
        group_agi = 0.0
        group_taxable = 0.0
        group_tax = 0.0
        group_ceiling = ceiling if ceiling else float("inf")

        for bracket in brackets:
            bracket_floor = bracket.agi_floor
            bracket_ceiling = bracket.agi_ceiling if bracket.agi_ceiling else float("inf")
            overlap_start = max(bracket_floor, floor)
            overlap_end = min(bracket_ceiling, group_ceiling)
            if overlap_start >= overlap_end:
                continue

            if bracket_ceiling == float("inf"):
                # An open-ended bracket has no width to pro-rate; assign it
                # to the group containing its floor.
                fraction = 1.0 if floor <= bracket_floor < group_ceiling else 0.0
            else:
                bracket_width = bracket_ceiling - bracket_floor
                fraction = (
                    (overlap_end - overlap_start) / bracket_width
                    if bracket_width > 0
                    else 1.0
                )
            if fraction <= 0:
                continue

            group_returns += bracket.num_returns * fraction
            group_agi += bracket.total_agi * fraction
            group_taxable += bracket.taxable_income * fraction
            group_tax += bracket.total_tax * fraction

        num_returns = int(round(group_returns))
        groups.append(
            IncomeGroup(
                name=name,
                floor=floor,
                ceiling=ceiling,
                num_returns=num_returns,
                total_agi=group_agi,
                total_taxable_income=group_taxable,
                baseline_tax=group_tax,
                population_share=num_returns / total_returns if total_returns > 0 else 0,
            )
        )

    return groups


def aggregate_top_income_groups(
    brackets: list[TaxBracketData],
    total_returns: int,
) -> list[IncomeGroup]:
    """Create the top-income breakout groups used by the UI and tests."""
    groups = []

    for name, floor, ceiling in TOP_INCOME_BREAKOUT_THRESHOLDS:
        group_returns = 0
        group_agi = 0.0
        group_taxable = 0.0
        group_tax = 0.0

        for bracket in brackets:
            bracket_floor = bracket.agi_floor
            bracket_ceiling = bracket.agi_ceiling if bracket.agi_ceiling else float("inf")
            group_ceiling = ceiling if ceiling else float("inf")

            if bracket_floor >= floor and bracket_floor < group_ceiling:
                if ceiling is None or bracket_ceiling <= group_ceiling:
                    group_returns += bracket.num_returns
                    group_agi += bracket.total_agi
                    group_taxable += bracket.taxable_income
                    group_tax += bracket.total_tax

        groups.append(
            IncomeGroup(
                name=name,
                floor=floor,
                ceiling=ceiling,
                num_returns=group_returns,
                total_agi=group_agi,
                total_taxable_income=group_taxable,
                baseline_tax=group_tax,
                population_share=group_returns / total_returns if total_returns > 0 else 0,
            )
        )

    return groups


def _microdata_weights(microdata: pd.DataFrame) -> np.ndarray:
    """Return the record weights, or ones when the frame carries no ``weight``."""
    if "weight" in microdata.columns:
        return microdata["weight"].to_numpy(dtype=float)
    return np.ones(len(microdata), dtype=float)


#: Group counts for the equal-count groupings (see :func:`equal_count_thresholds`).
EQUAL_COUNT_GROUPS = {IncomeGroupType.QUINTILE: 5, IncomeGroupType.DECILE: 10}


def _equal_count_labels(group_type: IncomeGroupType) -> list[str]:
    return [name for name, _, _ in get_group_thresholds(group_type)]


def equal_count_thresholds_from_microdata(
    microdata: pd.DataFrame,
    group_type: IncomeGroupType,
) -> list[tuple[str, float, float | None]]:
    """Cut points that put an equal weighted count of units in each group.

    The fixed-dollar thresholds in :func:`get_group_thresholds` are named
    "quintiles" and "deciles" but are 2024 dollar boundaries, so on the CPS file
    the "Lowest Quintile" holds over a third of tax units and the "Top
    Quintile" about an eighth (6 Dec 2026 outside review, finding 2.2). This
    returns the boundaries at the weighted AGI quantiles of ``microdata``
    itself, ranked by the same AGI the groups are cut on. The bottom group
    starts at the lowest AGI on the file, so units with negative AGI are in it.

    Opt-in, through ``analyze_policy(equal_count=True)``.
    """
    n = EQUAL_COUNT_GROUPS[group_type]
    agi = microdata["agi"].to_numpy(dtype=float)
    weights = _microdata_weights(microdata)
    order = np.argsort(agi, kind="mergesort")
    sorted_agi = agi[order]
    cumulative = np.cumsum(weights[order])
    total = cumulative[-1] if len(cumulative) else 0.0
    cuts = [
        float(sorted_agi[min(int(np.searchsorted(cumulative, total * k / n, side="left")), len(sorted_agi) - 1)])
        for k in range(1, n)
    ]
    labels = _equal_count_labels(group_type)
    floors = [float(sorted_agi[0]) if len(sorted_agi) else 0.0, *cuts]
    ceilings: list[float | None] = [*cuts, None]
    return list(zip(labels, floors, ceilings, strict=True))


def equal_count_thresholds_from_brackets(
    brackets: list[TaxBracketData],
    group_type: IncomeGroupType,
) -> list[tuple[str, float, float | None]]:
    """As :func:`equal_count_thresholds_from_microdata`, on IRS bracket counts.

    Returns are spread uniformly within each bracket, the same rule
    :func:`aggregate_brackets_into_groups` pro-rates by, so each group gets an
    equal share of returns. A cut that falls in the open top bracket is put at
    its floor.
    """
    n = EQUAL_COUNT_GROUPS[group_type]
    ordered = sorted(brackets, key=lambda b: b.agi_floor)
    total = float(sum(b.num_returns for b in ordered))
    cuts: list[float] = []
    for k in range(1, n):
        target = total * k / n
        running = 0.0
        cut = float(ordered[-1].agi_floor) if ordered else 0.0
        for bracket in ordered:
            count = float(bracket.num_returns)
            if running + count >= target and count > 0:
                if bracket.agi_ceiling is None:
                    cut = float(bracket.agi_floor)
                else:
                    share = (target - running) / count
                    cut = float(bracket.agi_floor + share * (bracket.agi_ceiling - bracket.agi_floor))
                break
            running += count
        cuts.append(cut)
    labels = _equal_count_labels(group_type)
    floors = [float(ordered[0].agi_floor) if ordered else 0.0, *cuts]
    floors[0] = min(floors[0], 0.0)
    ceilings: list[float | None] = [*cuts, None]
    return list(zip(labels, floors, ceilings, strict=True))


def in_income_group(income: np.ndarray, floor: float, ceiling: float | None) -> np.ndarray:
    """Whose income is in a group.

    A range that starts at zero also holds the people who lost more than they earned, so
    that the groups add up to everybody.
    """
    below = income < (ceiling or np.inf)
    return below if floor == 0 else below & (income >= floor)


def create_groups_from_microdata(
    microdata: pd.DataFrame,
    group_type: IncomeGroupType,
    thresholds: list[tuple[str, float, float | None]] | None = None,
) -> list[IncomeGroup]:
    """Create income groups from microdata by aggregating by AGI.

    Every total is **weighted**. ``num_returns`` is the weighted return count,
    and ``total_agi`` / ``total_taxable_income`` / ``baseline_tax`` are
    ``sum(weight * column)`` in billions, so ``avg_agi`` and
    ``effective_tax_rate`` are population quantities. Until R7
    (``planning/lanes/R7_weighted_group_totals.md``) the count was weighted and
    the money was not, which put the top quintile's average AGI at about $132
    on the shipped CPS file instead of about $310,000. A frame with no
    ``weight`` column is treated as weight 1.
    """
    if thresholds is None:
        thresholds = get_group_thresholds(group_type)
    groups = []
    weights = _microdata_weights(microdata)
    total_weight = weights.sum()
    agi = microdata["agi"].to_numpy(dtype=float)

    def weighted_total(column: str, mask: np.ndarray) -> float:
        if column not in microdata.columns:
            return 0.0
        values = microdata[column].to_numpy(dtype=float)[mask]
        return float((values * weights[mask]).sum() / 1e9)

    for name, floor, ceiling in thresholds:
        in_group = in_income_group(agi, floor, ceiling)
        has_rows = bool(in_group.any())
        num_returns = int(weights[in_group].sum()) if has_rows else 0

        groups.append(
            IncomeGroup(
                name=name,
                floor=floor,
                ceiling=ceiling,
                num_returns=num_returns,
                total_agi=weighted_total("agi", in_group) if has_rows else 0.0,
                total_taxable_income=(
                    weighted_total("taxable_income", in_group) if has_rows else 0.0
                ),
                baseline_tax=weighted_total("final_tax", in_group) if has_rows else 0.0,
                population_share=num_returns / total_weight if total_weight > 0 else 0,
            )
        )

    return groups
