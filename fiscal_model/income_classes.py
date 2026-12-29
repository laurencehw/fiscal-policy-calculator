"""
The IRS's classes of income, carried to the year that a score needs.

A surtax falls on all income above a threshold (:mod:`fiscal_model.surtax`), and a change of the
rates on capital gains on the gains there. The IRS says how many returns and how much income there
were in each class of income in 2023, and a score needs that for each of its own years. This module
carries the classes there.

**Every kind of income has its own path.** CBO projects wages, business income, interest,
dividends, gains, pensions and Social Security apart, and the IRS says how much of each is in a
class (:data:`KINDS`). So the income of a class grows with its own mix. Nearly half of the
highest incomes are gains and dividends, and 2023 was a weak year for gains. One more factor,
the same for every class, then makes all income together grow as CBO projects it.

**Gains and dividends at the preferential rates** (:func:`gains_in`) are what the rates on gains
apply to. Each class's amount grows with its own mix of the two, and all of them together as the
line that CBO has for exactly this amount. A surtax and a change of the rates on gains use the same.

**Taxable income** is what is left after deductions. They grow per return by one factor in every
class, the one with which all taxable income grows as CBO projects it.

**Growth is counted from what people had.** A projection made less than three years after the
year of the tables had to guess that year. Its growth is counted from the first projection on
file that did not.

What stays as in the year of the tables: how a class divides by filing status, at which rates
its gains are taxed, and how incomes are spread inside it (:mod:`fiscal_model.data.class_density`).
A kind of income grows alike in every class and for everybody in it, which is a simplification: from
2021 to 2022 returns with $1 million or more lost pay while all wages rose, and people who live on
gains can cross a threshold that this leaves them under.

Plans, sources and checks: ``planning/lanes/REVIEW_surtax_incomes_by_kind.md`` and, for the gains,
``REVIEW_gains_on_cbo_path.md``.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from . import cbo_income_detail, cbo_tax_parameters, projections_by_date
from .edition import EDITIONS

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
_DIVIDENDS, _GAINS = (list(KINDS).index(name) for name in ("qualified_dividends", "capital_gains"))

#: CBO's line for the gains and dividends that are taxed at the preferential rates. The projection
#: of June 2024 does not have it.
AT_PREFERENTIAL_RATES = "rev_iit_taxable_capgains_divs"

#: A projection knows the incomes of a year once it is made this many calendar years later.
YEARS_TO_COUNT = 3

#: The gains and dividends of a class, by statutory rate and net investment income tax rate.
GainsByRate = Mapping[tuple[float, float], float]


class Growth(NamedTuple):
    """How far the incomes of a year are from those of the tables: ratios of national totals."""

    returns: float = 1.0
    income: float = 1.0
    taxable_income: float = 1.0
    #: In the order of :data:`KINDS`.
    kinds: tuple[float, ...] = (1.0,) * len(KINDS)
    #: All gains and dividends at the preferential rates, or 0 where the projection has no line for
    #: them. The two kinds then give their total.
    preferential: float = 0.0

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


class GainsInYear(NamedTuple):
    """How far the gains of a year are from those of the tables, class by class."""

    #: The lower and upper income of each class, in dollars of the tables' year.
    limits: tuple[tuple[float, float], ...]
    #: For the gains and dividends of each class at the preferential rates.
    by_class: tuple[float, ...]
    #: For long-term gains, the part that sellers can time. It is one ratio for every class.
    long_term: float

    def growth(self, lower: float, upper: float) -> float:
        """The growth of the class that a row of an IRS table with these limits belongs to."""
        return self.by_class[_place(self.limits, lower, upper)]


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


def _counted_in(edition: str, tables: int) -> str:
    """The projection from which growth since ``tables`` is counted: ``edition``, or a later one."""

    def knew_it(key: str) -> bool:
        return EDITIONS[key].published.year >= tables + YEARS_TO_COUNT

    if edition not in EDITIONS or knew_it(edition):
        return edition
    later = [key for key in EDITIONS if knew_it(key)]
    return min(later, key=lambda key: EDITIONS[key].published) if later else edition


def growth_to(baseline: Any, tables: int, year: int) -> Growth | None:
    """How far ``year`` is from the tables' year in the projection of ``baseline``.

    ``None`` for a baseline without CBO's lines. An older projection moves its gains as CBO then
    projected them, where that is on file. It moves every other kind by the one factor that moves
    all its incomes, because its own lines are not.
    """
    amount = getattr(baseline, "income_base_index", None)
    edition = getattr(baseline, "baseline_vintage_key", "")
    if amount is None or not edition:
        return None
    counted = _counted_in(edition, tables)
    older = getattr(baseline, "incomes_vintage", "")
    then = projections_by_date.income_factor(older, year) if older else 1.0

    def growth(line: str) -> float:
        start = cbo_income_detail.series(counted, line).get(tables) or amount(tables, line)
        return then * amount(year, line) / start if start else 0.0

    kinds = [growth(line) for line in KINDS.values()]
    if projections_by_date.has_gains(older):
        kinds[_GAINS] = projections_by_date.gains_factor(older, tables, year)
    returns_before = amount(tables, cbo_income_detail.RETURNS)
    found = Growth(
        returns=amount(year, cbo_income_detail.RETURNS) / returns_before if returns_before else 0.0,
        income=growth("rev_iit_agi"),
        taxable_income=growth("rev_iit_taxable_income"),
        kinds=tuple(kinds),
        preferential=0.0 if older else growth(AT_PREFERENTIAL_RATES),
    )
    return found if min(*found[:3], *found.kinds) > 0.0 else None


@lru_cache(maxsize=256)
def growth_on(edition: str, tables: int, year: int) -> Growth:
    """The same on one of CBO's projections, for a question that is asked outside a run."""
    from .baseline import BaselineVintage, CBOBaseline

    baseline = CBOBaseline(vintage=BaselineVintage(edition)).generate()
    found = growth_to(baseline, tables, year)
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


def _of_the_class(amounts: tuple[float, ...], growth: Growth, kinds: tuple[int, ...]) -> float | None:
    """How ``kinds`` of income grow together in a class, or ``None`` where they add up to a loss."""
    before = sum(amounts[kind] for kind in kinds)
    after = sum(amounts[kind] * growth.kinds[kind] for kind in kinds)
    return after / before if before > 0.0 and after > 0.0 else None


@lru_cache(maxsize=64)
def gains_in(tables: int, growth: Growth) -> GainsInYear:
    """How the gains and dividends at the preferential rates grow in each class.

    Each class's amount grows with its own mix of the two kinds. One more factor then brings
    all of them to CBO's own line, or to what the two kinds give together where it has none.
    """
    both = (_DIVIDENDS, _GAINS)
    mixes = income_by_kind(tables)
    in_all = tuple(sum(mix[kind] for mix in mixes) for kind in range(len(KINDS)))
    together = _of_the_class(in_all, growth, both) or growth.income
    own = [_of_the_class(mix, growth, both) or together for mix in mixes]
    amounts = [sum(rates.values()) for rates, _ in _counted_gains(tables)]
    to_the_total = (growth.preferential or together) * sum(amounts) / sum(
        factor * amount for factor, amount in zip(own, amounts, strict=True)
    )
    return GainsInYear(
        _limits(tables), tuple(factor * to_the_total for factor in own), growth.kinds[_GAINS]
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
    by_class = list(zip(*counted.values(), strict=True))
    incomes = [sum(cell.total_agi for cell in cells) for cells in by_class]
    mixes = income_by_kind(tables)

    everything = tuple(range(len(KINDS)))
    own = [
        (_of_the_class(mix, growth, everything) if income > 0.0 else None) or growth.income
        for income, mix in zip(incomes, mixes, strict=True)
    ]
    to_the_total = growth.income * sum(incomes) / sum(
        factor * income for factor, income in zip(own, incomes, strict=True)
    )
    on_a_return = [factor * to_the_total / growth.returns for factor in own]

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
    long_term = tuple(held_long * grown.long_term for _, held_long in counted_gains)
    return IncomeClasses(by_status, gains, long_term)


__all__ = [
    "AT_PREFERENTIAL_RATES",
    "KINDS",
    "YEARS_TO_COUNT",
    "GainsInYear",
    "Growth",
    "IncomeClasses",
    "Law",
    "TaxYear",
    "at_one_rate",
    "classes_in",
    "gains_in",
    "growth_on",
    "growth_to",
    "income_by_kind",
    "law_in",
]
