"""
The IRS's classes of income, carried to the year that a score needs.

A surtax falls on all income above a threshold (:mod:`fiscal_model.surtax`), a change of the
rates on capital gains on the gains there, and what a deduction is worth depends on the incomes of
who takes it (:mod:`fiscal_model.salt_itemizers`). The IRS says how many returns and how much income
there were in each class of income in 2023, and a score needs that for each of its own years. This
module carries the classes there. The household file behind "Who pays" uses its amounts and shares
too (:mod:`fiscal_model.microsim.families_by_year`).

**The incomes of a year are CBO's own** (:func:`growth_to`): its number of returns, its total
income, its amount of each of seven kinds of income (:data:`KINDS`) and its shares of the highest
incomes (:data:`TOP_GROUPS`). A class keeps its place among all returns. Its income on a return grows
with its own mix of kinds, which the IRS's tables have. One factor for each group of returns
then moves the groups toward CBO's shares (:func:`growth_by_class`).

**CBO and the IRS define a few amounts a little differently.** Their ratio in the last year that CBO
has as counted (:data:`LINED_UP_ON`) holds in every year. A later year in CBO's file is a
projection, 2023 too, so growth is never counted from there.

**Gains and dividends at the preferential rates** (:func:`gains_in`) are what the rates on gains
apply to. A class's amount follows the same steps, and all classes together have what CBO's line for
exactly this amount says. A surtax and a change of the rates on gains use the same.

**Taxable income** is what is left after deductions. They grow per return by one factor in every
class, the one that leaves CBO's amount of taxable income.

What stays as in the year of the tables: how a class divides by filing status, at which rates
its gains are taxed, and how incomes are spread inside it (:mod:`fiscal_model.data.class_density`).
Everybody in a class moves alike, which is a simplification: people who live on gains can cross a
threshold that this leaves them under.

Plans, sources and checks: ``planning/lanes/REVIEW_incomes_of_each_year.md`` and, for the gains,
``REVIEW_gains_on_cbo_path.md``.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Callable, Mapping
from dataclasses import replace
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np

from . import cbo_income_detail, cbo_tax_parameters, projections_by_date

if TYPE_CHECKING:
    from .data.irs_soi import IRSSOIData, TaxBracketData

DATA_FILE = Path(__file__).parent / "data_files" / "irs_soi" / "income_by_kind.csv"

#: The kinds of income in the IRS's table, and CBO's line for each.
KINDS = {
    "wages": "rev_iit_wages",
    "business": "rev_iit_business_income",
    "interest": "rev_iit_interest_dividends",
    "qualified_dividends": "rev_iit_qualified_dividends",
    "capital_gains": "rev_iit_capital_gain_loss",
    "pensions": "rev_iit_pensions",
    "social_security": "rev_iit_ss_benefits",
}
_BUSINESS, _DIVIDENDS, _GAINS = (
    list(KINDS).index(name) for name in ("business", "qualified_dividends", "capital_gains")
)

#: CBO's line for the gains and dividends that are taxed at the preferential rates. The projection
#: of June 2024 does not have it.
AT_PREFERENTIAL_RATES = "rev_iit_taxable_capgains_divs"

#: CBO's lines for all income and for what is left of it after deductions.
_ALL_INCOME, _TAXABLE = "rev_iit_agi", "rev_iit_taxable_income"

#: The highest incomes whose share CBO projects, in percent of all returns. Between them and below
#: the last one lie the six groups of :func:`groups_in`.
TOP_GROUPS = (1, 5, 10, 25, 50)

#: The projection and the year in which CBO's lines are set beside the IRS's totals. It is the last
#: year that the file has as counted: CBO calls its first column the most recent actual year.
LINED_UP_ON = ("cbo_feb_2026", 2022)

#: The search for the factors of kinds and groups ends long before this many rounds.
_MOST_ROUNDS = 500

#: The gains and dividends of a class, by statutory rate and net investment income tax rate.
GainsByRate = Mapping[tuple[float, float], float]


class Growth(NamedTuple):
    """The incomes of a year over those of the tables: ratios of national totals, and shares."""

    returns: float = 1.0
    income: float = 1.0
    taxable_income: float = 1.0
    #: In the order of :data:`KINDS`.
    kinds: tuple[float, ...] = (1.0,) * len(KINDS)
    #: All gains and dividends at the preferential rates, or 0 where the projection has no line for
    #: them. The two kinds then give their total.
    preferential: float = 0.0
    #: The share of all income that each group of returns has, the top 1% first. Without them a
    #: class grows with its own mix of kinds alone.
    groups: tuple[float, ...] = ()

    @property
    def income_per_return(self) -> float:
        return self.income / self.returns


class Law(NamedTuple):
    """The tax brackets of one year in one of CBO's projections."""

    edition: str
    year: int
    #: An older projection's amounts in dollars, over the ones that are read.
    factor: float = 1.0


class TaxYear(NamedTuple):
    """One tax year as a score sees it: the tables it starts from, its incomes and its law."""

    tables: int
    growth: Growth
    law: Law


class GrowthByClass(NamedTuple):
    """What a return of each class has in a year, over what it had in the year of the tables."""

    #: How many more returns there are, in every class.
    returns: float
    #: All income, business income, and the gains and dividends at the preferential rates.
    income: tuple[float, ...]
    business: tuple[float, ...]
    gains: tuple[float, ...]
    #: Net gains alone, the part that sellers can time.
    long_term: tuple[float, ...]


class GainsInYear(NamedTuple):
    """How far the gains of a year are from those of the tables, class by class."""

    #: The lower and upper income of each class, in dollars of the tables' year.
    limits: tuple[tuple[float, float], ...]
    #: For the gains and dividends of each class at the preferential rates.
    by_class: tuple[float, ...]
    #: For the long-term gains of each class, the part that sellers can time.
    long_term: tuple[float, ...]

    def growth(self, lower: float, upper: float) -> float:
        """The growth of the class that a row of an IRS table with these limits belongs to."""
        return self.by_class[_place(self.limits, lower, upper)]

    def growth_of_long_term(self, lower: float, upper: float) -> float:
        """The same for the long-term gains alone."""
        return self.long_term[_place(self.limits, lower, upper)]


class IncomeClasses(NamedTuple):
    """The classes of income in one year. Amounts are in billions of dollars."""

    #: The classes of each filing status, lowest first. Their limits are in dollars of the year.
    by_status: Mapping[str, tuple[TaxBracketData, ...]]
    #: Each class's gains and dividends that are taxed at the preferential rates.
    gains: tuple[GainsByRate, ...]
    #: Each class's net long-term gain.
    long_term_gains: tuple[float, ...]

    @property
    def all_gains(self) -> float:
        return sum(sum(of_class.values()) for of_class in self.gains)


@lru_cache(maxsize=8)
def _in_the_tables(tables: int) -> Mapping[str, float]:
    """The IRS's totals of a tax year, under the names of CBO's lines and in CBO's units."""
    from .data.irs_soi import IRSSOIData

    cells = IRSSOIData().get_bracket_distribution(tables)
    kinds = zip(*income_by_kind(tables), strict=True)
    return {
        cbo_income_detail.RETURNS: sum(cell.num_returns for cell in cells) / 1e6,
        _ALL_INCOME: sum(cell.total_agi for cell in cells),
        _TAXABLE: sum(cell.taxable_income for cell in cells),
        AT_PREFERENTIAL_RATES: sum(sum(rates.values()) for rates, _ in _counted_gains(tables)),
        **{line: sum(kind) for line, kind in zip(KINDS.values(), kinds, strict=True)},
    }


@lru_cache(maxsize=32)
def _as_the_irs_defines(line: str) -> float:
    """The IRS's amount over CBO's in the last year that CBO has as counted."""
    projection, year = LINED_UP_ON
    return _in_the_tables(year)[line] / cbo_income_detail.series(projection, line)[year]


def _gains_of_an_older_projection(older: str, year: int) -> float:
    """Its net capital gains of a year, as the IRS defines them.

    They come from another copy of CBO's figures, which differs a little from CBO's own line. The
    ratio is therefore the one of that copy, in the same counted year.
    """
    projection, counted = LINED_UP_ON
    in_the_copy = projections_by_date.gains_of(projection, counted)
    by_the_irs = _in_the_tables(counted)[KINDS["capital_gains"]]
    return projections_by_date.gains_of(older, year) * by_the_irs / in_the_copy


def _income_of_the_highest(cell: TaxBracketData, returns: float) -> float:
    """The part of a class's income that its highest ``returns`` have, both as shares of it."""
    from .data.irs_soi import IRSSOIData

    low, high = max(cell.agi_floor, 1.0), cell.agi_ceiling or 1e12
    for _ in range(60):
        line = math.sqrt(low * high)
        if IRSSOIData._shares_above_threshold(cell, line)[0] > returns:
            low = line
        else:
            high = line
    return IRSSOIData._shares_above_threshold(cell, low)[1]


@lru_cache(maxsize=8)
def _parts_in_groups(tables: int) -> tuple[tuple[float, ...], ...]:
    """The part of each class's income that lies in each group of returns, the top 1% first."""
    from .data.irs_soi import IRSSOIData

    cells = IRSSOIData().get_bracket_distribution(tables)
    all_returns = sum(cell.num_returns for cell in cells)
    lines = [[0.0] * len(cells)]
    for percent in TOP_GROUPS:
        left = percent / 100 * all_returns
        above = [0.0] * len(cells)
        for index in reversed(range(len(cells))):
            of_class = cells[index].num_returns
            if of_class > left:
                above[index] = _income_of_the_highest(cells[index], left / of_class)
                break
            above[index] = 1.0
            left -= of_class
        lines.append(above)
    lines.append([1.0] * len(cells))
    return tuple(
        zip(
            *(
                [below - above for above, below in zip(higher, lower, strict=True)]
                for higher, lower in pairwise(lines)
            ),
            strict=True,
        )
    )


@lru_cache(maxsize=8)
def groups_in_the_tables(tables: int) -> tuple[float, ...]:
    """The share of all income that each group of returns has in the IRS's tables."""
    from .data.irs_soi import IRSSOIData

    cells = IRSSOIData().get_bracket_distribution(tables)
    of_groups = [
        sum(cell.total_agi * part for cell, part in zip(cells, parts, strict=True))
        for parts in zip(*_parts_in_groups(tables), strict=True)
    ]
    return tuple(of_group / sum(of_groups) for of_group in of_groups)


def _cbos_groups(edition: str, year: int) -> tuple[float, ...]:
    """The same in one of CBO's projections, which has the shares of all returns from the top."""
    lines = [cbo_income_detail.series(edition, f"rev_iit_agi_share_top{top}_pct") for top in TOP_GROUPS]
    if not all(year in line for line in lines):
        return ()
    from_the_top = [0.0, *(line[year] / 100 for line in lines), 1.0]
    return tuple(lower - higher for higher, lower in pairwise(from_the_top))


def groups_in(edition: str, year: int, *, projected: bool = False) -> tuple[float, ...]:
    """CBO's share of all income for each group of returns in a year, as the IRS's tables count it.

    A year outside the projection takes its nearest one. With ``projected`` that is the nearest
    year after the counted one. The projection has no shares at all if the result is empty.
    """
    on_file = cbo_income_detail.series(edition, _ALL_INCOME)
    if not on_file:
        return ()
    first = min(on_file) + (1 if projected else 0)
    of_cbo = _cbos_groups(edition, min(max(int(year), first), max(on_file)))
    counted = zip(groups_in_the_tables(LINED_UP_ON[1]), _cbos_groups(*LINED_UP_ON), strict=True)
    of_irs = [
        share * by_irs / by_cbo for share, (by_irs, by_cbo) in zip(of_cbo, counted, strict=False)
    ]
    return tuple(share / sum(of_irs) for share in of_irs)


def _growth(
    amount: Callable[[int, str], float], edition: str, tables: int, year: int, older: str = ""
) -> Growth | None:
    then = projections_by_date.income_factor(older, year) if older else 1.0
    before = _in_the_tables(tables)

    def growth(line: str) -> float:
        return amount(year, line) * _as_the_irs_defines(line) / before[line]

    kinds = [then * growth(line) for line in KINDS.values()]
    if projections_by_date.has_gains(older):
        own = _gains_of_an_older_projection(older, year)
        kinds[_GAINS] = own / before[KINDS["capital_gains"]]
    found = Growth(
        returns=growth(cbo_income_detail.RETURNS),
        income=then * growth(_ALL_INCOME),
        taxable_income=then * growth(_TAXABLE),
        kinds=tuple(kinds),
        preferential=0.0 if older else growth(AT_PREFERENTIAL_RATES),
        groups=groups_in(edition, year, projected=bool(older)),
    )
    return found if min(*found[:3], *found.kinds) > 0.0 else None


def growth_to(baseline: Any, tables: int, year: int) -> Growth | None:
    """The incomes of ``year`` in the projection of ``baseline``, over those of the tables.

    ``None`` for a baseline without CBO's lines. An older projection has its own gains, where they
    are on file. Every other kind moves by the one factor that moves all its incomes, because its
    own lines are not, and so are no shares: it takes those of the projection on file, from the
    first year that this one did not have as counted.
    """
    amount = getattr(baseline, "income_base_index", None)
    edition = getattr(baseline, "baseline_vintage_key", "")
    if amount is None or not edition:
        return None
    return _growth(amount, edition, tables, year, getattr(baseline, "incomes_vintage", ""))


@lru_cache(maxsize=256)
def growth_on(edition: str, tables: int, year: int) -> Growth:
    """The same on one of CBO's projections, for a question that is asked outside a run."""
    if year in cbo_income_detail.series(edition, _ALL_INCOME):

        def on_file(year: int, line: str) -> float:
            return cbo_income_detail.series(edition, line).get(year, 0.0)

        found = _growth(on_file, edition, tables, year)
    else:
        from .baseline import BaselineVintage, CBOBaseline

        found = growth_to(CBOBaseline(vintage=BaselineVintage(edition)).generate(), tables, year)
    if found is None:
        raise ValueError(f"the projection {edition!r} has no incomes of {year} on file")
    return found


def at_one_rate(growth: float) -> Growth:
    """The same growth for every kind of income, all of it on the returns there were."""
    return Growth(1.0, growth, growth, (growth,) * len(KINDS))


def law_in(edition: str, year: int, older: str = "") -> Law:
    """The law of ``year`` in one projection, or of the nearest year on file.

    ``older`` names an older projection whose prices the law's amounts follow.
    """
    on_file = cbo_tax_parameters.years_available(edition)
    read = min(max(int(year), on_file[0]), on_file[-1]) if on_file else int(year)
    return Law(edition, read, projections_by_date.law_factor(older, int(year), read) if older else 1.0)


@lru_cache(maxsize=1)
def _table() -> dict[int, list[tuple[float, ...]]]:
    table: dict[int, list[tuple[float, ...]]] = {}
    with DATA_FILE.open(encoding="utf-8") as lines:
        for row in csv.DictReader(line for line in lines if not line.startswith("#")):
            of_class = tuple(float(row[kind]) / 1e6 for kind in KINDS)
            table.setdefault(int(row["tax_year"]), []).append(of_class)
    return table


def income_by_kind(tables: int) -> tuple[tuple[float, ...], ...]:
    """The income of each kind in each class, lowest class first, in billions of dollars."""
    if tables not in _table():
        raise ValueError(
            f"{DATA_FILE.name} has no tax year {tables}: add it to scripts/build_income_by_kind.py"
        )
    return tuple(_table()[tables])


def _place(limits: tuple[tuple[float, float], ...], lower: float, upper: float) -> int:
    """The class that a row of an IRS table on gains belongs to.

    From $20,000 up the tables have the same classes. Below that the table by rate
    has narrower ones, and each goes to the class that contains its midpoint.
    """
    middle = lower if upper == float("inf") else (lower + upper) / 2
    for index, (floor, ceiling) in enumerate(limits):
        if floor <= middle < ceiling:
            return index
    return 0


@lru_cache(maxsize=8)
def _limits(tables: int) -> tuple[tuple[float, float], ...]:
    """The lower and upper income of each class in the tables on income."""
    from .data.irs_soi import IRSSOIData

    of_one_status = next(iter(_as_counted(IRSSOIData(), tables).values()))
    return tuple(
        (cell.agi_floor, float("inf") if cell.agi_ceiling is None else cell.agi_ceiling)
        for cell in of_one_status
    )


def place_of_class(tables: int, floor: float) -> int:
    """Which class of the tables on income starts at ``floor`` dollars."""
    return [lower for lower, _ in _limits(tables)].index(floor)


@lru_cache(maxsize=8)
def _counted_gains(tables: int) -> tuple[tuple[GainsByRate, float], ...]:
    """The IRS tables on gains, put into the classes of the table on income.

    For each class, the gains at each preferential rate and the net long-term gain.
    """
    from .data.capital_gains import shipped_gains

    limits = _limits(tables)
    source = shipped_gains()
    resolved = source._resolve_year(tables)
    by_rate: list[dict[tuple[float, float], float]] = [{} for _ in limits]
    long_term = [0.0 for _ in limits]

    rates = source._brackets[source._brackets["tax_year"] == resolved]
    for _, row in rates.iterrows():
        statutory = float(row["statutory_rate"])
        if statutory not in source.RATE_CHANGE_BRACKETS:
            continue
        cell = by_rate[_place(limits, float(row["agi_lower"]), float(row["agi_upper"]))]
        key = (statutory, float(row["niit_rate"]))
        cell[key] = cell.get(key, 0.0) + float(row["income_taxed_at_rate_thousands"]) / 1e6

    holding = source._holding[source._holding["tax_year"] == resolved]
    for _, row in holding.iterrows():
        index = _place(limits, float(row["agi_lower"]), float(row["agi_upper"]))
        long_term[index] += float(row["net_long_term_gain_thousands"]) / 1e6

    return tuple(zip(by_rate, long_term, strict=True))


def _as_counted(soi: IRSSOIData, tables: int) -> dict[str, list[TaxBracketData]]:
    """The income classes of the tables, divided between couples and other filers.

    The repository holds the IRS table by filing status for some years only. For any
    other year the newest one says how each class divides, and that year's own table
    says how many returns and how much income the class has.
    """
    years = soi.get_filing_status_years_available()
    if tables in years:
        return soi.get_bracket_distribution_by_status(tables)
    newest = max(years)
    own = soi.get_bracket_distribution(tables)
    known = soi.get_bracket_distribution(newest)

    def scaled(amount: float, now: float, then: float) -> float:
        return amount * now / then if then else 0.0

    return {
        status: [
            replace(
                cell,
                year=tables,
                num_returns=scaled(cell.num_returns, now.num_returns, then.num_returns),
                total_agi=scaled(cell.total_agi, now.total_agi, then.total_agi),
                taxable_income=scaled(cell.taxable_income, now.taxable_income, then.taxable_income),
                total_tax=scaled(cell.total_tax, now.total_tax, then.total_tax),
            )
            for cell, now, then in zip(cells, own, known, strict=True)
        ]
        for status, cells in soi.get_bracket_distribution_by_status(newest).items()
    }


def _own_growth(
    before: np.ndarray, after: np.ndarray, otherwise: np.ndarray, counts: np.ndarray | bool = True
) -> np.ndarray:
    """How the income of each class grows, given its kinds before and after.

    A class where they add up to a loss, or that does not count, takes ``otherwise``.
    """
    was, now = before.sum(axis=1), after.sum(axis=1)
    counted = counts & (was > 0.0) & (now > 0.0)
    return np.asarray(np.where(counted, now / np.where(counted, was, 1.0), otherwise))


@lru_cache(maxsize=256)
def growth_by_class(tables: int, growth: Growth) -> GrowthByClass:
    """What a return of each class of income has in a year, over the year of the tables.

    The income of a class grows with its own mix of kinds, times a factor for the groups of returns
    that it lies in, times one factor for all classes. The factors of the groups bring them to
    their shares. A class that lies in two groups takes the average of both factors, weighted with
    its income, so the shares are met within a few tenths of a point. Every kind and all income
    have the national amounts of ``growth``.
    """
    from .data.irs_soi import IRSSOIData

    if growth == Growth():
        # Exact on every processor. A limit that is off by the last digit puts a family of the
        # household file whose income is that round number into another class.
        unchanged = (1.0,) * len(_limits(tables))
        return GrowthByClass(1.0, unchanged, unchanged, unchanged, unchanged)

    kinds = np.array(income_by_kind(tables))
    incomes = np.array([cell.total_agi for cell in IRSSOIData().get_bracket_distribution(tables)])
    grown = kinds * np.array(growth.kinds)
    of_kind, of_groups = np.ones(len(KINDS)), np.ones(len(incomes))
    average = np.full(len(incomes), growth.income)
    if growth.groups:
        parts, wanted = np.array(_parts_in_groups(tables)), np.array(growth.groups)
        for _ in range(_MOST_ROUNDS):
            own = _own_growth(kinds, grown * of_kind, average, incomes > 0.0)
            share = (own * incomes) @ parts
            of_groups = parts @ (wanted * share.sum() / share)
            to_the_kind = grown.sum(axis=0) / (of_groups @ (grown * of_kind))
            of_kind = of_kind * to_the_kind
            if np.abs(to_the_kind - 1.0).max() < 1e-12:
                break
    grown = grown * of_kind * of_groups[:, None]

    income = _own_growth(kinds, grown, average * of_groups, incomes > 0.0)
    income = income * growth.income * incomes.sum() / (income @ incomes)

    both = [_DIVIDENDS, _GAINS]
    together = grown[:, both].sum() / kinds[:, both].sum()
    gains = _own_growth(kinds[:, both], grown[:, both], together * of_groups)
    taxed_less = np.array([sum(rates.values()) for rates, _ in _counted_gains(tables)])
    gains = gains * (growth.preferential or together) * taxed_less.sum() / (gains @ taxed_less)

    def on_a_return(of_class: np.ndarray) -> tuple[float, ...]:
        return tuple(float(factor) for factor in of_class / growth.returns)

    def of_one_kind(kind: int) -> np.ndarray:
        return np.asarray(growth.kinds[kind] * of_kind[kind] * of_groups)

    return GrowthByClass(
        growth.returns,
        on_a_return(income),
        on_a_return(of_one_kind(_BUSINESS)),
        on_a_return(gains),
        on_a_return(of_one_kind(_GAINS)),
    )


@lru_cache(maxsize=64)
def gains_in(tables: int, growth: Growth) -> GainsInYear:
    """How the gains and dividends at the preferential rates grow in each class.

    Each class's amount grows with its own mix of the two kinds and the factor of its groups. One
    more factor then gives all of them the amount of CBO's own line, or what the two kinds give
    together where the projection has none.
    """
    of = growth_by_class(tables, growth)
    return GainsInYear(
        _limits(tables),
        tuple(on_a_return * of.returns for on_a_return in of.gains),
        tuple(on_a_return * of.returns for on_a_return in of.long_term),
    )


def _growth_of_deductions(cells: list[tuple[float, float]], wanted: float) -> float:
    """The factor on every class's deductions that leaves ``wanted`` of taxable income.

    ``cells`` has the income of each cell and the deductions it took off in the tables' year.
    Nobody's taxable income falls below zero, so the factor is searched for.
    """

    def left(factor: float) -> float:
        return sum(max(0.0, income - factor * deducted) for income, deducted in cells)

    low, high = 0.0, 1.0
    if left(low) <= wanted:
        return low
    while left(high) > wanted:
        low, high = high, 2.0 * high
    for _ in range(60):
        middle = 0.5 * (low + high)
        if left(middle) > wanted:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


@lru_cache(maxsize=64)
def classes_in(tables: int, growth: Growth) -> IncomeClasses:
    """The classes of the IRS's tables for ``tables`` once incomes have grown by ``growth``."""
    from .data.irs_soi import IRSSOIData

    counted = _as_counted(IRSSOIData(), tables)
    on_a_return = growth_by_class(tables, growth).income

    def raised(cell: TaxBracketData, factor: float) -> TaxBracketData:
        return replace(
            cell,
            agi_floor=cell.agi_floor * factor,
            agi_ceiling=None if cell.agi_ceiling is None else cell.agi_ceiling * factor,
            num_returns=cell.num_returns * growth.returns,
            total_agi=cell.total_agi * factor * growth.returns,
            total_tax=cell.total_tax * factor * growth.returns,
        )

    cells = {
        status: [raised(cell, factor) for cell, factor in zip(of_status, on_a_return, strict=True)]
        for status, of_status in counted.items()
    }
    # A class without income has no deductions that count.
    after_and_deducted = {
        status: [
            (max(now.total_agi, 0.0), growth.returns * max(then.total_agi - then.taxable_income, 0.0))
            for now, then in zip(cells[status], of_status, strict=True)
        ]
        for status, of_status in counted.items()
    }
    taxed_before = sum(cell.taxable_income for of_status in counted.values() for cell in of_status)
    deductions = _growth_of_deductions(
        [pair for pairs in after_and_deducted.values() for pair in pairs],
        growth.taxable_income * taxed_before,
    )
    by_status = {
        status: tuple(
            replace(cell, taxable_income=max(0.0, income - deductions * deducted))
            for cell, (income, deducted) in zip(cells[status], after_and_deducted[status], strict=True)
        )
        for status in cells
    }

    counted_gains, grown = _counted_gains(tables), gains_in(tables, growth)
    gains = tuple(
        {rate: amount * factor for rate, amount in rates.items()}
        for (rates, _), factor in zip(counted_gains, grown.by_class, strict=True)
    )
    long_term = tuple(
        held_long * factor
        for (_, held_long), factor in zip(counted_gains, grown.long_term, strict=True)
    )
    return IncomeClasses(by_status, gains, long_term)


__all__ = [
    "AT_PREFERENTIAL_RATES",
    "KINDS",
    "LINED_UP_ON",
    "TOP_GROUPS",
    "GainsInYear",
    "Growth",
    "GrowthByClass",
    "IncomeClasses",
    "Law",
    "TaxYear",
    "at_one_rate",
    "classes_in",
    "gains_in",
    "groups_in",
    "groups_in_the_tables",
    "growth_by_class",
    "growth_on",
    "growth_to",
    "income_by_kind",
    "law_in",
    "place_of_class",
]
