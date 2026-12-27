#!/usr/bin/env python3
"""
Run CBO's own case through this site's tariff method and compare the results.

The Congressional Budget Office published the inputs and the result of one run of its tariff
model: the tariffs in force on 15 November 2025
(https://github.com/US-CBO/conventional-tariff-analysis-model). ``fiscal_model/tariff_model.py``
applies the same formulas, written again. This script gives it CBO's inputs, with CBO's rates
for that day, and sets the two results side by side.

It checks the formulas and nothing else. The pages of this site use other lists of goods and
the rates of a later day, which this comparison does not test.

    python scripts/check_tariff_method.py --cache DIR           # run, print, rewrite the table
    python scripts/check_tariff_method.py --cache DIR --check   # run and compare the table

The result is kept in ``fiscal_model/data_files/trade/cbo_november_2025_check.csv``, which
``tests/test_tariff_model.py`` reads.

Three things differ from the way the pages are scored, because CBO's run has them:

* the duty of 2024 is divided by the value that was dutiable, where the pages divide it by
  all imports;
* goods that enter under the agreement with Canada and Mexico cost 3% more, for proving
  where they come from. The cost counts in the price and brings in no revenue;
* a fiscal year takes 29.76% of the *fiscal* year before it. The pages take it from the
  calendar year before, which is what the share describes.
"""

from __future__ import annotations

import argparse
import io
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.tariff_model import (  # noqa: E402
    ABSORBED_ABROAD,
    DATA_DIR,
    SAME_FISCAL_YEAR,
    Flows,
)
from scripts import build_tariff_tables as tables  # noqa: E402

RESULT = DATA_DIR / "cbo_november_2025_check.csv"

#: The files of CBO's run that the tables of the site don't need, with their SHA-256.
SOURCES = {
    "settings": (
        "config/default.yaml",
        "ec0c12c88a7b9d259af44138967f7834218bd9957ea7936f4434ccaa8d91b134",
    ),
    "result": (
        "outputs/replication/fy_revenue_summary.csv",
        "b547d114572e5fc412676a2eedaca18c844d60e38ff1cc60888fe29d5dd86223",
    ),
    "agreement": (
        "inputs/usmca/usmca_utilization_rates.csv",
        "b29f7d8b49de021e6cf01d723f5d74f361df5f0e6ae9d4f8dfca6e928da4f32c",
    ),
    "offset": (
        "inputs/offset/2025OffsetPostHR1.csv",
        "4e7553f6b87695d72d8f8270358c3258e7b7da56ab3e0f4323991823ddb8fca1",
    ),
    "country_rates": (
        "inputs/hts_lists/aug_1_recip_updated.csv",
        "c2765197f28d884fca37f44ca3d9ab4030e8909ecb52f772c579e6fb74297919",
    ),
    "returned_goods": (
        "inputs/hts_lists/reimports_and_mil.csv",
        "9d809af69e6b3112d45f2efedabf2396960e2f525f0f4b9d0111703d0cf05a66",
    ),
    **{
        name: (f"inputs/hts_lists/{file}.csv", digest)
        for name, file, digest in (
            (
                "aircraft",
                "aircraft",
                "a487d4a90f2a5d59ce7c0967ec83dff051292c871b5c878a231a030440c479e1",
            ),
            (
                "derivatives_high",
                "alst_deriv_h",
                "489b800d51b4f0cb66ee23e4b1a611d059a970439d570ac650dbd623d303d010",
            ),
            (
                "derivatives_low",
                "alst_deriv_l",
                "c35abae59c070c1d101600bb8f4113797e51bfc2242a673f6e4e0cae691e9471",
            ),
            (
                "metals",
                "alum_steel",
                "36533acdc12b0c441a6fd321623abb97c0350f25b66d775b08ab13df4f0300f9",
            ),
            (
                "exempt",
                "annex_2_september",
                "95ed6077c4a813dd763991f3651e9a52c3309b53895799b2443a6458b9dfe7d5",
            ),
            (
                "car_parts",
                "auto_parts",
                "432e2bc342d843c9b7550aa6cd3268cb6ae08717c4a602df5b4d7602f84c3b21",
            ),
            (
                "cars",
                "autos",
                "0ed5d22d6314a3d41035210a2c2945247a0b38f1ff62c0d01c5e3ec983d02c09",
            ),
            (
                "brazil_exempt",
                "brazil_exemptions",
                "e38b95e42d56ef3edafbf85ab9e47747619242f043083944e4f0e4e511d399bd",
            ),
            (
                "cabinets",
                "cabinets",
                "3a7be4bcfab153e629e2012494814654e156e4c93d7722a0da70ce379e1db8dc",
            ),
            (
                "copper",
                "copper",
                "7d30f8c3c7a38a69fd726499b839889db2e56da5f98e2b98503b81d65dfd22d2",
            ),
            (
                "canadian_energy",
                "energy",
                "a30a6cfcf136e3d1e7df8d80971a87d58d9dad2938b51cc02cca59db023496e1",
            ),
            (
                "european_resources",
                "eu_nat_resources",
                "2828f3bb2cfc5490c15e665053a65c69c5a5f435891f14893f845c63f61b5a74",
            ),
            (
                "drug_inputs",
                "pharma_inputs",
                "d10244a424d3d0266e2d93e2902efb78c30ffffda2aee7ca91ebf1a21196d584",
            ),
            (
                "buses",
                "trucks_bus",
                "e227a1e595717440685485abb90d7f4171cd1c938ecd5a1aa0de81bbd2bacf6b",
            ),
            (
                "trucks",
                "trucks_nonbus",
                "3c1b8612579a0b9a94afc3975575c1b0966cb60746b294722a9ac5c3c0a9c7c5",
            ),
            (
                "truck_parts",
                "trucks_parts",
                "a4ded36b85d4c62b3c4df1435447858fe6b4b82f99192328aefc5d30c433617e",
            ),
            (
                "furniture",
                "upholstery",
                "3e9b91c97f2bf882cccfb83d0601a1e8c98862f7c081c72b91c029bd86bae7e3",
            ),
            (
                "wood",
                "wood",
                "17288ba308016e2b2ad302e300a7bfa0a39f17de6a604399ae9af3f3b9217cf7",
            ),
        )
    },
}

#: Census codes. The second Canada and Mexico hold what enters under the agreement; CBO
#: numbers them one higher.
CANADA, CANADA_AGREEMENT = "1220", "1221"
MEXICO, MEXICO_AGREEMENT = "2010", "2011"
AGREEMENT = {CANADA: CANADA_AGREEMENT, MEXICO: MEXICO_AGREEMENT}
BRAZIL, UNITED_KINGDOM, RUSSIA, CHINA, JAPAN, GERMANY = (
    "3510",
    "4120",
    "4621",
    "5700",
    "5880",
    "4280",
)

#: The rows of CBO's result, by its own names.
SELLERS = {
    "Non-USMCA Canada": CANADA,
    "USMCA Canada": CANADA_AGREEMENT,
    "Non-USMCA Mexico": MEXICO,
    "USMCA Mexico": MEXICO_AGREEMENT,
    "Germany": GERMANY,
    "China": CHINA,
    "Japan": JAPAN,
}
REST = "Rest of World:"

FIRST, LAST = 2025, 2035


def table(name: str, cache: Path) -> pd.DataFrame:
    path, digest = SOURCES[name]
    raw = tables.read_pinned((tables.CBO, path, digest), cache / "november_2025")
    return pd.read_csv(io.BytesIO(raw), dtype=str, encoding="utf-8-sig")


def on_list(codes: pd.Series, name: str, cache: Path) -> np.ndarray:
    """Which codes are on one of CBO's lists. A short code stands for all that begin with it."""
    listed = set(table(name, cache).I_COMMODITY.str.replace(".", "", regex=False))
    found = np.zeros(len(codes), dtype=bool)
    for length in sorted({len(code) for code in listed}):
        found |= codes.str[:length].isin(listed).to_numpy()
    return found


def imports_by_seller(cache: Path) -> pd.DataFrame:
    """Imports, dutiable imports and duties of 2024, with Canada and Mexico split in two."""
    data = tables.table("imports", cache)
    data = data[data.CTY_CODE.str.fullmatch(r"[1-9]\d{3}")]
    rows = pd.DataFrame(
        {
            "code": data.I_COMMODITY,
            "country": data.CTY_CODE,
            "imports": pd.to_numeric(data.CON_VAL_YR),
            "dutiable": pd.to_numeric(data.DUT_VAL_YR),
            "duties": pd.to_numeric(data.CAL_DUT_YR),
        }
    )
    # The regular duty that a "15% in all" counts, as CBO takes it before the split.
    rows["regular"] = (rows.duties / rows.imports * 100).fillna(0.0)
    rows["agreement"] = False

    shares = table("agreement", cache).set_index("HTS")
    parts = [rows[~rows.country.isin(list(AGREEMENT))]]
    for name, country in (("Canada", CANADA), ("Mexico", MEXICO)):
        own = rows[rows.country == country]
        used, duty = (
            pd.to_numeric(own.code.map(shares[column])).fillna(0.0)
            for column in (f"USMCA_Utilization_Rate_{name}", f"USMCA_Duty_Share_{name}")
        )
        parts.append(own.assign(imports=own.imports * (1 - used), duties=own.duties * (1 - duty)))
        parts.append(
            own.assign(
                country=AGREEMENT[country],
                imports=own.imports * used,
                duties=own.duties * duty,
                agreement=True,
            )
        )
    rows = pd.concat(parts, ignore_index=True)
    returned = set(table("returned_goods", cache).I_COMMODITY)
    rows = rows[~rows.code.isin(returned) & (rows.imports > 0)].reset_index(drop=True)
    rows["old"] = np.where(rows.dutiable > 0, rows.duties / rows.dutiable.where(rows.dutiable > 0, 1), 0)
    return rows


def rates_of_november_2025(rows: pd.DataFrame, cache: Path) -> np.ndarray:
    """The added duty on every flow in percent, by CBO's rules in CBO's order.

    A later rule replaces what an earlier one set, as in CBO's code.
    """
    path, digest = SOURCES["settings"]
    raw = tables.read_pinned((tables.CBO, path, digest), cache / "november_2025")
    settings = yaml.safe_load(raw)["tariffs"]
    rates, assumed = settings["rates"], settings["misc_params"]

    known = pd.read_csv(DATA_DIR / "tariff_countries.csv", comment="#", dtype=str)
    union = set(known.country[known.european_union == "1"])
    code, country = rows.code, rows.country
    listed = {
        name: on_list(code, name, cache)
        for name in SOURCES
        if name not in ("settings", "result", "agreement", "offset", "country_rates", "returned_goods")
    }

    def sold_by(*codes: str) -> np.ndarray:
        return country.isin(codes).to_numpy()

    european, british, japanese = sold_by(*union), sold_by(UNITED_KINGDOM), sold_by(JAPAN)
    under_agreement = rows.agreement.to_numpy()
    regular = rows.regular.to_numpy()

    # By country, with "15% in all" for the European Union and Japan.
    by_country = table("country_rates", cache).set_index("country_code").rate.astype(float)
    default = np.where(
        european | sold_by(CANADA, MEXICO) | under_agreement,
        0.0,
        settings["reciprocals"]["default_rate"],
    )
    rate = country.map(by_country).fillna(pd.Series(default)).to_numpy(dtype=float)
    for sellers, in_all in (
        (european, rates["eu_capped_rate"]),
        (japanese, rates["jp_capped_rate"]),
    ):
        rate = np.where(sellers, np.maximum(in_all - regular, 0), rate)
    rate[listed["exempt"]] = 0

    # Cars and their parts. A car under the agreement pays on its foreign content.
    cars, parts = listed["cars"], listed["car_parts"]
    others = ~(european | british | japanese)
    rate = np.where(cars & others, rates["auto_rate"], rate)
    rate = np.where(parts & others, rates["auto_parts_rate"], rate)
    rate = np.where((cars | parts) & british, rates["uk_autos_parts_rate"] - regular, rate)
    rate = rate + np.where(parts, assumed["auto_parts_rebate"], 0)
    for seller, content in (
        (CANADA_AGREEMENT, assumed["us_content_ca_autos"]),
        (MEXICO_AGREEMENT, assumed["us_content_mx_autos"]),
    ):
        rate = np.where(cars & sold_by(seller), rates["auto_rate"] * (1 - content), rate)
    rate = np.where(parts & under_agreement, 0, rate)

    # Trucks, buses and their parts.
    trucks, truck_parts = listed["trucks"], listed["truck_parts"] & ~parts
    rate = np.where(trucks, rates["trucks_nonbus_rate"], rate)
    rate = np.where(listed["buses"], rates["trucks_bus_rate"], rate)
    rate = np.where(truck_parts & ~under_agreement, rates["auto_parts_rate"], rate)
    rate = rate + np.where(truck_parts, assumed["auto_parts_rebate"], 0)
    for seller, content in (
        (CANADA_AGREEMENT, assumed["us_content_ca_trucks"]),
        (MEXICO_AGREEMENT, assumed["us_content_mx_trucks"]),
    ):
        rate = np.where(trucks & sold_by(seller), rates["trucks_nonbus_rate"] * (1 - content), rate)

    # What Canada and Mexico sell outside the agreement. (CBO's rule for Mexican tomatoes
    # looks for a code without its leading zero, so it finds none in CBO's run or here.)
    canadian = sold_by(CANADA)
    rate = np.where(canadian & ~(cars | parts), rates["ca_base_rate"], rate)
    rate = np.where(sold_by(MEXICO) & ~(cars | parts), rates["mx_base_rate"], rate)
    rate = np.where(canadian & listed["canadian_energy"], rates["ca_energy_rate"], rate)
    potash = code.str.startswith("28152000").to_numpy() & sold_by(CANADA, MEXICO)
    rate = np.where(potash, rates["camx_potash_rate"], rate)

    # Steel and aluminum, and a share of the goods made with them.
    metals = listed["metals"] & ~parts
    on_metal = np.where(british, rates["uk_alum_steel_rate"], rates["alum_steel_rate"])
    rate = np.where(metals, on_metal, rate)
    on_goods = np.where(british, rates["uk_alum_steel_rate"], rates["alum_steel_deriv_rate"])
    for name, share in (
        ("derivatives_high", assumed["alum_steel_deriv_high_share"]),
        ("derivatives_low", assumed["alum_steel_deriv_low_share"]),
    ):
        rate = np.where(listed[name] & ~parts, rate * (1 - share) + on_goods * share, rate)
    any_metal = listed["metals"] | listed["derivatives_high"] | listed["derivatives_low"]
    aluminum = any_metal & code.str.startswith("76").to_numpy()
    rate = np.where(aluminum & sold_by(RUSSIA), rates["ru_alum_rate"], rate)

    # Brazil, wood, China, copper, and aircraft and materials from partners with a deal.
    left_out = listed["brazil_exempt"] | cars | parts | any_metal | listed["copper"]
    rate = rate + np.where(sold_by(BRAZIL) & ~left_out, rates["brazil_added_rate"], 0)
    rate = np.where(listed["wood"] & ~british, rates["wood_rate"], rate)
    rate = np.where(listed["furniture"] & others, rates["upholstery_rate"], rate)
    rate = np.where(listed["cabinets"] & others, rates["cabinets_rate"], rate)
    rate = rate + np.where(sold_by(CHINA), rates["china_added_rate"], 0)
    share = assumed["copper_deriv_share"]
    rate = np.where(
        listed["copper"], rate * (1 - share) + rates["copper_deriv_rate"] * share, rate
    )
    partner = european | british | japanese
    rate = np.where(listed["aircraft"] & partner, rate * assumed["civil_aircraft_share"], rate)
    free = (listed["european_resources"] | listed["drug_inputs"]) & european
    return np.maximum(np.where(free, 0, rate), 0)


def as_flows(rows: pd.DataFrame, cache: Path) -> Flows:
    """CBO's data in the form the method of the site takes."""
    goods = pd.DataFrame({"good": sorted(rows.code.unique())})
    crosswalk = tables.table("crosswalk", cache).drop_duplicates("hts10").set_index("hts10")
    # A code that is newer than the crosswalk goes to an industry of its own.
    goods["sector"] = goods.good.map(crosswalk.naics).fillna("9900").str[:4]
    goods["growth"] = goods.good.map(crosswalk.cmac).fillna("mgoth")
    industries = sorted(goods.sector.unique())
    known = tables.table("elasticities", cache).set_index("NAICS_4DIGIT").NEW.astype(float)
    projection = tables.table("import_growth", cache).set_index("YEAR").astype(float)
    sellers = pd.DataFrame({"country": sorted(rows.country.unique())})
    return Flows(
        goods=goods,
        sellers=sellers,
        good=pd.Index(goods.good).get_indexer(rows.code),
        seller=pd.Index(sellers.country).get_indexer(rows.country),
        imports=rows.imports.to_numpy(dtype=float) / 1e9,
        old=rows.old.to_numpy(dtype=float),
        agreement=rows.agreement.to_numpy(),
        country_exempt=np.zeros(len(rows)),
        industry=pd.Index(industries).get_indexer(goods.sector),
        elasticity=np.array([known.get(sector, known.mean()) for sector in industries]),
        growth=MappingProxyType(
            {
                year: (projection.loc[str(year)] / projection.loc["2024"])[goods.growth].to_numpy()
                for year in range(2024, LAST + 1)
            }
        ),
    )


@dataclass(frozen=True)
class Comparison:
    """Revenue by seller and fiscal year, $ billions: CBO's result and this method's."""

    frame: pd.DataFrame

    @property
    def totals(self) -> pd.DataFrame:
        return self.frame.groupby("year")[["cbo", "this_method"]].sum()


def compare(cache: Path) -> Comparison:
    rows = imports_by_seller(cache)
    added = rates_of_november_2025(rows, cache) / 100
    flows = as_flows(rows, cache)
    raw = tables.read_pinned(
        (tables.CBO, *SOURCES["settings"]), cache / "november_2025"
    )
    costs = yaml.safe_load(raw)["tariffs"]["misc_params"]
    proof = np.where(flows.agreement, costs["ca_usmca_cost"] / 100, 0.0)
    price = (1 + flows.old + (1 - ABSORBED_ABROAD) * (added + proof)) / (1 + flows.old)

    path = tables.table("response_path", cache).set_index("Year").final_path.astype(float)
    offset = table("offset", cache).set_index("Year").Offset.astype(float)
    group = rows.country.map({code: name for name, code in SELLERS.items()}).fillna(REST)
    results = []
    before: pd.Series | None = None
    for year in range(FIRST, LAST + 1):
        left = flows.share_left(price, path[str(year)] / path[str(LAST)])
        change = flows.imports_in(year) * (left * added - (1 - left) * flows.old)
        revenue = pd.Series(change).groupby(group.to_numpy()).sum() * (1 - offset[str(year)])
        if before is not None:
            revenue = (1 - SAME_FISCAL_YEAR) * before + SAME_FISCAL_YEAR * revenue
            results.append(revenue.rename(year))
        before = revenue
    ours = pd.concat(results, axis=1).stack().rename("this_method")
    published = table("result", cache).set_index("Country")
    frame = ours.rename_axis(["seller", "year"]).reset_index()
    frame["cbo"] = [
        float(published.loc[seller, str(year)]) / 1e9
        for seller, year in zip(frame.seller, frame.year, strict=True)
    ]
    order = {name: place for place, name in enumerate([*SELLERS, REST])}
    frame = frame.sort_values(["seller", "year"], key=lambda c: c.map(order) if c.name == "seller" else c)
    return Comparison(frame[["seller", "year", "cbo", "this_method"]].reset_index(drop=True))


def as_text(comparison: Comparison) -> str:
    lines = [
        "# The tariffs in force on 15 November 2025: CBO's result and this site's method on CBO's",
        "# inputs, $ billions by fiscal year, after the offset in income and payroll taxes.",
        f"# CBO: {tables.CBO} at {tables.CBO_COMMIT}, outputs/replication/fy_revenue_summary.csv.",
        "# Written by scripts/check_tariff_method.py. Don't edit by hand.",
    ]
    body = comparison.frame.to_csv(index=False, lineterminator="\n", float_format="%.3f")
    return "\n".join(lines) + "\n" + body


def report(comparison: Comparison) -> str:
    totals = comparison.totals
    lines = [f"{'year':<8}{'CBO':>10}{'this method':>14}{'gap':>9}"]
    for year, row in totals.iterrows():
        lines.append(
            f"{year:<8}{row.cbo:>10.1f}{row.this_method:>14.1f}"
            f"{(row.this_method / row.cbo - 1) * 100:>8.2f}%"
        )
    cbo, ours = totals.cbo.sum(), totals.this_method.sum()
    lines.append(f"{'total':<8}{cbo:>10.1f}{ours:>14.1f}{(ours / cbo - 1) * 100:>8.2f}%")
    lines.append("")
    for seller, rows in comparison.frame.groupby("seller", sort=False):
        cbo, ours = rows.cbo.sum(), rows.this_method.sum()
        lines.append(f"{seller:<20}{cbo:>9.1f}{ours:>9.1f}{(ours / cbo - 1) * 100:>8.2f}%")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    comparison = compare(arguments.cache)
    print(report(comparison))
    text = as_text(comparison)
    if arguments.check:
        if RESULT.read_text(encoding="utf-8") != text:
            print(f"{RESULT.name} is out of date")
            return 1
        return 0
    RESULT.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
