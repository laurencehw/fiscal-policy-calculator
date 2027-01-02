"""
The 2017 tax law, worked out on tax returns.

Most of what the law did for individuals was due to end after 2025, and an older law would have
come back. Keeping the 2017 law costs the tax under the older law less the tax under the 2017
law. This module works out both on the same returns, with one step for each part of the law.

How it works
------------
1. The returns are those that price the deduction for state and local taxes
   (:mod:`fiscal_model.salt_itemizers`): the IRS's of 2023 in 15 income classes and 4 filing
   statuses. The household file adds the children and other dependents of each class, and how
   many of the children count under each law's rule on Social Security numbers.
2. The returns of a year have the incomes that CBO projects for it, by kind of income. The number
   of children grows with its population.
3. The older law's amounts come from CBO's table of tax parameters. The 2017 law's are those of
   2025, which rise with the chained CPI unless the law fixes them in dollars.
4. The parts are put in place one after another, in the order CBO uses (:data:`CBO_ORDER`). Each
   return pays the higher of the regular tax and the minimum tax, takes the larger deduction and
   then its child credit. A part costs the difference between two steps.
5. Lower rates make people report a little more income, by the rule of the pages about rates
   (:mod:`fiscal_model.behavioral_weight`). No other part has a response.

The 2025 law made most of this permanent with amounts of its own. ``Target.ACT_OF_2025`` prices
those, for the comparisons with the Joint Committee's lines on that law.

Limits
------
* Returns with less than $15,000 of income in 2023 are left out. They owe almost nothing.
* The law's limit on the losses of business owners is left out, and so are its smaller changes
  to the deductions for mortgages, casualty losses, moving costs and gifts.
* Nobody turns wages or a company's profits into business income to get the deduction for it.
* A return's income stands in for its earnings in the child credit's rule on refunds.

``planning/lanes/REVIEW_law_of_2017_from_returns.md`` has the plan and the checks.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, fields, replace
from enum import Enum
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.special import ndtr

from . import cbo_population
from .additional_deductions import pay_and_car_deductions, senior_deduction
from .amt_on_rate_changes import law_behind
from .behavioral_weight import OTHER_ELASTICITY, TOP_BRACKET_ELASTICITY
from .cbo_income_detail import RETURNS, series
from .cbo_tax_parameters import parameter, price_factor
from .credits_core import CTC_CURRENT_LAW
from .edition import current_edition
from .income_classes import KINDS, income_by_kind, place_of_class
from .microsim.work_numbers import (
    CHILD_NEEDS_NUMBER_FROM,
    PARENT_NEEDS_NUMBER_FROM,
    children_who_count,
    number_rules,
)
from .receipts_timing import (
    BUSINESS_DEDUCTION,
    CHILD_CREDIT,
    ITEMIZED_DEDUCTIONS,
    MINIMUM_TAX,
    RATES,
    Arrival,
    TimedPart,
)
from .salt_itemizers import (
    FIT_YEAR,
    INCOME_SLICES,
    STATUSES,
    BothTaxes,
    RestOfLaw,
    Returns,
    YearLaw,
    both_taxes,
    by_group,
    class_floors,
    law_in,
    returns_of,
    returns_of_2023,
)
from .tax_exemption import older_returns
from .tax_expenditures_core import SaltCapBaseline, SaltCapYear, salt_cap_in_year

_JOINT = STATUSES.index("joint")
_HEAD = STATUSES.index("head_of_household")
_SINGLE = STATUSES.index("single")

#: The parts of the law for individuals, in the order in which CBO counts them. CRS R48286 has
#: the rows in this order, and Yale's Budget Lab, which follows it, says that each is counted on
#: top of the ones before.
CBO_ORDER = (
    "rate_cuts",
    "ctc_expansion",
    "amt_relief",
    "standard_deduction",
    "itemized_limits",
    "exemption_elimination",
    "passthrough_deduction",
)

#: The order for the lines of the Joint Committee's table on the 2025 law, JCX-35-25. The table
#: lists the larger exemption from the minimum tax seventh. The sizes of its lines show that it
#: was counted before the deduction, as in the Committee's estimate of 2024 (section 8 of the
#: plan). The limits on itemized deductions come after all of these.
JOINT_COMMITTEE_ORDER = (
    "rate_cuts",
    "amt_relief",
    "standard_deduction",
    "exemption_elimination",
    "ctc_expansion",
    "passthrough_deduction",
)

#: Not a part of the law: what it costs to keep the law without its cap on state and local taxes.
SALT_CAP_LIFTED = "salt_cap_lifted"

#: When the money of each part arrives.
ARRIVALS = {
    "rate_cuts": RATES,
    "ctc_expansion": CHILD_CREDIT,
    "amt_relief": MINIMUM_TAX,
    "standard_deduction": RATES,
    "itemized_limits": ITEMIZED_DEDUCTIONS,
    "exemption_elimination": RATES,
    "passthrough_deduction": BUSINESS_DEDUCTION,
    SALT_CAP_LIFTED: ITEMIZED_DEDUCTIONS,
}
#: The 2025 law passed in July of its first year, and withholding stayed as it was until January.
AFTER_THE_YEAR = Arrival(0.0)

#: What each part changes in :class:`~fiscal_model.salt_itemizers.YearLaw`.
_CHANGED = {
    "rate_cuts": ("rates", "brackets", "gains_brackets"),
    "ctc_expansion": (),
    "amt_relief": ("amt_exemption", "amt_phaseout_floor", "amt_phaseout_rate"),
    "standard_deduction": ("standard_deduction",),
    "itemized_limits": ("itemized_limit_floor",),
    "exemption_elimination": ("exemption", "exemption_phaseout_floor"),
    "passthrough_deduction": ("business_deduction",),
}

#: The newest projection, which has the amounts of the 2025 law.
_KNOWS_THE_2025_LAW = "cbo_feb_2026"
#: The last year of the 2017 law as it was written.
LAST_YEAR = 2025
#: CBO's last projection in which the law ends then.
LAST_EDITION = "cbo_jan_2025"

#: Edges of the cells of state and local taxes, and those of other itemized deductions, in
#: standard deviations of their logarithm. With 30 cells instead of these 8 no part of the law
#: changes by more than 0.5%, and all of them together by 0.2%.
_EDGES = np.array([-np.inf, -1.0, -0.4, 0.1, 0.6, 1.1, 1.7, 2.4, np.inf])

_WORK_COSTS_PATH = (
    Path(__file__).resolve().parent
    / "data_files" / "tax_expenditures" / "soi_2017_state_itemizers.csv"
)


class Target(Enum):
    """The law that takes the older one's place."""

    ACT_OF_2017 = "act_of_2017"
    ACT_OF_2025 = "act_of_2025"


@dataclass(frozen=True)
class ChildCredit:
    """The credit for children and other dependents under one law."""

    per_child: float
    per_other_dependent: float
    #: The most that is refunded for a child.
    refund_most: float
    #: Refunds are this share of the earnings above a line.
    refund_rate: float
    refund_above: float
    #: Where the credit starts to fall, along ``STATUSES``.
    phase_out: tuple[float, ...]
    #: Whose Social Security number it asks for.
    child_needs_number: bool
    parent_needs_number: bool

    def split(
        self,
        tax: np.ndarray,
        income: np.ndarray,
        children: np.ndarray,
        others: np.ndarray,
        phase_out: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """``(taken off the tax, paid as a refund)``."""
        for_children = self.per_child * children
        full = for_children + self.per_other_dependent * others
        full = np.maximum(full - 0.05 * np.maximum(income - phase_out, 0.0), 0.0)
        used = np.minimum(tax, full)
        refund = np.minimum(np.minimum(full - used, for_children), self.refund_most * children)
        earned = self.refund_rate * np.maximum(income - self.refund_above, 0.0)
        return used, np.minimum(refund, earned)


@dataclass(frozen=True)
class FamilyLaw:
    """One year's income tax on a family."""

    tax: YearLaw
    child_credit: ChildCredit
    #: The cap on state and local taxes. ``None`` is no cap.
    cap: SaltCapYear | None
    #: Whether itemizers deduct work costs and the like.
    work_costs: bool
    #: Whether people of 65 and over have the 2025 law's own deduction.
    older_people: bool = False

    def with_part(self, part: str, new: FamilyLaw) -> FamilyLaw:
        """This law with one part of ``new`` in place."""
        tax = replace(self.tax, **{name: getattr(new.tax, name) for name in _CHANGED[part]})
        if part == "ctc_expansion":
            return replace(self, tax=tax, child_credit=new.child_credit)
        if part == "itemized_limits":
            return replace(self, tax=tax, cap=new.cap, work_costs=new.work_costs)
        if part == "exemption_elimination":
            return replace(self, tax=tax, older_people=new.older_people)
        return replace(self, tax=tax)


def _child_credit(
    edition: str, year: int, *, older: bool, rules_of: int, prices: float = 1.0
) -> ChildCredit:
    """The credit of ``year`` in one projection, with its refunds raised by ``prices``.

    Whose Social Security number it asks for is as in tax year ``rules_of``.
    """
    rules = number_rules(rules_of)
    prefix = "pre_tcja_phase_out" if older else "phase_out_start"
    single, joint = CTC_CURRENT_LAW[f"{prefix}_single"], CTC_CURRENT_LAW[f"{prefix}_married"]
    # Couples who file separately have half of a couple's line.
    lines = {"joint": joint, "separate": joint / 2.0}
    per_child = parameter(edition, "tp_ctc_per_child", year)
    # CBO's table has a zero for the older law, whose refunds had no limit of their own.
    most = parameter(edition, "tp_ctc_max_refundable", year) * prices // 100.0 * 100.0
    return ChildCredit(
        per_child=per_child,
        per_other_dependent=parameter(edition, "tp_ctc_per_other_dependent", year),
        refund_most=most or per_child,
        refund_rate=parameter(edition, "tp_ctc_refund_rate", year) / 100.0,
        refund_above=parameter(edition, "tp_ctc_refund_threshold", year),
        phase_out=tuple(lines.get(status, single) for status in STATUSES),
        child_needs_number=rules["ctc_child_needs_number"],
        parent_needs_number=rules["ctc_parent_needs_number"],
    )


def edition_of_the_older_law() -> str:
    """The projection in use if the 2017 law ends in it, or else the last one where it does."""
    edition = current_edition()
    return edition if law_behind(edition)[0] is RestOfLaw.ACT_OF_2017_ENDS else LAST_EDITION


def older_law(edition: str, year: int) -> FamilyLaw:
    """The law of ``year`` as it stood before the 2025 law: the older one after 2025."""
    if law_behind(edition)[0] is not RestOfLaw.ACT_OF_2017_ENDS:
        raise ValueError(f"The 2017 law does not end in the projection {edition!r}")
    ended = year > LAST_YEAR
    return FamilyLaw(
        tax=law_in(year, edition, RestOfLaw.ACT_OF_2017_ENDS),
        child_credit=_child_credit(
            edition, year, older=ended, rules_of=CHILD_NEEDS_NUMBER_FROM - ended
        ),
        cap=salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, year),
        work_costs=ended,
    )


def law_of_2017(edition: str, year: int) -> FamilyLaw:
    """The 2017 law in ``year``, kept after 2025."""
    source = min(year, LAST_YEAR)
    return FamilyLaw(
        tax=law_in(year, edition, RestOfLaw.ACT_OF_2017_STAYS),
        child_credit=_child_credit(
            edition,
            source,
            older=False,
            rules_of=CHILD_NEEDS_NUMBER_FROM,
            prices=price_factor(edition, source, year),
        ),
        cap=salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, LAST_YEAR),
        work_costs=False,
    )


def law_of_2025(edition: str, year: int) -> FamilyLaw:
    """The 2025 law's amounts in ``year``, from the projection that has them.

    ``edition`` is the one behind the incomes. The cap on state and local taxes comes later in
    the Joint Committee's order than the parts that are priced here, so it is not used.
    """
    del edition
    return FamilyLaw(
        tax=law_in(year, _KNOWS_THE_2025_LAW, RestOfLaw.TODAY),
        child_credit=_child_credit(
            _KNOWS_THE_2025_LAW, year, older=False, rules_of=PARENT_NEEDS_NUMBER_FROM
        ),
        cap=salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, year),
        work_costs=False,
        older_people=True,
    )


# ---------------------------------------------------------------------------
# The returns of one year
# ---------------------------------------------------------------------------


class _Families(NamedTuple):
    """The families of each income class and filing status, from the household file.

    The first axis is that of :class:`~fiscal_model.salt_itemizers.Returns`. The second is for
    no, one, two, and three or more children under 17.
    """

    share: np.ndarray
    children: np.ndarray
    #: The part of the children who have a Social Security number, and the part who have one and
    #: a parent with one.
    with_number: np.ndarray
    with_parents_number: np.ndarray
    other_dependents: np.ndarray
    #: The share of the returns whose filer is on somebody else's return too.
    claimed: np.ndarray


@lru_cache(maxsize=1)
def _families() -> _Families:
    from .microsim import engine
    from .microsim.population import load_filed_returns

    file = load_filed_returns()
    weight, income = file["weight"].to_numpy(float), file["agi"].to_numpy(float)

    def counted(*, child: bool, parent: bool) -> np.ndarray:
        bands = ("dependents_under_6", "dependents_6_to_16")
        rules = {"child_needs_number": child, "parent_needs_number": parent}
        return np.sum([children_who_count(file, band, **rules) for band in bands], axis=0)

    children = counted(child=False, parent=False)
    numbered, both_numbered = counted(child=True, parent=False), counted(child=True, parent=True)
    dependents = file["dependent_count"].to_numpy(float)
    claimed = file["claimed"].to_numpy(float) > 0
    status_on_file = engine.filing_status(file)
    with_status = {
        _JOINT: status_on_file == engine.MARRIED,
        _HEAD: status_on_file == engine.HEAD_OF_HOUSEHOLD,
        _SINGLE: status_on_file == engine.SINGLE,
    }

    who = returns_of_2023()
    floors = class_floors()
    ceilings = {floor: ceiling for floor, ceiling in pairwise(floors) if ceiling > floor}
    groups = len(who.status)
    share, average, others = np.zeros((groups, 4)), np.zeros((groups, 4)), np.zeros((groups, 4))
    with_number, with_parents = np.ones((groups, 4)), np.ones((groups, 4))
    share[:, 0] = 1.0
    on_another_return = np.zeros(groups)
    for group, status in enumerate(who.status):
        if status not in with_status:
            continue
        floor = floors[group]
        here = with_status[status] & (income >= floor) & (income < ceilings.get(floor, np.inf))
        total = weight[here].sum()
        if total <= 0.0 or (status != _SINGLE and not dependents[here].any()):
            # The file has no head of household among the highest incomes. They are like the
            # class below, which is a full set of filing statuses back.
            for amounts in (share, average, with_number, with_parents, others, on_another_return):
                amounts[group] = amounts[group - len(STATUSES)]
            continue
        on_another_return[group] = weight[here & claimed].sum() / total
        for column in range(4):
            these = here & ((children == column) if column < 3 else (children >= 3))
            share[group, column] = weight[these].sum() / total
            if these.any():
                average[group, column] = np.average(children[these], weights=weight[these])
                if column:
                    of_these = weight[these] * children[these]
                    for part, some in ((with_number, numbered), (with_parents, both_numbered)):
                        part[group, column] = (weight[these] * some[these]).sum() / of_these.sum()
                others[group, column] = np.average(
                    dependents[these] - children[these], weights=weight[these]
                )
    return _Families(share, average, with_number, with_parents, others, on_another_return)


@lru_cache(maxsize=1)
def _work_costs_of_2017() -> tuple[np.ndarray, np.ndarray, float]:
    """``(class floors, share of itemizers' income, income per return)`` in 2017.

    The IRS table has the income of a class and not that of its itemizers, who are taken to
    have the income of the average return in it.
    """
    with _WORK_COSTS_PATH.open(encoding="utf-8") as handle:
        rows = [
            row
            for row in csv.DictReader(line for line in handle if not line.startswith("#"))
            if row["state"] == "US"
        ]
    nation = [
        {name: float(row[name]) for name in ("agi_lower", "returns", "agi", "itemizing_returns",
                                             "limited_miscellaneous")}
        for row in rows
        if row["agi_lower"]
    ]
    floors = np.array([row["agi_lower"] for row in nation])
    shares = np.array(
        [
            row["limited_miscellaneous"] / (row["agi"] * row["itemizing_returns"] / row["returns"])
            for row in nation
        ]
    )
    income = sum(float(row["agi"]) for row in rows) * 1_000.0
    return floors, shares, income / sum(float(row["returns"]) for row in rows)


class _Rows(NamedTuple):
    """The returns of one tax year. A row is a class, a filing status and a number of children.

    The other axes are the income slice, the cell of state and local taxes and the cell of
    other itemized deductions.
    """

    who: Returns
    income: np.ndarray
    #: How many returns there are in each cell.
    returns: np.ndarray
    taxes: np.ndarray
    others: np.ndarray
    work_costs: np.ndarray
    children: np.ndarray
    with_number: np.ndarray
    with_parents_number: np.ndarray
    other_dependents: np.ndarray
    #: The 2025 law's deduction for people of 65 and over, where the rows are split by age.
    for_older_people: np.ndarray | float


def _cells(center: np.ndarray, spread: np.ndarray) -> np.ndarray:
    """The average of each cell of a lognormal share of income."""
    average = np.exp(center + spread**2 / 2.0)
    return np.asarray(average * np.diff(ndtr(_EDGES - spread), axis=-1) / np.diff(ndtr(_EDGES)))


def _children_under_17(year: int) -> int:
    projected = cbo_population.children(year)
    return projected.under_6 + projected.age_6_to_16


@lru_cache(maxsize=2)
def _rows(edition: str, year: int, by_age: bool = False) -> _Rows:
    returns, families = returns_of(edition, year), _families()
    group, column = np.nonzero(families.share)
    share, extra = families.share[group, column], returns.age_amount[group]
    older_people = np.zeros(len(group))
    if by_age:
        older_share, extra_if_older, people = older_returns(returns)
        averaged = np.isin(returns.status, (_JOINT, _SINGLE))
        extra_if_younger = np.where(averaged, 0.0, returns.age_amount[:, 0, 0, 0])
        share = np.concatenate([share * (1.0 - older_share[group]), share * older_share[group]])
        extra = by_group(np.concatenate([extra_if_younger[group], extra_if_older[group]]))
        older_people = np.concatenate([older_people, people[group]])
        group, column = np.tile(group, 2), np.tile(column, 2)
    who = replace(
        returns,
        **{field.name: getattr(returns, field.name)[group] for field in fields(returns)},
    )
    who = replace(who, age_amount=extra)
    income = who.income
    # There are fewer children for each return than in 2023.
    more_returns = returns.count.sum() / returns_of_2023().count.sum()
    fewer = _children_under_17(year) / _children_under_17(FIT_YEAR) / more_returns
    children = by_group(families.children[group, column] * fewer)
    other_dependents = by_group(families.other_dependents[group, column] * fewer)
    filers = np.where(who.status == _JOINT, 2.0, 1.0) - families.claimed[group]

    floors, shares, income_2017 = _work_costs_of_2017()
    since_2017 = (
        series(edition, "rev_iit_agi")[year] * 1e3 / series(edition, RETURNS)[year] / income_2017
    )
    work_costs = shares[np.searchsorted(floors, income / since_2017, side="right") - 1]
    return _Rows(
        who=replace(who, people=by_group(filers) + children + other_dependents),
        income=income,
        returns=(
            who.count
            * by_group(share)
            / INCOME_SLICES
            * np.diff(ndtr(_EDGES))[:, None]
            * np.diff(ndtr(_EDGES))
        ),
        taxes=income * np.swapaxes(_cells(who.taxes_center, who.taxes_spread), 2, 3),
        others=income * _cells(who.others_center, who.others_spread),
        work_costs=income * work_costs,
        children=children,
        with_number=by_group(families.with_number[group, column]),
        with_parents_number=by_group(families.with_parents_number[group, column]),
        other_dependents=other_dependents,
        for_older_people=(
            senior_deduction(year, income, older_people, who.status == _JOINT) if by_age else 0.0
        ),
    )


# ---------------------------------------------------------------------------
# The tax
# ---------------------------------------------------------------------------


def _taxes_under(
    law: FamilyLaw, rows: _Rows, also_deducted: np.ndarray | float = 0.0
) -> BothTaxes:
    """The regular tax and the minimum tax of every return, before credits."""
    tax_law = law.tax.of(rows.who.status)
    listed = rows.taxes
    if law.cap is not None:
        listed = np.minimum(listed, law.cap.caps_at(rows.income, rows.who.is_separate))
    if law.work_costs:
        standard = tax_law.standard_deduction + rows.who.age_amount * tax_law.age_amount_growth
        listed = listed + np.where(listed + rows.others > standard, rows.work_costs, 0.0)
    return both_taxes(
        tax_law,
        rows.who,
        rows.income,
        taxes=listed,
        others=rows.others,
        below_the_line=also_deducted + (rows.for_older_people if law.older_people else 0.0),
    )


class YearTotals(NamedTuple):
    """The income tax of one year under one law, in billions of dollars and millions of returns."""

    #: After the child credit, with its refunds taken off.
    tax: float
    before_credits: float
    child_credit: float
    minimum_tax: float
    minimum_tax_returns: float


def _credited(credit: ChildCredit, rows: _Rows, owed: np.ndarray) -> np.ndarray:
    """The child credit of every return, off the tax and paid out.

    Some returns have children who do not count for want of a Social Security number. Those
    children bring the credit for other dependents.
    """
    phase_out = by_group(np.array(credit.phase_out)[rows.who.status])
    dependents = (rows.children, rows.other_dependents)
    amount = sum(credit.split(owed, rows.income, *dependents, phase_out))
    if not credit.child_needs_number:
        return np.asarray(amount)
    counted = rows.with_parents_number if credit.parent_needs_number else rows.with_number
    dependents = (np.zeros_like(rows.children), rows.children + rows.other_dependents)
    without = sum(credit.split(owed, rows.income, *dependents, phase_out))
    return np.asarray(counted * amount + (1.0 - counted) * without)


def _law(edition: str, year: int, target: Target, parts: tuple[str, ...], lifted: bool) -> FamilyLaw:
    """The older law with some parts of ``target`` in place."""
    law = older_law(edition, year)
    new = (law_of_2017 if target is Target.ACT_OF_2017 else law_of_2025)(edition, year)
    for part in parts:
        law = law.with_part(part, new)
    return replace(law, cap=None) if lifted and year > LAST_YEAR else law


@lru_cache(maxsize=4)
def _taxed(
    edition: str, year: int, target: Target, parts: tuple[str, ...], lifted: bool
) -> tuple[FamilyLaw, BothTaxes]:
    """The older law with some parts of ``target`` in place, and the taxes under it."""
    law = _law(edition, year, target, parts, lifted)
    return law, _taxes_under(law, _rows(edition, year, target is Target.ACT_OF_2025))


@lru_cache(maxsize=512)
def totals(
    edition: str,
    year: int,
    parts: tuple[str, ...] = (),
    target: Target = Target.ACT_OF_2017,
    *,
    cap_lifted: bool = False,
) -> YearTotals:
    """The tax of one year on the older law with ``parts`` of the new one in place."""
    rows = _rows(edition, year, target is Target.ACT_OF_2025)
    # The child credit comes off a tax that it does not change.
    of_the_tax = tuple(part for part in parts if part != "ctc_expansion")
    _, (_, regular, minimum) = _taxed(edition, year, target, of_the_tax, cap_lifted)
    owed = np.maximum(regular, minimum)
    credit = _law(edition, year, target, parts, cap_lifted).child_credit
    before = float((rows.returns * owed).sum())
    credited = float((rows.returns * _credited(credit, rows, owed)).sum())
    on_minimum = minimum > regular + 1.0
    return YearTotals(
        tax=(before - credited) / 1e9,
        before_credits=before / 1e9,
        child_credit=credited / 1e9,
        minimum_tax=float((rows.returns * (owed - regular)).sum()) / 1e9,
        minimum_tax_returns=float(np.where(on_minimum, rows.returns, 0.0).sum()) / 1e6,
    )


def _marginal(law: YearLaw, ordinary: np.ndarray) -> np.ndarray:
    """The rate on the last dollar of ``ordinary`` income."""
    rate = np.full(ordinary.shape, law.rates[0])
    for bracket in range(1, len(law.rates)):
        rate += np.where(
            ordinary > law.brackets[bracket], law.rates[bracket] - law.rates[bracket - 1], 0.0
        )
    return rate


@lru_cache(maxsize=64)
def response_to_the_rates(
    edition: str, year: int, before: tuple[str, ...] = (), target: Target = Target.ACT_OF_2017
) -> float:
    """The tax on the income that people add when the rates change, in billions of dollars.

    ``before`` are the parts that are in place already. A return that pays the minimum tax on
    either side of the change keeps the minimum tax's own rate and does not respond.
    """
    rows = _rows(edition, year, target is Target.ACT_OF_2025)
    old, taxes_old = _taxed(edition, year, target, before, False)
    new, taxes_new = _taxed(edition, year, target, (*before, "rate_cuts"), False)
    law_old, law_new = old.tax.of(rows.who.status), new.tax.of(rows.who.status)
    rate = _marginal(law_old, taxes_old.ordinary)
    change = rate - _marginal(law_new, taxes_old.ordinary)
    elasticity = np.where(
        taxes_old.ordinary > law_old.brackets[-1], TOP_BRACKET_ELASTICITY, OTHER_ELASTICITY
    )
    responds = (taxes_old.regular >= taxes_old.minimum) & (taxes_new.regular >= taxes_new.minimum)
    added = elasticity * change / (1.0 - rate) * taxes_old.ordinary * rate
    return float((rows.returns * np.where(responds, added, 0.0)).sum()) / 1e9


# ---------------------------------------------------------------------------
# The tax on pay
# ---------------------------------------------------------------------------


class TaxOnPay(NamedTuple):
    """The income tax on pay under one law, as shares. The weights are pay."""

    on_the_last_dollar: float
    #: Tax over all income.
    on_average: float


#: One more dollar of pay is measured on this share more of it.
_MORE_PAY = 0.01


def _share_of_pay() -> np.ndarray:
    """Pay over income in the IRS's class of each group of returns, in 2023."""
    from .data.irs_soi import IRSSOIData

    pay = np.array(income_by_kind(FIT_YEAR))[:, list(KINDS).index("wages")]
    income = np.array([cell.total_agi for cell in IRSSOIData().get_bracket_distribution(FIT_YEAR)])
    place = [place_of_class(FIT_YEAR, floor) for floor in class_floors()]
    return np.asarray(pay[place] / income[place])


def tax_on_pay(
    edition: str, year: int, *, state_taxes_follow: bool = False
) -> tuple[TaxOnPay, TaxOnPay]:
    """What the law before the 2025 law took from pay in ``year``, and what that law takes.

    The second one has all of the 2025 law's parts for families, with its cap on state and
    local taxes and its deductions for tips, overtime and car loans. More pay leaves gains,
    business income and everything that a family deducts as they are in dollars. With
    ``state_taxes_follow`` its state and local taxes rise in step with its income. The earned
    income credit is the same under both laws and is left out.
    """
    rows = _rows(edition, year, by_age=True)
    returns = returns_of(edition, year)
    # As in _rows: first the returns without an older person, then those with one.
    group = np.nonzero(_families().share)[0]
    older_share, _, people = older_returns(returns)
    older = np.concatenate([np.zeros(len(group)), people[group]])
    on_pay_and_cars = np.broadcast_to(
        pay_and_car_deductions(year, returns, older_share), returns.income.shape
    )[group]
    of_2025 = np.concatenate([on_pay_and_cars, np.zeros_like(on_pay_and_cars)])

    share = by_group(np.tile(_share_of_pay()[group], 2))
    added = _MORE_PAY * share * rows.income
    income = rows.income + added
    as_before = rows.income / income
    who = replace(
        rows.who,
        gains_share=rows.who.gains_share * as_before,
        business_share=rows.who.business_share * as_before,
    )
    paid_more = rows._replace(
        who=who,
        income=income,
        for_older_people=senior_deduction(year, income, older, who.status == _JOINT),
        taxes=rows.taxes / as_before if state_taxes_follow else rows.taxes,
    )

    def under(law: FamilyLaw, also_deducted: np.ndarray | float) -> TaxOnPay:
        taxes = []
        for each in (rows, paid_more):
            _, regular, minimum = _taxes_under(law, each, also_deducted)
            owed = np.maximum(regular, minimum)
            taxes.append(owed - _credited(law.child_credit, each, owed))
        now, then = taxes
        more = float((rows.returns * added).sum())
        return TaxOnPay(
            on_the_last_dollar=float((rows.returns * (then - now)).sum()) / more,
            on_average=float((rows.returns * share * now).sum()) * _MORE_PAY / more,
        )

    return under(older_law(edition, year), 0.0), under(law_of_2025(edition, year), of_2025)


# ---------------------------------------------------------------------------
# What a part costs
# ---------------------------------------------------------------------------


def _grown(now: float, then: float, ahead: float) -> float:
    """``now`` after its growth since ``then``, ``ahead`` times over."""
    return now * (now / then) ** ahead if then else now


#: In a year that the projection does not reach, a part keeps its average growth over this many
#: of the projection's last years.
YEARS_OF_GROWTH = 3


@lru_cache(maxsize=256)
def parts_in(
    edition: str,
    year: int,
    parts: tuple[str, ...] = CBO_ORDER,
    target: Target = Target.ACT_OF_2017,
    *,
    cap_lifted: bool = False,
) -> tuple[tuple[str, TimedPart], ...]:
    """What each part does to the income tax of one tax year, in billions of dollars.

    Minus lowers the tax. A response has the sign of the change that it shrinks. A part is
    counted on top of the ones before it, so ``parts`` has to be in the order to count them in.
    With ``cap_lifted`` a last step ends the cap on state and local taxes.
    """
    if target is Target.ACT_OF_2017 and year <= LAST_YEAR:
        # The law is still in force.
        kept = (*parts, SALT_CAP_LIFTED) if cap_lifted else parts
        return tuple((part, TimedPart(ARRIVALS[part], 0.0, 0.0)) for part in kept)
    last = max(series(edition, "rev_iit_agi"))
    if year > last:
        # The law ends in no later projection, so nothing else will ever cover this year.
        latest, earlier = (
            parts_in(edition, one, parts, target, cap_lifted=cap_lifted)
            for one in (last, last - YEARS_OF_GROWTH)
        )
        ahead = (year - last) / YEARS_OF_GROWTH
        return tuple(
            (
                part,
                TimedPart(
                    now.arrival,
                    _grown(now.static, then.static, ahead),
                    _grown(now.response, then.response, ahead),
                ),
            )
            for (part, now), (_, then) in zip(latest, earlier, strict=True)
        )
    found: list[tuple[str, TimedPart]] = []
    late = AFTER_THE_YEAR if target is Target.ACT_OF_2025 and year == LAST_YEAR else None
    before = totals(edition, year, (), target).tax
    for number, part in enumerate(parts, start=1):
        after = totals(edition, year, parts[:number], target).tax
        response = 0.0
        if part == "rate_cuts":
            response = response_to_the_rates(edition, year, parts[: number - 1], target)
        found.append((part, TimedPart(late or ARRIVALS[part], after - before, -response)))
        before = after
    if cap_lifted:
        lifted = totals(edition, year, parts, target, cap_lifted=True).tax
        found.append((SALT_CAP_LIFTED, TimedPart(ARRIVALS[SALT_CAP_LIFTED], lifted - before, 0.0)))
    return tuple(found)
