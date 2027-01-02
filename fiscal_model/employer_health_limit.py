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

The cost
--------
CBO projects what the whole exclusion costs the income tax and the payroll tax
together. The Treasury's list of tax breaks has the two apart, and its income tax
part over both is the share of CBO's amount that counts here.

The Joint Committee's list is not used. It measures the exclusion against the
deduction for medical expenses that people could claim without it (JCX-56-26, p.
11), which makes the amount smaller. Under a limit most of the exclusion stays,
and the part above the limit is seldom large enough for that deduction.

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
toward its limits. The premium curves leave them out. Wages that replace coverage
would owe payroll tax, which is left out too: CBO names that response and gives no
size. Both make this score too small. See
``planning/lanes/REVIEW_employer_health_cost.md``.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .cbo_tax_parameters import CPI_U, price_factor
from .edition import current_edition
from .policies import PolicyType, TaxPolicy
from .projections_by_date import LAST_COMPLETED_YEAR, consumer_prices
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
PAYROLL_TAX = "payroll_tax"
INCOME_AND_PAYROLL_TAX = "income_and_payroll_tax"

#: Kinds of plan, as ``tax_expenditure_distributions`` names them.
SINGLE = "single"
FAMILY = "family"

#: Growth of premiums each year. CBO projected 5% in June 2022 (publication 57962, p. 6),
#: in September 2023 (59273, p. 11) and in July 2026 (62539, p. 15), for what private
#: insurers spend per person, from which it works out premiums.
PREMIUM_GROWTH = 0.05

#: A fiscal year holds nine months of its own calendar year.
SAME_CALENDAR_YEAR_SHARE = 0.75


@dataclass(frozen=True)
class HealthOption:
    """One edition of CBO's option, with the projections it was priced on."""

    #: The 50th and 75th percentiles of premiums in ``percentiles_of``, which CBO
    #: states in dollars of ``stated_in``, the limit's first year.
    median: Mapping[str, float]
    p75: Mapping[str, float]
    percentiles_of: int
    stated_in: int
    #: CBO's projection of the whole exclusion and the Treasury's list that splits it,
    #: as the data file names them.
    whole: str
    split: str
    #: The projection of consumer prices. None takes the one in use.
    prices: str | None = None


#: The edition behind the page.
TODAY = "december_2026"

OPTIONS: dict[str, HealthOption] = {
    # Publication 62259, Option 41.
    TODAY: HealthOption(
        median={SINGLE: 12_000.0, FAMILY: 29_100.0},
        p75={SINGLE: 15_200.0, FAMILY: 37_500.0},
        percentiles_of=2028,
        stated_in=2030,
        whole="cbo_2026_07",
        split="treasury_2026_12",
    ),
    # Publication 60557, Option 56, p. 66.
    "december_2024": HealthOption(
        median={SINGLE: 10_000.0, FAMILY: 24_400.0},
        p75={SINGLE: 12_700.0, FAMILY: 31_300.0},
        percentiles_of=2026,
        stated_in=2028,
        whole="cbo_2024_06",
        split="treasury_2024_11",
        prices="cbo_feb_2024",
    ),
    # Publication 58164, Option 6, p. 30. The oldest of the Treasury's lists on file rests
    # on the law of that time: the rates of 2017 were to end after 2025.
    "december_2022": HealthOption(
        median={SINGLE: 8_900.0, FAMILY: 21_600.0},
        p75={SINGLE: 11_200.0, FAMILY: 27_600.0},
        percentiles_of=2024,
        stated_in=2026,
        whole="cbo_2022_06",
        split="treasury_2024_11",
        prices="cbo_may_2022",
    ),
}

#: The newest projection with both consumer price indexes, for the older ones with one.
BOTH_INDEXES = "cbo_feb_2024"


@cache
def published_costs() -> dict[tuple[str, str], dict[int, float]]:
    """``{(list, tax): {fiscal_year: $ billions}}`` as each document printed them."""
    costs: dict[tuple[str, str], dict[int, float]] = {}
    with COST_PATH.open(encoding="utf-8") as fh:
        for row in csv.DictReader(line for line in fh if not line.startswith("#")):
            key = (row["list"], row["tax"])
            costs.setdefault(key, {})[int(row["fiscal_year"])] = float(row["billions"])
    return costs


def income_tax_share(fiscal_year: int, option: str = TODAY) -> float:
    """The part of the exclusion's cost that is income tax, on the Treasury's list."""
    split = OPTIONS[option].split
    income = published_costs()[split, INCOME_TAX][fiscal_year]
    return income / (income + published_costs()[split, PAYROLL_TAX][fiscal_year])


def exclusion_cost(fiscal_year: int, option: str = TODAY) -> float:
    """Income tax lost to the whole exclusion in one fiscal year, $ billions."""
    costs, chosen = published_costs(), OPTIONS[option]
    whole = costs[chosen.whole, INCOME_AND_PAYROLL_TAX]
    for name, years in ((chosen.whole, whole), (chosen.split, costs[chosen.split, INCOME_TAX])):
        if fiscal_year not in years:
            raise ValueError(f"No cost of the exclusion for fiscal year {fiscal_year} in {name}")
    return whole[fiscal_year] * income_tax_share(fiscal_year, option)


def chained_prices(from_year: int, to_year: int, projection: str | None = None) -> float:
    """What chained CPI multiplies a dollar amount by between two years, as the tax law does it.

    The law moves an amount with the prices of the year before. CBO's tax parameters have
    such an index. Of a projection older than the ones on file only the CPI-U of each
    calendar year is known, so this reads it one year earlier. The gap between the two
    indexes then comes from the tax parameters of February 2024.
    """
    if projection not in LAST_COMPLETED_YEAR:
        return price_factor(projection or current_edition(), from_year, to_year)
    prices = consumer_prices(projection)
    gap = price_factor(BOTH_INDEXES, from_year, to_year) / price_factor(
        BOTH_INDEXES, from_year, to_year, index=CPI_U
    )
    return prices[to_year - 1] / prices[from_year - 1] * gap


def premium_curves(option: str = TODAY) -> PremiumDistribution:
    """Each kind of plan's premiums, from the two percentiles an option states.

    The percentiles belong to ``percentiles_of`` premiums. CBO carries them to
    ``stated_in`` with chained CPI, so this carries them back.
    """
    return _premium_curves(option, OPTIONS[option].prices or current_edition())


@cache
def _premium_curves(option: str, edition: str) -> PremiumDistribution:
    chosen = OPTIONS[option]
    weights = {tier.tier: tier.share_of_policies for tier in load_premium_distribution().tiers}
    prices = chained_prices(chosen.stated_in, chosen.percentiles_of, edition)
    tiers = []
    for kind, middle in chosen.median.items():
        sigma = implied_sigma(middle, chosen.p75[kind])
        tiers.append(
            PremiumTier(
                tier=kind,
                share_of_policies=weights[kind],
                mean_premium=middle * prices * math.exp(sigma**2 / 2.0),
                mean_premium_year=chosen.percentiles_of,
                sigma=sigma,
            )
        )
    return PremiumDistribution(tiers=tuple(tiers))


def share_above(
    limits: Mapping[str, float], year: int, *, limits_in: int, option: str = TODAY
) -> float:
    """Share of all premium dollars above the limits in one calendar year.

    ``limits`` are in ``limits_in`` dollars and rise with chained CPI.
    """
    return premium_curves(option).base_share_above(
        0.0,
        year,
        PREMIUM_GROWTH,
        caps_by_tier=dict(limits),
        cap_index_factor=chained_prices(limits_in, year, OPTIONS[option].prices),
    )


@dataclass
class EmployerHealthLimitPolicy(TaxPolicy):
    """Count employer health contributions above a dollar limit as taxable income.

    ``start_year`` is the first year scored. The limit itself starts in January
    of ``limit_starts``, and its amounts are in that year's dollars.
    """

    policy_type: PolicyType = PolicyType.TAX_DEDUCTION
    single_limit: float = OPTIONS[TODAY].median[SINGLE]
    family_limit: float = OPTIONS[TODAY].median[FAMILY]
    limit_starts: int = OPTIONS[TODAY].stated_in
    #: The edition of CBO's option whose premiums and costs it is scored on, a key of
    #: :data:`OPTIONS`. Only the comparisons use an older one.
    option: str = TODAY
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        if min(self.single_limit, self.family_limit) <= 0:
            raise ValueError("Limits on employer health contributions must be above zero")
        super().__post_init__()

    @property
    def limits(self) -> dict[str, float]:
        return {SINGLE: self.single_limit, FAMILY: self.family_limit}

    def own_edition(self) -> str | None:
        """The projection whose prices an older option was worked out on."""
        return OPTIONS[self.option].prices

    def share_taxed(self, year: int) -> float:
        """Share of premium dollars the limit makes taxable in one calendar year."""
        if year < self.limit_starts:
            return 0.0
        return share_above(
            self.limits, year, limits_in=self.limit_starts, option=self.option
        )

    def share_taxed_in_fiscal_year(self, year: int) -> float:
        """The same for a fiscal year, which holds parts of two calendar years."""
        return SAME_CALENDAR_YEAR_SHARE * self.share_taxed(year) + (
            1.0 - SAME_CALENDAR_YEAR_SHARE
        ) * self.share_taxed(year - 1)

    def fiscal_year_effect(self, year: int) -> float:
        """Income tax raised in one fiscal year, $ billions."""
        if year < self.limit_starts:
            return 0.0
        return exclusion_cost(year, self.option) * self.share_taxed_in_fiscal_year(year)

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
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return self.fiscal_year_effect(int(year))

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """Total pay is held fixed, so a cheaper plan becomes taxable wages."""
        return 0.0


def create_employer_health_limit(
    *, start_year: int = 2026, option: str = TODAY
) -> EmployerHealthLimitPolicy:
    """Limit the exclusion at the median premium, by default from January 2030.

    This is the third alternative in CBO's Option 41 of December 2026. ``option``
    takes the same one from an older volume.
    """
    chosen = OPTIONS[option]
    return EmployerHealthLimitPolicy(
        name="Limit the Employer Health Exclusion",
        description=(
            f"From {chosen.stated_in}, count employer health contributions above "
            f"${chosen.median[SINGLE]:,.0f} for one person or ${chosen.median[FAMILY]:,.0f} "
            "for a family as income for the income tax"
        ),
        start_year=start_year,
        option=option,
        single_limit=chosen.median[SINGLE],
        family_limit=chosen.median[FAMILY],
        limit_starts=chosen.stated_in,
    )
