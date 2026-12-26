"""
Who pays: the taxes each generation alive today still has to pay, less the benefits it will get.

For every age alive when a reform starts, the account adds up the taxes on wages and on
capital income that a person will pay for the rest of life, takes off the Social Security
benefits, and discounts each year to the first one. The account with the reform and the
one without it are discounted at the same return, the one from before the reform, so the
difference between them is a difference in taxes and benefits.

With the reform, each generation is followed along the path. It starts from the savings it
has when the reform begins and meets the prices and taxes of each later year. Without the
reform nothing changes.

References
----------
Auerbach, A. J., Gokhale, J. and Kotlikoff, L. J. (1991). "Generational Accounts: A
Meaningful Alternative to Deficit Accounting." *Tax Policy and the Economy* 5, 55-110.

Auerbach, A. J., Gokhale, J. and Kotlikoff, L. J. (1994). "Generational Accounting: A
Meaningful Way to Evaluate Fiscal Policy." *Journal of Economic Perspectives* 8(1), 73-94.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .parameters import FIRST_AGE, OLGParameters
from .solver import SteadyState, TransitionPath


@dataclass
class GenerationalAccounts:
    """
    Taxes less benefits over the rest of life, by age when the reform starts.

    Amounts are in the model's own units. ``to_pct_lifetime_earnings`` turns them into a
    share of what a new worker earns over a lifetime, which is the form to report.
    """

    #: One entry for each age, from 21.
    lifetime_burden_baseline: np.ndarray
    lifetime_burden_reform: np.ndarray
    cohort_sizes: np.ndarray
    discount_rate: float
    #: What a person aged 21 earns over a lifetime before tax, in the same units.
    baseline_lifetime_earnings_pv: float

    @property
    def burden_change(self) -> np.ndarray:
        """Change in each account. Above zero, the generation pays more."""
        return self.lifetime_burden_reform - self.lifetime_burden_baseline

    @property
    def newborn_burden_baseline(self) -> float:
        """Account of a person aged 21 without the reform."""
        return float(self.lifetime_burden_baseline[0])

    @property
    def newborn_burden_reform(self) -> float:
        """Account of a person aged 21 with the reform."""
        return float(self.lifetime_burden_reform[0])

    @property
    def newborn_burden_change(self) -> float:
        """Change in the account of a person aged 21."""
        return self.newborn_burden_reform - self.newborn_burden_baseline

    @property
    def generational_imbalance(self) -> float:
        """Change in the account of a person aged 21, as a fraction of its size without the reform."""
        size = abs(self.newborn_burden_baseline)
        return self.newborn_burden_change / size if size > 1e-10 else 0.0

    def to_pct_lifetime_earnings(self, value: float) -> float:
        """An amount as a percentage of a new worker's lifetime earnings."""
        return value / self.baseline_lifetime_earnings_pv * 100.0

    def weighted_burden_change(self) -> float:
        """Average change over everyone alive when the reform starts, each person counted once."""
        return float(np.average(self.burden_change, weights=self.cohort_sizes))

    def to_dataframe(self, start_age: int = FIRST_AGE) -> pd.DataFrame:
        """One row for each age alive when the reform starts."""
        count = len(self.lifetime_burden_baseline)
        share = 100.0 / self.baseline_lifetime_earnings_pv
        return pd.DataFrame(
            {
                "age": np.arange(start_age, start_age + count),
                "cohort_index": np.arange(count),
                "baseline_burden": self.lifetime_burden_baseline,
                "reform_burden": self.lifetime_burden_reform,
                "burden_change": self.burden_change,
                "cohort_size": self.cohort_sizes,
                "baseline_pct_earnings": self.lifetime_burden_baseline * share,
                "reform_pct_earnings": self.lifetime_burden_reform * share,
                "change_pct_earnings": self.burden_change * share,
            }
        )


def generational_accounts(
    params: OLGParameters, start: SteadyState, path: TransitionPath
) -> GenerationalAccounts:
    """The accounts of everyone alive at ``start``, without a reform and along ``path``."""
    years = np.arange(params.n_cohorts)
    # Amounts grow with wages and are discounted to the first year, which counts in full.
    weight = ((1.0 + params.wage_growth) / (1.0 + start.r)) ** years

    without = np.array(
        [
            start.net_taxes_path[age:] @ weight[: params.n_cohorts - age]
            for age in range(params.n_cohorts)
        ]
    )
    alive_at_start = path.plan_start == 0  # Oldest first.
    with_reform = (path.plans.net_taxes[alive_at_start] @ weight)[::-1]

    working = years[: params.retirement_age_cohort]
    lifetime_earnings = float(start.w * params.earnings_profile @ weight[working])
    return GenerationalAccounts(
        lifetime_burden_baseline=without,
        lifetime_burden_reform=with_reform,
        cohort_sizes=params.cohort_sizes,
        discount_rate=start.r,
        baseline_lifetime_earnings_pv=lifetime_earnings,
    )
