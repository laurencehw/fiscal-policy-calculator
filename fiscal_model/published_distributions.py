"""
"Who pays" splits that somebody else published, in their own groups and units.

Three kinds of proposal have a published table, and their pages show it instead
of a split of mine:

- extending the whole 2017 tax law: the Treasury's table of January 2025;
- the same without its $10,000 SALT cap: the Treasury's table plus the Joint
  Committee on Taxation's table for ending the cap, joined by counting down from
  the highest incomes;
- a change in the corporate tax rate: the Joint Committee's table of August 2021
  for a 28 percent rate.

Two more proposals reach only part of a tax break and have no published split of
their own. :func:`whole_tax_break_for` gives what the Congressional Budget Office
published for the whole break, which their pages quote in place of a table.

The rows are in ``data_files/distribution``, one file per document, with the
source at the top of each. The tables that test my own calculation are read here
too, and compared in :mod:`fiscal_model.validation.cbo_distributions`. See
``planning/lanes/REVIEW_distribution_sources.md``.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np

from .corporate import CorporateTaxPolicy
from .distribution_core import IncomeGroupType
from .distribution_grouping import get_group_thresholds
from .employer_health_limit import EmployerHealthLimitPolicy
from .law_of_2017 import SALT_CAP_LIFTED
from .policies import CapitalGainsPolicy
from .tcja import TCJA_PARTS, TCJAExtensionPolicy

DATA_DIR = Path(__file__).parent / "data_files" / "distribution"


@dataclass(frozen=True)
class Source:
    """The document a table or a figure comes from."""

    publisher: str
    title: str
    table: str
    date: str
    url: str


TREASURY_2025 = Source(
    publisher="U.S. Treasury, Office of Tax Analysis",
    title=(
        "The Cost and Distribution of Extending Expiring Provisions of the Tax Cuts and "
        "Jobs Act of 2017"
    ),
    table="Table 2, Scenario A",
    date="January 10, 2025",
    url=(
        "https://home.treasury.gov/system/files/131/"
        "The-Cost-and-Distribution-of-Extending-Expiring-Provisions-of-TCJA-01102025.pdf"
    ),
)
TREASURY_PAYROLL_2025 = Source(
    publisher="U.S. Treasury, Office of Tax Analysis",
    title="Distribution of Families, Cash Income, and Federal Taxes under 2025 Current Law",
    table="payroll taxes",
    date="June 12, 2024",
    url=(
        "https://home.treasury.gov/system/files/131/"
        "Distribution-of-Tax-Burden-Current-Law-2025.pdf"
    ),
)
PWBM_MAXIMUM_2019 = Source(
    publisher="Penn Wharton Budget Model",
    title="Policy Options: Raising the Social Security Taxable Maximum",
    table="Table 3",
    date="December 17, 2019",
    url=(
        "https://budgetmodel.wharton.upenn.edu/estimates/"
        "2019-11-18-increase-payroll-taxes/charts.html"
    ),
)
JCT_SALT_CAP_2019 = Source(
    publisher="Joint Committee on Taxation",
    title="Background on the Itemized Deduction for State and Local Taxes (JCX-35-19)",
    table="Table 4",
    date="June 24, 2019",
    url=(
        "https://www.jct.gov/getattachment/"
        "e1a1f68c-f946-4d17-bf02-156690094d9f/x-35-19-5206.pdf"
    ),
)
JCT_LAW_PARTS_2019 = Source(
    publisher="Joint Committee on Taxation",
    title="Distributional Effects of Public Law 115-97 (JCX-10-19)",
    table="Tables 3 and 4",
    date="March 25, 2019",
    url=(
        "https://www.jct.gov/CMSPages/GetFile.aspx?guid=b7441bb5-d3b6-40bb-be8e-46992abedfa8"
    ),
)
JCT_DEDUCTIONS_2026 = Source(
    publisher="Joint Committee on Taxation",
    title="Estimates of Federal Tax Expenditures for Fiscal Years 2026-2030 (JCX-56-26)",
    table="Tables 2 and 3",
    date="December 8, 2026",
    url=(
        "https://www.jct.gov/getattachment/"
        "ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf"
    ),
)
JCT_CORPORATE_2021 = Source(
    publisher="Joint Committee on Taxation",
    title="Revenue Estimates and Distributional Analyses",
    table="Table 4",
    date="August 3, 2021",
    url=(
        "https://www.finance.senate.gov/imo/media/doc/"
        "jct_analysis_on_corporate_tax_increase.pdf"
    ),
)
CBO_TAX_BREAKS_2019 = Source(
    publisher="Congressional Budget Office",
    title="The Distribution of Major Tax Expenditures in 2019",
    table="Table 2",
    date="October 2021",
    url="https://www.cbo.gov/system/files/2021-10/57413-TaxExpenditures.pdf",
)
TPC_RESCUE_PLAN_2021 = Source(
    publisher="Urban-Brookings Tax Policy Center",
    title=(
        "Major Individual Income Tax Provisions in H.R. 1319, The American Rescue Plan Act "
        "of 2021, As Passed by the Senate"
    ),
    table="Table T21-0039",
    date="March 8, 2021",
    url=(
        "https://taxpolicycenter.org/model-estimates/american-rescue-plan-act-2021-"
        "senate-version-february-2021/t21-0039-major-individual"
    ),
)


@dataclass(frozen=True)
class PublishedGroup:
    """One income group of a published table. A positive change means it pays more.

    ``average_change`` is the source's own average where it prints one. The last
    three are ``None`` where the source says nothing about them. The tax rates
    are shares, 0.295 and not 29.5.
    """

    name: str
    floor: float
    ceiling: float | None
    units: float
    tax_change_billions: float
    average_change: float
    pct_of_after_tax_income: float | None = None
    tax_rate_before: float | None = None
    tax_rate_after: float | None = None


@dataclass(frozen=True)
class PublishedSplit:
    """A published table: only the groupings its source prints or that add up from them.

    ``year`` is the year the table describes and ``income_year`` the year its
    income cutoffs are stated in. ``total_billions`` is the printed total, which
    can include people the source leaves out of its groups.
    """

    sources: tuple[Source, ...]
    year: int
    income_year: int
    unit: str  # "family" or "tax_unit"
    total_billions: float
    groupings: Mapping[IncomeGroupType, tuple[PublishedGroup, ...]]
    #: How to read the groups, for each grouping.
    readings: Mapping[IncomeGroupType, str]
    #: Where the split comes from and what was done to it. The first is the method.
    notes: tuple[str, ...]


@dataclass(frozen=True)
class WholeTaxBreak:
    """What is published about a whole tax break, for a proposal reaching part of it."""

    source: Source
    note: str


def read_table(filename: str) -> list[dict[str, str]]:
    """The rows of one data file, without the lines that say where it comes from."""
    with (DATA_DIR / filename).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


def number(text: str) -> float:
    """A printed figure. A blank is an amount the source calls too small to print."""
    return float(text) if text else 0.0


def change_by_count_from_top(
    units: Sequence[float] | np.ndarray,
    changes: Sequence[float] | np.ndarray,
    counts: Sequence[float],
) -> np.ndarray:
    """Split a tax change over groups of a given size, counting down from the top.

    ``units`` and ``changes`` run from the highest income to the lowest, and
    ``counts`` holds the group sizes in the same order. Whatever is left after
    the last count is one more group. A unit or a class that straddles two groups
    is divided between them in proportion.
    """
    cumulative_units = np.concatenate([[0.0], np.cumsum(units)])
    cumulative_change = np.concatenate([[0.0], np.cumsum(changes)])
    edges = np.concatenate([[0.0], np.cumsum(counts)])
    reached = np.interp(edges, cumulative_units, cumulative_change)
    return np.append(np.diff(reached), cumulative_change[-1] - reached[-1])


# ---------------------------------------------------------------------------
# Three of the Joint Committee's tables, class by class
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IncomeClass:
    """An income range, every tax unit in it, and the change in what they pay."""

    floor: float
    ceiling: float | None
    units: float
    tax_change_billions: float


def jct_law_part(part: str) -> tuple[IncomeClass, ...]:
    """What undoing one part of the 2017 law costs each class, from JCX-10-19.

    ``part`` is ``"rates"`` or ``"child_credit"``.
    """
    *rows, _ = read_table("jct_2019_tax_law_parts.csv")
    return tuple(
        IncomeClass(
            floor=number(row["income_floor"]),
            ceiling=float(row["income_ceiling"]) if row["income_ceiling"] else None,
            units=number(row["units_thousands"]) * 1e3,
            tax_change_billions=number(row[f"{part}_change_millions"]) / 1e3,
        )
        for row in rows
    )


def jct_salt_cap_repeal() -> tuple[IncomeClass, ...]:
    """What ending the $10,000 SALT cap saves each class, from JCX-35-19.

    That table counts only the returns that gain. The count of every unit in a
    class comes from JCX-10-19, whose classes fit inside these.
    """
    *rows, _ = read_table("jct_2019_salt_cap_repeal.csv")
    counted = jct_law_part("rates")
    classes = []
    for row in rows:
        floor = number(row["income_floor"])
        ceiling = float(row["income_ceiling"]) if row["income_ceiling"] else None
        inside = [c.units for c in counted if floor <= c.floor < (ceiling or math.inf)]
        classes.append(
            IncomeClass(floor, ceiling, sum(inside), number(row["tax_change_billions"]))
        )
    return tuple(classes)


def jct_itemized_deduction(deduction: str) -> tuple[IncomeClass, ...]:
    """What ending one deduction costs each class in 2026, from JCX-56-26.

    ``deduction`` is ``"state_local_taxes"``, ``"mortgage_interest"`` or ``"charitable"``, which
    also has the gifts that people deduct beside the standard deduction.
    """
    *rows, _ = read_table("jct_2026_itemized_deductions.csv")
    return tuple(
        IncomeClass(
            floor=number(row["income_floor"]),
            ceiling=float(row["income_ceiling"]) if row["income_ceiling"] else None,
            units=number(row["units_thousands"]) * 1e3,
            tax_change_billions=number(row[f"{deduction}_millions"]) / 1e3,
        )
        for row in rows
    )


# ---------------------------------------------------------------------------
# Extending the 2017 tax law
# ---------------------------------------------------------------------------


def _salt_cap_split(slices_from_top: Sequence[float]) -> np.ndarray:
    """Who gains from ending the $10,000 SALT cap, as shares of the whole gain.

    ``slices_from_top`` are shares of all tax units, starting from the highest
    incomes, and the last group returned is everyone below them.
    """
    from_top = jct_salt_cap_repeal()[::-1]
    units = [income_class.units for income_class in from_top]
    split = change_by_count_from_top(
        units,
        [income_class.tax_change_billions for income_class in from_top],
        [part * sum(units) for part in slices_from_top],
    )
    return split / split.sum()


@cache
def _extension_split(cap_to_extension: float = 0.0) -> PublishedSplit:
    """Treasury's table for extending the 2017 law, and the cost of dropping its SALT cap.

    ``cap_to_extension`` is what dropping the cap costs for each dollar the rest
    of the extension costs. A group's average, percentage and tax rate move in
    proportion to its tax change.
    """
    rows = read_table("treasury_2025_extension.csv")
    # The first ten rows are the tenths. The rest divide the highest one further.
    tenths, total = rows[:10], number(rows[-1]["tax_change_billions"])

    def column(name: str) -> np.ndarray:
        return np.array([number(row[name]) for row in tenths])

    cap_total = total * cap_to_extension
    cap_change = cap_total * _salt_cap_split([0.1] * 9)[::-1]
    grown = 1.0 + cap_change / column("tax_change_billions")
    floors = column("starts_at")
    families = column("families_millions") * 1e6
    income = column("cash_income_pct")
    before = column("tax_rate_before_pct") / 100
    after = before + (column("tax_rate_after_pct") / 100 - before) * grown

    def groups(kind: IncomeGroupType, width: int) -> tuple[PublishedGroup, ...]:
        """Groups of ``width`` neighboring tenths."""

        def added(values: np.ndarray) -> np.ndarray:
            return values.reshape(-1, width).sum(axis=1)

        def averaged(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
            return added(values * weights) / added(weights)

        starts = [float(floor) for floor in floors[::width]]
        columns = zip(
            get_group_thresholds(kind),
            starts,
            [*starts[1:], None],
            added(families),
            added(column("tax_change_billions") + cap_change),
            averaged(column("average_change") * grown, families),
            averaged(-column("after_tax_income_change_pct") * grown, income * (1 - before)),
            averaged(before, income),
            averaged(after, income),
            strict=True,
        )
        return tuple(
            PublishedGroup(name, start, end, *(float(value) for value in values))
            for (name, _, _), start, end, *values in columns
        )

    def reading(size: str, start: float) -> str:
        return (
            f"Each group holds a {size} of families, including those that do not file a return, "
            "ranked by cash income adjusted for family size. For a family of two, the highest "
            f"{size} starts at ${start:,.0f} in 2025. Families with negative income are in the "
            "total and in no group. Tax rates cover all federal taxes, as a share of cash income."
        )

    one_percent = sum(
        number(row["tax_change_billions"]) for row in rows if row["percentiles"].startswith("99")
    )
    one_percent += cap_total * float(_salt_cap_split([0.01])[0])
    top = f"{one_percent / (total + cap_total):.0%} of the tax cut"
    if cap_to_extension:
        notes = (
            "This split joins two published tables; I did not calculate either. The U.S. Treasury's, "
            "from January 2025, is for extending the law with its $10,000 SALT cap. The Joint "
            "Committee on Taxation's, from June 2019, is for ending that cap. I match them by "
            "counting down from the highest incomes, and scale every group by the same factor so "
            "the table adds up to the score.",
            "The Treasury adjusts income for family size and the Joint Committee does not, so the "
            f"match is approximate. It gives the 1% of families with the highest incomes {top}.",
        )
    else:
        notes = (
            "The U.S. Treasury published this split in January 2025; I did not calculate it. Its "
            f"table is for 2025 and adds up to ${-total:,.1f}B. I scale every group by the same "
            "factor so the table adds up to the score.",
            f"The Treasury's figures give the 1% of families with the highest incomes {top}.",
        )
    return PublishedSplit(
        sources=(
            (TREASURY_2025, JCT_SALT_CAP_2019, JCT_LAW_PARTS_2019)
            if cap_to_extension
            else (TREASURY_2025,)
        ),
        year=2025,
        income_year=2025,
        unit="family",
        total_billions=total + cap_total,
        groupings={
            IncomeGroupType.QUINTILE: groups(IncomeGroupType.QUINTILE, 2),
            IncomeGroupType.DECILE: groups(IncomeGroupType.DECILE, 1),
        },
        readings={
            IncomeGroupType.QUINTILE: reading("fifth", float(floors[8])),
            IncomeGroupType.DECILE: reading("tenth", float(floors[9])),
        },
        notes=notes,
    )


# ---------------------------------------------------------------------------
# A corporate tax rate
# ---------------------------------------------------------------------------

#: The rate change the Joint Committee's table is for, 21 to 28 percent.
_JCT_RATE_CHANGE = 0.07


@cache
def _corporate_split(rate_change: float) -> PublishedSplit:
    """The Joint Committee's 2031 table for a 28 percent rate, its sign flipped for a cut."""
    *rows, printed = read_table("jct_2021_corporate_rate.csv")
    sign = 1.0 if rate_change > 0 else -1.0

    def group(name: str, row: dict[str, str]) -> PublishedGroup:
        returns = number(row["returns_2031_thousands"]) * 1e3
        change = sign * number(row["tax_change_2031_millions"]) / 1e3
        return PublishedGroup(
            name=name,
            floor=number(row["income_floor"]),
            ceiling=float(row["income_ceiling"]) if row["income_ceiling"] else None,
            units=returns,
            tax_change_billions=change,
            average_change=change * 1e9 / returns,
        )

    names = [name for name, _, _ in get_group_thresholds(IncomeGroupType.JCT_DOLLAR)]
    total = number(printed["tax_change_2031_millions"]) / 1e3

    def highest_share(year: int) -> str:
        column = f"tax_change_{year}_millions"
        return f"{number(rows[-1][column]) / number(printed[column]):.0%}"

    notes = [
        "The Joint Committee on Taxation published this split in August 2021 for a 28% rate; "
        "I did not calculate it. I use its shares for 2031, when part of the tax falls on workers. "
        f"Its own total for that year, ${total:,.1f}B, was projected in 2021, so I scale every group "
        "by the same factor to make the table add up to the score.",
        "For 2022 the Joint Committee puts the whole tax on owners of capital, because pay has not "
        f"had time to change. Returns above $1 million then bear {highest_share(2022)} of it, "
        f"against {highest_share(2031)} in 2031.",
    ]
    if rate_change < 0:
        notes.append("The Joint Committee has no table for a rate cut, so I use the same shares.")
    elif not math.isclose(rate_change, _JCT_RATE_CHANGE, abs_tol=1e-6):
        notes.append("The Joint Committee has no table for this rate, so I use the same shares.")
    return PublishedSplit(
        sources=(JCT_CORPORATE_2021,),
        year=2031,
        income_year=2021,
        unit="tax_unit",
        total_billions=sign * total,
        groupings={
            IncomeGroupType.JCT_DOLLAR: tuple(
                group(name, row) for name, row in zip(names, rows, strict=True)
            )
        },
        readings={
            IncomeGroupType.JCT_DOLLAR: (
                "The groups are ranges of income at 2021 levels. Income here is adjusted gross "
                "income plus items such as tax-exempt interest, employer-paid health insurance and "
                "untaxed Social Security. The Joint Committee counts only returns whose tax changes, "
                f"so each average is per return that pays {'more' if rate_change > 0 else 'less'}."
            )
        },
        notes=tuple(notes),
    )


# ---------------------------------------------------------------------------
# Which proposal has what
# ---------------------------------------------------------------------------


def published_split_for(policy: Any, year: int) -> PublishedSplit | None:
    """The published table for ``policy``, or ``None`` when it has none.

    ``year`` is the year the page shows. It matters only for the 2017 law without its
    SALT cap, where dropping the cap costs a different share of the whole in each year.
    Both published tables are about the taxes on one year's incomes, so the two are
    weighed by what they cost for that year, and not by the money that arrives in it.
    """
    if isinstance(policy, TCJAExtensionPolicy) and policy.extended_parts() == TCJA_PARTS:
        if not policy.lifts_salt_cap:
            return _extension_split()
        parts = policy.costs_of_a_tax_year(year)
        cap = parts.pop(SALT_CAP_LIFTED)
        rest = sum(parts.values())
        return _extension_split(cap / rest) if rest > 0 else None
    if isinstance(policy, CorporateTaxPolicy) and policy.rate_change:
        return _corporate_split(float(policy.rate_change))
    return None


def whole_tax_break_for(policy: Any) -> WholeTaxBreak | None:
    """CBO's split of the whole tax break, for a proposal that reaches only part of it."""
    shares = {row["tax_break"]: row for row in read_table("cbo_2019_tax_breaks.csv")}

    def percent(tax_break: str, group: str) -> str:
        return f"{number(shares[tax_break][group]):.0f}%"

    if isinstance(policy, EmployerHealthLimitPolicy):
        break_ = "employer_health_income_tax"
        note = (
            "I found no published split for this limit, so there is no table here. For the whole tax "
            "break, the Congressional Budget Office found that the highest-income fifth of households "
            f"got {percent(break_, 'highest')} of the income tax savings in 2019 and the lowest fifth "
            f"got {percent(break_, 'lowest')}. This limit reaches only plans that cost more than the "
            "median, so its own split would be different."
        )
    elif (
        isinstance(policy, CapitalGainsPolicy)
        and policy.eliminate_step_up
        and policy.leaves_rates_alone
    ):
        break_ = "gains_at_death"
        note = (
            "I found no published split for this tax on gains at death, so there is no table here. For "
            "the tax break it would end, the Congressional Budget Office found that the highest-income "
            f"fifth of households got {percent(break_, 'highest')} of the savings in 2019 and the top 1% "
            f"got {percent(break_, 'top_1')}. The score here leaves out what goes to a spouse or a "
            "charity, so the proposal's own split could be different."
        )
    else:
        return None
    return WholeTaxBreak(source=CBO_TAX_BREAKS_2019, note=note)


__all__ = [
    "CBO_TAX_BREAKS_2019",
    "JCT_CORPORATE_2021",
    "JCT_DEDUCTIONS_2026",
    "JCT_LAW_PARTS_2019",
    "JCT_SALT_CAP_2019",
    "PWBM_MAXIMUM_2019",
    "TPC_RESCUE_PLAN_2021",
    "TREASURY_2025",
    "TREASURY_PAYROLL_2025",
    "IncomeClass",
    "PublishedGroup",
    "PublishedSplit",
    "Source",
    "WholeTaxBreak",
    "change_by_count_from_top",
    "jct_itemized_deduction",
    "jct_law_part",
    "jct_salt_cap_repeal",
    "number",
    "published_split_for",
    "read_table",
    "whole_tax_break_for",
]
