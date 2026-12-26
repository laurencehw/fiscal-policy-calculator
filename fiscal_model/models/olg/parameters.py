"""
What goes into the generational model, and where each number comes from.

The model has 55 generations, one for each age from 21 to 75. People work until 65, live
to 75 for certain, leave nothing behind and spread their spending over the years they have
left. One firm hires their work and their savings. The government taxes wages and capital
income, buys goods, pays Social Security benefits and owes a debt that households hold.

One input is set to a target: the discount factor, so that the capital stock is 3.0 times
GDP (``calibration.calibrate_beta``). The others are read from a source or assumed, and
each says which. ``docs/METHODOLOGY.md`` has them in one table.

The return on capital is a result and not an input. With capital at 3.0 times GDP, a
capital share of 0.35 and depreciation of 5% it is 0.35 / 3.0 - 0.05 = 6.67% a year.

Reference
---------
Auerbach, A. J. and Kotlikoff, L. J. (1987). *Dynamic Fiscal Policy*. Cambridge
University Press.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

import numpy as np

#: Age of the youngest generation in the model.
FIRST_AGE = 21

#: The names a reform may use, and the setting each one moves.
REFORM_SETTINGS = {
    "tau_k": "capital_tax",
    "tau_ss": "payroll_tax",
    "ss_replacement_rate": "replacement_rate",
}


@dataclass(frozen=True)
class FiscalSettings:
    """
    The three rates that a reform can move, each as a fraction.

    The general tax on wages is not among them. It is whatever keeps the budget in balance
    (``government.economy_at``).
    """

    capital_tax: float
    payroll_tax: float
    replacement_rate: float


def default_earnings_profile(working_years: int) -> np.ndarray:
    """
    What an hour of work earns at each age, with the average over working ages at 1.

    Assumption: a curve that peaks at 47. Against the median weekly earnings of full-time
    workers in the third quarter of 2026 (BLS, from the Current Population Survey) it is
    about 20% high at ages 21 to 24, within 2% from 25 to 54 and 5% low from 55 to 64.
    """
    ages = FIRST_AGE + np.arange(working_years, dtype=float)
    curve = np.clip(1.0 - 0.00055 * (ages - 47.0) ** 2, 0.30, 1.20)
    return curve / curve.mean()


@dataclass(frozen=True, eq=False)
class OLGParameters:
    """
    Every input of the model. Rates and shares are fractions, and growth is per year.

    The object can't be changed once it is made, because a model keeps the starting point
    it worked out from it. Use ``dataclasses.replace`` for a copy with other values. A copy
    with another retirement age also needs ``earnings_profile=None``, so that the curve is
    drawn again for the new working life.
    """

    # --- People ---------------------------------------------------------------------
    #: Generations alive at once: ages 21 to 75.
    n_cohorts: int = 55
    #: Years of work: ages 21 to 64. Benefits start at 65.
    retirement_age_cohort: int = 44
    #: Growth of the population. Assumption, about twice the 0.24% a year that the Social
    #: Security actuaries expect from 2025 to 2055 (2026 Trustees Report, Table V.A3).
    pop_growth: float = 0.005
    #: Growth of wages and output per worker. Assumption. With the population it makes the
    #: economy grow 2.0% a year, where CBO (February 2026) has potential GDP growing 2.1%
    #: a year to 2030 and 1.8% a year after.
    wage_growth: float = 0.015

    # --- What people want -----------------------------------------------------------
    #: Discount factor: the weight of a year's spending against the year before. Set so
    #: that capital is 3.0 times GDP; ``calibrate_beta`` works it out again. It is above 1
    #: because people here know that they live to 75, leave nothing behind and see their
    #: wages grow, so they save as much as Americans do only if later years weigh heavily.
    beta: float = 1.0186
    #: How strongly people resist uneven spending. The higher it is, the less they shift
    #: spending between years when the return changes. Assumption, and the one that matters
    #: most for the size of the effect on GDP.
    sigma: float = 1.5

    # --- Production -----------------------------------------------------------------
    #: Capital's share of output, the same as ``constants.CAPITAL_SHARE``.
    alpha: float = 0.350
    #: Depreciation of the capital stock. BEA's figure is about 5.5% of the stock at the
    #: start of the year. The corporate capital channel reads this value too.
    delta: float = 0.050
    #: Level of productivity. It only sets the unit that the model counts in.
    tfp: float = 1.0

    # --- Government -----------------------------------------------------------------
    #: Tax on capital income, corporate and individual together. Assumption. CBO puts the
    #: marginal federal rate on new investment at 12% in 2026 and 14% in 2036 (publication
    #: 53724). Trabandt and Uhlig (NBER working paper 15343) have an average of 36% for
    #: 1995 to 2007, all governments together.
    capital_tax_rate: float = 0.300
    #: Social Security payroll tax, employee and employer shares together (26 U.S.C. 3101
    #: and 3111).
    ss_payroll_rate: float = 0.124
    #: Benefit as a share of the average wage. A medium earner who retires at 67 gets
    #: about 40% of career-average earnings (2026 Trustees Report, Table V.C7).
    ss_replacement_rate: float = 0.400
    #: What federal, state and local government buy, as a share of GDP: 17.4% in 2025 (BEA).
    gov_spending_gdp: float = 0.175
    #: Federal debt held by the public as a share of GDP. CBO (February 2026) has 99.5% at
    #: the end of fiscal 2025.
    initial_debt_gdp: float = 0.990

    # --- The path after a reform ------------------------------------------------------
    #: Years of the path that are reported.
    transition_years: int = 75

    #: Earnings by age, one value for each year of work. ``None`` draws the default curve.
    earnings_profile: np.ndarray | None = None

    def __post_init__(self) -> None:
        if not 1 <= self.retirement_age_cohort < self.n_cohorts:
            raise ValueError("People must work for at least one year and retire for at least one.")
        profile = (
            default_earnings_profile(self.retirement_age_cohort)
            if self.earnings_profile is None
            else np.asarray(self.earnings_profile, dtype=float)
        )
        if profile.shape != (self.retirement_age_cohort,):
            raise ValueError(
                f"earnings_profile needs one value for each of the {self.retirement_age_cohort} "
                f"years of work and has shape {profile.shape}."
            )
        object.__setattr__(self, "earnings_profile", profile)

    # --- Derived quantities -----------------------------------------------------------

    @property
    def cohort_sizes(self) -> np.ndarray:
        """People at each age for every person aged 21."""
        return (1.0 + self.pop_growth) ** -np.arange(self.n_cohorts, dtype=float)

    @property
    def labor(self) -> float:
        """Work done in a year, weighted by what it earns. Hours are fixed by age."""
        return float(self.cohort_sizes[: self.retirement_age_cohort] @ self.earnings_profile)

    @property
    def retirees(self) -> float:
        """People who receive a benefit, for every person aged 21."""
        return float(self.cohort_sizes[self.retirement_age_cohort :].sum())

    @property
    def growth_factor(self) -> float:
        """How much larger the whole economy is each year when nothing changes."""
        return (1.0 + self.pop_growth) * (1.0 + self.wage_growth)

    # --- Reforms ----------------------------------------------------------------------

    @property
    def settings(self) -> FiscalSettings:
        """The three rates before any reform."""
        return FiscalSettings(
            capital_tax=self.capital_tax_rate,
            payroll_tax=self.ss_payroll_rate,
            replacement_rate=self.ss_replacement_rate,
        )

    def reformed_settings(self, reform: Mapping[str, float] | None = None) -> FiscalSettings:
        """
        The three rates after a reform such as ``{"tau_k": 0.35}``.

        Raises ``ValueError`` for a name the model can't move. ``tau_l`` is one of them: the
        general tax on wages is what balances the budget, so it is a result.
        """
        changes: dict[str, float] = {}
        for name, value in (reform or {}).items():
            if name == "tau_l":
                raise ValueError(
                    "tau_l can't be set: the general tax on wages is the one that balances the budget."
                )
            if name not in REFORM_SETTINGS:
                raise ValueError(f"Unknown reform setting {name!r}. Use one of {sorted(REFORM_SETTINGS)}.")
            changes[REFORM_SETTINGS[name]] = float(value)
        return replace(self.settings, **changes)
