#!/usr/bin/env python3
"""
Work out the CO2 from energy and the price of the CO2 inside it, for a carbon tax.

CBO's Carbon Price Model (https://github.com/US-CBO/carbon-price-model) needs two things
for each of its three groups and each year: the CO2 without a tax, and what buyers pay
today for the energy that each ton comes from. CBO takes both from one case of the Annual
Energy Outlook, which the Energy Information Administration (EIA) publishes as
spreadsheets. This script reads the same lines from other cases and older outlooks.

Six sets are written, named in ``CASES`` of ``fiscal_model/carbon_tax.py``:

* ``today``: EIA's outlook of April 2026 without the limits on emissions from power plants,
  cars and trucks that were ended in 2026;
* ``cbo_2026``: the input file of CBO's model as it is;
* ``cbo_2024``: CBO's own table of emissions of November 2024, with the prices of EIA's
  outlook of March 2023;
* ``eia_2018``, ``eia_2020`` and ``eia_2023``: EIA's outlooks of February 2018, January 2020
  and March 2023, for the options that CBO published in December 2018, 2020 and 2022.

Every source is pinned by the SHA-256 of its bytes. Before anything is written, EIA's
spreadsheets of the case that CBO used have to give CBO's file, line by line.

    python scripts/build_energy_inputs.py                     # fetch, check and write
    python scripts/build_energy_inputs.py --check             # compare with the files on disk
    python scripts/build_energy_inputs.py --folder DOWNLOADS  # read copies from a folder

Method and sources: ``planning/lanes/REVIEW_carbon_tax.md`` and
``planning/lanes/REVIEW_carbon_tax_older_volumes.md``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

import openpyxl

FOLDER = Path(__file__).resolve().parents[1] / "fiscal_model" / "data_files" / "energy"

#: Values by line and year.
Lines = dict[str, dict[int, float]]

POWER, TRANSPORT, OTHER = "power", "transport", "other"
GROUPS = (POWER, TRANSPORT, OTHER)

# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------


class Source(NamedTuple):
    url: str
    sha256: str


#: CBO's model as it was first published, on 18 December 2026.
CBO_COMMIT = "75925b540bd6bc2415d57b4b24a8ff9786c9dde7"
CBO_MODEL = Source(
    f"https://raw.githubusercontent.com/US-CBO/carbon-price-model/{CBO_COMMIT}/inputs/CPM_InputData2026.csv",
    "2d673d7cdb405b521b0cdf6edcdeee381e98753f8fd1b485c2458459cd0d23c0",
)

_AEO = "https://www.eia.gov/outlooks"


class Outlook(NamedTuple):
    """One case of one Annual Energy Outlook: Tables 2, 3, 6 and 18 as spreadsheets."""

    name: str
    #: The prices are in dollars of this year.
    price_year: int
    tables: dict[int, Source]


def _tables(pattern: str, digests: dict[int, str]) -> dict[int, Source]:
    return {number: Source(pattern.format(number), digest) for number, digest in digests.items()}


OUTLOOKS = {
    "today": Outlook(
        "Annual Energy Outlook 2026, case Alternative Electricity and Transportation",
        2025,
        _tables(
            _AEO + "/aeo/excel/sidecases/electrnp/aeotab{}.xlsx",
            {
                2: "9aa052b1646d10ca0a67ca28287643a94cce2e96c129edb4f08f89eb4f425a41",
                3: "067b8f8ec5ecc6c1570bff07941dd972dafbf3ec0b3e0bd298adbef80e30bfc5",
                6: "adeedfe41fa247b49dd8b08b1875c3293ac664e5ac86fc8212cab6d1a5ef417f",
                18: "f24012bf7e9f9445c3c2c91545a030c3b526a9622feaf61065af7ab5d773b32b",
            },
        ),
    ),
    "used_by_cbo": Outlook(
        "Annual Energy Outlook 2026, case Alternative Transportation",
        2025,
        _tables(
            _AEO + "/aeo/excel/sidecases/alttrnp/aeotab{}.xlsx",
            {
                2: "215c006cae3bec27f8970bf3f2e78457b90ddea4d20a3ad38cf9a30704618277",
                3: "8234ef6fb55a20a75eddbc8c5de6b520fe8a47a90f766d957adc1801d2854b13",
                6: "c608d9be8c76af5596da870958524a0683854c35b65d7e9412b4080461866a4e",
                18: "2cf2975d6cf13361593c3aec81492e26a2c9be63e34204f034750b3edc3c94c7",
            },
        ),
    ),
    "aeo_2023": Outlook(
        "Annual Energy Outlook 2023, Reference case",
        2022,
        _tables(
            _AEO + "/archive/aeo23/excel/aeotab{}.xlsx",
            {
                2: "40162ea95de2a3e79ce82fe657a8f4e0d21c78e5771d4534ca90b8a56b02d754",
                3: "5ce1977f61cfafcc920571c76413687a827f7e1cbd5c47563b743e39229e9769",
                6: "f517650e6b216d630a909f29420bbbc9a36a49a6e0a77dc280514498105507d4",
                18: "520a228d2aadc372d5ec7c80af5d3e98f92b240b33f8e1a561cda7451e185260",
            },
        ),
    ),
    "aeo_2020": Outlook(
        "Annual Energy Outlook 2020, Reference case",
        2019,
        _tables(
            _AEO + "/archive/aeo20/excel/aeotab_{}.xlsx",
            {
                2: "9b18097491d3e67e7ff57be170e6a0e5f9cf6c729c3314439229cfa02030ca11",
                3: "40e8bf35a582fc1db08c87a948ac7ad2bce79e463b9cbe3a7befca09172d2d47",
                6: "708a37342033621032f49ced52dc2028c2f96f42ee2120a38f6f9abc6f34e12a",
                18: "a8e098dbfa1023c1e64d5ba152d9132bf88fa728684a54e957b9bc975aa099da",
            },
        ),
    ),
    "aeo_2018": Outlook(
        "Annual Energy Outlook 2018, Reference case",
        2017,
        _tables(
            _AEO + "/archive/aeo18/excel/aeotab_{}.xlsx",
            {
                2: "1f83fdfb9741396bfdd1ab977f7f65e5de226d9de592838723d86aa3dacd6773",
                3: "09b06f5559753d2551599bb41550b3bafd1407f09374558d566cb3f8af5af92e",
                6: "d7701946bba43f7fe6d9a5fbb4e381a057345211def5be27573f7c1cab196df7",
                18: "273e5db9dfff49cee6f31440b47d6e6a09aa6fe4a61d5946f75e5c7702b67d74",
            },
        ),
    ),
}

#: The sets that take EIA's reference case: the outlook, and the calendar years.
REFERENCE_CASES = {
    "eia_2018": ("aeo_2018", range(2017, 2029)),
    "eia_2020": ("aeo_2020", range(2019, 2031)),
    "eia_2023": ("aeo_2023", range(2022, 2033)),
}

#: Where each line of CBO's input file stands in EIA's spreadsheets: table and row.
ROWS: dict[str, tuple[int, str]] = {
    # Electric power
    "Electricity_Quads": (2, "QUA000:ga_Electricity"),
    "InputsElecGen_Quads": (2, "QUA000:ha_Total"),
    "Price_Electricity": (3, "PRC000:ha_Electricity"),
    "Petrol_Utilities": (2, "QUA000:ha_PetroleumSubt"),
    "NatGas_Utils": (2, "QUA000:ha_NaturalGas"),
    "DelCoal_Utils": (2, "QUA000:ha_SteamCoal"),
    "TotUtilEnergyCons_DistFuelOil": (2, "QUA000:ha_DistillateFue"),
    "TotUtilEnrgyCons_ResidualFuelOil": (2, "QUA000:ha_ResidualFuel"),
    "ElecPwr_DistFuelOil": (3, "PRC000:ga_DistillateFue"),
    "ElecPwr_ResidualFuelOil": (3, "PRC000:ga_ResidualFuel"),
    "PriceUtilities_NatGas": (3, "PRC000:ga_NaturalGas"),
    "PriceCoal_Utils": (3, "PRC000:ga_SteamCoal"),
    # All users together
    "AvPrice_Propane": (3, "PRC000:ha_LiquefiedPetr"),
    "AvPrice_E85": (3, "PRC000:ha_Ethanol(E85)"),
    "AvPrice_MotrGas": (3, "PRC000:ha_MotorGasoline"),
    "AvPrice_JetFuel": (3, "PRC000:ha_JetFuel"),
    "AvPrice_DistFuelOil": (3, "PRC000:ha_DistillateFue"),
    "AvPrice_ResidualFuelOil": (3, "PRC000:ha_ResidualFuel"),
    "TotEnergyCons_LiqPetrolGas": (2, "QUA000:ia_LiquefiedPetr"),
    "TotEnergyCons_E85": (2, "QUA000:ia_E85"),
    "TotEnergyCons_MotrGas": (2, "QUA000:ia_MotorGasoline"),
    "TotEnergyCons_JetFuel": (2, "QUA000:ia_JetFuel"),
    "TotNonUtilEnergyCons_DistFuelOil": (2, "QUA000:ia_DistillateFue"),
    "TotNonUtilEnrgyCons_ResidFuelOil": (2, "QUA000:ia_ResidualFuel"),
    "DelivPetrolNonUtil_Quads": (2, "QUA000:ga_PetroleumSubt"),
    "TotCons_NatGas": (2, "QUA000:ia_NaturalGasSub"),
    "PriceToAll_NatGas": (3, "PRC000:ha_NaturalGas"),
    "AvPriceAll_MetallCoal": (3, "PRC000:ha_Metallugical"),
    "AvPriceAll_OtherCoal": (3, "PRC000:ha_Coal"),
    "TotEnergyCons_MetallCoal": (2, "QUA000:ia_Metallurgical"),
    "TotEnergyCons_OtherCoal": (2, "QUA000:ia_SteamCoal"),
    "Comm_Coal": (2, "QUA000:da_Coal"),
    "Indus_Coal": (2, "QUA000:ea_CoalSubtotal"),
    # Oil and gas that industry uses as a raw material
    "Indus_Propane": (3, "PRC000:da_LiquefiedPetr"),
    "Qty_LiqPetrolGasFeedstocks": (6, "IKI000:da_LiqPetGasFeed"),
    "Qty_PetrochemFeedstocks": (2, "QUA000:ea_Petrochemical"),
    "EnergyPric_AsphaltRoadOil": (6, "IKI000:ca_Asphalt"),
    "Qty_AsphaltRoadOil": (6, "IKI000:da_Asphalt"),
    "DelFeedstocks_NatGas": (6, "IKI000:da_NatralGasFeed"),
    "PriceFeedstocks_NatGas": (6, "IKI000:ca_NaturalGas"),
    # Transportation
    "EnrgPricTransp_Propane": (3, "PRC000:ea_LiquefiedPetr"),
    "EnrgPricTransp_E85": (3, "PRC000:ea_Ethanol(E85)"),
    "EnrgPricTransp_MotrGas": (3, "PRC000:ea_MotorGasoline"),
    "EnrgPricTransp_JetFuel": (3, "PRC000:ea_JetFuel"),
    "EnrgPricTransp_Diesel": (3, "PRC000:ea_DistillateFue"),
    "EnrgPricTransp_ResidualFuelOil": (3, "PRC000:ea_ResidualFuel"),
    "EnrgPricTransp_NatGas": (3, "PRC000:ea_NaturalGas"),
    "EnrgConsTransp_Propane": (2, "QUA000:fa_LiquefiedPetr"),
    "EnrgConsTransp_E85": (2, "QUA000:fa_RenewableEner"),
    "EnrgConsTransp_MotrGas": (2, "QUA000:fa_MotorGasoline"),
    "EnrgConsTransp_JetFuel": (2, "QUA000:fa_JetFuel"),
    "EnrgConsTransp_Diesel": (2, "QUA000:fa_DistillateFue"),
    "EnrgConsTransp_ResidualFuelOil": (2, "QUA000:fa_ResidualFuel"),
    "EnrgConsTransp_OthrPetroleum": (2, "QUA000:fa_OtherPetroleu"),
    "EnrgConsTrans_PipelnDistnFuelNG": (2, "QUA000:fa_PipelineFuelN"),
    "EnrgConsTransp_CNGLNG": (2, "QUA000:fa_CompressedNat"),
    # CO2, million metric tons
    "CO2_Petroleum": (18, "TCE000:ga_Petroleum"),
    "CO2_NatGas": (18, "TCE000:ga_NaturalGas"),
    "CO2_Coal": (18, "TCE000:ga_Coal"),
    "CO2_EnergyRelated": (18, "TCE000:ga_Total"),
    "CO2_ElecPower": (18, "TCE000:fa_Total"),
    "CO2_Transp": (18, "TCE000:ea_Total"),
    "CO2_TranspInclInElec": (18, "TCE000:ea_Electricity"),
    "CO2e_ElecPowerPetroleum": (18, "TCE000:fa_Petroleum"),
    "CO2e_ElecPowerNatGas": (18, "TCE000:fa_NaturalGas"),
    "CO2e_ElecPowerCoal": (18, "TCE000:fa_Coal"),
    "CO2e_TranspoPetroleum": (18, "TCE000:ea_Petroleum"),
    "CO2e_TranspoNatGas": (18, "TCE000:ea_NaturalGas"),
}
#: The outlooks of 2018, 2020 and 2023 name this row differently.
OLDER_NAMES = {"PriceFeedstocks_NatGas": (6, "IKI000:ca_NaturalGasFd")}

#: The price of electricity in dollars of each year, for the outlook's own price index.
NOMINAL_ELECTRICITY = (3, "PRC000:nom_Avg_Electric")

#: CBO's file has this line rounded to 1 from 2027 on. It weighs little: asphalt is taken off
#: the oil that the third group burns.
ROUNDED_BY_CBO = "Qty_AsphaltRoadOil"

# ---------------------------------------------------------------------------
# The level: a count of emissions, million metric tons of CO2 from burning fuel
# ---------------------------------------------------------------------------

#: The count of 2019. EPA, Inventory of U.S. Greenhouse Gas Emissions and Sinks: 1990-2022
#: (April 2024), Table 2-1, page 2-4. The third group is industry, homes, offices and the
#: territories, as in CBO's own table of November 2024.
COUNT_OF_2019 = {POWER: 1606.7, TRANSPORT: 1816.6, OTHER: 809.8 + 342.9 + 251.7 + 24.8}

#: CBO, "CBO's Benchmark Projection of Greenhouse Gas Emissions" (publication 60862, November
#: 2024), Table 1. Calendar years 2025 to 2034. The last line is CO2 that is not from energy.
CBO_NOVEMBER_2024 = {
    POWER: (1316, 1181, 1044, 932, 852, 795, 768, 751, 749, 737),
    TRANSPORT: (1703, 1688, 1673, 1664, 1645, 1625, 1606, 1590, 1577, 1566),
    OTHER: (1381, 1397, 1406, 1416, 1421, 1426, 1428, 1434, 1437, 1442),
    "not_energy": (363, 365, 368, 371, 375, 380, 384, 384, 386, 392),
}

#: The income tax that companies save when they deduct a dollar of the tax, by fuel. CBO's model
#: (``set_parameters.do``), from the IRS's Table 5.1.
INCOME_TAX_SAVED = {"coal": 0.198, "gas": 0.189, "oil": 0.189}


def copy_name(source: Source) -> str:
    """Name of a copy in a folder: the case or outlook, and EIA's own file name."""
    *_, case, name = [part for part in source.url.split("/") if part != "excel"]
    return f"{case}_{name}"


def read_bytes(source: Source, folder: Path | None) -> bytes:
    """The source's bytes, from the web or from a folder of copies. Refuses any other digest."""
    if folder is None:
        with urllib.request.urlopen(source.url, timeout=120) as answer:
            raw = answer.read()
    else:
        raw = (folder / copy_name(source)).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != source.sha256:
        raise SystemExit(f"SHA-256 mismatch for {source.url}\n  pinned {source.sha256}\n  read   {digest}")
    return raw


def read_outlook(outlook: Outlook, folder: Path | None) -> Lines:
    """Every line of ``ROWS``, and the price index, from one case of EIA's outlook."""
    places = dict(ROWS)
    if outlook.price_year < 2025:
        places |= OLDER_NAMES
    places["nominal_electricity"] = NOMINAL_ELECTRICITY
    found: Lines = {}
    for number, source in outlook.tables.items():
        wanted = {row: line for line, (table, row) in places.items() if table == number}
        book = openpyxl.load_workbook(io.BytesIO(read_bytes(source, folder)), read_only=True, data_only=True)
        years: dict[int, int] = {}
        for cells in book.worksheets[0].iter_rows(values_only=True):
            if not years:
                years = _header(cells)
                continue
            line = wanted.get(str(cells[0]))
            if line is None:
                continue
            if line in found:
                raise SystemExit(f"{outlook.name}: two rows {places[line][1]} in table {number}")
            found[line] = {year: float(cells[column]) for year, column in years.items()}
    missing = sorted(set(places) - set(found))
    if missing:
        raise SystemExit(f"{outlook.name}: no row for {', '.join(missing)}")
    return found


def _header(cells: Iterable[object]) -> dict[int, int]:
    """Year and column of the line that holds the years, or nothing for any other line."""
    years = {
        int(cell): column
        for column, cell in enumerate(cells)
        if isinstance(cell, (int, float)) and 2000 < cell < 2060 and float(cell).is_integer()
    }
    return years if len(years) > 15 else {}


def read_cbo(folder: Path | None) -> Lines:
    """CBO's input file, line by line."""
    rows = list(csv.reader(io.StringIO(read_bytes(CBO_MODEL, folder).decode("utf-8-sig"))))
    years = [int(float(cell)) for cell in rows[1][1:] if cell]
    return {
        row[0]: {year: float(cell) for year, cell in zip(years, row[1:], strict=False) if cell}
        for row in rows[2:]
    }


def compare_with_cbo(eia: Lines, cbo: Lines) -> str:
    """Stop unless EIA's spreadsheets give CBO's file for the case that CBO used."""
    years = range(2025, 2051)
    off = [
        line
        for line in ROWS
        if any(abs(eia[line][year] - cbo[line][year]) > 0.00501 for year in years)
    ]
    if off != [ROUNDED_BY_CBO]:
        raise SystemExit(f"EIA's spreadsheets do not give CBO's file for {', '.join(off)}")
    return f"{len(ROWS) - 1} of {len(ROWS)} lines of CBO's file are EIA's, 2025 to 2050. The other is {off[0]}."


# ---------------------------------------------------------------------------
# The price of the CO2 inside the energy, as in CBO's calc_embedded_cost_co2.do
# ---------------------------------------------------------------------------


def _average(pairs: Iterable[tuple[float, float]]) -> float:
    """Average price, weighted by quantity, of (price, quantity) pairs."""
    listed = list(pairs)
    return sum(price * quantity for price, quantity in listed) / sum(quantity for _, quantity in listed)


class Fuels(NamedTuple):
    """What buyers pay for each fuel, $ billions, and the CO2 from it, million tons."""

    paid: dict[str, float]
    co2: dict[str, float]

    @property
    def price(self) -> float:
        """Dollars for a ton of CO2: each fuel's own price, averaged by its share of 1/price."""
        total = sum(self.co2.values())
        return total / sum(co2 * co2 / (1000 * self.paid[fuel]) for fuel, co2 in self.co2.items())

    @property
    def income_tax_saved(self) -> float:
        total = sum(self.co2.values())
        return sum(INCOME_TAX_SAVED[fuel] * co2 for fuel, co2 in self.co2.items()) / total


def fuels_by_group(lines: Mapping[str, Mapping[int, float]], year: int) -> dict[str, Fuels]:
    """What buyers pay for the fossil energy of each group, and the CO2 from it."""
    v = {line: values[year] for line, values in lines.items() if year in values}

    # What customers pay for electricity, for each unit of energy that power plants use.
    per_unit = v["Price_Electricity"] * v["Electricity_Quads"] / v["InputsElecGen_Quads"]
    power = Fuels(
        {
            "oil": v["Petrol_Utilities"] * per_unit,
            "gas": v["NatGas_Utils"] * per_unit,
            "coal": v["DelCoal_Utils"] * per_unit,
        },
        {
            "oil": v["CO2e_ElecPowerPetroleum"],
            "gas": v["CO2e_ElecPowerNatGas"],
            "coal": v["CO2e_ElecPowerCoal"],
        },
    )

    sold = [
        (v[f"EnrgPricTransp_{fuel}"], v[f"EnrgConsTransp_{fuel}"])
        for fuel in ("Propane", "E85", "MotrGas", "JetFuel", "Diesel", "ResidualFuelOil")
    ]
    oil_for_transport = sum(price * quantity for price, quantity in sold)
    oil_for_transport += v["EnrgConsTransp_OthrPetroleum"] * _average(sold)
    gas_for_transport = v["EnrgPricTransp_NatGas"] * v["EnrgConsTransp_CNGLNG"]
    # Gas that pipelines burn has no price at the pump and counts with the third group.
    in_vehicles = v["EnrgConsTransp_CNGLNG"] / (
        v["EnrgConsTransp_CNGLNG"] + v["EnrgConsTrans_PipelnDistnFuelNG"]
    )
    transport = Fuels(
        {"oil": oil_for_transport, "gas": gas_for_transport},
        {"oil": v["CO2e_TranspoPetroleum"], "gas": v["CO2e_TranspoNatGas"] * in_vehicles},
    )

    oil_price = _average(
        [
            (v["AvPrice_Propane"], v["TotEnergyCons_LiqPetrolGas"]),
            (v["AvPrice_E85"], v["TotEnergyCons_E85"]),
            (v["AvPrice_MotrGas"], v["TotEnergyCons_MotrGas"]),
            (v["AvPrice_JetFuel"], v["TotEnergyCons_JetFuel"]),
            (v["AvPrice_DistFuelOil"], v["TotNonUtilEnergyCons_DistFuelOil"]),
            (v["AvPrice_ResidualFuelOil"], v["TotNonUtilEnrgyCons_ResidFuelOil"]),
        ]
    )
    oil_for_power = _average(
        [
            (v["ElecPwr_DistFuelOil"], v["TotUtilEnergyCons_DistFuelOil"]),
            (v["ElecPwr_ResidualFuelOil"], v["TotUtilEnrgyCons_ResidualFuelOil"]),
        ]
    )
    # Oil that is made into plastics and roads is not burned. EIA prints no price for the
    # raw material of the petrochemical industry, so it takes the average of the other two.
    raw_oil = _average(
        [
            (v["Indus_Propane"], v["Qty_LiqPetrolGasFeedstocks"]),
            (v["EnergyPric_AsphaltRoadOil"], v["Qty_AsphaltRoadOil"]),
        ]
    ) * (v["Qty_LiqPetrolGasFeedstocks"] + v["Qty_PetrochemFeedstocks"] + v["Qty_AsphaltRoadOil"])
    all_oil = oil_price * (v["DelivPetrolNonUtil_Quads"] + v["Petrol_Utilities"])
    all_gas = v["PriceToAll_NatGas"] * v["TotCons_NatGas"]
    coal_price = _average(
        [
            (v["AvPriceAll_MetallCoal"], v["TotEnergyCons_MetallCoal"]),
            (v["AvPriceAll_OtherCoal"], v["TotEnergyCons_OtherCoal"]),
        ]
    )
    all_coal = coal_price * (v["Comm_Coal"] + v["Indus_Coal"] + v["DelCoal_Utils"])
    other = Fuels(
        {
            "oil": all_oil - oil_for_power * v["Petrol_Utilities"] - raw_oil - oil_for_transport,
            "gas": all_gas
            - v["PriceUtilities_NatGas"] * v["NatGas_Utils"]
            - v["PriceFeedstocks_NatGas"] * v["DelFeedstocks_NatGas"]
            - gas_for_transport,
            "coal": all_coal - v["PriceCoal_Utils"] * v["DelCoal_Utils"],
        },
        {
            "oil": v["CO2_Petroleum"] - power.co2["oil"] - transport.co2["oil"],
            "gas": v["CO2_NatGas"] - power.co2["gas"] - transport.co2["gas"],
            "coal": v["CO2_Coal"] - power.co2["coal"],
        },
    )
    return {POWER: power, TRANSPORT: transport, OTHER: other}


def co2_by_group(lines: Mapping[str, Mapping[int, float]], year: int) -> dict[str, float]:
    """EIA's CO2 by group. That of electric cars counts with the power plants."""
    power = lines["CO2_ElecPower"][year]
    transport = lines["CO2_Transp"][year] - lines["CO2_TranspInclInElec"][year]
    return {
        POWER: power,
        TRANSPORT: transport,
        OTHER: lines["CO2_EnergyRelated"][year] - power - transport,
    }


# ---------------------------------------------------------------------------
# The two tables
# ---------------------------------------------------------------------------

GROUP_COLUMNS = ["case", "year", "group", "co2", "price", "income_tax_saved"]
YEAR_COLUMNS = ["case", "year", "co2_not_from_energy", "other_gases", "price_index", "consumer_prices"]

HEADER = f"""\
# {{title}}
# Written by scripts/build_energy_inputs.py. Do not edit by hand.
# Read by fiscal_model/carbon_tax.py. Plan: planning/lanes/REVIEW_carbon_tax.md.
#
# Cases and sources
#   today     Energy Information Administration (EIA), Annual Energy Outlook 2026, Tables 2, 3, 6 and 18,
#             case Alternative Electricity and Transportation,
#             https://www.eia.gov/outlooks/aeo/tables_side_xls.php
#   cbo_2026  CBO, Carbon Price Model, inputs/CPM_InputData2026.csv,
#             https://github.com/US-CBO/carbon-price-model
#   cbo_2024  CBO, publication 60862, November 2024, Table 1, https://www.cbo.gov/publication/60862
#             Prices: EIA, {OUTLOOKS["aeo_2023"].name}, https://www.eia.gov/outlooks/archive/aeo23/
#   eia_2018  EIA, {OUTLOOKS["aeo_2018"].name}, https://www.eia.gov/outlooks/archive/aeo18/
#   eia_2020  EIA, {OUTLOOKS["aeo_2020"].name}, https://www.eia.gov/outlooks/archive/aeo20/
#   eia_2023  EIA, {OUTLOOKS["aeo_2023"].name}, https://www.eia.gov/outlooks/archive/aeo23/
#             Level of these three: EPA, Inventory of U.S. Greenhouse Gas Emissions and Sinks
#             1990-2022, Table 2-1, for 2019, over EIA's 2019 in the outlook of 2020
# The work of EIA, CBO and EPA is in the public domain.
#
{{notes}}"""

GROUP_NOTES = """\
# group: power (electric power), transport, other (homes, offices, industry and the territories)
# co2: CO2 from burning fuel without the tax, million metric tons
# price: what buyers pay for the energy that a metric ton of CO2 comes from, in dollars of 2025
#   (today, cbo_2026), 2022 (cbo_2024, eia_2023), 2019 (eia_2020) or 2017 (eia_2018)
# income_tax_saved: the part of the tax that companies save in income tax when they deduct it
"""
YEAR_NOTES = """\
# What one of CBO's carbon taxes reaches besides CO2 from energy, and the price indexes of a case.
# co2_not_from_energy: the 78% of it, without farms, that CBO's model taxes, million metric tons
# other_gases: methane and nitrous oxide from burning fuel, the parts that CBO's model taxes,
#   million metric tons of CO2 with the same effect. Both are held at CBO's amounts of 2024 in the
#   sets of EIA's older outlooks, which is an assumption
# price_index: GDP price index of the case, empty where CBO's projection of the economy gives it
# consumer_prices: CPI-U, empty where it comes from a projection of CBO's that is on file
"""


def _taxed_besides_energy(cbo: Lines, year: int) -> tuple[float, float]:
    """CO2 that is not from energy, and other gases from burning fuel, that CBO's model taxes."""

    def grown(count: str, taxed: str, path: str) -> float:
        return cbo[count][2024] * cbo[taxed][2024] * cbo[path][year] / cbo[path][2024]

    co2 = grown("co2OtherNE", "co2OtherNE_PctCovered", "CO2_NonEnergy")
    methane = grown("ch4StationMobile", "ch4StationMobile_PctCovered", "CH4_StatMobile")
    nitrous_oxide = grown("n2oStationMobile", "n2oStationMobile_PctCovered", "N2O_StatMobile")
    return co2, methane + nitrous_oxide


def build(folder: Path | None) -> dict[str, str]:
    """The text of both tables."""
    cbo = read_cbo(folder)
    outlooks = {key: read_outlook(outlook, folder) for key, outlook in OUTLOOKS.items()}
    print(compare_with_cbo(outlooks["used_by_cbo"], cbo))

    by_group: list[list[str]] = []
    by_year: list[list[str]] = []

    def add(
        case: str,
        year: int,
        co2: Mapping[str, float],
        fuels: Mapping[str, Fuels],
        besides: tuple[float, float] | None = None,
        indexes: tuple[float | None, float | None] = (None, None),
        saved: Mapping[str, float] | None = None,
    ) -> None:
        for group in GROUPS:
            share = saved[group] if saved else fuels[group].income_tax_saved
            by_group.append(
                [case, str(year), group, f"{co2[group]:.3f}", f"{fuels[group].price:.3f}", f"{share:.5f}"]
            )
        by_year.append(
            [case, str(year)]
            + [f"{amount:.3f}" for amount in (besides or ())]
            + ["", ""] * (besides is None)
            + ["" if index is None else f"{index:.5f}" for index in indexes]
        )

    # The count of 2024 and the year it is counted for are in CBO's file.
    count = {POWER: cbo["co2Elec"][2024], TRANSPORT: cbo["co2Trans"][2024], OTHER: cbo["co2Comp"][2024]}
    in_2024 = co2_by_group(cbo, 2024)
    for case, lines in (("today", outlooks["today"]), ("cbo_2026", cbo)):
        saved_before: list[dict[str, float]] = []
        for year in range(2025, 2037):
            eia = co2_by_group(lines, year)
            fuels = fuels_by_group(lines, year)
            # CBO has these shares to 2035. Later years take the average of the five before.
            saved = (
                {group: fuels[group].income_tax_saved for group in GROUPS}
                if year < 2036
                else {g: sum(s[g] for s in saved_before[-5:]) / 5 for g in GROUPS}
            )
            saved_before.append(saved)
            add(
                case,
                year,
                {group: count[group] * eia[group] / in_2024[group] for group in GROUPS},
                fuels,
                _taxed_besides_energy(cbo, year),
                (cbo["GDPDeflator"][year], cbo["CPIindex"][year]) if case == "cbo_2026" else (None, None),
                saved,
            )

    taxed = cbo["co2OtherNE"][2024] * cbo["co2OtherNE_PctCovered"][2024] / cbo["CO2NonEnergy"][2024]
    for place, year in enumerate(range(2025, 2035)):
        add(
            "cbo_2024",
            year,
            {group: float(CBO_NOVEMBER_2024[group][place]) for group in GROUPS},
            fuels_by_group(outlooks["aeo_2023"], year),
            (taxed * CBO_NOVEMBER_2024["not_energy"][place], _taxed_besides_energy(cbo, year)[1]),
        )

    # EIA's own amounts, at the level of EPA's count of 2019.
    in_2019 = co2_by_group(outlooks["aeo_2020"], 2019)
    for case, (key, years) in REFERENCE_CASES.items():
        lines = outlooks[key]
        for year in years:
            eia = co2_by_group(lines, year)
            index = lines["nominal_electricity"][year] / lines["Price_Electricity"][year]
            add(
                case,
                year,
                {group: COUNT_OF_2019[group] * eia[group] / in_2019[group] for group in GROUPS},
                fuels_by_group(lines, year),
                _taxed_besides_energy(cbo, 2024),
                (index, None),
            )

    return {
        "co2_by_group.csv": _table(
            "CO2 from energy without a carbon tax, and the price of the CO2 inside the energy",
            GROUP_NOTES,
            GROUP_COLUMNS,
            by_group,
        ),
        "other_gases_and_prices.csv": _table(
            "What a carbon tax of CBO's reaches besides CO2 from energy, and price indexes",
            YEAR_NOTES,
            YEAR_COLUMNS,
            by_year,
        ),
    }


def _table(title: str, notes: str, columns: list[str], rows: list[list[str]]) -> str:
    out = io.StringIO()
    out.write(HEADER.format(title=title, notes=notes))
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description="CO2 from energy and its price, by group and year.")
    parser.add_argument("--check", action="store_true", help="compare with the files on disk")
    parser.add_argument("--folder", type=Path, help="read the sources from copies in this folder")
    args = parser.parse_args()

    tables = build(args.folder)
    if args.check:
        different = [
            name
            for name, text in tables.items()
            if not (FOLDER / name).exists() or (FOLDER / name).read_text(encoding="utf-8") != text
        ]
        print(f"Different from the files on disk: {', '.join(different)}" if different else "Both tables match.")
        return 1 if different else 0
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, text in tables.items():
        (FOLDER / name).write_text(text, encoding="utf-8")
        print(f"Wrote {(FOLDER / name).relative_to(FOLDER.parents[2])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
