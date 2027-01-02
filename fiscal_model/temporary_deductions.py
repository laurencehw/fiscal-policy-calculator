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
  number of claims in each of three bands of income, and its average. Later the same returns claim.
* **Within a band** the chance of tips and overtime, and their share of pay, go by the place of each
  earner's pay among all workers (``scripts/build_tips_overtime_by_pay.py``, and the plan
  ``planning/lanes/REVIEW_who_claims_tips_and_overtime.md``). For car loans every return has the
  same chance, and every claim the same amount.
* **Growth.** Before the law's income limits tips and overtime grow with CBO's wages. Car loans
  build up, because only loans made after 2024 count. Every year has as many new loans, and a later
  loan is larger by the rise in prices.
* **The law's amounts** stay in dollars, so its income limits take more away as incomes rise.

A year costs the tax of every family without the deduction less its tax with it, credits
included. Part of a tax year is paid in the next fiscal year, and how the Joint Committee's estimate
of the law ends shows how much. No constant is fitted to a published score of an extension.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from .cbo_tax_parameters import CPI_U, parameter, years_available
from .edition import current_edition
from .policies import PolicyType
from .receipts_timing import Arrival, TimedPart, late_share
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


class Limits(NamedTuple):
    """The largest deduction, and the income above which it shrinks. The law has them in dollars."""

    #: The largest deduction for a couple and for others.
    most: tuple[float, float]
    #: The income above which it shrinks, for a couple and for others.
    income: tuple[float, float]
    #: What each $1,000 above that income takes off.
    off_per_1000: float
    #: Whether a part of $1,000 counts as a whole one.
    rounds_up: bool = False

    def left_of(
        self, amount: float | np.ndarray, income: np.ndarray, couple: np.ndarray
    ) -> np.ndarray:
        """What can be deducted of ``amount`` at each ``income``."""
        above = np.maximum(income - np.where(couple, *self.income), 0.0) / 1_000.0
        steps = np.ceil(above) if self.rounds_up else np.floor(above)
        allowed = np.minimum(amount, np.where(couple, *self.most))
        left = allowed - self.off_per_1000 * steps
        # Less than a cent is what rounding leaves where the income limit takes all of it.
        return np.where(left >= 0.01, left, 0.0)


#: 26 U.S.C. 224(b), 225(b) and 163(h)(4), read on January 1, 2027.
LIMITS: dict[str, Limits] = {
    "tips": Limits((25_000.0, 25_000.0), (300_000.0, 150_000.0), 100.0),
    "overtime": Limits((25_000.0, 12_500.0), (300_000.0, 150_000.0), 100.0),
    "car_loan": Limits((10_000.0, 10_000.0), (200_000.0, 100_000.0), 200.0, rounds_up=True),
}
#: The least pay for each dollar deducted. Tips are part of pay. The deduction for overtime is the
#: extra half of time-and-a-half pay, a third of it. A car loan needs no pay.
LEAST_PAY: dict[str, float] = {"tips": 1.0, "overtime": 3.0}
#: These need a Social Security number on the return, and the one for car loans does not.
NEED_A_NUMBER = ("tips", "overtime", "senior")


@dataclass(frozen=True)
class DeductionClaims:
    """Tax year 2025 claims of one deduction."""

    claimants_millions: float
    average_deduction_dollars: float
    band_shares: dict[str, float]
    #: What the Joint Committee's estimate of the law has for fiscal 2028 and 2029, $ millions.
    #: It has no line for older people.
    last_fiscal_years: tuple[float, float] | None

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
            last_fiscal_years=(
                (float(row["jct_fy2028"]), float(row["jct_fy2029"])) if row["jct_fy2029"] else None
            ),
        )
        for row in _rows("claims_ty2025.csv")
    }


class ByPay(NamedTuple):
    """Tips or overtime in each of 20 groups of workers of the same size, the lowest paid first."""

    #: How common it is. Only the proportions between the groups count.
    chance: np.ndarray
    #: What those who have it could deduct, over their pay. Here too only the proportions count.
    share_of_pay: np.ndarray


@lru_cache(maxsize=2)
def load_by_pay(deduction: str) -> ByPay:
    """``tips`` or ``overtime``. No share is larger than the pay allows (:data:`LEAST_PAY`)."""
    rows = _rows("tips_overtime_by_pay_2025.csv")
    return ByPay(
        np.array([float(row[deduction]) for row in rows]),
        np.minimum(
            [float(row[f"{deduction}_of_pay"]) for row in rows], 1.0 / LEAST_PAY[deduction]
        ),
    )


def _index(path: dict[int, float], year: int) -> float:
    """``path[year] / path[2025]``, continued at the last growth rate."""
    last = max(path)
    if year <= last:
        level = path[year]
    else:
        level = path[last] * (path[last] / path[last - 1]) ** (year - last)
    return level / path[CLAIMS_TAX_YEAR]


class Loans(NamedTuple):
    """One year's new car loans in some calendar year, relative to those of 2025 in 2025."""

    #: How many cost interest in that year.
    number: float
    #: The interest on each.
    interest: float


@lru_cache(maxsize=1)
def one_years_loans() -> tuple[Loans, ...]:
    """The loans made in 2025, in each calendar year of their life.

    They have level payments and are made evenly through the year. Those of December cost
    nothing before January.
    """
    rate = CAR_LOAN_ANNUAL_RATE / 12.0
    payment = rate / (1.0 - (1.0 + rate) ** -CAR_LOAN_TERM_MONTHS)
    months = int(CAR_LOAN_TERM_MONTHS) + 1
    paid = np.zeros((12, (months + 12) // 12 + 1))
    for month_made in range(12):
        balance = 1.0
        for month in range(months):
            interest = balance * rate
            # The first payment falls due a month after the loan is made.
            paid[month_made, (month_made + month + 1) // 12] += interest
            balance -= min(payment - interest, balance)
    number = (paid > 0.0).sum(axis=0)
    each = paid.sum(axis=0) / number
    return tuple(
        Loans(float(count / number[0]), float(interest / each[0]))
        for count, interest in zip(number, each, strict=True)
    )


def _consumer_prices(edition: str) -> dict[int, float]:
    """CPI-U by calendar year. CBO's table goes by tax year, and the value of one is the average of
    the 12 months to August of the year before it."""
    return {year - 1: parameter(edition, CPI_U, year) for year in years_available(edition)}


def car_loans_in(tax_year: int) -> list[Loans]:
    """The loans of each year since 2025 in ``tax_year``, the newest first.

    Each year has as many new loans as 2025, and a loan is larger by the rise in consumer prices.
    """
    prices = _consumer_prices(current_edition())
    return [
        Loans(loans.number, loans.interest * _index(prices, tax_year - age))
        for age, loans in enumerate(one_years_loans())
        if tax_year - age >= CLAIMS_TAX_YEAR
    ]


def claims_growth(deduction: str, tax_year: int) -> float:
    """Tips, overtime or car loan interest in ``tax_year`` over that of 2025.

    This is before the law's income limits take more of it away. The deduction for older people has
    no growth of its own, because the law gives its amount.
    """
    if deduction == "car_loan":
        return sum(loans.number * loans.interest for loans in car_loans_in(tax_year))
    from .cbo_income_detail import series

    return _index(series(current_edition(), "rev_iit_wages"), tax_year)


def _last_tax_year(deduction: str) -> tuple[float, float]:
    """The last tax year in the Joint Committee's estimate, $ millions: all of it, and the part
    that arrives in the next fiscal year.

    The growth from the tax year before is the calculator's own. The committee's amounts for the
    fiscal years before 2028 still hold the late start of 2025.
    """
    found = load_claims()[deduction].last_fiscal_years
    if found is None:
        raise ValueError(f"the Joint Committee's estimate has no line for {deduction}")
    last, after = found
    year = LAST_CURRENT_LAW_TAX_YEAR
    before = claims_growth(deduction, year - 1) / claims_growth(deduction, year)
    return after / late_share(after, last, before), after


@lru_cache(maxsize=8)
def arrival(edition: str, deduction: str) -> Arrival:
    """How a tax year of ``deduction`` arrives. ``edition`` is the one in use.

    Older people get the share of the other three together.
    """
    own_line = [name for name, claims in load_claims().items() if claims.last_fiscal_years]
    used = [deduction] if deduction in own_line else own_line
    ends = [_last_tax_year(name) for name in used]
    return Arrival(round(1.0 - sum(late for _, late in ends) / sum(all_ for all_, _ in ends), 2))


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
    #: What they have in 2025, before the law's limits.
    amount: np.ndarray
    #: How many returns claim.
    returns: float


class _Claimants(NamedTuple):
    """Who on each return could claim, one row for each person. Only the proportions count."""

    chance: np.ndarray
    amount: np.ndarray


def _by_pay(who: _Returns, deduction: str) -> _Claimants:
    """The filer and the spouse, each with the figures of the workers who have the same place by pay."""
    families = who.families
    spouse = families["wages_spouse"].to_numpy(dtype=float)
    wages = np.array([families["wages"].to_numpy(dtype=float) - spouse, spouse])
    people = np.broadcast_to(families["weight"].to_numpy(dtype=float), wages.shape)
    at_work = wages > 0.0
    found = load_by_pay(deduction)

    order = np.argsort(wages[at_work], kind="stable")
    count = people[at_work][order]
    below = (np.cumsum(count) - count / 2.0) / count.sum()
    groups = len(found.chance)
    starts = wages[at_work][order][np.searchsorted(below, np.arange(1, groups) / groups)]

    pay = wages.copy()
    if deduction == "tips":
        # Tips count in a business of one's own as well, 26 U.S.C. 224(c). It is taken to be the
        # filer's.
        pay[0] += np.maximum(families["self_employment"].to_numpy(dtype=float), 0.0)
    group = np.searchsorted(starts, pay, side="right")
    return _Claimants(
        np.where(pay > 0.0, found.chance[group], 0.0), found.share_of_pay[group] * pay
    )


@lru_cache(maxsize=8)
def _claims_of_2025(edition: str, deduction: str) -> _Claims:
    """The Treasury's claims on the household file of ``edition``, which is the one in use.

    One number for each band brings the claims to the Treasury's, and one for all amounts brings
    the average there, after the law's limits. Each person on a return can claim, whether the other
    one does or not.
    """
    claims, limits = load_claims()[deduction], LIMITS[deduction]
    who = _returns_in(CLAIMS_TAX_YEAR)
    average = claims.average_deduction_dollars
    everybody = np.ones((1, len(who.income)))
    could = (
        _by_pay(who, deduction)
        if deduction in LEAST_PAY
        else _Claimants(everybody, average * everybody)
    )
    allowed = who.number if deduction in NEED_A_NUMBER else np.ones(len(who.income), dtype=bool)
    band = np.searchsorted([BAND_CEILINGS[name] for name in BANDS[:-1]], who.income, side="right")
    counted = claims.claimants_millions * 1e6 * np.array([claims.band_shares[b] for b in BANDS])

    def with_amounts(scale: float) -> tuple[_Claims, float]:
        """The Treasury's number of claims with all amounts times ``scale``, and the average."""
        times = np.ones(len(BANDS))
        for _ in range(200):
            each = np.minimum(times[band] * could.chance, 1.0)
            chance = 1.0 - (1.0 - each).prod(axis=0)
            amount = np.zeros_like(chance)
            np.divide((each * could.amount).sum(axis=0), chance, out=amount, where=chance > 0.0)
            left = limits.left_of(scale * amount, who.income, who.couple)
            chance = np.where(allowed & (left > 0.0), chance, 0.0)
            there = np.bincount(band, weights=who.filed * chance, minlength=len(BANDS))
            if np.abs(there / counted - 1.0).max() < 1e-12:
                found = float((who.filed * chance * left).sum() / there.sum())
                return _Claims(chance, scale * amount, float(there.sum())), found
            times = times * counted / there
        raise ValueError(f"the household file has no room for the claims for {deduction}")

    scale = 1.0
    for _ in range(100):
        everyones, found = with_amounts(scale)
        if abs(found / average - 1.0) < 1e-9:
            return everyones
        scale *= average / found
    raise ValueError(f"no amounts give the Treasury's average claim for {deduction}")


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
    """One tax year of a kept deduction, family by family.

    The arrays have a column for each family. They have one row, and for car loans one for each
    year in which loans were made, because a claim is for one loan.
    """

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


def _saved(year: int, families: pd.DataFrame, amounts: np.ndarray) -> np.ndarray:
    """What each row of ``amounts`` takes off the families' tax under the law of ``year``."""
    from .microsim.year_law import calculator_in

    law = calculator_in(year)
    without = law.calculate(families)["final_tax"].to_numpy(dtype=float)
    beside = families["deductions_beside"].to_numpy(dtype=float)
    return np.array(
        [
            without - law.calculate(families.assign(deductions_beside=beside + row))["final_tax"]
            for row in amounts
        ]
    )


def in_tax_year(deduction: str, year: int) -> TaxYear:
    """What keeping ``deduction`` is worth to each family in ``year``, a year after 2028.

    Before 2029 only the claims mean something, because today's law has the deduction already.
    """
    edition = current_edition()
    who = _returns_in(year)
    if deduction == "senior":
        allowed, counted = _for_older_people(who)[np.newaxis], older_people_counted(edition)
        claiming = np.where(allowed > 0.0, who.filed, 0.0)
        saved = _saved(year, who.families, allowed)
        return TaxYear(who.families, claiming, allowed * counted, saved * counted)
    chance, amount_2025, claimed_2025 = _claims_of_2025(edition, deduction)
    same_returns = who.filed * chance
    times = same_returns.sum() / claimed_2025
    # More returns share the same tips and overtime. Car loans are as many every year.
    of_2025 = (
        car_loans_in(year)
        if deduction == "car_loan"
        else [Loans(times, claims_growth(deduction, year) / times)]
    )
    limits = LIMITS[deduction]
    deducted = np.array(
        [limits.left_of(amount_2025 * each, who.income, who.couple) for _, each in of_2025]
    )
    claims = np.array([[number / times] for number, _ in of_2025]) * same_returns
    return TaxYear(who.families, claims, deducted, _saved(year, who.families, deducted))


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

    def is_active(self, year: int) -> bool:
        return super().is_active(year) and year >= self.first_tax_year()

    def in_tax_year(self, year: int) -> TimedPart:
        edition = current_edition()
        cost = _cost(edition, self.deduction, year) if year >= self.first_tax_year() else 0.0
        return TimedPart(arrival(edition, self.deduction), -cost, 0.0)

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """First full tax year of the extension."""
        return self.in_tax_year(self.first_tax_year()).static

    def changes_by_family(self, year: int) -> pd.DataFrame:
        """Each family's income, weight and change in tax in ``year``.

        A family is here once for each claim it can have and once more for those without one. The
        returns that dependents file for themselves are left out, as in every table of families.
        """
        families, claiming, _, saved = in_tax_year(self.deduction, year)
        weight = families["weight"].to_numpy(dtype=float)
        without = np.maximum(weight - claiming.sum(axis=0), 0.0)
        times = len(claiming) + 1
        return pd.DataFrame(
            {
                "agi": np.tile(families["agi"].to_numpy(dtype=float), times),
                "weight": np.vstack([claiming, without]).ravel(),
                "tax_change": np.vstack([-saved, np.zeros(len(weight))]).ravel(),
            }
        )[np.tile(families["claimed"].to_numpy() == 0, times)]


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
