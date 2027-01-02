"""
What a proposal's money does before the economy answers: how much is spent, who works more.

These are the two inputs of :mod:`fiscal_model.economic_feedback` that differ from one
proposal to the next.

*From the households.* Where the calculator can work out every household's tax under a
proposal, the money that is spent comes from the third of households whose taxes change, and
the change in hours from what each group of earners keeps of one more dollar of pay. CBO's
responses are by tenth of earners, and it applies them to the federal income tax alone
(working paper 2026-06, pp. 6 and 7). A payroll tax works the same way, person by person, on
the same base.

*From a table.* Every other proposal gets the share that CBO gives for its kind of money, and
no change in hours. That does not say that nobody would work more or less. It says that this
calculation does not know.

State taxes and benefits that shrink with income are left out of what a worker keeps.

Families and incomes are those of the proposal's first year
(:mod:`fiscal_model.microsim.families_by_year`), the income tax is that year's
(:mod:`fiscal_model.microsim.year_law`), and households are sorted into thirds by the incomes of
that year.

Plans: ``planning/lanes/REVIEW_economic_feedback.md``, sections 2, 3 and 14,
``planning/lanes/REVIEW_who_pays_year.md`` and ``planning/lanes/REVIEW_families_of_each_year.md``.
"""

from __future__ import annotations

from functools import cache, lru_cache
from typing import Any, NamedTuple

import numpy as np
import pandas as pd

from . import cbo_income_detail
from .amt import AMTPolicy
from .bonus_depreciation import BonusDepreciationPolicy
from .buyback_tax import BuybackTaxPolicy
from .climate import ClimateEnergyPolicy
from .corporate import CorporateTaxPolicy
from .distribution_households import aggregate_to_households, income_before_transfers_and_taxes
from .distribution_laws import MicrosimLaw, first_year_in_force, policy_to_microsim_law
from .economic_feedback import published
from .edition import EDITIONS, current_edition, on_edition
from .enforcement import IRSEnforcementPolicy
from .estate import EstateTaxPolicy
from .foreign_income import ForeignIncomePolicy
from .international import InternationalTaxPolicy
from .microsim.population import load_default_population
from .microsim.year_law import FILE_YEAR, calculator_in, households_in
from .payroll import PayrollTaxPolicy, average_wage_growth
from .payroll_offset import income_tax_on_the_last_dollar, rate_of_each, the_earners
from .pharma import DrugPricingPolicy
from .policies_core import CapitalGainsPolicy, SpendingPolicy, TransferPolicy
from .ptc import PremiumTaxCreditPolicy
from .tax_expenditures_core import TaxExpenditurePolicy, TaxExpenditureType
from .tcja import TCJAExtensionPolicy
from .temporary_deductions import TemporaryDeductionPolicy
from .trade import TariffPolicy

#: How much more pay the tax on the last dollar is measured with, as in CBO's report.
_MORE = 0.01

#: A law that cuts some taxes and raises others can leave a net amount that says little about
#: whose money moves. Below this part of the money moved, the broad share is used.
_MOSTLY_CANCELS = 0.2

#: Tenths of main earners, and second earners as one more group.
_GROUPS = 11


class Response(NamedTuple):
    """The two inputs for one proposal, and where each of them comes from."""

    #: Dollars by fiscal year that are spent on goods and services, $ billions.
    demand: np.ndarray
    #: The part of the money that is spent. ``None`` for a proposal that spends money to
    #: raise some, because each has its own.
    share_spent: float | None
    #: ``households``, ``staff_and_top_third``, ``tariffs`` or a key of :data:`SHARES`.
    money: str
    #: Lasting change in hours by calendar year, weighted by pay, in percent.
    hours: np.ndarray
    #: ``households``, ``law_of_2017``, ``tariffs`` or ``not_counted``.
    work: str


#: The share for each kind of money, a row of ``published_responses.csv``.
SHARES = {
    "top_third": "spent_top_third",
    "middle_third": "spent_middle_third",
    "broad": "spent_broad",
    "benefits": "spent_benefits",
    "premiums": "spent_premium_help",
    "providers": "spent_providers",
    "purchases": "spent_purchases",
}


# --- the households -------------------------------------------------------------------


@cache
def _file() -> pd.DataFrame:
    """Every family of 2023, one row for each return."""
    return load_default_population()


@lru_cache(maxsize=8)
def _weight(year: int, edition: str) -> np.ndarray:
    """How many families each of these rows stands for in ``year``."""
    return households_in(year)["weight"].to_numpy(dtype=float)


@lru_cache(maxsize=8)
def _third(year: int, edition: str) -> np.ndarray:
    """0, 1 or 2 for each return: its household's third, by income before tax in ``year``."""
    returns = households_in(year)
    households = aggregate_to_households(returns)
    income = households["income_before_transfers_and_taxes"].sort_values(kind="stable")
    weight = households["household_weight"].loc[income.index]
    below = (weight.cumsum() - weight / 2.0) / weight.sum()
    third = np.minimum((3.0 * below).astype(int), 2)
    return returns["household_id"].map(third).to_numpy()


class _Workers(NamedTuple):
    """Everybody with wages in one year, on the rows of :func:`payroll_offset.the_earners`."""

    #: How many people each row stands for, and what each of them is paid.
    people: np.ndarray
    wages: np.ndarray
    #: The row of the person's return in the file, and the wages on it.
    unit: np.ndarray
    wages_on_return: np.ndarray
    #: 0 to 9 for the tenth of main earners by own wages. 10 for second earners.
    group: np.ndarray

    def by_group(self, values: np.ndarray) -> np.ndarray:
        return np.bincount(self.group, weights=values, minlength=_GROUPS)


@lru_cache(maxsize=8)
def _workers(year: int, edition: str, pay_of: int) -> _Workers:
    """The people with wages in ``year``, with their pay of the year ``pay_of``."""
    earners = the_earners()
    now, then = _weight(year, edition), _file()["weight"].to_numpy(dtype=float)
    more = np.divide(now, then, out=np.ones_like(then), where=then > 0)
    people = earners.people * more[earners.unit]
    # The pay of a couple grows alike for both.
    together = households_in(pay_of)["wages"].to_numpy(dtype=float)[earners.unit]
    wages = earners.wages * together / earners.wages_on_return

    second = earners.wages_on_return > 2.0 * earners.wages
    main = np.flatnonzero(~second)
    in_order = main[np.argsort(wages[main], kind="stable")]
    count = people[in_order]
    below = (np.cumsum(count) - count / 2.0) / count.sum()
    group = np.full(len(wages), _GROUPS - 1)
    group[in_order] = np.minimum((10.0 * below).astype(int), 9)
    return _Workers(people, wages, earners.unit, together, group)


@cache
def _responses() -> np.ndarray:
    """Percent of hours for 1% more of a dollar kept, by group."""
    tenths = [published(f"work_tenth_{tenth}") for tenth in range(1, 11)]
    return np.array([*tenths, published("work_second_earner")])


def change_in_hours(
    pay: np.ndarray,
    kept: np.ndarray,
    kept_after: np.ndarray,
    income_change: np.ndarray,
    responses: np.ndarray,
) -> float:
    """CBO's response of hours for all groups together, weighted by pay, in percent.

    ``kept`` is what is left of one more dollar of pay after income tax, and ``income_change``
    the change in income after that tax, in percent.
    """
    each = responses * 100.0 * (kept_after / kept - 1.0) + published("work_income") * income_change
    return float(np.average(each, weights=pay))


def _hours(
    workers: _Workers,
    kept: np.ndarray,
    kept_after: np.ndarray,
    new_tax: np.ndarray,
    income: np.ndarray,
) -> float:
    """The change in hours from what each earner keeps.

    ``new_tax`` and ``income``, which is after tax, are those of the earner's return. A group
    keeps what its people keep on average, because one more dollar of pay can cost a single
    family several dollars of a credit.
    """
    pay = workers.people * workers.wages
    of_group = workers.by_group(pay)
    return change_in_hours(
        pay=of_group,
        kept=workers.by_group(pay * kept) / of_group,
        kept_after=workers.by_group(pay * kept_after) / of_group,
        income_change=-100.0
        * workers.by_group(workers.people * new_tax)
        / workers.by_group(workers.people * income),
        responses=_responses(),
    )


def _share_spent(change: np.ndarray, year: int, edition: str) -> float | None:
    """The part of a change in tax that is spent, by the thirds of households it falls on.

    ``change`` is each return's in ``year``. ``None`` where cuts and rises nearly cancel.
    """
    dollars = _weight(year, edition) * change
    if abs(dollars.sum()) <= _MOSTLY_CANCELS * np.abs(dollars).sum():
        return None
    by_third = np.bincount(_third(year, edition), weights=dollars, minlength=3)
    shares = [published(f"spent_{third}_third") for third in ("lowest", "middle", "top")]
    return float(by_third @ shares / by_third.sum())


# --- what a worker keeps ---------------------------------------------------------------


def _on_the_return(each: np.ndarray) -> np.ndarray:
    """The sum over the earners of a return, for each of them."""
    unit = the_earners().unit
    return np.bincount(unit, weights=each, minlength=len(_file()))[unit]


def _tax(year: int, rules: dict[str, Any], more_pay: float = 0.0) -> np.ndarray:
    """Each return's income tax by the law of ``year`` with ``rules``.

    Every wage is higher by the share ``more_pay``. What a family deducts stays the same.
    """
    families = households_in(year)
    added = more_pay * families["wages"]
    families = families.assign(
        wages=families["wages"] + added,
        wages_spouse=(1.0 + more_pay) * families["wages_spouse"],
        agi=families["agi"] + added,
    )
    return calculator_in(year).apply_reform(families, rules)["final_tax"].to_numpy(dtype=float)


class _Households(NamedTuple):
    share_spent: float | None
    #: Lasting change in percent, one for all years or one for each.
    hours: tuple[float, ...]


class _TwoLaws:
    """The laws of one proposal in one year. Equal when they print the same."""

    def __init__(self, year: int, law: MicrosimLaw) -> None:
        self.year, self.law = year, law
        self._words = repr((year, law.baseline, law.reform))

    def __hash__(self) -> int:
        return hash(self._words)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _TwoLaws) and other._words == self._words


@lru_cache(maxsize=256)
def _under_two_laws(laws: _TwoLaws, edition: str) -> _Households:
    """What the households do when the first law gives way to the second."""
    year = max(laws.year, FILE_YEAR)
    workers = _workers(year, edition, pay_of=year)
    taxes, kept = [], []
    for rules in (laws.law.baseline, laws.law.reform):
        tax = _tax(year, rules)
        more = (_tax(year, rules, _MORE) - tax)[workers.unit]
        taxes.append(tax)
        kept.append(1.0 - more / (_MORE * workers.wages_on_return))
    now, then = taxes
    income = (income_before_transfers_and_taxes(households_in(year)) - now)[workers.unit]
    hours = _hours(workers, kept[0], kept[1], (then - now)[workers.unit], income)
    return _Households(_share_spent(then - now, year, edition), (hours,))


#: Changes of the tax on wages by year: from, to and the change of the combined rate.
_Bands = tuple[tuple[int, tuple[tuple[float, float, float], ...]], ...]


@lru_cache(maxsize=256)
def _under_another_payroll_tax(changes: _Bands, employers: float, edition: str) -> _Households:
    """A change of the tax on wages, person by person in every year.

    Everybody's pay of 2023 grows with CBO's average wage, as in the score of a payroll tax.
    """
    earners = the_earners()
    # How many people there are, and what they have after income tax, is taken from the first
    # year for all of them.
    first = max(changes[0][0], FILE_YEAR)
    workers = _workers(first, edition, pay_of=FILE_YEAR)
    after_tax = (
        income_before_transfers_and_taxes(households_in(first)) - _tax(first, {})
    )[earners.unit]
    on_file = cbo_income_detail.series(edition, "rev_iit_returns_total")
    hours, new_tax = [], np.zeros(len(_file()))
    for year, bands in changes:
        if not bands:
            hours.append(0.0)
            continue
        wages = average_wage_growth(FILE_YEAR, year, edition) * workers.wages
        law_year = min(max(year, min(on_file)), max(on_file))
        income_rate = rate_of_each(earners, income_tax_on_the_last_dollar(edition, law_year))
        added, owed = np.zeros(len(wages)), np.zeros(len(wages))
        for low, high, change in bands:
            added += change * ((wages > low) & (wages <= high))
            owed += change * (np.clip(wages, low, high) - low)
        kept = 1.0 - income_rate
        kept_after = (kept - (1.0 - employers) * added) / (1.0 + employers * added)
        income = average_wage_growth(first, year, edition) * after_tax
        hours.append(_hours(workers, kept, kept_after, _on_the_return(owed), income))
        new_tax += np.bincount(earners.unit, weights=owed, minlength=len(new_tax))
    share = _share_spent(new_tax, first, edition) if new_tax.any() else None
    return _Households(share, tuple(hours))


def _by_household(policy: Any, years: list[int], edition: str) -> _Households | None:
    """The answer of the households, or ``None`` where the calculator has no law to run."""
    if isinstance(policy, PayrollTaxPolicy):
        changes = [(year, policy.rate_changes(year)) for year in years]
        if any(bands is None for _, bands in changes):
            return None
        by_year = tuple((year, tuple(bands or ())) for year, bands in changes)
        return _under_another_payroll_tax(by_year, policy.employer_share, edition)
    year = first_year_in_force(policy)
    law = policy_to_microsim_law(policy, year)
    return None if law is None else _under_two_laws(_TwoLaws(year, law), edition)


class RatesOnPay(NamedTuple):
    """Everybody's income tax on pay, weighted by pay."""

    on_the_last_dollar: float
    on_average: float
    #: Percent of hours for 1% more of the last dollar kept.
    response: float


def rates_on_pay(year: int) -> RatesOnPay:
    """What today's law takes from pay in ``year``, and CBO's response for all earners."""
    year = max(year, FILE_YEAR)
    workers = _workers(year, current_edition(), pay_of=year)
    pay = workers.people * workers.wages
    tax = _tax(year, {})
    more = (_tax(year, {}, _MORE) - tax)[workers.unit]
    before = income_before_transfers_and_taxes(households_in(year))
    average = np.divide(tax, before, out=np.full(len(tax), np.inf), where=before > 0)[workers.unit]
    # A few returns with next to no income get credits many times as large.
    counts = np.abs(average) < 1
    return RatesOnPay(
        on_the_last_dollar=float(np.average(more / (_MORE * workers.wages_on_return), weights=pay)),
        on_average=float(np.average(average[counts], weights=pay[counts])),
        response=float(np.average(_responses(), weights=workers.by_group(pay))),
    )


# --- every other proposal --------------------------------------------------------------

#: Taxes on companies, estates and capital, which fall on the top third for the most part.
_ON_THE_TOP_THIRD = (
    AMTPolicy,
    BonusDepreciationPolicy,
    BuybackTaxPolicy,
    CapitalGainsPolicy,
    CorporateTaxPolicy,
    EstateTaxPolicy,
    ForeignIncomePolicy,
    IRSEnforcementPolicy,
    InternationalTaxPolicy,
)


def kind_of_money(policy: Any) -> str:
    """The key in :data:`SHARES` for a proposal that no household calculation covers."""
    if isinstance(policy, SpendingPolicy):
        return "benefits" if policy.category == "mandatory" else "purchases"
    if isinstance(policy, DrugPricingPolicy):
        return "providers"
    if isinstance(policy, PremiumTaxCreditPolicy):
        return "premiums"
    if isinstance(policy, TransferPolicy):
        return "benefits"
    if isinstance(policy, ClimateEnergyPolicy):
        # The credits that are left go to companies. The archived pages also have cars and homes.
        return "top_third" if policy.on_todays_law else "benefits"
    if isinstance(policy, TemporaryDeductionPolicy):
        return "middle_third"
    if isinstance(policy, TaxExpenditurePolicy):
        gifts = policy.expenditure_type is TaxExpenditureType.CHARITABLE
        return "top_third" if gifts else "broad"
    if isinstance(policy, PayrollTaxPolicy):
        return "top_third" if policy.expand_niit_to_passthrough else "broad"
    return "top_third" if isinstance(policy, _ON_THE_TOP_THIRD) else "broad"


def _in_force(policy: Any, years: list[int]) -> np.ndarray:
    """The part of the proposal that is in force in each calendar year."""
    first = first_year_in_force(policy)
    return np.array([policy.get_phase_in_factor(year) if year >= first else 0.0 for year in years])


def respond(
    policy: Any, net: np.ndarray, outlays: np.ndarray, years: list[int], projection: str | None
) -> Response:
    """How much of the money is spent and how much people work under ``policy``.

    ``net`` is the score by fiscal year, plus where it adds to the deficit, and ``outlays``
    the part of it that the government spends itself. ``projection`` is the CBO edition of
    the score. A tariff has no answer of its own here, because CBO's estimate of what tariffs
    do to the economy covers both (:func:`fiscal_model.economic_feedback.tariff_estimate`).
    """
    if isinstance(policy, TariffPolicy):
        nothing = np.zeros(len(years))
        return Response(nothing, None, "tariffs", nothing, "tariffs")
    edition = projection if projection in EDITIONS else current_edition()
    kind, in_force = kind_of_money(policy), _in_force(policy, years)
    share = published(SHARES[kind])
    # The families, their pay and their law are those of the score's own projection.
    with on_edition(edition):
        found = _by_household(policy, years, edition)
    if found is not None:
        hours = np.array(found.hours) * in_force
        if found.share_spent is None:
            return Response(share * net, share, kind, hours, "households")
        return Response(
            found.share_spent * net, found.share_spent, "households", hours, "households"
        )
    if isinstance(policy, TCJAExtensionPolicy):
        hours, work = published("law_of_2017_hours") * in_force, "law_of_2017"
    else:
        hours, work = np.zeros(len(years)), "not_counted"
    if isinstance(policy, IRSEnforcementPolicy):
        demand = published(SHARES["purchases"]) * outlays + share * (net - outlays)
        return Response(demand, None, "staff_and_top_third", hours, work)
    return Response(share * net, share, kind, hours, work)


__all__ = [
    "SHARES",
    "RatesOnPay",
    "Response",
    "change_in_hours",
    "kind_of_money",
    "rates_on_pay",
    "respond",
]
