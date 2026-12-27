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
2025 every type grows with CBO's projection of business investment. For a purchase the module
knows three schedules: the write-off, the ordinary one (MACRS), and the slow one of the
"alternative depreciation system". It takes half a year of deductions in the first year.

Businesses do not claim the write-off on everything that qualifies. CBO's share is used, 61.8%, in
every year. The rest is on the ordinary schedule with or without the proposal, and so is not part
of its score. Property under the small-business write-off (section 179) is left out altogether.

What a dollar of deductions is worth
------------------------------------
The Joint Committee on Taxation lists how much less tax corporations and other owners pay because
equipment is deducted faster than under the alternative system (JCX-56-26, Table 1). Divided by
the module's own deductions in excess of that system, for the same owners and years, it gives the
tax on a dollar of deductions. The Joint Committee books a deduction in the year of the purchase,
even when the company has a loss and has to carry it to another year. A revenue estimate does not.
So part of the change, the share that belongs to companies in a loss, counts only as such losses
are used in later years.

Three quarters of a tax year's change arrive in the fiscal year with the same number, as for the
corporate rate. The plan and its checks are in
``planning/lanes/REVIEW_congress_bonus_depreciation.md``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .cbo_baseline_data import economic_tables, series
from .corporate import ESTIMATED_PAYMENT_SAME_FY_SHARE
from .edition import current_edition
from .policies import PolicyType, TaxPolicy

DATA_DIR = Path(__file__).resolve().parent / "data_files" / "business_investment"

CORPORATIONS = "corporations"
#: Sole proprietors, partnerships and S corporations, whose owners pay the individual tax.
OTHERS = "others"
OWNERS = (CORPORATIONS, OTHERS)

#: The share of qualifying purchases on which businesses claim the write-off. CBO's business
#: investment model (``Create_Tax_Data.prg``) multiplies 0.80, for companies in a loss and
#: nonprofits, by 0.772, the use that Kitchen and Knittel (Treasury, 2016) found in tax returns.
CLAIMED_SHARE = 0.80 * 0.772

#: What the Joint Committee says faster deductions for equipment save, fiscal years 2026 to 2030,
#: in billions: JCX-56-26 (December 2026), Table 1, page 26, on CBO's February 2026 baseline.
JCT_SAVING = {
    CORPORATIONS: (38.3, 38.5, 37.3, 35.5, 33.6),
    OTHERS: (27.2, 26.9, 26.0, 24.5, 23.1),
}
JCT_FIRST_YEAR = 2026
JCT_EDITION = "cbo_feb_2026"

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
def _shares(owner: str) -> dict[Rule, dict[str, float]]:
    """The part of each type that ``owner`` buys under each rule, section 179 left out."""
    shares: dict[Rule, dict[str, float]] = {}
    for row in _rows("rules_by_type.csv"):
        rule = Rule(
            float(row["life"]),
            float(row["declining_balance"]),
            float(row["alternative_life"]),
            row["bonus"],
        )
        by_type = shares.setdefault(rule, {})
        by_type[row["code"]] = by_type.get(row["code"], 0.0) + float(row[f"{owner}_rest"])
    return shares


@cache
def growth_after(last: int, edition: str, through: int) -> np.ndarray:
    """Business investment in each year after ``last`` as a multiple of it, in CBO's projection."""
    path = series(economic_tables()[edition]["business_investment"], last, through - last + 1)
    return path[1:] / path[0]


@cache
def purchases(owner: str, edition: str, through: int) -> dict[Rule, np.ndarray]:
    """What ``owner`` buys under each rule in every year from 1990 to ``through``, $ billions."""
    bought = investment_by_type()
    last = max(next(iter(bought.values())))
    ahead = growth_after(last, edition, through) if through > last else np.empty(0)
    paths = {
        code: np.concatenate([np.array(list(years.values())), years[last] * ahead])[: through - min(years) + 1]
        for code, years in bought.items()
    }
    return {
        rule: np.sum([share * paths[code] for code, share in by_type.items()], axis=0)
        for rule, by_type in _shares(owner).items()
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


def deductions_ahead(owner: str, edition: str, through: int) -> np.ndarray:
    """Deductions under today's law less those of the alternative system, by tax year from 1990."""
    years = range(first_purchase_year(), through + 1)
    ahead = np.zeros(len(years))
    for rule, paid in purchases(owner, edition, through).items():
        at_once = paid * CLAIMED_SHARE * np.array([share_by_law(year, rule.bonus) for year in years])
        ahead += at_once + _spread(paid - at_once, macrs(rule.life, rule.declining_balance))
        ahead -= _spread(paid, straight_line(rule.alternative_life))
    return ahead


def by_fiscal_year(by_tax_year: np.ndarray) -> np.ndarray:
    """Three quarters of the tax year with the same number and one quarter of the one before."""
    shifted: np.ndarray = ESTIMATED_PAYMENT_SAME_FY_SHARE * by_tax_year
    shifted[1:] += (1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE) * by_tax_year[:-1]
    return shifted


@cache
def tax_per_dollar(owner: str) -> float:
    """Tax saved by a dollar of deductions, from the Joint Committee's list."""
    saving = JCT_SAVING[owner]
    through = JCT_FIRST_YEAR + len(saving) - 1
    ahead = by_fiscal_year(deductions_ahead(owner, JCT_EDITION, through))[-len(saving) :]
    return float(sum(saving) / ahead.sum())


def after_losses(change: np.ndarray, owner: str) -> np.ndarray:
    """The change in deductions that count against income in each year."""
    counted: np.ndarray = (1.0 - LOSS_SHARE) * change + LOSS_SHARE * _spread(change, np.array(LOSSES_USED[owner]))
    return counted


def change_in_deductions(
    owner: str, new_shares: dict[int, float], edition: str, through: int
) -> np.ndarray:
    """Deductions with the proposal less those without it, by tax year from 1990.

    ``new_shares`` gives the share written off from each year on.
    """
    years = np.arange(first_purchase_year(), through + 1)
    change = np.zeros(len(years))
    for rule, paid in purchases(owner, edition, through).items():
        law = np.array([share_by_law(int(year), rule.bonus) for year in years])
        proposed = law.copy()
        if rule.bonus != "until_2017":
            for since, share in sorted(new_shares.items()):
                proposed[years >= since] = share
        lost = paid * CLAIMED_SHARE * (law - proposed)
        change += _spread(lost, macrs(rule.life, rule.declining_balance)) - lost
    return change


@cache
def _revenue(new_shares: tuple[tuple[int, float], ...], edition: str, through: int) -> dict[int, float]:
    first = first_purchase_year()
    total = np.zeros(through - first + 1)
    for owner in OWNERS:
        change = change_in_deductions(owner, dict(new_shares), edition, through)
        total -= tax_per_dollar(owner) * after_losses(change, owner)
    return dict(zip(range(first, through + 1), by_fiscal_year(total).tolist(), strict=True))


def revenue(new_shares: dict[int, float], fiscal_year: int, edition: str | None = None) -> float:
    """Revenue in one fiscal year, $ billions. Plus is more revenue."""
    through = max(fiscal_year, current_window_end(fiscal_year))
    return _revenue(tuple(sorted(new_shares.items())), edition or current_edition(), through)[fiscal_year]


def current_window_end(fiscal_year: int) -> int:
    """A last year to compute through, so that a window's ten years share one run."""
    return 2040 if fiscal_year <= 2040 else fiscal_year


# ---------------------------------------------------------------------------
# The policy
# ---------------------------------------------------------------------------


@dataclass
class BonusDepreciationPolicy(TaxPolicy):
    """Change the share of new equipment that can be deducted at once."""

    policy_type: PolicyType = PolicyType.CORPORATE_TAX
    #: The share written off for purchases from each year on. ``{2027: 0.0}`` ends the write-off.
    shares_from: dict[int, float] = field(default_factory=lambda: {2027: 0.0})
    #: The individual income tax response does not apply.
    taxable_income_elasticity: float = 0.0

    def __post_init__(self) -> None:
        if any(not 0.0 <= share <= 1.0 for share in self.shares_from.values()):
            raise ValueError("a share written off lies between 0 and 1")
        super().__post_init__()

    def fiscal_year_effect(self, year: int) -> float:
        """Revenue in one fiscal year, $ billions."""
        return revenue(self.shares_from, year)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(self, baseline_revenue: float, use_real_data: bool = True) -> float:
        """The first full year. The engine asks for each year separately."""
        return self.fiscal_year_effect(min(self.shares_from) + 1)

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

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """None. Total investment stays as CBO projects it, which is the Joint Committee's rule."""
        return 0.0
