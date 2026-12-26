"""
Finding the long run, and the path that leads there.

**The long run.** For any capital stock the firm sets prices, the budget sets the tax on
wages, and households decide how much they want to hold. A long run is a capital stock at
which that equals the capital stock plus the government's debt. The search tries a wide
range of capital stocks at once and then closes in on each place where households stop
wanting to hold more than there is.

**The path.** A reform starts in the first year without warning, and from then on everyone
knows the prices and taxes to come. The search guesses a path for the capital stock, lets
every generation plan against the prices it implies, and moves the guess halfway toward
what they would hold, until the two agree.

Every dollar has to go somewhere. ``unexplained_output`` is output less spending,
government purchases and investment, and the tests hold it below a millionth of GDP in
the long run and in every year of a path.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np

from .government import Economy, economy_at
from .household import LifePlans, consumption_equivalent, plan_lives
from .parameters import FIRST_AGE, FiscalSettings, OLGParameters

logger = logging.getLogger(__name__)

#: Capital per unit of work: the range searched for a long run, and the number of points.
_SEARCH_RANGE = (0.01, 100.0)
_SEARCH_POINTS = 120

#: Years added after the reported ones, so that the economy has settled by the end.
_YEARS_TO_SETTLE = 120
#: Largest gap allowed between the guessed and the implied capital stock in a reported
#: year, as a share of it.
_TOLERANCE = 1e-9
_MAX_ROUNDS = 500


class NoLongRunError(ValueError):
    """No capital stock lets people live off what the settings leave them."""


@dataclass
class SteadyState:
    """
    The economy in the long run, when nothing changes any more.

    Amounts are in the model's own units, for every person aged 21 and with the growth of
    wages taken out. Only ratios and changes mean something.
    """

    K: float
    L: float
    Y: float
    r: float
    w: float
    #: The general tax on wages that balances the budget, payroll tax not included.
    tau_l: float
    tau_k: float
    tau_ss: float
    ss_benefit: float
    debt: float
    gov_spending: float
    total_revenue: float
    ss_outlays: float
    consumption: float
    investment: float
    #: One person's spending, savings at the start of the year, and taxes less benefits, by
    #: age from 21.
    consumption_path: np.ndarray
    assets_path: np.ndarray
    net_taxes_path: np.ndarray

    @property
    def capital_output_ratio(self) -> float:
        return self.K / self.Y

    @property
    def debt_gdp(self) -> float:
        return self.debt / self.Y

    @property
    def labor_share(self) -> float:
        return self.w * self.L / self.Y

    @property
    def wage_tax_total(self) -> float:
        """Both taxes on wages: the general one and the payroll tax."""
        return self.tau_l + self.tau_ss

    @property
    def unexplained_output(self) -> float:
        """Output that nobody spends, buys or invests, as a share of GDP."""
        return (self.Y - self.consumption - self.gov_spending - self.investment) / self.Y


@dataclass
class TransitionPath:
    """
    The economy in each year after a reform, and what the reform does to each generation.

    Amounts are in the units of ``SteadyState``, so a path without a reform is flat.
    """

    years: np.ndarray
    K_path: np.ndarray
    L_path: np.ndarray
    Y_path: np.ndarray
    r_path: np.ndarray
    w_path: np.ndarray
    tau_l_path: np.ndarray
    debt_path: np.ndarray
    consumption_path: np.ndarray
    gov_spending_path: np.ndarray
    investment_path: np.ndarray

    #: Every generation that lives in one of these years, oldest first: its year of birth,
    #: and what the reform is worth to it, in percent of its spending in each year it has left.
    cohort_birth_years: np.ndarray
    cohort_welfare_pct: np.ndarray

    #: The plan of every generation, and the year of the path in which the plan starts.
    plans: LifePlans = field(repr=False)
    plan_start: np.ndarray = field(repr=False)

    iterations: int
    converged: bool
    #: People know the prices to come from the day the reform starts.
    expectations: str = "perfect_foresight"

    @property
    def unexplained_output(self) -> np.ndarray:
        """Output that nobody spends, buys or invests, as a share of GDP in each year."""
        used = self.consumption_path + self.gov_spending_path + self.investment_path
        return (self.Y_path - used) / self.Y_path


class OLGSolver:
    """Finds long runs and paths for one set of inputs."""

    def __init__(self, params: OLGParameters):
        self.params = params

    # ------------------------------------------------------------------
    # The long run
    # ------------------------------------------------------------------

    def _live_forever_at(
        self, settings: FiscalSettings, capital: np.ndarray, debt: float | None
    ) -> tuple[Economy, LifePlans]:
        """The economy at each capital stock, and the life a person would plan if it stayed there."""
        economy = economy_at(self.params, settings, capital, debt)
        one_each = np.arange(capital.size)
        with np.errstate(all="ignore"):  # Capital stocks nobody could live at are sorted out below.
            plans = plan_lives(
                self.params,
                economy,
                met=np.repeat(one_each[:, None], self.params.n_cohorts, axis=1),
                first_stage=np.zeros_like(one_each),
                savings=np.zeros(capital.size),
            )
        return economy, plans

    def unmet_savings(
        self, settings: FiscalSettings, capital: np.ndarray, debt: float | None = None
    ) -> np.ndarray:
        """What people want to hold beyond the capital stock and the debt. NaN where no life works."""
        economy, plans = self._live_forever_at(settings, capital, debt)
        possible = (
            (plans.resources > 0) & (economy.wage_tax_total < 1.0) & (economy.gross_return > 0)
        )
        wanted = plans.savings @ self.params.cohort_sizes
        return np.where(possible, wanted - capital - economy.debt, np.nan)

    def long_run_capital(
        self, settings: FiscalSettings | None = None, debt: float | None = None
    ) -> list[float]:
        """
        Every long run, the one with the least capital first.

        A long run is a capital stock below which people want to hold more than there is, and
        above which they want to hold less. ``debt`` is as in ``government.economy_at``.
        """
        settings = settings or self.params.settings
        tried = self.params.labor * np.geomspace(*_SEARCH_RANGE, _SEARCH_POINTS)
        unmet = self.unmet_savings(settings, tried, debt)

        found = []
        for i in np.flatnonzero((unmet[:-1] > 0) & (unmet[1:] <= 0)):
            low, high = tried[i], tried[i + 1]
            for _ in range(60):
                middle = 0.5 * (low + high)
                if self.unmet_savings(settings, np.array([middle]), debt)[0] > 0:
                    low = middle
                else:
                    high = middle
            found.append(float(0.5 * (low + high)))
        return found

    def solve_steady_state(
        self, settings: FiscalSettings | None = None, debt: float | None = None
    ) -> SteadyState:
        """
        The long run under the given settings.

        Leave ``debt`` out for the starting point, where it is a share of the model's own GDP.
        For a reform pass the debt of the starting point, which the budget holds on to. With
        more than one long run this would be the one with the most capital.

        Raises ``NoLongRunError`` when there is none.
        """
        p = self.params
        settings = settings or p.settings
        candidates = self.long_run_capital(settings, debt)
        if not candidates:
            raise NoLongRunError("I found no long run for these settings.")

        economy, plans = self._live_forever_at(settings, np.array(candidates[-1:]), debt)
        capital = candidates[-1]
        return SteadyState(
            K=capital,
            L=p.labor,
            Y=float(economy.output[0]),
            r=float(economy.interest_rate[0]),
            w=float(economy.wage[0]),
            tau_l=float(economy.wage_tax[0]),
            tau_k=settings.capital_tax,
            tau_ss=settings.payroll_tax,
            ss_benefit=float(economy.benefit[0]),
            debt=float(economy.debt[0]),
            gov_spending=float(economy.purchases[0]),
            total_revenue=float(economy.revenue[0]),
            ss_outlays=float(economy.benefits_paid[0]),
            consumption=float(plans.spending[0] @ p.cohort_sizes),
            investment=(p.growth_factor - 1.0 + p.delta) * capital,
            consumption_path=plans.spending[0],
            assets_path=plans.savings[0],
            net_taxes_path=plans.net_taxes[0],
        )

    # ------------------------------------------------------------------
    # The path
    # ------------------------------------------------------------------

    def solve_transition(
        self,
        start: SteadyState,
        end: SteadyState,
        settings: FiscalSettings,
        start_year: int = 2026,
    ) -> TransitionPath:
        """
        The path from ``start`` to ``end`` when ``settings`` apply from the first year on.

        The capital stock of the first year and what everyone has saved are the ones from
        before the reform. The debt stays at its starting level.
        """
        p = self.params
        ages, shown = p.n_cohorts, p.transition_years
        horizon = shown + _YEARS_TO_SETTLE

        # Generations, oldest first: the ones alive at the start, then a new one each year.
        plan_start = np.concatenate([np.zeros(ages, dtype=int), np.arange(1, horizon)])
        first_stage = np.concatenate([np.arange(ages)[::-1], np.zeros(horizon - 1, dtype=int)])
        savings = np.concatenate([start.assets_path[::-1], np.zeros(horizon - 1)])

        # The year in which each part of a plan falls. After the horizon nothing changes.
        year = plan_start[:, None] + np.arange(ages)
        met = np.minimum(year, horizon - 1)
        stage = first_stage[:, None] + np.arange(ages)
        counted = (stage < ages) & (year < horizon)
        people = p.cohort_sizes[stage[counted]]

        def by_year(amounts: np.ndarray) -> np.ndarray:
            """Add up what one person has or does over everyone alive in each year."""
            return np.bincount(
                year[counted], weights=amounts[counted] * people, minlength=horizon
            )

        first_guess = min(40, shown)
        capital = np.full(horizon, end.K)
        capital[: first_guess + 1] = np.linspace(start.K, end.K, first_guess + 1)

        implied = capital
        rounds, agreed = 0, False
        while not agreed and rounds < _MAX_ROUNDS:
            rounds += 1
            capital = 0.5 * (capital + implied)
            economy = economy_at(p, settings, capital, start.debt)
            plans = plan_lives(p, economy, met, first_stage, savings)
            implied = by_year(plans.savings) - start.debt
            implied[0] = start.K
            gap = np.max(np.abs(implied[:shown] / capital[:shown] - 1.0))
            agreed = bool(gap < _TOLERANCE)

        converged = agreed and bool(np.all(plans.resources > 0))
        if not converged:
            logger.warning("No path to the new long run after %d rounds.", rounds)

        # What each generation would have spent without the reform, at the same ages.
        without = start.consumption_path[np.minimum(stage, ages - 1)]
        wage_growth = (1.0 + p.wage_growth) ** np.arange(ages)
        with np.errstate(all="ignore"):
            welfare = consumption_equivalent(
                plans.spending * wage_growth, without * wage_growth, p.sigma, p.beta, plans.alive
            )

        in_view = plan_start < shown
        return TransitionPath(
            years=np.arange(start_year, start_year + shown),
            K_path=capital[:shown],
            L_path=np.full(shown, p.labor),
            Y_path=economy.output[:shown],
            r_path=economy.interest_rate[:shown],
            w_path=economy.wage[:shown],
            tau_l_path=economy.wage_tax[:shown],
            debt_path=economy.debt[:shown],
            consumption_path=by_year(plans.spending)[:shown],
            gov_spending_path=economy.purchases[:shown],
            investment_path=(
                p.growth_factor * capital[1 : shown + 1] - (1.0 - p.delta) * capital[:shown]
            ),
            cohort_birth_years=(start_year - FIRST_AGE + plan_start - first_stage)[in_view],
            cohort_welfare_pct=100.0 * welfare[in_view],
            plans=plans,
            plan_start=plan_start,
            iterations=rounds,
            converged=converged,
        )
