"""
A higher tax on stock buybacks (IRC section 4501), scored fiscal year by fiscal year.

Since 2023 a company listed on a stock exchange pays 1% of what it spends on buying
back its own shares, less the shares it issues in the same year.

The tax
-------
CBO projects what the 1% brings in. Divided by 1%, that is the amount of buybacks
that is taxed. A company pays with its return for the first full quarter after its
tax year ends, so a fiscal year brings the tax on the calendar year before it. Every
company is counted as if its tax year were the calendar year. Fiscal year 2025, which only
the comparison needs, is before CBO's projection begins and comes from another CBO report.

What companies do
-----------------
One study of the 1% tax finds 5% to 10% fewer buybacks. The middle, 7.5%, applies to
every further point of tax. Dividends rise by 1.5% a point, the Tax Policy Center's
estimate, and a dollar of dividends brings 7.2 cents more income tax than a dollar of
buybacks. The rest stays in the company and brings no tax here.

Other taxes
-----------
CBO and the Joint Committee count a change in an excise tax net of what it takes from
the income and payroll taxes. The percentages are the ones under the tariff pages.

Limits
------
That each further point works like the first, and that the effect lasts, are
assumptions. Buybacks moved ahead of the start are left out. See
``planning/lanes/REVIEW_congress_buyback_tax.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .cbo_revenue_detail import series
from .edition import current_edition
from .policies import PolicyType, TaxPolicy
from .tariff_model import offset_rate

#: Today's rate (section 4501(a)).
RATE_TODAY = 0.01

#: CBO's projection of what today's tax brings in, by fiscal year.
RECEIPTS = "rev_excise_stock_buybacks"

#: What the tax brought in before CBO's February 2026 projection begins, by fiscal year. CBO,
#: publication 61945, July 2026, figure 2. The tax for 2023 was due in the same fiscal year as
#: the tax for 2024, and the report does not say whether its figure holds both.
RECEIVED = {2025: 8.5}

#: How much less companies buy back for each point of tax. Bargeron, Bonaime, Guo, Moore,
#: Obernberger and Zhou (2024), SSRN 4981522, find 5% to 10% for the first point.
FEWER_BUYBACKS_PER_POINT = 0.075
FEWER_BUYBACKS_RANGE = (0.05, 0.10)

#: How much dividends rise for each point of tax. Tax Policy Center, Matheson and Brosy,
#: December 20, 2021.
MORE_DIVIDENDS_PER_POINT = 0.015

#: Dividends of the S&P 500 companies for each dollar of buybacks that the tax reaches, over
#: the twelve months to September 2025. S&P Dow Jones Indices, December 18, 2025: dividends of
#: $664.90 billion, and a tax of 0.40% of operating earnings of $2,164.58 billion.
DIVIDENDS_PER_TAXED_DOLLAR = 664.90 / (0.0040 * 2164.58 / RATE_TODAY)

#: Income tax on a dollar of dividends less that on a dollar of buybacks, averaged over all
#: holders of U.S. stock. Tax Policy Center, Brosy and Rosenthal, March 2024, table 3.
TAX_GAP_PER_DOLLAR = 0.072


def taxed_buybacks(year: int, edition: str | None = None) -> float:
    """What companies buy back in calendar ``year`` under today's tax, $ billions.

    After CBO's last year the amount keeps the growth of that year.
    """
    edition = edition or current_edition()
    receipts = series(edition, RECEIPTS)
    if not receipts:
        raise ValueError(f"CBO's {edition} projection has no line for the tax on buybacks")
    paid, last = year + 1, max(receipts)
    if paid < min(receipts):
        if paid not in RECEIVED:
            raise ValueError(f"CBO's {edition} projection has no receipts for fiscal year {paid}")
        return RECEIVED[paid] / RATE_TODAY
    if paid <= last:
        return receipts[paid] / RATE_TODAY
    growth = receipts[last] / receipts[last - 1]
    return receipts[last] * growth ** (paid - last) / RATE_TODAY


class YearOfBuybackTax(NamedTuple):
    """One fiscal year of a changed rate, $ billions. Every part has the sign of the change."""

    #: The tax on the buybacks that CBO projects, over what the 1% brings.
    owed: float
    #: The part of it that is not paid because companies buy back less.
    lost_to_fewer_buybacks: float
    #: What the rest takes from income and payroll taxes.
    lost_in_other_taxes: float
    #: The income tax on added dividends.
    from_dividends: float

    @property
    def response(self) -> float:
        """Everything that is taken off the tax owed."""
        return self.lost_to_fewer_buybacks + self.lost_in_other_taxes - self.from_dividends

    @property
    def revenue(self) -> float:
        return self.owed - self.response


@dataclass
class BuybackTaxPolicy(TaxPolicy):
    """Another rate for the tax on stock buybacks."""

    policy_type: PolicyType = PolicyType.EXCISE_TAX
    new_rate: float = 0.04
    #: The first calendar year of buybacks that the new rate reaches.
    first_year: int = 2027
    fewer_buybacks_per_point: float = FEWER_BUYBACKS_PER_POINT
    #: The CBO projection of the tax, where it is not the one the site runs on.
    edition: str | None = None
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        self.policy_type = PolicyType.EXCISE_TAX
        super().__post_init__()
        if not 0.0 <= self.new_rate < 1.0:
            raise ValueError("new_rate is a share of the amount bought back")
        if not 0.0 <= self.fewer_buybacks_per_point < 1.0:
            raise ValueError("fewer_buybacks_per_point is a share between 0 and 1")

    @property
    def points(self) -> float:
        """The change in the rate, in percentage points."""
        return 100 * (self.new_rate - RATE_TODAY)

    def in_year(self, fiscal_year: int) -> YearOfBuybackTax:
        """What the change does to receipts in one fiscal year."""
        owed = lost = other = 0.0
        if fiscal_year - 1 >= self.first_year:
            taxed = taxed_buybacks(fiscal_year - 1, self.edition)
            left = (1 - self.fewer_buybacks_per_point) ** self.points
            owed = (self.new_rate - RATE_TODAY) * taxed
            lost = self.new_rate * taxed * (1 - left)
            other = (owed - lost) * offset_rate(fiscal_year)
        added = 0.0
        if fiscal_year >= self.first_year and self.fewer_buybacks_per_point:
            dividends = DIVIDENDS_PER_TAXED_DOLLAR * taxed_buybacks(fiscal_year, self.edition)
            added = TAX_GAP_PER_DOLLAR * dividends * ((1 + MORE_DIVIDENDS_PER_POINT) ** self.points - 1)
        return YearOfBuybackTax(owed, lost, other, added)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(self, baseline_revenue: float, use_real_data: bool = True) -> float:
        """The first year in which the tax arrives. The engine asks for each year separately."""
        return self.in_year(self.first_year + 1).owed

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        """The tax on the buybacks that CBO projects, $ billions."""
        return self.in_year(self.first_year + 1 if year is None else int(year)).owed

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """The first full year's response, as a share of ``static_effect``."""
        first = self.in_year(self.first_year + 1)
        return static_effect * first.response / first.owed if first.owed else 0.0

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """Fewer buybacks and lower income taxes, less the tax on added dividends."""
        return self.in_year(int(year)).response


def create_buyback_tax_of_4_percent() -> BuybackTaxPolicy:
    """A rate of 4% from January 1, 2027, as in the Stock Buyback Accountability Act of 2026.

    The bill starts on the day it becomes law. It also stops companies from subtracting the
    shares they give to top executives and to people paid over $1 million, which is not priced.
    """
    return BuybackTaxPolicy(
        name="4% Tax on Stock Buybacks",
        description="A rate of 4% in place of 1% on what listed companies spend on buying back their shares",
        # The first year of the ten that every page covers. The change begins in 2027.
        start_year=2026,
        new_rate=0.04,
        first_year=2027,
    )


def create_buyback_tax_of_the_2025_budget() -> BuybackTaxPolicy:
    """A rate of 4% from January 1, 2024, as in the President's budget for fiscal year 2025.

    The proposal that outside organizations have scored. It also taxed more of the buybacks
    of foreign companies, which is not priced.
    """
    return BuybackTaxPolicy(
        name="4% Tax on Stock Buybacks, 2025 Budget",
        description="A rate of 4% in place of 1% on buybacks after December 31, 2023",
        start_year=2025,
        new_rate=0.04,
        first_year=2024,
    )
