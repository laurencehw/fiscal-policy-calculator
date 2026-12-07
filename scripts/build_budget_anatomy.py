#!/usr/bin/env python3
"""Build the static budget-anatomy dataset from pinned CBO source files.

WHAT IT READS
-------------
Three verbatim CSVs vendored under
``fiscal_model/data_files/budget_anatomy/sources/`` from
``https://github.com/US-CBO/cbo-data`` (public domain), pinned by commit SHA
and SHA-256 digest in :data:`PINS` and ``PROVENANCE.csv``:

* ``sources/historical_budget_annual_fy_2026-02.csv``: FY1962-FY2025 actuals.
* ``sources/ten_year_budget_annual_fy_2026-02.csv``: CBO February 2026 baseline
  projections (used for FY2026-FY2036; FY2025 actuals overlap for verification).
* ``sources/historical_economic_annual_fy_2026-02.csv``: vendored fiscal-year
  GDP history, verified here and used in cross-check tests.

WHAT A PIN IS A PIN OF
----------------------
Every SHA-256 in :data:`PINS` is the digest of the raw bytes GitHub serves for
the pinned commit (LF line endings; ``sources/.gitattributes`` marks the copies
``-text``). :func:`verify_sources` reads each file in binary and hashes it
before decoding, and :func:`build_payload` calls :func:`verify_sources` first
so a mismatch never produces output. No network is used.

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
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "fiscal_model" / "data_files" / "budget_anatomy"

SCHEMA_VERSION = 1
PUBLISHER = "Congressional Budget Office"
VINTAGE_LABEL = "CBO, February 2026"
GDP_NOTE = (
    "Nominal fiscal-year GDP is implied by CBO's own outlays and "
    "outlays-as-a-share-of-GDP series so every printed GDP share is reproduced."
)

#: Relative path under ``DATA_DIR`` -> SHA-256 of the raw LF bytes served by
#: ``US-CBO/cbo-data`` at commit ``c22d416f24055a05cbdf0b49dde4b99f66be66e2``.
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
}

HISTORICAL_BUDGET_REL = "sources/historical_budget_annual_fy_2026-02.csv"
TEN_YEAR_BUDGET_REL = "sources/ten_year_budget_annual_fy_2026-02.csv"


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
            raise FileNotFoundError(f"Missing vendored CBO source: {path}")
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


def build_payload(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """Verify vendored sources and build the complete budget-anatomy JSON payload."""
    verify_sources(data_dir)

    provenance_rows = _read_provenance(data_dir)
    repos = {row["repository"] for row in provenance_rows}
    commits = {row["commit"] for row in provenance_rows}
    if len(repos) != 1 or len(commits) != 1:
        raise ValueError(f"Expected one repository and commit in PROVENANCE.csv, got {repos}, {commits}")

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

    return {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "publisher": PUBLISHER,
            "vintage_label": VINTAGE_LABEL,
            "repository": next(iter(repos)),
            "commit": next(iter(commits)),
            "files": provenance_rows,
            "gdp_note": GDP_NOTE,
        },
        "first_year": years[0]["year"],
        "last_year": years[-1]["year"],
        "first_projected_year": proj_years[0],
        "years": years,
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
        print(f"Verified {len(verified)} pinned CBO source files.")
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
