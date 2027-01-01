"""Verification tests for the static budget-anatomy dataset (PR 1).

Reads the vendored CBO CSVs independently to check every accounting identity,
GDP-share reproduction, FY2025 splice equivalence, and SHA-256 pin.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from scripts import build_budget_anatomy as bba

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "fiscal_model" / "data_files" / "budget_anatomy"

# Independent copy of the pinned SHA-256 digests from planning/BUDGET_ANATOMY.md
# and fiscal_model/data_files/budget_anatomy/PROVENANCE.csv.
EXPECTED_DIGESTS: dict[str, str] = {
    "sources/historical_budget_annual_fy_2026-02.csv": (
        "8fee9c6ec249b8b1685a189edbb28cfa8233022f72fe4f65723eb886c7ac7309"
    ),
    "sources/ten_year_budget_annual_fy_2026-02.csv": (
        "6a2d727e70fb53512e45afdcc8d145f7dc952b2d4e87ca03591cb4e5bd63f0db"
    ),
    "sources/historical_economic_annual_fy_2026-02.csv": (
        "12de0d87266f485685362fca9e8bfaff4d1c3ab5913e2eeee069bf3c7686d651"
    ),
    "sources/actuals/mts_table_1_2026-09-30.json": (
        "af84fede0624a31e158505e2f514b3b1a772b01485baed9f1936d6b08be0c036"
    ),
    "sources/actuals/mts_table_4_2026-09-30.json": (
        "135d23f4d1187f09f58848f576fc61362cbc97b123d004b93c69905813230114"
    ),
    "sources/actuals/mts_table_9_2026-09-30.json": (
        "4b18f24e350d5f7103a13b1618922eb520b276b2922719cd8744659093478142"
    ),
    "sources/actuals/mts_table_1_2025-09-30.json": (
        "dd5e7846068fb0047ce7e4232c42e166abe24c9ff9ab4d1cf6cb2d723873b872"
    ),
    "sources/actuals/mts_table_4_2025-09-30.json": (
        "ba49645c170b5684171b3ddf35d8f9bc5acdbe7e7ccac803e0d464592824c177"
    ),
    "sources/actuals/mts_table_9_2025-09-30.json": (
        "c1408c3f78f42bf503a5ee3e27d0c33bdf266ce2916a751b610cf9f6a2d5606c"
    ),
    "sources/actuals/cbo_61986_summary_page_text.txt": (
        "0b4989ce9a21b61f8458a51e888e2e114eed5f3b5febee6efdf20c5ae6e12ae6"
    ),
    "sources/trust_funds/mts_table_8_2015-09-30.json": (
        "206a3a13335982c8e4a8f31f67d20eac0d55b952d8fff0e84845928efbeb5f85"
    ),
    "sources/trust_funds/mts_table_8_2016-09-30.json": (
        "ab94d52417fffc4f77d262bef46735d8a13c83fb4bdd080a06dbe85bd066a65d"
    ),
    "sources/trust_funds/mts_table_8_2017-09-30.json": (
        "40c5e3273d4274c2fc7c6694ccbad5ec78b70c8b1b7268ff77b081c6a36ecc93"
    ),
    "sources/trust_funds/mts_table_8_2018-09-30.json": (
        "0141a83afb70b458aa0a394e74395e8b6d46027ee2c7a48fd3b0aa68a5c2cee9"
    ),
    "sources/trust_funds/mts_table_8_2019-09-30.json": (
        "b114d6e61b14e096aa12c95188ea2c58280c36ab23e4f3c7c19a74beeec8e6d7"
    ),
    "sources/trust_funds/mts_table_8_2020-09-30.json": (
        "b7005c9df68b14b1d6582c8cfd01b4dbd50dc88e856e5e92309267ef291b068b"
    ),
    "sources/trust_funds/mts_table_8_2021-09-30.json": (
        "20fd431acdc1243a242f9e1281a4ccff5bb3ca3cdee46c2eb458de3a9a4a06dc"
    ),
    "sources/trust_funds/mts_table_8_2022-09-30.json": (
        "719013dce552fc7d6f58a89761623256469965b6f1ce213170fed11d2084d1c9"
    ),
    "sources/trust_funds/mts_table_8_2023-09-30.json": (
        "5d357152f39b28cc69abee2f6c2180eede29a3757cf3412215a52827d5650c43"
    ),
    "sources/trust_funds/mts_table_8_2024-09-30.json": (
        "740b8f05901d46899dcf1d1e68a1e82aaabc82f151037363fc83dc88e271dae3"
    ),
    "sources/trust_funds/mts_table_8_2025-09-30.json": (
        "991c5146ae2ad5325bc98f29c54b1851288a0cea1e135e93822872b3fa694b3c"
    ),
    "sources/trust_funds/mts_table_8_2026-09-30.json": (
        "66acf63a19d90b0d5bb066d47f3585985050a11037e5df47b228d73cfb96b326"
    ),
    "sources/tax_expenditures/Tax-Expenditures-FY2027.xlsx": (
        "3633f6d3f4c7345248ff8c9784140ba648d2c25b060b8452d119eca8d25faf7f"
    ),
    "sources/debt/fred_GFDEBTN.csv": (
        "8f5f0b4259d5208e51ec47eb50e66b528cf9ee48c558875030d2044449d9281c"
    ),
    "sources/debt/fred_FYGFDPUN.csv": (
        "829270267f4e348319fded79083c78543b4607fcd6863a52e651edd15c044f3d"
    ),
    "sources/debt/fred_FDHBFRBN.csv": (
        "c7d8bdef4cb345aa15242bd16763afcd3fd5475363d1ed04342e6a1633dde896"
    ),
    "sources/debt/fred_FDHBFIN.csv": (
        "f111c60a4857b6e56f4c49e18b44603a7db893d1b3a534c58f4ef9ab0f4a117f"
    ),
    "sources/debt/fred_FDHBPIN.csv": (
        "ab68c8ef06cb3cd955074d0f8cfb9db0c97cbfc3f55a7413eccfe43f9611cd3a"
    ),
    "sources/debt/mspd_table_1_2026-09-30.json": (
        "d325655cd2828bfd8d0e07a27981fd7ccee2a29426feeef370097aee2c6c28c6"
    ),
    "sources/debt/avg_interest_rates_2026-09-30.json": (
        "68a3b39a3cd006324e59c37ae5bc5763a996cd7c7ca28cee2e4e1bccf718429e"
    ),
    "sources/debt/fred_TREAST.csv": (
        "c220ec6d5432049e77d9f292cd4902e334fb4187cc32701644460612be30f7a1"
    ),
    "sources/debt/tic_slt_table5.txt": (
        "18d2dece0370bf48929341ca3805a5482533520ae42485942a73081fd6cf8392"
    ),
}


def _read_cbo_long(path: Path) -> dict[str, dict[int, float]]:
    """Independent parser for CBO's long-format ``date,variable,value`` CSVs."""
    text = path.read_bytes().decode("utf-8-sig")
    out: dict[str, dict[int, float]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        val = (row.get("value") or "").strip()
        if not val:
            continue
        raw_date = (row.get("date") or "").strip()
        year = int(raw_date[2:]) if raw_date.upper().startswith("FY") else int(raw_date)
        out.setdefault(row["variable"], {})[year] = float(val)
    return out


@pytest.fixture(scope="module")
def payload() -> dict[str, Any]:
    return bba.build_payload()


@pytest.fixture(scope="module")
def hist_csv() -> dict[str, dict[int, float]]:
    return _read_cbo_long(DATA_DIR / "sources" / "historical_budget_annual_fy_2026-02.csv")


@pytest.fixture(scope="module")
def proj_csv() -> dict[str, dict[int, float]]:
    return _read_cbo_long(DATA_DIR / "sources" / "ten_year_budget_annual_fy_2026-02.csv")


@pytest.fixture(scope="module")
def econ_csv() -> dict[str, dict[int, float]]:
    return _read_cbo_long(DATA_DIR / "sources" / "historical_economic_annual_fy_2026-02.csv")


def test_vendored_digests_match_spec() -> None:
    for rel, expected in EXPECTED_DIGESTS.items():
        raw = (DATA_DIR / rel).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected, rel
    assert bba.PINS == EXPECTED_DIGESTS
    assert bba.verify_sources() == EXPECTED_DIGESTS

    with (DATA_DIR / "PROVENANCE.csv").open(encoding="utf-8", newline="") as handle:
        prov_map = {row["file"]: row["sha256"] for row in csv.DictReader(handle)}
    assert prov_map == bba.PINS


def test_verify_sources_refuses_tampered_file(tmp_path: Path) -> None:
    copy_dir = tmp_path / "budget_anatomy"
    shutil.copytree(DATA_DIR, copy_dir)
    target = copy_dir / "sources" / "historical_budget_annual_fy_2026-02.csv"
    target.write_bytes(target.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        bba.build_payload(copy_dir)


def test_years_are_contiguous_and_splice_metadata_is_exact(payload: dict[str, Any]) -> None:
    years = [row["year"] for row in payload["years"]]
    assert years == list(range(1962, 2037))
    assert payload["schema_version"] == 1
    assert payload["first_year"] == 1962
    assert payload["last_year"] == 2036
    assert payload["first_projected_year"] == 2026
    assert payload["source"]["publisher"] == "Congressional Budget Office"
    assert payload["source"]["vintage_label"] == "CBO, February 2026"
    assert len(payload["source"]["files"]) == 3

    for row in payload["years"]:
        if row["year"] < 2026:
            assert row["projected"] is False
            assert row["other_means_of_financing"] is None
        else:
            assert row["projected"] is True
            assert isinstance(row["other_means_of_financing"], float)
        if row["year"] < 1967:
            assert row["mandatory"]["medicare"] == 0.0
        else:
            assert row["mandatory"]["medicare"] > 0.0


def test_every_year_satisfies_budget_identities(
    payload: dict[str, Any],
    hist_csv: dict[str, dict[int, float]],
    proj_csv: dict[str, dict[int, float]],
) -> None:
    for row in payload["years"]:
        year = row["year"]
        cbo = proj_csv if row["projected"] else hist_csv

        cbo_rev_total = cbo["proj_rev_total" if row["projected"] else "rev_total"][year]
        cbo_mand_gross = cbo["proj_mand_excl_offsets" if row["projected"] else "outlays_mandatory_programmatic"][year]
        cbo_disc_total = cbo["proj_outlays_discretionary" if row["projected"] else "disc_total"][year]
        cbo_outlays_total = cbo["proj_outlays_total" if row["projected"] else "outlays_total"][year]

        rev = row["revenue"]
        rev_sum = (
            rev["individual_income"]
            + rev["payroll"]
            + rev["corporate_income"]
            + rev["customs"]
            + rev["other"]
        )
        assert abs(rev_sum - cbo_rev_total) <= 0.5, f"FY{year} revenue components {rev_sum} vs {cbo_rev_total}"
        assert abs(rev["total"] - cbo_rev_total) <= 0.5, f"FY{year} revenue total"

        mand = row["mandatory"]
        mand_sum = (
            mand["social_security"]
            + mand["medicare"]
            + mand["medicaid"]
            + mand["income_security"]
            + mand["veterans_and_federal_retirement"]
            + mand["other"]
        )
        assert abs(mand_sum - cbo_mand_gross) <= 0.5, f"FY{year} mandatory components {mand_sum} vs {cbo_mand_gross}"
        assert abs(mand["total_gross"] - cbo_mand_gross) <= 0.5, f"FY{year} mandatory gross total"

        disc = row["discretionary"]
        assert abs((disc["defense"] + disc["nondefense"]) - cbo_disc_total) <= 0.5, f"FY{year} discretionary"
        assert abs(disc["total"] - cbo_disc_total) <= 0.5, f"FY{year} discretionary total"

        # Sankey identity: money in (revenues + offsetting receipts + borrowing) = gross outlays.
        left = rev["total"] + row["offsetting_receipts"] + row["deficit"]
        right = mand["total_gross"] + disc["total"] + row["net_interest"]
        assert abs(left - right) <= 1.0, f"FY{year} Sankey identity: {left} vs {right}"

        # Net outlays identity against CBO's printed total outlays.
        assert abs(row["outlays_total"] - cbo_outlays_total) <= 0.5, f"FY{year} outlays_total"
        net_outlays = mand["total_gross"] - row["offsetting_receipts"] + disc["total"] + row["net_interest"]
        assert abs(net_outlays - cbo_outlays_total) <= 0.5, f"FY{year} net outlays {net_outlays} vs {cbo_outlays_total}"


def test_debt_to_gdp_matches_cbo_printed_share_and_econ_gdp_cross_check(
    payload: dict[str, Any],
    hist_csv: dict[str, dict[int, float]],
    proj_csv: dict[str, dict[int, float]],
    econ_csv: dict[str, dict[int, float]],
) -> None:
    for row in payload["years"]:
        year = row["year"]
        cbo = proj_csv if row["projected"] else hist_csv
        printed_var = "proj_debt_held_by_public_gdp_share" if row["projected"] else "debt_held_by_public_gdp_share"
        printed_share = cbo[printed_var][year]
        computed_share = (row["debt_held_by_public_end"] / row["gdp"]) * 100.0
        assert abs(computed_share - printed_share) <= 0.1, (
            f"FY{year} debt/GDP {computed_share:.3f}% vs CBO printed {printed_share:.3f}%"
        )

        econ_gdp = econ_csv["gdp"][year]
        rel_diff = abs(row["gdp"] - econ_gdp) / econ_gdp
        assert rel_diff <= 0.005, f"FY{year} implied GDP {row['gdp']} vs economic CSV {econ_gdp} ({rel_diff:.4%})"


def test_surplus_years_derived_from_data(
    payload: dict[str, Any],
    hist_csv: dict[str, dict[int, float]],
    proj_csv: dict[str, dict[int, float]],
) -> None:
    surplus_from_payload = {row["year"] for row in payload["years"] if row["deficit"] < 0}
    surplus_from_cbo = {
        year for year, val in hist_csv["deficit_total"].items() if val > 0
    } | {
        year for year, val in proj_csv["proj_deficit_total"].items() if year >= 2026 and val > 0
    }
    expected = {1969, 1998, 1999, 2000, 2001}
    assert surplus_from_payload == expected
    assert surplus_from_cbo == expected


def test_fy2025_overlap_matches_between_historical_and_ten_year_files(
    hist_csv: dict[str, dict[int, float]],
    proj_csv: dict[str, dict[int, float]],
) -> None:
    hist_2025 = bba._build_year_record(hist_csv, 2025, projected=False)
    proj_2025 = bba._build_year_record(proj_csv, 2025, projected=True)

    assert hist_2025["gdp"] == pytest.approx(proj_2025["gdp"], abs=0.1)
    assert hist_2025["offsetting_receipts"] == pytest.approx(proj_2025["offsetting_receipts"], abs=1e-3)
    assert hist_2025["net_interest"] == pytest.approx(proj_2025["net_interest"], abs=1e-3)
    assert hist_2025["outlays_total"] == pytest.approx(proj_2025["outlays_total"], abs=1e-3)
    assert hist_2025["deficit"] == pytest.approx(proj_2025["deficit"], abs=1e-3)
    assert hist_2025["debt_held_by_public_end"] == pytest.approx(proj_2025["debt_held_by_public_end"], abs=1e-3)

    for section in ("revenue", "mandatory", "discretionary"):
        assert set(hist_2025[section]) == set(proj_2025[section]), section
        for key in hist_2025[section]:
            assert hist_2025[section][key] == pytest.approx(proj_2025[section][key], abs=1e-3), (
                f"FY2025 {section}.{key}: history {hist_2025[section][key]} vs ten-year {proj_2025[section][key]}"
            )


def test_ten_year_debt_waterfall_identity_and_fy2035_gdp_share(
    payload: dict[str, Any],
    proj_csv: dict[str, dict[int, float]],
) -> None:
    start_year = int(payload["first_projected_year"])
    end_year = start_year + 9
    assert (start_year, end_year) == (2026, 2035)

    by_year: dict[int, dict[str, Any]] = {int(row["year"]): row for row in payload["years"]}
    start_debt = float(by_year[start_year - 1]["debt_held_by_public_end"])
    end_row = by_year[end_year]
    window_rows = [by_year[year] for year in range(start_year, end_year + 1)]

    debt_change = float(end_row["debt_held_by_public_end"]) - start_debt
    cum_deficits = sum(float(row["deficit"]) for row in window_rows)
    cum_other = sum(float(row["other_means_of_financing"]) for row in window_rows)
    assert abs(debt_change - (cum_deficits + cum_other)) <= 1.0, (
        f"FY{start_year}-FY{end_year} debt change {debt_change:.3f} vs "
        f"deficits + other financing {cum_deficits + cum_other:.3f}"
    )

    computed_end_share = (float(end_row["debt_held_by_public_end"]) / float(end_row["gdp"])) * 100.0
    printed_end_share = proj_csv["proj_debt_held_by_public_gdp_share"][end_year]
    assert abs(computed_end_share - printed_end_share) <= 0.1, (
        f"FY{end_year} debt/GDP {computed_end_share:.3f}% vs CBO printed {printed_end_share:.3f}%"
    )


def test_fy2026_actuals_record_values_sums_and_cbo_review(payload: dict[str, Any]) -> None:
    actuals = payload["actuals"]
    assert isinstance(actuals, list)
    assert [row["year"] for row in actuals] == [2026]

    fy26 = actuals[0]
    assert fy26["label"] == "Actual (Treasury, September 2026 MTS)"
    assert fy26["source"] == {
        "publisher": "U.S. Treasury, Monthly Treasury Statement",
        "record_date": "2026-09-30",
        "files": [
            "sources/actuals/mts_table_1_2026-09-30.json",
            "sources/actuals/mts_table_4_2026-09-30.json",
            "sources/actuals/mts_table_9_2026-09-30.json",
        ],
    }

    rev = fy26["revenue"]
    assert rev["total"] == pytest.approx(5403.327, abs=1e-3)
    assert rev["customs"] == pytest.approx(173.219, abs=1e-3)
    assert fy26["customs_gross"] == pytest.approx(317.804, abs=1e-3)
    assert fy26["customs_refunds"] == pytest.approx(144.586, abs=1e-3)
    assert fy26["customs_refunds_prior_year"] == pytest.approx(7.5, abs=0.1)
    assert abs((fy26["customs_gross"] - fy26["customs_refunds"]) - rev["customs"]) <= 0.01

    rev_sum = (
        rev["individual_income"]
        + rev["payroll"]
        + rev["corporate_income"]
        + rev["customs"]
        + rev["other"]
    )
    assert abs(rev_sum - rev["total"]) <= 0.01

    outlays = fy26["outlays"]
    assert outlays["total"] == pytest.approx(7395.800, abs=1e-3)
    assert fy26["deficit"] == pytest.approx(1992.473, abs=1e-3)
    assert abs((outlays["total"] - rev["total"]) - fy26["deficit"]) <= 1e-3
    assert outlays["social_security_function"] > 0.0
    assert outlays["net_interest_function"] > 0.0

    review = fy26["cbo_review"]
    assert review["title"] == "Monthly Budget Review: Summary for Fiscal Year 2026"
    assert review["date"] == "November 9, 2026"
    assert review["url"] == "https://www.cbo.gov/publication/61986"
    assert review["revenue_reason"] == (
        "smaller-than-expected customs duties, "
        "which were partially offset by larger receipts from individual income taxes"
    )
    review_text = (DATA_DIR / "sources" / "actuals" / "cbo_61986_summary_page_text.txt").read_text(
        encoding="utf-8"
    )
    assert review["title"] in review_text
    assert review["date"] in review_text
    assert review["revenue_reason"] in review_text


def test_fy2025_mts_actuals_cross_check_against_cbo_history(
    hist_csv: dict[str, dict[int, float]],
) -> None:
    mts_2025 = bba.parse_mts_actual(2025)
    cbo_2025 = bba._build_year_record(hist_csv, 2025, projected=False)

    assert mts_2025["year"] == 2025
    assert mts_2025["source"]["record_date"] == "2025-09-30"

    mts_rev = mts_2025["revenue"]
    cbo_rev = cbo_2025["revenue"]
    assert abs(mts_rev["total"] - cbo_rev["total"]) <= 0.5
    assert abs(mts_rev["individual_income"] - cbo_rev["individual_income"]) <= 0.5
    assert abs(mts_rev["corporate_income"] - cbo_rev["corporate_income"]) <= 0.5
    assert abs(mts_rev["customs"] - cbo_rev["customs"]) <= 0.5
    assert abs(mts_2025["outlays"]["net_interest_function"] - cbo_2025["net_interest"]) <= 1.0

    rev_sum = (
        mts_rev["individual_income"]
        + mts_rev["payroll"]
        + mts_rev["corporate_income"]
        + mts_rev["customs"]
        + mts_rev["other"]
    )
    assert abs(rev_sum - mts_rev["total"]) <= 0.01


def test_trust_funds_identities_record_dates_and_fund_names(payload: dict[str, Any]) -> None:
    tf = payload["trust_funds"]
    assert tf["source"]["publisher"] == "U.S. Treasury, Monthly Treasury Statement, Table 8"
    assert tf["first_year"] == 2015
    assert tf["last_year"] == 2026
    assert len(tf["source"]["files"]) == 12

    years = tf["years"]
    assert [row["year"] for row in years] == list(range(2015, 2027))

    for row in years:
        year = row["year"]
        raw = json.loads(
            (DATA_DIR / "sources" / "trust_funds" / f"mts_table_8_{year}-09-30.json").read_bytes()
        )
        assert all(item["record_date"] == f"{year}-09-30" for item in raw["data"])
        desc_by_code = {str(item["line_code_nbr"]): item["classification_desc"] for item in raw["data"]}

        expected_names = [desc_by_code[code] for code in ("90", "50", "80", "100", "110")]
        assert [fund["name"] for fund in row["funds"]] == expected_names

        for fund in row["funds"]:
            assert abs((fund["receipts"] - fund["outlays"]) - fund["surplus"]) <= 0.01, (
                f"FY{year} {fund['name']} surplus"
            )
            assert fund["end_balance"] is None or isinstance(fund["end_balance"], float)

        all_trust = row["all_trust"]
        interfund = row["interfund"]
        trust_net = row["trust_net"]
        federal_net = row["federal_net"]
        unified = row["unified"]

        # 190 - 200 = 220 (receipts and outlays).
        assert abs((all_trust["receipts"] - interfund) - trust_net["receipts"]) <= 0.01, f"FY{year} 190-200 rcpt"
        assert abs((all_trust["outlays"] - interfund) - trust_net["outlays"]) <= 0.01, f"FY{year} 190-200 outly"

        # 220 + 260 = 280 (receipts, outlays, and surplus).
        assert abs((trust_net["receipts"] + federal_net["receipts"]) - unified["receipts"]) <= 0.01, (
            f"FY{year} 220+260 rcpt"
        )
        assert abs((trust_net["outlays"] + federal_net["outlays"]) - unified["outlays"]) <= 0.01, (
            f"FY{year} 220+260 outly"
        )
        assert abs((trust_net["surplus"] + federal_net["surplus"]) - unified["surplus"]) <= 0.01, (
            f"FY{year} 220+260 surplus"
        )

        for label, block in (
            ("all_trust", all_trust),
            ("trust_net", trust_net),
            ("federal_net", federal_net),
            ("unified", unified),
        ):
            assert abs((block["receipts"] - block["outlays"]) - block["surplus"]) <= 0.01, (
                f"FY{year} {label} surplus"
            )


def test_trust_funds_fy2026_exact_values(payload: dict[str, Any]) -> None:
    by_year = {row["year"]: row for row in payload["trust_funds"]["years"]}
    fy26 = by_year[2026]

    assert fy26["unified"]["receipts"] == pytest.approx(5403.327, abs=1e-3)
    assert fy26["unified"]["outlays"] == pytest.approx(7395.800, abs=1e-3)
    assert fy26["unified"]["surplus"] == pytest.approx(-1992.473, abs=1e-3)
    assert fy26["trust_net"]["surplus"] == pytest.approx(113.070, abs=1e-3)
    assert fy26["federal_net"]["surplus"] == pytest.approx(-2105.543, abs=1e-3)
    assert fy26["interfund"] == pytest.approx(1597.735, abs=1e-3)

    oasi = next(
        fund for fund in fy26["funds"] if fund["name"] == "Federal Old-Age and Survivors Insurance"
    )
    assert oasi["surplus"] == pytest.approx(-220.571, abs=1e-3)

    actual_2026 = next(row for row in payload["actuals"] if row["year"] == 2026)
    assert fy26["unified"]["receipts"] == pytest.approx(actual_2026["revenue"]["total"], abs=0.01)
    assert fy26["unified"]["outlays"] == pytest.approx(actual_2026["outlays"]["total"], abs=0.01)


def test_trust_funds_fy2015_to_fy2025_match_cbo_history_within_5b(
    payload: dict[str, Any],
    hist_csv: dict[str, dict[int, float]],
) -> None:
    by_year = {row["year"]: row for row in payload["trust_funds"]["years"]}
    for year in range(2015, 2026):
        unified = by_year[year]["unified"]
        cbo_rev = hist_csv["rev_total"][year]
        cbo_outlays = hist_csv["outlays_total"][year]
        assert abs(unified["receipts"] - cbo_rev) <= 5.0, (
            f"FY{year} MTS unified receipts {unified['receipts']} vs CBO {cbo_rev}"
        )
        assert abs(unified["outlays"] - cbo_outlays) <= 5.0, (
            f"FY{year} MTS unified outlays {unified['outlays']} vs CBO {cbo_outlays}"
        )


def test_tax_expenditures_table1_header_and_parsing() -> None:
    header_years, by_function = bba.parse_tax_expenditures_table1(
        DATA_DIR / bba.TAX_EXPENDITURES_REL,
        year=2026,
    )
    assert 2026 in header_years
    assert 2025 in header_years
    assert all(not name.lower().startswith("addendum") for name in by_function)

    income_security = {item["line"]: item for item in by_function["Income security"]}
    assert income_security[141]["name"] == "Child credit"
    assert income_security[141]["footnotes"] == ["1/"]
    assert income_security[141]["group"] is None
    assert income_security[141]["value"] == pytest.approx(37.25, abs=1e-3)

    assert income_security[149]["name"] == "Defined contribution employer plans"
    assert income_security[149]["footnotes"] == []
    assert income_security[149]["group"] == "Net exclusion of pension contributions and earnings"
    assert income_security[149]["value"] == pytest.approx(156.48, abs=1e-3)

    # Two sub-headings cover only the first lines after them. The earned income credit is not
    # an employee benefit.
    assert income_security[156]["group"] == "Exclusion of other employee benefits"
    assert income_security[164]["name"] == "Earned income tax credit"
    assert [income_security[line]["group"] for line in range(157, 166)] == [None] * 9
    retirement = {item["line"]: item["group"] for item in by_function["Social Security"]}
    assert retirement == {166: "Exclusion of social security benefits", 167: None}

    health = {item["line"]: item for item in by_function["Health"]}
    assert health[130]["footnotes"] == ["6/"]
    assert "6/" not in health[130]["name"]
    assert health[135]["footnotes"] == ["1/"]
    assert "1/" not in health[135]["name"]


def test_tax_expenditures_payload_sums_provisions_and_mts_outlays(
    payload: dict[str, Any],
) -> None:
    te = payload["tax_expenditures"]
    assert te["source"] == {
        "publisher": "U.S. Treasury, Office of Tax Analysis",
        "title": "Tax Expenditures FY2027",
        "table": "Table 1",
        "year": 2026,
        "file": "sources/tax_expenditures/Tax-Expenditures-FY2027.xlsx",
    }
    assert te["outlays_source"] == {
        "publisher": "U.S. Treasury, Monthly Treasury Statement, Table 9",
        "year": 2026,
        "record_date": "2026-09-30",
        "file": "sources/actuals/mts_table_9_2026-09-30.json",
    }

    expected_order = [
        "Health",
        "Income security",
        "Social Security",
        "Education, training, employment, and social services",
        "Commerce and housing",
        "Veterans benefits and services",
        "General purpose fiscal assistance",
    ]
    functions = te["functions"]
    assert [fn["name"] for fn in functions] == expected_order

    by_name = {fn["name"]: fn for fn in functions}
    for fn in functions:
        assert fn["provision_count"] == len(fn["provisions"])
        assert fn["provision_count"] > 0
        computed_sum = sum(float(item["value"]) for item in fn["provisions"])
        assert fn["te_sum"] == pytest.approx(computed_sum, abs=1e-3), fn["name"]

    health = by_name["Health"]
    assert health["te_sum"] == pytest.approx(359.72, abs=1e-3)
    assert health["outlays_note"] is not None
    assert "Health" in health["outlays_note"] and "Medicare" in health["outlays_note"]

    income_security_provs = {item["line"]: item for item in by_name["Income security"]["provisions"]}
    assert income_security_provs[141]["value"] == pytest.approx(37.25, abs=1e-3)
    assert income_security_provs[149]["value"] == pytest.approx(156.48, abs=1e-3)

    # Independently check MTS Table 9 outlay lookups by line_code_nbr.
    raw_t9 = json.loads(
        (DATA_DIR / "sources" / "actuals" / "mts_table_9_2026-09-30.json").read_bytes()
    )
    t9_billions = {
        str(row["line_code_nbr"]): float(row["current_fytd_rcpt_outly_amt"]) / 1e9
        for row in raw_t9["data"]
        if row.get("current_fytd_rcpt_outly_amt") not in (None, "null")
    }
    assert by_name["Health"]["outlays"] == pytest.approx(
        t9_billions["240"] + t9_billions["250"], abs=1e-3
    )
    assert by_name["Income security"]["outlays"] == pytest.approx(t9_billions["260"], abs=1e-3)
    assert by_name["Social Security"]["outlays"] == pytest.approx(t9_billions["270"], abs=1e-3)
    assert by_name["Education, training, employment, and social services"][
        "outlays"
    ] == pytest.approx(t9_billions["230"], abs=1e-3)
    assert by_name["Commerce and housing"]["outlays"] == pytest.approx(
        t9_billions["200"], abs=1e-3
    )
    assert by_name["Commerce and housing"]["outlays"] < 0.0
    assert by_name["Veterans benefits and services"]["outlays"] == pytest.approx(
        t9_billions["280"], abs=1e-3
    )
    assert by_name["General purpose fiscal assistance"]["outlays"] is None
    assert by_name["General purpose fiscal assistance"]["outlays_note"] is not None


def _read_fred_dates(rel_path: str, series_id: str) -> set[str]:
    text = (DATA_DIR / rel_path).read_bytes().decode("utf-8-sig")
    dates: set[str] = set()
    for row in csv.DictReader(io.StringIO(text)):
        obs_date = (row.get("observation_date") or "").strip()
        val = (row.get(series_id) or "").strip()
        if obs_date and val and val != ".":
            dates.add(obs_date)
    return dates


def test_debt_holders_latest_quarter_identities_and_history(payload: dict[str, Any]) -> None:
    debt = payload["debt"]
    holders = debt["holders"]

    common_dates = sorted(
        set.intersection(
            _read_fred_dates("sources/debt/fred_GFDEBTN.csv", "GFDEBTN"),
            _read_fred_dates("sources/debt/fred_FYGFDPUN.csv", "FYGFDPUN"),
            _read_fred_dates("sources/debt/fred_FDHBFRBN.csv", "FDHBFRBN"),
            _read_fred_dates("sources/debt/fred_FDHBFIN.csv", "FDHBFIN"),
        )
    )
    assert holders["observation_date"] == common_dates[-1] == "2026-01-01"
    assert holders["quarter"] == "2026 Q1"

    assert holders["gross"] == pytest.approx(39065.421, abs=1e-3)
    assert holders["held_by_public"] == pytest.approx(31454.811, abs=1e-3)
    assert holders["intragovernmental"] == pytest.approx(7610.610, abs=1e-3)
    assert holders["federal_reserve"] == pytest.approx(4693.551, abs=1e-3)
    assert holders["foreign"] == pytest.approx(9355.0, abs=1e-3)
    assert holders["other_domestic_residual"] == pytest.approx(17406.260, abs=1e-3)

    history = holders["history"]
    assert isinstance(history, list)
    assert [row["quarter"] for row in history] == ["2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1"]
    assert [row["observation_date"] for row in history] == common_dates[-4:]

    top_without_history = {k: v for k, v in holders.items() if k != "history"}
    assert history[-1] == top_without_history

    for row in history:
        assert row["intragovernmental"] > 0.0
        assert row["other_domestic_residual"] > 0.0
        assert abs((row["held_by_public"] + row["intragovernmental"]) - row["gross"]) <= 0.01
        public_sum = row["federal_reserve"] + row["foreign"] + row["other_domestic_residual"]
        assert abs(public_sum - row["held_by_public"]) <= 0.01


def test_debt_maturity_mspd_rates_and_sources(payload: dict[str, Any]) -> None:
    debt = payload["debt"]
    maturity = debt["maturity"]
    assert maturity["record_date"] == "2026-09-30"

    mkt = maturity["marketable_held_by_public"]
    assert mkt["bills"] == pytest.approx(7117.937, abs=1e-3)
    assert mkt["notes"] == pytest.approx(16277.939, abs=1e-3)
    assert mkt["bonds"] == pytest.approx(5538.540, abs=1e-3)
    assert mkt["tips"] == pytest.approx(2172.034, abs=1e-3)
    assert mkt["frns"] == pytest.approx(707.947, abs=1e-3)
    assert mkt["total"] == pytest.approx(31814.397, abs=1e-3)

    mkt_sum = mkt["bills"] + mkt["notes"] + mkt["bonds"] + mkt["tips"] + mkt["frns"]
    assert abs(mkt_sum - mkt["total"]) <= 0.01

    assert maturity["nonmarketable_held_by_public"] == pytest.approx(610.616, abs=1e-3)

    tot = maturity["total_public_debt"]
    assert abs(mkt["total"] + maturity["nonmarketable_held_by_public"] - tot["held_by_public"]) <= 0.01
    assert tot["total"] == pytest.approx(40171.825, abs=1e-3)
    assert tot["held_by_public"] == pytest.approx(32425.013, abs=1e-3)
    assert tot["intragovernmental"] == pytest.approx(7746.813, abs=1e-3)
    assert abs((tot["held_by_public"] + tot["intragovernmental"]) - tot["total"]) <= 0.01

    rates = debt["rates"]
    assert rates["record_date"] == "2026-09-30"
    assert rates["bills"] == pytest.approx(3.870, abs=1e-3)
    assert rates["notes"] == pytest.approx(3.383, abs=1e-3)
    assert rates["bonds"] == pytest.approx(3.466, abs=1e-3)
    assert rates["tips"] == pytest.approx(1.149, abs=1e-3)
    assert rates["frns"] == pytest.approx(4.141, abs=1e-3)
    assert rates["total_marketable"] == pytest.approx(3.518, abs=1e-3)
    assert rates["total_interest_bearing"] == pytest.approx(3.531, abs=1e-3)

    sources = debt["sources"]
    source_files = [row["file"] for row in sources]
    assert source_files == [
        "sources/debt/fred_GFDEBTN.csv",
        "sources/debt/fred_FYGFDPUN.csv",
        "sources/debt/fred_FDHBFRBN.csv",
        "sources/debt/fred_FDHBFIN.csv",
        "sources/debt/mspd_table_1_2026-09-30.json",
        "sources/debt/avg_interest_rates_2026-09-30.json",
        "sources/debt/fred_TREAST.csv",
        "sources/debt/tic_slt_table5.txt",
    ]
    for row in sources:
        assert row["sha256"] == bba.PINS[row["file"]]


def test_debt_holders_on_mspd_date_use_one_date_for_both_columns(payload: dict[str, Any]) -> None:
    debt = payload["debt"]
    on_date = debt["holders_on_date"]
    maturity = debt["maturity"]
    tot = maturity["total_public_debt"]

    # Column 1 and column 2 share the MSPD record date and MSPD totals.
    assert on_date["record_date"] == maturity["record_date"] == "2026-09-30"
    assert on_date["federal_reserve_date"] == "2026-09-30"
    assert on_date["foreign_month"] == "2026-09"
    assert on_date["gross"] == pytest.approx(tot["total"], abs=1e-3)
    assert on_date["held_by_public"] == pytest.approx(tot["held_by_public"], abs=1e-3)
    assert on_date["intragovernmental"] == pytest.approx(tot["intragovernmental"], abs=1e-3)

    # H.4.1 Wednesday level ($M -> $B) and the TIC September 2026 grand total.
    assert on_date["federal_reserve"] == pytest.approx(4564.161, abs=1e-3)
    assert on_date["foreign"] == pytest.approx(9241.2, abs=1e-3)
    assert on_date["other_domestic_residual"] == pytest.approx(18619.652, abs=1e-3)
    public_sum = (
        on_date["federal_reserve"] + on_date["foreign"] + on_date["other_domestic_residual"]
    )
    assert abs(public_sum - on_date["held_by_public"]) <= 0.01

    # Marketable debt (a subset) is not larger than debt held by the public on the same date.
    assert maturity["marketable_held_by_public"]["total"] < on_date["held_by_public"]

    # The caption says TIC agrees with FRED's quarterly foreign series to within a few billion.
    checks = on_date["foreign_cross_check"]
    assert [c["quarter"] for c in checks] == ["2025 Q3", "2025 Q4", "2026 Q1"]
    assert max(abs(c["tic"] - c["fred_fdhbfin"]) for c in checks) < 3.0


def test_quarterly_fed_series_runs_above_h41_face_value() -> None:
    """Guard the caption's claim that FDHBFRBN runs above the H.4.1 face value (TREAST)."""
    fdhbfrbn = bba._load_fred_csv(bba.DATA_DIR / "sources/debt/fred_FDHBFRBN.csv", "FDHBFRBN")
    treast = bba._load_fred_csv(bba.DATA_DIR / "sources/debt/fred_TREAST.csv", "TREAST")
    checked = 0
    for obs_date in sorted(fdhbfrbn)[-4:]:
        start = date.fromisoformat(obs_date)
        quarter_end = date(start.year + (start.month == 10), (start.month + 2) % 12 + 1, 1)
        quarter_end = date.fromordinal(quarter_end.toordinal() - 1)
        wednesdays = [d for d in treast if date.fromisoformat(d) <= quarter_end]
        last_wed = max(wednesdays)
        assert (quarter_end - date.fromisoformat(last_wed)).days < 7
        assert fdhbfrbn[obs_date] > treast[last_wed] / 1000.0
        checked += 1
    assert checked == 4
