#!/usr/bin/env python3
"""
Transcribe CBO's own projection of federal receipts by source.

WHY THIS SCRIPT EXISTS
----------------------
``cbo_budget_baseline.csv`` carries CBO's total revenues and its corporate line.
It does not carry the smaller sources, and two things in the calculator need
one of them. The estate tax is scored from CBO's estate and gift receipts on
the law a proposal starts from (``planning/lanes/REVIEW_todays_law.md``), and
no table already in the repository has that line.

``US-CBO/cbo-data`` publishes it as machine-readable CSV under a public-domain
dedication: ``data/budget/revenue_detail/annual_fy_{edition}.csv`` (CBO's
*Revenue Projections, by Category*), on the same three editions
``scripts/fetch_cbo_income_detail.py`` reads.

WHAT IT READS
-------------
One repository, pinned by commit SHA (the same commit the other CBO
transcriptions pin) and verified by SHA-256 of the bytes
raw.githubusercontent.com serves, never of a working-tree copy.

WHAT IT WRITES
--------------
* ``fiscal_model/data_files/cbo_revenue_detail/cbo_revenue_detail.csv``, long
  format (``vintage,fiscal_year,variable,value,estimate_type``), verbatim: every
  variable CBO publishes. ``estimate_type`` says whether a year is an actual or a
  projection.
* ``PROVENANCE.csv``, one row per vintage, with the edition read and its match
  grade.
* ``sources/cbo-data/...``, the served bytes themselves, marked ``-text`` in
  ``sources/.gitattributes`` so ``--offline-check`` can verify every pin on every
  CI run without a network.

THE ONE SUBSTITUTION, GRADED RATHER THAN HIDDEN
-----------------------------------------------
There is no February 2024 edition of this file. ``cbo_feb_2024`` reads June 2024
and is graded ``nearest_vintage``, as the income detail and the tax parameters
grade the same substitution.

USAGE
-----
    python scripts/fetch_cbo_revenue_detail.py                  # fetch, verify, rewrite
    python scripts/fetch_cbo_revenue_detail.py --check          # fetch and verify only
    python scripts/fetch_cbo_revenue_detail.py --offline-check  # verify pins, no network
    python scripts/fetch_cbo_revenue_detail.py --source-dir D   # read a clone under D/cbo-data
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILES = PROJECT_ROOT / "fiscal_model" / "data_files"
OUT_DIR = DATA_FILES / "cbo_revenue_detail"
SOURCE_CACHE = OUT_DIR / "sources"

#: Date the pinned files were fetched and their digests recorded.
FETCH_DATE = "2026-12-23"

REPO_URL = "https://github.com/US-CBO/cbo-data"
REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"
REPO_COMMIT_DATE = "2026-06-12"

_PUBLICATION = "CBO, Revenue Projections, by Category"

VINTAGES: dict[str, dict[str, str]] = {
    "cbo_feb_2024": {
        "edition": "2024-06",
        "match": "nearest_vintage",
        "publication": f"{_PUBLICATION}, June 2024 edition",
        "note": (
            "cbo-data/data/budget/revenue_detail carries 2024-06, 2025-01 and "
            "2026-02 only; there is no February 2024 edition. June 2024 is read "
            "instead, as cbo_income_detail and cbo_tax_parameters do."
        ),
    },
    "cbo_jan_2025": {
        "edition": "2025-01",
        "match": "exact",
        "publication": f"{_PUBLICATION}, January 2025 edition",
        "note": "",
    },
    "cbo_feb_2026": {
        "edition": "2026-02",
        "match": "exact",
        "publication": f"{_PUBLICATION}, February 2026 edition",
        "note": "",
    },
}

#: SHA-256 of the bytes raw.githubusercontent.com serves at the pinned commit.
#: An unpinned path is an error, never a new pin.
DIGESTS: dict[str, str] = {
    "data/budget/revenue_detail/annual_fy_2024-06.csv":
        "91220072c17f7353918fc5ade6aa9e7d180a5262887fb8e8efcff0c06e679c95",
    "data/budget/revenue_detail/annual_fy_2025-01.csv":
        "433daa8ff071d9484e7ae506918b9bce7d89cb0405029685f452c5e3b544785f",
    "data/budget/revenue_detail/annual_fy_2026-02.csv":
        "86b5f5ec7142533875b2d69b69dfa5b259cb2b477c37c403a3414012fd04b241",
}

#: The sources of receipts, which must add up to ``rev_total`` in every year.
RECEIPT_SOURCES = (
    "rev_individual_income",
    "rev_payroll",
    "rev_corporate_income",
    "rev_excise",
    "rev_customs",
    "rev_estate_gift",
    "rev_fed_reserve",
    "rev_misc_fees",
)

#: Rounding room, in billions, for a total against the sum of its parts.
TOLERANCE = 0.01


def _raw_url(path: str) -> str:
    return f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/{path}"


def _vendored(path: str) -> Path:
    return SOURCE_CACHE / "cbo-data" / path.replace("/", "__")


def read_source(path: str, source_dir: Path | None) -> bytes:
    """Return one pinned file's bytes, refusing any digest but the pinned one."""
    recorded = DIGESTS.get(path)
    if recorded is None:
        raise SystemExit(f"{path} is not pinned in DIGESTS; refusing to mint a pin.")
    if source_dir is not None:
        raw = (source_dir / "cbo-data" / path).read_bytes()
    else:
        with urllib.request.urlopen(_raw_url(path), timeout=120) as fh:
            raw = fh.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != recorded:
        hint = (
            " The bytes contain CR characters: this looks like a working-tree copy "
            "converted by core.autocrlf, not the served file."
            if b"\r\n" in raw
            else ""
        )
        raise SystemExit(
            f"SHA-256 mismatch for {path}\n  pinned {recorded}\n  read   {digest}\n"
            f"Nothing was written.{hint}"
        )
    return raw


def _long_rows(text: str) -> list[dict]:
    """Parse CBO's ``date,variable,value,estimate_type`` format, dropping blanks."""
    out: list[dict] = []
    for row in csv.DictReader(io.StringIO(text)):
        value = (row.get("value") or "").strip()
        if not value:
            continue
        raw_year = (row.get("date") or "").strip()
        if not raw_year.upper().startswith("FY"):
            raise SystemExit(f"expected a fiscal year, got {raw_year!r}")
        out.append(
            {
                "fiscal_year": int(raw_year[2:]),
                "variable": row["variable"],
                "value": float(value),
                "estimate_type": row["estimate_type"],
            }
        )
    return out


def transcribe(raw_by_path: dict[str, bytes]) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    provenance: list[dict] = []
    for vintage, spec in VINTAGES.items():
        path = f"data/budget/revenue_detail/annual_fy_{spec['edition']}.csv"
        parsed = _long_rows(raw_by_path[path].decode("utf-8-sig"))
        rows.extend({"vintage": vintage, **row} for row in parsed)
        variables = {row["variable"] for row in parsed}
        years = sorted({row["fiscal_year"] for row in parsed})
        provenance.append(
            {
                "vintage": vintage,
                "edition": spec["edition"],
                "match": spec["match"],
                "repository": REPO_URL,
                "file_path": path,
                "commit_sha": REPO_COMMIT,
                "sha256": DIGESTS[path],
                "fetch_date": FETCH_DATE,
                "rows": len(parsed),
                "variables": len(variables),
                "first_year": years[0],
                "last_year": years[-1],
                "publication": spec["publication"],
                "note": spec["note"],
            }
        )
    return rows, provenance


#: Lines the budget transcription also has, read there from another file of the
#: same repository.
SHARED_WITH_BUDGET = {
    "individual_income_tax": "rev_individual_income",
    "payroll_taxes": "rev_payroll",
    "corporate_income_tax": "rev_corporate_income",
    "other_revenues_customs": "rev_customs",
    "revenues_total": "rev_total",
}


def _budget_baseline() -> dict[tuple[str, str, int], float]:
    """The shared lines as ``cbo_budget_baseline.csv`` has them."""
    path = DATA_FILES / "cbo_baseline" / "cbo_budget_baseline.csv"
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if not line.startswith("#")
    ]
    return {
        (row["vintage"], SHARED_WITH_BUDGET[row["variable"]], int(row["fiscal_year"])):
            float(row["value"])
        for row in csv.DictReader(lines)
        if row["variable"] in SHARED_WITH_BUDGET
    }


def check_identities(rows: list[dict]) -> list[str]:
    """Accounting statements that must hold in what was just read."""
    problems: list[str] = []
    table = {(r["vintage"], r["variable"], r["fiscal_year"]): r["value"] for r in rows}
    for vintage in VINTAGES:
        years = sorted(
            {
                r["fiscal_year"]
                for r in rows
                if r["vintage"] == vintage and r["variable"] == "rev_total"
            }
        )
        if not years:
            problems.append(f"{vintage}: rev_total is absent")
        for year in years:
            parts = [table.get((vintage, name, year)) for name in RECEIPT_SOURCES]
            missing = [n for n, v in zip(RECEIPT_SOURCES, parts, strict=True) if v is None]
            if missing:
                problems.append(f"{vintage} FY{year}: {', '.join(missing)} absent")
                continue
            total = table[vintage, "rev_total", year]
            added = sum(v for v in parts if v is not None)
            if abs(added - total) > TOLERANCE:
                problems.append(
                    f"{vintage} FY{year}: sources sum to {added:.3f}, total is {total:.3f}"
                )
    compared: set[str] = set()
    for (vintage, variable, year), value in _budget_baseline().items():
        if VINTAGES.get(vintage, {}).get("match") != "exact":
            continue
        here = table.get((vintage, variable, year))
        compared.add(variable)
        if here is None or abs(here - value) > TOLERANCE:
            problems.append(
                f"{vintage} FY{year}: {variable} is {here} here and {value} in "
                "cbo_budget_baseline.csv"
            )
    for variable in sorted(set(SHARED_WITH_BUDGET.values()) - compared):
        problems.append(f"{variable} was not compared with cbo_budget_baseline.csv")
    return problems


_HEADER = """\
# CBO projection of federal receipts by source, billions of dollars, fiscal years.
# Written by scripts/fetch_cbo_revenue_detail.py - do not edit by hand; rerun the
# script, which verifies every source digest and accounting identity first.
#
# Source of record: {repo} at commit {commit} ({commit_date}),
# file data/budget/revenue_detail/annual_fy_<edition>.csv, one edition per
# vintage. Public domain (17 U.S.C. 105). Transcribed VERBATIM (every variable).
# Reader: fiscal_model/cbo_revenue_detail.py. Match grades: PROVENANCE.csv.
"""


def write_csv(path: Path, header: str, rows: list[dict], fields: list[str]) -> None:
    buf = io.StringIO()
    buf.write(header)
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    path.write_text(buf.getvalue(), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="fetch and verify against the pins; write nothing")
    mode.add_argument("--offline-check", action="store_true",
                      help="verify the vendored copies and identities; no network")
    parser.add_argument("--source-dir", type=Path, default=None,
                        help="read a clone under this directory instead of fetching")
    args = parser.parse_args(argv)

    if args.check and args.source_dir is not None:
        raise SystemExit("--check asks what the pinned URLs serve; it cannot be "
                         "answered from a local tree.")

    raw_by_path: dict[str, bytes] = {}
    for path in DIGESTS:
        if args.offline_check:
            vendored = _vendored(path)
            raw = vendored.read_bytes() if vendored.exists() else b""
            digest = hashlib.sha256(raw).hexdigest()
            if digest != DIGESTS[path]:
                print(f"  PROBLEM: {vendored} hashes {digest}, pin says {DIGESTS[path]}")
                return 1
        else:
            raw = read_source(path, args.source_dir)
        raw_by_path[path] = raw

    rows, provenance = transcribe(raw_by_path)
    problems = check_identities(rows)
    for problem in problems:
        print(f"  PROBLEM: {problem}")
    if problems:
        print(f"\n{len(problems)} identity problem(s); nothing written.")
        return 1

    for entry in provenance:
        print(f"  {entry['vintage']:14s} {entry['edition']}  {entry['match']:15s} "
              f"{entry['variables']:3d} vars  FY{entry['first_year']}-FY{entry['last_year']}  "
              f"{entry['sha256'][:12]}")

    if args.check or args.offline_check:
        print(f"\nverified {len(DIGESTS)} pins and every identity; nothing written.")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path, raw in raw_by_path.items():
        target = _vendored(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    write_csv(
        OUT_DIR / "cbo_revenue_detail.csv",
        _HEADER.format(repo=REPO_URL, commit=REPO_COMMIT, commit_date=REPO_COMMIT_DATE),
        rows,
        ["vintage", "fiscal_year", "variable", "value", "estimate_type"],
    )
    write_csv(
        OUT_DIR / "PROVENANCE.csv",
        "# One row per vintage: which CBO edition was read, and whether it is\n"
        "# that vintage's own edition or the nearest published one.\n"
        f"# Written by scripts/fetch_cbo_revenue_detail.py; pins fetched {FETCH_DATE}.\n",
        provenance,
        ["vintage", "edition", "match", "repository", "file_path", "commit_sha",
         "sha256", "fetch_date", "rows", "variables", "first_year", "last_year",
         "publication", "note"],
    )
    print(f"\nwrote {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
