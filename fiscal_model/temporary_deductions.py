"""
Keeping P.L. 119-21's four temporary deductions after tax year 2028.

The July 2025 law lets filers deduct qualified tips, the premium part of overtime pay, $6,000 for
each person of 65 and over, and the interest on loans for new US-assembled cars, for tax years 2025
to 2028. This module prices keeping each one, family by family, on the people, the incomes and the
law of every year (:mod:`fiscal_model.microsim.year_law`). The plan is
``planning/lanes/REVIEW_temporary_deductions.md``.

* **People of 65 and over** deduct what the law gives them. Every year's cost is raised by what the
  Treasury counted for 2025 over what the household file has for that year.
* **Tips, overtime and car loans** are not on the household file. For 2025 it gets the Treasury's
  number of claims in each of three bands of income, and its average. Within a band every return
  that could claim has the same chance, and every claimant the same amount. Later the same returns
  claim. Before the law's income limits tips and overtime grow with CBO's wages. Car loans build up,
  because only loans made after 2024 count, and a later loan is larger by the rise in prices.
* **The law's amounts** stay in dollars, so its income limits take more away as incomes rise.

A year costs the tax of every family without the deduction less its tax with it, credits
included. Part of a tax year is paid in the next fiscal year, in the proportion that the Joint
Committee's estimate of the law shows. No constant is fitted to a published score of an extension.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from .cbo_tax_parameters import CPI_U, parameter, years_available
from .edition import current_edition
from .policies import PolicyType
from .receipts_timing import Arrival, TimedPart
from .yearly_policy import YearlyTaxPolicy

DATA_DIR = Path(__file__).parent / "data_files" / "deductions"

CLAIMS_TAX_YEAR = 2025
#: The deductions are already law through this tax year (P.L. 119-21).
LAST_CURRENT_LAW_TAX_YEAR = 2028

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


class IncomeLimit(NamedTuple):
    """The income above which a deduction shrinks, and how fast. The law fixes both in dollars."""

    couple: float
    other: float
    #: What each $1,000 above the limit takes off.
    off_per_1000: float
    #: Whether a part of $1,000 counts as a whole one.
    rounds_up: bool = False

    def left_of(self, amount: float, income: np.ndarray, couple: np.ndarray) -> np.ndarray:
        """What remains of ``amount`` at each ``income``."""
        above = np.maximum(income - np.where(couple, self.couple, self.other), 0.0) / 1_000.0
        steps = np.ceil(above) if self.rounds_up else np.floor(above)
        return np.asarray(np.maximum(amount - self.off_per_1000 * steps, 0.0))


#: 26 U.S.C. 224(b), 225(b) and 163(h)(4)(C), read on January 1, 2027. The law also has a largest
#: amount for each. The average claim is far below it, so it plays no part here.
INCOME_LIMITS: dict[str, IncomeLimit] = {
    "tips": IncomeLimit(300_000.0, 150_000.0, 100.0),
    "overtime": IncomeLimit(300_000.0, 150_000.0, 100.0),
    "car_loan": IncomeLimit(200_000.0, 100_000.0, 200.0, rounds_up=True),
}
#: The least pay on a return for each dollar it deducts. Tips are part of pay. The deduction for
#: overtime is the extra half of time-and-a-half pay, a third of it.
LEAST_PAY: dict[str, float] = {"tips": 1.0, "overtime": 3.0, "car_loan": 0.0}
#: These need a Social Security number on the return, and the one for car loans does not.
NEED_A_NUMBER = ("tips", "overtime", "senior")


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


def _index(path: dict[int, float], year: int) -> float:
    """``path[year] / path[2025]``, continued at the last growth rate."""
    last = max(path)
    if year <= last:
        level = path[year]
    else:
        level = path[last] * (path[last] / path[last - 1]) ** (year - last)
    return level / path[CLAIMS_TAX_YEAR]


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


def _consumer_prices(edition: str) -> dict[int, float]:
    """CPI-U by calendar year. CBO's table goes by tax year, and the value of one is the average of
    the 12 months to August of the year before it."""
    return {year - 1: parameter(edition, CPI_U, year) for year in years_available(edition)}


def car_loans_by_age(tax_year: int) -> list[float]:
    """The interest in ``tax_year`` on the loans of each year since 2025, the newest first.

    Relative to the interest in 2025 on the loans of 2025. Each year has as many new loans, and a
    loan is larger by the rise in consumer prices.
    """
    prices = _consumer_prices(current_edition())
    return [
        interest * _index(prices, tax_year - age)
        for age, interest in enumerate(car_loan_interest_by_age())
        if tax_year - age >= CLAIMS_TAX_YEAR
    ]


def claims_growth(deduction: str, tax_year: int) -> float:
    """Tips, overtime or car loan interest in ``tax_year`` over that of 2025.

    This is before the law's income limits take more of it away. The deduction for older people has
    no growth of its own, because the law gives its amount.
    """
    if deduction == "car_loan":
        return sum(car_loans_by_age(tax_year))
    from .cbo_income_detail import series

    return _index(series(current_edition(), "rev_iit_wages"), tax_year)


# --- family by family -------------------------------------------------------------------------


class _Returns(NamedTuple):
    """The household file in one year. Its families keep their order from year to year."""

    families: pd.DataFrame
    filed: np.ndarray
    income: np.ndarray
    couple: np.ndarray
    #: Whether the filer has a Social Security number.
    number: np.ndarray


def _returns_in(year: int) -> _Returns:
    from .microsim.year_law import households_in

    families = households_in(year)
    return _Returns(
        families,
        families["filing_weight"].to_numpy(dtype=float),
        families["agi"].to_numpy(dtype=float),
        families["married"].to_numpy() == 1,
        families["filer_without_number"].to_numpy() == 0,
    )


class _Claims(NamedTuple):
    """Who claims tips, overtime or car loan interest, from the Treasury's counts for 2025."""

    #: The part of each family's returns that claims.
    chance: np.ndarray
    #: What every claimant has in 2025, before the income limit.
    amount: float
    #: How many returns claim.
    returns: float


@lru_cache(maxsize=8)
def _claims_of_2025(edition: str, deduction: str) -> _Claims:
    """The Treasury's claims on the household file of ``edition``, which is the one in use.

    Within a band every return that could claim has the same chance. The amount is the one that
    leaves the Treasury's average after the income limit.
    """
    claims, limit = load_claims()[deduction], INCOME_LIMITS[deduction]
    who = _returns_in(CLAIMS_TAX_YEAR)
    average = claims.average_deduction_dollars
    pay = who.families["wages"].to_numpy(dtype=float)
    could = (pay > 0.0) & (pay >= LEAST_PAY[deduction] * average)
    if deduction in NEED_A_NUMBER:
        could &= who.number
    band = np.searchsorted([BAND_CEILINGS[name] for name in BANDS[:-1]], who.income, side="right")
    counted = claims.claimants_millions * 1e6 * np.array([claims.band_shares[b] for b in BANDS])
    amount = average
    for _ in range(100):
        left = limit.left_of(amount, who.income, who.couple)
        claiming = could & (left > 0.0)
        there = np.bincount(band[claiming], weights=who.filed[claiming], minlength=len(BANDS))
        chance = np.where(claiming, (counted / there)[band], 0.0)
        found = float((who.filed * chance * left).sum() / counted.sum())
        if abs(found / average - 1.0) < 1e-9:
            return _Claims(chance, amount, float(counted.sum()))
        amount *= average / found
    raise ValueError(f"no amount gives the Treasury's average claim for {deduction}")


def _for_older_people(who: _Returns) -> np.ndarray:
    """What the law lets each return deduct for its people of 65 and over."""
    from .additional_deductions import for_each_older_person

    older = who.families[["age_head", "age_spouse"]].to_numpy(dtype=float) >= 65
    people = older[:, 0].astype(float) + (who.couple & older[:, 1])
    each = for_each_older_person(CLAIMS_TAX_YEAR, who.income, who.couple)
    return np.asarray(people * each * who.number)


@lru_cache(maxsize=2)
def older_people_counted(edition: str) -> float:
    """What the Treasury counted for older people in 2025 over what the household file has."""
    who = _returns_in(CLAIMS_TAX_YEAR)
    on_file = float((who.filed * _for_older_people(who)).sum()) / 1e9
    return load_claims()["senior"].total_billions / on_file


class TaxYear(NamedTuple):
    """One tax year of a kept deduction, family by family."""

    families: pd.DataFrame
    #: The returns that claim it.
    claiming: np.ndarray
    #: What a claim takes off income, in dollars, and what it takes off the tax.
    deducted: np.ndarray
    saved: np.ndarray

    def claims(self) -> float:
        """All that is deducted, in $ billions."""
        return float((self.claiming * self.deducted).sum()) / 1e9

    def cost(self) -> float:
        """$ billions."""
        return float((self.claiming * self.saved).sum()) / 1e9


def _saved(year: int, families: pd.DataFrame, amounts: Sequence[np.ndarray]) -> np.ndarray:
    """What each of ``amounts`` takes off a family's tax under the law of ``year``, on average."""
    from .microsim.year_law import calculator_in

    law = calculator_in(year)
    without = law.calculate(families)["final_tax"].to_numpy(dtype=float)
    beside = families["deductions_beside"].to_numpy(dtype=float)
    less = [
        without - law.calculate(families.assign(deductions_beside=beside + amount))["final_tax"]
        for amount in amounts
    ]
    return np.asarray(np.mean(less, axis=0))


def in_tax_year(deduction: str, year: int) -> TaxYear:
    """What keeping ``deduction`` is worth to each family in ``year``, a year after 2028."""
    edition = current_edition()
    who = _returns_in(year)
    if deduction == "senior":
        amount, counted = _for_older_people(who), older_people_counted(edition)
        claiming = np.where(amount > 0.0, who.filed, 0.0)
        saved = _saved(year, who.families, [amount])
        return TaxYear(who.families, claiming, amount * counted, saved * counted)
    chance, amount_2025, claimed_2025 = _claims_of_2025(edition, deduction)
    claiming = who.filed * chance
    # More returns share the same money.
    each = amount_2025 * claimed_2025 / claiming.sum()
    limit = INCOME_LIMITS[deduction]
    growth = car_loans_by_age(year) if deduction == "car_loan" else [claims_growth(deduction, year)]
    # A claim is for a loan of one age, and there are as many of each.
    amounts = [limit.left_of(each * times, who.income, who.couple) for times in growth]
    saved = _saved(year, who.families, amounts)
    return TaxYear(who.families, claiming * len(growth), np.mean(amounts, axis=0), saved)


@lru_cache(maxsize=256)
def _cost(edition: str, deduction: str, year: int) -> float:
    """``edition`` is the one in use. Incomes, prices and brackets come from it."""
    return in_tax_year(deduction, year).cost()


@dataclass
class TemporaryDeductionPolicy(YearlyTaxPolicy):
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

    def first_tax_year(self) -> int:
        """The first tax year in which the deduction is not law already."""
        return max(self.start_year, LAST_CURRENT_LAW_TAX_YEAR + 1)

    def in_tax_year(self, year: int) -> TimedPart:
        cost = _cost(current_edition(), self.deduction, year) if year >= self.first_tax_year() else 0.0
        later = load_claims()[self.deduction].next_fiscal_year_share
        return TimedPart(Arrival(1.0 - later), -cost, 0.0)

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """First full tax year of the extension."""
        return self.in_tax_year(self.first_tax_year()).static

    def changes_by_family(self, year: int) -> pd.DataFrame:
        """Each family's income, weight and change in tax in ``year``.

        A family that could claim is here twice, for those who do and those who do not. The
        returns that dependents file for themselves are left out, as in every table of families.
        """
        families, claiming, _, saved = in_tax_year(self.deduction, year)
        income = families["agi"].to_numpy(dtype=float)
        weight = families["weight"].to_numpy(dtype=float)
        own = families["claimed"].to_numpy() == 0
        return pd.DataFrame(
            {
                "agi": np.tile(income, 2),
                "weight": np.concatenate([claiming, np.maximum(weight - claiming, 0.0)]),
                "tax_change": np.concatenate([-saved, np.zeros(len(saved))]),
            }
        )[np.tile(own, 2)]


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
