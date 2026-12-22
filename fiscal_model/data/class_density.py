"""
Where filers sit inside one published income class.

IRS SOI Table 1.1 prints a count and a dollar total for each class of adjusted
gross income and says nothing about where in the class its filers are. A score
whose threshold falls inside a class needs two answers from it: how many of the
filers are above the line, and how much of the income is theirs. Those are
different numbers, because the filers above the line are the richer ones.

The density used here is proportional to ``x ** (-index - 1)`` between the
class's floor and its ceiling, which is a Pareto distribution cut off at both
ends. The index is the one value that gives the class its own published average,
so nothing is chosen. It can be negative, which describes a class whose filers
are denser near the top, and in some of the lower classes it is.

``planning/lanes/REVIEW_income_class_split.md`` has the evidence, including the
check that needs no outside figure: with the class divided this way, raising the
threshold of a tax increase never raises its score.
"""

from __future__ import annotations

import math
from functools import lru_cache

#: The range searched for a class's index. Every class in the shipped tables
#: solves between -2.7 and 2.9; the range is wide so that a class which does not
#: solve is one whose average cannot belong to it.
_INDEX_RANGE = (-40.0, 60.0)
_BISECTION_STEPS = 80


def _power_integral(exponent: float, low: float, high: float) -> float:
    """The integral of ``x ** exponent`` from ``low`` to ``high``, both above zero."""
    q = exponent + 1.0
    log_ratio = math.log(high / low)
    if q == 0.0:
        return log_ratio
    # ``expm1`` keeps the difference of two nearly equal powers accurate when
    # ``q`` is close to zero, where the plain formula loses its digits.
    return low**q * math.expm1(q * log_ratio) / q


def _mean_over_floor(index: float, ratio: float) -> float:
    """Average income as a multiple of the floor, for a class of this width."""
    return _power_integral(-index, 1.0, ratio) / _power_integral(
        -index - 1.0, 1.0, ratio
    )


@lru_cache(maxsize=4096)
def class_index(floor: float, ceiling: float, mean: float) -> float | None:
    """The index that gives a closed class its own average, or ``None``.

    ``None`` means the class cannot carry this density: its floor is not above
    zero, or its published average is not an average its own filers could have.
    """
    if floor <= 0.0 or not floor < mean < ceiling:
        return None

    ratio = ceiling / floor
    target = mean / floor
    low, high = _INDEX_RANGE
    # The average falls as the index rises.
    if not _mean_over_floor(high, ratio) < target < _mean_over_floor(low, ratio):
        return None
    for _ in range(_BISECTION_STEPS):
        middle = 0.5 * (low + high)
        if _mean_over_floor(middle, ratio) > target:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def shares_above(
    threshold: float, *, floor: float, ceiling: float, mean: float
) -> tuple[float, float] | None:
    """``(share of filers, share of income)`` of a closed class above a line.

    ``None`` when :func:`class_index` cannot describe the class, so the caller
    decides what to do instead.
    """
    if threshold <= floor:
        return 1.0, 1.0
    if threshold >= ceiling:
        return 0.0, 0.0
    index = class_index(floor, ceiling, mean)
    if index is None:
        return None
    start, end = threshold / floor, ceiling / floor
    filers = _power_integral(-index - 1.0, start, end) / _power_integral(
        -index - 1.0, 1.0, end
    )
    income = _power_integral(-index, start, end) / _power_integral(-index, 1.0, end)
    return filers, income
