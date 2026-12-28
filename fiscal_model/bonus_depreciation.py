"""
Bonus depreciation: how much of new equipment a business may deduct at once.

Since January 2025 the law lets a business deduct the whole price of new equipment, software and
some structures in the year it starts to use them (IRC section 168(k), made permanent by
P.L. 119-21). A proposal here changes that share from some year on. What can no longer be deducted
at once is deducted over the asset's tax life, so the change is one of timing: tax goes up a lot
at first and by less later, when the slower deductions of earlier years come in.

What is deducted
----------------
``data_files/business_investment/`` holds what businesses bought in each year since 1990 by type
of asset (Bureau of Economic Analysis), and the tax rules for each type (CBO's CapTax model). After
the last year that is known, every type grows with CBO's projection of business investment. For a
purchase the module knows three schedules: the write-off, the ordinary one (MACRS), and the slow
one of the "alternative depreciation system". It takes half a year of deductions in the first year.

Businesses do not claim the write-off on everything that qualifies. CBO's share is used, 61.8%, in
every year. The rest is on the ordinary schedule with or without the proposal, and so is not part
of its score. Property under the small-business write-off (section 179) is left out altogether.

What a dollar of deductions is worth
------------------------------------
The Joint Committee on Taxation lists how much less tax corporations and other owners pay because
equipment is deducted faster than under the alternative system. Three of its lists are used, one
of them on the law before 2025. Two values for each group of owners are fitted to them by least
squares: the tax saved by a dollar of ordinary faster depreciation, and by a dollar written off at
once. Only the second one is in a score.

The Joint Committee books a saving in the year of the purchase, even when the company has a loss
and has to carry the deduction to another year. A revenue estimate does not. So part of the
change, the share that belongs to companies in a loss, counts only as such losses are used in
later years.

Three quarters of a tax year's change arrive in the fiscal year with the same number, as for the
corporate rate.

What it does to the economy
---------------------------
Without the write-off a machine costs its buyer more after tax. The view with economic feedback
takes that rise in cost from the same two values and the stock of property that qualifies
(:func:`rise_in_cost`), and ``supply_channel.py`` turns it into output. The plan and its checks are in
``planning/lanes/REVIEW_congress_bonus_depreciation.md``.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .cbo_baseline_data import economic_tables, series
from .corporate import ESTIMATED_PAYMENT_SAME_FY_SHARE
from .edition import EDITIONS, current_edition
from .policies import PolicyType, TaxPolicy
from .supply_channel import OwnCapital

DATA_DIR = Path(__file__).resolve().parent / "data_files" / "business_investment"

CORPORATIONS = "corporations"
#: Sole proprietors, partnerships and S corporations, whose owners pay the individual tax.
OTHERS = "others"
OWNERS = (CORPORATIONS, OTHERS)

#: The share of qualifying purchases on which businesses claim the write-off. CBO's business
#: investment model (``Create_Tax_Data.prg``) multiplies 0.80, for companies in a loss and
#: nonprofits, by 0.772, the use that Kitchen and Knittel (Treasury, 2016) found in tax returns.
#: With it the module has $523 billion claimed for 2017. The Joint Committee's staff counted
#: $531.9 billion on tax returns (JCX-15-21, Table 4).
CLAIMED_SHARE = 0.80 * 0.772

#: The write-off claimed for 2017 by kind of return, $ billions: C corporations; and partnerships,
#: S corporations, sole proprietors and farms together (JCX-15-21, March 2021, Table 8).
CLAIMED_IN_2017 = {CORPORATIONS: 337.3, OTHERS: 129.6 + 48.8 + 16.2}

#: The share written off if the law of 2025 (P.L. 119-21) had not been passed.
LAW_BEFORE_2025 = {2025: 0.40, 2026: 0.20, 2027: 0.0}


class SavingList(NamedTuple):
    """One of the Joint Committee's lists: what faster deductions for equipment save."""

    document: str
    #: The CBO projection that the list is built on.
    edition: str
    #: Shares written off that differ from today's law, from each year on.
    law: dict[int, float]
    first_year: int
    #: $ billions by fiscal year.
    saving: dict[str, tuple[float, ...]]


#: "Depreciation of equipment in excess of the alternative depreciation system", Table 1.
JCT_LISTS = (
    SavingList(
        "JCX-48-24 (December 2024), page 25",
        "cbo_feb_2024",
        LAW_BEFORE_2025,
        2024,
        {CORPORATIONS: (9.8, -7.2, -17.1, -23.4, -23.0), OTHERS: (5.4, -5.7, -12.4, -19.1, -19.1)},
    ),
    SavingList(
        "JCX-45-25 (December 2025)",
        "cbo_jan_2025",
        {},
        2025,
        {CORPORATIONS: (34.2, 35.0, 34.9, 35.4, 35.4), OTHERS: (24.3, 24.5, 24.1, 24.4, 24.3)},
    ),
    SavingList(
        "JCX-56-26 (December 2026), page 26",
        "cbo_feb_2026",
        {},
        2026,
        {CORPORATIONS: (38.3, 38.5, 37.3, 35.5, 33.6), OTHERS: (27.2, 26.9, 26.0, 24.5, 23.1)},
    ),
)

#: Deficits of corporations with a loss over the income of those without, 2021: $782.5 billion over
#: $4,855.4 billion (IRS, Publication 16 for 2021, Table 1).
LOSS_SHARE = 782.544892 / 4855.399563

#: The part of a new loss used one year later, two years later and so on. The Budget Lab at Yale
#: takes the steps from studies of tax returns (Cost-Recovery-Simulator, commit 29fc2291).
LOSSES_USED = {
    CORPORATIONS: (0.0, 0.06, 0.09, 0.06, 0.07, 0.04, 0.04, 0.04, 0.02, 0.01, 0.02),
    OTHERS: (0.0, 0.13, 0.07, 0.05, 0.04, 0.04, 0.03, 0.02, 0.02, 0.02, 0.01),
}

#: The share of the price written off at once, from each date on (IRC section 168(k) as it was
#: amended in 2002, 2003, 2008, 2010, 2012, 2015, 2017 and 2025).
LAW: tuple[tuple[date, float], ...] = (
    (date(2001, 9, 11), 0.30),
    (date(2003, 5, 6), 0.50),
    (date(2005, 1, 1), 0.0),
    (date(2008, 1, 1), 0.50),
    (date(2010, 9, 9), 1.0),
    (date(2012, 1, 1), 0.50),
    (date(2017, 9, 28), 1.0),
    (date(2023, 1, 1), 0.80),
    (date(2024, 1, 1), 0.60),
    (date(2025, 1, 1), 0.40),
    (date(2025, 1, 20), 1.0),
)
#: From this day regulated utilities are shut out, and films and television programs are let in.
LAW_OF_2017 = date(2017, 9, 28)

#: Purchases and deductions are worked out through this year in one go.
THROUGH = 2040


class Rule(NamedTuple):
    """The tax rules of one kind of property."""

    life: float
    declining_balance: float
    alternative_life: float
    #: ``always``, ``until_2017`` (regulated utilities) or ``since_2017`` (films and programs).
    bonus: str


# ---------------------------------------------------------------------------
# What was bought, and under which rules
# ---------------------------------------------------------------------------


def _rows(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


@cache
def investment_by_type() -> dict[str, dict[int, float]]:
    """Purchases by type of asset and calendar year, $ billions, 1990 to 2025."""
    return {
        row["code"]: {int(key): float(value) for key, value in row.items() if key.isdigit()}
        for row in _rows("investment_by_type.csv")
    }


@cache
def _shares(owner: str, odds: float = 1.0) -> dict[Rule, dict[str, float]]:
    """The part of each type that ``owner`` buys under each rule, section 179 left out.

    CBO's file divides each type between corporations and other owners. ``odds`` moves that
    division toward the others by the same factor for every type and leaves the type's sum as it is.
    """
    shares: dict[Rule, dict[str, float]] = {}
    for row in _rows("rules_by_type.csv"):
        rule = Rule(
            float(row["life"]),
            float(row["declining_balance"]),
            float(row["alternative_life"]),
            row["bonus"],
        )
        part = {name: float(row[f"{name}_rest"]) for name in OWNERS}
        both = part[CORPORATIONS] + part[OTHERS]
        others = both * odds * part[OTHERS] / (odds * part[OTHERS] + part[CORPORATIONS]) if both else 0.0
        by_type = shares.setdefault(rule, {})
        by_type[row["code"]] = by_type.get(row["code"], 0.0) + (others if owner == OTHERS else both - others)
    return shares


@cache
def odds_of_other_owners() -> float:
    """The factor with which corporations claim the part of the write-off that they did in 2017."""
    target = CLAIMED_IN_2017[OTHERS] / sum(CLAIMED_IN_2017.values())
    bought = investment_by_type()

    def part_of_others(odds: float) -> float:
        claimed = {
            owner: sum(
                share * bought[code][2017] * share_by_law(2017, rule.bonus)
                for rule, by_type in _shares(owner, odds).items()
                for code, share in by_type.items()
            )
            for owner in OWNERS
        }
        return claimed[OTHERS] / sum(claimed.values())

    low, high = 1.0, 20.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if part_of_others(middle) < target else (low, middle)
    return low


def last_known_year(edition: str) -> int:
    """The last calendar year of purchases that was known when CBO made a projection."""
    published = int(edition.rsplit("_", 1)[1])
    return min(published - 1, max(next(iter(investment_by_type().values()))))


@cache
def growth_after(last: int, edition: str, through: int) -> np.ndarray:
    """Business investment in each year after ``last`` as a multiple of it, in CBO's projection."""
    path = series(economic_tables()[edition]["business_investment"], last, through - last + 1)
    return path[1:] / path[0]


@cache
def purchases(owner: str, edition: str, through: int = THROUGH) -> dict[Rule, np.ndarray]:
    """What ``owner`` buys under each rule in every year from 1990 to ``through``, $ billions."""
    first, last = first_purchase_year(), last_known_year(edition)
    ahead = growth_after(last, edition, through)
    paths = {
        code: np.concatenate([np.array([years[year] for year in range(first, last + 1)]), years[last] * ahead])
        for code, years in investment_by_type().items()
    }
    return {
        rule: np.sum([share * paths[code] for code, share in by_type.items()], axis=0)
        for rule, by_type in _shares(owner, odds_of_other_owners()).items()
    }


def first_purchase_year() -> int:
    return min(next(iter(investment_by_type().values())))


# ---------------------------------------------------------------------------
# The schedules
# ---------------------------------------------------------------------------


@cache
def macrs(life: float, declining_balance: float) -> np.ndarray:
    """Share of the price deducted in each year on the ordinary schedule.

    Half a year counts in the first year. Each year takes the larger of the declining-balance
    amount and equal amounts over what is left of the life, as section 168(b) has it.
    """
    left, taken, remaining_life = 1.0, [], float(life)
    part = 0.5
    while left > 1e-12:
        rate = max(declining_balance / life, 1.0 / remaining_life) if remaining_life > 0 else 1.0
        amount = min(left, left * rate * part) if remaining_life > part else left
        taken.append(amount)
        left -= amount
        remaining_life -= part
        part = 1.0
    return np.array(taken)


@cache
def straight_line(life: float) -> np.ndarray:
    """Equal amounts over the life, with half a year in the first year."""
    taken, left, part = [], 1.0, 0.5
    while left > 1e-12:
        amount = min(left, part / life)
        taken.append(amount)
        left -= amount
        part = 1.0
    return np.array(taken)


def _spread(paid: np.ndarray, schedule: np.ndarray) -> np.ndarray:
    """Deductions in each year from purchases in each year."""
    spread: np.ndarray = np.convolve(paid, schedule)[: len(paid)]
    return spread


@cache
def share_by_law(year: int, bonus: str = "always") -> float:
    """The share written off for purchases of ``year``, averaged over its days."""
    start, end = date(year, 1, 1), date(year + 1, 1, 1)
    total = 0.0
    for i, (since, share) in enumerate(LAW):
        until = LAW[i + 1][0] if i + 1 < len(LAW) else date.max
        opened = max(since, start, LAW_OF_2017) if bonus == "since_2017" else max(since, start)
        closed = min(until, end, LAW_OF_2017) if bonus == "until_2017" else min(until, end)
        total += share * max(0, (closed - opened).days)
    return total / (end - start).days


# ---------------------------------------------------------------------------
# What the write-off is worth
# ---------------------------------------------------------------------------


def _shares_written_off(rule: Rule, new_shares: dict[int, float], years: np.ndarray) -> np.ndarray:
    """The share of the price written off by year of purchase, with ``new_shares`` from each year on."""
    shares = np.array([share_by_law(int(year), rule.bonus) for year in years])
    if rule.bonus != "until_2017":
        for since, share in sorted(new_shares.items()):
            shares[years >= since] = share
    return shares


def ahead_of_slow_system(owner: str, edition: str, new_shares: dict[int, float]) -> tuple[np.ndarray, np.ndarray]:
    """Deductions in excess of the alternative system, by tax year from 1990, $ billions.

    The first part is what the ordinary schedule gives on every purchase. The second is what the
    write-off adds to it.
    """
    years = np.arange(first_purchase_year(), THROUGH + 1)
    ordinary, written_off = np.zeros(len(years)), np.zeros(len(years))
    for rule, paid in purchases(owner, edition).items():
        schedule = macrs(rule.life, rule.declining_balance)
        ordinary += _spread(paid, schedule) - _spread(paid, straight_line(rule.alternative_life))
        at_once = paid * CLAIMED_SHARE * _shares_written_off(rule, new_shares, years)
        written_off += at_once - _spread(at_once, schedule)
    return ordinary, written_off


def by_fiscal_year(by_tax_year: np.ndarray) -> np.ndarray:
    """Three quarters of the tax year with the same number and one quarter of the one before."""
    shifted: np.ndarray = ESTIMATED_PAYMENT_SAME_FY_SHARE * by_tax_year
    shifted[1:] += (1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE) * by_tax_year[:-1]
    return shifted


@cache
def tax_saved(owner: str) -> tuple[float, float]:
    """Tax saved by a dollar of ordinary faster depreciation, and by a dollar written off at once.

    Fitted by least squares to the yearly amounts of the Joint Committee's three lists.
    """
    deductions, savings = [], []
    for item in JCT_LISTS:
        amounts = item.saving[owner]
        start = item.first_year - first_purchase_year()
        parts = ahead_of_slow_system(owner, item.edition, item.law)
        deductions.append(np.column_stack([by_fiscal_year(part)[start : start + len(amounts)] for part in parts]))
        savings.append(np.array(amounts))
    values = np.linalg.lstsq(np.vstack(deductions), np.concatenate(savings), rcond=None)[0]
    return float(values[0]), float(values[1])


def after_losses(change: np.ndarray, owner: str) -> np.ndarray:
    """The change in deductions that count against income in each year."""
    counted: np.ndarray = (1.0 - LOSS_SHARE) * change + LOSS_SHARE * _spread(change, np.array(LOSSES_USED[owner]))
    return counted


def change_in_deductions(owner: str, new_shares: dict[int, float], edition: str) -> np.ndarray:
    """Deductions with the proposal less those without it, by tax year from 1990.

    ``new_shares`` gives the share written off from each year on.
    """
    today, proposed = (ahead_of_slow_system(owner, edition, shares)[1] for shares in ({}, new_shares))
    change: np.ndarray = proposed - today
    return change


@cache
def _revenue(new_shares: tuple[tuple[int, float], ...], edition: str) -> dict[int, float]:
    total = np.zeros(THROUGH - first_purchase_year() + 1)
    for owner in OWNERS:
        change = change_in_deductions(owner, dict(new_shares), edition)
        total -= tax_saved(owner)[1] * after_losses(change, owner)
    return dict(zip(range(first_purchase_year(), THROUGH + 1), by_fiscal_year(total).tolist(), strict=True))


def revenue(new_shares: dict[int, float], fiscal_year: int, edition: str | None = None) -> float:
    """Revenue in one fiscal year, $ billions. Plus is more revenue."""
    return _revenue(tuple(sorted(new_shares.items())), edition or current_edition())[fiscal_year]


# ---------------------------------------------------------------------------
# What it does to the cost of capital
# ---------------------------------------------------------------------------

#: What money costs a business, for the present value of its deductions: CBO's return on equity, on
#: debt after the interest is deducted, and the share of debt (CapTax, environment_parameters.csv).
DISCOUNT_RATE = (1 - 0.2697) * 0.0877 + 0.2697 * 0.0682 * (1 - 0.21)


def present_value(life: float, declining_balance: float) -> float:
    """A dollar's ordinary deductions in the money of the year of purchase."""
    schedule = macrs(life, declining_balance)
    return float(np.sum(schedule / (1 + DISCOUNT_RATE) ** np.arange(len(schedule))))


def rise_in_cost(owner: str, life: float, declining_balance: float, lost: float) -> float:
    """Change in the logarithm of the yearly cost of property when ``lost`` of its write-off ends.

    The return that property has to earn before tax, wear included, is proportional to one minus
    what its deductions save per dollar of price (CBO's CapTax).
    """
    ordinary, at_once = tax_saved(owner)
    later = present_value(life, declining_balance)
    saved = ordinary * later
    return float(np.log((1 - saved - (1 - lost) * CLAIMED_SHARE * at_once * (1 - later)) / (1 - saved - CLAIMED_SHARE * at_once * (1 - later))))


def _gdp_of_2023() -> float:
    """The calendar year's, from two of CBO's fiscal years.

    Each projection's tables open three years before it does, so the one after February 2026 will
    not have 2023. The newest one that has it stands in.
    """
    tables = economic_tables()
    for edition in (current_edition(), *reversed(EDITIONS)):
        gdp = tables[edition]["nominal_gdp"]
        if 2023 in gdp:
            return 0.75 * gdp[2023] + 0.25 * gdp[2024]
    raise KeyError("no projection of CBO's on file has the GDP of 2023")


def stock_by_rule(owner: str) -> list[tuple[float, float, float, float]]:
    """Tax life, schedule, stock over the GDP of 2023, and wear of the property that qualifies.

    CBO's division between owners is moved by the same factor as the purchases are.
    """
    gdp_2023 = _gdp_of_2023()
    odds, out = odds_of_other_owners(), []
    for row in _rows("stock_by_rule.csv"):
        part = {name: float(row[name]) for name in OWNERS}
        both = sum(part.values())
        worn = sum(part[name] * float(row[f"{name}_wear"]) for name in OWNERS)
        others = both * odds * part[OTHERS] / (odds * part[OTHERS] + part[CORPORATIONS])
        owned = others if owner == OTHERS else both - others
        out.append((float(row["life"]), float(row["declining_balance"]), owned / gdp_2023, worn / both))
    return out


# ---------------------------------------------------------------------------
# The policy
# ---------------------------------------------------------------------------


@dataclass
class BonusDepreciationPolicy(TaxPolicy):
    """Change the share of new equipment that can be deducted at once."""

    policy_type: PolicyType = PolicyType.CORPORATE_TAX
    #: The share written off for purchases from each year on. ``{2027: 0.0}`` ends the write-off.
    shares_from: dict[int, float] = field(default_factory=lambda: {2027: 0.0})
    #: The shares the change is measured from, where that is not today's law.
    measured_from: dict[int, float] = field(default_factory=dict)
    #: The CBO projection that purchases grow with, where it is not the one the site runs on.
    edition: str | None = None
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        if any(not 0.0 <= share <= 1.0 for share in (*self.shares_from.values(), *self.measured_from.values())):
            raise ValueError("a share written off lies between 0 and 1")
        super().__post_init__()

    def fiscal_year_effect(self, year: int) -> float:
        """Revenue in one fiscal year, $ billions."""
        return revenue(self.shares_from, year, self.edition) - revenue(self.measured_from, year, self.edition)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(self, baseline_revenue: float, use_real_data: bool = True) -> float:
        """The first full fiscal year. The engine asks for each year separately."""
        return self.fiscal_year_effect(min([*self.shares_from, *self.measured_from], default=self.start_year) + 1)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return self.fiscal_year_effect(int(year))

    def lost_in(self, year: int) -> tuple[float, float]:
        """The share that purchases of ``year`` can no longer write off, before and with the change."""

        def lost(shares: dict[int, float]) -> float:
            return next((1.0 - shares[start] for start in sorted(shares, reverse=True) if start <= year), 0.0)

        return lost(self.measured_from), lost(self.shares_from)

    def capital_it_changes(self, years: Sequence[int]) -> list[OwnCapital]:
        """The property that qualifies, for the view with economic feedback."""
        lost = [self.lost_in(year) for year in years]
        return [
            OwnCapital(
                stock,
                wear,
                np.array(
                    [
                        rise_in_cost(owner, life, balance, after) - rise_in_cost(owner, life, balance, before)
                        for before, after in lost
                    ]
                ),
            )
            for owner in OWNERS
            for life, balance, stock, wear in stock_by_rule(owner)
        ]

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """None. Total investment stays as CBO projects it, which is the Joint Committee's rule."""
        return 0.0


def create_end_of_full_write_off() -> BonusDepreciationPolicy:
    """No write-off for equipment put into use after December 31, 2026.

    That is the date in the 2017 law's own schedule. I found no bill with these terms.
    """
    return BonusDepreciationPolicy(
        name="End 100% Bonus Depreciation",
        description="No write-off in the first year for equipment put into use after December 31, 2026",
        # The first year of the ten that every page covers. The change begins in 2027.
        start_year=2026,
        shares_from={2027: 0.0},
    )


def create_enacted_full_write_off(edition: str | None = None) -> BonusDepreciationPolicy:
    """What the July 2025 law did: all of the price from January 20, 2025, for good.

    It is measured from the law before it, under which the share fell from 40% to nothing in 2027.
    It scores the ``pl119_21_full_expensing`` comparison and is not a page.
    """
    return BonusDepreciationPolicy(
        name="The 2025 law's full write-off of equipment",
        description="The full write-off that P.L. 119-21 made permanent, against the 2017 law's schedule",
        start_year=2025,
        shares_from={},
        measured_from=dict(LAW_BEFORE_2025),
        edition=edition,
    )
