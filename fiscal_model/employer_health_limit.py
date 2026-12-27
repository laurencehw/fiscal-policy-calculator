"""
A dollar limit on the tax exclusion for employer health coverage.

What an employer pays for a worker's health coverage is left out of taxable
income, however much it is. A limit counts the part above a dollar amount as
income. The limit here applies to the income tax and leaves the payroll tax
alone, which is the third alternative in CBO's December 2026 Option 41
(https://www.cbo.gov/budget-options/62988).

Revenue in a fiscal year is::

    exclusion_cost(fiscal year)
        * (3/4 * share above the limit in this calendar year
           + 1/4 * share above it in the year before)

The cost is JCT's estimate of the income tax lost to the exclusion. After JCT's
last year it grows with CBO's projection of the whole exclusion.

The share
---------
CBO states its limits as the 50th percentile of 2028 premiums, carried to 2030
with chained CPI, and prints the 75th percentile beside them. The premiums of
each kind of plan follow a lognormal curve, which two percentiles fix. They grow
5% a year, as CBO projects, and the limits rise with chained CPI. So more of each
premium passes the limit every year.

No response is taken off. Total pay is held fixed, so what an employer saves on a
cheaper plan is paid as taxable wages.

Limits
------
CBO also counts contributions to health savings and flexible spending accounts
toward its limits. The premium curves leave them out, and JCT prices health
savings accounts on another line. Wages that replace coverage would owe payroll
tax, which is left out too. Both make this score too small. See
``planning/lanes/REVIEW_typed_in_pages.md``.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .cbo_tax_parameters import price_factor
from .edition import current_edition
from .policies import PolicyType, TaxPolicy
from .tax_expenditure_distributions import (
    PremiumDistribution,
    PremiumTier,
    implied_sigma,
    load_premium_distribution,
)

COST_PATH = (
    Path(__file__).resolve().parent
    / "data_files" / "tax_expenditures" / "employer_health_exclusion_cost.csv"
)

INCOME_TAX = "income_tax"
INCOME_AND_PAYROLL_TAX = "income_and_payroll_tax"

#: Kinds of plan, as ``tax_expenditure_distributions`` names them.
SINGLE = "single"
FAMILY = "family"

#: CBO, December 2026, Option 41: the 50th and 75th percentiles of 2028
#: premiums, in 2030 dollars.
MEDIAN_PREMIUM: dict[str, float] = {SINGLE: 12_000.0, FAMILY: 29_100.0}
P75_PREMIUM: dict[str, float] = {SINGLE: 15_200.0, FAMILY: 37_500.0}
PERCENTILES_OF = 2028
PERCENTILES_STATED_IN = 2030

#: Growth of premiums each year, CBO publication 62539, p. 15.
PREMIUM_GROWTH = 0.05

#: A fiscal year holds nine months of its own calendar year.
SAME_CALENDAR_YEAR_SHARE = 0.75


@cache
def published_costs() -> dict[str, dict[int, float]]:
    """``{tax: {fiscal_year: $ billions}}`` as JCT and CBO printed them."""
    costs: dict[str, dict[int, float]] = {}
    with COST_PATH.open(encoding="utf-8") as fh:
        for row in csv.DictReader(line for line in fh if not line.startswith("#")):
            costs.setdefault(row["tax"], {})[int(row["fiscal_year"])] = float(row["billions"])
    return costs


def exclusion_cost(fiscal_year: int) -> float:
    """Income tax lost to the whole exclusion in one fiscal year, $ billions."""
    published = published_costs()[INCOME_TAX]
    if fiscal_year in published:
        return published[fiscal_year]
    last = max(published)
    both_taxes = published_costs()[INCOME_AND_PAYROLL_TAX]
    if fiscal_year < last or fiscal_year not in both_taxes:
        raise ValueError(f"No cost of the exclusion for fiscal year {fiscal_year}")
    return published[last] * both_taxes[fiscal_year] / both_taxes[last]


def premium_curves(
    median: Mapping[str, float],
    p75: Mapping[str, float],
    *,
    percentiles_of: int,
    stated_in: int,
    price_vintage: str | None = None,
) -> PremiumDistribution:
    """Each kind of plan's premiums, from two percentiles as an option states them.

    The percentiles belong to ``percentiles_of`` premiums. CBO carries them to
    ``stated_in`` with chained CPI, so this carries them back.
    """
    weights = {tier.tier: tier.share_of_policies for tier in load_premium_distribution().tiers}
    prices = price_factor(price_vintage or current_edition(), stated_in, percentiles_of)
    tiers = []
    for kind, middle in median.items():
        sigma = implied_sigma(middle, p75[kind])
        tiers.append(
            PremiumTier(
                tier=kind,
                share_of_policies=weights[kind],
                mean_premium=middle * prices * math.exp(sigma**2 / 2.0),
                mean_premium_year=percentiles_of,
                sigma=sigma,
            )
        )
    return PremiumDistribution(tiers=tuple(tiers))


def share_above(
    limits: Mapping[str, float],
    year: int,
    *,
    limits_in: int,
    premiums: PremiumDistribution,
    price_vintage: str | None = None,
) -> float:
    """Share of all premium dollars above the limits in one calendar year.

    ``limits`` are in ``limits_in`` dollars and rise with chained CPI.
    """
    return premiums.base_share_above(
        0.0,
        year,
        PREMIUM_GROWTH,
        caps_by_tier=dict(limits),
        cap_index_factor=price_factor(price_vintage or current_edition(), limits_in, year),
    )


def cbo_premium_curves() -> PremiumDistribution:
    """The premiums behind CBO's December 2026 limits."""
    return _cbo_premium_curves(current_edition())


@cache
def _cbo_premium_curves(price_vintage: str) -> PremiumDistribution:
    return premium_curves(
        MEDIAN_PREMIUM,
        P75_PREMIUM,
        percentiles_of=PERCENTILES_OF,
        stated_in=PERCENTILES_STATED_IN,
        price_vintage=price_vintage,
    )


@dataclass
class EmployerHealthLimitPolicy(TaxPolicy):
    """Count employer health contributions above a dollar limit as taxable income.

    ``start_year`` is the first year scored. The limit itself starts in January
    of ``limit_starts``, and its amounts are in that year's dollars.
    """

    policy_type: PolicyType = PolicyType.TAX_DEDUCTION
    single_limit: float = MEDIAN_PREMIUM[SINGLE]
    family_limit: float = MEDIAN_PREMIUM[FAMILY]
    limit_starts: int = PERCENTILES_STATED_IN
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        if min(self.single_limit, self.family_limit) <= 0:
            raise ValueError("Limits on employer health contributions must be above zero")
        super().__post_init__()

    @property
    def limits(self) -> dict[str, float]:
        return {SINGLE: self.single_limit, FAMILY: self.family_limit}

    def share_taxed(self, year: int) -> float:
        """Share of premium dollars the limit makes taxable in one calendar year."""
        if year < self.limit_starts:
            return 0.0
        return share_above(
            self.limits, year, limits_in=self.limit_starts, premiums=cbo_premium_curves()
        )

    def fiscal_year_effect(self, year: int) -> float:
        """Income tax raised in one fiscal year, $ billions."""
        if year < self.limit_starts:
            return 0.0
        share = SAME_CALENDAR_YEAR_SHARE * self.share_taxed(year) + (
            1.0 - SAME_CALENDAR_YEAR_SHARE
        ) * self.share_taxed(year - 1)
        return exclusion_cost(year) * share

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """The first full year. The engine asks for each year separately."""
        return self.fiscal_year_effect(self.limit_starts + 1)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return self.fiscal_year_effect(int(year))

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """Total pay is held fixed, so a cheaper plan becomes taxable wages."""
        return 0.0


def create_employer_health_limit(*, start_year: int = 2026) -> EmployerHealthLimitPolicy:
    """Limit the exclusion at the median premium from January 2030.

    This is the third alternative in CBO's December 2026 Option 41.
    """
    return EmployerHealthLimitPolicy(
        name="Limit the Employer Health Exclusion",
        description=(
            "From 2030, count employer health contributions above $12,000 for one "
            "person or $29,100 for a family as income for the income tax"
        ),
        start_year=start_year,
    )
