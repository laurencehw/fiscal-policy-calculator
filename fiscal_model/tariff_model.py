"""
What a change in tariffs brings in, worked out good by good and seller by seller.

A tariff raises the price of a good from one country. Buyers then buy it from another
country, buy something else, or buy less from abroad. The Congressional Budget Office
published the model it uses for this
(https://github.com/US-CBO/conventional-tariff-analysis-model). This module applies the
same formulas, written again from CBO's code, to about 11,300 goods and 221 countries.
American goods that come back and military goods are left out, as in CBO's model.

How it works
------------
Take one calendar year, and for each good from each country the duty paid in 2024
(``old``) and the duty that is added (``added``), both as shares of the import value.

1. **Price.** It rises by ``(1 + old + 0.95 * added) / (1 + old)``. Sellers abroad absorb
   5% of the added duty.
2. **Response.** Within a good, buyers move toward the countries whose price rose least.
   Within an industry, they move toward the goods whose price rose least, two thirds as
   easily. An industry's imports as a whole fall with its average price, half as easily.
   Each industry has its own elasticity.
3. **Time.** The response starts at about a third of its size in the first twelve months
   and is complete after ten years.
4. **Growth.** Without the tariff, imports grow as CBO projected in January 2025.
5. **Money.** Revenue changes by the added duty on the imports that remain, less the old
   duty on those that don't.
6. **Other taxes.** Incomes fall by what the tariff takes, so income and payroll taxes do
   too. The Joint Committee on Taxation publishes the share, about 24%.
7. **Fiscal years.** A fiscal year gets 70.24% of its own calendar year and 29.76% of the
   one before.

``scripts/build_tariff_tables.py`` builds the tables of goods, imports and elasticities.
``tariffs_in_force.csv`` holds today's rates and is written by hand.
``scripts/check_tariff_method.py`` gives this module CBO's inputs for the tariffs of
November 2025 and gets CBO's published result back.

Limits
------
* Retaliation by other countries and the effect on output are left out, as in every
  conventional estimate.
* "15% in all" counts the regular duty of 2024. For Chinese goods that is the duty paid
  less 25 points, the tariff of 2018 on most of them.
* The tariffs on patented drugs, certain chips, polysilicon, drones and quartz, and the
  end of the exemption for small parcels, have no public list good enough to price.

``planning/lanes/REVIEW_tariffs_in_force.md`` has the choices, the checks and the outcome.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data_files" / "trade"

#: The day whose tariffs the pages score.
TODAY = date(2026, 12, 27)

#: Share of an added duty that sellers abroad absorb in their price (CBO's assumption).
ABSORBED_ABROAD = 0.05

#: What an industry's elasticity between countries is divided by, between its goods and
#: between its imports and what is made here (CBO's assumptions).
BETWEEN_GOODS = 1.5
BETWEEN_IMPORTS_AND_HOME = 2.0

#: The part of a calendar year's duties that the fiscal year of the same number gets (CBO).
SAME_FISCAL_YEAR = 0.7024

#: Year of the import table, and the first year of CBO's path for the tariffs of 2025.
IMPORT_YEAR = 2024
PATH_BEGINS = 2025

#: The tariff of 2018 on most Chinese goods. It does not count toward "15% in all".
CHINA_2018 = 0.25

#: The rate announced for the European Union in April 2025 (Executive Order 14257, Annex I).
APRIL_2025_EUROPEAN_UNION = 0.20
APRIL_2025_BASELINE = 0.10

#: Share of a car that is made in the United States when it enters under the agreement
#: with Canada and Mexico (CBO's settings).
US_CONTENT_OF_CARS = {"Canada": 0.50, "Mexico": 0.35}

SECTION_232 = ("cars", "parts", "trucks", "wood", "metals")
#: Every tariff in ``tariffs_in_force.csv``, in the order a breakdown lists them.
TARIFFS = (*SECTION_232, "july_2026", "brazil", "canada")
#: What a page calls each of them.
TARIFF_NAMES = {
    "cars": "Cars",
    "parts": "Car and truck parts",
    "trucks": "Trucks and buses",
    "wood": "Lumber, furniture and cabinets",
    "metals": "Steel, aluminum, copper and goods made of them",
    "july_2026": "The July 2026 tariffs on 60 economies",
    "brazil": "The extra tariff on Brazil",
    "canada": "The tariff on listed goods from Canada",
}

Array = np.ndarray[Any, np.dtype[Any]]


def _table(name: str, **options: Any) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, comment="#", keep_default_na=False, **options)


def _numbers(column: pd.Series) -> Array:
    """A column whose empty cells mean zero."""
    return pd.to_numeric(column.replace("", "0")).to_numpy(dtype=float)


@dataclass(frozen=True)
class Flows:
    """Imports of 2024: one entry for each good from each seller.

    Goods from Canada and Mexico have two entries, for what enters under the trade
    agreement and for the rest.
    """

    goods: pd.DataFrame
    sellers: pd.DataFrame
    good: Array
    seller: Array
    imports: Array
    old: Array
    agreement: Array
    country_exempt: Array
    #: Industry of each good, and the elasticity between countries of each industry.
    industry: Array
    elasticity: Array
    #: Imports of each good in a later year beside 2024, without the added tariffs.
    growth: Mapping[int, Array]

    def of_good(self, column: str) -> Array:
        """A column of the table of goods, for every flow."""
        return np.asarray(self.goods[column].to_numpy()[self.good])

    def from_sellers(self, names: str) -> Array:
        """Which flows come from the sellers a cell of ``tariffs_in_force.csv`` names."""
        sellers = self.sellers
        chosen = np.zeros(len(sellers), dtype=bool)
        for name in names.split(";"):
            if name == "all":
                chosen[:] = True
            elif name == "European Union":
                chosen |= sellers.european_union.eq("1").to_numpy()
            else:
                matches = (sellers.name.eq(name) | sellers.july_2026.eq(name)).to_numpy()
                if not matches.any():
                    raise ValueError(f"no country called {name!r} in tariff_countries.csv")
                chosen |= matches
        return np.asarray(chosen[self.seller])

    def imports_in(self, year: int) -> Array:
        """Imports of each flow in ``year`` without the added tariffs, $ billions."""
        last = max(self.growth)
        if year <= last:
            return np.asarray(self.imports * self.growth[year][self.good])
        yearly = self.growth[last] / self.growth[last - 1]
        return np.asarray(
            self.imports * (self.growth[last] * yearly ** (year - last))[self.good]
        )

    def share_left(self, price: Array, size: float, imports: Array | None = None) -> Array:
        """Share of each flow that still arrives when its price is multiplied by ``price``.

        ``size`` is how much of the response has built up. ``imports`` are the flows it
        starts from, those of 2024 if left out.
        """
        weight = self.imports if imports is None else imports
        n_goods, n_industries = len(self.industry), len(self.elasticity)

        between_countries = _not_one(self.elasticity * size)[self.industry]
        of_good = np.bincount(self.good, weight, n_goods)
        in_good = weight / of_good[self.good]
        power = between_countries[self.good]
        good_price = np.bincount(self.good, in_good * price ** (1 - power), n_goods) ** (
            1 / (1 - between_countries)
        )
        within_good = (good_price[self.good] / price) ** power

        between_goods = _not_one(self.elasticity * size / BETWEEN_GOODS)
        of_industry = np.bincount(self.industry, of_good, n_industries)
        in_industry = of_good / of_industry[self.industry]
        power = between_goods[self.industry]
        industry_price = np.bincount(
            self.industry, in_industry * good_price ** (1 - power), n_industries
        ) ** (1 / (1 - between_goods))
        within_industry = (industry_price[self.industry] / good_price) ** power

        all_imports = industry_price ** (-self.elasticity * size / BETWEEN_IMPORTS_AND_HOME)
        by_good = within_industry * all_imports[self.industry]
        return np.asarray(within_good * by_good[self.good])


def _not_one(elasticity: Array) -> Array:
    """The formulas divide by one less the elasticity."""
    return np.where(np.abs(elasticity - 1) < 1e-6, 1 + 1e-6, elasticity)


@lru_cache(maxsize=1)
def load_flows() -> Flows:
    """The tables of ``scripts/build_tariff_tables.py``, ready for :class:`Flows`."""
    goods = _table("tariff_goods.csv", dtype=str)
    sellers = _table("tariff_countries.csv", dtype=str)
    rows = _table("tariff_imports_2024.csv", dtype={"good": str, "country": str})
    share = _numbers(rows.agreement.astype(str))
    exempt = _numbers(rows.country_exempt.astype(str))

    # What enters under the agreement comes after everything else.
    under = np.flatnonzero(share > 0)
    entry = np.concatenate([np.arange(len(rows)), under])
    agreement = np.arange(len(entry)) >= len(rows)
    part = np.where(agreement, share[entry], 1 - share[entry])
    entry, agreement, part = (values[part > 0] for values in (entry, agreement, part))

    imports = rows.imports.to_numpy(dtype=float) / 1e6
    old = rows.duties.to_numpy(dtype=float) / rows.imports.to_numpy(dtype=float)

    industries = _table("tariff_elasticities.csv", dtype={"sector": str})
    industry = pd.Index(industries.sector).get_indexer(goods.sector)
    table = _table("tariff_import_growth.csv").set_index("year")
    beside_2024 = table / table.loc[IMPORT_YEAR]
    growth = {
        int(year): beside_2024.loc[year, goods.growth].to_numpy(dtype=float)
        for year in beside_2024.index
        if year >= IMPORT_YEAR
    }
    return Flows(
        goods=goods,
        sellers=sellers,
        good=pd.Index(goods.good).get_indexer(rows.good)[entry],
        seller=pd.Index(sellers.country).get_indexer(rows.country)[entry],
        imports=(imports[entry] * part),
        old=old[entry],
        agreement=agreement,
        country_exempt=exempt[entry],
        industry=industry,
        elasticity=industries.elasticity.to_numpy(dtype=float),
        growth=MappingProxyType(growth),
    )


# --------------------------------------------------------------------------------------
# Rates
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Rate:
    """One row of ``tariffs_in_force.csv``. ``rate`` is a share here."""

    tariff: str
    goods: str
    countries: str
    scope: str
    rule: str
    rate: float
    begins: date | None
    since: date
    source: str
    note: str


@lru_cache(maxsize=1)
def rate_table() -> tuple[Rate, ...]:
    """Today's rates and the steps already set, in the order they apply."""
    table = _table("tariffs_in_force.csv", dtype=str)
    return tuple(
        Rate(
            tariff=row["tariff"],
            goods=row["goods"],
            countries=row["countries"],
            scope=row["scope"],
            rule=row["rule"],
            rate=float(row["rate"]) / 100,
            begins=date.fromisoformat(row["from"]) if row["from"] else None,
            since=date.fromisoformat(row["since"]),
            source=row["source"],
            note=row["note"],
        )
        for row in table.to_dict("records")
    )


@lru_cache(maxsize=256)
def _sold_by(sellers: str) -> Array:
    """Which flows come from the sellers a cell of ``tariffs_in_force.csv`` names."""
    return load_flows().from_sellers(sellers)


@lru_cache(maxsize=256)
def _covered(goods: str, freed: tuple[str, ...] = ()) -> Array:
    """Share of each flow that a cell of the ``goods`` column covers.

    The later tariffs leave out goods that pay a national-security (Section 232) tariff.
    Goods of the tariffs in ``freed`` count as paying none.
    """
    flows = load_flows()
    section_232 = flows.of_good("section_232")
    outside = section_232 == ""
    if freed:
        named = {row.goods.partition(" ")[0] for row in rate_table() if row.tariff in freed}
        outside = outside | np.isin(section_232, sorted(named & set(section_232)))
    if goods == "july_2026":
        exempt = _numbers(flows.goods.july_exempt)[flows.good]
        return np.asarray(outside * (1 - exempt) * (1 - flows.country_exempt))
    if goods == "brazil":
        return np.asarray(outside * (1 - _numbers(flows.goods.brazil_exempt)[flows.good]))
    if goods in ("canada", "canada_with_232"):
        listed = flows.of_good("canada_list") != ""
        return np.asarray((listed & (outside == (goods == "canada"))).astype(float))
    name, _, metal = goods.partition(" ")
    covered = section_232 == name
    if metal:
        covered = covered & (flows.of_good("metal") == metal)
    if not covered.any():
        raise ValueError(f"no goods called {goods!r} in tariff_goods.csv")
    return np.asarray(covered.astype(float))


@lru_cache(maxsize=1)
def replaced_metals_duty() -> Array:
    """The metals tariffs of 2018 as paid in 2024, which today's took the place of."""
    flows = load_flows()
    return np.minimum(_numbers(flows.goods.metals_2018)[flows.good] / 100, flows.old)


@lru_cache(maxsize=1)
def regular_duty() -> Array:
    """The duty of 2024 without the tariffs of 2018 on metals and on Chinese goods."""
    flows = load_flows()
    china = CHINA_2018 * flows.from_sellers("China")
    return np.maximum(flows.old - replaced_metals_duty() - china, 0.0)


@lru_cache(maxsize=64)
def rates_in_force(
    day: date = TODAY, begun_by: date | None = None, freed: tuple[str, ...] = ()
) -> Mapping[str, Array]:
    """The rate each tariff adds to each flow, over the duties of 2024.

    ``day`` picks the steps that are already set for later. ``begun_by`` leaves out the
    tariffs that began after it. Without it, every tariff counts as in force. ``freed``
    names national-security tariffs that have ended, so that the July 2026 tariffs reach
    their goods.
    """
    flows = load_flows()
    added = {name: np.zeros(len(flows.good)) for name in TARIFFS}
    for row in rate_table():
        if row.begins is not None and row.begins > day:
            continue
        if begun_by is not None and row.since > begun_by:
            continue
        covered = _covered(row.goods, freed if row.goods == "july_2026" else ())
        here = (covered > 0) & _sold_by(row.countries)
        if row.scope == "agreement":
            here = here & flows.agreement
        full: Array = np.full(len(here), row.rate)
        if row.rule == "fill":
            full = np.maximum(row.rate - regular_duty(), 0.0)
        if row.tariff == "metals":
            full = full - replaced_metals_duty()
        added[row.tariff][here] = (full * covered)[here]
    return MappingProxyType(added)


def _april_2025() -> Array:
    """The tariffs by country as announced on 2 April 2025, with the goods they left out.

    ``reciprocal_schedule.csv`` has the rates the order prints for sixteen countries. For
    the others it has the formula behind the rates: the trade deficit with a country over
    the imports from it, halved, and at least 10%. That is rounded up to a whole point,
    which gives 14 of the sixteen printed rates and is one point high for the other two.
    Canada and Mexico were left out.
    """
    flows = load_flows()
    table = pd.read_csv(DATA_DIR / "reciprocal_schedule.csv", comment="#", dtype={"cty_code": str})
    table = table.set_index("cty_code")
    formula, printed = (
        table.reciprocal_rate[table.role == role] for role in ("model_input", "external_check")
    )
    sellers = flows.sellers
    by_formula = np.ceil(np.round(sellers.country.map(formula) * 100, 3)) / 100
    rate = (
        sellers.country.map(printed)
        .fillna(by_formula)
        .fillna(APRIL_2025_BASELINE)
        .to_numpy(dtype=float)
    )
    rate[sellers.european_union.eq("1").to_numpy()] = APRIL_2025_EUROPEAN_UNION
    rate[sellers.name.isin(["Canada", "Mexico"]).to_numpy()] = 0.0
    return np.asarray(rate[flows.seller] * (flows.of_good("april_2025_exempt") != "1"))


def _cars_as_announced(rate: float) -> Array:
    """The car tariff of April 2025 before any agreement with another country.

    Under the agreement with Canada and Mexico, cars pay on what is not made in the
    United States and parts do not pay.
    """
    flows = load_flows()
    section_232 = flows.of_good("section_232")
    cars, parts = section_232 == "cars", section_232 == "car_parts"
    added = rate * (cars | parts)
    added[parts & flows.agreement] = 0.0
    for country, share in US_CONTENT_OF_CARS.items():
        added[cars & flows.agreement & flows.from_sellers(country)] = rate * (1 - share)
    return np.asarray(added)


def _metals_as_announced(rate: float) -> Array:
    """The steel and aluminum tariff of March 2025, in place of the tariffs of 2018."""
    listed = load_flows().of_good("metals_march_2025") == "1"
    return np.asarray(np.where(listed, rate - replaced_metals_duty(), 0.0))


# --------------------------------------------------------------------------------------
# Changes
# --------------------------------------------------------------------------------------

DESIGNS = ("in_force", "all_imports", "total", "april_2025", "cars_2025", "metals_2025")


@dataclass(frozen=True)
class TariffChange:
    """A set of tariffs to price.

    ``design`` is one of

    * ``in_force``: the tariffs of ``tariffs_in_force.csv`` that ``tariffs`` names, priced
      beside the others;
    * ``all_imports``: ``rate`` on every good, from ``country`` if one is named;
    * ``total``: duties on every good raised to ``rate`` in all;
    * ``april_2025``, ``cars_2025``, ``metals_2025``: three tariffs as first announced.

    A change begins in January of ``begins``. ``from_real_start`` counts a tariff in force
    from the day it began in 2026 instead. ``on_top`` adds the change to the tariffs in
    force, where the others are measured from 2024's tariffs. ``july_2026_follows`` puts
    the July 2026 tariffs on the goods of the national-security tariffs in ``tariffs``
    once those end, as a literal reading of the July notice would.
    """

    design: str
    rate: float = 0.0
    country: str = "all"
    tariffs: tuple[str, ...] = field(default=TARIFFS)
    begins: int = 2026
    from_real_start: bool = False
    on_top: bool = False
    july_2026_follows: bool = False

    def __post_init__(self) -> None:
        if self.design not in DESIGNS:
            raise ValueError(f"unknown tariff design {self.design!r}")
        unknown = set(self.tariffs) - set(TARIFFS)
        if unknown:
            raise ValueError(f"unknown tariffs {sorted(unknown)}")

    def rates(self) -> Array:
        """The added rate on each flow, for the designs that are not in force."""
        flows = load_flows()
        if self.design == "all_imports":
            return np.asarray(self.rate * flows.from_sellers(self.country))
        if self.design == "total":
            here = flows.from_sellers(self.country)
            return np.where(here, np.maximum(self.rate - flows.old, 0.0), 0.0)
        if self.design == "april_2025":
            return _april_2025()
        if self.design == "cars_2025":
            return _cars_as_announced(self.rate)
        return _metals_as_announced(self.rate)


@dataclass(frozen=True)
class Effect:
    """What a change brings in over a calendar year, $ billions, by flow or in total.

    ``owed`` is the added duty if imports did not respond. ``kept`` is the change in
    revenue once they have, before the offset in other taxes.
    """

    owed: Any
    kept: Any

    def __add__(self, other: Effect) -> Effect:
        return Effect(self.owed + other.owed, self.kept + other.kept)

    def __sub__(self, other: Effect) -> Effect:
        return Effect(self.owed - other.owed, self.kept - other.kept)

    def times(self, factor: float) -> Effect:
        return Effect(self.owed * factor, self.kept * factor)

    def total(self) -> Effect:
        return Effect(float(np.sum(self.owed)), float(np.sum(self.kept)))


@lru_cache(maxsize=1)
def _path() -> pd.DataFrame:
    return _table("tariff_response_path.csv")


def response_size(year: int, begins: int | None = None) -> float:
    """How much of the response to a tariff has built up in ``year``.

    For the tariffs in force it follows CBO's path, which begins in the middle of 2025.
    A new tariff begins in January of ``begins``.
    """
    steps = _path().from_june if begins is None else _path().from_january
    step = year - (PATH_BEGINS if begins is None else begins)
    if step < 0:
        return 0.0
    return float(steps.iloc[min(step, len(steps) - 1)] / steps.iloc[-1])


def offset_rate(year: int) -> float:
    """Income and payroll taxes lost for each dollar of duties, from the Joint Committee."""
    path = _offsets()
    return path[min(max(year, min(path)), max(path))]


@lru_cache(maxsize=1)
def _offsets() -> dict[int, float]:
    table = _table("income_payroll_offset_path.csv")
    return dict(zip(table.year.astype(int), table.offset.astype(float), strict=True))


def _duties(added: Array, year: int, size: float) -> tuple[Effect, Array]:
    """Duties by flow from ``added`` over 2024's tariffs, and the share of each flow left."""
    flows = load_flows()
    old = flows.old
    price = (1 + old + (1 - ABSORBED_ABROAD) * added) / (1 + old)
    left = flows.share_left(price, size)
    imports = flows.imports_in(year)
    return Effect(imports * added, imports * (left * added - (1 - left) * old)), left


def _duties_on_top(added: Array, year: int, size: float) -> Effect:
    """Duties by flow from ``added`` over the tariffs in force."""
    flows = load_flows()
    today = _sum(rates_in_force(_day_for(year)), TARIFFS)
    _, left_today = _duties(today, year, response_size(year))
    paid = flows.old + today
    price_today = 1 + flows.old + (1 - ABSORBED_ABROAD) * today
    price = (price_today + (1 - ABSORBED_ABROAD) * added) / price_today
    left = flows.share_left(price, size, flows.imports * left_today)
    imports = flows.imports_in(year) * left_today
    return Effect(imports * added, imports * (left * added - (1 - left) * paid))


def _sum(rates: Mapping[str, Array], names: tuple[str, ...]) -> Array:
    total: Array = np.zeros(len(load_flows().good))
    for name in names:
        total = total + rates[name]
    return total


def _day_for(year: int) -> date:
    """The day whose rates stand for a whole year: today's in 2026, 1 January later on."""
    return max(TODAY, date(year, 1, 1))


def _stretches(year: int, from_real_start: bool) -> list[tuple[float, date | None]]:
    """The parts of a year with the same tariffs, each with its share of the year."""
    if not from_real_start:
        return [(1.0, None)]
    first, end = date(year, 1, 1), date(year + 1, 1, 1)
    starts = sorted({first} | {row.since for row in rate_table() if first < row.since < end})
    days = (end - first).days
    return [
        ((after - start).days / days, start)
        for start, after in zip(starts, [*starts[1:], end], strict=True)
    ]


def flow_effects(change: TariffChange, year: int) -> Effect:
    """What ``change`` brings in by flow in a calendar year, before the offset."""
    if year < change.begins:
        nothing = np.zeros(len(load_flows().good))
        return Effect(nothing, nothing)
    if change.design != "in_force":
        size = response_size(year, change.begins)
        if change.on_top:
            return _duties_on_top(change.rates(), year, size)
        return _duties(change.rates(), year, size)[0]
    others = tuple(name for name in TARIFFS if name not in change.tariffs)
    freed = tuple(name for name in change.tariffs if name in SECTION_232)
    parts = []
    for share, begun_by in _stretches(year, change.from_real_start):
        rates = rates_in_force(_day_for(year), begun_by)
        effect = _duties(_sum(rates, TARIFFS), year, response_size(year))[0]
        if others:
            if change.july_2026_follows:
                rates = rates_in_force(_day_for(year), begun_by, freed)
            effect = effect - _duties(_sum(rates, others), year, response_size(year))[0]
        parts.append(effect.times(share))
    total = parts[0]
    for part in parts[1:]:
        total = total + part
    return total


@lru_cache(maxsize=512)
def calendar_year(change: TariffChange, year: int) -> Effect:
    """What ``change`` brings in over a calendar year, before the offset."""
    return flow_effects(change, year).total()


@dataclass(frozen=True)
class YearOfTariffs:
    """One year of a change in tariffs, $ billions. Every part has the sign of the tariff.

    ``net`` is the change in revenue: the duty owed before any response, less the duty
    lost to the response and less the income and payroll taxes lost.
    """

    owed: float
    lost_to_response: float
    lost_in_other_taxes: float

    @property
    def net(self) -> float:
        return self.owed - self.lost_to_response - self.lost_in_other_taxes


def mean_elasticity() -> float:
    """The industries' elasticities between countries, averaged by 2024 imports."""
    flows = load_flows()
    return float(
        np.average(flows.elasticity[flows.industry[flows.good]], weights=flows.imports)
    )


def _added_rates(change: TariffChange) -> Array:
    """The rate ``change`` adds to each flow: today's rates for the tariffs in force."""
    if change.design == "in_force":
        return _sum(rates_in_force(), change.tariffs)
    return change.rates()


def imports_reached(change: TariffChange) -> float:
    """The 2024 imports on which ``change`` adds a duty, $ billions."""
    flows = load_flows()
    return float(flows.imports[_added_rates(change) > 0].sum())


def duty_on_2024_imports(change: TariffChange) -> float:
    """The duty ``change`` adds on 2024's imports if none of them respond, $ billions."""
    return float((_added_rates(change) * load_flows().imports).sum())


def _calendar_years(change: TariffChange, year: int, calendar: bool) -> list[tuple[float, int]]:
    """The calendar years a year of revenue is made of, each with its share."""
    if calendar:
        parts = [(1.0, year)]
    else:
        parts = [(SAME_FISCAL_YEAR, year), (1 - SAME_FISCAL_YEAR, year - 1)]
    return [(share, number) for share, number in parts if number >= change.begins]


def yearly(change: TariffChange, year: int, *, calendar: bool = False) -> YearOfTariffs:
    """One fiscal year of ``change``, or one calendar year."""
    owed = lost = other = 0.0
    for share, number in _calendar_years(change, year, calendar):
        effect = calendar_year(change, number)
        owed += share * effect.owed
        lost += share * (effect.owed - effect.kept)
        other += share * effect.kept * offset_rate(number)
    return YearOfTariffs(owed, lost, other)


@dataclass(frozen=True)
class Breakdown:
    """Net revenue over a number of years, $ billions.

    ``by_seller`` adds up to ``total``. So does ``by_tariff`` for tariffs in force. It is
    empty for any other change.
    """

    by_tariff: Mapping[str, float]
    by_seller: Mapping[str, float]

    @property
    def total(self) -> float:
        return sum(self.by_seller.values())


def breakdown(change: TariffChange, first_year: int, last_year: int) -> Breakdown:
    """Where the revenue of ``change`` comes from, by tariff and by seller.

    A good can pay two of the tariffs in ``change``. Its net revenue is divided in
    proportion to their rates. A good that pays none can still bring in a little more or
    less of its other duties, when buyers turn to it or away from it. That goes to the
    tariffs on the goods of its industry, in proportion to what they collect.
    """
    flows = load_flows()
    industry = flows.industry[flows.good]
    in_force = change.design == "in_force"
    by_seller = np.zeros(len(flows.sellers))
    by_tariff = dict.fromkeys(change.tariffs, 0.0) if in_force else {}
    for year in range(first_year, last_year + 1):
        for share, number in _calendar_years(change, year, calendar=False):
            kept = flow_effects(change, number).kept
            net = share * (1 - offset_rate(number)) * kept
            by_seller += np.bincount(flows.seller, net, len(by_seller))
            if not in_force:
                continue
            rates = rates_in_force(_day_for(number))
            added = _sum(rates, change.tariffs)
            nothing = added == 0
            owed = np.bincount(industry, flows.imports * added, len(flows.elasticity))
            for name in change.tariffs:
                own = np.bincount(industry, flows.imports * rates[name], len(owed))
                in_industry = own / np.where(owed == 0, 1, owed)
                part = np.where(nothing, in_industry[industry], rates[name] / (added + nothing))
                by_tariff[name] += float((net * part).sum())
    names = flows.sellers.name.tolist()
    return Breakdown(by_tariff, dict(zip(names, by_seller.tolist(), strict=True)))


def duties_collected(year: int) -> float:
    """All customs duties of a calendar year at the rates in force, $ billions."""
    flows = load_flows()
    added = _sum(rates_in_force(_day_for(year)), TARIFFS)
    left = _duties(added, year, response_size(year))[1]
    return float((flows.imports_in(year) * left * (added + flows.old)).sum())
