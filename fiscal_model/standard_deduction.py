"""
A larger standard deduction and other tax rates, priced on tax returns.

The standard deduction is what most people take off their income before the tax is worked
out. How much a larger one costs depends on what each return deducts today, on its rates,
and on how much tax there is to lower. An average would miss all three, because people with
little income have no tax left and people with much of it itemize.

How it works
------------
1. The returns are those that price the deduction for state and local taxes
   (:mod:`fiscal_model.salt_itemizers`): the IRS's of 2023 in 15 income classes and 4
   filing statuses, with who itemizes, on incomes that grow with CBO's projection.
2. Each return's tax before credits is worked out under every law that is compared. A
   return takes the standard deduction or itemizes, whichever leaves the lower tax, the
   alternative minimum tax included. That tax allows no standard deduction, so it takes
   part of a larger one back.
3. The deductions that the 2025 law put beside the standard one stay as they are
   (:mod:`fiscal_model.additional_deductions`). People who stop itemizing get the one for
   gifts of people who do not itemize, on the gifts of the IRS's itemizers.
4. Credits other than the child credit take the same share of the tax that is left as they
   do today, and the refundable part of them is paid out when the tax falls. The same goes
   for :mod:`fiscal_model.tax_exemption`, where both shares are explained.

Limits
------
* Returns with less than $15,000 of income in 2023 are left out. They owe almost nothing,
  and a larger deduction gives them nothing.
* Estates and trusts are left out. They have no standard deduction and pay the same rates.

``planning/lanes/REVIEW_congress_keep_your_pay.md`` has the checks.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import pairwise

import numpy as np
import pandas as pd

from .additional_deductions import (
    gifts_without_itemizing,
    pay_and_car_deductions,
    refundable_share_by_class,
    senior_deduction,
)
from .cbo_tax_parameters import price_factor
from .credits_core import CTC_CURRENT_LAW
from .edition import current_edition
from .rate_base import bracket_factors, nearest_year
from .salt_itemizers import (
    STATUSES,
    RestOfLaw,
    YearLaw,
    by_group,
    class_floors,
    growth_since_2023,
    income_tax,
    law_in,
    other_deductions,
    returns_of_2023,
    who_itemizes,
)
from .tax_exemption import (
    ChildCredit,
    older_returns,
    share_given_to_charity,
    share_of_other_credits,
    survey_families,
)
from .tax_expenditures_core import SaltCapYear, salt_cap_schedule

#: 26 U.S.C. 1(f)(7): a standard deduction that has risen with prices is rounded down to a
#: multiple of this. The rule gives every amount in CBO's table for the 2025 law.
DEDUCTION_STEP = 50.0

#: Points of other deductions at which a return's choice is worked out: among those who take
#: the standard deduction under every law, those who change, and those who always itemize.
_POINTS = 8


@dataclass(frozen=True)
class DeductionAndRates:
    """A standard deduction and rates in place of today's."""

    #: The deduction in dollars of ``amounts_for``. Couples who file together get twice the
    #: single amount, and those who file separately the single amount.
    single: float
    head_of_household: float
    amounts_for: int
    #: The seven rates, lowest first. None keeps today's.
    rates: tuple[float, ...] | None = None

    def deductions(self, year: int, edition: str) -> np.ndarray:
        """The deduction in ``year``, along ``STATUSES``. It rises with the chained CPI."""
        single, head = (
            _raised(amount, self.amounts_for, year, edition)
            for amount in (self.single, self.head_of_household)
        )
        by_status = {"joint": 2.0 * single, "head_of_household": head}
        return np.array([by_status.get(status, single) for status in STATUSES])


def _raised(amount: float, since: int, year: int, edition: str) -> float:
    steps = amount * price_factor(edition, since, year) / DEDUCTION_STEP
    # The small number keeps an exact multiple from being rounded down a step.
    return DEDUCTION_STEP * math.floor(steps + 1e-9)


@dataclass(frozen=True)
class RestOfTheReturn:
    """What stays the same while the deduction and the rates change."""

    #: The cap on state and local taxes. None lifts it.
    cap: SaltCapYear | None
    child_credit: ChildCredit
    #: Where the child credit starts to phase out, for couples and for others.
    phase_out: tuple[float, float]
    #: The 2025 law's deductions beside the standard one.
    added_deductions: bool

    @classmethod
    def today(cls, year: int) -> RestOfTheReturn:
        return cls(
            cap=salt_cap_schedule(year),
            child_credit=ChildCredit.of(year),
            phase_out=(
                CTC_CURRENT_LAW["phase_out_start_married"],
                CTC_CURRENT_LAW["phase_out_start_single"],
            ),
            added_deductions=True,
        )


@dataclass(frozen=True)
class DeductionYear:
    """One tax year, in billions of dollars and millions of returns."""

    #: What the larger deduction costs, after credits.
    cost: float
    #: What the other rates raise beside the larger deduction, after credits.
    raised_by_rates: float
    #: The income tax before credits under each law.
    tax_before_credits: tuple[float, ...]
    #: Returns whose tax before credits falls and rises with the deduction.
    lower: float
    higher: float
    #: Returns without tax before credits, and returns that itemize, under each law.
    untaxed: tuple[float, ...]
    itemizers: tuple[float, ...]
    #: ``cost`` and ``raised_by_rates`` by group of returns, in billions of dollars.
    cost_by_group: tuple[float, ...]
    raised_by_group: tuple[float, ...]


def compare_laws(
    year: int, laws: Sequence[YearLaw], rest: RestOfTheReturn, *, child_credit_ends: bool
) -> DeductionYear:
    """Three laws side by side: the first, one with another deduction, and one with other rates.

    ``laws`` are those of :func:`~fiscal_model.salt_itemizers.law_in`. With
    ``child_credit_ends``, today's child credit takes nothing off the tax under the second
    and the third law, because a refundable one replaces it. That credit is priced elsewhere.
    """
    edition = current_edition()
    income_growth, return_growth = growth_since_2023(edition, year)
    who = returns_of_2023()
    joint = who.status == STATUSES.index("joint")
    laid_out_laws = [law.of(who.status) for law in laws]
    without = [
        replace(law, standard_deduction=np.zeros_like(law.standard_deduction))
        for law in laid_out_laws
    ]
    income = who.income * income_growth
    phase_out = by_group(np.where(joint, *rest.phase_out))
    family_shares, children = survey_families(year)
    others_share = by_group(np.array(share_of_other_credits(edition)))
    paid_out = by_group(np.array(refundable_share_by_class()))
    #: How much of a lower tax the budget loses, after the credits that go with it.
    freed = np.minimum(1.0 - others_share + paid_out, 1.0)
    older_share, extra_if_older, older_people = older_returns(who)
    single = who.status == STATUSES.index("single")
    #: The other two filing statuses keep the average extra deduction for age.
    extra_if_younger = np.where(joint | single, 0.0, who.age_amount[:, 0, 0, 0])

    on_pay_and_cars: np.ndarray | float = 0.0
    gifts: np.ndarray | float = 0.0
    if rest.added_deductions:
        on_pay_and_cars = pay_and_car_deductions(year, who, older_share)
        gifts = gifts_without_itemizing(year, income, joint, share_given_to_charity(edition))

    groups = len(who.status)
    cost, raised = np.zeros(groups), np.zeros(groups)
    totals, untaxed, itemizers = (np.zeros(len(laws)) for _ in range(3))
    lower = higher = 0.0
    for share, extra, people in (
        (1.0 - older_share, extra_if_younger, np.zeros(groups)),
        (older_share, extra_if_older, older_people),
    ):
        these = replace(who, age_amount=by_group(extra))
        no_extra = replace(who, age_amount=by_group(np.zeros(groups)))
        beside: np.ndarray | float = 0.0
        if rest.added_deductions:
            beside = senior_deduction(year, income, people, joint)
            if not people.any():
                beside = beside + on_pay_and_cars
        laid_out = who_itemizes(
            laid_out_laws[0], these, income, rest.cap, return_growth=return_growth
        )
        #: The tax with the standard deduction, for people who take it today and for those who
        #: itemize today and give more.
        standard, standard_instead = (
            [
                income_tax(
                    law, these, income, taxes=0.0, others=0.0, below_the_line=beside + given
                )[0]
                for law in laid_out_laws
            ]
            for given in (gifts, laid_out.gifts_beside)
        )
        # Returns are ranked by their other deductions. Between two of these ranks, the
        # deductions that people compare fall on the same side under every law.
        ranks = [
            who_itemizes(law, these, income, rest.cap, return_growth=return_growth).take_standard
            for law in laid_out_laws
        ]
        ends = (np.zeros_like(ranks[0]), np.ones_like(ranks[0]))
        for low, high in pairwise(np.sort(np.stack([*ranks, *ends]), axis=0)):
            if not (high > low).any():
                continue
            others, returns = other_deductions(these, laid_out, low, high, _POINTS)
            returns = returns * by_group(share)
            itemizes_today = low >= laid_out.take_standard
            taxes = []
            for number, law in enumerate(without):
                its_standard = np.where(
                    itemizes_today, standard_instead[number], standard[number]
                )
                itemized, _ = income_tax(
                    law,
                    no_extra,
                    income,
                    taxes=laid_out.allowed,
                    others=others,
                    below_the_line=beside,
                )
                tax = np.minimum(itemized, its_standard)
                taxes.append(tax)
                totals[number] += float((returns * tax).sum())
                untaxed[number] += float((returns * (tax < 1.0)).sum())
                itemizers[number] += float((returns * (itemized < its_standard)).sum())
            today, with_deduction, with_rates = taxes
            lower += float((returns * (today - with_deduction > 1.0)).sum())
            higher += float((returns * (with_deduction - today > 1.0)).sum())
            raised += (returns * (with_rates - with_deduction) * freed).sum(axis=(1, 2, 3))
            for column in range(family_shares.shape[1]):
                if not family_shares[:, column].any():
                    continue
                number_of_children = by_group(children[:, column])
                families = returns * by_group(family_shares[:, column])
                used, refund = rest.child_credit.split(
                    today, income, number_of_children, phase_out
                )
                if child_credit_ends:
                    # The tax that the child credit took is there again for other credits.
                    change = (today - used - with_deduction) * freed + used
                else:
                    still_used, still_refunded = rest.child_credit.split(
                        with_deduction, income, number_of_children, phase_out
                    )
                    change = (
                        ((today - used) - (with_deduction - still_used)) * freed
                        - refund
                        + still_refunded
                    )
                cost += (families * change).sum(axis=(1, 2, 3))
    return DeductionYear(
        cost=float(cost.sum()) / 1e9,
        raised_by_rates=float(raised.sum()) / 1e9,
        tax_before_credits=tuple(float(total) / 1e9 for total in totals),
        lower=lower / 1e6,
        higher=higher / 1e6,
        untaxed=tuple(float(number) / 1e6 for number in untaxed),
        itemizers=tuple(float(number) / 1e6 for number in itemizers),
        cost_by_group=tuple(float(amount) / 1e9 for amount in cost),
        raised_by_group=tuple(float(amount) / 1e9 for amount in raised),
    )


@lru_cache(maxsize=64)
def _priced(year: int, reform: DeductionAndRates, edition: str) -> DeductionYear:
    today = law_in(year, edition, RestOfLaw.TODAY)
    larger = replace(today, standard_deduction=reform.deductions(year, edition))
    # A point in a bracket is worth CBO's income there, as on the pages about rates. The
    # returns have a little more or less of it, so the points added are raised or lowered.
    rates = today.rates
    if reform.rates:
        factors = bracket_factors(edition, nearest_year(edition, year))
        rates = tuple(
            now + (new - now) * factor
            for now, new, factor in zip(today.rates, reform.rates, factors, strict=True)
        )
    higher = replace(larger, rates=rates)
    return compare_laws(
        year, (today, larger, higher), RestOfTheReturn.today(year), child_credit_ends=True
    )


def priced(year: int, reform: DeductionAndRates) -> DeductionYear:
    """What the deduction costs and the rates raise in one tax year, against today's law.

    Today's child credit is taken to end, as in the Keep Your Pay Act.
    """
    return _priced(int(year), reform, current_edition())


def _on_the_standard_deduction(
    law: YearLaw, status: np.ndarray, income: np.ndarray
) -> np.ndarray:
    """The tax on wages alone, for people who do not itemize and owe no AMT."""
    taxable = np.maximum(income - law.standard_deduction[status], 0.0)
    above = np.maximum(taxable - law.brackets[:, status], 0.0)
    return np.asarray(np.diff(law.rates, prepend=0.0) @ above)


def over_families(year: int, reform: DeductionAndRates, families: pd.DataFrame) -> pd.DataFrame:
    """What the deduction gives and the rates take from each family of the household file, in dollars.

    Each family's tax is worked out on its income and the standard deduction. Within every
    income class of the returns, the two amounts are then scaled to what the returns have
    there, because the survey says nothing about itemizing. A class without families on the file
    goes to the one below it.
    """
    edition = current_edition()
    result = priced(year, reform)
    today = law_in(year, edition, RestOfLaw.TODAY)
    larger = replace(today, standard_deduction=reform.deductions(year, edition))
    higher = replace(larger, rates=reform.rates or today.rates)
    status = np.select(
        [families["married"].to_numpy() == 1, families["head_of_household"].to_numpy() == 1],
        [STATUSES.index("joint"), STATUSES.index("head_of_household")],
        default=STATUSES.index("single"),
    )
    income, weight = (families[column].to_numpy(float) for column in ("agi", "weight"))
    owed = [_on_the_standard_deduction(law, status, income) for law in (today, larger, higher)]

    floors = np.array(class_floors())
    lines = np.unique(floors)
    income_growth, _ = growth_since_2023(edition, year)
    place = np.searchsorted(lines * income_growth, income, side="right") - 1
    amounts = {}
    for name, own, by_returns in (
        ("deduction", owed[0] - owed[1], result.cost_by_group),
        ("rates", owed[2] - owed[1], result.raised_by_group),
    ):
        wanted = np.array([np.array(by_returns)[floors == line].sum() for line in lines]) * 1e9
        on_file = np.bincount(place[place >= 0], (own * weight)[place >= 0], len(lines))
        factor, left_over = np.zeros(len(lines)), 0.0
        for number in reversed(range(len(lines))):
            left_over += wanted[number]
            if on_file[number] > 0.0:
                factor[number], left_over = left_over / on_file[number], 0.0
        amounts[name] = own * np.where(place >= 0, factor[place], 0.0)
    return pd.DataFrame(amounts, index=families.index)


__all__ = [
    "DeductionAndRates",
    "DeductionYear",
    "RestOfTheReturn",
    "compare_laws",
    "over_families",
    "priced",
]
