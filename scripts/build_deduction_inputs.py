#!/usr/bin/env python3
"""
Build the two derived inputs of the temporary-deduction module.

Lane BL1 (``planning/lanes/BL1_deduction_extension_scores.md``). Writes, under
``fiscal_model/data_files/deductions/``:

* ``marginal_values.csv``: income tax saved per dollar of deduction, by
  deduction and claimant income band, from the repository's own CPS
  microsimulation, with the SOI share of returns that have taxable income.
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


def soi_share_with_taxable_income() -> dict[str, float]:
    """Share of positive-AGI returns with taxable income (SOI Table 1.2, 2023)."""
    path = PROJECT_ROOT / "fiscal_model/data_files/irs_soi/table_1_2_2023.csv"
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    first = next(i for i, r in enumerate(rows) if r and r[0].startswith("All returns, total"))
    returns: dict[str, float] = defaultdict(float)
    taxable: dict[str, float] = defaultdict(float)
    # Row first+1 is "no adjusted gross income"; the 18 dollar classes follow.
    for row in rows[first + 2 : first + 20]:
        floor = float(row[0].split()[0].replace("$", "").replace(",", ""))
        band = next(name for name, lo, hi in BANDS if lo <= floor < hi)
        returns[band] += float(row[1].replace(",", ""))
        taxable[band] += float(row[7].replace(",", ""))
    return {name: taxable[name] / returns[name] for name, _, _ in BANDS}


def microsim_marginal_values() -> dict[tuple[str, str], float]:
    """Tax saved per deducted dollar, among units with positive taxable income."""
    from fiscal_model.microsim.engine import MicroTaxCalculator
    from fiscal_model.microsim.population import load_default_population
    from fiscal_model.microsim.salt_imputation import impute_salt_and_itemized
    from fiscal_model.temporary_deductions import load_claims

    population = impute_salt_and_itemized(load_default_population())
    calc = MicroTaxCalculator(LAW_YEAR)
    base = calc.calculate(population)
    married = population["married"].to_numpy() == 1
    agi = population["agi"].to_numpy()
    weight = population["weight"].to_numpy()
    taxable = base["taxable_income"].to_numpy()
    preferential = np.minimum(calc.preferential_income(base), np.maximum(0.0, taxable))

    def tax(taxable_income: np.ndarray) -> np.ndarray:
        pref = np.minimum(preferential, taxable_income)
        ordinary = np.maximum(0.0, taxable_income - pref)
        return calc._ordinary_bracket_tax(ordinary, married) + calc._ltcg_tax(
            ordinary, pref, married
        )

    before = tax(np.maximum(0.0, taxable))
    earners = population["wages"].to_numpy() > 0
    seniors = population["age_head"].to_numpy() >= SENIOR_AGE
    out: dict[tuple[str, str], float] = {}
    for key, claims in load_claims().items():
        deduction = claims.average_deduction_dollars
        saved = (before - tax(np.maximum(0.0, taxable - deduction))) / deduction
        eligible = seniors if key == "senior" else earners
        for name, lo, hi in BANDS:
            mask = eligible & (taxable > 0) & (agi > lo) & (agi <= hi)
            out[(key, name)] = float(np.average(saved[mask], weights=weight[mask]))
    return out


def write_marginal_values() -> None:
    shares = soi_share_with_taxable_income()
    values = microsim_marginal_values()
    path = OUT_DIR / "marginal_values.csv"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "# Income tax saved per dollar of deduction, 2025 law. Written by\n"
            "# scripts/build_deduction_inputs.py; do not edit by hand.\n"
            "# microsim_value: calibrated CPS population, units with taxable income\n"
            "# (wage earners; head aged 65+ for the senior deduction).\n"
            "# share_with_taxable_income: IRS SOI Table 1.2, tax year 2023.\n"
        )
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["deduction", "band", "microsim_value", "share_with_taxable_income"])
        for (key, band), value in values.items():
            writer.writerow([key, band, f"{value:.4f}", f"{shares[band]:.4f}"])
    print(f"wrote {path.relative_to(PROJECT_ROOT)}")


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
