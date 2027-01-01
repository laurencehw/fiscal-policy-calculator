#!/usr/bin/env python3
"""Build the static budget-anatomy dataset from pinned CBO and Treasury sources.

WHAT IT READS
-------------
Three verbatim CSVs vendored under
``fiscal_model/data_files/budget_anatomy/sources/`` from
``https://github.com/US-CBO/cbo-data`` (public domain), plus Treasury Monthly
Treasury Statement (MTS) JSON tables and CBO's FY2026 Monthly Budget Review
summary text under ``sources/actuals/``, all pinned by SHA-256 digest in
:data:`PINS` and ``PROVENANCE.csv``:

* ``sources/historical_budget_annual_fy_2026-02.csv``: FY1962-FY2025 actuals.
* ``sources/ten_year_budget_annual_fy_2026-02.csv``: CBO February 2026 baseline
  projections (used for FY2026-FY2036; FY2025 actuals overlap for verification).
* ``sources/historical_economic_annual_fy_2026-02.csv``: vendored fiscal-year
  GDP history, verified here and used in cross-check tests.
* ``sources/actuals/mts_table_{1,4,9}_YYYY-09-30.json``: Treasury Fiscal Data
  API responses for September MTS tables (FY2026 used for actuals; FY2025 used
  in cross-check tests).
* ``sources/actuals/cbo_61986_summary_page_text.txt``: CBO FY2026 Monthly
  Budget Review summary page text.
* ``sources/trust_funds/mts_table_8_YYYY-09-30.json``: Treasury Fiscal Data API
  responses for September MTS Table 8 (trust funds vs federal funds, FY2015-FY2026).
* ``sources/tax_expenditures/Tax-Expenditures-FY2027.xlsx``: U.S. Treasury Office
  of Tax Analysis, Tax Expenditures FY2027 (Table 1 - Totals, by budget function).
* ``sources/debt/fred_{GFDEBTN,FYGFDPUN,FDHBFRBN,FDHBFIN,FDHBPIN}.csv``:
  Federal Reserve Bank of St. Louis (FRED) quarterly federal debt and holder
  series (``FDHBPIN`` is verified in :data:`PINS` but not used in the split).
* ``sources/debt/mspd_table_1_2026-09-30.json`` and
  ``sources/debt/avg_interest_rates_2026-09-30.json``: U.S. Treasury Fiscal Data
  API responses for MSPD Table 1 and Average Interest Rates on U.S. Treasury
  Securities.
* ``sources/debt/fred_TREAST.csv``: FRED weekly (Wednesday) Federal Reserve
  holdings of U.S. Treasury securities held outright (H.4.1, face value, $M).
* ``sources/debt/tic_slt_table5.txt``: Treasury International Capital Table 5,
  Major Foreign Holders of Treasury Securities (end of month, $B).

WHAT A PIN IS A PIN OF
----------------------
Every SHA-256 in :data:`PINS` is the digest of the raw bytes vendored on disk
(LF line endings; ``sources/.gitattributes`` marks the copies ``-text``).
:func:`verify_sources` reads each file in binary and hashes it before decoding,
and :func:`build_payload` calls :func:`verify_sources` first so a mismatch
never produces output. No network is used.

USAGE
-----
    python scripts/build_budget_anatomy.py          # verify pins and print summary
    python scripts/build_budget_anatomy.py --check  # verify pins only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import openpyxl

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "fiscal_model" / "data_files" / "budget_anatomy"

SCHEMA_VERSION = 1
PUBLISHER = "Congressional Budget Office"
VINTAGE_LABEL = "CBO, February 2026"
GDP_NOTE = (
    "Nominal fiscal-year GDP is implied by CBO's own outlays and "
    "outlays-as-a-share-of-GDP series so every printed GDP share is reproduced."
)

#: Relative path under ``DATA_DIR`` -> SHA-256 of the vendored bytes (CBO CSVs
#: from ``US-CBO/cbo-data`` at commit ``c22d416f24055a05cbdf0b49dde4b99f66be66e2``
#: plus Treasury MTS JSONs and CBO's FY2026 Monthly Budget Review summary text).
PINS: dict[str, str] = {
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

HISTORICAL_BUDGET_REL = "sources/historical_budget_annual_fy_2026-02.csv"
TEN_YEAR_BUDGET_REL = "sources/ten_year_budget_annual_fy_2026-02.csv"
HISTORICAL_ECONOMIC_REL = "sources/historical_economic_annual_fy_2026-02.csv"
CBO_SOURCE_FILES: frozenset[str] = frozenset(
    {HISTORICAL_BUDGET_REL, TEN_YEAR_BUDGET_REL, HISTORICAL_ECONOMIC_REL}
)

MTS_PUBLISHER = "U.S. Treasury, Monthly Treasury Statement"
MTS_TABLE_8_PUBLISHER = "U.S. Treasury, Monthly Treasury Statement, Table 8"
MTS_TABLE_9_PUBLISHER = "U.S. Treasury, Monthly Treasury Statement, Table 9"
TAX_EXPENDITURES_REL = "sources/tax_expenditures/Tax-Expenditures-FY2027.xlsx"

#: Two sub-headings of the Treasury's table that do not run to the end of their function:
#: the heading, and the last line under it. The lines after it stand on their own.
TAX_EXPENDITURE_GROUP_ENDS = {
    "Exclusion of other employee benefits": "Premiums on accident and disability insurance",
    "Exclusion of social security benefits": (
        "Social Security benefits for retired and disabled workers and spouses, "
        "dependents and survivors"
    ),
}
TAX_EXPENDITURES_SHEET = "Table 1 - Totals"
TAX_EXPENDITURES_PUBLISHER = "U.S. Treasury, Office of Tax Analysis"
TAX_EXPENDITURES_TITLE = "Tax Expenditures FY2027"
TAX_EXPENDITURES_TABLE = "Table 1"
TAX_EXPENDITURES_YEAR = 2026
DEBT_FRED_SERIES: dict[str, str] = {
    "GFDEBTN": "sources/debt/fred_GFDEBTN.csv",
    "FYGFDPUN": "sources/debt/fred_FYGFDPUN.csv",
    "FDHBFRBN": "sources/debt/fred_FDHBFRBN.csv",
    "FDHBFIN": "sources/debt/fred_FDHBFIN.csv",
}
DEBT_MSPD_REL = "sources/debt/mspd_table_1_2026-09-30.json"
DEBT_RATES_REL = "sources/debt/avg_interest_rates_2026-09-30.json"
DEBT_FED_WEEKLY_REL = "sources/debt/fred_TREAST.csv"
DEBT_TIC_REL = "sources/debt/tic_slt_table5.txt"
DEBT_USED_SOURCE_FILES: tuple[str, ...] = (
    *DEBT_FRED_SERIES.values(),
    DEBT_MSPD_REL,
    DEBT_RATES_REL,
    DEBT_FED_WEEKLY_REL,
    DEBT_TIC_REL,
)
DEBT_HOLDER_HISTORY_QUARTERS = 4
MSPD_MARKETABLE_CLASSES: tuple[tuple[str, str], ...] = (
    ("bills", "Bills"),
    ("notes", "Notes"),
    ("bonds", "Bonds"),
    ("tips", "Treasury Inflation-Protected Securities"),
    ("frns", "Floating Rate Notes"),
)
AVG_RATE_CLASSES: tuple[tuple[str, str, str], ...] = (
    ("bills", "Marketable", "Treasury Bills"),
    ("notes", "Marketable", "Treasury Notes"),
    ("bonds", "Marketable", "Treasury Bonds"),
    ("tips", "Marketable", "Treasury Inflation-Protected Securities (TIPS)"),
    ("frns", "Marketable", "Treasury Floating Rate Notes (FRN)"),
    ("total_marketable", "Marketable", "Total Marketable"),
    ("total_interest_bearing", "Interest-bearing Debt", "Total Interest-bearing Debt"),
)
_FOOTNOTE_TAIL_RE = re.compile(r"(?:\s+\d+/)+$")
_FOOTNOTE_TOKEN_RE = re.compile(r"\d+/")
_YEAR_CELL_RE = re.compile(r"^\d{4}$")
_MTS_TABLE_4_RE = re.compile(r"^sources/actuals/mts_table_4_(\d{4})-09-30\.json$")
_MTS_TABLE_8_RE = re.compile(r"^sources/trust_funds/mts_table_8_(\d{4})-09-30\.json$")
# Major trust funds in display order: OASI (90), DI (50), HI (80), SMI (100), Highways (110).
TRUST_FUND_LINE_CODES: tuple[str, ...] = ("90", "50", "80", "100", "110")
_MONTH_NAMES: tuple[str, ...] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
CBO_REVIEW_FILES: dict[int, str] = {
    2026: "sources/actuals/cbo_61986_summary_page_text.txt",
}
CBO_REVENUE_REASON_CLAUSE = (
    "smaller-than-expected customs duties, "
    "which were partially offset by larger receipts from individual income taxes"
)


@dataclass(frozen=True)
class Term:
    """One signed CBO variable contributing to a schema field."""

    sign: int
    variable: str
    missing_before: int | None = None


@dataclass(frozen=True)
class FieldSpec:
    """Mapping from CBO historical and ten-year variables to one output field."""

    section: str | None
    key: str
    history: tuple[Term, ...] | None
    projection: tuple[Term, ...] | None


@dataclass(frozen=True)
class TaxExpenditureFunctionSpec:
    """One budget function included in the tax-expenditures comparison."""

    name: str
    mts_line_codes: tuple[str, ...]
    outlays_note: str | None = None


TAX_EXPENDITURE_FUNCTIONS: tuple[TaxExpenditureFunctionSpec, ...] = (
    TaxExpenditureFunctionSpec(
        "Health",
        ("240", "250"),
        "Combines the Health and Medicare budget functions in Treasury MTS Table 9.",
    ),
    TaxExpenditureFunctionSpec("Income security", ("260",)),
    TaxExpenditureFunctionSpec("Social Security", ("270",)),
    TaxExpenditureFunctionSpec(
        "Education, training, employment, and social services",
        ("230",),
    ),
    TaxExpenditureFunctionSpec(
        "Commerce and housing",
        ("200",),
        "Matches the Commerce and Housing Credit function in Treasury MTS Table 9.",
    ),
    TaxExpenditureFunctionSpec("Veterans benefits and services", ("280",)),
    TaxExpenditureFunctionSpec(
        "General purpose fiscal assistance",
        (),
        "No matching outlay function in Treasury MTS Table 9.",
    ),
)


# ------------------------------------------------------------------ mapping
#
# SPLICE DECISION (FY2025 -> FY2026)
# ----------------------------------
# Historical years (FY1962-FY2025) come from CBO's historical budget file, and
# projection years (FY2026-FY2036) come from CBO's February 2026 ten-year
# baseline file, using the unadjusted series (without ``_timing_adj``) so the
# budget identities and debt accumulation hold exactly.
#
# In the historical file, health programs other than Medicare and Medicaid
# (such as CHIP and marketplace subsidies) sit inside ``mand_other``, with no
# separate historical series. In FY2025, which both files report:
#   historical mand_other (255.417)
#     = proj_mand_other_subtotal (91.867)
#     + [proj_mand_health_care (2011.656) - proj_mand_medicare (1179.972)
#        - proj_mand_medicaid (668.134)] (163.550).
#
# To keep every category on one definition across FY2025/FY2026, the schema
# keeps Medicaid alone under ``mandatory.medicaid`` and places other health
# programs inside ``mandatory.other`` in projection years too. We never use
# ``mand_major_health_care`` (a memo line net of Medicare premiums that does
# not sum to gross mandatory outlays).
#
# Before FY1967, Medicare did not exist and ``mand_medicare`` is absent from
# the historical CSV; those years (FY1962-FY1966) are treated as 0.0.

FIELD_MAP: tuple[FieldSpec, ...] = (
    # Revenue: individual income (rev_individual_income | proj_rev_individual_income)
    FieldSpec("revenue", "individual_income", (Term(+1, "rev_individual_income"),), (Term(+1, "proj_rev_individual_income"),)),
    # Revenue: payroll (rev_payroll | proj_rev_payroll)
    FieldSpec("revenue", "payroll", (Term(+1, "rev_payroll"),), (Term(+1, "proj_rev_payroll"),)),
    # Revenue: corporate income (rev_corporate_income | proj_rev_corporate_income)
    FieldSpec("revenue", "corporate_income", (Term(+1, "rev_corporate_income"),), (Term(+1, "proj_rev_corporate_income"),)),
    # Revenue: customs duties (rev_customs | proj_rev_customs)
    FieldSpec("revenue", "customs", (Term(+1, "rev_customs"),), (Term(+1, "proj_rev_customs"),)),
    # Revenue: other (rev_excise + rev_estate_gift + rev_miscellaneous | proj_rev_other)
    FieldSpec(
        "revenue",
        "other",
        (Term(+1, "rev_excise"), Term(+1, "rev_estate_gift"), Term(+1, "rev_miscellaneous")),
        (Term(+1, "proj_rev_other"),),
    ),
    # Revenue: total (rev_total | proj_rev_total)
    FieldSpec("revenue", "total", (Term(+1, "rev_total"),), (Term(+1, "proj_rev_total"),)),
    # Offsetting receipts, positive in schema (-mand_offsetting_receipts | -proj_mand_offsetting_receipts)
    FieldSpec(None, "offsetting_receipts", (Term(-1, "mand_offsetting_receipts"),), (Term(-1, "proj_mand_offsetting_receipts"),)),
    # Mandatory gross: Social Security (mand_social_security | proj_mand_social_security)
    FieldSpec("mandatory", "social_security", (Term(+1, "mand_social_security"),), (Term(+1, "proj_mand_social_security"),)),
    # Mandatory gross: Medicare (mand_medicare, 0 before FY1967 | proj_mand_medicare)
    FieldSpec("mandatory", "medicare", (Term(+1, "mand_medicare", missing_before=1967),), (Term(+1, "proj_mand_medicare"),)),
    # Mandatory gross: Medicaid (mand_medicaid | proj_mand_medicaid)
    FieldSpec("mandatory", "medicaid", (Term(+1, "mand_medicaid"),), (Term(+1, "proj_mand_medicaid"),)),
    # Mandatory gross: income security (mand_income_security | proj_mand_income_security)
    FieldSpec("mandatory", "income_security", (Term(+1, "mand_income_security"),), (Term(+1, "proj_mand_income_security"),)),
    # Mandatory gross: veterans and federal retirement (mand_veterans + mand_federal_retirement | proj_mand_veterans + proj_mand_retirement)
    FieldSpec(
        "mandatory",
        "veterans_and_federal_retirement",
        (Term(+1, "mand_veterans"), Term(+1, "mand_federal_retirement")),
        (Term(+1, "proj_mand_veterans"), Term(+1, "proj_mand_retirement")),
    ),
    # Mandatory gross: other, incl. non-Medicare/Medicaid health (mand_other | proj_mand_other_subtotal + proj_mand_health_care - proj_mand_medicare - proj_mand_medicaid)
    FieldSpec(
        "mandatory",
        "other",
        (Term(+1, "mand_other"),),
        (
            Term(+1, "proj_mand_other_subtotal"),
            Term(+1, "proj_mand_health_care"),
            Term(-1, "proj_mand_medicare"),
            Term(-1, "proj_mand_medicaid"),
        ),
    ),
    # Mandatory gross: total before offsets (outlays_mandatory_programmatic | proj_mand_excl_offsets)
    FieldSpec("mandatory", "total_gross", (Term(+1, "outlays_mandatory_programmatic"),), (Term(+1, "proj_mand_excl_offsets"),)),
    # Discretionary: defense (disc_defense | proj_disc_defense)
    FieldSpec("discretionary", "defense", (Term(+1, "disc_defense"),), (Term(+1, "proj_disc_defense"),)),
    # Discretionary: nondefense (disc_nondefense | proj_disc_nondefense)
    FieldSpec("discretionary", "nondefense", (Term(+1, "disc_nondefense"),), (Term(+1, "proj_disc_nondefense"),)),
    # Discretionary: total (disc_total | proj_outlays_discretionary)
    FieldSpec("discretionary", "total", (Term(+1, "disc_total"),), (Term(+1, "proj_outlays_discretionary"),)),
    # Net interest (outlays_net_interest | proj_outlays_net_interest)
    FieldSpec(None, "net_interest", (Term(+1, "outlays_net_interest"),), (Term(+1, "proj_outlays_net_interest"),)),
    # Total outlays, net of offsetting receipts (outlays_total | proj_outlays_total)
    FieldSpec(None, "outlays_total", (Term(+1, "outlays_total"),), (Term(+1, "proj_outlays_total"),)),
    # Deficit, positive = borrowing (-deficit_total | -proj_deficit_total)
    FieldSpec(None, "deficit", (Term(-1, "deficit_total"),), (Term(-1, "proj_deficit_total"),)),
    # Debt held by the public at fiscal year end (debt_held_by_public | proj_debt_held_by_public_end)
    FieldSpec(None, "debt_held_by_public_end", (Term(+1, "debt_held_by_public"),), (Term(+1, "proj_debt_held_by_public_end"),)),
    # Other means of financing (null in history | proj_debt_change_other_financing)
    FieldSpec(None, "other_means_of_financing", None, (Term(+1, "proj_debt_change_other_financing"),)),
)

#: Implied GDP formula per source: outlays_total / (outlays_total_gdp_share / 100).
GDP_SERIES = {
    "history": ("outlays_total", "outlays_total_gdp_share"),
    "projection": ("proj_outlays_total", "proj_outlays_total_gdp_share"),
}


# -------------------------------------------------------------- verification


def _diagnose(raw: bytes, recorded: str) -> str:
    """Identify common local line-ending or BOM mutations on a pin mismatch."""
    lf = raw.replace(b"\r\n", b"\n")
    candidates = (
        ("LF rewritten to CRLF (check sources/.gitattributes)", lf.replace(b"\n", b"\r\n")),
        ("CRLF rewritten to LF", lf),
        ("a UTF-8 BOM prepended", b"\xef\xbb\xbf" + raw),
        ("the final newline stripped", raw.rstrip(b"\r\n")),
    )
    for description, candidate in candidates:
        if hashlib.sha256(candidate).hexdigest() == recorded:
            return f" (recorded digest matches bytes with {description})"
    return ""


def _read_provenance(data_dir: Path = DATA_DIR) -> list[dict[str, str]]:
    path = data_dir / "PROVENANCE.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Missing provenance file: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def verify_sources(data_dir: Path = DATA_DIR) -> dict[str, str]:
    """Verify every vendored source file against :data:`PINS` and ``PROVENANCE.csv``.

    Reads each file in binary mode before hashing so platform newline
    conversions cannot mask a changed file. Raises ``ValueError`` or
    ``FileNotFoundError`` on any mismatch.
    """
    verified: dict[str, str] = {}
    for rel, expected in PINS.items():
        path = data_dir / rel
        if not path.is_file():
            raise FileNotFoundError(f"Missing vendored source: {path}")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != expected:
            raise ValueError(
                f"SHA-256 mismatch for {rel}: expected {expected}, got {digest}"
                f"{_diagnose(raw, expected)}"
            )
        verified[rel] = digest

    provenance_rows = _read_provenance(data_dir)
    prov_by_file = {row["file"]: row["sha256"] for row in provenance_rows}
    if prov_by_file != PINS:
        raise ValueError(
            f"PROVENANCE.csv digests do not match PINS: {prov_by_file!r} != {PINS!r}"
        )
    return verified


def _load_long_csv(path: Path) -> dict[str, dict[int, float]]:
    """Parse a long-format ``date,variable,value`` CBO CSV into ``{var: {year: val}}``."""
    raw = path.read_bytes()
    table: dict[str, dict[int, float]] = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        value_str = (row.get("value") or "").strip()
        if not value_str:
            continue
        date_str = (row.get("date") or "").strip()
        year = int(date_str[2:]) if date_str.upper().startswith("FY") else int(date_str)
        table.setdefault(row["variable"], {})[year] = float(value_str)
    return table


def _round3(value: float) -> float:
    return round(value, 3) + 0.0


def _round1(value: float) -> float:
    return round(value, 1) + 0.0


def _eval_terms(
    table: dict[str, dict[int, float]],
    terms: tuple[Term, ...] | None,
    year: int,
) -> float | None:
    if terms is None:
        return None
    total = 0.0
    for term in terms:
        series = table.get(term.variable)
        if series is not None and year in series:
            value = series[year]
        elif term.missing_before is not None and year < term.missing_before:
            value = 0.0
        else:
            raise KeyError(f"Missing CBO variable {term.variable!r} for FY{year}")
        total += term.sign * value
    return _round3(total)


def _implied_gdp(
    table: dict[str, dict[int, float]],
    mode: str,
    year: int,
) -> float:
    outlays_var, share_var = GDP_SERIES[mode]
    outlays = table[outlays_var][year]
    share = table[share_var][year]
    if share <= 0:
        raise ValueError(f"Non-positive GDP share for {share_var} in FY{year}: {share}")
    return _round1(outlays / (share / 100.0))


def _build_year_record(
    table: dict[str, dict[int, float]],
    year: int,
    *,
    projected: bool,
) -> dict[str, Any]:
    mode = "projection" if projected else "history"
    record: dict[str, Any] = {
        "year": year,
        "projected": projected,
        "gdp": _implied_gdp(table, mode, year),
        "revenue": {},
        "offsetting_receipts": 0.0,
        "mandatory": {},
        "discretionary": {},
        "net_interest": 0.0,
        "outlays_total": 0.0,
        "deficit": 0.0,
        "debt_held_by_public_end": 0.0,
        "other_means_of_financing": None,
    }
    for spec in FIELD_MAP:
        terms = spec.projection if projected else spec.history
        value = _eval_terms(table, terms, year)
        if spec.section is None:
            record[spec.key] = value
        else:
            record[spec.section][spec.key] = value
    return record


def _load_mts_by_line_code(path: Path, expected_record_date: str) -> dict[str, dict[str, Any]]:
    """Load an MTS Fiscal Data API JSON response and index rows by ``line_code_nbr``."""
    raw = json.loads(path.read_bytes().decode("utf-8"))
    rows = raw.get("data")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"MTS file {path} has no data rows")

    by_code: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"MTS file {path} contains non-object row: {row!r}")
        rec_date = row.get("record_date")
        if rec_date != expected_record_date:
            raise ValueError(
                f"MTS file {path} has record_date={rec_date!r}, expected {expected_record_date!r}"
            )
        code_raw = row.get("line_code_nbr")
        if code_raw is None:
            raise ValueError(f"MTS file {path} row missing line_code_nbr: {row!r}")
        code = str(code_raw).strip()
        if code in by_code:
            raise ValueError(f"Duplicate line_code_nbr={code!r} in MTS file {path}")
        by_code[code] = row
    return by_code


def _mts_billions(
    by_code: dict[str, dict[str, Any]],
    line_code: str,
    field: str,
    *,
    allow_null_as_zero: bool = False,
) -> float:
    """Read one MTS dollar amount by ``line_code_nbr`` and convert to $ billions."""
    if line_code not in by_code:
        raise KeyError(f"Missing required MTS line_code_nbr {line_code!r}")
    row = by_code[line_code]
    raw = row.get(field)
    if raw is None or (isinstance(raw, str) and raw.strip().lower() == "null"):
        if allow_null_as_zero:
            return 0.0
        raise ValueError(
            f"Unexpected null in MTS field {field!r} for line_code_nbr={line_code!r}"
        )
    return float(raw) / 1e9


def _mts_billions_or_none(
    by_code: dict[str, dict[str, Any]],
    line_code: str,
    field: str,
) -> float | None:
    """Read an optional MTS dollar amount by ``line_code_nbr`` in $ billions, or None if null."""
    if line_code not in by_code:
        raise KeyError(f"Missing required MTS line_code_nbr {line_code!r}")
    raw = by_code[line_code].get(field)
    if raw is None or (isinstance(raw, str) and raw.strip().lower() == "null"):
        return None
    return _round3(float(raw) / 1e9)


def _mts_description(by_code: dict[str, dict[str, Any]], line_code: str) -> str:
    """Read the official ``classification_desc`` label for one MTS line code."""
    if line_code not in by_code:
        raise KeyError(f"Missing required MTS line_code_nbr {line_code!r}")
    desc = str(by_code[line_code].get("classification_desc") or "").strip()
    if not desc:
        raise ValueError(f"Missing classification_desc for MTS line_code_nbr={line_code!r}")
    return desc


def _parse_cbo_review(path: Path) -> dict[str, str]:
    """Read title, date, URL, and verified revenue-gap clause from a vendored CBO summary text."""
    text = path.read_bytes().decode("utf-8")
    lines = text.splitlines()
    try:
        marker_idx = lines.index("---")
    except ValueError as err:
        raise ValueError(f"Missing '---' separator in CBO review text: {path}") from err

    header_lines = lines[:marker_idx]
    body_lines = lines[marker_idx + 1 :]

    url = ""
    for line in header_lines:
        if line.startswith("Source:"):
            url = line.split("Source:", 1)[1].strip()
            break
    if not url.startswith("https://"):
        raise ValueError(f"Missing or invalid Source URL in CBO review text: {path}")

    non_empty_body = [line.strip() for line in body_lines if line.strip()]
    if len(non_empty_body) < 2:
        raise ValueError(f"Missing title or date after '---' in CBO review text: {path}")
    title = non_empty_body[0]
    pub_date = non_empty_body[1]

    body_text = "\n".join(body_lines)
    if CBO_REVENUE_REASON_CLAUSE not in body_text:
        raise ValueError(
            f"Expected CBO revenue reason clause not found in {path}: "
            f"{CBO_REVENUE_REASON_CLAUSE!r}"
        )

    return {
        "title": title,
        "date": pub_date,
        "url": url,
        "revenue_reason": CBO_REVENUE_REASON_CLAUSE,
    }


def _mts_actual_label(record_date: str) -> str:
    parsed = date.fromisoformat(record_date)
    if parsed.month != 9 or parsed.day != 30:
        raise ValueError(f"Expected September 30 MTS record_date, got {record_date!r}")
    return f"Actual (Treasury, {_MONTH_NAMES[parsed.month - 1]} {parsed.year} MTS)"


def parse_mts_actual(
    year: int,
    data_dir: Path = DATA_DIR,
    *,
    cbo_review_rel: str | None = None,
) -> dict[str, Any]:
    """Parse vendored September MTS Tables 1, 4, and 9 for one fiscal year into an actuals record."""
    record_date = f"{year}-09-30"
    table1_rel = f"sources/actuals/mts_table_1_{record_date}.json"
    table4_rel = f"sources/actuals/mts_table_4_{record_date}.json"
    table9_rel = f"sources/actuals/mts_table_9_{record_date}.json"

    t1 = _load_mts_by_line_code(data_dir / table1_rel, record_date)
    t4 = _load_mts_by_line_code(data_dir / table4_rel, record_date)
    t9 = _load_mts_by_line_code(data_dir / table9_rel, record_date)

    # Table 4 receipts by source (fiscal-year-to-date net amounts, $ billions).
    indiv_net = _round3(_mts_billions(t4, "120", "current_fytd_net_rcpt_amt"))
    corp_net = _round3(_mts_billions(t4, "130", "current_fytd_net_rcpt_amt"))
    payroll_net = _round3(_mts_billions(t4, "286", "current_fytd_net_rcpt_amt"))
    excise_raw = _mts_billions(t4, "314", "current_fytd_net_rcpt_amt")
    estate_raw = _mts_billions(t4, "350", "current_fytd_net_rcpt_amt")
    misc_raw = _mts_billions(t4, "820", "current_fytd_net_rcpt_amt")
    other_net = _round3(excise_raw + estate_raw + misc_raw)

    customs_gross = _round3(_mts_billions(t4, "405", "current_fytd_gross_rcpt_amt"))
    customs_refunds = _round3(
        _mts_billions(t4, "405", "current_fytd_refund_amt", allow_null_as_zero=True)
    )
    customs_net = _round3(_mts_billions(t4, "405", "current_fytd_net_rcpt_amt"))
    customs_refunds_prior = _round3(
        _mts_billions(t4, "405", "prior_fytd_refund_amt", allow_null_as_zero=True)
    )
    rev_total = _round3(_mts_billions(t4, "830", "current_fytd_net_rcpt_amt"))

    rev_sum = indiv_net + payroll_net + corp_net + customs_net + other_net
    if abs(rev_sum - rev_total) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 4 revenue components sum to {rev_sum:.3f}, "
            f"expected line 830 total {rev_total:.3f}"
        )

    # Table 9 totals and comparable budget functions (fiscal-year-to-date, $ billions).
    t9_rev_total = _round3(_mts_billions(t9, "120", "current_fytd_rcpt_outly_amt"))
    if abs(t9_rev_total - rev_total) > 1e-6:
        raise ValueError(
            f"FY{year} MTS Table 9 line 120 receipts ({t9_rev_total:.3f}) do not match "
            f"Table 4 line 830 ({rev_total:.3f})"
        )
    ss_func = _round3(_mts_billions(t9, "270", "current_fytd_rcpt_outly_amt"))
    net_int_func = _round3(_mts_billions(t9, "320", "current_fytd_rcpt_outly_amt"))
    outlays_total = _round3(_mts_billions(t9, "340", "current_fytd_rcpt_outly_amt"))

    # Cross-check Table 1 Year-to-Date totals (line 280) against Tables 4 and 9.
    t1_rev_total = _round3(_mts_billions(t1, "280", "current_month_gross_rcpt_amt"))
    t1_outlays_total = _round3(_mts_billions(t1, "280", "current_month_gross_outly_amt"))
    if abs(t1_rev_total - rev_total) > 0.01 or abs(t1_outlays_total - outlays_total) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 1 line 280 ({t1_rev_total:.3f}, {t1_outlays_total:.3f}) "
            f"does not match Tables 4/9 ({rev_total:.3f}, {outlays_total:.3f})"
        )

    deficit = _round3(outlays_total - rev_total)

    record: dict[str, Any] = {
        "year": year,
        "label": _mts_actual_label(record_date),
        "source": {
            "publisher": MTS_PUBLISHER,
            "record_date": record_date,
            "files": [table1_rel, table4_rel, table9_rel],
        },
        "revenue": {
            "individual_income": indiv_net,
            "payroll": payroll_net,
            "corporate_income": corp_net,
            "customs": customs_net,
            "other": other_net,
            "total": rev_total,
        },
        "customs_gross": customs_gross,
        "customs_refunds": customs_refunds,
        "customs_refunds_prior_year": customs_refunds_prior,
        "outlays": {
            "social_security_function": ss_func,
            "net_interest_function": net_int_func,
            "total": outlays_total,
        },
        "deficit": deficit,
    }
    if cbo_review_rel is not None:
        record["cbo_review"] = _parse_cbo_review(data_dir / cbo_review_rel)
    return record


def _build_actuals(first_projected_year: int, data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    """Build one actuals record per vendored September MTS set whose fiscal year is projected."""
    actual_years: list[int] = []
    for rel in PINS:
        match = _MTS_TABLE_4_RE.match(rel)
        if match:
            year = int(match.group(1))
            if year >= first_projected_year:
                actual_years.append(year)
    actual_years.sort()

    return [
        parse_mts_actual(year, data_dir, cbo_review_rel=CBO_REVIEW_FILES.get(year))
        for year in actual_years
    ]


def parse_mts_trust_funds(year: int, data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """Parse vendored September MTS Table 8 for one fiscal year into a trust-funds record."""
    record_date = f"{year}-09-30"
    parsed_date = date.fromisoformat(record_date)
    if parsed_date.month != 9 or parsed_date.day != 30:
        raise ValueError(f"Expected September 30 MTS record_date, got {record_date!r}")

    table8_rel = f"sources/trust_funds/mts_table_8_{record_date}.json"
    t8 = _load_mts_by_line_code(data_dir / table8_rel, record_date)

    funds: list[dict[str, Any]] = []
    for code in TRUST_FUND_LINE_CODES:
        funds.append(
            {
                "name": _mts_description(t8, code),
                "receipts": _round3(_mts_billions(t8, code, "fytd_rcpt_amt")),
                "outlays": _round3(_mts_billions(t8, code, "fytd_outly_amt")),
                "surplus": _round3(_mts_billions(t8, code, "fytd_excess_amt")),
                "end_balance": _mts_billions_or_none(t8, code, "close_month_acct_bal_amt"),
            }
        )

    all_trust: dict[str, Any] = {
        "receipts": _round3(_mts_billions(t8, "190", "fytd_rcpt_amt")),
        "outlays": _round3(_mts_billions(t8, "190", "fytd_outly_amt")),
        "surplus": _round3(_mts_billions(t8, "190", "fytd_excess_amt")),
        "end_balance": _mts_billions_or_none(t8, "190", "close_month_acct_bal_amt"),
    }
    interfund = _round3(_mts_billions(t8, "200", "fytd_rcpt_amt"))
    interfund_outly = _round3(_mts_billions(t8, "200", "fytd_outly_amt"))
    if abs(interfund - interfund_outly) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 8 line 200 receipts ({interfund:.3f}) and outlays "
            f"({interfund_outly:.3f}) differ"
        )

    trust_net: dict[str, float] = {
        "receipts": _round3(_mts_billions(t8, "220", "fytd_rcpt_amt")),
        "outlays": _round3(_mts_billions(t8, "220", "fytd_outly_amt")),
        "surplus": _round3(_mts_billions(t8, "220", "fytd_excess_amt")),
    }
    federal_interfund = _round3(_mts_billions(t8, "240", "fytd_rcpt_amt"))
    federal_net: dict[str, float] = {
        "receipts": _round3(_mts_billions(t8, "260", "fytd_rcpt_amt")),
        "outlays": _round3(_mts_billions(t8, "260", "fytd_outly_amt")),
        "surplus": _round3(_mts_billions(t8, "260", "fytd_excess_amt")),
    }
    unified: dict[str, float] = {
        "receipts": _round3(_mts_billions(t8, "280", "fytd_rcpt_amt")),
        "outlays": _round3(_mts_billions(t8, "280", "fytd_outly_amt")),
        "surplus": _round3(_mts_billions(t8, "280", "fytd_excess_amt")),
    }

    # Verify Table 8 accounting identities: 190 - 200 = 220 and 220 + 260 = 280.
    if abs((all_trust["receipts"] - interfund) - trust_net["receipts"]) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 8 trust receipts 190 - 200 "
            f"({all_trust['receipts'] - interfund:.3f}) != 220 ({trust_net['receipts']:.3f})"
        )
    if abs((all_trust["outlays"] - interfund) - trust_net["outlays"]) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 8 trust outlays 190 - 200 "
            f"({all_trust['outlays'] - interfund:.3f}) != 220 ({trust_net['outlays']:.3f})"
        )
    if abs((trust_net["receipts"] + federal_net["receipts"]) - unified["receipts"]) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 8 unified receipts 220 + 260 "
            f"({trust_net['receipts'] + federal_net['receipts']:.3f}) != 280 ({unified['receipts']:.3f})"
        )
    if abs((trust_net["outlays"] + federal_net["outlays"]) - unified["outlays"]) > 0.01:
        raise ValueError(
            f"FY{year} MTS Table 8 unified outlays 220 + 260 "
            f"({trust_net['outlays'] + federal_net['outlays']:.3f}) != 280 ({unified['outlays']:.3f})"
        )

    return {
        "year": year,
        "funds": funds,
        "all_trust": all_trust,
        "interfund": interfund,
        "trust_net": trust_net,
        "federal_net": federal_net,
        "federal_interfund": federal_interfund,
        "unified": unified,
    }


def _build_trust_funds(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """Build the top-level ``trust_funds`` section from all vendored September MTS Table 8 files."""
    entries: list[tuple[int, str]] = []
    for rel in PINS:
        match = _MTS_TABLE_8_RE.match(rel)
        if match:
            entries.append((int(match.group(1)), rel))
    entries.sort(key=lambda item: item[0])
    if not entries:
        raise ValueError("No vendored MTS Table 8 trust fund files found in PINS")

    return {
        "source": {
            "publisher": MTS_TABLE_8_PUBLISHER,
            "files": [rel for _, rel in entries],
        },
        "first_year": entries[0][0],
        "last_year": entries[-1][0],
        "years": [parse_mts_trust_funds(year, data_dir) for year, _ in entries],
    }


def _cell_year(val: Any) -> int | None:
    """Parse a four-digit fiscal-year header cell from Treasury's Excel table."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int):
        return val if 1900 <= val <= 2100 else None
    if isinstance(val, float):
        if val.is_integer() and 1900 <= int(val) <= 2100:
            return int(val)
        return None
    text = str(val).strip()
    if _YEAR_CELL_RE.match(text):
        yr = int(text)
        return yr if 1900 <= yr <= 2100 else None
    return None


def _parse_line_number(val: Any) -> int | None:
    """Parse a positive integer provision line number from column A, or None."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int):
        return val if val > 0 else None
    if isinstance(val, float):
        return int(val) if val.is_integer() and val > 0 else None
    text = str(val).strip()
    if text.isdigit():
        num = int(text)
        return num if num > 0 else None
    return None


def _split_provision_footnotes(raw_name: str) -> tuple[str, list[str]]:
    """Strip trailing Treasury footnote markers like ``1/`` and return ``(name, footnotes)``."""
    cleaned = " ".join(raw_name.split())
    match = _FOOTNOTE_TAIL_RE.search(cleaned)
    if not match:
        return cleaned, []
    footnotes = _FOOTNOTE_TOKEN_RE.findall(match.group(0))
    display_name = cleaned[: match.start()].rstrip()
    return display_name, footnotes


def _parse_te_millions(val: Any, *, line_number: int, name: str) -> float:
    """Parse a Table 1 dollar estimate (in $ millions) as a float."""
    if isinstance(val, bool) or val is None:
        raise ValueError(f"Missing tax expenditure value for line {line_number} ({name})")
    if isinstance(val, (int, float)):
        return float(val)
    text = str(val).strip().replace(",", "")
    if not text:
        raise ValueError(f"Blank tax expenditure value for line {line_number} ({name})")
    return float(text)


def parse_tax_expenditures_table1(
    path: Path,
    year: int = TAX_EXPENDITURES_YEAR,
) -> tuple[dict[int, int], dict[str, list[dict[str, Any]]]]:
    """Parse Treasury's ``Table 1 - Totals`` sheet by locating the year header and function headings.

    Returns ``(header_years, functions_by_name)`` where ``header_years`` maps each
    four-digit fiscal year in the header row to its zero-based column index, and
    ``functions_by_name`` maps each budget function heading to its list of provisions
    in $ billions (rounded to 3 decimal places). Stops before the Addendum section.
    """
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        if TAX_EXPENDITURES_SHEET not in wb.sheetnames:
            raise ValueError(
                f"Sheet {TAX_EXPENDITURES_SHEET!r} not found in {path}; "
                f"available sheets: {wb.sheetnames!r}"
            )
        ws = wb[TAX_EXPENDITURES_SHEET]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    header_row_idx: int | None = None
    header_years: dict[int, int] = {}
    for idx, row in enumerate(rows):
        col_a = row[0] if len(row) > 0 else None
        col_b = row[1] if len(row) > 1 else None
        a_empty = col_a is None or not str(col_a).strip()
        b_empty = col_b is None or not str(col_b).strip()
        if not (a_empty and b_empty):
            continue
        found_years: dict[int, int] = {}
        for col_idx in range(2, len(row)):
            yr = _cell_year(row[col_idx])
            if yr is not None and yr not in found_years:
                found_years[yr] = col_idx
        if len(found_years) >= 2:
            header_row_idx = idx
            header_years = found_years
            break

    if header_row_idx is None:
        raise ValueError(f"Could not locate fiscal-year header row in {path}")
    if year not in header_years:
        raise ValueError(
            f"Target fiscal year {year} not found in header row of {path}; "
            f"found years {sorted(header_years)!r}"
        )
    year_col = header_years[year]

    functions_by_name: dict[str, list[dict[str, Any]]] = {}
    current_function: str | None = None
    current_group: str | None = None

    for row in rows[header_row_idx + 1 :]:
        col_a = row[0] if len(row) > 0 else None
        col_b = row[1] if len(row) > 1 else None
        val_cell = row[year_col] if len(row) > year_col else None

        col_a_str = " ".join(str(col_a).split()) if col_a is not None else ""
        col_b_str = " ".join(str(col_b).split()) if col_b is not None else ""
        val_empty = val_cell is None or (isinstance(val_cell, str) and not val_cell.strip())

        if col_a_str.lower().startswith("addendum") or col_b_str.lower().startswith("addendum"):
            break
        if not col_a_str and not col_b_str:
            continue

        line_num = _parse_line_number(col_a)
        if line_num is not None:
            if current_function is None:
                raise ValueError(
                    f"Provision line {line_num} ({col_b_str!r}) appeared before any function heading"
                )
            display_name, footnotes = _split_provision_footnotes(col_b_str)
            if not display_name:
                raise ValueError(f"Empty provision name on line {line_num} in {path}")
            val_millions = _parse_te_millions(val_cell, line_number=line_num, name=display_name)
            functions_by_name[current_function].append(
                {
                    "line": line_num,
                    "name": display_name,
                    "footnotes": footnotes,
                    "group": current_group,
                    "value": _round3(val_millions / 1000.0),
                }
            )
            if TAX_EXPENDITURE_GROUP_ENDS.get(current_group or "") == display_name:
                current_group = None
            continue

        if col_a_str and not col_b_str and val_empty:
            heading = col_a_str.rstrip(":").strip()
            current_function = heading
            current_group = None
            functions_by_name.setdefault(heading, [])
            continue

        if not col_a_str and col_b_str and val_empty:
            if current_function is None:
                raise ValueError(
                    f"Sub-heading {col_b_str!r} appeared before any function heading in {path}"
                )
            current_group = col_b_str.rstrip(":").strip()
            continue

    return header_years, functions_by_name


def _build_tax_expenditures(
    data_dir: Path = DATA_DIR,
    year: int = TAX_EXPENDITURES_YEAR,
) -> dict[str, Any]:
    """Build the top-level ``tax_expenditures`` section from Treasury Table 1 and MTS Table 9."""
    _, by_function = parse_tax_expenditures_table1(data_dir / TAX_EXPENDITURES_REL, year=year)

    record_date = f"{year}-09-30"
    table9_rel = f"sources/actuals/mts_table_9_{record_date}.json"
    t9 = _load_mts_by_line_code(data_dir / table9_rel, record_date)

    functions: list[dict[str, Any]] = []
    for spec in TAX_EXPENDITURE_FUNCTIONS:
        if spec.name not in by_function:
            raise KeyError(
                f"Expected budget function {spec.name!r} not found in {TAX_EXPENDITURES_REL}"
            )
        provisions = by_function[spec.name]
        if not provisions:
            raise ValueError(f"Budget function {spec.name!r} has no parsed provisions")
        te_sum = _round3(sum(float(item["value"]) for item in provisions))
        if spec.mts_line_codes:
            outlays: float | None = _round3(
                sum(
                    _mts_billions(t9, code, "current_fytd_rcpt_outly_amt")
                    for code in spec.mts_line_codes
                )
            )
        else:
            outlays = None

        functions.append(
            {
                "name": spec.name,
                "te_sum": te_sum,
                "provision_count": len(provisions),
                "outlays": outlays,
                "outlays_note": spec.outlays_note,
                "provisions": provisions,
            }
        )

    return {
        "source": {
            "publisher": TAX_EXPENDITURES_PUBLISHER,
            "title": TAX_EXPENDITURES_TITLE,
            "table": TAX_EXPENDITURES_TABLE,
            "year": year,
            "file": TAX_EXPENDITURES_REL,
        },
        "outlays_source": {
            "publisher": MTS_TABLE_9_PUBLISHER,
            "year": year,
            "record_date": record_date,
            "file": table9_rel,
        },
        "functions": functions,
    }


def _load_fred_csv(path: Path, series_id: str) -> dict[str, float]:
    """Parse a two-column FRED CSV (``observation_date,<SERIES>``) into ``{date: value}``."""
    raw = path.read_bytes().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    expected_fields = ["observation_date", series_id]
    if reader.fieldnames != expected_fields:
        raise ValueError(
            f"FRED CSV {path} has columns {reader.fieldnames!r}, expected {expected_fields!r}"
        )
    out: dict[str, float] = {}
    for row in reader:
        obs_date = (row.get("observation_date") or "").strip()
        val_str = (row.get(series_id) or "").strip()
        if not obs_date or not val_str or val_str == ".":
            continue
        date.fromisoformat(obs_date)
        out[obs_date] = float(val_str)
    if not out:
        raise ValueError(f"FRED CSV {path} has no valid observations")
    return out


def _quarter_label(observation_date: str) -> str:
    """Convert a FRED quarter-start observation date (``YYYY-01/04/07/10-01``) to ``YYYY Qn``."""
    parsed = date.fromisoformat(observation_date)
    if parsed.day != 1 or parsed.month not in (1, 4, 7, 10):
        raise ValueError(f"Expected quarterly FRED observation_date, got {observation_date!r}")
    quarter = (parsed.month - 1) // 3 + 1
    return f"{parsed.year} Q{quarter}"


def parse_debt_holders(
    data_dir: Path = DATA_DIR,
    *,
    history_quarters: int = DEBT_HOLDER_HISTORY_QUARTERS,
) -> dict[str, Any]:
    """Parse vendored FRED debt-holder series at the latest common quarter and recent history."""
    series = {
        series_id: _load_fred_csv(data_dir / rel, series_id)
        for series_id, rel in DEBT_FRED_SERIES.items()
    }
    common_dates = sorted(set.intersection(*(set(obs) for obs in series.values())))
    if not common_dates:
        raise ValueError("No common observation_date across FRED debt holder series")

    selected_dates = common_dates[-history_quarters:] if history_quarters > 0 else common_dates[-1:]
    history: list[dict[str, Any]] = []
    for obs_date in selected_dates:
        gross = _round3(series["GFDEBTN"][obs_date] / 1000.0)
        held_by_public = _round3(series["FYGFDPUN"][obs_date] / 1000.0)
        intragovernmental = _round3(gross - held_by_public)
        federal_reserve = _round3(series["FDHBFRBN"][obs_date])
        foreign = _round3(series["FDHBFIN"][obs_date])
        other_domestic_residual = _round3(held_by_public - federal_reserve - foreign)

        if intragovernmental <= 0.0:
            raise ValueError(
                f"Expected positive intragovernmental debt for {obs_date}, got {intragovernmental}"
            )
        if other_domestic_residual <= 0.0:
            raise ValueError(
                f"Expected positive other domestic residual for {obs_date}, "
                f"got {other_domestic_residual}"
            )
        history.append(
            {
                "quarter": _quarter_label(obs_date),
                "observation_date": obs_date,
                "gross": gross,
                "held_by_public": held_by_public,
                "intragovernmental": intragovernmental,
                "federal_reserve": federal_reserve,
                "foreign": foreign,
                "other_domestic_residual": other_domestic_residual,
            }
        )

    latest = dict(history[-1])
    latest["history"] = history
    return latest


def _single_fiscaldata_record_date(rows: list[dict[str, Any]], path: Path) -> str:
    """Validate that a Treasury Fiscal Data API response has one ISO ``record_date``."""
    dates = {str(row.get("record_date") or "").strip() for row in rows}
    if len(dates) != 1:
        raise ValueError(f"Expected one record_date in {path}, got {sorted(dates)!r}")
    record_date = next(iter(dates))
    date.fromisoformat(record_date)
    return record_date


def _parse_fiscaldata_float(row: dict[str, Any], field: str, path: Path) -> float:
    raw = row.get(field)
    if raw is None or (isinstance(raw, str) and raw.strip().lower() in ("", "null")):
        raise ValueError(f"Missing numeric field {field!r} in {path}: {row!r}")
    return float(raw)


def parse_mspd_table_1(path: Path) -> dict[str, Any]:
    """Parse Treasury Fiscal Data MSPD Table 1 into marketable classes and total public debt ($B)."""
    payload = json.loads(path.read_bytes().decode("utf-8"))
    rows = payload.get("data")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"MSPD file {path} has no data rows")

    record_date = _single_fiscaldata_record_date(rows, path)
    by_type_class: dict[tuple[str, str], dict[str, Any]] = {}
    by_type: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"MSPD file {path} contains non-object row: {row!r}")
        sec_type = str(row.get("security_type_desc") or "").strip()
        sec_class = str(row.get("security_class_desc") or "").strip()
        by_type_class[(sec_type, sec_class)] = row
        if sec_class in ("", "_"):
            by_type[sec_type] = row

    marketable: dict[str, float] = {}
    for key, class_desc in MSPD_MARKETABLE_CLASSES:
        row = by_type_class.get(("Marketable", class_desc))
        if row is None:
            raise KeyError(f"Missing Marketable class {class_desc!r} in {path}")
        marketable[key] = _round3(_parse_fiscaldata_float(row, "debt_held_public_mil_amt", path) / 1000.0)

    ffb_row = by_type_class.get(("Marketable", "Federal Financing Bank"))
    if ffb_row is not None:
        ffb_public = _parse_fiscaldata_float(ffb_row, "debt_held_public_mil_amt", path)
        if abs(ffb_public) > 1e-6:
            raise ValueError(
                f"Expected zero Federal Financing Bank debt held by the public in {path}, "
                f"got {ffb_public}"
            )

    total_mkt_row = by_type.get("Total Marketable")
    if total_mkt_row is None:
        raise KeyError(f"Missing 'Total Marketable' row in {path}")
    total_marketable = _round3(
        _parse_fiscaldata_float(total_mkt_row, "debt_held_public_mil_amt", path) / 1000.0
    )
    class_sum = sum(marketable.values())
    if abs(class_sum - total_marketable) > 0.01:
        raise ValueError(
            f"MSPD marketable classes sum to {class_sum:.3f}, expected Total Marketable "
            f"{total_marketable:.3f} in {path}"
        )
    marketable["total"] = total_marketable

    total_debt_row = by_type.get("Total Public Debt Outstanding")
    if total_debt_row is None:
        raise KeyError(f"Missing 'Total Public Debt Outstanding' row in {path}")
    held_by_public = _round3(
        _parse_fiscaldata_float(total_debt_row, "debt_held_public_mil_amt", path) / 1000.0
    )
    intragovernmental = _round3(
        _parse_fiscaldata_float(total_debt_row, "intragov_hold_mil_amt", path) / 1000.0
    )
    total_debt = _round3(_parse_fiscaldata_float(total_debt_row, "total_mil_amt", path) / 1000.0)
    if abs((held_by_public + intragovernmental) - total_debt) > 0.01:
        raise ValueError(
            f"MSPD Total Public Debt Outstanding components ({held_by_public:.3f} + "
            f"{intragovernmental:.3f}) do not match total ({total_debt:.3f}) in {path}"
        )

    nonmarketable_row = by_type.get("Total Nonmarketable")
    if nonmarketable_row is None:
        raise KeyError(f"Missing 'Total Nonmarketable' row in {path}")
    nonmarketable_public = _round3(
        _parse_fiscaldata_float(nonmarketable_row, "debt_held_public_mil_amt", path) / 1000.0
    )
    if abs((total_marketable + nonmarketable_public) - held_by_public) > 0.01:
        raise ValueError(
            f"MSPD marketable ({total_marketable:.3f}) plus nonmarketable "
            f"({nonmarketable_public:.3f}) held by the public do not match total held by "
            f"the public ({held_by_public:.3f}) in {path}"
        )

    return {
        "record_date": record_date,
        "marketable_held_by_public": marketable,
        "nonmarketable_held_by_public": nonmarketable_public,
        "total_public_debt": {
            "held_by_public": held_by_public,
            "intragovernmental": intragovernmental,
            "total": total_debt,
        },
    }


def parse_tic_major_foreign_holders(path: Path) -> dict[str, float]:
    """Parse TIC Table 5 into ``{YYYY-MM: grand total foreign holdings ($B)}``."""
    lines = path.read_bytes().decode("utf-8-sig").splitlines()
    header: list[str] | None = None
    for line in lines:
        cells = [cell.strip() for cell in line.split("\t")]
        if cells and cells[0] == "Country":
            header = cells
        elif cells and cells[0] == "Grand Total":
            if header is None:
                raise ValueError(f"TIC file {path} has a Grand Total row before its header")
            out: dict[str, float] = {}
            for month, value in zip(header[1:], cells[1:]):
                if not month:
                    continue
                if not re.fullmatch(r"\d{4}-\d{2}", month):
                    raise ValueError(f"Unexpected TIC month header {month!r} in {path}")
                out[month] = float(value)
            if not out:
                raise ValueError(f"TIC file {path} has an empty Grand Total row")
            return out
    raise ValueError(f"TIC file {path} has no Grand Total row")


def parse_debt_holders_on_date(
    data_dir: Path,
    maturity: dict[str, Any],
) -> dict[str, Any]:
    """Split MSPD debt held by the public by holder on the MSPD record date.

    The Federal Reserve figure is the H.4.1 Wednesday level of Treasury securities
    held outright (face value) on the record date itself; foreign holdings are the
    TIC end-of-month grand total for the record date's month. Other holders are the
    residual, the same definition the quarterly column uses.
    """
    record_date = str(maturity["record_date"])
    fed_series = _load_fred_csv(data_dir / DEBT_FED_WEEKLY_REL, "TREAST")
    if record_date not in fed_series:
        raise KeyError(
            f"No TREAST Wednesday observation on the MSPD record date {record_date}"
        )
    month = record_date[:7]
    tic = parse_tic_major_foreign_holders(data_dir / DEBT_TIC_REL)
    if month not in tic:
        raise KeyError(f"No TIC foreign holdings for {month}")
    if date.fromisoformat(record_date) != _month_end(record_date):
        raise ValueError(f"MSPD record date {record_date} is not a month end")

    totals = maturity["total_public_debt"]
    held_by_public = float(totals["held_by_public"])
    federal_reserve = _round3(fed_series[record_date] / 1000.0)
    foreign = _round3(tic[month])
    other = _round3(held_by_public - federal_reserve - foreign)
    if other <= 0.0:
        raise ValueError(f"Expected positive other-holder residual on {record_date}, got {other}")
    # TIC month ends against FRED's quarterly foreign series (FDHBFIN, dated at the
    # quarter start) for every quarter both cover, so the caption can state how
    # closely the two compilations agree.
    fdhbfin = _load_fred_csv(data_dir / DEBT_FRED_SERIES["FDHBFIN"], "FDHBFIN")
    foreign_cross_check: list[dict[str, Any]] = []
    for obs_date in sorted(fdhbfin):
        quarter_end_month = obs_date[:5] + f"{int(obs_date[5:7]) + 2:02d}"
        if quarter_end_month in tic:
            foreign_cross_check.append(
                {
                    "quarter": _quarter_label(obs_date),
                    "tic_month": quarter_end_month,
                    "tic": _round3(tic[quarter_end_month]),
                    "fred_fdhbfin": _round3(fdhbfin[obs_date]),
                }
            )
    if not foreign_cross_check:
        raise ValueError("No quarter overlaps TIC Table 5 and FRED FDHBFIN")
    return {
        "record_date": record_date,
        "foreign_cross_check": foreign_cross_check,
        "gross": _round3(float(totals["total"])),
        "held_by_public": _round3(held_by_public),
        "intragovernmental": _round3(float(totals["intragovernmental"])),
        "federal_reserve": federal_reserve,
        "federal_reserve_date": record_date,
        "foreign": foreign,
        "foreign_month": month,
        "other_domestic_residual": other,
    }


def _month_end(iso_date: str) -> date:
    parsed = date.fromisoformat(iso_date)
    next_month = date(parsed.year + (parsed.month == 12), parsed.month % 12 + 1, 1)
    return date.fromordinal(next_month.toordinal() - 1)


def parse_avg_interest_rates(path: Path) -> dict[str, Any]:
    """Parse Treasury Fiscal Data Average Interest Rates into marketable class and total rates."""
    payload = json.loads(path.read_bytes().decode("utf-8"))
    rows = payload.get("data")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"Average interest rates file {path} has no data rows")

    record_date = _single_fiscaldata_record_date(rows, path)
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"Average interest rates file {path} contains non-object row: {row!r}")
        sec_type = str(row.get("security_type_desc") or "").strip()
        sec_desc = str(row.get("security_desc") or "").strip()
        by_key[(sec_type, sec_desc)] = row

    out: dict[str, Any] = {"record_date": record_date}
    for key, sec_type, sec_desc in AVG_RATE_CLASSES:
        row = by_key.get((sec_type, sec_desc))
        if row is None:
            raise KeyError(f"Missing ({sec_type!r}, {sec_desc!r}) in {path}")
        out[key] = _round3(_parse_fiscaldata_float(row, "avg_interest_rate_amt", path))
    return out


def _build_debt(
    data_dir: Path,
    provenance_rows: list[dict[str, str]],
) -> dict[str, Any]:
    """Build the top-level ``debt`` section (holders, maturity, average rates, and sources)."""
    holders = parse_debt_holders(data_dir)
    maturity = parse_mspd_table_1(data_dir / DEBT_MSPD_REL)
    rates = parse_avg_interest_rates(data_dir / DEBT_RATES_REL)

    prov_by_file = {row["file"]: row for row in provenance_rows}
    sources: list[dict[str, str]] = []
    for rel in DEBT_USED_SOURCE_FILES:
        if rel not in prov_by_file:
            raise KeyError(f"Missing provenance row for debt source {rel!r}")
        sources.append(prov_by_file[rel])

    holders_on_date = parse_debt_holders_on_date(data_dir, maturity)
    return {
        "holders": holders,
        "holders_on_date": holders_on_date,
        "maturity": maturity,
        "rates": rates,
        "sources": sources,
    }


def build_payload(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """Verify vendored sources and build the complete budget-anatomy JSON payload."""
    verify_sources(data_dir)

    provenance_rows = _read_provenance(data_dir)
    cbo_rows = [row for row in provenance_rows if row["file"] in CBO_SOURCE_FILES]
    if len(cbo_rows) != len(CBO_SOURCE_FILES):
        raise ValueError(
            f"Expected {len(CBO_SOURCE_FILES)} CBO baseline rows in PROVENANCE.csv, "
            f"got {len(cbo_rows)}"
        )
    repos = {row["repository"] for row in cbo_rows}
    commits = {row["commit"] for row in cbo_rows}
    if len(repos) != 1 or len(commits) != 1:
        raise ValueError(
            f"Expected one CBO repository and commit in PROVENANCE.csv, got {repos}, {commits}"
        )

    hist = _load_long_csv(data_dir / HISTORICAL_BUDGET_REL)
    proj = _load_long_csv(data_dir / TEN_YEAR_BUDGET_REL)

    hist_years = sorted(hist["outlays_total"])
    last_hist_year = hist_years[-1]
    proj_years = sorted(year for year in proj["proj_outlays_total"] if year > last_hist_year)
    if not proj_years:
        raise ValueError(f"No projected years after FY{last_hist_year} in {TEN_YEAR_BUDGET_REL}")

    years = [
        *(_build_year_record(hist, year, projected=False) for year in hist_years),
        *(_build_year_record(proj, year, projected=True) for year in proj_years),
    ]
    actuals = _build_actuals(proj_years[0], data_dir)
    trust_funds = _build_trust_funds(data_dir)
    tax_expenditures = _build_tax_expenditures(data_dir)
    debt = _build_debt(data_dir, provenance_rows)

    return {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "publisher": PUBLISHER,
            "vintage_label": VINTAGE_LABEL,
            "repository": next(iter(repos)),
            "commit": next(iter(commits)),
            "files": cbo_rows,
            "gdp_note": GDP_NOTE,
        },
        "first_year": years[0]["year"],
        "last_year": years[-1]["year"],
        "first_projected_year": proj_years[0],
        "years": years,
        "actuals": actuals,
        "trust_funds": trust_funds,
        "tax_expenditures": tax_expenditures,
        "debt": debt,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify vendored source digests only",
    )
    args = parser.parse_args(argv)

    verified = verify_sources()
    if args.check:
        for rel, digest in verified.items():
            print(f"  {digest[:12]}  {rel}")
        print(f"Verified {len(verified)} pinned source files.")
        return 0

    payload = build_payload()
    first = payload["first_year"]
    last = payload["last_year"]
    first_proj = payload["first_projected_year"]
    fy_default = next(row for row in payload["years"] if row["year"] == first_proj)
    print(
        f"Budget anatomy: {len(payload['years'])} fiscal years (FY{first}-FY{last}, "
        f"projections from FY{first_proj})."
    )
    print(
        f"FY{first_proj}: revenue ${fy_default['revenue']['total']:.1f}B, "
        f"outlays ${fy_default['outlays_total']:.1f}B, "
        f"deficit ${fy_default['deficit']:.1f}B, GDP ${fy_default['gdp']:.1f}B."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
