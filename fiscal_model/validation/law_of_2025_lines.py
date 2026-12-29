"""
The July 2025 law's parts for individuals and estates, one policy for each line of JCX-35-25.

No page uses these. They answer what the Joint Committee's table on that law asks: what one part
of it cost against the law before, with its own amounts and on top of the parts counted before it.

* The six parts of the income tax come from :mod:`fiscal_model.law_of_2017`, which taxes the same
  returns under both laws. ``JOINT_COMMITTEE_ORDER`` there says in which order.
* The line for the estate tax puts today's exemption, $15 million in 2026, in the place of the one
  that would have come back (:mod:`fiscal_model.estate_receipts`).
* The line for the floor under gifts takes 0.5% of income off the gifts of people who itemize
  (:func:`fiscal_model.salt_itemizers.gift_floor_in`). The table counts it late, so the rest of
  today's law is in place, with the deduction for the gifts of other people.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..estate import (
    ESTATE_LAW_BEFORE_2025_ACT,
    ESTATE_LAW_CURRENT,
    ESTATE_MODE_RECEIPTS,
    EstateTaxPolicy,
)
from ..estate_receipts import STARTING_LAWS
from ..law_of_2017 import JOINT_COMMITTEE_ORDER, LAST_EDITION, Target, parts_in
from ..policies import PolicyType, TaxPolicy
from ..receipts_timing import ITEMIZED_DEDUCTIONS, TimedPart
from ..salt_itemizers import GIFT_RULES_FROM, gift_floor_in
from ..tax_expenditures_core import salt_cap_schedule

ESTATE_LINE = "estate_exemption"
GIFT_FLOOR_LINE = "gift_floor"

#: The law raised its standard deduction and its child credit for 2025 already.
FIRST_TAX_YEAR = 2025
#: The larger estate tax exemption applies to deaths from 2026 on.
FIRST_YEAR_OF_DEATHS = 2026


class _EnactedByYear(TaxPolicy):
    """A part of the law that is worked out for each tax year, on the projection before it."""

    def own_edition(self) -> str | None:
        return LAST_EDITION

    def scores_by_year(self) -> bool:
        return True

    def _in(self, year: int) -> TimedPart:
        """One tax year of this part. Here plus raises revenue."""
        raise NotImplementedError

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        return (self._in(year),)

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """The first year. The engine asks for each year separately."""
        return self._in(self.start_year).static

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        return self._in(self.start_year if year is None else int(year)).static

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        return self._in(self.start_year).response

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        return self._in(int(year)).response


@dataclass
class EnactedIncomeTaxPart(_EnactedByYear):
    """One part of the law's income tax for individuals."""

    #: A name in ``JOINT_COMMITTEE_ORDER``.
    part: str = "rate_cuts"

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.part not in JOINT_COMMITTEE_ORDER:
            raise ValueError(f"part must be one of {JOINT_COMMITTEE_ORDER}, got {self.part!r}")

    def _in(self, year: int) -> TimedPart:
        parts = parts_in(LAST_EDITION, year, JOINT_COMMITTEE_ORDER, Target.ACT_OF_2025)
        return dict(parts)[self.part]


@dataclass
class EnactedGiftFloor(_EnactedByYear):
    """Itemized gifts count above 0.5% of income only."""

    def _in(self, year: int) -> TimedPart:
        raised = gift_floor_in(year, salt_cap_schedule(year), LAST_EDITION)
        return TimedPart(ITEMIZED_DEDUCTIONS, raised, 0.0)


@dataclass
class EnactedEstateExemption(EstateTaxPolicy):
    """Today's estate tax exemption in the place of the older law's."""

    def get_exemption_for_year(self, year: int, policy_active: bool = True) -> float:
        law = ESTATE_LAW_CURRENT if policy_active else self.starting_law
        return STARTING_LAWS[law].exemption(year)


def enacted_part(part: str, duration_years: int = 10) -> TaxPolicy:
    """The policy for one line of the Joint Committee's table."""
    if part == ESTATE_LINE:
        return EnactedEstateExemption(
            name="The 2025 law's estate tax exemption",
            description="An exemption of $15 million a person from 2026, rising with prices",
            policy_type=PolicyType.ESTATE_TAX,
            planning_elasticity=0.0,
            gift_shifting_elasticity=0.0,
            start_year=FIRST_YEAR_OF_DEATHS,
            duration_years=duration_years,
            mode=ESTATE_MODE_RECEIPTS,
            starting_law=ESTATE_LAW_BEFORE_2025_ACT,
        )
    if part == GIFT_FLOOR_LINE:
        return EnactedGiftFloor(
            name="The 2025 law's floor under itemized gifts",
            description="People who itemize deduct only gifts above 0.5% of income, from 2026",
            policy_type=PolicyType.TAX_DEDUCTION,
            start_year=GIFT_RULES_FROM,
            duration_years=duration_years,
        )
    return EnactedIncomeTaxPart(
        name="One part of the 2025 law",
        description="The July 2025 law's own amounts against the law before it",
        policy_type=PolicyType.INCOME_TAX,
        start_year=FIRST_TAX_YEAR,
        duration_years=duration_years,
        part=part,
    )


__all__ = [
    "ESTATE_LINE",
    "FIRST_TAX_YEAR",
    "FIRST_YEAR_OF_DEATHS",
    "GIFT_FLOOR_LINE",
    "EnactedEstateExemption",
    "EnactedGiftFloor",
    "EnactedIncomeTaxPart",
    "enacted_part",
]
