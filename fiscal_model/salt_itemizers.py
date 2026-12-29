"""
What the deduction for state and local taxes is worth.

A taxpayer deducts either the standard deduction or a list of itemized
deductions, whichever is larger. State and local taxes are on the list, up to a
cap. Raise the cap and two things happen. People who itemize already deduct
more, and people who take the standard deduction start to itemize. A table of
today's itemizers shows only the first group, so this module works out who
itemizes.

How it works
------------
1. ``scripts/fit_salt_itemizers.py`` reads IRS tables for 2023. For 15 income
   classes and 4 filing statuses it finds how much state and local taxes vary,
   and how much other deductions vary, so that the right number of returns
   itemizes the right amounts.
2. The returns of a year have the incomes that CBO projects for it: its number of
   returns, each kind of income and the shares of the highest incomes
   (:mod:`fiscal_model.income_classes`). Taxes and other deductions keep their share
   of the income of their class.
3. Each year, every group of returns takes the larger deduction under that year's
   law and pays income tax on what is left, the AMT included.
4. Since 2026 people who itemize deduct only gifts above 0.5% of income, and people
   who do not may deduct up to $1,000 of gifts, couples up to $2,000. How many
   itemizers give, and how much, comes from the IRS too, by income class.

The cost of the deduction is the tax without it less the tax with it. A return
that would stop itemizing without it falls back on the standard deduction. The
score of a new cap is the difference between two such costs.

No response is added. CBO says that people would change their spending and that
states would change their taxes, and gives no size for it
(https://www.cbo.gov/publication/58635).

Limits
------
* Taxes in the 2023 tables leave out what businesses pay for their owners, which
  is a way around the cap.
* Gifts are taken to be as unequal as the other deductions of a group.
* CBO expects many more itemizers after 2029 than this gives.

``planning/lanes/REVIEW_salt_method.md`` has the checks against IRS counts and the
Joint Committee's cost of the deduction, ``planning/lanes/REVIEW_gift_rules.md`` the
two rules on gifts, and ``planning/lanes/REVIEW_incomes_of_each_year.md`` the incomes.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, fields, replace
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np
from scipy.special import ndtr, ndtri

from .cbo_income_detail import series
from .cbo_tax_parameters import (
    BRACKET_COUNT,
    FILING_STATUS_SUFFIX,
    bracket_floor,
    ordinary_rate,
    parameter,
    price_factor,
)
from .data.class_density import class_index
from .edition import current_edition
from .income_classes import growth_by_class, growth_on, place_of_class

if TYPE_CHECKING:
    from .tax_expenditures_core import SaltCapYear

FIT_PATH = (
    Path(__file__).resolve().parent
    / "data_files" / "tax_expenditures" / "salt_itemizer_fit_2023.csv"
)

STATUSES = ("joint", "separate", "head_of_household", "single")

#: The year of the IRS tables behind the fit.
FIT_YEAR = 2023

#: Groups of equal size that each income class is cut into.
INCOME_SLICES = 24
#: The class without a ceiling ends at this multiple of its floor.
OPEN_CLASS_WIDTH = 4000.0

#: Edges of the cells that state and local taxes are cut into, in standard
#: deviations. They are finer at the top, where the cap binds.
_TAX_EDGES = np.array(
    [-np.inf, -2.0, -1.5, -1.0, -0.6, -0.2, 0.2, 0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0, np.inf]
)

#: Income taxed at 15% and at 20% starts here in 2023, by filing status.
#: Rev. Proc. 2022-38, sec. 3.03.
GAINS_BRACKETS_2023 = np.array(
    [[89_250.0, 44_625.0, 59_750.0, 44_625.0], [553_850.0, 276_900.0, 523_050.0, 492_300.0]]
)
GAINS_RATES = (0.15, 0.20)
#: 26 U.S.C. 55(b)(1).
AMT_RATES = (0.26, 0.28)
#: From 2026 itemized deductions lose this share of income in the top bracket.
#: 26 U.S.C. 68, as amended by P.L. 119-21, sec. 70111.
TOP_BRACKET_LIMIT = 2 / 37

#: The first tax year of the 2025 law's two rules on gifts.
GIFT_RULES_FROM = 2026
#: Itemized gifts count above this share of income. 26 U.S.C. 170(b)(1)(I), P.L. 119-21,
#: sec. 70425.
GIFT_FLOOR = 0.005
#: The most that couples and others may deduct beside the standard deduction. Fixed in
#: dollars. 26 U.S.C. 170(p), P.L. 119-21, sec. 70424.
GIFT_LIMITS = (2_000.0, 1_000.0)

#: People on a return, for the older law's personal exemptions. Fitted to the
#: dependents, joint returns and heads of household of 2017 in
#: ``soi_2017_state_itemizers.csv``.
PEOPLE_PER_RETURN = np.array([3.00, 1.00, 2.87, 1.00])
#: The older law's exemptions phase out over this much income, half as much for
#: separate returns. Its limit on itemized deductions takes 3% of income above a
#: line, up to 80% of them.
_EXEMPTION_PHASEOUT_WIDTH = 122_500.0
_ITEMIZED_LIMIT_RATE = 0.03
_ITEMIZED_LIMIT_MOST = 0.80


class RestOfLaw(Enum):
    """The income tax around the deduction: rates, standard deduction, AMT, limits."""

    TODAY = "today"
    #: Today's without the two rules on gifts, which the Joint Committee's table on the 2025
    #: law counts after the cap on state and local taxes.
    TODAY_BEFORE_GIFT_RULES = "today_before_gift_rules"
    #: The 2017 law's individual provisions end after 2025, as it was written.
    ACT_OF_2017_ENDS = "act_of_2017_ends"
    #: They stay after 2025 as they were, rising with prices.
    ACT_OF_2017_STAYS = "act_of_2017_stays"

    @property
    def is_todays(self) -> bool:
        return self in (RestOfLaw.TODAY, RestOfLaw.TODAY_BEFORE_GIFT_RULES)


@dataclass(frozen=True)
class Returns:
    """The returns of 2023.

    The arrays share four axes: the income class and filing status, the income
    slice, the cell of state and local taxes, and the point of other deductions.
    """

    #: Position in ``STATUSES``, along the first axis only.
    status: np.ndarray
    count: np.ndarray
    income: np.ndarray
    people: np.ndarray
    #: What the average standard deduction claimed is above the basic amount.
    age_amount: np.ndarray
    #: Shares of income: gains and dividends at the lower rates, and the
    #: deduction for business income.
    gains_share: np.ndarray
    business_share: np.ndarray
    #: State and local taxes, and other itemized deductions, over income: the
    #: center and the spread of the logarithm.
    taxes_center: np.ndarray
    taxes_spread: np.ndarray
    others_center: np.ndarray
    others_spread: np.ndarray
    #: Among itemizers, the share who deduct gifts and what those deduct, over income.
    gift_chance: np.ndarray
    gift_share: np.ndarray

    @property
    def is_separate(self) -> np.ndarray:
        return np.asarray(self.status == STATUSES.index("separate"))[:, None, None, None]


def by_group(values: np.ndarray) -> np.ndarray:
    """One value for each income class and filing status, on the axes of :class:`Returns`."""
    return np.asarray(values, dtype=float)[:, None, None, None]


@dataclass(frozen=True)
class YearLaw:
    """One year's income tax. The last axis of an array runs over ``STATUSES``."""

    rates: tuple[float, ...]
    brackets: np.ndarray
    standard_deduction: np.ndarray
    #: The extra amounts for age and blindness, over 2023's.
    age_amount_growth: np.ndarray
    gains_brackets: np.ndarray
    amt_exemption: np.ndarray
    amt_phaseout_floor: np.ndarray
    amt_upper_floor: np.ndarray
    amt_phaseout_rate: float
    business_deduction: bool
    top_bracket_limit: bool
    #: The older law's exemption for each person, and where its two limits start.
    exemption: float
    exemption_phaseout_floor: np.ndarray
    itemized_limit_floor: np.ndarray
    #: Itemized gifts count above this share of income, and this many dollars of gifts
    #: may go beside the standard deduction.
    gift_floor: float
    gift_limit: np.ndarray

    def of(self, status: np.ndarray) -> YearLaw:
        """The same law with its amounts on the axes of :class:`Returns`."""
        by_group: dict[str, Any] = {
            field.name: value[..., status, None, None, None]
            for field in fields(self)
            if isinstance(value := getattr(self, field.name), np.ndarray)
        }
        return replace(self, **by_group)


@dataclass(frozen=True)
class DeductionYear:
    """The deduction in one tax year, in billions of dollars and millions of returns."""

    cost: float
    itemizers: float
    #: State and local taxes of itemizers, before and after the cap.
    taxes_paid: float
    taxes_allowed: float
    other_deductions: float
    amt: float
    amt_returns: float


def income_slices(floor: float, ceiling: float, mean: float, count: int) -> np.ndarray:
    """Average income of ``count`` equal groups of a class's returns, lowest first.

    Incomes follow the density of ``class_density.py``, so the groups average to
    the class's own mean.
    """
    if math.isinf(ceiling):
        ceiling = OPEN_CLASS_WIDTH * floor
    index = class_index(floor, ceiling, mean)
    if index is None:
        return np.full(count, mean)
    width = math.log(ceiling / floor)
    rank = np.linspace(0.0, 1.0, count + 1)
    # The logarithm of income over the floor at the edge of each group.
    edge = -np.log1p(rank * math.expm1(-index * width)) / index if index else rank * width
    power = 1.0 - index
    income_below = np.expm1(power * edge) / power if power else edge
    return np.asarray(mean * count * np.diff(income_below) / income_below[-1])


@lru_cache(maxsize=1)
def _fitted_rows() -> list[dict[str, str]]:
    with FIT_PATH.open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def class_floors() -> list[float]:
    """Where the income class of each group of :class:`Returns` starts, in 2023."""
    return [float(row["agi_lower"]) for row in _fitted_rows()]


def fitted_column(name: str) -> np.ndarray:
    """One column of the fitted file, on the axes of :class:`Returns`."""
    return by_group(np.array([float(row[name]) for row in _fitted_rows()]))


def returns_of_2023() -> Returns:
    """The fitted returns, from the file that ``scripts/fit_salt_itemizers.py`` writes."""
    rows = _fitted_rows()
    column = fitted_column
    status = np.array([STATUSES.index(row["status"]) for row in rows])
    slices = [
        income_slices(
            float(row["agi_lower"]),
            float(row["agi_upper"] or math.inf),
            float(row["mean_agi"]),
            INCOME_SLICES,
        )
        for row in rows
    ]
    return Returns(
        status=status,
        count=column("returns"),
        income=np.array(slices)[:, :, None, None],
        people=PEOPLE_PER_RETURN[status][:, None, None, None],
        age_amount=column("age_amount"),
        gains_share=column("gains_share"),
        business_share=column("business_share"),
        taxes_center=column("taxes_center"),
        taxes_spread=column("taxes_spread"),
        others_center=column("others_center"),
        others_spread=column("others_spread"),
        gift_chance=column("gift_chance"),
        gift_share=column("gift_share"),
    )


@lru_cache(maxsize=64)
def returns_of(edition: str, year: int) -> Returns:
    """The returns of 2023 with the incomes that one of CBO's projections has for a year.

    There are as many as CBO projects. The income on a return, and the parts of it that are
    gains or come from a business, grow as in the class of income that the return is in. Its
    taxes and other deductions keep their share of its income.
    """
    if year not in series(edition, "rev_iit_agi"):
        raise ValueError(f"CBO's income projection '{edition}' does not cover {year}")
    who = returns_of_2023()
    growth = growth_by_class(FIT_YEAR, growth_on(edition, FIT_YEAR, year))
    place = [place_of_class(FIT_YEAR, floor) for floor in class_floors()]
    income, gains, business = (
        by_group(np.array(of_class)[place])
        for of_class in (growth.income, growth.gains, growth.business)
    )
    grown = replace(
        who,
        count=who.count * growth.returns,
        income=who.income * income,
        gains_share=who.gains_share * gains / income,
        business_share=who.business_share * business / income,
    )
    # Everybody who asks gets the same arrays.
    for field in fields(grown):
        getattr(grown, field.name).setflags(write=False)
    return grown


def income_over_2023(who: Returns) -> np.ndarray:
    """How much more income a return of each group has than in 2023, on the axes of ``who``."""
    return np.asarray(who.income[:, :1] / returns_of_2023().income[:, :1])


def growth_since_2023(edition: str, year: int) -> tuple[float, float]:
    """``(income per return, returns)`` of all returns over 2023's, both in one CBO projection.

    CBO's 2023 is a projection and not the IRS's count, so this is no growth of the returns
    above. It carries a threshold in dollars, and the household file until that has the same
    incomes as they (:mod:`fiscal_model.microsim.year_law`).
    """
    income = series(edition, "rev_iit_agi")
    returns = series(edition, "rev_iit_returns_total")
    if year not in income or year not in returns:
        raise ValueError(f"CBO's income projection '{edition}' does not cover {year}")
    more_returns = returns[year] / returns[FIT_YEAR]
    return income[year] / income[FIT_YEAR] / more_returns, more_returns


@lru_cache(maxsize=256)
def law_in(year: int, edition: str, law: RestOfLaw) -> YearLaw:
    """The income tax of one year, from CBO's table of tax parameters."""
    after_2025 = year > 2025
    older_law = after_2025 and law is RestOfLaw.ACT_OF_2017_ENDS
    todays_law = after_2025 and law.is_todays
    gift_rules = year >= GIFT_RULES_FROM and law is RestOfLaw.TODAY
    source_year, prices = year, 1.0
    if after_2025 and law is RestOfLaw.ACT_OF_2017_STAYS:
        source_year, prices = 2025, price_factor(edition, 2025, year)

    def amounts(name: str) -> np.ndarray:
        suffixes = (FILING_STATUS_SUFFIX[status] for status in STATUSES)
        return prices * np.array(
            [parameter(edition, f"tp_{name}_{suffix}", source_year) for suffix in suffixes]
        )

    def age_amount_growth(group: str) -> float:
        name = f"tp_additional_deduction_{group}"
        return (
            prices * parameter(edition, name, source_year) / parameter(edition, name, FIT_YEAR)
        )

    brackets = prices * np.array(
        [
            [bracket_floor(edition, i, status, source_year) for status in STATUSES]
            for i in range(1, BRACKET_COUNT + 1)
        ]
    )
    married, unmarried = age_amount_growth("mfj_mfs"), age_amount_growth("single_hoh")
    no_limit = np.full(len(STATUSES), np.inf)
    couples, others = GIFT_LIMITS
    return YearLaw(
        rates=tuple(ordinary_rate(edition, i, source_year) for i in range(1, BRACKET_COUNT + 1)),
        brackets=brackets,
        standard_deduction=amounts("std_deduction"),
        age_amount_growth=np.array([married, married, unmarried, unmarried]),
        # The older law taxes gains at 15% from its 25% bracket and at 20% in its top one.
        gains_brackets=(
            brackets[[2, 6]]
            if older_law
            else GAINS_BRACKETS_2023 * price_factor(edition, FIT_YEAR, year)
        ),
        amt_exemption=amounts("amt_exemption"),
        amt_phaseout_floor=amounts("amt_phaseout"),
        amt_upper_floor=amounts("amt_bracket_2"),
        # P.L. 119-21, sec. 70107.
        amt_phaseout_rate=0.50 if todays_law else 0.25,
        business_deduction=not older_law,
        top_bracket_limit=todays_law,
        exemption=parameter(edition, "tp_personal_exemption", source_year) if older_law else 0.0,
        exemption_phaseout_floor=amounts("pep_threshold") if older_law else no_limit,
        itemized_limit_floor=amounts("itemized_limit") if older_law else no_limit,
        gift_floor=GIFT_FLOOR if gift_rules else 0.0,
        gift_limit=np.array(
            [couples if status == "joint" else others for status in STATUSES]
        )
        * gift_rules,
    )


class BothTaxes(NamedTuple):
    """The two calculations of the income tax. A return pays the higher one."""

    #: Taxable income at the ordinary rates.
    ordinary: np.ndarray
    regular: np.ndarray
    #: What the AMT rules ask for.
    minimum: np.ndarray


def income_tax(
    law: YearLaw,
    who: Returns,
    income: np.ndarray,
    *,
    taxes: np.ndarray | float,
    others: np.ndarray | float,
    below_the_line: np.ndarray | float = 0.0,
    beside_standard: np.ndarray | float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """``(income tax before credits, AMT in it)`` for returns that take the larger deduction.

    The arguments are those of :func:`both_taxes`.
    """
    _, regular, minimum = both_taxes(
        law,
        who,
        income,
        taxes=taxes,
        others=others,
        below_the_line=below_the_line,
        beside_standard=beside_standard,
    )
    amt = _above(minimum, regular)
    regular += amt
    return regular, amt


def both_taxes(
    law: YearLaw,
    who: Returns,
    income: np.ndarray,
    *,
    taxes: np.ndarray | float,
    others: np.ndarray | float,
    below_the_line: np.ndarray | float = 0.0,
    beside_standard: np.ndarray | float = 0.0,
) -> BothTaxes:
    """The regular tax and the AMT's own calculation for returns that take the larger deduction.

    ``law`` is laid out by :meth:`YearLaw.of`. ``taxes`` is what the cap leaves of
    state and local taxes, and ``others`` the other itemized deductions.
    ``below_the_line`` is a deduction that everybody may take beside either one, and
    ``beside_standard`` one that goes with the standard deduction only.
    """
    business = who.business_share * income if law.business_deduction else 0.0
    before_deductions = income - business - below_the_line
    standard = (
        law.standard_deduction + who.age_amount * law.age_amount_growth + beside_standard
    )
    itemized = others + taxes
    if law.exemption:
        width = _EXEMPTION_PHASEOUT_WIDTH * np.where(who.is_separate, 0.5, 1.0)
        phased_out = np.clip((income - law.exemption_phaseout_floor) / width, 0.0, 1.0)
        before_deductions = before_deductions - law.exemption * who.people * (1.0 - phased_out)
    if np.isfinite(law.itemized_limit_floor).any():
        excess = np.maximum(income - law.itemized_limit_floor, 0.0)
        itemized = itemized - np.minimum(
            _ITEMIZED_LIMIT_RATE * excess, _ITEMIZED_LIMIT_MOST * itemized
        )
    if law.top_bracket_limit:
        in_top_bracket = np.maximum(before_deductions - law.brackets[-1], 0.0)
        itemized = itemized - TOP_BRACKET_LIMIT * np.minimum(itemized, in_top_bracket)

    # The arrays are large, so what follows writes into the ones it has where it can.
    taxable = _above(before_deductions, np.maximum(itemized, standard))
    gains = np.minimum(who.gains_share * income, taxable)
    ordinary = taxable - gains
    regular = _by_bracket(law, ordinary) + _on_gains(law, ordinary, gains)

    # The AMT allows neither the standard deduction nor state and local taxes. Gains
    # keep the brackets that they reach under the regular tax, 26 U.S.C. 55(b)(3).
    allowed_there = np.where(itemized > standard, others, beside_standard)
    amt_income = income - business - below_the_line - allowed_there
    phased_out = _above(amt_income, law.amt_phaseout_floor)
    phased_out *= law.amt_phaseout_rate
    amt_base = _above(amt_income, _above(law.amt_exemption, phased_out))
    amt_gains = np.minimum(who.gains_share * income, amt_base)
    tentative = _by_amt_rate(law, amt_base - amt_gains)
    tentative += _on_gains(law, ordinary, amt_gains)
    np.minimum(_by_amt_rate(law, amt_base), tentative, out=tentative)
    return BothTaxes(ordinary, regular, tentative)


def _above(amount: np.ndarray, line: np.ndarray | float) -> np.ndarray:
    """What there is above a line, and nothing below it."""
    over = np.asarray(amount - line)
    return np.maximum(over, 0.0, out=over)


def _by_bracket(law: YearLaw, base: np.ndarray) -> np.ndarray:
    tax = np.asarray(law.rates[0] * base)
    over = np.empty_like(tax)
    for i in range(1, len(law.rates)):
        np.subtract(base, law.brackets[i], out=over)
        np.maximum(over, 0.0, out=over)
        over *= law.rates[i] - law.rates[i - 1]
        tax += over
    return tax


def _on_gains(law: YearLaw, ordinary: np.ndarray, gains: np.ndarray) -> np.ndarray:
    """Gains sit on top of ordinary income and pass through the gains brackets."""
    top = ordinary + gains
    middle, upper = law.gains_brackets
    at_15 = _above(np.minimum(top, upper), np.maximum(ordinary, middle))
    at_20 = _above(top, np.maximum(ordinary, upper))
    at_15 *= GAINS_RATES[0]
    at_20 *= GAINS_RATES[1]
    at_15 += at_20
    return at_15


def _by_amt_rate(law: YearLaw, base: np.ndarray) -> np.ndarray:
    low, high = AMT_RATES
    upper = _above(base, law.amt_upper_floor)
    upper *= high - low
    upper += low * base
    return upper


class WhoItemizes(NamedTuple):
    """Returns laid out by what they could deduct, under one year's law and cap."""

    #: Returns in each cell of state and local taxes.
    returns: np.ndarray
    #: Those taxes, before and after the cap.
    paid: np.ndarray
    allowed: np.ndarray
    #: The center of the logarithm of other deductions, in dollars.
    log_others: np.ndarray
    #: The share of a cell that takes the standard deduction, and the share that
    #: would without the state and local taxes.
    take_standard: np.ndarray
    would_take_standard: np.ndarray
    #: For returns that itemize or would: the gifts under the floor, which they lose, and
    #: the gifts that they may deduct beside the standard deduction.
    gifts_lost: np.ndarray
    gifts_beside: np.ndarray


def gifts_below(who: Returns, income: np.ndarray, line: np.ndarray | float) -> np.ndarray:
    """How much of its gifts an itemizer gives below ``line`` dollars, on average over its group.

    A return gives by the chance, and the average amount, of the IRS's itemizers. No table was
    found of how unequal gifts are, so they are taken to be as unequal as the group's other
    deductions.
    """
    average, spread = who.gift_share * income, who.others_spread
    with np.errstate(divide="ignore"):
        distance = np.log(line / average) / spread + spread / 2.0
    given = average * ndtr(distance - spread) + line * ndtr(-distance)
    return np.asarray(who.gift_chance * given)


def who_itemizes(
    law: YearLaw,
    who: Returns,
    income: np.ndarray,
    cap: SaltCapYear | None,
    *,
    others_factor: float = 1.0,
) -> WhoItemizes:
    """Who takes which deduction. ``law`` is laid out by :meth:`YearLaw.of`."""
    cells = np.diff(ndtr(_TAX_EDGES))
    returns = who.count / INCOME_SLICES * cells[:, None]

    # Each cell pays the average of its part of the distribution.
    spread = who.taxes_spread[..., 0]
    relative = np.diff(ndtr(_TAX_EDGES - spread)) / cells
    paid = income * np.exp(who.taxes_center + who.taxes_spread**2 / 2.0) * relative[..., None]
    allowed = paid if cap is None else np.minimum(paid, cap.caps_at(income, who.is_separate))

    log_others = np.log(income * others_factor) + who.others_center

    def share_below(line: np.ndarray) -> np.ndarray:
        """The share of returns whose other deductions are below a line."""
        with np.errstate(divide="ignore"):
            distance = np.log(np.maximum(line, 0.0)) - log_others
        return np.asarray(ndtr(distance / who.others_spread))

    # Below the first line a return takes the standard deduction. Between the two
    # it itemizes because of its state and local taxes. Above the second it would
    # itemize without them too.
    lost = gifts_below(who, income, law.gift_floor * income)
    beside = gifts_below(who, income, law.gift_limit)
    standard = law.standard_deduction + who.age_amount * law.age_amount_growth + beside
    first = share_below(standard + lost - allowed)
    second = np.broadcast_to(share_below(standard + lost), first.shape)
    return WhoItemizes(returns, paid, allowed, log_others, first, second, lost, beside)


def other_deductions(
    who: Returns, laid_out: WhoItemizes, low: np.ndarray, high: np.ndarray, points: int
) -> tuple[np.ndarray, np.ndarray]:
    """``(other deductions, returns)`` at ``points`` ranks between two shares of a cell.

    Gifts are in them without the part under the floor.
    """
    position, weight = np.polynomial.legendre.leggauss(points)
    rank = low + (high - low) * (position + 1.0) / 2.0
    others = np.exp(
        laid_out.log_others + who.others_spread * ndtri(np.clip(rank, 1e-15, 1 - 1e-15))
    )
    np.maximum(others - laid_out.gifts_lost, 0.0, out=others)
    return others, laid_out.returns * (high - low) * weight / 2.0


def price_deduction(
    law: YearLaw, who: Returns, cap: SaltCapYear | None, *, others_factor: float = 1.0
) -> DeductionYear:
    """The deduction under one year's law and cap, for the returns of that year.

    A cap of ``None`` is no cap at all. ``others_factor`` scales everybody's other itemized
    deductions, to test how much they matter.
    """
    law, income = law.of(who.status), who.income
    laid_out = who_itemizes(law, who, income, cap, others_factor=others_factor)
    returns, paid, allowed, log_others, first, second, lost, beside = laid_out

    cost = amt = amt_returns = 0.0
    for low, high, points in (
        (np.zeros_like(first), first, 1),
        (first, second, 4),
        (second, np.ones_like(first), 8),
    ):
        others, group = other_deductions(who, laid_out, low, high, points)
        with_taxes, amt_owed = income_tax(
            law, who, income, taxes=allowed, others=others, beside_standard=beside
        )
        without_taxes, _ = income_tax(
            law, who, income, taxes=0.0, others=others, beside_standard=beside
        )
        cost += float((group * (without_taxes - with_taxes)).sum())
        amt += float((group * amt_owed).sum())
        amt_returns += float(group[amt_owed > 1.0].sum())

    itemizing = returns * (1.0 - first)
    others_of_itemizers = np.exp(log_others + who.others_spread**2 / 2.0) * ndtr(
        who.others_spread - ndtri(first)
    )
    return DeductionYear(
        cost=cost / 1e9,
        itemizers=float(itemizing.sum()) / 1e6,
        taxes_paid=float((itemizing * paid).sum()) / 1e9,
        taxes_allowed=float((itemizing * allowed).sum()) / 1e9,
        other_deductions=float((returns * others_of_itemizers - itemizing * lost).sum()) / 1e9,
        amt=amt / 1e9,
        amt_returns=amt_returns / 1e6,
    )


def gift_floor_in(year: int, cap: SaltCapYear | None, incomes: str) -> float:
    """What the floor under itemized gifts raises in one tax year, in billions of dollars.

    The rest of the law is today's, with the deduction for the gifts of people who do not
    itemize in it. ``incomes`` is one of CBO's projections.
    """
    who = returns_of(incomes, year)
    income = who.income
    with_floor = law_in(year, current_edition(), RestOfLaw.TODAY).of(who.status)
    without = replace(with_floor, gift_floor=0.0)
    laid_out = who_itemizes(without, who, income, cap)
    after = who_itemizes(with_floor, who, income, cap)

    raised = 0.0
    for low, high, points in (
        (laid_out.take_standard, after.take_standard, 2),
        (after.take_standard, np.ones_like(after.take_standard), 8),
    ):
        others, group = other_deductions(who, laid_out, low, high, points)
        before, _ = income_tax(
            without,
            who,
            income,
            taxes=laid_out.allowed,
            others=others,
            beside_standard=laid_out.gifts_beside,
        )
        now, _ = income_tax(
            with_floor,
            who,
            income,
            taxes=laid_out.allowed,
            others=np.maximum(others - after.gifts_lost, 0.0),
            beside_standard=laid_out.gifts_beside,
        )
        raised += float((group * (now - before)).sum())
    return raised / 1e9


def deduction_in(
    year: int,
    cap: SaltCapYear | None,
    incomes: str | None = None,
    law: RestOfLaw = RestOfLaw.TODAY,
) -> DeductionYear:
    """The deduction in one tax year, on the incomes of one CBO projection.

    ``None`` is the edition in use. Today's law comes from that edition too,
    because older tables of parameters don't have it. The 2017 law's amounts
    come from the edition the incomes are from.
    """
    incomes = incomes or current_edition()
    law_from = current_edition() if law.is_todays else incomes
    return _deduction(year, cap, incomes, law, law_from)


@lru_cache(maxsize=1024)
def _deduction(
    year: int, cap: SaltCapYear | None, incomes: str, law: RestOfLaw, law_from: str
) -> DeductionYear:
    return price_deduction(law_in(year, law_from, law), returns_of(incomes, year), cap)
