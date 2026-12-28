"""
Tariffs as policies the calculator can score.

:mod:`fiscal_model.tariff_model` holds the method, which is the one CBO publishes. This
module turns a change in tariffs into a policy for the scoring engine, and holds the
designs the site's pages use.

A year's score has three parts:

1. **Duties owed**, on the imports there would be without the change. This is the static
   estimate.
2. **Duties lost**, because fewer of those goods come and other countries sell more. This
   takes from the added duties and from the ones that were there before.
3. **Other taxes lost.** Duties come out of profits and pay, so the Joint Committee on
   Taxation takes about a quarter off for lower income and payroll taxes.

Parts 2 and 3 are the response, and both differ by year.

A policy that **ends** a tariff is the mirror image of what the tariff brings in: imports
are taken to go back to the path they would have had without it.

The score leaves out what tariffs do to the size of the economy and what other countries
do in return. Two figures are reported beside it, each with an assumption that has no
source: that ``CONSUMER_SHARE`` of the duties owed reaches consumer prices, and that
trading partners answer with tariffs ``RETALIATION`` the size of the ones they face.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace

from .policies import PolicyType, TaxPolicy
from .tariff_model import (
    TARIFFS,
    Breakdown,
    TariffChange,
    YearOfTariffs,
    breakdown,
    duty_on_2024_imports,
    load_flows,
    yearly,
)

#: Assumption. The share of the duties owed that ends up in consumer prices.
CONSUMER_SHARE = 0.6

#: Assumption. Tariffs abroad on US goods, as a share of the US tariffs they answer.
RETALIATION = 0.3

#: US goods exports in 2024, $ billions (Census).
EXPORTS_2024 = 2063.0

#: US households, for a cost per household.
HOUSEHOLDS = 130_000_000

VEHICLES = ("cars", "parts", "trucks")


@dataclass
class TariffPolicy(TaxPolicy):
    """A change in tariffs, scored year by year.

    The change begins in January of ``start_year``, whatever ``change.begins`` says.
    """

    policy_type: PolicyType = PolicyType.EXCISE_TAX
    change: TariffChange = field(default_factory=lambda: TariffChange("all_imports"))
    #: True when the policy ends the tariffs in ``change``.
    ends: bool = False
    #: For a caller with an import base of their own: that base as a share of the 2024
    #: imports the change reaches.
    base_share: float = 1.0
    #: True for a comparison with a document that counts calendar years.
    calendar_years: bool = False

    def __post_init__(self) -> None:
        self.policy_type = PolicyType.EXCISE_TAX
        super().__post_init__()
        if self.base_share < 0:
            raise ValueError("base_share cannot be negative")

    # -- the score ----------------------------------------------------------

    def _change_from_the_start(self) -> TariffChange:
        """``change``, beginning in January of the policy's own first year."""
        return replace(self.change, begins=self.start_year)

    def in_year(self, year: int) -> YearOfTariffs:
        """What the change brings in over ``year``, before the sign of an ended tariff."""
        return yearly(self._change_from_the_start(), year, calendar=self.calendar_years)

    def split(self, first_year: int, last_year: int) -> Breakdown:
        """The net revenue of those fiscal years, by tariff and by the country that sells."""
        return breakdown(self._change_from_the_start(), first_year, last_year)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """Duties owed in the first year, $ billions."""
        return self.estimate_static_revenue_effect_for_year(
            baseline_revenue, use_real_data=use_real_data, year=self.start_year
        )

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int,
        threshold_deflator: float = 1.0,
    ) -> float:
        """Duties owed in ``year`` if imports did not respond, $ billions."""
        sign = -1.0 if self.ends else 1.0
        return sign * self.base_share * self.in_year(year).owed

    def response_share(self, year: int) -> float:
        """The part of the duties owed that the response takes away in ``year``."""
        this = self.in_year(year)
        if not this.owed:
            return 0.0
        return (this.lost_to_response + this.lost_in_other_taxes) / this.owed

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """The first year's response, with the sign of ``static_effect``."""
        return self.response_share(self.start_year) * static_effect

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """The response in ``year``, with the sign of ``static_effect``.

        The same sign makes the engine take it off a tariff's revenue, and off the
        revenue lost when a tariff ends.
        """
        return self.response_share(year) * static_effect

    # -- reported beside the score --------------------------------------------

    def window(self) -> range:
        return range(self.start_year, self.start_year + self.duration_years)

    def trade_summary(self, years: Iterable[int] | None = None) -> dict[str, float]:
        """Totals over ``years`` (the policy's own by default), $ billions.

        ``household_cost`` is in dollars a year.
        """
        chosen = list(self.window() if years is None else years)
        sign = -1.0 if self.ends else 1.0
        scale = sign * self.base_share
        rows = [self.in_year(year) for year in chosen]
        owed = scale * sum(row.owed for row in rows)
        lost = scale * sum(row.lost_to_response for row in rows)
        other = scale * sum(row.lost_in_other_taxes for row in rows)
        consumers = CONSUMER_SHARE * owed
        all_imports = float(load_flows().imports.sum())
        added_points = scale * duty_on_2024_imports(self.change) / all_imports
        return {
            "duties_owed": owed,
            "lost_to_response": lost,
            "lost_in_other_taxes": other,
            "net_revenue": owed - lost - other,
            "consumer_cost": consumers,
            "retaliation_cost": RETALIATION * added_points * EXPORTS_2024 * len(chosen),
            "household_cost": consumers * 1e9 / HOUSEHOLDS / len(chosen) if chosen else 0.0,
        }


# ---------------------------------------------------------------------------
# The site's five pages on the tariffs in force


def create_end_tariffs_since_2025() -> TariffPolicy:
    """End every tariff the calculator prices that was added since January 2025."""
    return TariffPolicy(
        name="End the Tariffs Added Since January 2025",
        description=(
            "Ends the tariffs added since January 2025 on cars, trucks, parts, wood, "
            "metals, Canada, Brazil and 60 other economies, and goes back to 2024's tariffs"
        ),
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("in_force"),
        ends=True,
    )


def create_end_july_2026_tariffs() -> TariffPolicy:
    """End the July 2026 tariffs of 10% to 12.5% on 60 economies."""
    return TariffPolicy(
        name="End the July 2026 Tariffs on 60 Economies",
        description=(
            "Ends the tariffs of 10% to 12.5% that began on 24 July 2026 over forced labor "
            "in supply chains (Section 301)"
        ),
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("in_force", tariffs=("july_2026",)),
        ends=True,
    )


def create_end_metals_tariffs() -> TariffPolicy:
    """Take steel, aluminum and copper back to 2024's tariffs."""
    return TariffPolicy(
        name="End the Metals Tariffs Added Since 2025",
        description=(
            "Ends what was added since January 2025 to the tariffs on steel, aluminum, "
            "copper and goods made of them (Section 232)"
        ),
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("in_force", tariffs=("metals",)),
        ends=True,
    )


def create_end_vehicle_tariffs() -> TariffPolicy:
    """End the tariffs on cars, trucks, buses and parts."""
    return TariffPolicy(
        name="End the Car, Truck and Parts Tariffs",
        description="Ends the 2025 tariffs on cars, trucks, buses and parts (Section 232)",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("in_force", tariffs=VEHICLES),
        ends=True,
    )


def create_all_imports_2_points() -> TariffPolicy:
    """Two points on every import, on top of the tariffs in force."""
    return TariffPolicy(
        name="Raise Tariffs on All Imports by 2 Points",
        description="Adds 2 percentage points to the tariff on every imported good",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("all_imports", rate=0.02, on_top=True),
    )


# ---------------------------------------------------------------------------
# Five designs from 2024 and 2025, each measured from 2024's tariffs


def create_trump_universal_10() -> TariffPolicy:
    """A 10% tariff on goods from every country."""
    return TariffPolicy(
        name="10% Tariff on All Imports",
        description="10% tariff on every imported good, from every country",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("all_imports", rate=0.10),
    )


def create_trump_china_60() -> TariffPolicy:
    """Tariffs on Chinese goods raised to 60% in all."""
    return TariffPolicy(
        name="60% Tariff on China",
        description="Raises the tariff on every good from China to 60% in all",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("total", rate=0.60, country="China"),
    )


def create_auto_tariff_25() -> TariffPolicy:
    """The 25% car and parts tariff as first announced, in March 2025."""
    return TariffPolicy(
        name="25% Car and Parts Tariff, as Announced",
        description=(
            "25% tariff on cars, light trucks and parts as announced in March 2025, before "
            "the agreements with other countries"
        ),
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("cars_2025", rate=0.25),
    )


def create_steel_tariff_25() -> TariffPolicy:
    """The 25% steel and aluminum tariff as it began in March 2025."""
    return TariffPolicy(
        name="25% Steel and Aluminum Tariff, as Announced",
        description=(
            "25% tariff on steel, aluminum and goods made of them as it began in March 2025, "
            "without the exemptions that had grown since 2018"
        ),
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("metals_2025", rate=0.25),
    )


def create_reciprocal_tariffs() -> TariffPolicy:
    """The country-by-country tariffs of 2 April 2025, as announced."""
    return TariffPolicy(
        name="April 2025 Tariffs by Country",
        description="The country-by-country tariffs announced on 2 April 2025, at the announced rates",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("april_2025"),
    )


def create_tariff_on_imports(
    rate: float,
    *,
    country: str = "all",
    import_base_billions: float | None = None,
    name: str = "Custom Tariff",
    description: str = "",
) -> TariffPolicy:
    """A reader's own tariff, on top of the tariffs in force.

    ``import_base_billions`` narrows the tariff to a base of the caller's own, in 2024
    dollars. The goods in it are taken to be like all goods from ``country``.
    """
    return TariffPolicy(
        name=name,
        description=description or f"{rate:.1%} tariff",
        policy_type=PolicyType.EXCISE_TAX,
        change=TariffChange("all_imports", rate=rate, country=country, on_top=True),
        base_share=share_of_imports(import_base_billions, country),
    )


def share_of_imports(base_billions: float | None, country: str = "all") -> float:
    """An import base as a share of the goods bought from ``country`` in 2024."""
    if base_billions is None:
        return 1.0
    flows = load_flows()
    return base_billions / float(flows.imports[flows.from_sellers(country)].sum())


__all__ = [
    "CONSUMER_SHARE",
    "RETALIATION",
    "TARIFFS",
    "TariffChange",
    "TariffPolicy",
    "create_all_imports_2_points",
    "create_auto_tariff_25",
    "create_end_july_2026_tariffs",
    "create_end_metals_tariffs",
    "create_end_tariffs_since_2025",
    "create_end_vehicle_tariffs",
    "create_reciprocal_tariffs",
    "create_steel_tariff_25",
    "create_tariff_on_imports",
    "create_trump_china_60",
    "create_trump_universal_10",
    "share_of_imports",
]
