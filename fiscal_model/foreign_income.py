"""
Foreign income of American companies, scored from today's law.

Since January 2026 two deductions have lowered the tax on it (IRC section 250, as
amended by P.L. 119-21):

* A company deducts 40% of its foreign subsidiaries' profits, which turns the 21%
  corporate rate into 12.6%. It can then credit 90% of the foreign tax on them.
* It deducts 33.34% of what it earns at home from foreign customers, which turns
  21% into 14%. This is the FDII deduction. The law now calls the income
  "foreign-derived deduction eligible income".

JCT prices both on CBO's February 2026 baseline, with behavior held fixed. A
proposal is scored as a multiple of that cost. After JCT's last year the cost
grows with CBO's corporate income tax receipts.

Foreign profits
---------------
With profits ``Y`` and foreign tax ``T`` on them, a rate ``r`` and a share ``c``
of credits leave ``due(r, c) = max(0, r*Y - c*T)``. A proposal changes revenue by
JCT's cost times::

    [due(r, c) - due(12.6%, 90%)] / [due(21%, 90%) - due(12.6%, 90%)]

Today's law works this out once for the whole world, so tax paid in one country
shelters profit in another. Country by country, ``due`` is worked out for each
and added up. ``Y`` and ``T`` are the IRS's country-by-country reports for 2023,
and only their ratio matters.

No response is taken off. At the full rate profit earned abroad and profit earned
at home pay about the same, so moving it saves little.

Export income
-------------
Ending the deduction raises its cost, less the profit that companies then report
elsewhere: 0.8% of the income for each point of rate, valued at the new rate. The
corporate module applies the same elasticity in the same way.

Limits
------
The corporate minimum tax, the BEAT and the exception for highly taxed income are
left out. One worldwide pool lets every company share every credit, which makes
credits worth more than they are company by company. See
``planning/lanes/REVIEW_foreign_income.md``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .cbo_revenue_detail import series
from .corporate import (
    CURRENT_CORPORATE_RATE,
    ESTIMATED_PAYMENT_SAME_FY_SHARE,
    PROFIT_SHIFTING_SEMI_ELASTICITY,
)
from .edition import current_edition
from .international import INTERNATIONAL_BASELINE, load_foreign_profit_by_etr
from .policies import PolicyType, TaxPolicy

COSTS_PATH = (
    Path(__file__).resolve().parent
    / "data_files" / "international" / "foreign_income_deduction_costs.csv"
)

FOREIGN_PROFITS = "foreign_profits"
EXPORT_INCOME = "export_income"

#: Share of each kind of income deducted today, IRC 250(a)(1).
DEDUCTION_TODAY: dict[str, float] = {FOREIGN_PROFITS: 0.40, EXPORT_INCOME: 0.3334}

#: Share of the foreign tax on foreign profits that can be credited, IRC 960(d).
CREDIT_SHARE_TODAY = 0.90

RECEIPTS_SERIES = "rev_corporate_income"


@cache
def published_costs(source: str = "jct") -> dict[str, dict[int, float]]:
    """``{income: {fiscal_year: $ billions}}`` as ``jct`` or ``treasury`` printed it."""
    costs: dict[str, dict[int, float]] = {}
    with COSTS_PATH.open(encoding="utf-8") as fh:
        for row in csv.DictReader(line for line in fh if not line.startswith("#")):
            if row["source"] == source:
                by_year = costs.setdefault(row["income"], {})
                by_year[int(row["fiscal_year"])] = float(row["billions"])
    return costs


def deduction_cost(income: str, fiscal_year: int) -> float:
    """What today's deduction costs in one fiscal year, $ billions."""
    published = published_costs()[income]
    if fiscal_year in published:
        return published[fiscal_year]
    last = max(published)
    receipts = series(current_edition(), RECEIPTS_SERIES)
    if fiscal_year < last or fiscal_year not in receipts:
        raise ValueError(f"No cost of today's deductions for fiscal year {fiscal_year}")
    return published[last] * receipts[fiscal_year] / receipts[last]


@cache
def _profit_and_foreign_tax() -> tuple[tuple[float, float], ...]:
    """``(profit, foreign tax)`` in 2023, $ billions.

    One pair for each country's profit taxed below 15%, and one for all profit
    taxed above it.
    """
    low = tuple(
        (row.profit_billions, row.creditable_tax_billions)
        for row in load_foreign_profit_by_etr()
    )
    high = (
        INTERNATIONAL_BASELINE["high_taxed_foreign_profit_billions"],
        INTERNATIONAL_BASELINE["high_taxed_foreign_tax_billions"],
    )
    return (*low, high)


def tax_due(rate: float, credit_share: float, *, country_by_country: bool = False) -> float:
    """US tax left on 2023's foreign profits after credits, $ billions."""
    pairs = _profit_and_foreign_tax()
    if not country_by_country:
        profits, taxes = zip(*pairs, strict=True)
        pairs = ((sum(profits), sum(taxes)),)
    return sum(max(0.0, rate * profit - credit_share * tax) for profit, tax in pairs)


@dataclass
class ForeignIncomePolicy(TaxPolicy):
    """Change one of today's two deductions for foreign income."""

    policy_type: PolicyType = PolicyType.CORPORATE_TAX
    #: ``foreign_profits`` or ``export_income``.
    income: str = FOREIGN_PROFITS
    #: Share of that income still deducted. Zero ends the deduction.
    deduction_share: float = 0.0
    #: Share of foreign tax that can be credited. Foreign profits only.
    credit_share: float = 1.0
    #: Work out credits for each country. Foreign profits only.
    country_by_country: bool = False
    corporate_rate: float = CURRENT_CORPORATE_RATE
    #: Share of a full year collected in the first fiscal year (IRC 6655).
    first_year_share: float = ESTIMATED_PAYMENT_SAME_FY_SHARE
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        if self.income not in DEDUCTION_TODAY:
            raise ValueError(
                f"Unknown income {self.income!r}; expected one of {sorted(DEDUCTION_TODAY)}"
            )
        super().__post_init__()

    @property
    def rate_after(self) -> float:
        """The rate on this income after the change, before credits."""
        return self.corporate_rate * (1.0 - self.deduction_share)

    def multiple_of_cost(self) -> float:
        """The effect before any response, as a multiple of today's deduction's cost."""
        today = DEDUCTION_TODAY[self.income]
        rate_today = self.corporate_rate * (1.0 - today)
        if self.income == EXPORT_INCOME:
            return (self.rate_after - rate_today) / (CURRENT_CORPORATE_RATE * today)
        change = tax_due(
            self.rate_after, self.credit_share, country_by_country=self.country_by_country
        ) - tax_due(rate_today, CREDIT_SHARE_TODAY)
        cost = tax_due(CURRENT_CORPORATE_RATE, CREDIT_SHARE_TODAY) - tax_due(
            CURRENT_CORPORATE_RATE * (1.0 - today), CREDIT_SHARE_TODAY
        )
        return change / cost

    def fiscal_year_effect(self, year: int) -> float:
        """Revenue in one fiscal year before any response, $ billions."""
        share = self.first_year_share if year == self.start_year else 1.0
        return share * self.multiple_of_cost() * deduction_cost(self.income, year)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """The first full year. The engine asks for each year separately."""
        return self.fiscal_year_effect(self.start_year + 1)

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
        """Profit reported elsewhere once export income pays a higher rate."""
        if self.income == FOREIGN_PROFITS:
            return 0.0
        return static_effect * PROFIT_SHIFTING_SEMI_ELASTICITY * self.rate_after


def create_foreign_profits_full_rate(
    *,
    start_year: int = 2026,
    corporate_rate: float = CURRENT_CORPORATE_RATE,
    country_by_country: bool = False,
) -> ForeignIncomePolicy:
    """Tax foreign subsidiaries' profits at the full rate and credit all foreign tax.

    This is CBO's December 2026 Option 52. ``country_by_country`` gives the design
    in the Biden budgets and the No Tax Breaks for Outsourcing Act.
    """
    return ForeignIncomePolicy(
        name="Tax Foreign Profits at the Full Rate",
        description=(
            "End the 40% deduction for the profits of American companies' foreign "
            "subsidiaries and credit all foreign tax on them"
        ),
        income=FOREIGN_PROFITS,
        start_year=start_year,
        corporate_rate=corporate_rate,
        country_by_country=country_by_country,
    )


def create_export_deduction_repeal(
    *,
    start_year: int = 2026,
    corporate_rate: float = CURRENT_CORPORATE_RATE,
    first_year_share: float = ESTIMATED_PAYMENT_SAME_FY_SHARE,
) -> ForeignIncomePolicy:
    """End the deduction for income from foreign customers."""
    return ForeignIncomePolicy(
        name="End the FDII Export Deduction",
        description=(
            "End the 33.34% deduction for income American companies earn at home "
            "from foreign customers"
        ),
        income=EXPORT_INCOME,
        start_year=start_year,
        corporate_rate=corporate_rate,
        first_year_share=first_year_share,
    )
