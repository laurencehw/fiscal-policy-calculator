"""Verification tests for the static budget-anatomy dataset (PR 1).

Reads the vendored CBO CSVs independently to check every accounting identity,
GDP-share reproduction, FY2025 splice equivalence, and SHA-256 pin.
"""

from __future__ import annotations

import csv
import hashlib
import io
import shutil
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
