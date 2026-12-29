"""How much of a change in the rates people's response gives back.

Saez, Slemrod and Giertz (2012, *Journal of Economic Literature* 50(1), eq. 3):
when the marginal rate above a floor ``z*`` changes, the share of the change's
revenue lost to the response of taxable income is::

    e * tau / (1 - tau) * Z / (Z - z* N)

``e`` is the elasticity of taxable income, ``tau`` the marginal rate that the people
above the floor already pay, ``Z`` all their income and ``N`` their number. This
module computes everything after ``e``. The engine multiplies it by the policy's
elasticity and by the amount before anybody responds.

**Two groups.** The formula is applied to each and the results are added up.

* People whose next dollar is in the top ordinary bracket respond with the policy's
  elasticity, 0.25 unless a reader types another.
* Everybody else responds with 0.03, the middle of the 0.00 to 0.06 in the Joint
  Committee on Taxation's document JCX-2-17, part IV. It is measured near the middle of
  the income range, so for the 24% to 35% brackets it is an assumption. A typed
  elasticity is the one at the top, and this one moves in proportion to it.

Until December 2026 everybody responded like the first group.

**The data.** The people come from IRS table 1.1, divided by filing status and split at
a threshold exactly as the base of a rate change is
(``IRSSOIData.get_bracket_distribution_by_status`` and ``_shares_above_threshold``), in
the policy's own ``income_measure``. The rates and brackets come from CBO's schedule of
tax parameters for the same year. The average income of a class gives the bracket of
the people in it, and the rates are averaged over their income.

Plans: ``planning/lanes/SSG_bracket_behavioural_offset.md`` and
``planning/lanes/REVIEW_income_tax_timing.md``. No published score is read.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

#: The weight the engine used before, kept for every policy that this one does not apply to.
LEGACY_WEIGHT = 0.5

#: The elasticity of people in the top bracket that the other one is stated beside.
TOP_BRACKET_ELASTICITY = 0.25
#: Everybody else's. Joint Committee on Taxation, JCX-2-17, part IV: 0.00 to 0.06.
OTHER_ELASTICITY = 0.03
#: Everybody else's as a share of the top bracket's, so that a typed one moves both.
BELOW_THE_TOP = OTHER_ELASTICITY / TOP_BRACKET_ELASTICITY

#: Per-status amounts, sorted so that they can key a cache.
Floors = tuple[tuple[str, float], ...]


class IncomeAbove(NamedTuple):
    """One of the two groups of people above a floor. $ billions."""

    #: All their income, on the policy's measure.
    income: float
    #: The part of it above the floor.
    above: float
    #: The marginal rate they pay, averaged over their income.
    marginal_rate: float

    def lost(self, elasticity: float) -> float:
        """What a rate change of one gives back, for a small change."""
        if self.marginal_rate >= 1.0:
            return 0.0
        return elasticity * self.marginal_rate / (1.0 - self.marginal_rate) * self.income


def _schedule_vintage(year: int) -> str | None:
    from fiscal_model import cbo_tax_parameters as ctp

    if not ctp.is_available():
        return None
    for vintage in ctp.schedule_vintages():
        if year in ctp.years_available(vintage):
            return vintage
    return None


def _statutory_marginal_rate(vintage: str, taxable_income: float, status: str, year: int) -> float:
    from fiscal_model import cbo_tax_parameters as ctp

    rate = 0.0
    for index in range(1, ctp.BRACKET_COUNT + 1):
        if taxable_income >= ctp.bracket_floor(vintage, index, status, year):
            rate = ctp.ordinary_rate(vintage, index, year)
    return rate


@lru_cache(maxsize=16)
def top_bracket(year: int, income_measure: str) -> tuple[dict[str, float], float] | None:
    """``(floor by filing status, rate)`` of the top ordinary bracket in ``year``.

    A bracket is a boundary on taxable income. On AGI it lies higher by the standard
    deduction and the filers' own exemptions, as for a surtax that names a bracket.
    """
    from fiscal_model import cbo_tax_parameters as ctp
    from fiscal_model.data.irs_soi import INCOME_MEASURE_AGI

    vintage = _schedule_vintage(year)
    if vintage is None:
        return None
    floors = ctp.bracket_floors_by_status(vintage, ctp.BRACKET_COUNT, year)
    if income_measure == INCOME_MEASURE_AGI:
        allowances = ctp.standard_allowances_by_status(vintage, year)
        floors = {status: floor + allowances[status] for status, floor in floors.items()}
    return floors, ctp.ordinary_rate(vintage, ctp.BRACKET_COUNT, year)


@lru_cache(maxsize=256)
def income_above(
    floors: Floors, income_measure: str, soi_year: int
) -> tuple[IncomeAbove, IncomeAbove] | None:
    """The people above per-status floors: in the top bracket, and below it.

    ``None`` if the data are missing.
    """
    from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData

    soi = IRSSOIData()
    status_years = soi.get_filing_status_years_available()
    if not status_years:
        return None
    year = soi_year if soi_year in status_years else max(status_years)
    vintage = _schedule_vintage(year)
    top = top_bracket(year, income_measure)
    if vintage is None or top is None:
        return None
    top_floors, top_rate = top

    threshold = dict(floors)
    split = soi.get_bracket_distribution_by_status(year)
    # For the top bracket and for the rest: income, the part above the floor, and the
    # two sums behind the average rate.
    groups = [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
    for status in FILING_STATUSES:
        floor = max(0.0, float(threshold[status]))
        start_of_top = max(floor, top_floors[status])
        for bracket in split[status]:
            people, dollars = soi._shares_above_threshold(bracket, floor)
            top_people, top_dollars = soi._shares_above_threshold(bracket, start_of_top)
            column = bracket.total_agi if income_measure == "agi" else bracket.taxable_income
            for group, share_people, share_dollars in (
                (groups[0], top_people, top_dollars),
                (groups[1], people - top_people, dollars - top_dollars),
            ):
                returns = bracket.num_returns * share_people
                if returns <= 0.0:
                    continue
                income = column * share_dollars
                rate = top_rate
                if group is groups[1]:
                    taxable = bracket.taxable_income * 1e9 * share_dollars / returns
                    rate = _statutory_marginal_rate(vintage, taxable, status, year)
                group[0] += income
                group[1] += max(income - floor * returns / 1e9, 0.0)
                group[2] += rate * max(income, 0.0)
                group[3] += max(income, 0.0)

    if groups[0][1] + groups[1][1] <= 0.0:
        return None
    in_top, below = (
        IncomeAbove(income, above, rated / counted if counted else 0.0)
        for income, above, rated, counted in groups
    )
    return in_top, below


def ssg_weight(
    thresholds: dict[str, float],
    income_measure: str,
    soi_year: int,
) -> float | None:
    """What the policy's elasticity is multiplied by, or ``None`` without the data."""
    key = tuple(sorted((status, float(value)) for status, value in thresholds.items()))
    groups = income_above(key, income_measure, int(soi_year))
    if groups is None:
        return None
    in_top, below = groups
    return (in_top.lost(1.0) + below.lost(BELOW_THE_TOP)) / (in_top.above + below.above)
