"""
What a payroll tax costs in other taxes.

Employers keep what a worker costs them unchanged. What they pay in new tax comes out of pay,
and less income and payroll tax is owed on it. Pay also moves into forms that are not taxed.
How much is lost depends on whose pay it is, so the people a tax reaches come in groups, each
with the taxes that the last dollar of their wages owes.

- **Everybody**, for a tax on all wages (:func:`everybody`). CBO prints the tax on another
  dollar of labor income for every year of a projection. Its report of 2019 has the rate on
  wages alone beside the one on all labor income, which includes untaxed benefits.
- **People below and above the Social Security maximum** (:func:`people_who_owe`). CBO prints
  nothing by earnings that fits, so the income tax is worked out on the law of the projection.
  Each person's wages come from the household file, and Social Security's own table says how
  much of the new tax each class of wages owes.

Plan, sources and checks: ``planning/lanes/REVIEW_payroll_offset.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from . import cbo_income_detail, cbo_tax_parameters
from .amt_on_rate_changes import law_behind
from .edition import EDITIONS
from .payroll import (
    MEDICARE_PARAMS,
    SOCIAL_SECURITY_PARAMS,
    SSA_DISTRIBUTION_ANCHOR_YEAR,
    average_wage_growth,
    ssa_earners_above,
    taxable_maximum,
)
from .projections_by_date import WAGES_ON_FILE
from .salt_itemizers import (
    FIT_YEAR,
    STATUSES,
    growth_since_2023,
    income_tax,
    law_in,
    other_deductions,
    returns_of_2023,
    who_itemizes,
)
from .tax_expenditures_core import salt_cap_in_year

#: The tax on another dollar of wages reported on tax returns, and on another dollar of all
#: labor income, in 2018. CBO, *Marginal Federal Tax Rates on Labor Income: 1962 to 2028*
#: (January 2019, publication 54911), Table B-1, p. 41.
INCOME_TAX_ON_WAGES, INCOME_TAX_ON_ALL_PAY = 0.219, 0.185
PAYROLL_TAX_ON_WAGES, PAYROLL_TAX_ON_ALL_PAY = 0.110, 0.087

#: How much of each dollar that employers pay comes out of taxed wages. The rest comes out of
#: benefits. It is the ratio of the two totals in the same table. The Social Security
#: actuaries assume about as much: a rise of one point brings in 0.95 points in their table.
WAGES_IN_PAY = 0.271 / 0.329

#: Where the classes of a person's wages begin, in dollars of Social Security's table.
_CLASS_FLOORS = 1e3 * np.array(
    [0, 10, 20, 30, 40, 50, 60, 80, 100, 125, 150, 200, 250, 300, 400, 500, 750, 1000, 2000, 5000]
)

#: How much less income the tax on the last dollar is measured with, as in CBO's report.
_LESS = 0.01


@dataclass(frozen=True)
class Payers:
    """The people who owe a new payroll tax, in groups. Each array has one entry for a group."""

    #: The part of the new tax that the group owes.
    share: np.ndarray
    #: What the last dollar of their wages owes today.
    income_tax: np.ndarray
    employee_tax: np.ndarray
    employer_tax: np.ndarray
    #: Social Security's part of the two payroll taxes. Zero for :func:`everybody`, where
    #: nothing asks for it.
    social_security: np.ndarray
    #: Whether the last dollar owes the new tax as well.
    next_dollar: np.ndarray
    above_maximum: np.ndarray


def lost_share(
    payers: Payers,
    rate: float,
    employer_share: float,
    elasticity: float,
    *,
    social_security_counted: bool = False,
) -> float:
    """What other taxes lose for each dollar of a new payroll tax of ``rate``.

    The first part is lower pay and the second is pay that moves into untaxed forms. The new
    tax is lost on that pay too, where it reaches the last dollar. ``social_security_counted``
    is for an amount that already leaves out Social Security tax on lower pay, as the
    actuaries' yearly paths do.

    What a worker keeps of a dollar of cost paid as wages is ``(1 - income tax - employees'
    tax) / (1 + employers' tax)``. The employees' half of a new tax lowers the top of that
    fraction, and the employers' half raises the bottom.
    """
    new = payers.next_dollar * rate
    tax = payers.income_tax + payers.employee_tax + payers.employer_tax + new

    # Above the maximum all of it comes out of wages, and employers save their own tax on the
    # wages that fall.
    out_of_wages = np.where(
        payers.above_maximum,
        1.0 / (1.0 + payers.employer_tax + employer_share * new),
        WAGES_IN_PAY,
    )
    counted = payers.social_security + new if social_security_counted else 0.0
    lower_pay = employer_share * out_of_wages * (tax - counted)

    pull = (1.0 - employer_share) / (
        1.0 - payers.income_tax - payers.employee_tax
    ) + employer_share / (1.0 + payers.employer_tax)
    moved_pay = elasticity * payers.next_dollar * pull * tax
    return float(payers.share @ (lower_pay + moved_pay))


def everybody(projection: str, year: int) -> Payers:
    """The people who owe a tax on all wages, as one group.

    The two rates are CBO's yearly ones on all labor income, times what the rate on wages was
    over them in 2018. A projection older than those on file had the law of the oldest one
    that is. A year outside the file takes the nearest one.
    """
    edition = projection if projection in EDITIONS else WAGES_ON_FILE
    printed = cbo_tax_parameters.years_available(edition, "tp_emtr_labor_iit")
    year = min(max(year, printed[0]), printed[-1])
    income = cbo_tax_parameters.parameter(edition, "tp_emtr_labor_iit", year) / 100.0
    payroll = cbo_tax_parameters.parameter(edition, "tp_emtr_labor_payroll", year) / 100.0
    half = payroll * PAYROLL_TAX_ON_WAGES / PAYROLL_TAX_ON_ALL_PAY / 2.0
    return Payers(
        share=np.ones(1),
        income_tax=np.array([income * INCOME_TAX_ON_WAGES / INCOME_TAX_ON_ALL_PAY]),
        employee_tax=np.array([half]),
        employer_tax=np.array([half]),
        social_security=np.zeros(1),
        next_dollar=np.array([True]),
        above_maximum=np.array([False]),
    )


class Earners(NamedTuple):
    """Everybody with wages in 2023, from the household file."""

    #: How many people each row stands for.
    people: np.ndarray
    wages: np.ndarray
    #: The row of the person's return in the file.
    unit: np.ndarray
    #: The wages and the income on the person's return, which is one for a couple.
    wages_on_return: np.ndarray
    income: np.ndarray
    #: Position in ``STATUSES``.
    status: np.ndarray


@lru_cache(maxsize=1)
def the_earners() -> Earners:
    from .microsim.population import load_default_population

    returns = load_default_population()
    together = returns["wages"].to_numpy(dtype=float)
    second = returns["wages_spouse"].to_numpy(dtype=float)
    status = np.select(
        [returns["married"].to_numpy() == 1, returns["head_of_household"].to_numpy() == 1],
        [STATUSES.index("joint"), STATUSES.index("head_of_household")],
        STATUSES.index("single"),
    )
    wages = np.concatenate([together - second, second])
    earns = wages > 0.0

    def of_both(column: np.ndarray) -> np.ndarray:
        return np.tile(column, 2)[earns]

    return Earners(
        people=of_both(returns["weight"].to_numpy(dtype=float)),
        wages=wages[earns],
        unit=of_both(np.arange(len(returns))),
        wages_on_return=of_both(together),
        income=of_both(returns["agi"].to_numpy(dtype=float)),
        status=of_both(status),
    )


@lru_cache(maxsize=64)
def income_tax_on_the_last_dollar(edition: str, year: int) -> np.ndarray:
    """What a little less pay saves in income tax, per dollar, on the law of ``edition``.

    It has one rate for each income in ``returns_of_2023().income``. The rate is the
    difference between two tax bills of those returns: one with their income in ``year``, and
    one with 1% less of it, all of that wages. Deductions stay as they are. Credits are left
    out, and so is the income limit on the SALT cap.
    """
    rest, cap = law_behind(edition)
    who = returns_of_2023()
    law = law_in(year, edition, rest).of(who.status)
    income_growth, return_growth = growth_since_2023(edition, year)
    income = who.income * income_growth
    laid_out = who_itemizes(
        law, who, income, salt_cap_in_year(cap, year), return_growth=return_growth
    )
    with_less = replace(
        who,
        gains_share=who.gains_share / (1.0 - _LESS),
        business_share=who.business_share / (1.0 - _LESS),
    )
    first, second = laid_out.take_standard, laid_out.would_take_standard
    saved = np.zeros_like(who.income)
    returns = np.zeros_like(who.income)
    for low, high, points in (
        (np.zeros_like(first), first, 1),
        (first, second, 2),
        (second, np.ones_like(first), 4),
    ):
        others, count = other_deductions(who, laid_out, low, high, points)
        now, _ = income_tax(law, who, income, taxes=laid_out.allowed, others=others)
        less, _ = income_tax(
            law, with_less, income * (1.0 - _LESS), taxes=laid_out.allowed, others=others
        )
        saved += (count * (now - less)).sum(axis=(2, 3), keepdims=True)
        returns += count.sum(axis=(2, 3), keepdims=True)
    return saved / (returns * income * _LESS)


def rate_of_each(earners: Earners, rates: np.ndarray) -> np.ndarray:
    """The rate at each earner's income, among returns of the same filing status."""
    who = returns_of_2023()
    found = np.zeros_like(earners.income)
    for position in np.unique(earners.status):
        theirs, same = earners.status == position, who.status == position
        incomes = who.income[same].ravel()
        order = np.argsort(incomes)
        found[theirs] = np.interp(
            earners.income[theirs], incomes[order], rates[same].ravel()[order]
        )
    return found


@lru_cache(maxsize=512)
def people_who_owe(
    edition: str, year: int, low: float, high: float, *, in_social_security: bool = True
) -> Payers:
    """The people who owe a tax on the wages between ``low`` and ``high`` dollars of ``year``.

    They come in classes of a person's own wages. Without ``in_social_security`` they are
    people in jobs outside Social Security, and all of them earn less than the maximum.
    """
    # In dollars of Social Security's table.
    growth = average_wage_growth(SSA_DISTRIBUTION_ANCHOR_YEAR, year, edition)
    bottom, top, maximum = low / growth, high / growth, taxable_maximum(year, edition) / growth
    lines = np.array([bottom, *_CLASS_FLOORS, maximum, top])
    floors = np.unique(lines[(lines >= bottom) & np.isfinite(lines)])

    above = np.array([ssa_earners_above(floor) for floor in floors])
    people, pay = (above - np.vstack([above[1:], np.zeros(2)])).T
    # The top is one of the lines, so no class is on both sides of it.
    beyond = floors >= top
    owed = pay - bottom * people
    owed[beyond] = (top - bottom) * people[beyond]
    if not in_social_security:
        owed[floors >= maximum] = 0.0

    earners = the_earners()
    wages = earners.wages * average_wage_growth(FIT_YEAR, SSA_DISTRIBUTION_ANCHOR_YEAR, edition)
    reached = wages > bottom
    group = np.searchsorted(floors, wages[reached], side="right") - 1
    weight = earners.people[reached] * (np.minimum(wages[reached], top) - bottom)
    in_class = np.bincount(group, weights=weight, minlength=len(floors))
    found = in_class > 0.0

    def average(values: np.ndarray) -> np.ndarray:
        """The mean in each class. One that the file has nobody in takes its neighbors'."""
        total = np.bincount(group, weights=weight * values[reached], minlength=len(floors))
        return np.interp(floors, floors[found], total[found] / in_class[found])

    incomes = cbo_income_detail.series(edition, "rev_iit_returns_total")
    law_year = min(max(year, min(incomes)), max(incomes))
    together = earners.wages_on_return * average_wage_growth(FIT_YEAR, year, edition)
    couple = (earners.status == STATUSES.index("joint")).astype(int)
    more_medicare_from = np.array(
        [MEDICARE_PARAMS["threshold_single"], MEDICARE_PARAMS["threshold_married"]], dtype=float
    )
    social_security = np.where(
        (floors < maximum) & in_social_security, SOCIAL_SECURITY_PARAMS["rate_combined"], 0.0
    )
    half = (social_security + MEDICARE_PARAMS["rate_combined"]) / 2.0
    return Payers(
        share=owed / owed.sum(),
        income_tax=average(rate_of_each(earners, income_tax_on_the_last_dollar(edition, law_year))),
        employee_tax=half
        + MEDICARE_PARAMS["additional_rate"] * average(together > more_medicare_from[couple]),
        employer_tax=half,
        social_security=social_security,
        next_dollar=~beyond,
        above_maximum=floors >= maximum,
    )


__all__ = [
    "WAGES_IN_PAY",
    "Earners",
    "Payers",
    "everybody",
    "income_tax_on_the_last_dollar",
    "lost_share",
    "people_who_owe",
    "rate_of_each",
    "the_earners",
]
