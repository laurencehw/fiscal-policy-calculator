#!/usr/bin/env python3
"""
Build the three tables behind the scores of bonus depreciation.

``fiscal_model/bonus_depreciation.py`` follows every year's purchases of equipment, software and
other business property through the tax rules. It needs to know what businesses bought, by type of
asset, and which rules apply to each type. The view with economic feedback also needs the stock
that businesses own. Two public repositories of the Congressional Budget Office have all of it
(public domain):

* its business investment model (``US-CBO/business-investment-model``): the Bureau of Economic
  Analysis's investment by type of asset, through the third quarter of 2025;
* its model of taxes on capital income, CapTax (``US-CBO/captax``): the stock of 85 types of asset
  in 95 industries, who owns it, how fast it wears out, and its tax life under the 2025 law.

This script reads both at a pinned commit, checks every file against its SHA-256 and writes three
tables to ``fiscal_model/data_files/business_investment/``, with a list of the files. It runs none
of their code. One thing is not in CBO's files: the longer lives of the alternative depreciation
system. They are typed in below from the IRS's classes of business property, by the same classes
that give CBO's shorter lives.

    python scripts/build_business_investment.py --cache DIR           # fetch, verify, rewrite
    python scripts/build_business_investment.py --cache DIR --check   # fetch, verify, compare

``--cache`` keeps the downloads (about 1 MB), so a second run needs no network.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import urllib.request
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "fiscal_model" / "data_files" / "business_investment"
READ_ON = "2026-12-27"

INVESTMENT_MODEL = "US-CBO/business-investment-model"
CAPTAX = "US-CBO/captax"
COMMITS = {
    INVESTMENT_MODEL: "6cb4cea63591d82fa6c6cfe7cf5cb05e3c63732d",
    CAPTAX: "3b31d2b74488b40a3c61a38d032fc3c29b11b197",
}
_RULES = "captax/data/inputs/policy_parameters/depreciation_adjustments/"

#: Every file read, with the SHA-256 of the bytes raw.githubusercontent.com serves.
SOURCES = {
    "investment": (
        INVESTMENT_MODEL,
        "inputs/Input_Data_For_Estimating_CBO_Investment_Equations_Quarterly.csv",
        "436f24a74f162ccf68b6d645fd0da1b37b6643b6cd84eeaf0416c2e332bd137f",
    ),
    "stock": (
        CAPTAX,
        "captax/data/inputs/weights_data/assets.csv",
        "c0c98479eb8ad56df3bc403250299e95856ae98b8ce5066a7aaded17e4f65227",
    ),
    "corporations": (
        CAPTAX,
        "captax/data/inputs/weights_data/asset_shares_c_corp.csv",
        "8056aa442d20e5f09580463e25c4fa0094a1c3af86a479db79a0dc6b4c8dc075",
    ),
    "others": (
        CAPTAX,
        "captax/data/inputs/weights_data/asset_shares_pass_thru.csv",
        "81f6ad8687eb0c830230585761de7f1fa0f4a0b6c5a851156c625c41ab12740c",
    ),
    "industries": (
        CAPTAX,
        "captax/data/inputs/weights_data/detailed_industry_weights.csv",
        "a3f460c8a75f3ef108a0280bdf594f69863e59aba7dca93cc84bd83a0c5b0e54",
    ),
    "wear": (
        CAPTAX,
        "captax/data/inputs/environment_parameters/economic_depreciation.csv",
        "6e192f1aedd7d7a9c514c92958dd9628c42ae41f772c57802331ef0bb53b18a0",
    ),
    "life": (
        CAPTAX,
        _RULES + "recovery_periods_CLaw_perm.csv",
        "6f0f808077e087aa73b4a7a318854a9ce3e55adc2f7a5321c490f55ed09ce6b2",
    ),
    "declining_balance": (
        CAPTAX,
        _RULES + "acceleration_rates_CLaw_perm.csv",
        "89337ccc816b0da72da0db8c322bf058d0fba72c181e2f8c158ef77a76c12059",
    ),
    "qualifies": (
        CAPTAX,
        _RULES + "other_expens_shares_CLaw_perm.csv",
        "0d577993b35eda537fa05d2f0786bc8cf99973d921c8c2a2af7e38403dd3d6a2",
    ),
    "corporations_179": (
        CAPTAX,
        _RULES + "sec_179_expens_shares_CLCC_perm.csv",
        "a67f7f081da593a8eaa4a1f0901f15fa5a812ae81dfb97ef405c6893163edebe",
    ),
    "others_179": (
        CAPTAX,
        _RULES + "sec_179_expens_shares_CLPT_perm.csv",
        "1eb4e4583a2b15561155f91cbdcba4c71fa0ec9bef0517806eeef8d3bd891bd1",
    ),
}

#: Industries that CBO's table of stocks spells in another way than its other tables do.
SPELLED_IN_STOCKS = {
    "Food_and_Beverages_Stores": "Food_and_Beverage_Stores",
    "Medical_and_Dental_Supplies_Manufacturing": "Medical_Equipment_and_Supplies",
    "Natural_Gas_Distribution_and_Transmission": "Natural_Gas_Distribution",
    "Other_Miscellaneous_Manufacturing": "Other_Manufacturing",
    "Water_and_Sewer_Systems": "Water,_Sewage_and_Other_Systems",
}
#: The same for industries that own shares of the stock.
SPELLED_IN_SHARES = {"Beverage_and_Tobacco_Products_Manufacturing": "Beverage,_and_Tobacco_Product_Manufacturing"}

#: Years of purchases that the tables hold. The last has three quarters.
FIRST_YEAR, LAST_YEAR = 1990, 2025


# ---------------------------------------------------------------------------
# What BEA's columns hold, in the names of CapTax
# ---------------------------------------------------------------------------

EQUIPMENT = {
    "IN1": ("Autos", ["Autos"]),
    "IN2A": ("Computers", ["Computers and peripheral equipment"]),
    "IN2B": ("Photocopy equipment", ["Photocopy and related equipment"]),
    "IN2C": ("Office and accounting equipment", ["Office and accounting equipment"]),
    "IN3": (
        "Trucks, buses and trailers",
        ["Light trucks (including utility vehicles)", "Other trucks, buses, and truck trailers"],
    ),
    "IN4": ("Aircraft", ["Aircraft"]),
    "IN5": ("Construction machinery", ["Other construction machinery"]),
    "IN6": ("Mining and oilfield machinery", ["Mining and oilfield machinery"]),
    "IN7": ("Service industry machinery", ["Service industry machinery"]),
    "IN8A": ("Farm tractors", ["Farm tractors"]),
    "IN8B": ("Construction tractors", ["Construction tractors"]),
    "IN9A": (
        "Medical equipment",
        ["Nonelectronic medical instruments", "Electronic medical instruments"],
    ),
    "IN9B": ("Nonmedical instruments", ["Nonmedical instruments"]),
    "IN10": ("Other equipment", ["Other nonresidential equipment"]),
    "IN11": ("General industrial equipment", ["General industrial equipment"]),
    "IN12": ("Metalworking machinery", ["Metalworking machinery"]),
    "IN13": (
        "Electrical transmission and industrial apparatus",
        ["Electric transmission, distribution and industrial apparatus"],
    ),
    "IN14": ("Communication equipment", ["Communication equipment"]),
    "IN15": (
        "Other electrical equipment",
        ["Household appliances", "Other electrical equipment, n.e.c"],
    ),
    "IN16": ("Furniture and fixtures", ["Household furniture", "Other furniture and fixtures"]),
    "IN17": ("Special industry machinery", ["Special industrial machinery, n.e.c."]),
    "IN18": ("Other agricultural machinery", ["Other agricultural machinery"]),
    "IN19": ("Fabricated metal products", ["Other fabricated metal products", "Nuclear fuel"]),
    "IN20": ("Engines and turbines", ["Steam engines", "Internal combustion engines"]),
    "IN21": ("Ships and boats", ["Ships and boats"]),
    "IN22": ("Railroad equipment", ["Railroad equipment"]),
}
SOFTWARE_AND_ORIGINALS = {
    "IN43A": ("Prepackaged software", ["Prepackaged software"]),
    "IN43B": ("Custom software", ["Custom software"]),
    "IN45A": ("Films", ["Theatrical movies"]),
    "IN45B": ("Television programs", ["Long-lived television programs"]),
}
#: Structures. Only the parts that can be written off, or could until 2017, get a rule.
STRUCTURES = {
    "IN25+IN26": (
        "Office buildings and health care facilities",
        ["Office and medical buildings", "Hospitals and special care facilities"],
    ),
    "IN28A+IN28B+IN28C": (
        "Shops, restaurants and other commercial structures",
        ["Other commercial buildings", "Mobile structures"],
    ),
    "IN30A": (
        "Electric power facilities",
        [
            "Regulated electric power structures",
            "Unregulated electric power structures",
            "Regulated wind and solar power structures",
            "Unregulated wind and solar power structures",
        ],
    ),
    "IN30B": ("Gas and petroleum pipelines", ["Gas power structures", "Petroleum pipelines"]),
    "IN31": ("Communication facilities", ["Communication structures"]),
    "IN32A": (
        "Oil and gas wells",
        [
            "Depreciable petroleum and natural gas structures",
            "Oil and gas exploration (geological and geophysical)--integrated",
            "Oil and gas exploration (geological and geophysical)--independent",
            "Oil and gas development (intangible drilling costs)--integrated",
            "Oil and gas development (intangible drilling costs)--independent",
        ],
    ),
    "IN32B": (
        "Other mining structures",
        [
            "Depreciable mining structures",
            "Other mineral exploration--C corps",
            "Other mineral exploration--pass-throughs",
            "Other mineral development--C corps",
            "Other mineral development--pass-throughs",
        ],
    ),
    "IN36": ("Amusement and recreation facilities", ["Amusement and recreation buildings"]),
    "IN37+IN38": (
        "Transportation facilities",
        ["Track replacement", "Other railroad structures", "Other transportation structures"],
    ),
    "IN39": ("Farm structures", ["Farm buildings"]),
    "IN40": (
        "Other structures",
        [
            "Water supply and sewer and waste disposal facilities",
            "Public safety, highways, conservation, and development",
        ],
    ),
}
ASSETS = EQUIPMENT | SOFTWARE_AND_ORIGINALS | STRUCTURES

#: Drilling and exploration costs have rules of their own and get none here.
OWN_RULES = {t for _name, types in STRUCTURES.values() for t in types if t.startswith(("Oil and gas ", "Other mineral "))}


# ---------------------------------------------------------------------------
# The longer lives: IRS classes of business property
# ---------------------------------------------------------------------------

#: Years without a class (section 168(e)(3)(C) and (g)(2)(C)).
NO_CLASS = (7, 12)

#: The class of each industry's machinery: number in Revenue Procedure 87-56, the shorter life and
#: the longer one. A pair such as "20.1-20.3" takes the middle of its classes.
INDUSTRY_CLASSES = {
    "Farms": ("01.1", 5, 10),
    "Forestry,_Fishing,_and_Related_Activites": ("01.1", 7, 10),
    "Oil_and_Gas_Extraction": ("13.2", 7, 14),
    "Mining_(Except_Oil_and_Gas)": ("10.0", 7, 10),
    "Support_Activities_For_Mining": ("13.1", 5, 6),
    "Hydroelectric_Power_Generation": ("49.11", 20, 50),
    "Nuclear_Electric_Power_Generation": ("49.12", 15, 20),
    "Fossil_Fuel_Electric_Power_Generation,_Steam_and_Combined_Cycle": ("49.13", 20, 28),
    "Fossil_Fuel_Electric_Power_Generation,_Combustion": ("49.15", 15, 20),
    "Other_Electric_Power_Generation": ("none", *NO_CLASS),
    "Electric_Power_Transmission_and_Distribution": ("49.14", 20, 30),
    "Natural_Gas_Distribution_and_Transmission": ("49.21", 20, 35),
    "Water_and_Sewer_Systems": ("49.3", 25, 50),
    "Construction": ("15.0", 5, 6),
    "Grain,_Sugar,_and_Vegetable_Oil_Products_Manufacturing": ("20.1-20.3", 10, 17.5),
    "Other_Food_Products_Manufacturing": ("20.4", 7, 12),
    "Beverage_and_Tobacco_Products_Manufacturing": ("20.4", 7, 12),
    "Knitted_Goods,_Carpets,_and_Textile_Finishing_Manufacturing": ("22.3", 5, 9),
    "Other_Textile_and_Textile_Product_Mills": ("22.2", 7, 11),
    "Apparel_Manufacturing": ("23.0", 5, 9),
    "Leather_and_Allied_Products_Manufacturing": ("31.0", 7, 11),
    "Wood_Product_Manufacturing": ("24.4", 7, 10),
    "Paper_Manufacturing": ("26.1", 7, 13),
    "Printing_and_Related_Support_Activities": ("27.0", 7, 11),
    "Petroleum_Refining": ("13.3", 10, 16),
    "Other_Petroleum_and_Coal_Products_Manufacturing": ("none", *NO_CLASS),
    "Chemical_Manufacturing": ("28.0", 5, 9.5),
    "Plastics_and_Rubber_Products_Manufacturing": ("30.2", 7, 11),
    "Glass_Products_Manufacturing": ("32.1", 7, 14),
    "Cement_Manufacturing": ("32.2", 15, 20),
    "Other_Nonmetalic_Mineral_Products_Manufacturing": ("32.3", 7, 15),
    "Primary_Ferrous_Metal_Manufacturing": ("33.4", 7, 15),
    "Primary_Nonferrous_Metal_Manufacturing": ("33.2", 7, 14),
    "Fabricated_Metal_Product_Manufacturing": ("34.0", 7, 12),
    "Machinery_Manufacturing": ("35.0", 7, 10),
    "Computer_and_Electronic_Product_Manufacturing": ("36.0", 5, 6),
    "Electrical_Equipment,_Appliances,_and_Components_Manufacturing": ("35.0", 7, 10),
    "Motor_Vehicle_and_Parts_Manufacturing": ("37.11", 7, 12),
    "Ships_and_Boats_Manufacturing": ("37.31", 7, 12),
    "Other_Transportation_Equipment_Manufacturing": ("37.2", 7, 10),
    "Furniture_and_Related_Products_Manufacturing": ("24.4", 7, 10),
    "Medical_and_Dental_Supplies_Manufacturing": ("22.3", 5, 9),
    "Other_Miscellaneous_Manufacturing": ("39.0", 7, 12),
    "Gas_Stations": ("57.1", 15, 20),
    "Air_Transportation": ("45.0", 7, 12),
    "Rail_Transportation": ("40.1", 7, 14),
    "Water_Transportation": ("44.0", 15, 20),
    "Truck_Transportation": ("42.0", 5, 8),
    "Transit_and_Ground_Passenger_Transportation": ("41.0", 5, 8),
    "Pipeline_Transportation": ("46.0", 15, 22),
    "Publishing_Industries_(Except_Internet)": ("27.0", 7, 11),
    "Movie_Theaters": ("79.0", 7, 10),
    "Broadcasting_(Except_Internet)_and_Telecommunications": ("48.2", 5, 6),
    "Telephone_Communication": ("48.12", 10, 18),
    "Cable_Television": ("48.42", 7, 10),
    "Other_Telecommunication": ("48.38", 7, 10),
    "Amusement_Parks": ("80.0", 7, 12.5),
    "Gambling_and_Bowling": ("79.0", 7, 10),
}
#: Every other industry: trade and services.
TRADE_AND_SERVICES = ("57.0", 5, 9)

#: A second class that some industries have, mostly for special tools and handling devices that
#: wear out sooner than their machinery: the shorter life, then the class and the longer life.
SECOND_CLASSES: dict[str, dict[float, tuple[str, float]]] = {
    "Grain,_Sugar,_and_Vegetable_Oil_Products_Manufacturing": {3: ("20.5", 4)},
    "Other_Food_Products_Manufacturing": {3: ("20.5", 4)},
    "Beverage_and_Tobacco_Products_Manufacturing": {3: ("20.5", 4)},
    "Plastics_and_Rubber_Products_Manufacturing": {3: ("30.21", 3.5)},
    "Glass_Products_Manufacturing": {3: ("32.11", 2.5)},
    "Primary_Nonferrous_Metal_Manufacturing": {5: ("33.21", 6.5)},
    "Fabricated_Metal_Product_Manufacturing": {3: ("34.01", 3)},
    "Motor_Vehicle_and_Parts_Manufacturing": {3: ("37.12", 3)},
    "Ships_and_Boats_Manufacturing": {5: ("37.33", 6.5), 10: ("37.32", 16)},
    "Other_Telecommunication": {10: ("48.31", 19)},
    "Waste_Management_and_Remediation_Services": {7: ("49.5", 10)},
}

#: Types of asset with a class of their own: the shorter life in CBO's table, then the class and
#: the longer life. A life that is not listed here is the one of the industry.
ASSET_CLASSES: dict[str, dict[float, tuple[str, float]]] = {
    "Computers and peripheral equipment": {5: ("00.12", 5)},
    "Communication equipment": {7: ("48.13", 10), 5: ("48.43", 9)},
    "Photocopy and related equipment": {5: ("00.13", 6)},
    "Office and accounting equipment": {5: ("00.13", 6)},
    "Nuclear fuel": {5: ("49.121", 5)},
    "Steam engines": {15: ("00.4", 22)},
    "Electric transmission, distribution and industrial apparatus": {15: ("00.4", 22)},
    "Light trucks (including utility vehicles)": {5: ("00.241", 5)},
    "Other trucks, buses, and truck trailers": {5: ("00.242", 6)},
    "Autos": {5: ("00.22", 5)},
    "Aircraft": {5: ("00.21", 6), 7: ("45.0", 12)},
    "Ships and boats": {10: ("00.28", 18), 5: ("13.0", 7.5)},
    "Railroad equipment": {7: ("40.1", 14)},
    "Other furniture and fixtures": {7: ("00.11", 10)},
    "Mobile structures": {7: ("none", 12)},
    "Regulated electric power structures": {20: ("49.14", 30), 15: ("49.12", 20)},
    "Unregulated electric power structures": {20: ("49.14", 30), 15: ("49.12", 20)},
    "Regulated wind and solar power structures": {5: ("168(g)(3)(B)", 12)},
    "Unregulated wind and solar power structures": {5: ("168(g)(3)(B)", 12)},
    "Gas power structures": {20: ("49.21", 35)},
    "Petroleum pipelines": {15: ("46.0", 22)},
    "Communication structures": {15: ("48.14", 24), 7: ("48.42", 10)},
    "Depreciable petroleum and natural gas structures": {7: ("13.2", 14)},
    "Depreciable mining structures": {7: ("10.0", 10)},
    "Track replacement": {7: ("40.4", 10)},
    "Other railroad structures": {20: ("40.2", 30)},
    "Farm buildings": {20: ("01.3", 25)},
    "Water supply and sewer and waste disposal facilities": {25: ("49.3", 50)},
    "Public safety, highways, conservation, and development": {15: ("00.3", 20)},
    "Office and medical buildings": {20: ("48.11", 45)},
    "Other commercial buildings": {15: ("57.1", 20), 20: ("48.11", 45)},
    # Software, films and programs have one schedule under both systems.
    "Prepackaged software": {3: ("167(f)(1)", 3)},
    "Custom software": {3: ("167(f)(1)", 3)},
    "Theatrical movies": {10: ("167(g)", 10)},
    "Long-lived television programs": {10: ("167(g)", 10)},
}

#: What regulated utilities bought could be written off until the 2017 law shut them out.
REGULATED = {
    "Electric transmission, distribution and industrial apparatus",
    "Regulated electric power structures",
    "Regulated wind and solar power structures",
    "Gas power structures",
    "Water supply and sewer and waste disposal facilities",
}


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------


def url_of(key: str) -> str:
    repository, path, _digest = SOURCES[key]
    return f"https://raw.githubusercontent.com/{repository}/{COMMITS[repository]}/{path}"


def read_source(key: str, folder: Path) -> bytes:
    """One pinned file, from ``folder`` or the network, checked against its digest."""
    _repository, path, pinned = SOURCES[key]
    copy = folder / Path(path).name
    if copy.exists():
        raw = copy.read_bytes()
    else:
        with urllib.request.urlopen(url_of(key), timeout=300) as response:
            raw = response.read()
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != pinned:
        raise SystemExit(f"{path}: pinned SHA-256 {pinned}, read {digest} from {copy}")
    return raw


def matrix(key: str, folder: Path) -> pd.DataFrame:
    """One of CapTax's tables: industries down, types of asset across. A blank is missing."""
    raw = pd.read_csv(io.BytesIO(read_source(key, folder)), header=None, encoding="utf-8-sig", dtype=str)
    top = next(i for i in range(3) if "Communication equipment" in set(raw.iloc[i].str.strip()))
    frame = raw.iloc[top + 1 :].set_index(0)
    frame.columns = raw.iloc[top, 1:].str.strip()
    frame.index = frame.index.str.strip()
    # Some tables open with a column of defaults that has no type of asset above it.
    frame = frame.loc[:, frame.columns.notna() & (frame.columns != "Default value for industry")]
    return frame.apply(pd.to_numeric, errors="coerce")


def investment(folder: Path) -> pd.DataFrame:
    """Purchases by type of asset and calendar year, in billions of dollars."""
    raw = pd.read_csv(io.BytesIO(read_source("investment", folder)), encoding="latin-1", skiprows=[1], index_col=0)
    quarters = raw[raw.index.str.match(r"\d{4}Q[1-4]$")]
    years = quarters.index.str[:4].astype(int)
    kept = quarters[(years >= FIRST_YEAR) & (years <= LAST_YEAR)]
    parts = sorted({part for code in ASSETS for part in code.split("+")})
    # The Bureau reports every quarter at an annual rate, so a year is the average.
    annual = kept[parts].astype(float).groupby(kept.index.str[:4].astype(int)).mean()
    return pd.DataFrame({code: annual[code.split("+")].sum(axis=1) for code in ASSETS})


def longer_life(industry: str, asset: str, shorter: float) -> tuple[str, float]:
    """The IRS class and the alternative system's life for one cell of CBO's table."""
    own = ASSET_CLASSES.get(asset, {})
    if shorter in own:
        return own[shorter]
    name, machinery, longer = INDUSTRY_CLASSES.get(industry, TRADE_AND_SERVICES)
    if shorter == machinery:
        return name, longer
    second = SECOND_CLASSES.get(industry, {})
    if shorter in second:
        return second[shorter]
    raise SystemExit(f"no IRS class for {asset} in {industry} with a life of {shorter:g} years")


# ---------------------------------------------------------------------------
# The rules by type
# ---------------------------------------------------------------------------


def cells(folder: Path) -> pd.DataFrame:
    """Every type of asset in every industry that owns some, with its weight and its rules."""
    industries = pd.read_csv(io.BytesIO(read_source("industries", folder)), skiprows=1, encoding="utf-8-sig")
    tables = {key: matrix(key, folder) for key in SOURCES if key not in ("investment", "industries")}
    rows = []
    for detailed, parent, weight in industries.itertuples(index=False):
        detailed, parent = detailed.strip(), parent.strip()
        owner = SPELLED_IN_SHARES.get(parent, parent)
        for code, (_name, assets) in ASSETS.items():
            for asset in assets:
                stock = tables["stock"].at[SPELLED_IN_STOCKS.get(parent, parent), asset] * weight
                if not stock > 0:
                    continue
                rows.append(
                    {
                        "code": code,
                        "asset": asset,
                        "industry": detailed,
                        "stock": stock,
                        "wear": tables["wear"].at[detailed, asset],
                        # What is bought in a year to replace what wears out.
                        "weight": stock * tables["wear"].at[detailed, asset],
                        "corporations": tables["corporations"].at[owner, asset],
                        "others": tables["others"].at[owner, asset],
                        **{
                            key: tables[key].at[detailed, asset]
                            for key in ("life", "declining_balance", "qualifies", "corporations_179", "others_179")
                        },
                    }
                )
    return pd.DataFrame(rows)


def writeoff(cell: pd.Series) -> str:
    """When the bonus applied to property of this kind: always, until 2017, since 2017 or never."""
    if cell.life <= 1:
        return "never"  # deducted within the year without it, such as some television programs
    if cell.asset in ("Theatrical movies", "Long-lived television programs"):
        return "since_2017"
    if cell.qualifies == 1:
        return "always"
    return "until_2017" if cell.asset in REGULATED else "never"


def rules(folder: Path) -> pd.DataFrame:
    """Shares of each type's purchases by owner, tax life, schedule and access to the bonus."""
    data = cells(folder)
    if data.isna().any().any():
        raise SystemExit("a cell with a stock has a blank in one of CBO's tables")
    data["weight"] /= data.groupby("code")["weight"].transform("sum")
    data = data[~data.asset.isin(OWN_RULES)].copy()
    data["bonus"] = data.apply(writeoff, axis=1)
    data = data[data.bonus != "never"].copy()
    classes = [longer_life(i, a, y) for i, a, y in zip(data.industry, data.asset, data.life, strict=True)]
    data["alternative_life"] = [life for _name, life in classes]
    for owner in ("corporations", "others"):
        bought = data.weight * data[owner]
        data[f"{owner}_section_179"] = bought * data[f"{owner}_179"]
        data[f"{owner}_rest"] = bought - data[f"{owner}_section_179"]
    shares = [f"{owner}_{part}" for owner in ("corporations", "others") for part in ("section_179", "rest")]
    grouped = data.groupby(["code", "life", "declining_balance", "alternative_life", "bonus"], as_index=False)
    out = grouped[shares].sum()
    order = {code: i for i, code in enumerate(ASSETS)}
    return out.sort_values(["code", "life", "alternative_life"], key=lambda s: s.map(order) if s.name == "code" else s)


def stocks(folder: Path) -> pd.DataFrame:
    """What businesses own of the property that qualifies today, by tax life, schedule and owner."""
    data = cells(folder)
    data = data[~data.asset.isin(OWN_RULES)].copy()
    data = data[data.apply(writeoff, axis=1).isin(("always", "since_2017"))]
    columns = []
    for owner in ("corporations", "others"):
        data[owner] = data.stock * data[owner] * (1 - data[f"{owner}_179"]) / 1000
        data[f"{owner}_wear"] = data[owner] * data.wear
        columns += [owner, f"{owner}_wear"]
    out = data.groupby(["life", "declining_balance"], as_index=False)[columns].sum()
    for owner in ("corporations", "others"):
        out[f"{owner}_wear"] /= out[owner]
    return out


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------


def header(title: str, *notes: str) -> str:
    return "".join(f"# {line}\n" for line in (title, *notes, "Made by scripts/build_business_investment.py."))


def build(folder: Path) -> dict[str, str]:
    """The text of every file in the output folder that this script writes."""
    bought = investment(folder).T
    bought.insert(0, "name", [name for name, _types in ASSETS.values()])
    kinds = {**dict.fromkeys(EQUIPMENT, "equipment"), **dict.fromkeys(SOFTWARE_AND_ORIGINALS, "software and films")}
    bought.insert(1, "kind", [kinds.get(code, "structures") for code in bought.index])
    purchases = header(
        "Business purchases by type of asset, billions of current dollars, by calendar year.",
        "Bureau of Economic Analysis, from CBO's business investment model. 2025 is the average of three quarters.",
    ) + bought.to_csv(index_label="code", float_format="%.3f", lineterminator="\n")

    shares = rules(folder)
    by_rule = header(
        "Tax rules for each type of asset, as shares of what is bought, from CBO's CapTax model (2025 law).",
        "life: years under MACRS. declining_balance: 2 for 200%, 1.5 for 150%, 1 for equal amounts.",
        "alternative_life: years under the alternative system, from the IRS's classes of property.",
        "bonus: when the write-off was open to it. until_2017 are regulated utilities, since_2017 films and programs.",
        "What is missing from 1 belongs to nonprofits, or never qualified and is not in the calculation.",
    ) + shares.to_csv(index=False, float_format="%.6g", lineterminator="\n")

    owned = header(
        "Stock of the property that qualifies for the write-off today, billions of dollars, at the end of 2023.",
        "At current cost, from CBO's CapTax model (Bureau of Economic Analysis). Without what section 179 covers.",
        "life and declining_balance as in rules_by_type.csv. _wear: the share of the stock that wears out in a year.",
    ) + stocks(folder).to_csv(index=False, float_format="%.6g", lineterminator="\n")

    listed = pd.DataFrame(
        [(key, url_of(key), digest, READ_ON) for key, (_repo, _path, digest) in SOURCES.items()],
        columns=["file", "url", "sha256", "read_on"],
    )
    return {
        "investment_by_type.csv": purchases,
        "rules_by_type.csv": by_rule,
        "stock_by_rule.csv": owned,
        "sources.csv": listed.to_csv(index=False, lineterminator="\n"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--cache", type=Path, required=True, help="folder for the downloads")
    parser.add_argument("--check", action="store_true", help="compare, write nothing")
    args = parser.parse_args()
    different = 0
    for name, text in build(args.cache).items():
        target = OUT_DIR / name
        if args.check:
            same = target.exists() and target.read_text(encoding="utf-8") == text
            print(f"{name}: {'matches' if same else 'DIFFERS'}")
            different += not same
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {target.relative_to(PROJECT_ROOT)} ({len(text) / 1e3:.0f} KB)")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
