"""
Extending the 2017 tax law (TCJA) past 2025.

Most of what the law did for individuals, and its larger estate tax exemption, were due to end
after 2025. This policy keeps them, in whole or in part, and its cost is measured against the
law that would then have come back. Congress made most of the law permanent in July 2025, so the
pages that use the policy are archived.

* The income tax comes from tax returns, taxed under both laws
  (:mod:`fiscal_model.law_of_2017`). Each part of the law is counted on top of the ones before
  it, in CBO's order, and an extension of some parts stacks only those.
* The estate tax comes from CBO's receipts and the counts of taxable estates
  (:mod:`fiscal_model.estate_receipts`).
* Both follow the projection in use if the law still ends in it, and otherwise January 2025, the
  last one where it does. The estate tax exemption alone rises with the prices of the projection
  in use.

What CBO, the Congressional Research Service and the Penn Wharton Budget Model published for the
same parts is in ``data_files/tcja/``. It is there to compare with, and no score reads it. Until
December 2026 the scores repeated those amounts
(``planning/lanes/REVIEW_tcja_extension_scope.md``). The plan for this method, with its checks and
what it misses, is ``planning/lanes/REVIEW_law_of_2017_from_returns.md``.

Two things that the $4.6 trillion usually quoted for the law includes are left out: $605 billion
of interest on the added debt, which no other score here counts, and $550 billion of business
provisions.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import ClassVar

import numpy as np

from .estate import create_tcja_estate_extension
from .law_of_2017 import CBO_ORDER, SALT_CAP_LIFTED, edition_of_the_older_law, parts_in
from .policies import PolicyType, TaxPolicy
from .receipts_timing import Arrival, TimedPart, into_fiscal_years

#: The first year the expiring provisions would be gone.
FIRST_EXPIRED_YEAR = 2026


@dataclass(frozen=True)
class TCJAPart:
    """One part of the law and the policy switch that extends it."""

    key: str
    switch: str
    name: str
    description: str


#: The parts in the order they are counted in.
TCJA_PARTS: tuple[TCJAPart, ...] = (
    TCJAPart(
        "rate_cuts",
        "extend_rate_cuts",
        "Individual rate cuts",
        "Rates of 10, 12, 22, 24, 32, 35 and 37 percent instead of 10, 15, 25, 28, 33, 35 "
        "and 39.6 percent",
    ),
    TCJAPart(
        "ctc_expansion",
        "extend_ctc_expansion",
        "Larger child tax credit",
        "A credit of $2,000 per child instead of $1,000, and $500 for other dependents",
    ),
    TCJAPart(
        "amt_relief",
        "extend_amt_relief",
        "Larger AMT exemption",
        "Higher exemptions and phase-out thresholds for the alternative minimum tax",
    ),
    TCJAPart(
        "standard_deduction",
        "extend_standard_deduction",
        "Larger standard deduction",
        "A standard deduction nearly twice its earlier size",
    ),
    TCJAPart(
        "itemized_limits",
        "keep_itemized_limits",
        "Limits on itemized deductions",
        "The $10,000 cap on state and local tax deductions and the end of the deduction for "
        "work costs, less the limit on all deductions that the law dropped. Together they raise "
        "revenue",
    ),
    TCJAPart(
        "exemption_elimination",
        "keep_exemption_elimination",
        "No personal exemptions",
        "The end of the deduction for each person on a return, which raises revenue",
    ),
    TCJAPart(
        "passthrough_deduction",
        "extend_passthrough_deduction",
        "Business income deduction",
        "A 20 percent deduction for income from businesses taxed on their owners' returns "
        "(section 199A)",
    ),
    TCJAPart(
        "estate_exemption",
        "extend_estate_exemption",
        "Larger estate tax exemption",
        "An estate and gift tax exemption twice its earlier size",
    ),
)

ESTATE_PART = "estate_exemption"
#: CBO's receipts say what arrives in each fiscal year.
_BY_FISCAL_YEAR = Arrival(1.0)


@dataclass
class TCJAExtensionPolicy(TaxPolicy):
    """Extend the expiring provisions of the 2017 tax law, in whole or in part.

    A cost relative to a law under which they expire after 2025.
    """

    extend_rate_cuts: bool = True
    extend_standard_deduction: bool = True
    #: True keeps personal exemptions at zero, which raises revenue.
    keep_exemption_elimination: bool = True
    #: The law's changes to itemized deductions, mostly the $10,000 SALT cap.
    keep_itemized_limits: bool = True
    #: False drops the SALT cap and keeps the other limits. It changes nothing
    #: when ``keep_itemized_limits`` is False, because the cap is gone already.
    keep_salt_cap: bool = True
    extend_ctc_expansion: bool = True
    extend_passthrough_deduction: bool = True
    extend_estate_exemption: bool = True
    extend_amt_relief: bool = True
    #: Nothing reads this any more. It stood for what CBO counts beyond the parts that CRS lists.
    #: It stays because a shared link's fingerprint covers every field.
    extend_other_provisions: bool = True

    #: What the page's table of parts is a table of, and what stands under it.
    #: ``tests/test_law_of_2017.py`` works out the two amounts.
    parts_of: ClassVar[str] = "extension"
    parts_note: ClassVar[str] = (
        "Each part is counted on top of the ones above it, in the order CBO used, so another "
        "order would split the total differently. The part for the minimum tax is the least "
        "certain. In 2026 the older tax comes to $62B on the tax returns I use and to $76B in "
        "CBO's projection of January 2025."
    )

    @property
    def lifts_salt_cap(self) -> bool:
        """True when the law is extended without its SALT cap."""
        return self.keep_itemized_limits and not self.keep_salt_cap

    def extended_parts(self) -> tuple[TCJAPart, ...]:
        """The parts of the law this policy extends."""
        return tuple(part for part in TCJA_PARTS if getattr(self, part.switch))

    def own_edition(self) -> str | None:
        return edition_of_the_older_law()

    def scores_by_year(self) -> bool:
        return True

    def _active_years(self) -> range:
        return range(self.start_year, self.start_year + self.duration_years)

    def _parts_by_arrival(self, year: int) -> dict[str, TimedPart]:
        """One tax year of the extension, part by part. Here plus raises revenue."""
        keys = {part.key for part in self.extended_parts()}
        in_order = tuple(part for part in CBO_ORDER if part in keys)
        parts = dict(
            parts_in(
                edition_of_the_older_law(), year, in_order, cap_lifted=self.lifts_salt_cap
            )
        )
        if ESTATE_PART in keys:
            parts[ESTATE_PART] = TimedPart(_BY_FISCAL_YEAR, self._estate_receipts(year), 0.0)
        if SALT_CAP_LIFTED in parts:
            # The cap is taken off the whole extension, so it comes last.
            parts[SALT_CAP_LIFTED] = parts.pop(SALT_CAP_LIFTED)
        return parts

    def _estate_receipts(self, fiscal_year: int) -> float:
        """What the larger exemption adds to a fiscal year's receipts, so minus lowers them."""
        # The tax on the deaths of the policy's last year is paid in the year after it.
        estate = create_tcja_estate_extension(self.start_year, self.duration_years + 1)
        return estate.receipts_effect(fiscal_year)

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        return tuple(self._parts_by_arrival(year).values())

    def _by_fiscal_year(self, years: Iterable[int]) -> dict[str, np.ndarray]:
        """What each part adds to the deficit in each of some fiscal years that follow each other."""
        wanted = [int(year) for year in years]
        # The first of them still gets money from the tax year before it.
        first = wanted[0] - 1
        taxed = [
            self._parts_by_arrival(year) if self.is_active(year) else {}
            for year in (first, *wanted)
        ]
        found: dict[str, np.ndarray] = {}
        for name in max(taxed, key=len):
            static, response = into_fiscal_years(
                [(parts[name],) if name in parts else () for parts in taxed],
                in_force_before=self.is_active(first - 1) and first > FIRST_EXPIRED_YEAR,
            )
            found[name] = (response - static)[1:]
        return found

    def parts_over(self, years: Iterable[int]) -> dict[str, float]:
        """What each part comes to in the fiscal years ``years``. Plus raises the deficit."""
        return {name: float(cost.sum()) for name, cost in self._by_fiscal_year(years).items()}

    def costs_of_a_tax_year(self, year: int) -> dict[str, float]:
        """What each part costs for the incomes and deaths of ``year``, whenever it is paid."""
        costs = {
            name: part.response - part.static
            for name, part in self._parts_by_arrival(year).items()
        }
        if ESTATE_PART in costs:
            costs[ESTATE_PART] = -self._estate_receipts(year + 1)
        return costs

    def fiscal_year_cost(self, year: int) -> float:
        """What the extension adds to the deficit in fiscal ``year``, $ billions."""
        return sum(self.parts_over((year,)).values())

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """The average tax year of the policy's own window."""
        years = self._active_years()
        return sum(
            self.estimate_static_revenue_effect_for_year(baseline_revenue, year=year)
            for year in years
        ) / len(years)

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
        return sum(part.static for part in self._parts_by_arrival(int(year)).values())

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """The response in the average tax year of the policy's own window."""
        years = self._active_years()
        return sum(
            self.estimate_behavioral_offset_for_year(static_effect, year) for year in years
        ) / len(years)

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """Only the lower rates have a response. The other parts have none."""
        return sum(part.response for part in self._parts_by_arrival(int(year)).values())

    def get_component_breakdown(self) -> dict[str, dict]:
        """Each extended part's cost over the policy's window, after people respond."""
        texts = {part.key: (part.name, part.description) for part in TCJA_PARTS}
        texts[SALT_CAP_LIFTED] = (
            "No SALT cap",
            "The cost of dropping the $10,000 cap on state and local tax deductions",
        )
        costs = self.parts_over(self._active_years())
        return {
            key: {
                "name": texts[key][0],
                "description": texts[key][1],
                "ten_year_cost": costs[key],
                "annual_cost": costs[key] / self.duration_years,
                "is_offset": costs[key] < 0,
            }
            for key in costs
        }


def create_tcja_extension(
    extend_all: bool = True,
    keep_salt_cap: bool = True,
    extend_rate_cuts: bool = True,
    extend_standard_deduction: bool = True,
    keep_exemption_elimination: bool = True,
    extend_passthrough: bool = True,
    extend_ctc: bool = True,
    extend_estate: bool = True,
    extend_amt: bool = True,
    start_year: int = FIRST_EXPIRED_YEAR,
    duration_years: int = 10,
) -> TCJAExtensionPolicy:
    """
    Extend the 2017 tax law, in whole or in part.

    Args:
        extend_all: Extend every individual and estate provision. The other
            ``extend_*`` and ``keep_exemption_elimination`` arguments are then
            ignored.
        keep_salt_cap: With ``extend_all``, False drops the SALT cap and keeps
            the other limits on itemized deductions. In a partial extension it
            switches all the law's changes to itemized deductions.
        start_year: First tax year of the extension.
        duration_years: Number of tax years.
    """
    if extend_all:
        return TCJAExtensionPolicy(
            name="TCJA Full Extension",
            description="Extend the 2017 tax law's individual and estate provisions past 2025",
            policy_type=PolicyType.INCOME_TAX,
            start_year=start_year,
            duration_years=duration_years,
            keep_salt_cap=keep_salt_cap,
        )
    return TCJAExtensionPolicy(
        name="TCJA Partial Extension",
        description="Extend selected provisions of the 2017 tax law past 2025",
        policy_type=PolicyType.INCOME_TAX,
        start_year=start_year,
        duration_years=duration_years,
        extend_rate_cuts=extend_rate_cuts,
        extend_standard_deduction=extend_standard_deduction,
        keep_exemption_elimination=keep_exemption_elimination,
        keep_itemized_limits=keep_salt_cap,
        extend_ctc_expansion=extend_ctc,
        extend_passthrough_deduction=extend_passthrough,
        extend_estate_exemption=extend_estate,
        extend_amt_relief=extend_amt,
        extend_other_provisions=False,
    )


def create_tcja_repeal_salt_cap() -> TCJAExtensionPolicy:
    """Extend the 2017 tax law without its SALT cap."""
    policy = create_tcja_extension(extend_all=True, keep_salt_cap=False)
    policy.name = "TCJA Extension (No SALT Cap)"
    policy.description = (
        "Extend the 2017 tax law's individual and estate provisions past 2025, without the "
        "$10,000 cap on state and local tax deductions"
    )
    return policy
