"""
What each generation spends, saves and pays in taxes over the years it has left.

A generation chooses its spending c in each remaining year to make

    Σ β^k · c_k^(1−σ) / (1−σ)

as large as it can. It starts with the savings it has, earns wages until 65 and receives a
benefit after, pays taxes on wages and on the return on its savings, and dies with nothing
left. It knows what prices, taxes and benefits will be. The best plan lets spending grow by
a factor of (β · R)^(1/σ) a year, where R is one plus the return after tax, and starts at
the level that uses up the generation's lifetime resources.

The same planner serves the long run, where prices never change, and the path after a
reform, where each generation meets a different sequence of them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .government import Economy
from .parameters import OLGParameters


@dataclass(frozen=True)
class LifePlans:
    """
    The plans of several generations: one row for each, and one column for each year ahead.

    Amounts are for one person, divided by the growth of wages since the plan began. Years
    after death hold zeros.
    """

    #: Age less 21 in each year of the plan, and whether the generation is still alive.
    stage: np.ndarray
    alive: np.ndarray
    spending: np.ndarray
    #: Savings at the start of the year.
    savings: np.ndarray
    #: Taxes on wages and on capital income, less the benefit received.
    net_taxes: np.ndarray
    #: One figure for each generation: its savings now plus the present value of all later
    #: income after tax. A plan works only if this is above zero.
    resources: np.ndarray


def plan_lives(
    params: OLGParameters,
    economy: Economy,
    met: np.ndarray,
    first_stage: np.ndarray,
    savings: np.ndarray,
) -> LifePlans:
    """
    The best plan of each generation, given the prices and taxes it will meet.

    Parameters
    ----------
    economy : Economy
        Prices and taxes in each of several years, or in each of several long runs.
    met : integer array of (generations, years ahead)
        Which entry of ``economy`` a generation lives in, in each year of its plan.
    first_stage : integer array of (generations,)
        Age less 21 in the first year of each plan.
    savings : array of (generations,)
        Savings of one person at the start of the first year.
    """
    years = np.arange(met.shape[1])
    stage = np.asarray(first_stage)[:, None] + years
    alive = stage < params.n_cohorts

    earnings_by_stage = np.zeros(params.n_cohorts)
    earnings_by_stage[: params.retirement_age_cohort] = params.earnings_profile
    earnings = np.where(
        alive, economy.wage[met] * earnings_by_stage[np.minimum(stage, params.n_cohorts - 1)], 0.0
    )
    benefit = np.where(alive & (stage >= params.retirement_age_cohort), economy.benefit[met], 0.0)
    wage_tax = economy.wage_tax_total[met]
    gross_return = economy.gross_return[met]

    # Amounts grow with wages, and a dollar at the end of a year is worth ``price`` at the
    # start of the plan. ``shape`` is spending in each year against the first.
    wage_growth = (1.0 + params.wage_growth) ** years
    income = ((1.0 - wage_tax) * earnings + benefit) * wage_growth
    price = 1.0 / np.cumprod(gross_return, axis=1)
    shape = np.ones_like(price)
    shape[:, 1:] = np.cumprod((params.beta * gross_return[:, 1:]) ** (1.0 / params.sigma), axis=1)
    shape = np.where(alive, shape, 0.0)

    resources = np.asarray(savings, dtype=float) + (income * price).sum(axis=1)
    spending = shape * (resources / (shape * price).sum(axis=1))[:, None]

    # Savings at the start of a year are what later spending needs beyond later income.
    needed = np.cumsum(((spending - income) * price)[:, ::-1], axis=1)[:, ::-1]
    price_at_start = np.ones_like(price)
    price_at_start[:, 1:] = price[:, :-1]
    held = np.where(alive, needed / price_at_start, 0.0) / wage_growth

    on_capital_income = economy.settings.capital_tax * economy.interest_rate[met] * held
    return LifePlans(
        stage=stage,
        alive=alive,
        spending=spending / wage_growth,
        savings=held,
        net_taxes=wage_tax * earnings + on_capital_income - benefit,
        resources=resources,
    )


def lifetime_utility(
    spending: np.ndarray, sigma: float, beta: float, alive: np.ndarray | None = None
) -> np.ndarray:
    """
    Σ β^k · c_k^(1−σ) / (1−σ) along the last axis, or Σ β^k · log(c_k) when σ is 1.

    ``alive`` leaves out the years after death.
    """
    spending = np.asarray(spending, dtype=float)
    weights = beta ** np.arange(spending.shape[-1], dtype=float)
    if alive is not None:
        weights = np.where(alive, weights, 0.0)
        spending = np.where(alive, spending, 1.0)
    if sigma == 1.0:
        return (weights * np.log(spending)).sum(axis=-1)
    return (weights * spending ** (1.0 - sigma)).sum(axis=-1) / (1.0 - sigma)


def consumption_equivalent(
    reform_spending: np.ndarray,
    baseline_spending: np.ndarray,
    sigma: float,
    beta: float,
    alive: np.ndarray | None = None,
) -> np.ndarray:
    """
    The change in every year's baseline spending that would be worth as much as the reform.

    A fraction: 0.01 means that the reform is as good as spending 1% more in every
    remaining year.
    """
    reform = lifetime_utility(reform_spending, sigma, beta, alive)
    baseline = lifetime_utility(baseline_spending, sigma, beta, alive)
    if sigma == 1.0:
        weights = lifetime_utility(
            np.full_like(baseline_spending, np.e, dtype=float), 1.0, beta, alive
        )
        return np.exp((reform - baseline) / weights) - 1.0
    return (reform / baseline) ** (1.0 / (1.0 - sigma)) - 1.0
