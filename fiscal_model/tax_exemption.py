"""
An income tax that starts at a higher income: a limit on what most people owe.

A bill such as the Working Americans' Tax Cut Act (S. 4083) keeps today's rates and
deductions and adds a limit. The income tax before credits may not exceed a share of the
income above an exemption, for people up to some multiple of that exemption. Below the
exemption the limit is zero, and at the top of its reach it is about today's tax.

How it works
------------
1. The returns are those that price the deduction for state and local taxes
   (:mod:`fiscal_model.salt_itemizers`): the IRS's of 2023 in 15 income classes and 4
   filing statuses, with who itemizes, on the incomes that CBO projects for each year.
2. Each return owes the smaller of today's tax and the limit.
3. The child credit comes after that. Families whose tax is smaller than their credit get
   part of it as a refund, so a lower tax takes the other part away. How many children with
   the Social Security numbers that the credit asks for the returns have comes from the
   household file, by filing status and income class.
4. Other credits take the same share of the tax that is left as they do today. The share
   is what brings the model's tax of 2023 to the IRS table's tax after credits. A part of
   them, such as the earned income credit, is paid out when the tax falls. The IRS says how
   large that part is in each income class.
5. The limit counts Social Security benefits that are not taxed. The extra standard
   deduction in the IRS table says which returns belong to older people, and the survey
   says what their benefits are. They grow with what CBO expects Social Security to pay. The
   number of returns with benefits is scaled so that the taxed part comes to CBO's
   projection of it.
6. Today's tax has the deductions of the 2025 law beside the standard one, for older people,
   tips, overtime, car loans and gifts (:mod:`fiscal_model.additional_deductions`).

No response is added. The Joint Committee on Taxation measured an elasticity of taxable
income of 0.00 to 0.06 where the old 15 percent bracket ended (JCX-2-17, part IV).

Limits
------
* Returns with less than $15,000 of income in 2023 are left out. They owe almost nothing.
* Earnings are taken to be a family's whole income, for the refund of the child credit.
* How many older people a joint return has, 1.7, is an assumption.

``planning/lanes/REVIEW_congress_exemption.md`` has the checks.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import pairwise
from typing import NamedTuple

import numpy as np

from .additional_deductions import (
    GIFTS_COST,
    gifts_without_itemizing,
    pay_and_car_deductions,
    refundable_share_by_class,
    senior_deduction,
)
from .cbo_income_detail import series
from .cbo_tax_parameters import CPI_U, parameter, price_factor
from .credits_core import CTC_CURRENT_LAW
from .data.irs_soi import IRSSOIData
from .edition import current_edition
from .microsim.work_numbers import children_who_count, number_rules
from .policies_core import PolicyType, TaxPolicy
from .receipts_timing import RATES, TimedPart
from .salt_itemizers import (
    FIT_YEAR,
    GIFT_RULES_FROM,
    STATUSES,
    RestOfLaw,
    Returns,
    YearLaw,
    by_group,
    class_floors,
    income_tax,
    law_in,
    other_deductions,
    returns_of,
    returns_of_2023,
    who_itemizes,
)
from .tax_expenditures_core import salt_cap_schedule

_JOINT = STATUSES.index("joint")
_HEAD = STATUSES.index("head_of_household")
_SINGLE = STATUSES.index("single")

#: Older people on a joint return that has at least one. An assumption.
OLDER_PER_COUPLE = 1.7
#: 26 U.S.C. 86(c): where benefits start to be taxed, by couples and others. Fixed in dollars.
BENEFIT_LINES = ((32_000.0, 44_000.0), (25_000.0, 34_000.0))


@dataclass(frozen=True)
class TaxLimit:
    """A limit on the income tax before credits."""

    #: The exemption of a single person, in dollars of ``amounts_for``.
    exemption: float
    #: Other filers' exemption over a single person's.
    joint: float
    head_of_household: float
    #: The most that is owed, as a share of the income above the exemption.
    rate: float
    #: The limit applies below this multiple of the exemption.
    reach: float
    amounts_for: int

    def exemptions(self, year: int) -> np.ndarray:
        """The exemption in ``year``, along ``STATUSES``. It rises with the CPI-U."""
        by_status = np.ones(len(STATUSES))
        by_status[_JOINT] = self.joint
        by_status[_HEAD] = self.head_of_household
        first = min(self.amounts_for, year)
        raised = price_factor(current_edition(), first, year, index=CPI_U)
        return np.asarray(by_status * self.exemption * raised)


@dataclass(frozen=True)
class TaxCutYear:
    """One tax year, in billions of dollars and millions of returns."""

    cost: float
    #: Returns that pay less, have no income above the exemption, or are within the reach.
    winners: float
    below_exemption: float
    within_reach: float
    #: Today's tax, before and after credits but without refunds, by group of returns.
    tax_before_credits: tuple[float, ...]
    tax_after_credits: tuple[float, ...]
    #: Today's child credit, and the part of it that is paid as a refund.
    child_credit: float
    child_credit_refunds: float
    untaxed_benefits: float


@dataclass(frozen=True)
class _Kind:
    """One kind of return in each group: its share, its age amount and its benefits."""

    share: np.ndarray
    age_amount: np.ndarray
    older_people: np.ndarray
    benefits: np.ndarray


def survey_families(year: int) -> tuple[np.ndarray, np.ndarray]:
    """``(shares, children)`` from the household file's returns.

    Both have a row for each group of returns and a column for no, one, two, and three or more
    children under 17. The children are those who bring the child credit of ``year``, which
    asks for Social Security numbers.
    """
    return _families_with_children(**number_rules(year))


@lru_cache(maxsize=3)
def _families_with_children(
    ctc_child_needs_number: bool, ctc_parent_needs_number: bool
) -> tuple[np.ndarray, np.ndarray]:
    from .microsim import engine
    from .microsim.population import load_filed_returns

    families = load_filed_returns()
    weight = families["weight"].to_numpy(float)
    income = families["agi"].to_numpy(float)
    count = np.sum(
        [
            children_who_count(
                families,
                band,
                child_needs_number=ctc_child_needs_number,
                parent_needs_number=ctc_parent_needs_number,
            )
            for band in ("dependents_under_6", "dependents_6_to_16")
        ],
        axis=0,
    )
    status_on_file = engine.filing_status(families)
    with_status = {
        _JOINT: status_on_file == engine.MARRIED,
        _HEAD: status_on_file == engine.HEAD_OF_HOUSEHOLD,
        _SINGLE: status_on_file == engine.SINGLE,
    }

    who = returns_of_2023()
    floors = class_floors()
    shares = np.zeros((len(who.status), 4))
    shares[:, 0] = 1.0
    children = np.tile(np.array([0.0, 1.0, 2.0, 3.0]), (len(who.status), 1))
    ceilings = {floor: ceiling for floor, ceiling in pairwise(floors) if ceiling > floor}
    for group, status in enumerate(who.status):
        if status not in with_status:
            continue
        floor = floors[group]
        here = with_status[status] & (income >= floor) & (income < ceilings.get(floor, np.inf))
        total = weight[here].sum()
        if total <= 0.0:
            # The file has no head of household in the highest classes. They are like the one
            # below, which is a full set of filing statuses back.
            below = group - len(STATUSES)
            shares[group], children[group] = shares[below], children[below]
            continue
        for column in range(4):
            these = here & ((count == column) if column < 3 else (count >= 3))
            shares[group, column] = weight[these].sum() / total
            if column == 3 and these.any():
                children[group, 3] = np.average(count[these], weights=weight[these])
    return shares, children


@lru_cache(maxsize=1)
def survey_benefits() -> tuple[np.ndarray, np.ndarray]:
    """``(with_benefits, benefits)`` from the household file's returns.

    ``with_benefits`` is the share of older couples and of other older filers that get Social
    Security, and ``benefits`` the average of each third of them.
    """
    from .microsim import engine
    from .microsim.population import load_filed_returns

    families = load_filed_returns()
    weight = families["weight"].to_numpy(float)
    couple = engine.filing_status(families) == engine.MARRIED
    amounts = families["social_security"].to_numpy(float)
    older = families["age_head"].to_numpy(float) >= 65
    with_benefits, benefits = np.zeros(2), np.zeros((2, 3))
    for row, group_of in enumerate((couple, ~couple)):
        paid = older & group_of & (amounts > 0)
        with_benefits[row] = weight[paid].sum() / weight[older & group_of].sum()
        order = np.argsort(amounts[paid], kind="stable")
        value, size = amounts[paid][order], weight[paid][order]
        # The last rank has to be exactly 1. Over a separate sum it can round to a bit more,
        # and then the return with the largest benefits is in no third.
        rank = np.cumsum(size)
        rank /= rank[-1]
        for third in range(3):
            in_third = (rank > third / 3) & (rank <= (third + 1) / 3)
            benefits[row, third] = np.average(value[in_third], weights=size[in_third])
    return with_benefits, benefits


def older_returns(who: Returns) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(share, extra standard deduction, people)`` of the returns of older people.

    The IRS table gives the extra deduction of the average return in a class. Heads of
    household and separate filers have little of it, and none of them count as older.
    """
    edition = current_edition()
    each = parameter(edition, "tp_additional_deduction_mfj_mfs", FIT_YEAR)
    alone = parameter(edition, "tp_additional_deduction_single_hoh", FIT_YEAR)
    joint, single = who.status == _JOINT, who.status == _SINGLE
    if_older = np.where(joint, each * OLDER_PER_COUPLE, alone)
    share = np.clip(who.age_amount[:, 0, 0, 0] / if_older, 0.0, 1.0)
    return (
        np.where(joint | single, share, 0.0),
        if_older,
        np.where(joint, OLDER_PER_COUPLE, 1.0),
    )


def _benefits_growth(edition: str, year: int) -> float:
    """How much the benefits of one return grow after 2023: CBO's outlays, for each return."""
    from .microsim.families_by_year import benefits_over_2023

    more_returns = returns_of(edition, year).count.sum() / returns_of_2023().count.sum()
    return float(benefits_over_2023(edition, year) / more_returns)


@lru_cache(maxsize=64)
def _returns_with_benefits(year: int, edition: str) -> tuple[float, ...]:
    """The share of each group of returns with Social Security benefits.

    Older people with benefits come first. They have too little of the taxed benefits
    that CBO projects, because people retire before 65 or are disabled, so the shares are
    scaled up to its amount.
    """
    who = returns_of(edition, year)
    joint = who.status == _JOINT
    older, _, _ = older_returns(who)
    with_benefits, benefits = survey_benefits()
    row = np.where(joint, 0, 1)
    share = older * with_benefits[row]
    taxed = 0.0
    some = np.flatnonzero(share)
    amounts = benefits[row[some]] * _benefits_growth(edition, year)
    untaxed = untaxed_benefits(
        who.income[some, None, :, 0, 0], amounts[:, :, None], couple=joint[some, None, None]
    )
    for at, group in enumerate(some):
        returns = who.count[group, 0, 0, 0] / who.income.shape[1] * share[group]
        for amount, left_out in zip(amounts[at], untaxed[at], strict=True):
            taxed += float((returns / benefits.shape[1] * (amount - left_out)).sum())
    projected = series(edition, "rev_iit_ss_benefits")[year] * 1e9
    return tuple(np.minimum(share * projected / taxed, 1.0))


def _kinds(who: Returns, year: int) -> Iterator[_Kind]:
    """Returns by age and by what their Social Security benefits are."""
    joint, single = who.status == _JOINT, who.status == _SINGLE
    older, if_older, people = older_returns(who)
    zero = np.zeros(len(who.status))
    # The other two filing statuses keep the average extra deduction.
    if_younger = np.where(joint | single, 0.0, who.age_amount[:, 0, 0, 0])
    receiving = np.array(_returns_with_benefits(year, current_edition()))
    older_receiving = np.minimum(older, receiving)
    younger_receiving = receiving - older_receiving

    yield _Kind(1.0 - older - younger_receiving, if_younger, zero, zero)
    yield _Kind(older - older_receiving, if_older, people, zero)
    _, benefits = survey_benefits()
    for amount in benefits[np.where(joint, 0, 1)].T:
        third = 1.0 / benefits.shape[1]
        yield _Kind(older_receiving * third, if_older, people, amount)
        yield _Kind(younger_receiving * third, if_younger, zero, amount)


def untaxed_benefits(
    income: np.ndarray, benefits: float | np.ndarray, *, couple: bool | np.ndarray
) -> np.ndarray:
    """Social Security benefits left out of an adjusted gross income of ``income``.

    26 U.S.C. 86 taxes up to 85% of the benefits, by the other income plus half of the
    benefits. The income given here already holds the taxed part, so the other income is
    found by halving the interval it can be in.
    """
    income = np.asarray(income, dtype=float)
    base = np.where(couple, BENEFIT_LINES[0][0], BENEFIT_LINES[1][0])
    higher = np.where(couple, BENEFIT_LINES[0][1], BENEFIT_LINES[1][1])

    def taxed(other: np.ndarray) -> np.ndarray:
        combined = other + benefits / 2.0
        at_half = np.minimum(np.clip(combined - base, 0.0, higher - base), benefits) / 2.0
        above = 0.85 * np.maximum(combined - higher, 0.0)
        return np.asarray(np.minimum(at_half + above, 0.85 * benefits))

    low, high = income - 0.85 * benefits, income + 0.0
    for _ in range(40):
        middle = (low + high) / 2.0
        too_high = middle + taxed(middle) > income
        low, high = np.where(too_high, low, middle), np.where(too_high, middle, high)
    return np.asarray(benefits - taxed(high))


@dataclass(frozen=True)
class ChildCredit:
    """Today's child credit in one year."""

    amount: float
    refundable: float
    threshold: float
    rate: float

    @classmethod
    def of(cls, year: int) -> ChildCredit:
        edition = current_edition()
        return cls(
            amount=parameter(edition, "tp_ctc_per_child", year),
            refundable=parameter(edition, "tp_ctc_max_refundable", year),
            threshold=parameter(edition, "tp_ctc_refund_threshold", year),
            rate=parameter(edition, "tp_ctc_refund_rate", year) / 100.0,
        )

    def split(
        self, tax: np.ndarray, income: np.ndarray, children: np.ndarray, start: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """``(taken off the tax, paid as a refund)``."""
        full = self.amount * children
        full = np.maximum(full - 0.05 * np.maximum(income - start, 0.0), 0.0)
        used = np.minimum(tax, full)
        refund = np.minimum(full - used, self.refundable * children)
        earned = self.rate * np.maximum(income - self.threshold, 0.0)
        return used, np.minimum(refund, earned)


class _Prepared(NamedTuple):
    """One kind of return in one year, with all that neither a limit nor a gift changes."""

    these: Returns
    #: The state and local taxes that each return deducts when it itemizes.
    taxes: np.ndarray
    #: Deductions that need no itemizing, without the one for gifts.
    beside: np.ndarray
    benefits: np.ndarray
    #: The other deductions and the number of returns, for the returns that take the standard
    #: deduction and then for those that itemize.
    standard: tuple[np.ndarray, np.ndarray]
    itemized: tuple[np.ndarray, np.ndarray]


def _returns_in(year: int, edition: str, counted: bool) -> Returns:
    """The returns of a year. ``counted`` takes those of 2023 as the IRS has them."""
    return returns_of_2023() if counted else returns_of(edition, year)


@lru_cache(maxsize=1)
def _prepared(year: int, edition: str, counted: bool) -> tuple[_Prepared, ...]:
    """Every kind of return of ``year``. The search for the share of gifts runs one year 13 times."""
    who = _returns_in(year, edition, counted)
    joint = who.status == _JOINT
    law: YearLaw = law_in(year, edition, RestOfLaw.TODAY).of(who.status)
    income = who.income
    older_share, _, _ = older_returns(who)
    on_pay_and_cars = pay_and_car_deductions(year, who, older_share)
    out = []
    for kind in _kinds(who, year):
        if not kind.share.any():
            continue
        these = replace(who, age_amount=by_group(kind.age_amount))
        laid_out = who_itemizes(law, these, income, salt_cap_schedule(year))
        beside = senior_deduction(year, income, kind.older_people, joint)
        if not kind.older_people.any():
            beside = beside + on_pay_and_cars
        untaxed = np.zeros_like(income)
        some = np.flatnonzero(kind.benefits)
        if len(some):
            untaxed[some] = untaxed_benefits(
                income[some],
                by_group(kind.benefits[some]) * _benefits_growth(edition, year),
                couple=by_group(joint[some]),
            )
        first = laid_out.take_standard
        parts = []
        for low, high, points in ((np.zeros_like(first), first, 1), (first, np.ones_like(first), 8)):
            others, group_returns = other_deductions(these, laid_out, low, high, points)
            parts.append((others, group_returns * by_group(kind.share)))
        out.append(_Prepared(these, laid_out.allowed, np.asarray(beside), untaxed, *parts))
    return tuple(out)


def _run(
    year: int,
    limit: TaxLimit | None,
    others_share: np.ndarray,
    gifts_share: float,
    *,
    itemizers: bool = True,
    counted: bool = False,
) -> TaxCutYear:
    """Today's tax and the limited one for every return of ``year``.

    ``itemizers`` can leave out the returns that itemize, which are most of the work.
    ``counted`` takes the returns of 2023 as the IRS has them, and not as CBO expected them.
    """
    edition = current_edition()
    who = _returns_in(year, edition, counted)
    joint = who.status == _JOINT
    law: YearLaw = law_in(year, edition, RestOfLaw.TODAY).of(who.status)
    income = who.income
    credit = ChildCredit.of(year)
    start = by_group(
        np.where(
            joint,
            CTC_CURRENT_LAW["phase_out_start_married"],
            CTC_CURRENT_LAW["phase_out_start_single"],
        )
    )
    family_shares, children = survey_families(year)
    keep = 1.0 - by_group(others_share)
    # What refundable credits no longer take off the tax is paid out.
    freed = np.minimum(keep + by_group(np.array(refundable_share_by_class())), 1.0)
    gifts = gifts_without_itemizing(year, income, joint, gifts_share)
    exemption = by_group(limit.exemptions(year)[who.status]) if limit else np.zeros_like(start)

    cost = winners = below = within = credits = refunds = benefits_untaxed = 0.0
    before, after = np.zeros(len(who.status)), np.zeros(len(who.status))
    for kind in _prepared(year, edition, counted):
        counted = income + kind.benefits
        halves = [(kind.standard, kind.beside + gifts), (kind.itemized, kind.beside)]
        for (others, group_returns), deducted in halves[: 2 if itemizers else 1]:
            tax, _ = income_tax(
                law, kind.these, income, taxes=kind.taxes, others=others, below_the_line=deducted
            )
            limited = tax
            if limit is not None:
                most = limit.rate * np.maximum(counted - exemption, 0.0)
                limited = np.where(
                    counted < limit.reach * exemption, np.minimum(tax, most), tax
                )
                below += float((group_returns * (counted < exemption)).sum())
                within += float((group_returns * (counted < limit.reach * exemption)).sum())
            benefits_untaxed += float((group_returns * kind.benefits).sum())
            for column in range(family_shares.shape[1]):
                if not family_shares[:, column].any():
                    continue
                number = by_group(children[:, column])
                returns = group_returns * by_group(family_shares[:, column])
                used, refund = credit.split(tax, income, number, start)
                used_limited, refund_limited = credit.split(limited, income, number, start)
                owed = (tax - used) * keep
                less = (tax - used) - (limited - used_limited)
                gain = less * freed - refund + refund_limited
                cost += float((returns * gain).sum())
                winners += float((returns * (gain > 1.0)).sum())
                credits += float((returns * (used + refund)).sum())
                refunds += float((returns * refund).sum())
                before += (returns * tax).sum(axis=(1, 2, 3))
                after += (returns * owed).sum(axis=(1, 2, 3))
    return TaxCutYear(
        cost=cost / 1e9,
        winners=winners / 1e6,
        below_exemption=below / 1e6,
        within_reach=within / 1e6,
        tax_before_credits=tuple(before / 1e9),
        tax_after_credits=tuple(after / 1e9),
        child_credit=credits / 1e9,
        child_credit_refunds=refunds / 1e9,
        untaxed_benefits=benefits_untaxed / 1e9,
    )


@lru_cache(maxsize=4)
def share_of_other_credits(edition: str) -> tuple[float, ...]:
    """What other credits take of the tax left after the child credit, by group of returns.

    The model's tax of 2023 after the child credit is set beside the IRS table's tax after
    credits, for the same filing status and income class.
    """
    who = returns_of_2023()
    nobody = np.zeros(len(who.status))
    model = _run(FIT_YEAR, None, nobody, 0.0, counted=True).tax_after_credits
    table = IRSSOIData().get_bracket_distribution_by_status(FIT_YEAR)
    shares = []
    for group, floor in enumerate(class_floors()):
        cells = table[STATUSES[int(who.status[group])]]
        owed = next(cell.total_tax for cell in cells if cell.agi_floor == floor)
        left = model[group]
        shares.append(float(np.clip(1.0 - owed / left, 0.0, 0.9)) if left > 0.0 else 0.0)
    return tuple(shares)


@lru_cache(maxsize=8)
def share_given_to_charity(edition: str) -> float:
    """The share of income in gifts at which their deduction costs what JCT expects."""
    others = np.array(share_of_other_credits(edition))

    # Who itemizes deducts gifts there, so those returns are the same with any share.
    def collected(share: float) -> float:
        run = _run(GIFT_RULES_FROM, None, others, share, itemizers=False)
        return (sum(run.tax_after_credits) - run.child_credit_refunds) * 1e9

    without = collected(0.0)
    low, high = 0.0, 0.05
    for _ in range(12):
        share = (low + high) / 2.0
        if without - collected(share) < GIFTS_COST:
            low = share
        else:
            high = share
    return (low + high) / 2.0


@lru_cache(maxsize=256)
def _tax_cut(year: int, limit: TaxLimit, edition: str) -> TaxCutYear:
    return _run(year, limit, np.array(share_of_other_credits(edition)), share_given_to_charity(edition))


def tax_cut(year: int, limit: TaxLimit) -> TaxCutYear:
    """What the limit costs in one tax year, on today's law and CBO's projection."""
    return _tax_cut(int(year), limit, current_edition())


#: Section 2 of the Working Americans' Tax Cut Act, S. 4083 of the 119th Congress.
WORKING_AMERICANS_LIMIT = TaxLimit(
    exemption=46_000.0,
    joint=2.0,
    head_of_household=1.4,
    rate=0.255,
    reach=1.75,
    amounts_for=2026,
)


@dataclass
class IncomeTaxLimitPolicy(TaxPolicy):
    """A limit on the income tax before credits, worked out for each year."""

    policy_type: PolicyType = PolicyType.INCOME_TAX
    limit: TaxLimit = WORKING_AMERICANS_LIMIT
    #: No response is added, for the reason given at the top of this module.
    taxable_income_elasticity: float = 0.0

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
    ) -> float:
        """The first year. The engine asks for each year separately."""
        return -tax_cut(self.start_year, self.limit).cost

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
    ) -> float:
        return -tax_cut(self.start_year if year is None else year, self.limit).cost

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        return 0.0

    def timed_parts(self, year: int, static: float, response: float) -> tuple[TimedPart, ...]:
        """A limit on the tax lowers what is withheld, as a change of the rates does."""
        return (TimedPart(RATES, static, response),)


def create_working_americans_tax_cut() -> IncomeTaxLimitPolicy:
    """The tax cut of the Working Americans' Tax Cut Act, without its surtax.

    The surtax is :func:`fiscal_model.surtax.create_working_americans_surtax`.
    """
    return IncomeTaxLimitPolicy(
        name="Working Americans' Tax Cut Act: the tax cut",
        description="No income tax up to $46,000 for one person, and a limit on it up to $80,500",
        start_year=2026,
    )
