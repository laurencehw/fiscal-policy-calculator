"""
A tax change that is worked out for each tax year, where no rate or yearly amount describes it.

The scoring engine asks a policy what a year raises, how people's response changes that, and when
the money arrives. A subclass answers all three at once, in :meth:`YearlyTaxPolicy.in_tax_year`.
"""

from __future__ import annotations

from .policies_core import TaxPolicy
from .receipts_timing import TimedPart


class YearlyTaxPolicy(TaxPolicy):
    """A change with an answer of its own for each tax year."""

    def in_tax_year(self, year: int) -> TimedPart:
        """One tax year of the change. Here plus raises revenue."""
        raise NotImplementedError

    def scores_by_year(self) -> bool:
        return True

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        return (self.in_tax_year(year),)

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """The first year. The engine asks for each year separately."""
        return self.in_tax_year(self.start_year).static

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        return self.in_tax_year(self.start_year if year is None else int(year)).static

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        return self.in_tax_year(self.start_year).response

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        return self.in_tax_year(int(year)).response


__all__ = ["YearlyTaxPolicy"]
