"""
The household file's families of 2023, carried to a later year.

"Who pays", the second estimate, the change in work, Build's overlaps and the scores of the
credits need the families of the year they are about. This module gives every row of the file its
numbers, its incomes and its deductions of that year. :mod:`fiscal_model.microsim.year_law` has the
tax. The credits' scores take the first two alone (:func:`without_deductions_in`). The year 2023
stays as the file has it.

**People.** CBO projects how many children and how many adults there will be
(:mod:`fiscal_model.cbo_population`). Families with children are reweighted so that each age band
has as many children as CBO expects. The filers and spouses
under 65 grow in number as CBO's adults of that age do, and those of 65 and over as its older
people. For that, families without children get one factor where somebody is 65 or more and
another one where nobody is. A dependent's own return goes with the adults under 65.

**Returns** grow in number as CBO projects. The people alone would file 2% to 4% fewer. Nearly all
families with children file already, so more of the others do, by one factor, and fewer of them
file nothing. That leaves the number of people of each age as it is.

**Incomes.** All returns together have CBO's amount of each kind of income, and the top 1%, 5%,
10%, 25% and 50% of them have its shares of all income. These are the amounts that the returns
behind the scores have (:mod:`fiscal_model.income_classes`), so they start from what the IRS counted
for 2023. The file keeps the small distance that it has to that count. One factor for each kind
and one for each group of returns bring this about. The second one changes gradually with the rank
of a return: it is the group's own in the middle of the group, and between two middles it moves
with the logarithm of the rank. If everybody in the top 1% had the same factor, nobody would have
an income just above the line where that group begins.

**Social Security benefits** together grow with what CBO expects them to cost. The taxed part of
each family's benefits is worked out again from its new incomes.

**Deductions** are filled in at the incomes of 2023, where the IRS's tables are. They grow with the
income of the family's class, as in the scores (:func:`fiscal_model.salt_itemizers.returns_of`).
Two deductions that the survey doesn't show are averages, as in those scores. The one for
business income is a share of income by class and filing status (IRS, 2023). The ones for tips,
overtime and car loans are what people claimed for 2025 in three bands of income (the Treasury),
spread in proportion to income over the families without anybody of 65 or more.

Plans: ``planning/lanes/REVIEW_who_pays_year.md``, ``REVIEW_families_of_each_year.md`` and
``REVIEW_families_in_credit_scores.md``.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from typing import NamedTuple

import numpy as np
import pandas as pd

from .. import cbo_baseline_data, cbo_population, income_classes
from ..additional_deductions import TEMPORARY_YEARS, claimed_by_band, claims_band
from ..credits_current_law import CHILD_BANDS, average_over_children, numbers_by_age_of_child
from ..edition import current_edition
from ..salt_itemizers import (
    FIT_YEAR,
    STATUSES,
    class_floors,
    fitted_column,
    returns_of_2023,
)
from ..temporary_deductions import CLAIMS_TAX_YEAR
from .engine import HEAD_OF_HOUSEHOLD, MARRIED, SINGLE, filing_status
from .income_mix import COLUMNS, counted_in
from .salt_imputation import impute_salt_and_itemized
from .tax_units import taxed_benefits

#: The year of the file's families and incomes. An earlier year is worked out on this one.
FILE_YEAR = FIT_YEAR

#: The kind of income in each of the file's columns. Unemployment benefits, a thousandth of all
#: income, go with wages, which is an assumption.
KINDS = {column: kind for kind, columns in COLUMNS.items() for column in columns}
#: Columns that are a part of a kind and grow with it.
PARTS = {"wages_spouse": "wages", "gains_at_lower_rates": "capital_gains"}
#: The kinds in ``investment_income``, beside the rents, estates and trusts of ``other_income``.
_INVESTMENT = ("interest_income", "dividend_income", "capital_gains")
#: The deductions that grow with the income of the family's class.
DEDUCTIONS = (
    "state_and_local_taxes",
    "itemized_deductions",
    "charitable_deductions",
    "mortgage_interest",
)
#: The columns that count families, returns and households.
WEIGHTS = ("weight", "filing_weight", "household_weight")

#: What Social Security cost in the fiscal years before a projection begins, in billions of
#: dollars (CBO, Historical Budget Data, February 2026).
BENEFITS_PAID = {2023: 1_347.961, 2024: 1_454.382, 2025: 1_575.309}

_STATUS_NAMES = {SINGLE: "single", MARRIED: "joint", HEAD_OF_HOUSEHOLD: "head_of_household"}

#: The kinds of family that grow in number by a rule of their own.
WITH_CHILDREN, YOUNGER, OLDER, DEPENDENT = range(4)

#: Where each group of returns begins and ends, counted from the highest income.
_EDGES = np.array([0.0, *(top / 100.0 for top in income_classes.TOP_GROUPS), 1.0])
#: How close to CBO's shares the solution has to come, and how many rounds it may take.
_CLOSE_ENOUGH = 1e-10
_MOST_ROUNDS = 100


# --- how many families there are --------------------------------------------------------------


def _kind_of_family(families: pd.DataFrame) -> np.ndarray:
    """Children come first, then a dependent's own return, then the older one's age."""
    children = families[CHILD_BANDS].to_numpy(dtype=float).sum(axis=1) > 0
    dependent = families["claimed"].to_numpy() == 1
    older = families[["age_head", "age_spouse"]].to_numpy(dtype=float).max(axis=1) >= 65
    return np.select([children, dependent, older], [WITH_CHILDREN, DEPENDENT, OLDER], YOUNGER)


class Numbers(NamedTuple):
    """How many families of each sort there are in a year, over 2023."""

    #: For each child under 6, from 6 to 16 and aged 17. A family takes the average.
    by_child: np.ndarray
    #: For each kind of family without children, and 1 for those with children.
    people: np.ndarray
    #: One more factor for the ones that file a return, and one for those that don't. Together
    #: they leave the number of people of each age as it is.
    filing: np.ndarray
    not_filing: np.ndarray

    def weights(self, families: pd.DataFrame) -> dict[str, np.ndarray]:
        """The weights of ``families`` in the year."""
        kind = _kind_of_family(families)
        people = average_over_children(families, self.by_child) * self.people[kind]
        weight, filed = (
            families[name].to_numpy(dtype=float) for name in ("weight", "filing_weight")
        )
        filing = filed * people * self.filing[kind]
        everybody = filing + (weight - filed) * people * self.not_filing[kind]
        found = {"weight": everybody, "filing_weight": filing}
        if "household_weight" in families:
            _, household = np.unique(families["household_id"], return_inverse=True)
            now, then = (np.bincount(household, weights=of) for of in (everybody, weight))
            more = np.divide(now, then, out=np.ones_like(then), where=then > 0)[household]
            found["household_weight"] = families["household_weight"].to_numpy(dtype=float) * more
        return found


def _numbers(families: pd.DataFrame, year: int, more_returns: float) -> Numbers:
    """What gives ``families`` CBO's people of ``year`` and ``more_returns`` times the returns."""
    kind = _kind_of_family(families)
    weight, filed = (families[name].to_numpy(dtype=float) for name in ("weight", "filing_weight"))
    by_child = numbers_by_age_of_child(families, year)
    with_children = average_over_children(families, by_child)

    def of_each_kind(amount: np.ndarray) -> np.ndarray:
        return np.bincount(kind, weights=amount * with_children, minlength=4)

    ages = families[["age_head", "age_spouse"]].to_numpy(dtype=float)
    couple = families["married"].to_numpy() == 1
    there = np.column_stack([np.ones_like(couple), couple])
    there &= families["claimed"].to_numpy()[:, None] != 1
    # Filers and spouses under 65, and those of 65 and over.
    adults = np.stack([(there & (ages < 65)).sum(axis=1), (there & (ages >= 65)).sum(axis=1)])
    now, then = cbo_population.adults(year), cbo_population.adults(FILE_YEAR)
    growth = np.array(
        [now.age_18_to_64 / then.age_18_to_64, now.age_65_and_over / then.age_65_and_over]
    )
    # The two ages of the people in each kind of family, on returns and in families without one.
    on_returns = np.stack([of_each_kind(filed * number) for number in adults])
    others = np.stack([of_each_kind((weight - filed) * number) for number in adults])
    without = [YOUNGER, OLDER]
    missing = growth * (adults @ weight) - (on_returns + others)[:, WITH_CHILDREN]
    people = np.array([1.0, 1.0, 1.0, growth[0]])
    people[without] = np.linalg.solve((on_returns + others)[:, without], missing)

    returns = of_each_kind(filed) * people
    filing, not_filing = np.ones(4), np.ones(4)
    filing[without] += (more_returns * filed.sum() - returns.sum()) / returns[without].sum()
    # Couples are a larger part of the families that file, so it takes more than one of the
    # others to make room for a return.
    left = missing - on_returns[:, without] @ (people * filing)[without]
    not_filing[without] = np.linalg.solve(others[:, without], left) / people[without]
    if not_filing.min() < 0.0:
        raise ValueError(f"the file has too few families for CBO's number of returns in {year}")
    return Numbers(by_child, people, filing, not_filing)


# --- what they earn ---------------------------------------------------------------------------


def benefits_over_2023(edition: str, year: int) -> float:
    """What Social Security pays in a calendar year over what it paid in 2023, from CBO."""
    if not cbo_baseline_data.has_budget_table(edition):
        raise KeyError(f"no table of CBO's outlays, which benefits grow with, for {edition!r}")
    cost = BENEFITS_PAID | cbo_baseline_data.budget_tables()[edition]["social_security_gross"]
    # Three quarters of a calendar year are in the fiscal year of the same number.
    then, now = (
        float(np.array([0.75, 0.25]) @ cbo_baseline_data.series(cost, of, 2))
        for of in (FILE_YEAR, year)
    )
    return now / then


def _grown(families: pd.DataFrame, growth: Mapping[str, np.ndarray | float]) -> dict[str, np.ndarray]:
    """The incomes of ``families`` once each column has grown by its own factor."""
    before = {name: families[name].to_numpy(dtype=float) for name in growth}
    after = {name: growth[name] * amount for name, amount in before.items()}
    couple = families["married"].to_numpy() == 1

    def on_the_return(incomes: Mapping[str, np.ndarray]) -> np.ndarray:
        others = np.sum([incomes[name] for name in KINDS], axis=0)
        return np.asarray(others + taxed_benefits(others, incomes["social_security"], couple))

    more = on_the_return(after) - on_the_return(before)
    invested = np.sum([before[name] for name in _INVESTMENT], axis=0)
    rents = families["investment_income"].to_numpy(dtype=float) - invested
    grown = {
        **after,
        "agi": families["agi"].to_numpy(dtype=float) + more,
        "investment_income": np.sum([after[name] for name in _INVESTMENT], axis=0)
        + growth["other_income"] * rents,
    }
    return grown | {
        part: growth[whole] * families[part].to_numpy(dtype=float)
        for part, whole in PARTS.items()
        if part in families
    }


def _middles() -> np.ndarray:
    """The average logarithm of the ranks in each group of returns."""
    whole = _EDGES * np.log(np.maximum(_EDGES, np.finfo(float).tiny)) - _EDGES
    return np.asarray(np.diff(whole) / np.diff(_EDGES))


class Incomes(NamedTuple):
    """How much each kind of income has grown on a return since 2023, and where."""

    #: For each kind of income.
    kinds: Mapping[str, float]
    #: For the middle of each group of returns, from the highest incomes down. Over all income
    #: they average 1.
    groups: np.ndarray
    #: Incomes of 2023, and the logarithm of the rank that a return with this income has among
    #: the returns of the year. The highest income has the lowest rank.
    income: np.ndarray
    rank: np.ndarray
    #: For the Social Security benefits of a family.
    benefits: float

    def by_rank(self, income: np.ndarray) -> np.ndarray:
        """The factor for the place that an income of 2023 has."""
        rank = np.interp(income, self.income, self.rank)
        return np.asarray(np.exp(np.interp(rank, _middles(), np.log(self.groups))))

    def grown(self, families: pd.DataFrame) -> dict[str, np.ndarray]:
        """Every column in dollars of ``families``, but for the deductions, in the year."""
        by_rank = self.by_rank(families["agi"].to_numpy(dtype=float))
        growth = {column: self.kinds[kind] * by_rank for column, kind in KINDS.items()}
        return _grown(families, {**growth, "social_security": self.benefits})


def _incomes(
    families: pd.DataFrame, weights: Mapping[str, np.ndarray], edition: str, year: int
) -> Incomes:
    """What gives ``families``, with the ``weights`` of ``year``, CBO's incomes of that year."""
    growth = income_classes.growth_on(edition, FILE_YEAR, year)
    of_kind = dict(zip(income_classes.KINDS, growth.kinds, strict=True))
    before, returns = families["filing_weight"].to_numpy(dtype=float), weights["filing_weight"]
    income, benefits = (
        families[name].to_numpy(dtype=float) for name in ("agi", "social_security")
    )
    dollars = np.column_stack(
        [families[list(columns)].to_numpy(dtype=float).sum(axis=1) for columns in COLUMNS.values()]
    )
    wanted_dollars = (before @ dollars) * np.array([of_kind[kind] for kind in COLUMNS])
    each_benefit = (
        benefits_over_2023(edition, year)
        * float(families["weight"].to_numpy(dtype=float) @ benefits)
        / float(weights["weight"] @ benefits)
    )

    # Returns with the same income have the same rank.
    levels, level = np.unique(income, return_inverse=True)

    def from_the_top(amount: np.ndarray) -> np.ndarray:
        by_level = np.bincount(level, weights=amount, minlength=len(levels))
        return np.concatenate([[0.0], np.cumsum(by_level[::-1])])

    def of_groups(count: np.ndarray, amount: np.ndarray) -> np.ndarray:
        return np.diff(np.interp(_EDGES * count[-1], count, from_the_top(amount)))

    own = of_groups(from_the_top(before), before * income)
    counted = np.array(income_classes.groups_in_the_tables(FILE_YEAR))
    wanted = np.array(growth.groups) * (own / own.sum()) / counted
    wanted /= wanted.sum()

    count = from_the_top(returns)
    rank = (count[1:] + count[:-1]) / (2.0 * count[-1])
    rank = np.log(np.maximum(rank, np.finfo(float).tiny))[::-1]
    # How much of each group's factor a return takes.
    parts = np.column_stack(
        [np.interp(rank, _middles(), group)[level] for group in np.eye(len(counted))]
    )

    retired, couple = benefits > 0.0, families["married"].to_numpy() == 1

    def with_taxed_benefits(others: np.ndarray, more: float) -> np.ndarray:
        found = others.copy()
        found[retired] += taxed_benefits(others[retired], more * benefits[retired], couple[retired])
        return found

    adjustments = income - with_taxed_benefits(dollars.sum(axis=1), 1.0)
    groups: np.ndarray = np.zeros(len(counted))
    slope: np.ndarray | None = None
    for _ in range(_MOST_ROUNDS):
        by_rank = np.exp(parts @ groups)
        kinds = wanted_dollars / ((returns * by_rank) @ dollars)
        others = (dollars @ kinds) * by_rank
        now = returns * (with_taxed_benefits(others, each_benefit) + adjustments)
        found = of_groups(count, now)
        short = np.log(wanted * found.sum() / found)
        if np.abs(short).max() < _CLOSE_ENOUGH:
            break
        if slope is None:
            slope = np.column_stack([of_groups(count, now * part) for part in parts.T])
            slope /= found[:, None]
        groups = groups + np.linalg.solve(slope, short)
    else:
        raise ValueError(f"no factors give the file CBO's shares of the highest incomes in {year}")

    average = float(returns @ others) / float(returns @ (dollars @ kinds))
    return Incomes(
        kinds=dict(zip(COLUMNS, (kinds * average).tolist(), strict=True)),
        groups=np.exp(groups) / average,
        income=levels,
        rank=rank,
        benefits=each_benefit,
    )


# --- the file in a year -----------------------------------------------------------------------


class FamilyGrowth(NamedTuple):
    """What turns the families of 2023 into those of a later year."""

    numbers: Numbers
    incomes: Incomes
    #: The income and the business income on a return of each class of 2023, as in the scores.
    classes: income_classes.GrowthByClass


@lru_cache(maxsize=16)
def growth_of_families(edition: str, year: int) -> FamilyGrowth:
    """How the household file gets from 2023 to ``year`` on one of CBO's projections."""
    from .population import load_default_population

    families = load_default_population()
    growth = income_classes.growth_on(edition, FILE_YEAR, year)
    numbers = _numbers(families, year, growth.returns)
    return FamilyGrowth(
        numbers=numbers,
        incomes=_incomes(families, numbers.weights(families), edition, year),
        classes=income_classes.growth_by_class(FILE_YEAR, growth),
    )


def _business_deductions(families: pd.DataFrame) -> np.ndarray:
    """The deduction for business income, at the average of a family's class in 2023."""
    income = families["agi"].to_numpy(dtype=float)
    status = filing_status(families)
    floors, group_status = np.array(class_floors()), returns_of_2023().status
    shares = fitted_column("business_share").ravel()
    deduction = np.zeros(len(families))
    for code, name in _STATUS_NAMES.items():
        groups = np.flatnonzero(group_status == STATUSES.index(name))
        groups = groups[np.argsort(floors[groups])]
        place = np.searchsorted(floors[groups], income, side="right") - 1
        here = (status == code) & (place >= 0)
        deduction[here] = shares[groups][place[here]] * income[here]
    return deduction


def _band_and_income(families: pd.DataFrame, edition: str, year: int) -> tuple[np.ndarray, np.ndarray]:
    """The band of each family's claims, and its income in ``year`` or 0 if somebody is 65."""
    then = growth_of_families(edition, CLAIMS_TAX_YEAR).incomes.grown(families)["agi"]
    band = claims_band(np.maximum(then, 0.0), families["married"].to_numpy() == 1)
    older = families[["age_head", "age_spouse"]].to_numpy(dtype=float).max(axis=1) >= 65
    income = np.maximum(growth_of_families(edition, year).incomes.grown(families)["agi"], 0.0)
    return band, np.where(older, 0.0, income)


@lru_cache(maxsize=16)
def _pay_and_car_shares(edition: str, year: int) -> tuple[float, ...]:
    """The part of its income that a family of each band takes off, so that the returns of the
    default file together take off what the Treasury counts."""
    from .population import load_default_population

    families = load_default_population()
    band, income = _band_and_income(families, edition, year)
    returns = growth_of_families(edition, year).numbers.weights(families)["filing_weight"]
    dollars = np.asarray(returns, dtype=float) * income
    return tuple(
        float(claimed / dollars[band == number].sum())
        for number, claimed in enumerate(claimed_by_band(year))
    )


def _on_pay_and_cars(families: pd.DataFrame, year: int) -> np.ndarray:
    """Tips, overtime and car loan interest in ``year``, for ``families`` with incomes of 2023."""
    if year not in TEMPORARY_YEARS:
        return np.zeros(len(families))
    edition = current_edition()
    band, income = _band_and_income(families, edition, year)
    # The last share, for the band -1, is that of the incomes too high for these deductions.
    return np.asarray(np.array([*_pay_and_car_shares(edition, year), 0.0])[band] * income)


def without_deductions_in(families: pd.DataFrame, year: int) -> pd.DataFrame:
    """``families`` of 2023 at the incomes and numbers of ``year``. A credit needs no more.

    The factors are always the ones worked out on the default file, so a file with other weights
    changes from year to year as that one does.
    """
    if year <= FILE_YEAR:
        return families.copy()
    growth = growth_of_families(current_edition(), year)
    return families.assign(**growth.numbers.weights(families), **growth.incomes.grown(families))


def raised_to(families: pd.DataFrame, year: int) -> pd.DataFrame:
    """:func:`without_deductions_in`, and the deductions of ``year``."""
    families = impute_salt_and_itemized(families)
    families = families.assign(deductions_beside=_business_deductions(families))
    if year <= FILE_YEAR:
        return families
    growth = growth_of_families(current_edition(), year)
    of_class = counted_in(FILE_YEAR).class_of(families["agi"].to_numpy(dtype=float))
    more_income = np.array(growth.classes.income)[of_class]
    more_business = np.array(growth.classes.business)[of_class]
    return without_deductions_in(families, year).assign(
        **{name: families[name] * more_income for name in DEDUCTIONS if name in families},
        deductions_beside=families["deductions_beside"] * more_business
        + _on_pay_and_cars(families, year),
    )


@lru_cache(maxsize=2)
def _households(edition: str, year: int) -> pd.DataFrame:
    from .population import load_default_population

    return raised_to(load_default_population(), year)


def households_in(year: int) -> pd.DataFrame:
    """Every family and return of the household file in ``year`` (a fresh copy on every call)."""
    return _households(current_edition(), year).copy()


__all__ = [
    "BENEFITS_PAID",
    "DEDUCTIONS",
    "FILE_YEAR",
    "KINDS",
    "PARTS",
    "WEIGHTS",
    "FamilyGrowth",
    "Incomes",
    "Numbers",
    "benefits_over_2023",
    "growth_of_families",
    "households_in",
    "raised_to",
    "without_deductions_in",
]
