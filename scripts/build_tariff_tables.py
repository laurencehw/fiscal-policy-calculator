#!/usr/bin/env python3
"""
Build the tables behind the tariff scores.

``fiscal_model/tariff_model.py`` prices a tariff good by good and country by country.
It needs to know what the United States imported in 2024, which goods each tariff covers,
and how imports respond and grow. Two public repositories have all of it:

* the Congressional Budget Office's tariff model (``US-CBO/conventional-tariff-analysis-model``,
  public domain): imports and duties paid in 2024, the sector of every good, the elasticities,
  the speed of the response and CBO's projection of imports;
* the Yale Budget Lab's tariff tracker (``Budget-Lab-Yale/tariff-rate-tracker``, MIT license):
  the government's lists of goods for each tariff, through 7 December 2026.

This script reads both at a pinned commit, checks every file against its SHA-256 and writes six
tables to ``fiscal_model/data_files/trade/``, with a list of the files and Yale's license notice.
It runs none of their code. The rates themselves are in ``tariffs_in_force.csv``, which is
written by hand from the proclamations and notices.

    python scripts/build_tariff_tables.py --cache DIR           # fetch, verify, rewrite
    python scripts/build_tariff_tables.py --cache DIR --check   # fetch, verify, compare

``--cache`` keeps the downloads (about 40 MB), so a second run needs no network.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "fiscal_model" / "data_files" / "trade"
READ_ON = "2026-12-27"

CBO = "US-CBO/conventional-tariff-analysis-model"
CBO_COMMIT = "59ea68fd6a6f006ca240bc45100b634b3787c2a2"
YALE = "Budget-Lab-Yale/tariff-rate-tracker"
YALE_COMMIT = "77c52c33b2b7ac87518d23bf254624f5c55958fe"

#: Every file read, with the SHA-256 of the bytes raw.githubusercontent.com serves.
SOURCES = {
    "imports": (
        CBO,
        "inputs/base_imports/all_countries_2024_CY_2025-11-12.csv",
        "6c436eed45188a94df0eef39d81d0648ee0e5c42600de6299d182ffd6c58cd74",
    ),
    "returned_goods": (
        CBO,
        "inputs/hts_lists/reimports_and_mil.csv",
        "9d809af69e6b3112d45f2efedabf2396960e2f525f0f4b9d0111703d0cf05a66",
    ),
    "crosswalk": (
        CBO,
        "inputs/commodity_crosswalks/commodity_crosswalk_Jan_2023_with_cmac.csv",
        "6636ba9a6c4ef9df2ce08d11f0fc75aadd7e9f683f4a4d2d39a81d530b8ebf8b",
    ),
    "elasticities": (
        CBO,
        "inputs/elasticities/centered5_f2f_constructed_elas.csv",
        "b6cebfb932626093a2163ee99bdda064e48530a2c09c6e09427ffd76b645aac7",
    ),
    "response_path": (
        CBO,
        "inputs/elasticities/boehm_elasticities.csv",
        "ece624bcc1cf928eb81867e26253f70bf800bf5c854d1e934afaacc73abc49bc",
    ),
    "import_growth": (
        CBO,
        "inputs/cmac_imports/CBO_Jan_2025_nominal_goods_projection.csv",
        "56720188520f61e9452a3be624d6d7b647447a777e388225f9c1ef040cc9b5c1",
    ),
    "metals_march_2025": (
        CBO,
        "inputs/hts_lists/alum_steel.csv",
        "36533acdc12b0c441a6fd321623abb97c0350f25b66d775b08ab13df4f0300f9",
    ),
    "settings": (
        YALE,
        "config/policy_params.yaml",
        "8bca0ac4c8def03919d76abda08b25c9e43c111fa7c3765a2566b05a89bede0a",
    ),
    "license": (
        YALE,
        "LICENSE",
        "e465ee72c3e115b3c9de8cee407e2fcfbe8a91b9b4a45c408df18e6d44da6680",
    ),
    "car_parts": (
        YALE,
        "resources/s232_auto_parts.txt",
        "8d2214ecb718bdd3db9e21a313665e4815972c0f7a099115c843e5254569411b",
    ),
    "car_parts_not_covered": (
        YALE,
        "resources/s232_auto_parts_applicability.csv",
        "fe551c9f5ec4e762fd03575a64f5d6f662bf15fc01c144395af555e0f557fc7e",
    ),
    "truck_parts": (
        YALE,
        "resources/s232_mhd_parts.txt",
        "1411bac1b64b0510343a3d9b437b538357fceed13dffd480eee464f746a49cfb",
    ),
    "metals": (
        YALE,
        "resources/s232_annex_products.csv",
        "e4479a9ef87b4ccf8f4e729a8d57a7770f9710d99b0dca6cb37f9909c71910da",
    ),
    "july_exempt": (
        YALE,
        "resources/s301fl_final_common_exemptions.csv",
        "15b5e352cd810af33b90699bb595010f5aca43ea10de25ba1b2c6239acc96054",
    ),
    "july_exempt_by_country": (
        YALE,
        "resources/s301fl_final_country_exemptions.csv",
        "a38f8e42e9615b58dc09fd8a661b4a0fdb9d12e2121342a657fae69450215280",
    ),
    "brazil_exempt": (
        YALE,
        "resources/s301_brazil_exempt_products.csv",
        "077e763ba3e2a8cfd8bf56a52dc2f04f5bafdf8eef53dd771ca9099386623898",
    ),
    "brazil_aircraft": (
        YALE,
        "resources/s301_brazil_aircraft_products.csv",
        "5268dc619bca936b7f87625c96369516d7074066960d38d4319e72a1acca84cd",
    ),
    "brazil_drugs": (
        YALE,
        "resources/s301_brazil_pharma_products.csv",
        "322c0f562649cce35674df0d7c34ee7d5d4ada381784ba3873ec564100bcdab7",
    ),
    "canada_goods": (
        YALE,
        "resources/s338_products.csv",
        "deee1070f682ec9d0e79be691404593e988721686f7279d699ef639e246c0e72",
    ),
    **{
        f"agreement_2026_{month}": (
            YALE,
            f"resources/usmca_product_shares_2026_{month}.csv",
            digest,
        )
        for month, digest in {
            "03": "413cfd87ae37db013b004e9b8335e90807e8b8f72eff164c2a00fa0ecc16b78c",
            "04": "c94c575e7aca92d0709a493dbcfef72dbc71b8f973a9c750976e636db7d64841",
            "05": "9831a817c4a5d6a915f1ddb29cc17c5ca4e66c5d2cd30a5abf5eed4196bf1499",
            "06": "cdee7255e111ef093aca426a0e40251ae95859000d418a906d64bffc03caa502",
            "07": "856b83dde9c39ceff4b02a5da1e39f5a8eb9ed0976e16df95affbaabb9cb6b6e",
            "08": "01a433c079ebc439bf7da5db43d9e396caf25740e4dcb3e6d11e725ca46c9717",
        }.items()
    },
}
COMMITS = {CBO: CBO_COMMIT, YALE: YALE_COMMIT}

#: Metals groups in Yale's file (the annexes of the April and June 2026 proclamations)
#: and the names used here. Annex 2 is the list of goods taken out of the tariff.
METALS_GROUPS = {
    "1a": "metals_core",
    "1b": "metals_made",
    "1c": "metals_machinery",
    "3": "metals_further",
}

#: The metals tariffs of 2018, which today's replaced: Proclamation 9705 (steel, 25%)
#: and Proclamation 9704 (aluminum, 10%), as ranges of six-digit codes. The two
#: eight-digit aluminum castings and forgings of 7616.99.51 are left out.
STEEL_2018 = (
    ("720610", "721650"),
    ("721699", "730110"),
    ("730210", "730210"),
    ("730240", "730290"),
    ("730410", "730690"),
)
ALUMINUM_2018 = ("7601", "7604", "7605", "7606", "7607", "7608", "7609")

#: Goods the April 2025 tariffs by country left out, by the chapters and headings the
#: notes of ``reciprocal_schedule.csv`` give for Annex II of Executive Order 14257.
APRIL_2025_EXEMPT = (
    "27", "30", "44", "72", "73", "74", "76", "87", "8541", "8542", "7106", "7108", "7118",
)

#: Share of the imports under a code that Yale's tracker takes to be exempt when the
#: exemption is for one use only. Assumptions, set from one outside estimate.
USE_ONLY_EXEMPT = {"full": 1.0, "ex": 1.0, "aircraft": 0.90, "pharma": 0.50}

#: A good's smaller sellers are folded into its other sellers below this value.
SMALLEST_ROW = 100_000

CANADA, MEXICO, BRAZIL = "1220", "2010", "3510"

#: Names a reader expects, where the Census Bureau's differ.
NAMES = {
    "KOREA, SOUTH": "South Korea",
    "KOREA, NORTH": "North Korea",
    "BURMA": "Myanmar",
    "CONGO": "Congo (Brazzaville)",
    "DEMOCRATIC REPUBLIC OF THE CONGO": "Congo (Kinshasa)",
    "COTE D'IVOIRE": "Ivory Coast",
    "MACEDONIA": "North Macedonia",
    "FALKLAND ISLANDS (ISLAS MALVINAS)": "Falkland Islands",
    "SVALBARD, JAN MAYEN ISLAND": "Svalbard and Jan Mayen",
}


def url_of(key: str) -> str:
    repository, path, _digest = SOURCES[key]
    return f"https://raw.githubusercontent.com/{repository}/{COMMITS[repository]}/{path}"


def read_pinned(source: tuple[str, str, str], folder: Path) -> bytes:
    """One pinned file, from ``folder`` or the network, checked against its digest."""
    repository, path, pinned = source
    copy = folder / Path(path).name
    if copy.exists():
        raw = copy.read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/{repository}/{COMMITS[repository]}/{path}"
        with urllib.request.urlopen(url, timeout=300) as response:
            raw = response.read()
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != pinned:
        raise SystemExit(f"{path}: pinned SHA-256 {pinned}, read {digest} from {copy}")
    return raw


def read_source(key: str, cache: Path) -> bytes:
    source = SOURCES[key]
    return read_pinned(source, cache / ("cbo" if source[0] == CBO else "yale"))


def table(key: str, cache: Path, **options) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(read_source(key, cache)), dtype=str, encoding="utf-8-sig", **options)


def codes(key: str, cache: Path) -> list[str]:
    """The codes in a one-column list, whatever comes after a comma."""
    lines = read_source(key, cache).decode("utf-8-sig").splitlines()
    return [line.split(",")[0].strip().replace(".", "") for line in lines if line[:1].isdigit()]


def by_longest_prefix(goods: pd.Series, rules: dict[str, object]) -> pd.Series:
    """The rule for each code whose prefix is the longest that matches, else None."""
    lengths = sorted({len(prefix) for prefix in rules}, reverse=True)

    def find(code: str) -> object:
        for length in lengths:
            if code[:length] in rules:
                return rules[code[:length]]
        return None

    return goods.map(find)


def imports_of_2024(cache: Path) -> pd.DataFrame:
    """Imports for consumption and calculated duties of 2024, by ten-digit code and country.

    CBO leaves out American goods that come back and military goods, $109B in 2024. They
    pay no added tariff.
    """
    data = table("imports", cache)
    data = data[data.CTY_CODE.str.fullmatch(r"[1-9]\d{3}")]
    data = data[~data.I_COMMODITY.isin(codes("returned_goods", cache))]
    out = pd.DataFrame(
        {
            "hts10": data.I_COMMODITY.str.zfill(10),
            "country": data.CTY_CODE,
            "census_name": data.CTY_NAME,
            "imports": pd.to_numeric(data.CON_VAL_YR),
            "duties": pd.to_numeric(data.CAL_DUT_YR),
        }
    )
    names = out.drop_duplicates("country").set_index("country").census_name
    out = out.groupby(["hts10", "country"], as_index=False)[["imports", "duties"]].sum()
    out = out[out.imports > 0].reset_index(drop=True)
    out.attrs["names"] = names
    return out


def with_sectors(goods: pd.DataFrame, cache: Path) -> pd.DataFrame:
    """Add the four-digit industry and the growth group of each code.

    CBO's crosswalk is from January 2023. A code that is newer takes the most common
    industry among the codes that share its first eight digits, then six, four or two.
    """
    crosswalk = table("crosswalk", cache)
    crosswalk["hts10"] = crosswalk.hts10.str.zfill(10)
    crosswalk = crosswalk.drop_duplicates("hts10", keep="last")
    goods = goods.merge(crosswalk[["hts10", "naics", "cmac"]], on="hts10", how="left")
    known = goods.dropna(subset=["naics"])
    for digits in (8, 6, 4, 2):
        prefix = goods.hts10.str[:digits]
        usual = known.groupby(known.hts10.str[:digits])[["naics", "cmac"]].agg(
            lambda values: values.mode().iat[0]
        )
        missing = goods.naics.isna()
        for column in ("naics", "cmac"):
            goods.loc[missing, column] = prefix[missing].map(usual[column])
    goods["sector"] = goods.naics.str[:4]
    goods["growth"] = goods.cmac.str.removeprefix("mg")
    return goods.drop(columns=["naics", "cmac"])


def with_section_232(goods: pd.DataFrame, cache: Path) -> pd.DataFrame:
    """Add the national-security tariff a good is under, and its metal.

    A code on more than one list belongs to the first of cars, trucks, buses, car parts,
    truck parts, wood products and metals, the order the proclamations give.
    """
    settings = yaml.safe_load(read_source("settings", cache))["section_232_headings"]

    def listed(*names: str) -> dict[str, object]:
        return {prefix: True for name in names for prefix in settings[name]["prefixes"]}

    not_covered = {
        line.split(",")[0]
        for line in read_source("car_parts_not_covered", cache).decode().splitlines()
        if line[:1].isdigit()
    }
    parts: dict[str, object] = dict.fromkeys(codes("car_parts", cache), True)
    parts.update(dict.fromkeys(not_covered, False))
    lists: dict[str, dict[str, object]] = {
        "cars": listed("autos_passenger", "autos_light_trucks"),
        "trucks": listed("mhd_vehicles"),
        "buses": listed("buses"),
        "car_parts": parts,
        "truck_parts": dict.fromkeys(codes("truck_parts", cache), True),
        "lumber": listed("softwood"),
        "furniture": listed("wood_furniture"),
        "cabinets": listed("kitchen_cabinets"),
    }
    metals = table("metals", cache).sort_values("effective_date", kind="stable")
    metals = metals.drop_duplicates("hts_prefix", keep="last")
    annex = by_longest_prefix(goods.hts10, dict(zip(metals.hts_prefix, metals.annex, strict=True)))
    metal = by_longest_prefix(
        goods.hts10, dict(zip(metals.hts_prefix, metals.metal_type, strict=True))
    )

    section = pd.Series("", index=goods.index)
    for name, prefixes in lists.items():
        found = by_longest_prefix(goods.hts10, prefixes).eq(True) & section.eq("")
        section[found] = name
    for group, name in METALS_GROUPS.items():
        section[annex.eq(group) & section.eq("")] = name
    goods["section_232"] = section
    goods["metal"] = metal.where(section.str.startswith("metals"), "").fillna("")
    return goods


def tariff_of_2018(code: str) -> int:
    """The metals tariff of 2018 on a code, in percent, or 0."""
    six = code[:6]
    if any(first <= six <= last for first, last in STEEL_2018):
        return 25
    return 10 if code.startswith(ALUMINUM_2018) else 0


def with_other_tariffs(goods: pd.DataFrame, cache: Path) -> pd.DataFrame:
    """Add the exemptions from the July 2026 tariffs, Canada's list and the older designs."""
    exempt = table("july_exempt", cache)
    goods["july_exempt"] = (
        by_longest_prefix(
            goods.hts10,
            dict(zip(exempt.hts_code, exempt.condition.map(USE_ONLY_EXEMPT), strict=True)),
        )
        .astype(float)
        .fillna(0.0)
    )
    # Chapters 98 and 99 are goods returned and other special entries.
    goods.loc[goods.hts10.str[:2].isin(["98", "99"]), "july_exempt"] = 1.0

    brazil: dict[str, object] = dict.fromkeys(codes("brazil_drugs", cache), USE_ONLY_EXEMPT["pharma"])
    brazil.update(dict.fromkeys(codes("brazil_aircraft", cache), USE_ONLY_EXEMPT["aircraft"]))
    brazil.update(dict.fromkeys(codes("brazil_exempt", cache), 1.0))
    goods["brazil_exempt"] = by_longest_prefix(goods.hts10, brazil).astype(float).fillna(0.0)

    canada = table("canada_goods", cache)
    canada = canada[canada.valid_until.isna()]
    goods["canada_list"] = by_longest_prefix(
        goods.hts10, dict(zip(canada.hts_code, canada.program, strict=True))
    ).fillna("")

    goods["metals_2018"] = goods.hts10.map(tariff_of_2018)
    march = {code.zfill(10) for code in codes("metals_march_2025", cache)}
    goods["metals_march_2025"] = goods.hts10.isin(march).astype(int)
    goods["april_2025_exempt"] = goods.hts10.str.startswith(APRIL_2025_EXEMPT).astype(int)
    return goods


def country_rules(data: pd.DataFrame, cache: Path) -> pd.DataFrame:
    """Add what depends on the good and the seller: agreement goods and country exemptions."""
    months = [key for key in SOURCES if key.startswith("agreement_2026_")]
    claims = pd.concat([table(month, cache) for month in months])
    for column in ("total_value", "usmca_value"):
        claims[column] = pd.to_numeric(claims[column])
    claims["hts10"] = claims.hts10.str.zfill(10)
    claims = claims.groupby(["hts10", "cty_code"], as_index=False)[["total_value", "usmca_value"]].sum()
    claims["agreement"] = (claims.usmca_value / claims.total_value).clip(0, 1)
    data = data.merge(
        claims[["hts10", "cty_code", "agreement"]].rename(columns={"cty_code": "country"}),
        on=["hts10", "country"],
        how="left",
    )
    neighbors = data.country.isin([CANADA, MEXICO])
    # A code with no entry in those months takes the country's average.
    for country in (CANADA, MEXICO):
        mine = data.country.eq(country)
        seen = data[mine & data.agreement.notna()]
        average = float(np.average(seen.agreement, weights=seen.imports))
        data.loc[mine & data.agreement.isna(), "agreement"] = average
    data.loc[~neighbors, "agreement"] = 0.0

    lists = table("july_exempt_by_country", cache)
    pairs = {
        (country, code)
        for countries, code in zip(lists.countries, lists.hts_code, strict=True)
        for country in countries.split(";")
    }
    data["country_exempt"] = [
        float((country, code[:8]) in pairs or (country, code) in pairs)
        for country, code in zip(data.country, data.hts10, strict=True)
    ]
    return data


TREATMENT = [
    "section_232",
    "metal",
    "metals_2018",
    "july_exempt",
    "brazil_exempt",
    "canada_list",
    "metals_march_2025",
    "april_2025_exempt",
]


def to_goods(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Merge ten-digit codes that share eight digits, an industry and every tariff rule."""
    data["hts8"] = data.hts10.str[:8]
    key = ["hts8", "sector", "growth", *TREATMENT]
    goods = data[key].drop_duplicates().sort_values(key, kind="stable").reset_index(drop=True)
    variants = goods.groupby("hts8").cumcount()
    split = goods.groupby("hts8").hts8.transform("size") > 1
    goods.insert(0, "good", goods.hts8.where(~split, goods.hts8 + "-" + (variants + 1).astype(str)))
    data = data.merge(goods, on=key, how="left")

    for column in ("agreement", "country_exempt"):
        data[column] = data[column] * data.imports
    rows = data.groupby(["good", "country"], as_index=False)[
        ["imports", "duties", "agreement", "country_exempt"]
    ].sum()
    for column in ("agreement", "country_exempt"):
        rows[column] = rows[column] / rows.imports

    # Fold the smallest sellers of a good into its other sellers.
    total = rows.groupby("good").imports.transform("sum")
    largest = rows.groupby("good").imports.transform("max")
    kept = rows[(rows.imports >= SMALLEST_ROW) | (rows.imports == largest)].copy()
    scale = total[kept.index] / kept.groupby("good").imports.transform("sum")
    kept["imports"] *= scale
    kept["duties"] *= scale
    return goods, kept.sort_values(["good", "country"], kind="stable")


def countries(data: pd.DataFrame, names: pd.Series, cache: Path) -> pd.DataFrame:
    """Every seller with its name and its group in the July 2026 tariffs."""
    settings = yaml.safe_load(read_source("settings", cache))
    july = settings["section_301_forced_labor"]
    union = {str(code) for code in settings["eu27_codes"]}
    groups = {
        "10": july["tier_10pct"],
        "10 in all": july["tier_10pct_net_mfn"],
        "12.5 in all": july["tier_12_5pct_net_mfn"],
        "12.5": july["tier_12_5pct"],
    }
    group_of = {str(code): group for group, members in groups.items() for code in members}
    out = pd.DataFrame({"country": sorted(data.country.unique())})
    out["name"] = [
        NAMES.get(names[code], names[code].title().replace(" And ", " and ")) for code in out.country
    ]
    out["european_union"] = out.country.isin(union).astype(int)
    out["july_2026"] = out.country.map(group_of).fillna("")
    return out


def header(title: str, *keys: str) -> str:
    """The comment lines on top of a table: what it is and where it comes from."""
    lines = [f"# {title}", "#", f"# Written by scripts/build_tariff_tables.py, read {READ_ON}, from:"]
    for repository in (CBO, YALE):
        paths = [SOURCES[key][1] for key in keys if SOURCES[key][0] == repository]
        if paths:
            lines.append(f"#   {repository} @ {COMMITS[repository][:8]}")
            lines += [f"#     {path}" for path in paths]
    return "\n".join(lines) + "\n"


def as_csv(frame: pd.DataFrame) -> str:
    return frame.to_csv(index=False, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)


def build(cache: Path) -> dict[str, str]:
    """Every table, as text, by file name."""
    data = imports_of_2024(cache)
    names = data.attrs["names"]
    goods10 = pd.DataFrame({"hts10": sorted(data.hts10.unique())})
    goods10 = with_other_tariffs(with_section_232(with_sectors(goods10, cache), cache), cache)
    data = country_rules(data.merge(goods10, on="hts10", how="left"), cache)
    goods, rows = to_goods(data)

    rows["imports"] = (rows.imports / 1e3).round().astype(int)
    rows["duties"] = (rows.duties / 1e3).round().astype(int)
    rows = rows[rows.imports > 0].copy()
    goods = goods[goods.good.isin(rows.good)].copy()
    for column in ("agreement", "country_exempt"):
        rows[column] = rows[column].round(3).map(lambda value: f"{value:g}" if value else "")
    for column in ("july_exempt", "brazil_exempt"):
        goods[column] = goods[column].map(lambda value: f"{value:g}" if value else "")
    for column in ("metals_2018", "metals_march_2025", "april_2025_exempt"):
        goods[column] = goods[column].map(lambda value: str(value) if value else "")

    elasticities = table("elasticities", cache).rename(
        columns={"NAICS_4DIGIT": "sector", "NEW": "elasticity"}
    )
    mean = pd.to_numeric(elasticities.elasticity).mean()
    used = sorted(set(goods.sector))
    known = elasticities.set_index("sector").elasticity
    sectors = pd.DataFrame(
        {
            "sector": used,
            "elasticity": [f"{float(known.get(sector, mean)):.6f}" for sector in used],
            "estimated": [int(sector in known.index) for sector in used],
        }
    )

    # CBO's file has the size of the response in each twelve months after a tariff begins
    # (elas_full_yr) and what that comes to by calendar year when it begins in June 2025.
    path = table("response_path", cache).dropna(subset=["Year"])
    path = pd.DataFrame(
        {
            "year": range(1, len(path) + 1),
            "from_june": pd.to_numeric(path["final_path"]).map("{:.6f}".format),
            "from_january": pd.to_numeric(path["elas_full_yr"]).map("{:.2f}".format),
        }
    )

    growth = table("import_growth", cache)
    growth.columns = [column.lower().removeprefix("mg") or "all" for column in growth.columns]

    exempt = ("july_exempt", "july_exempt_by_country")
    brazil = ("brazil_exempt", "brazil_aircraft", "brazil_drugs")
    section = ("settings", "car_parts", "car_parts_not_covered", "truck_parts", "metals")
    months = tuple(key for key in SOURCES if key.startswith("agreement_2026_"))
    return {
        "tariff_goods.csv": header(
            "One row for each imported good: its industry and every tariff rule it falls under.",
            "crosswalk",
            "metals_march_2025",
            *section,
            exempt[0],
            *brazil,
            "canada_goods",
        )
        + "#\n"
        "# good               eight-digit code, with a number when its parts are treated differently\n"
        "# sector             four-digit industry (NAICS), which picks the elasticity\n"
        "# growth             the group in CBO's projection of imports\n"
        "# section_232        the national-security tariff in force on 27 December 2026\n"
        "# metals_2018        the metals tariff of 2018 that today's replaced, percent\n"
        "# july_exempt        share outside the July 2026 tariffs for every country\n"
        "# brazil_exempt      share outside the July 2026 tariff on Brazil\n"
        "# canada_list        list of the August 2026 tariffs on Canadian goods\n"
        "# metals_march_2025  1 when CBO lists it under the March 2025 metals tariffs\n"
        "# april_2025_exempt  1 when the April 2025 tariffs by country left it out\n" + as_csv(goods),
        "tariff_imports_2024.csv": header(
            "United States imports for consumption and the duties on them, 2024, $ thousands.",
            "imports",
            "returned_goods",
            exempt[1],
            *months,
        )
        + "#\n"
        "# agreement       share that enters duty-free under the agreement with Canada and Mexico,\n"
        "#                 as importers claimed it in March to August 2026\n"
        "# country_exempt  share outside the July 2026 tariffs for this country alone\n"
        "#\n"
        f"# A seller below ${SMALLEST_ROW:,} of a good is folded into the good's other sellers.\n"
        "# American goods that come back and military goods are left out ($109B), as CBO does.\n"
        + as_csv(rows),
        "tariff_countries.csv": header(
            "The sellers in tariff_imports_2024.csv, by Census Bureau code.", "imports", "settings"
        )
        + "#\n# july_2026  the rate under the July 2026 tariffs on 60 economies, percent. 'in all'\n"
        "#            means that it only fills up to that total rate\n" + as_csv(countries(rows, names, cache)),
        "tariff_elasticities.csv": header(
            "How easily buyers switch between countries, by industry, ten years on.", "elasticities"
        )
        + "#\n# estimated  0 when CBO has no figure for the industry and the mean stands in\n"
        + as_csv(sectors),
        "tariff_response_path.csv": header(
            "How the response to a tariff builds up, by calendar year from the one it begins in.",
            "response_path",
        )
        + "#\n"
        "# from_june     for a tariff that begins in June, CBO's path for the tariffs of 2025\n"
        "# from_january  for a tariff that begins in January\n"
        "#\n"
        "# Elasticities of trade after Boehm, Levchenko and Pandalai-Nayar. Only the size of a year\n"
        "# beside the last one is used; the level comes from tariff_elasticities.csv.\n"
        + as_csv(path),
        "tariff_import_growth.csv": header(
            "CBO's January 2025 projection of goods imports, $ billions, before the 2025 tariffs.",
            "import_growth",
        )
        + "#\n# pet petroleum, capair aircraft, capcomp computers, capoth other capital goods, oth the rest\n"
        + as_csv(growth),
        "tariff_sources.csv": "source,url,sha256,read\n"
        + "".join(f"{key},{url_of(key)},{SOURCES[key][2]},{READ_ON}\n" for key in SOURCES),
        "LICENSE_yale_tariff_rate_tracker.txt": read_source("license", cache).decode("utf-8"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--cache", type=Path, required=True, help="folder for the downloads")
    parser.add_argument("--check", action="store_true", help="compare, write nothing")
    args = parser.parse_args()
    tables = build(args.cache)
    different = 0
    for name, text in tables.items():
        target = OUT_DIR / name
        if args.check:
            same = target.exists() and target.read_text(encoding="utf-8") == text
            print(f"{name}: {'matches' if same else 'DIFFERS'}")
            different += not same
        else:
            target.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {target.relative_to(PROJECT_ROOT)} ({len(text) / 1e6:.2f} MB)")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
