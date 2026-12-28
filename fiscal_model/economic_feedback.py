"""
What a proposal does to the economy, and what that does to the budget.

The view with economic feedback takes the yearly score of a proposal and works through five
steps. Every number in them is one that the Congressional Budget Office printed, or comes out
of its data files:

1. *Demand.* The part of the money that is spent moves output for a few years.
2. *Work.* Hours follow what a worker keeps of one more dollar, and income after tax.
3. *Interest rates* follow the debt, the workforce and the Federal Reserve's answer to demand.
4. *Capital* follows the 10-year rate.
5. *The budget.* Output brings revenue. Interest rates change the cost of the debt that is
   there anyway, and the added debt pays interest of its own.

It is a chain of published responses. It is not CBO's model, and CBO has not looked at it.

``data_files/economic_feedback/published_responses.csv`` has each printed number with its
document and page. ``from_cbo_data.csv`` beside it has what ``scripts/build_feedback_inputs.py``
works out. How much of the money is spent and how much people work are inputs here
(:mod:`fiscal_model.household_response`).

Plan: ``planning/lanes/REVIEW_economic_feedback.md``.
"""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import numpy as np

if TYPE_CHECKING:
    from .baseline import BaselineProjection

_FOLDER = Path(__file__).parent / "data_files" / "economic_feedback"
PUBLISHED_FILE = _FOLDER / "published_responses.csv"
WORKED_OUT_FILE = _FOLDER / "from_cbo_data.csv"

#: The 10-year rate looks this many years ahead, so the calculation runs past the score.
YEARS_AHEAD = 10

#: Debt moves interest rates and interest rates move debt, so the steps are repeated until the
#: 10-year rate stands still. It takes about ten rounds.
_MOST_ROUNDS = 200

#: The projection behind CBO's example of higher interest rates.
_RATES_EXAMPLE_EDITION = "cbo_feb_2026"
_RATES_EXAMPLE_YEARS = range(2026, 2037)

#: The projection behind CBO's estimate for the tariffs of 2025, and the first year in it.
_TARIFF_EDITION = "cbo_jan_2025"
_TARIFF_FIRST_YEAR = 2025


@cache
def _published() -> dict[str, float]:
    with PUBLISHED_FILE.open(encoding="utf-8", newline="") as handle:
        return {row["name"]: float(row["value"]) for row in csv.DictReader(handle)}


def published(name: str) -> float:
    """One number that CBO printed. ``published_responses.csv`` has its source."""
    return _published()[name]


@cache
def _worked_out() -> dict[tuple[str, str], dict[str, float]]:
    found: dict[tuple[str, str], dict[str, float]] = {}
    with WORKED_OUT_FILE.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        for row in rows:
            series = found.setdefault((row["projection"], row["variable"]), {})
            series[row["year"]] = float(row["value"])
    return found


def worked_out(name: str) -> float:
    """One number worked out from CBO's data files."""
    return _worked_out()["", name][""]


def people(name: str, projection: str, years: list[int]) -> np.ndarray:
    """``labor_force`` or ``employment`` in millions. A year past the file takes its last one."""
    by_year = {int(year): value for year, value in _worked_out()[projection, name].items()}
    return np.array([by_year[min(max(year, min(by_year)), max(by_year))] for year in years])


@cache
def output_by_quarter() -> np.ndarray:
    """Output from a dollar of demand in the quarter it is spent and the seven after it."""
    return np.array([published(f"output_quarter_{quarter}") for quarter in range(1, 9)])


@cache
def demand_weights() -> np.ndarray:
    """How much demand counts in each of the first five years. It counts nothing later."""
    return np.array([published(f"demand_weight_{year}") for year in range(1, 6)])


def feedback_by_rule(rule: str) -> float:
    """What one more dollar of output brings the budget by one of CBO's rules of thumb."""
    budget = published(f"{rule}_revenue") - published(f"{rule}_benefits")
    return budget / (published(f"{rule}_output") / 100 * published("rule_gdp_2036"))


@cache
def feedback_per_dollar() -> float:
    """The mean of CBO's two rules of thumb, about 17.4 cents.

    A smaller labor force and slower productivity each lower output, revenue and the benefits
    that move with wages.
    """
    return (feedback_by_rule("labor_force_rule") + feedback_by_rule("productivity_rule")) / 2


@cache
def rate_from_hours() -> float:
    """Points of interest for 1% more hours, from CBO's rule of thumb on the labor force."""
    return published("labor_force_rule_rate") / published("labor_force_rule_size")


@cache
def refinanced_since() -> np.ndarray:
    """The share of the debt that pays a new interest rate, by years since the rate changed.

    CBO prints what 0.1 point more on every Treasury rate costs on the debt it projects.
    Divided by 0.1% of that debt it is the share that has been refinanced or borrowed since.
    """
    from .cbo_baseline_data import budget_tables

    debt = budget_tables()[_RATES_EXAMPLE_EDITION]["debt_held_by_public"]
    return np.array(
        [
            published(f"rates_up_{year}") / (0.001 * (debt[year - 1] + debt[year]) / 2)
            for year in _RATES_EXAMPLE_YEARS
        ]
    )


class Economy(NamedTuple):
    """CBO's projection for the fiscal years of a score, without the proposal."""

    #: Nominal GDP, $ billions.
    gdp: np.ndarray
    #: Federal debt held by the public at the end of each year, $ billions.
    debt: np.ndarray
    #: The same at the start of the first year.
    opening_debt: float
    #: Millions of people.
    labor_force: np.ndarray
    employment: np.ndarray
    #: Real growth of GDP a year, as a share.
    growth: float


def economy_of(baseline: BaselineProjection) -> Economy:
    """The projection that a score runs on, for its own fiscal years."""
    from .cbo_baseline_data import budget_tables
    from .edition import EDITIONS, current_edition

    years = [int(year) for year in baseline.years]
    named = str(baseline.baseline_vintage_key)
    edition = named if named in EDITIONS else current_edition()
    debt = np.asarray(baseline.debt_held_by_public, dtype=float)
    real = np.asarray(baseline.real_gdp, dtype=float)
    # CBO's table of February 2024 is not on file. The deficit is the change in debt, almost.
    on_file = budget_tables().get(edition, {}).get("debt_held_by_public", {})
    return Economy(
        gdp=np.asarray(baseline.nominal_gdp, dtype=float),
        debt=debt,
        opening_debt=on_file.get(years[0] - 1, float(debt[0] - baseline.deficit[0])),
        labor_force=people("labor_force", edition, years),
        employment=people("employment", edition, years),
        growth=float(np.mean(real[1:] / real[:-1] - 1.0)),
    )


class OwnEstimate(NamedTuple):
    """CBO's estimate for a kind of proposal, in place of the steps up to capital."""

    #: Percent of output, by fiscal year.
    output: np.ndarray
    #: What the economy brings the budget, $ billions, changes in interest rates included.
    feedback: np.ndarray


class Proposal(NamedTuple):
    """What a proposal does before the economy responds, by fiscal year of the score."""

    #: Change in the deficit before interest, $ billions. Plus adds to it.
    deficit: np.ndarray
    #: The dollars of it that are spent on goods and services. Plus adds to demand.
    demand: np.ndarray
    #: Change in hours worked, weighted by pay, in percent. By calendar year.
    hours: np.ndarray
    #: Change in output through a channel of its own, in percent (``supply_channel.py``).
    output: np.ndarray
    #: CBO's own estimate for this kind of proposal. Only the interest on the added debt and
    #: the interest rates are worked out beside it.
    own_estimate: OwnEstimate | None = None
    #: True when ``output`` already has what interest rates do to capital.
    capital_is_in_output: bool = False


class Feedback(NamedTuple):
    """The answer, by fiscal year. Amounts are $ billions and rates are points."""

    output: np.ndarray
    output_from_demand: np.ndarray
    output_from_work: np.ndarray
    output_from_capital: np.ndarray
    hours: np.ndarray
    capital: np.ndarray
    investment: np.ndarray
    unemployment: np.ndarray
    #: Millions of people.
    jobs: np.ndarray
    funds_rate: np.ndarray
    long_rate: np.ndarray
    #: What the economy brings the budget. Plus lowers the deficit.
    revenue: np.ndarray
    #: The part of it from the channel of its own.
    revenue_from_own_channel: np.ndarray
    #: What the change in interest rates costs on the debt that is there anyway.
    interest_on_existing_debt: np.ndarray
    interest_on_added_debt: np.ndarray


def _first_year(proposal: Proposal) -> int | None:
    """The first year in which the proposal moves money or work."""
    moved = (np.abs(proposal.deficit) > 1e-9) | (np.abs(proposal.demand) > 1e-9)
    moved |= (np.abs(proposal.hours) > 1e-12) | (np.abs(proposal.output) > 1e-12)
    return int(np.argmax(moved)) if moved.any() else None


def _by_quarter(amounts: np.ndarray, first: int) -> np.ndarray:
    """Yearly amounts by fiscal quarter. The first year's fall in its last three quarters."""
    flow = np.repeat(amounts / 4.0, 4)
    flow[4 * first] = 0.0
    flow[4 * first + 1 : 4 * first + 4] = amounts[first] / 3.0
    return flow


def _yearly(quarters: np.ndarray, years: int) -> np.ndarray:
    return quarters[: 4 * years].reshape(years, 4).mean(axis=1)


def _demand_effect(proposal: Proposal, gdp: np.ndarray, first: int) -> np.ndarray:
    """Step 1: the change in output that demand makes, in percent, by quarter of ``gdp``."""
    spent = _by_quarter(proposal.demand, first)
    spent = np.concatenate([spent, np.full(len(gdp) - len(spent), spent[-1])])
    dollars = np.convolve(spent, output_by_quarter())[: len(gdp)]
    # January of the first year is the second quarter of that fiscal year.
    since = (np.arange(len(gdp)) - (4 * first + 1)) // 4
    weights = np.append(demand_weights(), 0.0)
    counts = np.where(since < 0, 0.0, weights[np.clip(since, 0, len(weights) - 1)])
    return 100.0 * dollars * counts / (gdp / 4.0)


def in_steps(lasting: np.ndarray) -> np.ndarray:
    """Step 2: a lasting change in hours as people get to it, a third of it in each year."""
    years = int(published("work_years"))
    return np.convolve(lasting, np.full(years, 1.0 / years))[: len(lasting)]


def _hours_by_quarter(hours: np.ndarray, quarters: int) -> np.ndarray:
    """Calendar years by fiscal quarter. The first quarter belongs to the year before."""
    calendar = np.minimum((np.arange(quarters) - 1) // 4, len(hours) - 1)
    return np.where(calendar < 0, 0.0, hours[calendar])


def _interest_rates(
    debt_ratio: np.ndarray, unemployment: np.ndarray, hours: np.ndarray, quarters: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Step 3: the federal funds rate, the 3-month bill and the 10-year rate, in points."""
    asked_for = (
        published("normal_rate_from_debt") * debt_ratio
        + rate_from_hours() * hours
        - published("funds_rate_from_unemployment") * unemployment
    )
    step = published("funds_rate_step")
    funds = np.zeros(len(asked_for))
    rate = 0.0
    for quarter, asked in enumerate(asked_for):
        rate += step * (asked - rate)
        funds[quarter] = rate
    bill = published("bill_from_funds_rate") * funds
    total = np.concatenate([[0.0], np.cumsum(bill)])
    ahead = 4 * YEARS_AHEAD
    expected = (total[ahead : ahead + quarters] - total[:quarters]) / ahead
    long_rate = expected + published("long_rate_from_debt") * debt_ratio[:quarters]
    return funds[:quarters], bill[:quarters], long_rate


def _capital_stock(investment: np.ndarray, growth: float) -> np.ndarray:
    """Step 4: capital in percent, on average over each year.

    A year's investment replaces what wears out and adds what growth asks for, so capital
    closes that share of its distance to investment.
    """
    from .supply_channel import yearly_wear

    share = growth + yearly_wear()
    at_end = np.zeros(len(investment) + 1)
    for year, change in enumerate(investment):
        at_end[year + 1] = at_end[year] + share * (change - at_end[year])
    return (at_end[1:] + at_end[:-1]) / 2.0


def _cost_of_new_rates(rates: np.ndarray, debt: np.ndarray) -> np.ndarray:
    """What a change in interest rates costs on the average ``debt`` of each year."""
    steps = np.diff(rates, prepend=0.0) / 100.0
    share = refinanced_since()
    share = np.concatenate([share, np.full(max(0, len(rates) - len(share)), share[-1])])
    paid = np.convolve(steps, share)[: len(rates)]
    return paid * debt


def _interest_on(flow: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Interest by quarter on debt that grows by ``flow`` and by the interest, and the debt."""
    rate = worked_out("interest_on_added_debt") / 100.0 / 4.0
    interest, debt = np.zeros(len(flow)), np.zeros(len(flow))
    owed = 0.0
    for quarter, added in enumerate(flow):
        interest[quarter] = rate * (owed + added / 2.0)
        owed += added + interest[quarter]
        debt[quarter] = owed
    return interest, debt


def interest_on_yearly(deficit: np.ndarray) -> np.ndarray:
    """Interest by fiscal year on yearly amounts that start in January of the first one."""
    first = int(np.argmax(np.abs(deficit) > 1e-9))
    return 4.0 * _yearly(_interest_on(_by_quarter(deficit, first))[0], len(deficit))


#: What CBO's estimate for the tariffs does not break out. These come back as not a number.
_NOT_IN_AN_OWN_ESTIMATE = (
    "output_from_demand",
    "output_from_work",
    "output_from_capital",
    "hours",
    "capital",
    "investment",
    "unemployment",
    "jobs",
    "funds_rate",
    "long_rate",
)


def work_through(economy: Economy, proposal: Proposal) -> Feedback:
    """The five steps for one proposal, or CBO's own estimate in its place where there is one."""
    years = len(economy.gdp)
    first = _first_year(proposal)
    nothing = np.zeros(years)
    if first is None:
        return Feedback(*[nothing.copy() for _ in Feedback._fields])

    quarters, all_quarters = 4 * years, 4 * (years + YEARS_AHEAD)
    own = proposal.own_estimate
    # Past the score, GDP goes on growing as it did in the last year.
    later = economy.gdp[-1] * (economy.gdp[-1] / economy.gdp[-2]) ** np.arange(1, YEARS_AHEAD + 1)
    gdp = np.repeat(np.concatenate([economy.gdp, later]), 4)
    year_ends = np.concatenate([[economy.opening_debt], economy.debt])
    debt = np.interp(np.arange(1, quarters + 1) / 4.0, np.arange(years + 1), year_ends)
    average_debt = (year_ends[1:] + year_ends[:-1]) / 2.0

    if own is None:
        demand = _demand_effect(proposal, gdp, first)
        hours = _hours_by_quarter(proposal.hours, all_quarters)
        channel = np.repeat(proposal.output, 4)
    else:
        demand, hours = np.zeros(all_quarters), np.zeros(all_quarters)
        channel = np.repeat(own.output, 4)
    unemployment = worked_out("unemployment_from_output") * demand
    from_work = published("output_from_hours") * hours[:quarters]
    score = _by_quarter(proposal.deficit, first)

    long_rate, bill = np.zeros(quarters), np.zeros(quarters)
    for _ in range(_MOST_ROUNDS):
        investment = published("investment_from_long_rate") * _yearly(long_rate, years)
        if own is not None or proposal.capital_is_in_output:
            investment = nothing.copy()
        capital = _capital_stock(investment, economy.growth)
        if own is None:
            from_capital = published("output_from_capital") * np.repeat(capital, 4)
            output = demand[:quarters] + from_work + from_capital + channel
            revenue = feedback_per_dollar() * output / 100.0 * gdp[:quarters] / 4.0
            existing = _cost_of_new_rates(_yearly((bill + long_rate) / 2.0, years), average_debt)
        else:
            from_capital, output = np.zeros(quarters), channel
            revenue, existing = np.repeat(own.feedback / 4.0, 4), nothing.copy()
        interest, added = _interest_on(score - revenue + np.repeat(existing / 4.0, 4))
        ratio = 100.0 * (
            (debt + added) / (gdp[:quarters] * (1.0 + output / 100.0)) - debt / gdp[:quarters]
        )
        ratio = np.concatenate([ratio, np.full(all_quarters - quarters, ratio[-1])])
        funds, bill, next_long_rate = _interest_rates(ratio, unemployment, hours, quarters)
        settled = np.max(np.abs(next_long_rate - long_rate)) < 1e-12
        long_rate = next_long_rate
        if settled:
            break
    else:
        raise RuntimeError("interest rates and debt did not settle")

    total_hours = _yearly(hours, years)
    without_work = _yearly(unemployment, years)
    from_channel = np.zeros(quarters) if own is not None else channel
    answer = Feedback(
        output=_yearly(output, years),
        output_from_demand=_yearly(demand, years),
        output_from_work=_yearly(from_work, years),
        output_from_capital=_yearly(from_capital, years),
        hours=total_hours,
        capital=capital,
        investment=investment,
        unemployment=without_work,
        jobs=(
            -without_work / 100.0 * economy.labor_force
            + published("jobs_from_hours") * total_hours / 100.0 * economy.employment
        ),
        funds_rate=_yearly(funds, years),
        long_rate=_yearly(long_rate, years),
        revenue=4.0 * _yearly(revenue, years),
        revenue_from_own_channel=(
            feedback_per_dollar() * _yearly(from_channel, years) / 100.0 * economy.gdp
        ),
        interest_on_existing_debt=existing,
        interest_on_added_debt=4.0 * _yearly(interest, years),
    )
    if own is None:
        return answer
    return answer._replace(**dict.fromkeys(_NOT_IN_AN_OWN_ESTIMATE, np.full(years, np.nan)))


@cache
def _tariff_feedback_per_dollar() -> float:
    """What a dollar of output lost to tariffs costs the budget, by CBO's estimate of 2025."""
    from .cbo_baseline_data import economic_tables

    gdp = economic_tables()[_TARIFF_EDITION]["nominal_gdp"]
    years = int(published("tariffs_years"))
    lost = sum(
        -published("tariffs_output") / 100.0 * year / years * gdp[_TARIFF_FIRST_YEAR + year - 1]
        for year in range(1, years + 1)
    )
    return published("tariffs_economy") / lost


def tariff_estimate(deficit: np.ndarray, gdp: np.ndarray) -> OwnEstimate:
    """CBO's estimate for the tariffs of 2025, in proportion to the yearly amounts here.

    Output falls evenly over the eleven years, so each year's average amount takes the same
    part of the loss. ``deficit`` is minus for a tariff that raises money.
    """
    years = published("tariffs_years")
    average = published("tariffs_primary_saving") / years
    output = published("tariffs_output") / years * np.cumsum(-np.asarray(deficit) / average)
    return OwnEstimate(output, _tariff_feedback_per_dollar() * output / 100.0 * gdp)


__all__ = [
    "PUBLISHED_FILE",
    "WORKED_OUT_FILE",
    "Economy",
    "Feedback",
    "OwnEstimate",
    "Proposal",
    "demand_weights",
    "economy_of",
    "feedback_by_rule",
    "feedback_per_dollar",
    "in_steps",
    "interest_on_yearly",
    "output_by_quarter",
    "people",
    "published",
    "rate_from_hours",
    "refinanced_since",
    "tariff_estimate",
    "work_through",
    "worked_out",
]
