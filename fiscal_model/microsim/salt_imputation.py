"""Itemized deductions for the returns of the household file.

The Census survey does not ask what people deduct. The SALT pages rest on returns fitted to IRS
tables of 2023: for each class of income and filing status, how much state and local taxes and
other itemized deductions vary as shares of income (``fiscal_model/salt_itemizers.py``). Each
return here draws its two shares from those distributions, so the right number of returns
itemizes about the right amounts. The household calculator itself takes the larger deduction.

Part of the spread in state and local taxes is a matter of where people live. The IRS's figures
by state and income class account for that part and the draw for the rest, so the spread within
a class stays the fitted one.

The fitted distributions have long tails, and the law limits a gift to 60% of income. A draw with
more stops there, and the rest of its class deducts more, so the class keeps its total.

Mortgage interest is one of the other deductions. A return has a mortgage with the chance that
the IRS's table gives the itemizers of its class, and its interest is drawn from the distribution
that the score uses, cut off at its own other deductions (``fiscal_model/mortgage_interest.py``).
A return that does not itemize gets a draw too, which matters only if a proposal makes it itemize.

A return below $15,000 and a dependent's own return get nothing, because few of them itemize.
The draws depend on a return's ``id`` and on nothing else. The records added for the highest
incomes (:mod:`fiscal_model.microsim.top_tail`) are few, and with such long tails their draws
could add up to half or twice the right amount. So the ones of a class and filing status share
the distribution out in even steps, in the order of their draws, and their taxes and other
deductions are scaled to its total.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.special import ndtri

from ..data.irs_soi import IRSSOIData
from ..mortgage_interest import interest_at
from ..salt_itemizers import (
    FIT_YEAR,
    STATUSES,
    class_floors,
    fitted_column,
    returns_of_2023,
)
from ..tax_expenditure_distributions import (
    load_deduction_distribution,
    load_state_capped_deduction_distribution,
)
from .engine import HEAD_OF_HOUSEHOLD, MARRIED, SINGLE, filing_status
from .top_tail import SYNTHETIC_SOURCE_LABEL

_FIPS_TO_STATE = {
    1: "AL", 2: "AK", 4: "AZ", 5: "AR", 6: "CA", 8: "CO", 9: "CT", 10: "DE",
    11: "DC", 12: "FL", 13: "GA", 15: "HI", 16: "ID", 17: "IL", 18: "IN",
    19: "IA", 20: "KS", 21: "KY", 22: "LA", 23: "ME", 24: "MD", 25: "MA",
    26: "MI", 27: "MN", 28: "MS", 29: "MO", 30: "MT", 31: "NE", 32: "NV",
    33: "NH", 34: "NJ", 35: "NM", 36: "NY", 37: "NC", 38: "ND", 39: "OH",
    40: "OK", 41: "OR", 42: "PA", 44: "RI", 45: "SC", 46: "SD", 47: "TN",
    48: "TX", 49: "UT", 50: "VT", 51: "VA", 53: "WA", 54: "WV", 55: "WI",
    56: "WY",
}

_STATUS_NAMES = {SINGLE: "single", MARRIED: "joint", HEAD_OF_HOUSEHOLD: "head_of_household"}


#: Cash gifts can be deducted up to this share of adjusted gross income (26 U.S.C. 170(b)(1)(G)).
#: The limits for shares and for gifts to private foundations are lower.
GIFT_LIMIT = 0.60


def _class_of(income: np.ndarray, floors: np.ndarray) -> np.ndarray:
    """The place of each income among the ``floors``, or -1 below the first."""
    return np.asarray(np.searchsorted(floors, income, side="right") - 1)


@lru_cache(maxsize=1)
def _gifts_share() -> tuple[np.ndarray, np.ndarray]:
    """Floors of the IRS's income classes, and gifts over all deductions but taxes in each."""
    itemized = IRSSOIData().get_itemized_deductions(FIT_YEAR)
    floors = np.array(sorted(set(class_floors())))
    other = np.array([itemized[floor] for floor in floors])
    gifts = np.zeros(len(floors))
    for item, total, sign in (("salt_limited", other, -1.0), ("charitable", gifts, 1.0)):
        # This table has finer classes than the one with all deductions.
        for part in load_deduction_distribution(item).brackets:
            if part.agi_lower >= floors[0]:
                place = _class_of(np.array(part.agi_lower), floors)
                total[place] += sign * part.amount_billions * 1e9
    return floors, gifts / other


@lru_cache(maxsize=64)
def _taxes_beside_the_nation(state: str) -> tuple[np.ndarray, np.ndarray]:
    """Floors of the IRS's classes, and the logarithm of a state's taxes over the nation's.

    Both are the average state and local taxes of a return that deducts them (2022).
    """
    here, nation = (
        {part.agi_lower: part.mean_deduction for part in table.classes}
        for table in map(load_state_capped_deduction_distribution, (state, "US"))
    )
    floors = np.array(sorted(here))
    return floors, np.log([here[floor] / nation[floor] for floor in floors])


def _state_part(df: pd.DataFrame, income: np.ndarray) -> np.ndarray:
    """What living in its state does to the logarithm of each return's taxes."""
    out = np.zeros(len(df))
    if "state_fips" not in df.columns:
        return out
    for fips, rows in df.groupby("state_fips").indices.items():
        if fips in _FIPS_TO_STATE:
            floors, part = _taxes_beside_the_nation(_FIPS_TO_STATE[fips])
            out[rows] = part[np.clip(_class_of(income[rows], floors), 0, None)]
    return out


def _with_ceiling(share: np.ndarray, ceiling: np.ndarray, dollars: np.ndarray) -> np.ndarray:
    """Shares of income cut at a ceiling, with the others raised until the total is the same.

    ``dollars`` is what a share of one would add to the total. Raising the others can bring more
    of them to the ceiling, so this repeats until none passes it.
    """
    total = (share * dollars).sum()
    capped = np.zeros(len(share), dtype=bool)
    while (over := ~capped & (share > ceiling)).any():
        capped |= over
        left = total - (ceiling * dollars)[capped].sum()
        free = (share * dollars)[~capped].sum()
        share = np.where(capped, ceiling, share * (left / free if free > 0.0 else 1.0))
    return share


def _to_the_average(
    share: np.ndarray, center: float, spread: float, dollars: np.ndarray
) -> np.ndarray:
    """Shares of income scaled to take of ``dollars`` what their distribution takes on average."""
    average = np.exp(center + spread**2 / 2.0)
    return np.asarray(share * average / np.average(share, weights=dollars))


def _draws(ids: np.ndarray, which: int) -> np.ndarray:
    """A number between 0 and 1 for each id, the same in every run and in any order."""
    keys = ids.astype(np.uint64) * np.uint64(8) + np.uint64(which)
    share = pd.util.hash_array(keys).astype(float) / 2.0**64
    return np.asarray(np.clip(share, 1e-9, 1.0 - 1e-9))


def _in_even_steps(draws: np.ndarray) -> np.ndarray:
    """As many numbers in the same order, evenly spread between 0 and 1."""
    return np.asarray((np.argsort(np.argsort(draws)) + 0.5) / len(draws))


def impute_salt_and_itemized(df: pd.DataFrame) -> pd.DataFrame:
    """A copy of ``df`` with ``state_and_local_taxes``, ``itemized_deductions`` before any cap,
    and the ``charitable_deductions`` and ``mortgage_interest`` in them.

    If the first two are already there, the frame is returned unchanged.
    """
    if "state_and_local_taxes" in df.columns and "itemized_deductions" in df.columns:
        return df
    if "agi" not in df.columns:
        return df

    income = df["agi"].to_numpy(dtype=float)
    status = filing_status(df)
    ids = df["id"].to_numpy() if "id" in df.columns else np.arange(len(df))
    weight = df["weight"].to_numpy(dtype=float) if "weight" in df.columns else np.ones(len(df))
    can_itemize = df["claimed"].to_numpy() == 0 if "claimed" in df.columns else np.ones(len(df), bool)
    added = (
        np.asarray(df["source"] == SYNTHETIC_SOURCE_LABEL)
        if "source" in df.columns
        else np.zeros(len(df), bool)
    )
    by_state = _state_part(df, income)
    draws = [_draws(ids, which) for which in range(4)]

    fitted, floors = returns_of_2023(), np.array(class_floors())
    has_mortgage, middle = fitted_column("interest_chance"), fitted_column("interest_middle")
    gift_floors, gift_share = _gifts_share()
    gifts = gift_share[np.clip(_class_of(income, gift_floors), 0, None)]
    taxes, others, interest = np.zeros(len(df)), np.zeros(len(df)), np.zeros(len(df))
    for code, name in _STATUS_NAMES.items():
        groups = np.flatnonzero(fitted.status == STATUSES.index(name))
        groups = groups[np.argsort(floors[groups])]
        place = _class_of(income, floors[groups])
        for i, group in enumerate(groups):
            here = can_itemize & (status == code) & (place == i)
            if not weight[here].sum() > 0.0:
                continue
            dollars = weight[here] * income[here]
            few = added[here].all()
            for_taxes, for_others, by_chance, rank = (
                _in_even_steps(draw[here]) if few else draw[here] for draw in draws
            )
            state = by_state[here] - np.average(by_state[here], weights=weight[here])
            center, spread = fitted.taxes_center[group].item(), fitted.taxes_spread[group].item()
            left = spread**2 - np.average(state**2, weights=weight[here])
            drawn = np.exp(center + state + np.sqrt(max(left, 0.0)) * ndtri(for_taxes))
            taxes[here] = _to_the_average(drawn, center, spread, dollars) if few else drawn
            center, spread = fitted.others_center[group].item(), fitted.others_spread[group].item()
            drawn = np.exp(center + spread * ndtri(for_others))
            if few:
                drawn = _to_the_average(drawn, center, spread, dollars)
            others[here] = _with_ceiling(drawn, GIFT_LIMIT / gifts[here], dollars)
            interest[here] = np.where(
                by_chance < has_mortgage[group].item(),
                interest_at(rank, (income * others)[here], middle[group].item()),
                0.0,
            )

    return df.assign(
        state_and_local_taxes=income * taxes,
        itemized_deductions=income * (taxes + others),
        charitable_deductions=income * others * gifts,
        mortgage_interest=interest,
    )


__all__ = ["impute_salt_and_itemized"]
