"""
Deductions that people take beside the standard or the itemized one, return by return.

The 2025 law added five. Four end after 2028: for people of 65 and over, for tips, for
overtime and for the interest on car loans. The fifth is for the gifts of people who do not
itemize, from 2026. All of them lower today's tax, so a proposal that puts a limit on the
tax, or that raises the standard deduction, saves people less than it would without them.

The returns are those of :mod:`fiscal_model.salt_itemizers`.

* **People of 65 and over.** The law's own amounts.
* **Tips, overtime and car loans.** What people claimed for 2025, by three income bands
  (Treasury, the file of :mod:`fiscal_model.temporary_deductions`), with that module's
  growth. Within a band the claims are spread over the returns without an older person in
  proportion to income.
* **Gifts.** The same share of income for everybody who takes the standard deduction, up to
  the law's $1,000 or $2,000. The share is set so that the deduction costs what the Joint
  Committee on Taxation expects (:data:`GIFTS_COST`).

The module also has the part of the refundable credits that lowers the income tax, from the
IRS. When the tax falls, that part is paid out.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np

from .edition import current_edition
from .salt_itemizers import (
    GIFT_LIMITS,
    GIFT_RULES_FROM,
    STATUSES,
    Returns,
    by_group,
    class_floors,
    growth_since_2023,
    returns_of_2023,
)
from .temporary_deductions import (
    BAND_CEILINGS,
    BANDS,
    CLAIMS_TAX_YEAR,
    LAST_CURRENT_LAW_TAX_YEAR,
    claims_growth,
    load_claims,
)

_JOINT = STATUSES.index("joint")

#: 26 U.S.C. 151(d)(5)(C): the deduction for each person of 65 and over, and the income
#: above which it shrinks, by couples and others.
SENIOR_DEDUCTION = 6_000.0
SENIOR_PHASEOUT_RATE = 0.06
SENIOR_PHASEOUT_START = (150_000.0, 75_000.0)
#: The tax years of that deduction and of the ones for tips, overtime and car loans.
TEMPORARY_YEARS = range(CLAIMS_TAX_YEAR, LAST_CURRENT_LAW_TAX_YEAR + 1)
ON_PAY_AND_CARS = ("tips", "overtime", "car_loan")
#: Where the largest of these three, $25,000 of tips, has shrunk to nothing, by couples and
#: others: 26 U.S.C. 224(b). Fixed in dollars.
PAY_DEDUCTIONS_END = (550_000.0, 400_000.0)

#: What the deduction for the gifts of people who do not itemize costs in fiscal 2027, most of it on the income of 2026, in dollars.
#: Joint Committee on Taxation, JCX-35-25 (July 1, 2025), read on December 27, 2026 at
#: https://americansfortaxfairness.org/wp-content/uploads/x-35-25.pdf
GIFTS_COST = 7.791e9

_CREDITS_FILE = Path(__file__).parent / "data_files" / "irs_soi" / "table_3_3_2023.csv"


def for_each_older_person(
    year: int, income: np.ndarray, couple: np.ndarray
) -> np.ndarray | float:
    """The deduction for one person of 65 or more on a return with this ``income``."""
    if year not in TEMPORARY_YEARS:
        return 0.0
    start = np.where(couple, *SENIOR_PHASEOUT_START)
    reduced = SENIOR_DEDUCTION - SENIOR_PHASEOUT_RATE * np.maximum(income - start, 0.0)
    return np.asarray(np.maximum(reduced, 0.0))


def senior_deduction(
    year: int, income: np.ndarray, people: np.ndarray, joint: np.ndarray
) -> np.ndarray | float:
    """The deduction for ``people`` of 65 and over on each return."""
    if year not in TEMPORARY_YEARS:
        return 0.0
    return np.asarray(by_group(people) * for_each_older_person(year, income, by_group(joint)))


def claims_band(income_2025: np.ndarray, couple: np.ndarray) -> np.ndarray:
    """The band of Treasury's claims for each income of 2025, or -1 above the last income."""
    ceilings = [BAND_CEILINGS[band] for band in BANDS[:-1]]
    last = np.where(couple, *PAY_DEDUCTIONS_END)
    return np.where(income_2025 < last, np.searchsorted(ceilings, income_2025, side="right"), -1)


def claimed_by_band(year: int) -> list[float]:
    """What tips, overtime and car loans together take off in each band, in dollars."""
    claims = load_claims()
    return [
        sum(
            claims[kind].claimants_millions
            * 1e6
            * claims[kind].average_deduction_dollars
            * claims[kind].band_shares[band]
            * claims_growth(kind, year)
            for kind in ON_PAY_AND_CARS
        )
        for band in BANDS
    ]


def _band_of(who: Returns, edition: str) -> np.ndarray:
    growth, _ = growth_since_2023(edition, CLAIMS_TAX_YEAR)
    return claims_band(who.income * growth, by_group(who.status == _JOINT))


@lru_cache(maxsize=16)
def _pay_and_car_shares(year: int, edition: str, older: tuple[float, ...]) -> tuple[float, ...]:
    """What tips, overtime and car loans take off, as a share of income in each band."""
    who = returns_of_2023()
    income_growth, return_growth = growth_since_2023(edition, year)
    returns = who.count * return_growth / who.income.shape[1] * (1.0 - by_group(np.array(older)))
    income = np.broadcast_to(who.income * income_growth, np.broadcast(returns, who.income).shape)
    dollars = np.broadcast_to(returns, income.shape) * income
    bands = np.broadcast_to(_band_of(who, edition), income.shape)
    return tuple(
        float(claimed / dollars[bands == number].sum())
        for number, claimed in enumerate(claimed_by_band(year))
    )


def pay_and_car_deductions(year: int, who: Returns, older: np.ndarray) -> np.ndarray | float:
    """Tips, overtime and car loan interest on each return without an older person.

    ``older`` is the share of older people's returns in each group.
    """
    if year not in TEMPORARY_YEARS:
        return 0.0
    edition = current_edition()
    income_growth, _ = growth_since_2023(edition, year)
    # The last share, for the band -1, is that of the returns above the last income.
    shares = np.array([*_pay_and_car_shares(year, edition, tuple(map(float, older))), 0.0])
    return np.asarray(shares[_band_of(who, edition)] * who.income * income_growth)


def gifts_without_itemizing(
    year: int, income: np.ndarray, joint: np.ndarray, share: float
) -> np.ndarray | float:
    """The deduction for gifts of ``share`` of income, for who takes the standard deduction.

    It is for people who would not itemize anyway. Those who would give as itemizers do:
    ``WhoItemizes.gifts_beside`` of :mod:`fiscal_model.salt_itemizers`.
    """
    if year < GIFT_RULES_FROM or share <= 0.0:
        return 0.0
    return np.asarray(np.minimum(share * income, by_group(np.where(joint, *GIFT_LIMITS))))


@lru_cache(maxsize=1)
def refundable_share_by_class() -> tuple[float, ...]:
    """Refundable credits taken off the income tax, over the tax left after the child credit.

    One share for each income class of :func:`~fiscal_model.salt_itemizers.class_floors`,
    from IRS Table 3.3 for 2023. The child credit's own refundable part is not in it.
    """
    with _CREDITS_FILE.open(encoding="utf-8") as fh:
        rows = [[" ".join(cell.split()) for cell in row] for row in csv.reader(fh)]
    headings = rows[:3]

    def amount(row: list[str], level: int, heading: str) -> float:
        column = headings[level].index(heading) + 1
        return float(row[column].replace(",", "").lstrip("*").strip() or 0.0)

    shares: dict[float, float] = {}
    for row in rows[7:]:
        label = row[0]
        if not label.startswith("$"):
            if shares:
                break
            continue
        floor = float(label.split()[0].strip("$").replace(",", ""))
        child = amount(row, 2, "Nonrefundable child and other dependent tax credit")
        child_refundable = amount(
            row,
            2,
            "Refundable child tax credit or additional child tax credit used to offset "
            "income tax before credits",
        )
        refundable = amount(
            row, 1, "Refundable credits used to offset income tax before credits"
        )
        left = (
            amount(row, 0, "Income tax after credits")
            + amount(row, 1, "Total")
            - child
            - child_refundable
        )
        shares[floor] = (refundable - child_refundable) / left if left > 0.0 else 0.0
    return tuple(shares[floor] for floor in class_floors())
