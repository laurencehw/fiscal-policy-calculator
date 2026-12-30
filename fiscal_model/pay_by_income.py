"""
People's pay by the income of their family, for the "Who pays" tables of the payroll tax pages.

A payroll tax is owed on one person's pay, and a table of who pays groups families by income.
The household file (:mod:`fiscal_model.microsim.population`) has both, and the IRS's amount of
wages in every class of income. It does not have the IRS's number of returns with wages, nor its
self-employment tax, because too few people in it have a business of their own. So its returns
are weighted again, for these tables only, until every class of income has what the IRS counted
for 2023: the returns with wages and their wages, the self-employment tax and, from $200,000 up,
the pay that owes the extra 0.9% for Medicare. Below $10,000 the wages themselves are left out.

From $1 million up the file's records are made up (:mod:`fiscal_model.microsim.top_tail`), with
wages as the same part of every income of a class. There the pay is set to the IRS's amount, and
the weights stay.

The investment income tax on active owners is spread like the profits of S corporations, which the
IRS counts by class of income as well.

Plan: planning/lanes/REVIEW_who_pays_payroll.md.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache, partial
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import numpy as np
import pandas as pd

from .payroll import (
    MEDICARE_PARAMS,
    NIIT_PARAMS,
    SOCIAL_SECURITY_PARAMS,
    average_wage_growth,
    taxable_maximum,
)

if TYPE_CHECKING:
    from .payroll import PayrollTaxPolicy

DATA_DIR = Path(__file__).parent / "data_files" / "payroll"

#: The year of the file's incomes and of the IRS's counts.
PAY_YEAR = 2023

#: The most pay that owed the Social Security tax in 2023 (https://www.ssa.gov/oact/cola/cbb.html).
MAXIMUM = 160_200.0

#: The part of self-employment earnings that owes payroll taxes, and the least that owes any
#: (26 U.S.C. 1402(a)(12) and (b)(2)).
SELF_EMPLOYMENT_SHARE = 0.9235
SELF_EMPLOYMENT_FROM = 400.0

#: The most that a worker under 50 could put into a retirement plan before tax in 2023
#: (https://www.irs.gov/retirement-plans/cola-increases-for-dollar-limitations-on-benefits-and-contributions).
CONTRIBUTION_LIMIT = 22_500.0

#: Every record of the file with this income or more is made up.
MADE_UP_FROM = 1_000_000.0

#: Below this income much of the IRS's wages belongs to people whose business lost money. The
#: survey has ten such returns, too few to carry them, so the wages are not matched there.
WAGES_FROM = 10_000.0

#: Below this income a return owes the extra Medicare tax only when its pay is higher than its
#: income, which the file does not have.
EXTRA_TAX_FROM = MEDICARE_PARAMS["threshold_single"]


class IncomeClass(NamedTuple):
    """What the IRS counted in one class of income for 2023, in returns and dollars."""

    floor: float
    returns_with_wages: float
    wages: float
    self_employment_tax: float
    #: The returns that owe the extra Medicare tax, and the pay it is taken from.
    returns_over: float
    pay_over: float
    #: The returns with profits from S corporations.
    returns_with_profits: float
    profits: float


def _read(filename: str) -> list[dict[str, float]]:
    with (DATA_DIR / filename).open(encoding="utf-8") as lines:
        rows = csv.DictReader(line for line in lines if not line.startswith("#"))
        return [{name: float(value) for name, value in row.items()} for row in rows]


@lru_cache(maxsize=1)
def irs_classes() -> tuple[IncomeClass, ...]:
    """The IRS's 19 classes of income, the one without income first."""
    from .data.irs_soi import IRSSOIData

    return tuple(
        IncomeClass(
            floor=row["income_floor"],
            returns_with_wages=row["returns_with_wages"],
            wages=row["wages_thousands"] * 1e3,
            self_employment_tax=tax.self_employment * 1e9,
            returns_over=tax.extra_medicare_returns,
            pay_over=tax.extra_medicare * 1e9 / MEDICARE_PARAMS["additional_rate"],
            returns_with_profits=row["returns_with_profits"],
            profits=row["profits_thousands"] * 1e3,
        )
        for row, tax in zip(
            _read("pay_by_income_2023.csv"),
            IRSSOIData().get_taxes_on_pay(PAY_YEAR),
            strict=True,
        )
    )


def _class_of(income: np.ndarray, floors: list[float]) -> np.ndarray:
    return np.maximum(np.searchsorted(floors, income, side="right") - 1, 0)


def _solve(rises: Callable[[float], float], goal: float, high: float) -> float:
    """Where the rising function ``rises`` reaches ``goal``, between 0 and ``high``."""
    low = 0.0
    for _ in range(60):
        middle = (low + high) / 2
        if rises(middle) < goal:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def _paid_in(share: float, wages: np.ndarray, returns: np.ndarray) -> float:
    """What workers put into retirement plans if all put in ``share`` of their wages."""
    return float((np.minimum(share * wages, CONTRIBUTION_LIMIT) @ returns).sum())


def _pay_over(factor: float, pay: np.ndarray, limit: np.ndarray, returns: np.ndarray) -> float:
    """The pay above ``limit`` if everybody's is ``factor`` times ``pay``."""
    return float(np.maximum(factor * pay - limit, 0.0) @ returns)


def _put_aside(wages: np.ndarray, returns: np.ndarray, income: np.ndarray) -> np.ndarray:
    """What each worker puts into a retirement plan before tax.

    The wages on a tax return leave it out, and payroll taxes are owed on it. The workers of a
    class of income put in the same share of their wages, up to the limit. The share makes the
    class's contributions the same part of its wages as in the IRS's counts. The made-up
    records take no part, and nor do the people they stand for, who are taken to reach the limit.
    """
    counted = _read("retirement_contributions_2023.csv")
    floors = [row["income_floor"] for row in counted]
    contributions = [row["who_contribute"] * row["average_contribution"] for row in counted]
    irs = [c for c in irs_classes() if c.floor < MADE_UP_FROM]
    irs_wages = np.bincount(
        _class_of(np.array([c.floor for c in irs]), floors), weights=[c.wages for c in irs]
    )
    contributions[-1] -= CONTRIBUTION_LIMIT * sum(
        c.returns_over for c in irs_classes() if c.floor >= MADE_UP_FROM
    )

    group = _class_of(income, floors)
    saved = np.zeros_like(wages)
    for position, (paid_in, paid) in enumerate(zip(contributions, irs_wages, strict=True)):
        theirs = (group == position) & (income < MADE_UP_FROM)
        people, pay = returns[theirs], wages[:, theirs]
        share = _solve(
            partial(_paid_in, wages=pay, returns=people),
            goal=paid_in / paid * float((pay @ people).sum()),
            high=1.0,
        )
        saved[:, theirs] = np.minimum(share * pay, CONTRIBUTION_LIMIT)
    return saved


def _self_employment_tax(earnings: np.ndarray, other_pay: np.ndarray) -> np.ndarray:
    """The tax on self-employment ``earnings``, already times 92.35%, by the law of 2023.

    Wages come first in the pay below the Social Security maximum.
    """
    room = np.maximum(MAXIMUM - other_pay, 0.0)
    tax = (
        SOCIAL_SECURITY_PARAMS["rate_combined"] * np.minimum(earnings, room)
        + MEDICARE_PARAMS["rate_combined"] * earnings
    )
    return np.where(earnings >= SELF_EMPLOYMENT_FROM * SELF_EMPLOYMENT_SHARE, tax, 0.0)


def _part_of(families: pd.DataFrame, share: np.ndarray) -> pd.DataFrame:
    """The ``share`` of each row's families, and of the returns that they file."""
    return families.assign(
        weight=families["weight"] * share, filing_weight=families["filing_weight"] * share
    )


@lru_cache(maxsize=1)
def _families_with_pay() -> pd.DataFrame:
    """The household file with each partner's pay in 2023, weighted to the IRS's counts.

    ``pay`` is one partner's and ``partner_pay`` the other's, zero where there is none.
    """
    from .microsim.population import load_default_population
    from .microsim.soi_calibration import meet_totals

    families = load_default_population()
    income, returns, both, second, own_business = (
        families[column].to_numpy(dtype=float)
        for column in ("agi", "filing_weight", "wages", "wages_spouse", "self_employment")
    )
    couple = families["married"].to_numpy() == 1
    wages = np.stack([both - second, second])
    pay = wages + _put_aside(wages, returns, income)

    # The file has one figure for a couple's self-employment. The partner with lower wages
    # gets it.
    earnings = SELF_EMPLOYMENT_SHARE * np.maximum(own_business, 0.0)
    whose = (couple & (second < both - second)).astype(int)
    each = np.arange(len(families))
    self_employment_tax = _self_employment_tax(earnings, pay[whose, each])
    pay[whose, each] += earnings

    threshold = np.where(
        couple, MEDICARE_PARAMS["threshold_married"], MEDICARE_PARAMS["threshold_single"]
    )
    over = np.maximum(pay.sum(axis=0) - threshold, 0.0)

    classes = irs_classes()
    group = _class_of(income, [c.floor for c in classes])
    weighted = returns.copy()
    has_pay = np.ones_like(returns)
    for position, irs in enumerate(classes):
        rows = (group == position) & (returns > 0.0)
        now = returns[rows]
        if irs.floor >= MADE_UP_FROM:
            has_pay[rows] = irs.returns_over / now.sum()
            made_up = both[rows]
            factor = _solve(
                partial(
                    _pay_over, pay=made_up, limit=threshold[rows], returns=now * has_pay[rows]
                ),
                goal=irs.pay_over,
                high=10.0,
            )
            pay[:, rows] = np.stack([factor * made_up, np.zeros_like(made_up)])
        elif irs.floor > 0.0:
            columns = [couple[rows], ~couple[rows], income[rows]]
            totals = [float(now @ column) for column in columns]
            columns += [both[rows] > 0.0, self_employment_tax[rows]]
            totals += [irs.returns_with_wages, irs.self_employment_tax]
            if irs.floor >= WAGES_FROM:
                columns.append(both[rows])
                totals.append(irs.wages)
            if irs.floor >= EXTRA_TAX_FROM:
                columns += [over[rows] > 0.0, over[rows]]
                totals += [irs.returns_over, irs.pay_over]
            matched = meet_totals(
                now, np.column_stack(columns) / np.array(totals), np.ones(len(totals))
            )
            if matched is None:
                raise ValueError(f"No weights give the IRS's pay from ${irs.floor:,.0f} up.")
            weighted[rows] = matched

    families = families.assign(
        weight=families["weight"] - returns + weighted,
        filing_weight=weighted,
        pay=pay[0],
        partner_pay=pay[1],
    )
    without = has_pay < 1.0
    return pd.concat(
        [
            _part_of(families, has_pay),
            _part_of(families, 1.0 - has_pay)[without].assign(pay=0.0, partner_pay=0.0),
        ],
        ignore_index=True,
    )


@lru_cache(maxsize=1)
def _families_with_profits() -> pd.DataFrame:
    """The household file with the ``profits`` that owners have from S corporations in 2023.

    In each class of income as many returns have them as the IRS counts, and all of those have
    the average amount. The file has no returns in the IRS's class without income.
    """
    from .microsim.population import load_default_population

    families = load_default_population()
    returns = families["filing_weight"].to_numpy(dtype=float)
    classes = irs_classes()
    group = _class_of(families["agi"].to_numpy(dtype=float), [c.floor for c in classes])
    counted = np.bincount(group, weights=returns, minlength=len(classes))
    with_profits = np.array([c.returns_with_profits for c in classes])
    owners = np.divide(with_profits, counted, out=np.zeros_like(counted), where=counted > 0.0)
    average = np.array([c.profits / c.returns_with_profits for c in classes])
    theirs = returns * owners[group]
    return pd.concat(
        [
            families.assign(weight=theirs, filing_weight=theirs, profits=average[group]),
            families.assign(
                weight=families["weight"] - theirs, filing_weight=returns - theirs, profits=0.0
            ),
        ],
        ignore_index=True,
    )


def pay_above(level: float) -> tuple[float, float]:
    """The people paid more than ``level`` dollars in 2023, and their pay above it."""
    families = _families_with_pay()
    weight = families["weight"].to_numpy(dtype=float)
    pay = families[["pay", "partner_pay"]].to_numpy(dtype=float)
    return (
        float(weight @ (pay > level).sum(axis=1)),
        float(weight @ np.maximum(pay - level, 0.0).sum(axis=1)),
    )


def rates_changed(policy: PayrollTaxPolicy, year: int) -> list[tuple[float, float, float]]:
    """What ``policy`` does to the rate on a person's pay, as ``(from, to, change)``.

    The limits are in dollars of ``year``. A design whose amount was typed in still says which
    rates it changes.
    """
    design = replace(policy, annual_revenue_change_billions=None)
    bands = list(design.rate_changes(year) or ())
    if design.ocact_provision is None:
        maximum = taxable_maximum(year, design.cap_schedule_vintage)
        bands += [
            (0.0, maximum, design.ss_rate_change),
            (0.0, math.inf, design.medicare_rate_change),
        ]
    return [band for band in bands if band[2]]


def tax_on_pay(pay: np.ndarray, bands: list[tuple[float, float, float]]) -> np.ndarray:
    """The tax on each person's ``pay`` at the rates of ``bands``."""
    tax = np.zeros_like(pay)
    for low, high, rate in bands:
        tax += rate * (np.clip(pay, low, high) - low)
    return tax


def _limit(families: pd.DataFrame, limits: dict[str, float]) -> np.ndarray:
    """Each family's limit out of two that differ for couples and everybody else."""
    couple = families["married"].to_numpy() == 1
    return np.where(couple, limits["threshold_married"], limits["threshold_single"])


def tax_by_return(
    bands: list[tuple[float, float, float]],
    year: int,
    *,
    extra_rate: float = 0.0,
    vintage: str | None = None,
) -> pd.DataFrame:
    """Every family of the household file, with the payroll tax it owes in ``tax_change``.

    Each partner owes the rates of ``bands``, and a family owes ``extra_rate`` on its pay above
    the limits of the extra Medicare tax. Limits are in dollars of ``year``. Incomes and pay are
    those of 2023, so the limits are carried back to it with the average wage. Workers bear both
    halves.
    """
    growth = average_wage_growth(PAY_YEAR, year, vintage)
    families = _families_with_pay()
    then = [(low / growth, high / growth, rate) for low, high, rate in bands]
    pay, partner_pay = (
        families[column].to_numpy(dtype=float) for column in ("pay", "partner_pay")
    )
    tax = tax_on_pay(pay, then) + tax_on_pay(partner_pay, then)
    if extra_rate:
        over = pay + partner_pay - _limit(families, MEDICARE_PARAMS) / growth
        tax += extra_rate * np.maximum(over, 0.0)
    return families.assign(tax_change=tax)


def changes_by_return(policy: PayrollTaxPolicy, year: int) -> pd.DataFrame:
    """Every family of the household file, with what ``policy`` takes from it in ``tax_change``."""
    if policy.expand_niit_to_passthrough:
        growth = average_wage_growth(PAY_YEAR, year, policy.cap_schedule_vintage)
        families = _families_with_profits()
        room = np.maximum(families["agi"] - _limit(families, NIIT_PARAMS) / growth, 0.0)
        return families.assign(
            tax_change=NIIT_PARAMS["rate"] * np.minimum(families["profits"], room)
        )
    return tax_by_return(
        rates_changed(policy, year),
        year,
        extra_rate=policy.additional_medicare_rate_change,
        vintage=policy.cap_schedule_vintage,
    )


__all__ = [
    "PAY_YEAR",
    "IncomeClass",
    "changes_by_return",
    "irs_classes",
    "pay_above",
    "rates_changed",
    "tax_by_return",
    "tax_on_pay",
]
