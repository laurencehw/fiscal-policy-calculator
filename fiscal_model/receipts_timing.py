"""
When a tax year's money reaches the budget.

People owe income tax for a calendar year. Part of it is withheld or paid while the year
runs, and the rest is settled by April 15 of the next one. The government's fiscal year ends
on September 30. So a fiscal year holds part of its own tax year and the rest of the one
before.

The calculator works out tax years. The last step of a score, :func:`into_fiscal_years`,
moves the amounts to the fiscal years they arrive in. How much moves depends on what changes:

* **Rates, brackets and deductions that everybody has** change what is withheld, and 70% of
  a year arrives in its own fiscal year. For itemized deductions it is 60%, for a child
  credit claimed on the return 47%, and for the alternative minimum tax 10% in the first year
  of a change and 30% after it. These come from the Joint Committee on Taxation's table for
  the 2017 law. Most of that law ended after 2025, so its last amounts show how much of tax
  year 2025 arrives in fiscal 2026.
* **Capital gains and dividends:** 45%, from the Congressional Budget Office's table of taxes
  on gains by calendar year and by fiscal year.
* **Credits that are mostly refunded:** 10%, the Tax Policy Center's rule.
* **Gains taxed at death:** nothing, because the last return is due the next April.
* **A credit paid by the month:** nine months of twelve.
* **A tax on wages above or below the Social Security maximum:** 58% and 78%. Workers pass
  the maximum late in the year (:func:`fiscal_model.payroll.arrival_between`).

``planning/lanes/REVIEW_income_tax_timing.md`` has the sources and the checks, and
``planning/lanes/REVIEW_payroll_arrival.md`` those for the tax on wages.
"""

from __future__ import annotations

import csv
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np

_FOLDER = Path(__file__).resolve().parent / "data_files" / "receipts_timing"
#: The last tax year of the 2017 law's temporary parts.
_LAST_TAX_YEAR = 2025


@dataclass(frozen=True)
class Arrival:
    """How much of a tax year arrives in the fiscal year of the same number."""

    share: float
    #: The share in the first year of a change, where it differs.
    first: float | None = None

    def in_year(self, *, is_first: bool) -> float:
        return self.first if is_first and self.first is not None else self.share


class TimedPart(NamedTuple):
    """An amount of one tax year and the way it arrives."""

    arrival: Arrival
    static: float
    response: float
    #: The amount is a published cost for a fiscal year. It holds two tax years already, and
    #: a change that begins in January misses the older one, so only the first year is cut.
    by_fiscal_year: bool = False


def _table(name: str) -> list[dict[str, str]]:
    with (_FOLDER / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _amounts(row: str) -> dict[int, float]:
    """One row of the Joint Committee's table, by fiscal year."""
    found = next(line for line in _table("jcx_67_17_rows.csv") if line["row"] == row)
    return {int(name): float(value) for name, value in found.items() if name.isdigit()}


def late_share(after: float, last: float, before: float) -> float:
    """The share of a tax year that arrives in the next fiscal year, from how a part of a law ended.

    After its last tax year a part of the law leaves one more amount, the late share of that
    year, which is ``after``. The fiscal year before it, ``last``, holds the other share of the
    same tax year and the late share of the one before. ``before`` is the size of that earlier
    tax year over the last one.
    """
    ratio = after / last
    return ratio / (1.0 + ratio * (1.0 - before))


def share_in_own_year(row: str) -> float:
    """The share of a tax year that arrives in its own fiscal year, from how a row ended.

    The tax year before the last one is smaller by the growth of the row.
    """
    amounts = _amounts(row)
    after, last, before = (amounts[_LAST_TAX_YEAR + step] for step in (1, 0, -1))
    return round(1.0 - late_share(after, last, before / last), 2)


def share_in_first_year(row: str) -> float:
    """The same share in the first year of a change, from how a part began.

    The first two fiscal years hold the whole first tax year and the usual share of the
    second.
    """
    amounts = _amounts(row)
    first, second, third, fourth = (amounts[2018 + step] for step in range(4))
    tax_year = (first + second) / (1.0 + share_in_own_year(row) * fourth / third)
    return round(first / tax_year, 2)


def share_of_gains() -> float:
    """The share that fits the budget office's receipts from gains best.

    Receipts of a fiscal year are taken to be this share of its own calendar year's tax and
    the rest of the tax of the year before.
    """
    rows = _table("cbo_2006_gains.csv")
    owed = np.array([float(row["liabilities"]) for row in rows])
    paid = np.array([float(row["receipts"]) for row in rows])
    change = np.diff(owed)
    return round(float((paid[1:] - owed[:-1]) @ change / (change @ change)), 2)


#: Rates, brackets, the standard deduction and a limit on the tax. The rows for the rates,
#: the standard deduction and the personal exemptions all give 70%.
RATES = Arrival(share_in_own_year("A.1"))
ITEMIZED_DEDUCTIONS = Arrival(share_in_own_year("D.1"))
BUSINESS_DEDUCTION = Arrival(share_in_own_year("B.1"))
CHILD_CREDIT = Arrival(share_in_own_year("C.1"))
MINIMUM_TAX = Arrival(share_in_own_year("G"), first=share_in_first_year("G"))
GAINS = Arrival(share_of_gains())
#: The Tax Policy Center's methodology for estimates outside its model: 10% and 90%.
REFUNDED_CREDIT = Arrival(0.10)
#: IRS Publication 559 (2025), p. 5: the final return is due on April 15 of the next year.
GAINS_AT_DEATH = Arrival(0.0)
#: January to September, of a credit paid in every month of a calendar year.
PAID_MONTHLY = Arrival(9 / 12)


def into_fiscal_years(
    parts: Sequence[Sequence[TimedPart]], *, in_force_before: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """``(static effect, response)`` by fiscal year, from the parts of each tax year.

    ``parts`` has one entry for each year of the window, empty where nothing changes. The
    first year of the change is the first one with an amount. What arrives after the window
    is outside the score. With ``in_force_before`` the change was law the year before the
    window too, and that year is taken to be as large as the first.
    """
    fiscal = np.zeros((2, len(parts) + 1))
    started = in_force_before
    for index, of_year in enumerate(parts):
        for part in of_year:
            amounts = np.array([part.static, part.response])
            share = part.arrival.in_year(is_first=not started)
            if part.by_fiscal_year:
                fiscal[:, index] += amounts * (1.0 if started else share)
                continue
            fiscal[:, index] += share * amounts
            fiscal[:, index + 1] += (1.0 - share) * amounts
            if index == 0 and in_force_before:
                fiscal[:, 0] += (1.0 - share) * amounts
        started = started or any(part.static or part.response for part in of_year)
    return fiscal[0, :-1], fiscal[1, :-1]


class EarlySales(NamedTuple):
    """Sales that people make in the year before the tax on gains changes, instead of the year after.

    Before a higher rate they sell early, and the first-year part of the response of gains
    takes those sales out of the first year. Here is the tax on them, at the old rate and in
    the year before. Before a lower rate they wait, and that year loses the tax.
    """

    #: The scored year in which the change starts, counted from 0. It can be the first one, and
    #: then the sales are made before the window.
    start: int
    #: What the year before gains, $ billions. Negative before a lower rate.
    tax: float

    def by_fiscal_year(self, years: int) -> np.ndarray:
        """What it adds to the receipts of each scored fiscal year."""
        money = np.zeros(years)
        if self.start > 0:
            money[self.start - 1] = GAINS.share * self.tax
        money[self.start] = (1.0 - GAINS.share) * self.tax
        return money


class TaxYears(NamedTuple):
    """A score by tax year, before its money is counted in the fiscal years it arrives in."""

    #: The change in what people owe before anyone responds, and the response. $ billions.
    static: np.ndarray
    response: np.ndarray
    #: The same amounts by when they arrive, for each year of the window.
    parts: list[tuple[TimedPart, ...]]
    #: The change was law in the year before the window too.
    in_force_before: bool
    #: The tax on sales made a year early, which is in none of the parts.
    early_sales: EarlySales | None = None

    def fiscal_years(
        self, wanted: Callable[[TimedPart], bool] = lambda part: True
    ) -> tuple[np.ndarray, np.ndarray]:
        """``(static effect, response)`` by fiscal year, of the ``wanted`` parts.

        The tax on early sales is part of the response on gains, and makes it smaller.
        """
        kept = [[part for part in of_year if wanted(part)] for of_year in self.parts]
        static, response = into_fiscal_years(kept, in_force_before=self.in_force_before)
        early = self.early_sales
        if early is not None and wanted(TimedPart(GAINS, 0.0, -early.tax)):
            response = response - early.by_fiscal_year(len(response))
        return static, response

    def tax_on_early_sales(self) -> float:
        """The tax on early sales that arrives in the scored fiscal years. $ billions."""
        if self.early_sales is None:
            return 0.0
        return float(self.early_sales.by_fiscal_year(len(self.parts)).sum())

    def scaled(self, factors: np.ndarray) -> TaxYears:
        """The same change with every tax year multiplied by its own factor."""
        parts = [
            tuple(
                part._replace(static=part.static * factor, response=part.response * factor)
                for part in of_year
            )
            for of_year, factor in zip(self.parts, factors, strict=True)
        ]
        early = self.early_sales
        if early is not None:
            early = early._replace(tax=early.tax * float(factors[early.start]))
        return self._replace(
            static=self.static * factors,
            response=self.response * factors,
            parts=parts,
            early_sales=early,
        )


def is_on_gains(part: TimedPart) -> bool:
    """Whether a part is tax on capital gains, which a surtax has beside other income."""
    return part.arrival == GAINS


def is_at_death(part: TimedPart) -> bool:
    """Whether a part is tax on gains that are taxed when their owner dies."""
    return part.arrival == GAINS_AT_DEATH


__all__ = [
    "BUSINESS_DEDUCTION",
    "CHILD_CREDIT",
    "GAINS",
    "GAINS_AT_DEATH",
    "ITEMIZED_DEDUCTIONS",
    "MINIMUM_TAX",
    "PAID_MONTHLY",
    "RATES",
    "REFUNDED_CREDIT",
    "Arrival",
    "EarlySales",
    "TaxYears",
    "TimedPart",
    "into_fiscal_years",
    "is_at_death",
    "is_on_gains",
    "share_in_first_year",
    "share_in_own_year",
    "share_of_gains",
]
