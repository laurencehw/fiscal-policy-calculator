"""The tables behind the tariff scores: what they hold, and that they agree with each other."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from scripts import build_tariff_tables as tables

TRADE = Path(__file__).resolve().parent.parent / "fiscal_model" / "data_files" / "trade"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(TRADE / name, comment="#", dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def goods() -> pd.DataFrame:
    return read("tariff_goods.csv")


@pytest.fixture(scope="module")
def imports() -> pd.DataFrame:
    frame = read("tariff_imports_2024.csv")
    return frame.assign(imports=frame.imports.astype(float), duties=frame.duties.astype(float))


@pytest.fixture(scope="module")
def sellers() -> pd.DataFrame:
    return read("tariff_countries.csv")


@pytest.fixture(scope="module")
def rates() -> pd.DataFrame:
    return read("tariffs_in_force.csv")


def test_the_tables_name_the_same_goods_and_sellers(goods, imports, sellers):
    assert goods.good.is_unique
    assert set(imports.good) == set(goods.good)
    assert set(imports.country) == set(sellers.country)
    assert sellers.name.is_unique
    assert not imports.duplicated(["good", "country"]).any()
    assert set(goods.sector) == set(read("tariff_elasticities.csv").sector)
    assert set(goods.growth) < set(read("tariff_import_growth.csv").columns)


def test_folding_small_sellers_keeps_the_totals(imports):
    """The Census Bureau's 2024 totals are $3,251.2B of imports and $76.2B of duties.

    $108.9B of the imports are returned American goods and military goods, left out as in
    CBO's model.
    """
    assert imports.imports.sum() / 1e6 == pytest.approx(3251.2 - 108.9, abs=0.1)
    assert imports.duties.sum() / 1e6 == pytest.approx(76.2, abs=0.1)


def test_imports_under_each_national_security_tariff(goods, imports):
    totals = imports.merge(goods, on="good").groupby("section_232").imports.sum() / 1e6
    expected = {
        "cars": 255.7,
        "car_parts": 202.1,
        "trucks": 23.2,
        "metals_core": 93.6,
        "metals_made": 118.6,
        "metals_machinery": 26.1,
        "metals_further": 60.4,
        "lumber": 7.0,
    }
    for name, billions in expected.items():
        assert totals[name] == pytest.approx(billions, abs=0.1), name


def test_goods_of_the_2018_metals_tariffs_are_all_under_todays(goods):
    """Today's metals tariffs replaced them, so none may be left outside."""
    old = goods[goods.metals_2018 != ""]
    assert set(old.section_232) <= {"metals_core", "metals_made", "metals_machinery", "metals_further"}


def test_the_groups_of_the_july_2026_tariffs(sellers):
    """17, 28, 3 and 38 economies: the 60 of the notice, with the 27 of the European Union apart."""
    groups = sellers[sellers.july_2026 != ""].groupby("july_2026").size().to_dict()
    assert groups == {"10": 17, "10 in all": 28, "12.5 in all": 3, "12.5": 38}
    assert (sellers.european_union == "1").sum() == 27
    assert sum(groups.values()) - 27 + 1 == 60


def test_the_rates_name_goods_and_sellers_that_exist(goods, sellers, rates):
    known = set(sellers.name) | set(sellers.july_2026) | {"all", "European Union"}
    assert {name for cell in rates.countries for name in cell.split(";")} <= known
    lists = {"july_2026", "brazil", "canada", "canada_with_232"}
    named = {cell.split()[0] for cell in rates.goods}
    assert named - lists == set(goods.section_232) - {""}
    assert set(rates.rule) == {"add", "fill"}
    assert set(rates.scope) == {"", "agreement"}


def test_every_rate_has_a_source_and_a_first_day(rates):
    assert (rates.source != "").all()
    for row in rates.itertuples():
        assert date(2025, 1, 1) < date.fromisoformat(row.since) <= date(2026, 12, 27)
    steps = rates[rates["from"] != ""]
    assert sorted(set(steps["from"])) == ["2027-01-01", "2028-01-01"]


def test_the_2018_metals_lists():
    assert tables.tariff_of_2018("7206100000") == 25
    assert tables.tariff_of_2018("7216910010") == 0
    assert tables.tariff_of_2018("7601103000") == 10
    assert tables.tariff_of_2018("7616995160") == 0


def test_the_longest_matching_code_decides():
    rules = {"8708": "parts", "870899": "other parts"}
    found = tables.by_longest_prefix(pd.Series(["8708100000", "8708998180", "0101210000"]), rules)
    assert found.tolist() == ["parts", "other parts", None]


def test_the_list_of_sources_is_the_one_the_script_reads():
    listed = read("tariff_sources.csv").set_index("source")
    assert set(listed.index) == set(tables.SOURCES)
    for key, (_repository, _path, digest) in tables.SOURCES.items():
        assert listed.sha256[key] == digest
        assert listed.url[key] == tables.url_of(key)


def test_yales_license_notice_is_beside_its_lists():
    text = (TRADE / "LICENSE_yale_tariff_rate_tracker.txt").read_text(encoding="utf-8")
    assert "Copyright (c) 2025-2026 The Budget Lab at Yale" in text


def test_the_tables_rebuild_from_the_pinned_files():
    """Set TARIFF_SOURCES_DIR to a folder with the downloads to run this one."""
    cache = os.environ.get("TARIFF_SOURCES_DIR")
    if not cache:
        pytest.skip("needs 40 MB of downloads: python scripts/build_tariff_tables.py --cache DIR --check")
    for name, text in tables.build(Path(cache)).items():
        assert (TRADE / name).read_text(encoding="utf-8") == text, name
