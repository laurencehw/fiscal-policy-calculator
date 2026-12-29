"""
The Keep Your Pay Act, S. 4042 of the 119th Congress, introduced on March 10, 2026.

The bill has four parts that raise or cost money, and each has a method of its own:

* a standard deduction of $37,500 for one person and $75,000 for a couple, and
* 41% and 43% in place of the 35% and 37% rates (:mod:`fiscal_model.standard_deduction`),
* the monthly child credit of the American Family Act with later base years
  (:mod:`fiscal_model.monthly_child_credit`), and
* a larger earned income credit for workers without children
  (:mod:`fiscal_model.credits_current_law`).

People respond to the higher rates as on the pages about tax rates. No response to the
larger deduction is added. The Joint Committee on Taxation measured an elasticity of taxable
income of 0.00 to 0.06 where the old 15 percent bracket ended (JCX-2-17, part IV).

Three smaller parts are left out: the payments to Puerto Rico and the other possessions for
their own credits, the choice of an earlier year's income for the credits, and the higher
rates on estates and trusts.

``planning/lanes/REVIEW_congress_keep_your_pay.md`` has the plan and the checks.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from typing import ClassVar

import pandas as pd

from .cbo_tax_parameters import bracket_floor, parameter
from .credits_core import CREDIT_MODE_CURRENT_LAW, CreditType, TaxCreditPolicy
from .credits_current_law import (
    changes_by_family,
    families_in,
    with_projected_children,
)
from .edition import current_edition
from .monthly_child_credit import AMERICAN_FAMILY_ACT, MonthlyChildCreditPolicy
from .policies_core import THRESHOLD_INDEXATION_STATUTORY, PolicyType, TaxPolicy
from .rate_base import base_above, by_status
from .receipts_timing import RATES, REFUNDED_CREDIT, TimedPart, into_fiscal_years
from .salt_itemizers import FIT_YEAR, STATUSES
from .standard_deduction import DeductionAndRates, over_families, priced

#: Sections 101 and 102, and the rates of 26 U.S.C. 1(j) that they leave alone.
DEDUCTION_AND_RATES = DeductionAndRates(
    single=37_500.0,
    head_of_household=56_250.0,
    amounts_for=2026,
    rates=(0.10, 0.12, 0.22, 0.24, 0.32, 0.41, 0.43),
)

#: Section 204. The amounts are those of the American Family Act, stated for later years.
CHILD_CREDIT = MonthlyChildCreditPolicy(
    name="Monthly child credit of the Keep Your Pay Act",
    description="$300 a month for each child aged 6 to 17 and $360 under 6, in 2026 dollars",
    policy_type=PolicyType.TAX_CREDIT,
    is_refundable=True,
    make_fully_refundable=True,
    terms=AMERICAN_FAMILY_ACT.stated_for(amount=2026, first_phase_out=2024),
)

#: Section 201. Amounts of 2026, which rise with the chained CPI.
CHILDLESS_RATE = 0.153
CHILDLESS_EARNINGS = 9_820.0
CHILDLESS_PHASE_OUT = 11_610.0
FIRST_YEAR = 2026

#: The 35% bracket is the sixth of the seven.
_FIRST_RAISED_BRACKET = 6


def childless_credit() -> TaxCreditPolicy:
    """The credit for workers without children. Couples keep today's extra allowance."""
    single, couple = (
        parameter(current_edition(), f"tp_eitc_phaseout_{status}_0", FIRST_YEAR)
        for status in ("single", "mfj")
    )
    return TaxCreditPolicy(
        name="Earned income credit of the Keep Your Pay Act",
        description="Workers without children, from age 19 and with no upper age limit",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.EARNED_INCOME_CREDIT,
        mode=CREDIT_MODE_CURRENT_LAW,
        is_refundable=True,
        include_childless_adults=True,
        amounts_stated_for=FIRST_YEAR,
        max_credit_per_unit=CHILDLESS_RATE * CHILDLESS_EARNINGS,
        has_phase_in=True,
        phase_in_rate=CHILDLESS_RATE,
        phase_in_end=CHILDLESS_EARNINGS,
        phase_out_rate=CHILDLESS_RATE,
        phase_out_threshold_single=CHILDLESS_PHASE_OUT,
        phase_out_threshold_married=CHILDLESS_PHASE_OUT + couple - single,
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
    )


@dataclass(frozen=True)
class Parts:
    """The bill's parts in one tax year, in billions of dollars. Plus raises the deficit."""

    standard_deduction: float
    child_credit: float
    childless_credit: float
    #: Before people respond, and what the response takes back.
    rates: float
    response: float

    @property
    def total(self) -> float:
        return (
            self.standard_deduction
            + self.child_credit
            + self.childless_credit
            + self.rates
            + self.response
        )


def higher_rates_page() -> TaxPolicy:
    """The higher rates alone, priced as on the pages about rates."""
    floors = {
        status: bracket_floor(current_edition(), _FIRST_RAISED_BRACKET, status, FIT_YEAR)
        for status in STATUSES
    }
    return TaxPolicy(
        name="41% and 43% in place of 35% and 37%",
        description="Six points on the two highest income tax brackets",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.06,
        # The law gives the floors of each year. These are of the year of the IRS tables.
        affected_income_threshold=floors["single"],
        threshold_by_filing_status=floors,
        threshold_indexation=THRESHOLD_INDEXATION_STATUTORY,
        threshold_bracket_index=_FIRST_RAISED_BRACKET,
        start_year=FIRST_YEAR,
        duration_years=10,
    )


@cache
def _response_share(year: int, edition: str) -> float:
    """What people's response takes of the higher rates in one year."""
    page = higher_rates_page()
    floors = by_status(page.statutory_thresholds_for_year(year))
    return page.taxable_income_elasticity * base_above(edition, year, floors).weight


@cache
def _childless_effect(year: int, edition: str) -> float:
    """The credit for workers without children, on the same families as the child credit.

    It reaches some families with children, those whose children have no Social Security number.
    """
    families = with_projected_children(families_in(year), year)
    change = changes_by_family(childless_credit(), year)["tax_change"]
    return float((change * families["weight"]).sum()) / 1e9


def parts_in(year: int) -> Parts:
    """The four parts in one tax year, against today's law."""
    returns = priced(year, DEDUCTION_AND_RATES)
    return Parts(
        standard_deduction=returns.cost,
        child_credit=-CHILD_CREDIT.annual_effect(year),
        childless_credit=-_childless_effect(year, current_edition()),
        rates=-returns.raised_by_rates,
        response=returns.raised_by_rates * _response_share(int(year), current_edition()),
    )


@cache
def _changes(year: int, edition: str) -> pd.DataFrame:
    """``edition`` is the one in use, so that the cache keeps editions apart."""
    families = with_projected_children(families_in(year), year)
    returns = over_families(year, DEDUCTION_AND_RATES, families)
    credit = CHILD_CREDIT.changes_by_family(year)["tax_change"]
    childless = changes_by_family(childless_credit(), year)["tax_change"]
    return families[["agi", "weight"]].assign(
        tax_change=credit + childless - returns["deduction"] + returns["rates"]
    )


@dataclass
class KeepYourPayPolicy(TaxPolicy):
    """The whole bill, worked out for each year."""

    policy_type: PolicyType = PolicyType.INCOME_TAX

    #: How the families in the "Who pays" table were worked out.
    families_note: ClassVar[str] = (
        "This compares the bill with today's law in {year}. The survey says nothing about who "
        "itemizes. So I scale what families gain from the larger deduction, and what they pay "
        "because of the higher rates, to the amounts on tax returns, one income class at a time."
    )

    #: Shown under the page's table of parts. The amount is checked in
    #: ``tests/test_keep_your_pay_act.py``.
    parts_of: ClassVar[str] = "bill"
    parts_note: ClassVar[str] = (
        "The split depends on the order. I end today's child credit first and work out the "
        "larger deduction after it. Penn Wharton does it the other way around. In its order "
        "$123B of my deduction would move to the child credit, and the total would be the same. "
        "My figures and Penn Wharton's count money in the fiscal year it arrives in. Tax "
        "Foundation counts calendar years, so all of the last year's tax is in its figures."
    )

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """The first year. The engine asks for each year separately."""
        return self.estimate_static_revenue_effect_for_year(baseline_revenue)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        parts = parts_in(self.start_year if year is None else year)
        return parts.response - parts.total

    def _parts_by_arrival(self, year: int) -> dict[str, tuple[TimedPart, ...]]:
        """One tax year of the bill, part by part. Here plus raises revenue."""
        parts = parts_in(year)
        return {
            "standard_deduction": (TimedPart(RATES, -parts.standard_deduction, 0.0),),
            "child_credit": CHILD_CREDIT.timed_parts(year, -parts.child_credit, 0.0),
            "childless_credit": (TimedPart(REFUNDED_CREDIT, -parts.childless_credit, 0.0),),
            "higher_rates": (TimedPart(RATES, -parts.rates, parts.response),),
        }

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        """Withheld tax follows the deduction and the rates. The credits come later."""
        return tuple(
            part for timed in self._parts_by_arrival(year).values() for part in timed
        )

    def parts_over(self, years: Iterable[int]) -> dict[str, float]:
        """What each part comes to in the fiscal years ``years``. Plus raises the deficit."""
        yearly = [self._parts_by_arrival(int(year)) for year in years]
        over: dict[str, float] = {}
        for name in yearly[0]:
            static, response = into_fiscal_years([year[name] for year in yearly])
            over[name] = float(response.sum() - static.sum())
        return over

    def changes_by_family(self, year: int) -> pd.DataFrame:
        """Each family's income, weight and change in tax, before people respond.

        They add up to the year's score without the response to the higher rates.
        """
        return _changes(year, current_edition())

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        return self.estimate_behavioral_offset_for_year(static_effect, self.start_year)

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """Only the higher rates have a response. The rest of the bill has none."""
        return parts_in(year).response


def create_keep_your_pay_act() -> KeepYourPayPolicy:
    return KeepYourPayPolicy(
        name="Keep Your Pay Act",
        description=(
            "A standard deduction of $37,500 for one person and $75,000 for a couple, a monthly "
            "child credit, a larger credit for workers without children, and rates of 41% and 43%"
        ),
        start_year=FIRST_YEAR,
        duration_years=10,
    )
