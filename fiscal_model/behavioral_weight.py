"""How much of a change in the rates people's response gives back.

Saez, Slemrod and Giertz (2012, *Journal of Economic Literature* 50(1), eq. 3):
when the marginal rate above a floor ``z*`` changes, the share of the change's
revenue lost to the response of taxable income is::

    e * tau / (1 - tau) * Z / (Z - z* N)

``e`` is the elasticity of taxable income, ``tau`` the marginal rate that the people
above the floor already pay, ``Z`` all their income and ``N`` their number.

**Two groups.** The formula is applied to each and the results are added up.

* People whose next dollar is in the top ordinary bracket respond with the policy's
  elasticity, 0.25 unless a reader types another.
* Everybody else responds with 0.03, the middle of the 0.00 to 0.06 in the Joint
  Committee on Taxation's document JCX-2-17, part IV. It is measured near the middle of
  the income range, so for the 24% to 35% brackets it is an assumption. A typed
  elasticity is the one at the top, and this one moves in proportion to it.

Until December 2026 everybody responded like the first group.

**Where the people come from.** For a change of the ordinary rates,
:func:`fiscal_model.rate_base.base_above` reads them from the returns behind its base, for
every year of the score. A surtax on all income has its base from the IRS's classes of
income, carried to the same year (:mod:`fiscal_model.income_classes`), and
:func:`income_above` here finds the two groups in them, split at a threshold as that base
is (``IRSSOIData._shares_above_threshold``), in the policy's own ``income_measure``. The
rates and brackets are those of the year in CBO's schedule of tax parameters. The average
income of a class gives the bracket of the people in it, and the rates are averaged over
their income.

Plans: ``planning/lanes/SSG_bracket_behavioural_offset.md``,
``planning/lanes/REVIEW_income_tax_timing.md``,
``planning/lanes/REVIEW_income_above_threshold.md`` and
``planning/lanes/REVIEW_surtax_incomes_by_kind.md``. No published score is read.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from fiscal_model.data.irs_soi import TaxBracketData
    from fiscal_model.income_classes import Law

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


def _marginal_rate(law: Law, taxable_income: float, status: str) -> float:
    """The rate on the next dollar of ordinary income."""
    from fiscal_model import cbo_tax_parameters as ctp

    rate = 0.0
    for index in range(1, ctp.BRACKET_COUNT + 1):
        if taxable_income >= law.factor * ctp.bracket_floor(law.edition, index, status, law.year):
            rate = ctp.ordinary_rate(law.edition, index, law.year)
    return rate


def top_bracket(law: Law, income_measure: str) -> tuple[dict[str, float], float] | None:
    """``(floor by filing status, rate)`` of the top ordinary bracket, or ``None`` without a law.

    A bracket is a boundary on taxable income. On AGI it lies higher by the standard
    deduction and the filers' own exemptions, as for a surtax that names a bracket.
    """
    from fiscal_model import cbo_tax_parameters as ctp
    from fiscal_model.data.irs_soi import INCOME_MEASURE_AGI

    if law.year not in ctp.years_available(law.edition):
        return None
    floors = ctp.bracket_floors_by_status(law.edition, ctp.BRACKET_COUNT, law.year)
    if income_measure == INCOME_MEASURE_AGI:
        allowances = ctp.standard_allowances_by_status(law.edition, law.year)
        floors = {status: floor + allowances[status] for status, floor in floors.items()}
    return (
        {status: law.factor * floor for status, floor in floors.items()},
        ctp.ordinary_rate(law.edition, ctp.BRACKET_COUNT, law.year),
    )


def income_above(
    classes: Mapping[str, Sequence[TaxBracketData]], floors: Floors, income_measure: str, law: Law
) -> tuple[IncomeAbove, IncomeAbove] | None:
    """The people above per-status floors: in the top bracket, and below it.

    ``None`` if nobody is above them, or without a law for the year.
    """
    from fiscal_model.data.irs_soi import FILING_STATUSES, INCOME_MEASURE_AGI, IRSSOIData

    top = top_bracket(law, income_measure)
    if top is None:
        return None
    top_floors, top_rate = top

    threshold = dict(floors)
    # For the top bracket and for the rest: income, the part above the floor, and the
    # two sums behind the average rate.
    groups = [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
    for status in FILING_STATUSES:
        floor = max(0.0, float(threshold[status]))
        start_of_top = max(floor, top_floors[status])
        for bracket in classes[status]:
            people, dollars = IRSSOIData._shares_above_threshold(bracket, floor)
            top_people, top_dollars = IRSSOIData._shares_above_threshold(bracket, start_of_top)
            on_agi = income_measure == INCOME_MEASURE_AGI
            column = bracket.total_agi if on_agi else bracket.taxable_income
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
                    rate = _marginal_rate(law, taxable, status)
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
