"""What the income of a class consists of, in the IRS's count and in the household file.

The IRS says how much of each kind of income a class has (Table 1.4) and how much of it was taxed
at the lower rates on long-term gains and dividends (Table 3.5). The household file takes both
from here, class by class.

**The kinds as shares of a class's income.** The kinds of Table 1.4 add up to a little more or
less than the income of a class, because a few lines of the tax form and the adjustments are in
none of them. So each kind counts with its share, and together they are the whole income.

**Gains that are taxed like wages.** The rates of 0%, 15% and 20% do not reach all net gains. What
they reach, less the qualified dividends, is 78% to 89% of net gains in every class from $50,000
up. The rest is gains on things held for a year or less, gains with a limit of 25% or 28% of their
own, and gains that deductions use up. Below $50,000 deductions use up most gains before any rate
applies to them, so there the share is that of the class from $50,000 to $75,000.

Plan: ``planning/lanes/REVIEW_income_mix.md``.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

import numpy as np
import pandas as pd

from fiscal_model import income_classes

#: The file's columns for each of the IRS's kinds of income. What they leave of a return's income
#: is the taxed part of its Social Security.
COLUMNS = {
    "wages": ("wages", "unemployment"),
    "business": ("self_employment", "other_income"),
    "interest": ("interest_income",),
    "qualified_dividends": ("dividend_income",),
    "capital_gains": ("capital_gains",),
    "pensions": ("retirement_income",),
}

#: From this income up the share of gains at the lower rates is that of the class.
SHARE_OF_GAINS_FROM = 50_000.0

#: The part of Social Security that is taxed at the incomes of the added records.
TAXED_PART_OF_BENEFITS = 0.85


class IncomeMix(NamedTuple):
    """The IRS's classes of income in one year, lowest first."""

    floors: np.ndarray
    #: The income of each class, in dollars.
    income: np.ndarray
    #: The part of each class's income that is of each kind, in the order of
    #: :data:`fiscal_model.income_classes.KINDS`.
    shares: np.ndarray
    #: The part of each class's net gains that is taxed at the lower rates.
    gains_at_lower_rates: np.ndarray

    def share_of(self, kind: str) -> np.ndarray:
        return np.asarray(self.shares[:, list(income_classes.KINDS).index(kind)])

    def class_of(self, income: np.ndarray) -> np.ndarray:
        """The class of each income. One without income is in the lowest."""
        return np.maximum(np.searchsorted(self.floors, income, side="right") - 1, 0)


@lru_cache(maxsize=4)
def counted_in(year: int) -> IncomeMix:
    """What the IRS counted for ``year``."""
    classes = income_classes.classes_in(year, income_classes.Growth())
    amounts = np.array(income_classes.income_by_kind(year))
    shares = amounts / amounts.sum(axis=1, keepdims=True)
    by_class = list(zip(*classes.by_status.values(), strict=True))
    floors = np.array([cells[0].agi_floor for cells in by_class])
    income = np.array([sum(cell.total_agi for cell in cells) for cells in by_class])
    kinds = list(income_classes.KINDS)
    dividends, gains = (shares[:, kinds.index(k)] for k in ("qualified_dividends", "capital_gains"))
    first = int(np.searchsorted(floors, SHARE_OF_GAINS_FROM))
    at_lower_rates = np.array([sum(by_rate.values()) for by_rate in classes.gains])[first:]
    part = (at_lower_rates / income[first:] - dividends[first:]) / gains[first:]
    in_dollars = income * 1e9
    return IncomeMix(floors, in_dollars, shares, np.concatenate([np.full(first, part[0]), part]))


def columns_of_added_records(year: int) -> list[dict[str, float]]:
    """For each class, the file's columns per dollar of income of a record with the class's mix.

    Business income goes with the partnerships, corporations and rents of ``other_income``, and
    its owners are taken to be active in the business, so that it is not investment income.
    """
    mix = counted_in(year)
    per_dollar = {
        "wages": mix.share_of("wages"),
        "other_income": mix.share_of("business"),
        "interest_income": mix.share_of("interest"),
        "dividend_income": mix.share_of("qualified_dividends"),
        "capital_gains": mix.share_of("capital_gains"),
        "retirement_income": mix.share_of("pensions"),
        "social_security": mix.share_of("social_security") / TAXED_PART_OF_BENEFITS,
    }
    return [
        {column: float(share[i]) for column, share in per_dollar.items()}
        for i in range(len(mix.floors))
    ]


def income_of_each_kind(units: pd.DataFrame) -> dict[str, np.ndarray]:
    """What each row of the household file has of each kind of income, in dollars."""
    dollars = {
        kind: units[list(columns)].sum(axis=1).to_numpy(dtype=float)
        for kind, columns in COLUMNS.items()
    }
    return dollars | {
        "social_security": units["agi"].to_numpy(dtype=float) - np.sum(list(dollars.values()), axis=0)
    }


def with_gains_split(units: pd.DataFrame, year: int) -> pd.DataFrame:
    """``units`` with ``gains_at_lower_rates``, the part of ``capital_gains`` taxed at 0% to 20%."""
    mix = counted_in(year)
    share = mix.gains_at_lower_rates[mix.class_of(units["agi"].to_numpy(dtype=float))]
    return units.assign(gains_at_lower_rates=units["capital_gains"] * share)


__all__ = [
    "COLUMNS",
    "IncomeMix",
    "columns_of_added_records",
    "counted_in",
    "income_of_each_kind",
    "with_gains_split",
]
