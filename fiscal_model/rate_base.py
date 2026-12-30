"""
The income that a change of the ordinary income tax rates falls on.

A change of some points above a threshold is worth those points times the income above it.
This module gives that income for one tax year, the number of returns that have it, and how
strongly they respond.

**CBO's brackets set the amounts.** CBO publishes how much income each of the seven brackets
taxes in each year. The returns that price the minimum tax
(:mod:`fiscal_model.amt_on_rate_changes`) say how that income is spread inside a bracket and
above the last floor. Their income in a bracket is multiplied by one factor, so that it adds
up to CBO's. A change that covers whole brackets then rests on CBO's figures alone.

**The factors** lie between 0.93 and 1.03 in every year, and nothing was fitted to get there.
The returns have the incomes that CBO projects for the year, and what is left of the factors is
what people deduct. From 2025 to 2028 all brackets together need about 0.96, and 0.98 from 2029.
That step is what the 2025 law lets older people and people with tips, overtime or a new car
deduct until 2028. CBO counts $432 billion of it in 2026, and these returns leave it out.

**The response** has two elasticities, one for people whose income ends in the top bracket
and one for everybody else (:mod:`fiscal_model.behavioral_weight`). Who is in the top bracket
is read from the same returns, year by year.

A surtax falls on adjusted gross income instead (:mod:`fiscal_model.surtax`).

Plan, sources and checks: ``planning/lanes/REVIEW_income_above_threshold.md``.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from . import cbo_income_detail, cbo_tax_parameters
from .amt_on_rate_changes import returns_in, years_with_returns
from .behavioral_weight import BELOW_THE_TOP
from .salt_itemizers import STATUSES

BRACKETS = range(1, cbo_tax_parameters.BRACKET_COUNT + 1)


class RateBase(NamedTuple):
    """What a change of the ordinary rates falls on in one tax year."""

    #: Returns with income above the threshold, in millions.
    returns: float
    #: Their income above it, in billions of dollars.
    income: float
    #: The share of a small change that the response takes, for an elasticity of 1 in the
    #: top bracket. People below that bracket count at their own, lower one.
    weight: float


def by_status(floors: Mapping[str, float]) -> tuple[float, ...]:
    """A floor for each filing status, in the order this module takes them."""
    return tuple(float(floors[status]) for status in STATUSES)


def cbo_income_by_bracket(edition: str, year: int) -> tuple[float, ...]:
    """CBO's taxable income in each ordinary bracket, lowest first, in billions of dollars."""
    return tuple(
        float(cbo_income_detail.series(edition, f"rev_iit_bracket_{bracket}")[year])
        for bracket in BRACKETS
    )


def nearest_year(edition: str, year: int) -> int:
    """``year``, or the closest one for which CBO's brackets and the returns are on file."""
    first, last = years_with_returns(edition)
    published = cbo_income_detail.series(edition, "rev_iit_bracket_1")
    return min(max(int(year), first, min(published)), last, max(published))


@lru_cache(maxsize=40)
def _bracket_floors(edition: str, year: int) -> np.ndarray:
    """Where each bracket begins in the law of ``year``, by bracket and filing status."""
    return np.array(
        [
            by_status(cbo_tax_parameters.bracket_floors_by_status(edition, bracket, year))
            for bracket in BRACKETS
        ]
    )


def _above_each_floor(income: np.ndarray, status: np.ndarray, floors: np.ndarray) -> np.ndarray:
    """What each income has above the floor of each bracket. The first axis runs over brackets."""
    return np.maximum(income - floors[:, status], 0.0)


def _scaled(above_each_floor: np.ndarray, factors: np.ndarray) -> np.ndarray:
    """The incomes, with the part in each bracket multiplied by that bracket's factor."""
    return np.asarray(np.diff(factors, prepend=0.0) @ above_each_floor)


@lru_cache(maxsize=40)
def _on_cbos_brackets(edition: str, year: int) -> tuple[np.ndarray, np.ndarray]:
    """The factor of each bracket, and each return's income scaled with them."""
    returns = returns_in(edition, year)
    above = _above_each_floor(
        returns.ordinary.astype(float), returns.status, _bracket_floors(edition, year)
    )
    # A bracket holds what lies above its floor and not above the next one.
    inside = -np.diff(above @ returns.count, append=0.0)
    factors = np.array(cbo_income_by_bracket(edition, year)) * 1e9 / inside
    return factors, _scaled(above, factors)


def bracket_factors(edition: str, year: int) -> tuple[float, ...]:
    """CBO's income in each bracket over the returns' own, for a year that is on file."""
    return tuple(float(factor) for factor in _on_cbos_brackets(edition, year)[0])


@lru_cache(maxsize=40)
def _lost_to_the_response(edition: str, year: int, law_factor: float) -> np.ndarray:
    """What each return's whole income loses in tax for one unit of a rate change.

    It is for an elasticity of 1 in the top bracket. ``law_factor`` says how far the law's
    amounts are from those of ``year``, beside the income of one return.
    """
    returns = returns_in(edition, year)
    floors = _bracket_floors(edition, year) * law_factor
    ends_in = (returns.ordinary >= floors[:, returns.status]).sum(axis=0) - 1
    rate = np.array(
        [cbo_tax_parameters.ordinary_rate(edition, bracket, year) for bracket in BRACKETS]
    )
    elasticity = np.append(np.full(len(rate) - 1, BELOW_THE_TOP), 1.0)
    _, income = _on_cbos_brackets(edition, year)
    return np.asarray((elasticity * rate / (1.0 - rate))[ends_in] * income)


@lru_cache(maxsize=512)
def base_above(
    edition: str,
    year: int,
    floors: tuple[float, ...],
    *,
    growth: float = 1.0,
    growth_per_return: float = 1.0,
    law_factor: float = 1.0,
) -> RateBase:
    """The income above ``floors``, which come from :func:`by_status`.

    ``year`` is one that is on file (:func:`nearest_year`). A score for another year, or on an
    older projection, says how far all income (``growth``) and the income of one return
    (``growth_per_return``) are from it, and how far the law's own amounts are
    (``law_factor``). The floors are then in the dollars of the year that is scored.
    """
    returns = returns_in(edition, year)
    lower = np.array(floors) / growth_per_return
    reached = returns.ordinary > lower[returns.status]
    if not reached.any():
        return RateBase(0.0, 0.0, 0.0)
    count = returns.count[reached].astype(float)

    factors, income = _on_cbos_brackets(edition, year)
    statuses = np.arange(len(STATUSES))
    below = _scaled(_above_each_floor(lower, statuses, _bracket_floors(edition, year)), factors)
    above = float(count @ (income[reached] - below[returns.status[reached]]))
    lost = _lost_to_the_response(edition, year, law_factor / growth_per_return)
    return RateBase(
        returns=float(count.sum()) * growth / growth_per_return / 1e6,
        income=above * growth / 1e9,
        weight=float(count @ lost[reached]) / above,
    )


__all__ = [
    "RateBase",
    "base_above",
    "bracket_factors",
    "by_status",
    "cbo_income_by_bracket",
    "nearest_year",
]
