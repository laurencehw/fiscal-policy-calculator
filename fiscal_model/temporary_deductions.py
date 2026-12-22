"""
Keeping P.L. 119-21's four temporary deductions after tax year 2028.

The July 2025 law lets filers deduct qualified tips, the premium part of
overtime pay, $6,000 per person aged 65 or over, and interest on loans for new
US-assembled cars, for tax years 2025 to 2028. This module prices keeping each
one, from what filers actually claimed for 2025.

Lane BL1 (``planning/lanes/BL1_deduction_extension_scores.md``)::

    cost(y) = claims(2025) x growth(y) x marginal_value      for y >= 2029

* ``claims``: returns times average deduction, Treasury press release sb0553.
* ``growth``: CBO's wage path for tips and overtime, CBO's population aged 65
  and over for the senior deduction, and a build-up of loan cohorts for car
  loans, because only loans made after 2024 qualify.
* ``marginal_value``: income tax saved per deducted dollar, from the
  repository's microsimulation, times the SOI share of returns that have any
  taxable income, averaged over Treasury's claimant income bands.

Part of each tax year's cost lands in the next fiscal year, in the proportion
JCT's estimate of the enacted law shows. No constant is fitted to a published
score of an extension.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .policies import PolicyType, TaxPolicy

DATA_DIR = Path(__file__).parent / "data_files" / "deductions"

CLAIMS_TAX_YEAR = 2025
#: The deductions are already law through this tax year (P.L. 119-21).
LAST_CURRENT_LAW_TAX_YEAR = 2028
WAGE_SERIES_VINTAGE = "cbo_feb_2026"

#: Commercial-bank rate on 60-month new-car loans, August 2026 (Federal Reserve
#: G.19, FRED RIFLPBCIANM60NM).
CAR_LOAN_ANNUAL_RATE = 0.0754
#: Average maturity of new-car loans at finance companies, months, September
#: 2026 (Federal Reserve G.20, FRED DTCTLVENMNM).
CAR_LOAN_TERM_MONTHS = 66.63

BANDS: tuple[str, ...] = ("under_100k", "100k_200k", "over_200k")
BAND_CEILINGS: dict[str, float] = {
    "under_100k": 100_000.0,
    "100k_200k": 200_000.0,
    "over_200k": float("inf"),
}


@dataclass(frozen=True)
class DeductionClaims:
    """Tax year 2025 claims of one deduction."""

    claimants_millions: float
    average_deduction_dollars: float
    band_shares: dict[str, float]
    next_fiscal_year_share: float

    @property
    def total_billions(self) -> float:
        return self.claimants_millions * self.average_deduction_dollars / 1_000.0


def _rows(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


@lru_cache(maxsize=1)
def load_claims() -> dict[str, DeductionClaims]:
    return {
        row["deduction"]: DeductionClaims(
            claimants_millions=float(row["claimants_millions"]),
            average_deduction_dollars=float(row["average_deduction_dollars"]),
            band_shares={
                "under_100k": float(row["share_under_100k"]),
                "100k_200k": float(row["share_100k_200k"]),
                "over_200k": float(row["share_over_200k"]),
            },
            next_fiscal_year_share=float(row["next_fiscal_year_share"]),
        )
        for row in _rows("claims_ty2025.csv")
    }


@lru_cache(maxsize=1)
def band_values() -> dict[str, dict[str, float]]:
    """Tax saved per claimed dollar, by deduction and claimant income band."""
    out: dict[str, dict[str, float]] = {}
    for row in _rows("marginal_values.csv"):
        out.setdefault(row["deduction"], {})[row["band"]] = float(
            row["microsim_value"]
        ) * float(row["share_with_taxable_income"])
    return out


def marginal_value(deduction: str) -> float:
    """Tax saved per claimed dollar, averaged over the claimant bands."""
    shares = load_claims()[deduction].band_shares
    values = band_values()[deduction]
    return sum(shares[band] * values[band] for band in BANDS)


def _index(path: dict[int, float], year: int) -> float:
    """``path[year] / path[2025]``, continued at the last growth rate."""
    last = max(path)
    if year <= last:
        level = path[year]
    else:
        level = path[last] * (path[last] / path[last - 1]) ** (year - last)
    return level / path[CLAIMS_TAX_YEAR]


@lru_cache(maxsize=1)
def _population_65_plus() -> dict[int, float]:
    return {int(r["year"]): float(r["people"]) for r in _rows("population_65_plus.csv")}


@lru_cache(maxsize=1)
def car_loan_interest_by_age() -> tuple[float, ...]:
    """Interest one year's loans pay in each calendar year of their life.

    Relative to the first calendar year, for level-payment loans made evenly
    through the year.
    """
    rate = CAR_LOAN_ANNUAL_RATE / 12.0
    payment = rate / (1.0 - (1.0 + rate) ** -CAR_LOAN_TERM_MONTHS)
    months = int(CAR_LOAN_TERM_MONTHS) + 1
    by_year = [0.0] * ((months + 12) // 12 + 1)
    for origination_month in range(12):
        balance = 1.0
        for month in range(months):
            interest = balance * rate
            # The first payment falls due a month after the loan is made.
            by_year[(origination_month + month + 1) // 12] += interest
            balance -= min(payment - interest, balance)
    return tuple(value / by_year[0] for value in by_year)


def claims_growth(deduction: str, tax_year: int) -> float:
    """Claims in ``tax_year`` over claims in tax year 2025."""
    if deduction == "car_loan":
        cohorts = car_loan_interest_by_age()
        return sum(cohorts[: tax_year - CLAIMS_TAX_YEAR + 1])
    if deduction == "senior":
        return _index(_population_65_plus(), tax_year)
    from .cbo_income_detail import series

    return _index(series(WAGE_SERIES_VINTAGE, "rev_iit_wages"), tax_year)


@dataclass
class TemporaryDeductionPolicy(TaxPolicy):
    """Keep one of the four deductions after it expires.

    ``start_year`` only opens the scoring window, as for every other preset.
    Tax years before 2029 cost nothing whatever it is set to, because the
    deduction is already law through 2028.
    """

    deduction: str = "tips"
    #: No separate response: the claims are observed, so take-up is already in
    #: them. Relabeling pay as tips or overtime is left out.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.deduction not in load_claims():
            raise ValueError(
                f"Unknown deduction {self.deduction!r}; expected one of {sorted(load_claims())}"
            )

    def tax_year_cost(self, tax_year: int) -> float:
        """Income tax given up on ``tax_year`` returns, $ billions."""
        if tax_year < max(self.start_year, LAST_CURRENT_LAW_TAX_YEAR + 1):
            return 0.0
        claims = load_claims()[self.deduction].total_billions
        growth = claims_growth(self.deduction, tax_year)
        return claims * growth * marginal_value(self.deduction)

    def fiscal_year_cost(self, year: int) -> float:
        """Revenue lost in fiscal ``year``: this tax year's part plus last year's tail."""
        later = load_claims()[self.deduction].next_fiscal_year_share
        return (1.0 - later) * self.tax_year_cost(year) + later * self.tax_year_cost(year - 1)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """First full tax year of the extension."""
        first = max(self.start_year, LAST_CURRENT_LAW_TAX_YEAR + 1)
        return -self.tax_year_cost(first)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return -self.fiscal_year_cost(int(year))


_NAMES: dict[str, tuple[str, str]] = {
    "tips": (
        "Keep No Tax on Tips After 2028",
        "Keep the deduction for qualified tips, up to $25,000, after 2028",
    ),
    "overtime": (
        "Keep No Tax on Overtime After 2028",
        "Keep the deduction for the premium part of overtime pay, up to $12,500 "
        "($25,000 for couples), after 2028",
    ),
    "senior": (
        "Keep the Senior Deduction After 2028",
        "Keep the $6,000 deduction per person aged 65 or over after 2028",
    ),
    "car_loan": (
        "Keep the Car-Loan Interest Deduction After 2028",
        "Keep the deduction for interest on loans for new US-assembled cars, up to "
        "$10,000, after 2028",
    ),
}


def create_keep_temporary_deduction(
    deduction: str, start_year: int = 2025
) -> TemporaryDeductionPolicy:
    """Keep ``tips``, ``overtime``, ``senior`` or ``car_loan`` after tax year 2028."""
    name, description = _NAMES.get(deduction, (deduction, deduction))
    return TemporaryDeductionPolicy(
        name=name,
        description=description,
        policy_type=PolicyType.TAX_DEDUCTION,
        start_year=start_year,
        duration_years=10,
        deduction=deduction,
    )
