#!/usr/bin/env python3
"""
Build two derived inputs of the older method for the temporary deductions.

Nothing reads the two files any more. Since January 2027 ``fiscal_model/temporary_deductions.py``
works the deductions out family by family (``planning/lanes/REVIEW_temporary_deductions.md``).

Lane BL1 (``planning/lanes/BL1_deduction_extension_scores.md``). Writes, under
``fiscal_model/data_files/deductions/``:

* ``marginal_values.csv``: income tax saved per dollar of deduction among returns
  that owe tax, and their share, by deduction and claimant income band. Both come
  from the returns filed in the household file.
* ``population_65_plus.csv``: CBO's projected civilian population aged 65 and
  over, summed from ``US-CBO/cbo-data`` (public domain), pinned by commit and
  verified by SHA-256 of the served bytes.

Neither reads a published score of any of the four deductions.

    python scripts/build_deduction_inputs.py            # rebuild both
    python scripts/build_deduction_inputs.py --offline  # marginal values only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

OUT_DIR = PROJECT_ROOT / "fiscal_model" / "data_files" / "deductions"
CBO_COMMIT = "c22d416f24055a05cbdf0b49dde4b99f66be66e2"
CBO_PATH = "data/economic/demographic/population_bls_2026-01.csv"
CBO_SHA256 = "866ff7d57aa60e56f674f90a110a6530e7e62e45497c40186f4d8041de1dadac"
CBO_URL = f"https://raw.githubusercontent.com/US-CBO/cbo-data/{CBO_COMMIT}/{CBO_PATH}"

LAW_YEAR = 2025
SENIOR_AGE = 65
#: Claimant income bands, as Treasury reports them.
BANDS: tuple[tuple[str, float, float], ...] = (
    ("under_100k", 0.0, 100_000.0),
    ("100k_200k", 100_000.0, 200_000.0),
    ("over_200k", 200_000.0, float("inf")),
)


def tax_values() -> dict[tuple[str, str], tuple[float, float]]:
    """Tax saved per deducted dollar among returns that owe tax, and their share."""
    from fiscal_model.microsim.engine import MicroTaxCalculator, filing_status
    from fiscal_model.microsim.population import load_filed_returns
    from fiscal_model.microsim.salt_imputation import impute_salt_and_itemized
    from fiscal_model.temporary_deductions import load_claims

    population = impute_salt_and_itemized(load_filed_returns())
    calc = MicroTaxCalculator(LAW_YEAR)
    base = calc.calculate(population)
    status = filing_status(population)
    agi = population["agi"].to_numpy()
    weight = population["weight"].to_numpy()
    taxable = base["taxable_income"].to_numpy()
    preferential = np.minimum(calc.preferential_income(base), np.maximum(0.0, taxable))

    def tax(taxable_income: np.ndarray) -> np.ndarray:
        pref = np.minimum(preferential, taxable_income)
        ordinary = np.maximum(0.0, taxable_income - pref)
        return calc._ordinary_bracket_tax(ordinary, status) + calc._ltcg_tax(
            ordinary, pref, status
        )

    before = tax(np.maximum(0.0, taxable))
    earners = population["wages"].to_numpy() > 0
    seniors = population[["age_head", "age_spouse"]].max(axis=1).to_numpy() >= SENIOR_AGE
    out: dict[tuple[str, str], tuple[float, float]] = {}
    for key, claims in load_claims().items():
        deduction = claims.average_deduction_dollars
        saved = (before - tax(np.maximum(0.0, taxable - deduction))) / deduction
        eligible = seniors if key == "senior" else earners
        for name, lo, hi in BANDS:
            band = eligible & (agi > lo) & (agi <= hi)
            owes = band & (taxable > 0)
            out[(key, name)] = (
                float(np.average(saved[owes], weights=weight[owes])),
                float(weight[owes].sum() / weight[band].sum()),
            )
    return out


def write_marginal_values(folder: Path = OUT_DIR) -> Path:
    path = folder / "marginal_values.csv"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "# Income tax saved per dollar of deduction, 2025 law. Written by\n"
            "# scripts/build_deduction_inputs.py; do not edit by hand.\n"
            "# From the returns filed in the household file: those with wages, and for the senior\n"
            "# deduction those with a filer or spouse of 65 or older.\n"
            "# microsim_value: among returns with taxable income.\n"
            "# share_with_taxable_income: how many of the band's returns those are.\n"
        )
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["deduction", "band", "microsim_value", "share_with_taxable_income"])
        for (key, band), (value, share) in tax_values().items():
            writer.writerow([key, band, f"{value:.4f}", f"{share:.4f}"])
    print(f"wrote {path}")
    return path


def write_population() -> None:
    with urllib.request.urlopen(CBO_URL, timeout=60) as response:
        payload = response.read()
    digest = hashlib.sha256(payload).hexdigest()
    if digest != CBO_SHA256:
        raise SystemExit(f"{CBO_PATH}: SHA-256 {digest} is not the pinned {CBO_SHA256}")
    totals: dict[int, int] = defaultdict(int)
    for row in csv.DictReader(io.StringIO(payload.decode("utf-8"))):
        if int(row["age"].rstrip("+")) >= SENIOR_AGE:
            totals[int(row["year"])] += int(row["number_of_people"])
    path = OUT_DIR / "population_65_plus.csv"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "# Civilian noninstitutional population aged 65 and over, CBO January 2026.\n"
            "# Summed by scripts/build_deduction_inputs.py; do not edit by hand.\n"
            f"# Source: {CBO_URL}\n"
            f"# SHA-256 of the served file: {CBO_SHA256}\n"
        )
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["year", "people"])
        for year in sorted(y for y in totals if 2025 <= y <= 2040):
            writer.writerow([year, totals[year]])
    print(f"wrote {path.relative_to(PROJECT_ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="skip the CBO download")
    args = parser.parse_args()
    if not args.offline:
        write_population()
    write_marginal_values()


if __name__ == "__main__":
    main()
