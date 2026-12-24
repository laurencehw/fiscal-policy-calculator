#!/usr/bin/env python3
"""
Transcribe the IRS's outlays by account from CBO's baseline.

``fiscal_model/enforcement.py`` adds new IRS money on top of what CBO already
expects the IRS to spend. CBO publishes that by account in its repository of
baseline data (``US-CBO/cbo-data``, public domain), in
``data/budget/spending_detail/annual_fy_{edition}.csv``. The file has every
account in the federal budget, 3.6 MB, so this script keeps the IRS's four
operating accounts and the digest of the file they came from.

    python scripts/fetch_irs_outlays.py                 # fetch, verify, rewrite
    python scripts/fetch_irs_outlays.py --check         # fetch, verify, compare
    python scripts/fetch_irs_outlays.py --source FILE   # read a downloaded copy
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = (
    PROJECT_ROOT / "fiscal_model" / "data_files" / "irs_funding" / "irs_outlays_feb_2026.csv"
)

REPO_COMMIT = "284a95665f9f2f74ed1f482feb629b43fce323da"
SOURCE_PATH = "data/budget/spending_detail/annual_fy_2026-02.csv"
#: SHA-256 of the bytes raw.githubusercontent.com serves at the pinned commit.
SOURCE_SHA256 = "161e2432d955fe37815a761454299a0b61de06298aff9bf4fcd89bb88939e1db"

#: Treasury account -> name used here. Budget subfunction 803 is the operation of
#: the tax system. Criminal investigation is in subfunction 751, and CBO's own
#: table of IRS money leaves it out too.
ACCOUNTS = {
    "020-0912-0-1-803": "taxpayer_services",
    "020-0913-0-1-803": "enforcement",
    "020-0919-0-1-803": "operations_support",
    "020-0921-0-1-803": "modernization",
}

HEADER = f"""\
# IRS outlays by account in CBO's February 2026 baseline, $ millions by fiscal year.
#
# Source: Congressional Budget Office, US-CBO/cbo-data, {SOURCE_PATH}
#         commit {REPO_COMMIT}
#         sha256 {SOURCE_SHA256}
#         Written by scripts/fetch_irs_outlays.py. A zero is left out.
#
# discretionary  the yearly appropriations, which CBO projects with inflation
# mandatory      what is left of the 2022 law's money
#
# The baseline came before the appropriations of 3 February 2026 (P.L. 119-75), which
# gave the IRS less for fiscal 2026 and took back another $11.7 billion.
account,kind,fiscal_year,millions
"""


def read_source(copy: Path | None) -> str:
    """The pinned file's text, from CBO's repository or a downloaded copy."""
    if copy is not None:
        raw = copy.read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{REPO_COMMIT}/{SOURCE_PATH}"
        with urllib.request.urlopen(url, timeout=120) as response:
            raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SOURCE_SHA256:
        raise SystemExit(f"SHA-256 mismatch: pinned {SOURCE_SHA256}, read {digest}")
    return raw.decode("utf-8-sig")


def transcribe(text: str) -> str:
    """The IRS's rows, one line per account, kind and year."""
    lines = []
    for row in csv.DictReader(io.StringIO(text)):
        account = ACCOUNTS.get(row["tin"])
        millions = round(float(row["outlays"] or 0)) if account else 0
        if millions:
            year = int(row["date"].removeprefix("FY"))
            lines.append(f"{account},{row['disc_or_mand'].lower()},{year},{millions}\n")
    return HEADER + "".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--check", action="store_true", help="compare, write nothing")
    parser.add_argument("--source", type=Path, help="a downloaded copy of CBO's file")
    args = parser.parse_args()

    table = transcribe(read_source(args.source))
    if args.check:
        same = OUT_PATH.read_text(encoding="utf-8") == table
        print("matches CBO's file" if same else f"{OUT_PATH.name} differs from CBO's file")
        return 0 if same else 1
    OUT_PATH.write_text(table, encoding="utf-8", newline="\n")
    print(f"wrote {OUT_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
