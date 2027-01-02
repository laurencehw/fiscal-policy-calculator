"""
A tax on carbon dioxide (CO2), worked out from emissions, year by year.

The method is the one in CBO's Carbon Price Model (github.com/US-CBO/carbon-price-model,
December 2026), which CBO describes in its Working Paper 2021-16. This is an own version
written from CBO's documents and code. ``tests/test_carbon_tax.py`` holds it to the results
that CBO publishes with the model.

The CO2 without the tax
-----------------------
There are three groups: electric power, transportation, and one for homes, offices and
industry. Each starts from the count of its emissions in 2024 and grows as the Energy
Information Administration (EIA) projects.

What the tax does to it
-----------------------
Buyers already pay something for the energy that a ton of CO2 comes from: about $230 in
electricity and $340 in fuel for cars, trucks and planes. The tax raises that price. The CO2 that is left is the new
price over the old one, to the power of a sensitivity below zero, which CBO drew from a study
of 2018 with more than a dozen models of the energy system. It is largest for electric power
and grows with the years since the start.
Companies deduct the tax from their income, so its size after income tax is what counts.

The money
---------
The tax of a calendar year times the CO2 that is left. CBO and the Joint Committee count a
tax like this net of what it takes from the income and payroll taxes. The percentages are
the ones under the tariff pages, each for its calendar year. Most of a year's money arrives
in the same fiscal year and the rest in the next, in the proportion that the Joint Committee
had for two taxes on coal that ran for one calendar year each.

Older years
-----------
A comparison with an older published score runs on the emissions, prices and percentages of
its time. ``CASES`` has a set for each.

Limits
------
CO2 from burning fuel only, unless ``taxes_other_gases`` is set, which adds what one of
CBO's own options reaches. CBO says that for $50 a ton its formula gives about 6% too much
after ten years. See ``planning/lanes/REVIEW_carbon_tax.md`` and
``planning/lanes/REVIEW_carbon_tax_older_volumes.md``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from math import log
from pathlib import Path
from typing import NamedTuple

from . import projections_by_date
from .cbo_baseline_data import economic_tables
from .cbo_tax_parameters import CPI_U, parameter
from .edition import current_edition
from .policies import PolicyType, TaxPolicy
from .tariff_model import offset_rate

FOLDER = Path(__file__).parent / "data_files" / "energy"

POWER, TRANSPORT, OTHER = "power", "transport", "other"
GROUPS = (POWER, TRANSPORT, OTHER)


class EnergyCase(NamedTuple):
    """One set of emissions and prices in ``data_files/energy/``."""

    name: str
    #: The prices are in dollars of this year.
    price_year: int
    #: The CBO projection whose prices go with it. None is the one the site runs on, and ""
    #: stands for the prices that come with the set itself.
    edition: str | None = None
    #: The older projection of CBO's that a tax which rises with consumer prices takes them from,
    #: and the GDP price index with them: a key of ``projections_by_date``.
    prices_of: str = ""
    #: The Joint Committee's document with the percentages of its time, in ``older_offsets.csv``.
    #: Empty stands for the newest one.
    offsets: str = ""


#: The sets that ``scripts/build_energy_inputs.py`` writes.
CASES = {
    # Without the limits on emissions from power plants, cars and trucks that ended in 2026.
    "today": EnergyCase("EIA's outlook of April 2026 under today's rules", 2025),
    "cbo_2026": EnergyCase("The inputs of CBO's model of December 2026", 2025, edition=""),
    "cbo_2024": EnergyCase(
        "CBO's emissions of November 2024 with the prices of EIA's outlook of March 2023",
        2022,
        edition="cbo_feb_2024",
        offsets="JCX-9-24",
    ),
    "eia_2018": EnergyCase(
        "EIA's outlook of February 2018",
        2017,
        edition="",
        prices_of="cbo_apr_2018",
        offsets="JCX-8-18",
    ),
    "eia_2020": EnergyCase(
        "EIA's outlook of January 2020",
        2019,
        edition="",
        prices_of="cbo_sep_2020",
        offsets="JCX-6-20",
    ),
    "eia_2023": EnergyCase(
        "EIA's outlook of March 2023",
        2022,
        edition="",
        prices_of="cbo_may_2022",
        offsets="JCX-6-22",
    ),
}


class Curve(NamedTuple):
    """How the CO2 of one group answers to its price: CBO's equation (``set_parameters.do``).

    The first year of the tax is year one. With ``a`` the log of one plus the number of the
    year, up to nine, and ``b`` the log of one plus the years after the ninth, the sensitivity
    at a price ``p`` is::

        start + years * a + later * b + 2 * log(p) * (years_by_price * a + later_by_price * b)
    """

    start: float
    years: float = 0.0
    later: float = 0.0
    years_by_price: float = 0.0
    later_by_price: float = 0.0


CURVES = {
    POWER: Curve(-0.7228854, years=1.161952, years_by_price=-0.2169173, later_by_price=0.0092352),
    TRANSPORT: Curve(-0.2980034, later=-0.0014528, years_by_price=-0.0010243),
    OTHER: Curve(-0.1558319, years=0.0950861, years_by_price=-0.018075, later_by_price=0.0009574),
}


class Energy(NamedTuple):
    """One group in one calendar year, without the tax."""

    #: Million metric tons.
    co2: float
    #: What buyers pay for the energy that a metric ton comes from, in dollars of the case's year.
    price: float
    #: The part of a tax that companies save in income tax.
    income_tax_saved: float


class Besides(NamedTuple):
    """What one of CBO's taxes reaches besides CO2 from energy, and the case's price indexes."""

    co2_not_from_energy: float | None
    other_gases: float | None
    price_index: float | None
    consumer_prices: float | None


def _rows(name: str) -> list[dict[str, str]]:
    with (FOLDER / name).open(encoding="utf-8") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


def _same_fiscal_year() -> float:
    years = _rows("fuel_taxes_of_one_year.csv")
    first = sum(float(row["same_fiscal_year"]) for row in years)
    return first / (first + sum(float(row["next_fiscal_year"]) for row in years))


#: The part of a calendar year's tax that arrives in the fiscal year of the same number.
IN_THE_SAME_FISCAL_YEAR = _same_fiscal_year()


@lru_cache(maxsize=1)
def _groups() -> dict[tuple[str, int, str], Energy]:
    return {
        (row["case"], int(row["year"]), row["group"]): Energy(
            float(row["co2"]), float(row["price"]), float(row["income_tax_saved"])
        )
        for row in _rows("co2_by_group.csv")
    }


@lru_cache(maxsize=1)
def _besides() -> dict[tuple[str, int], Besides]:
    names = Besides._fields
    return {
        (row["case"], int(row["year"])): Besides(*(float(row[n]) if row[n] else None for n in names))
        for row in _rows("other_gases_and_prices.csv")
    }


@lru_cache(maxsize=1)
def _older_offsets() -> dict[tuple[str, int], float]:
    return {(row["document"], int(row["year"])): float(row["offset"]) for row in _rows("older_offsets.csv")}


def lost_in_other_taxes(case: str, year: int) -> float:
    """What a dollar of the tax takes from income and payroll taxes in a calendar year."""
    document = CASES[case].offsets
    return _older_offsets()[document, year] if document else offset_rate(year)


def energy_in(case: str, year: int) -> dict[str, Energy]:
    """The three groups of ``case`` in one calendar year, without a tax."""
    try:
        return {group: _groups()[case, year, group] for group in GROUPS}
    except KeyError:
        raise ValueError(f"no emissions for {year} in the set {case!r}") from None


def price_index(case: str, year: int, edition: str | None = None) -> float:
    """GDP price index of a calendar year that goes with ``case``.

    Only its ratio between two years is used. CBO's projections have it by fiscal year, and a
    calendar year has nine months in the fiscal year of the same number and three in the next.
    """
    own = CASES[case].edition
    if own == "":
        index = _besides()[case, year].price_index
        if index is None:
            raise ValueError(f"no price index for {year} in the set {case!r}")
        return index
    table = economic_tables()[edition or own or current_edition()]

    def of_fiscal(number: int) -> float:
        return table["nominal_gdp"][number] / table["real_gdp"][number]

    now = of_fiscal(year)
    # After a projection's last year prices rise as in that year.
    after = of_fiscal(year + 1) if year + 1 in table["real_gdp"] else now**2 / of_fiscal(year - 1)
    return 0.75 * now + 0.25 * after


def consumer_prices(case: str, year: int, edition: str | None = None) -> float:
    """Consumer prices (CPI-U) of a calendar year. Only the ratio between two years is used.

    An older set has one projection of its time, whatever ``edition`` says. CBO's table of tax
    parameters goes by tax year, and the value of one is the average of the 12 months to August
    of the year before it.
    """
    own = CASES[case]
    if own.prices_of:
        return projections_by_date.consumer_prices(own.prices_of)[year]
    if own.edition == "":
        index = _besides()[case, year].consumer_prices
        if index is None:
            raise ValueError(f"no consumer prices for {year} in the set {case!r}")
        return index
    return parameter(edition or own.edition or current_edition(), CPI_U, year + 1)


def sensitivity(group: str, price: float, price_with_tax: float, years: int) -> float:
    """Fall in the log of CO2 for a rise of one in the log of its price, as a negative number.

    The average of CBO's equation at the price without and with the tax, in the ``years``-th
    year of the tax.
    """
    curve = CURVES[group]
    early = log(1 + min(years, 9))
    late = log(1 + max(years - 9, 0))
    by_price = curve.years_by_price * early + curve.later_by_price * late
    return (
        curve.start
        + curve.years * early
        + curve.later * late
        + (log(price) + log(price_with_tax)) * by_price
    )


class YearOfCarbonTax(NamedTuple):
    """One fiscal year, $ billions. Every part has the sign of the change."""

    #: The tax on the CO2 there would be without it.
    owed: float
    #: The part of it that is not paid because there is less CO2.
    lost_to_less_co2: float
    #: What the rest takes from income and payroll taxes.
    lost_in_other_taxes: float

    @property
    def response(self) -> float:
        """Everything that is taken off the tax owed."""
        return self.lost_to_less_co2 + self.lost_in_other_taxes

    @property
    def revenue(self) -> float:
        return self.owed - self.response


@dataclass
class CarbonTaxPolicy(TaxPolicy):
    """A tax per metric ton of CO2 that rises every year."""

    policy_type: PolicyType = PolicyType.EXCISE_TAX
    #: Dollars per metric ton in the first year.
    carbon_tax_per_ton: float = 50.0
    #: Rise per year.
    carbon_tax_growth_rate: float = 0.05
    #: Whether consumer prices are added to that rise, as in CBO's options.
    rises_with_prices: bool = False
    #: The set of emissions and prices, a key of ``CASES``.
    energy: str = "today"
    #: Add what one of CBO's options reaches besides CO2 from energy.
    taxes_other_gases: bool = False
    #: The CBO projection for consumer prices and the price index, where it is not the one the
    #: site runs on. An older set has its own.
    edition: str | None = None
    #: Count the tax of calendar years, as some published scores do.
    calendar_years: bool = False
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        self.policy_type = PolicyType.EXCISE_TAX
        super().__post_init__()
        if self.carbon_tax_per_ton < 0:
            raise ValueError("carbon_tax_per_ton is an amount of dollars, zero or more")
        if self.energy not in CASES:
            raise ValueError(f"unknown set of emissions {self.energy!r}")

    def own_edition(self) -> str | None:
        """The projection of CBO's whose consumer prices the tax rises with."""
        now = CASES[self.energy]
        return (now.prices_of or self.edition or now.edition or None) if self.rises_with_prices else None

    # -- One calendar year --------------------------------------------------

    def tax_in(self, year: int) -> float:
        """Dollars per metric ton in a calendar year. The tax starts with ``start_year``."""
        years = year - self.start_year
        if years < 0:
            return 0.0
        tax = self.carbon_tax_per_ton * (1 + self.carbon_tax_growth_rate) ** years
        if self.rises_with_prices and years:
            # Last year's prices over those of the year before the start, as in CBO's model.
            before, last = (
                consumer_prices(self.energy, y, self.edition) for y in (self.start_year - 1, year - 1)
            )
            tax *= last / before
        return tax

    def co2_without_tax(self, year: int) -> dict[str, float]:
        """Million metric tons by group."""
        return {group: now.co2 for group, now in energy_in(self.energy, year).items()}

    def co2_with_tax(self, year: int) -> dict[str, float]:
        """Million metric tons by group that are left with the tax."""
        return {
            group: now.co2 * self._share_left(group, now, year, now.income_tax_saved)
            for group, now in energy_in(self.energy, year).items()
        }

    def sensitivity_in(self, year: int) -> dict[str, float]:
        """The sensitivity of each group in a calendar year."""
        found = {}
        for group, now in energy_in(self.energy, year).items():
            price, tax = self._in_real_dollars(now, year)
            found[group] = sensitivity(group, price, price + tax, year - self.start_year + 1)
        return found

    def _in_real_dollars(self, now: Energy, year: int) -> tuple[float, float]:
        """Price and tax of a ton in dollars of the year before the start, as in CBO's model."""
        before = self._index(self.start_year - 1)
        price = now.price * before / self._index(CASES[self.energy].price_year)
        return price, self.tax_in(year) * before / self._index(year)

    def _index(self, year: int) -> float:
        """The price index from the projection whose consumer prices the tax rises with."""
        older = CASES[self.energy].prices_of
        if older and self.rises_with_prices:
            return projections_by_date.gdp_prices(older)[year]
        return price_index(self.energy, year, self.edition)

    def _share_left(self, group: str, now: Energy, year: int, income_tax_saved: float) -> float:
        if year < self.start_year or not self.carbon_tax_per_ton:
            return 1.0
        price, tax = self._in_real_dollars(now, year)
        power = sensitivity(group, price, price + tax, year - self.start_year + 1)
        return float((1 + tax * (1 - income_tax_saved) / price) ** power)

    def besides_energy(self, year: int) -> tuple[float, float]:
        """Million tons that the tax reaches besides CO2 from energy, without it and with it.

        CBO's model lets the CO2 that is not from energy fall as the whole CO2 from energy
        would if companies could not deduct the tax, and keeps the other gases as they are.
        """
        if not self.taxes_other_gases:
            return 0.0, 0.0
        row = _besides()[self.energy, year]
        if row.co2_not_from_energy is None or row.other_gases is None:
            raise ValueError(f"no other gases in the set {self.energy!r}")
        groups = energy_in(self.energy, year)
        left = sum(now.co2 * self._share_left(group, now, year, 0.0) for group, now in groups.items())
        share = left / sum(now.co2 for now in groups.values())
        return (
            row.co2_not_from_energy + row.other_gases,
            row.co2_not_from_energy * share + row.other_gases,
        )

    def paid_in(self, year: int) -> tuple[float, float]:
        """The tax of a calendar year, $ billions: on the CO2 without it, and on what is left."""
        if year < self.start_year:
            return 0.0, 0.0
        before, after = self.besides_energy(year)
        before += sum(self.co2_without_tax(year).values())
        after += sum(self.co2_with_tax(year).values())
        return self.tax_in(year) * before / 1000, self.tax_in(year) * after / 1000

    # -- One year of the score ------------------------------------------------

    def in_year(self, year: int) -> YearOfCarbonTax:
        """What the tax does to receipts in one fiscal year, or in one calendar year."""
        now = 1.0 if self.calendar_years else IN_THE_SAME_FISCAL_YEAR
        owed = paid = other = 0.0
        for share, number in ((now, year), (1 - now, year - 1)):
            if share and number >= self.start_year:
                before, left = (share * amount for amount in self.paid_in(number))
                owed += before
                paid += left
                other += left * lost_in_other_taxes(self.energy, number)
        return YearOfCarbonTax(owed, owed - paid, other)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(self, baseline_revenue: float, use_real_data: bool = True) -> float:
        """The first full year. The engine asks for each year separately."""
        return self.in_year(self.start_year + 1).owed

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
    ) -> float:
        """The tax on the CO2 there would be without it, $ billions."""
        return self.in_year(self.start_year + 1 if year is None else int(year)).owed

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """The first full year's response, as a share of ``static_effect``."""
        first = self.in_year(self.start_year + 1)
        return static_effect * first.response / first.owed if first.owed else 0.0

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """Less CO2, and lower income and payroll taxes, for the part that is phased in."""
        now = self.in_year(int(year))
        return static_effect * now.response / now.owed if now.owed else 0.0


def _rising_5_percent(per_ton: float) -> CarbonTaxPolicy:
    return CarbonTaxPolicy(
        name=f"Carbon Tax (\\${per_ton:.0f}/ton)",
        description=(
            f"A tax of \\${per_ton:.0f} per metric ton of carbon dioxide from energy, rising 5% a "
            "year, inflation included."
        ),
        carbon_tax_per_ton=per_ton,
        carbon_tax_growth_rate=0.05,
    )


def create_carbon_tax_50() -> CarbonTaxPolicy:
    """The page ``carbon-tax-50``."""
    return _rising_5_percent(50.0)


def create_carbon_tax_25() -> CarbonTaxPolicy:
    """The page ``carbon-tax-25``."""
    return _rising_5_percent(25.0)
