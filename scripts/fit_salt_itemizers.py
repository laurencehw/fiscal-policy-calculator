#!/usr/bin/env python3
"""
Fit who itemizes in 2023, for ``fiscal_model/salt_itemizers.py``, and how much mortgage
interest they deduct, for ``fiscal_model/mortgage_interest.py``.

The IRS tables say how many returns of each income class itemize and what they
deduct. They say nothing about the lists that people kept to themselves because
the standard deduction was larger. This script finds the distributions of state
and local taxes and of other deductions that give the published figures when
every return takes the larger of the two.

In each of 15 income classes, from $15,000 up:

* State and local taxes are a lognormal share of income, with one center and one
  spread for all four filing statuses.
* Other itemized deductions are a second lognormal share, independent of the
  first, with a center and a spread for each status.

These ten numbers reproduce ten published figures: the itemizing returns and the
itemized deductions of each status (Table 1.2), and the taxes that itemizers paid
and were allowed to deduct (Table 2.1). Two groups of classes are exceptions:

* Below $30,000 the fit comes within 9%. Separate returns there itemize less on
  average than the standard deduction, because the spouse itemizes and the law
  then makes both do so.
* Above $1.5 million almost every list is over the cap, so the taxes allowed say
  little about the spread. Those four classes keep the spread of the $1 million
  to $1.5 million class and leave that figure out.

Mortgage interest is a part of the other deductions. The share of itemizers who deduct it
comes from Table 2.1, class by class. The script then finds the middle of the interest that
gives the class's published amount, with the spread in ``fiscal_model/mortgage_interest.py``.

Gifts to charity are another part. The share of itemizers who deduct gifts, and what those
deduct on average as a share of income, come from Table 2.1 as they are, class by class.

    python scripts/fit_salt_itemizers.py           # write the file
    python scripts/fit_salt_itemizers.py --check   # compare it with a new fit

No download is needed. The three tables are in ``fiscal_model/data_files``.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.special import ndtr, ndtri

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.cbo_tax_parameters import (  # noqa: E402
    FILING_STATUS_SUFFIX,
    parameter,
)
from fiscal_model.edition import current_edition  # noqa: E402
from fiscal_model.mortgage_interest import average_interest  # noqa: E402
from fiscal_model.salt_itemizers import (  # noqa: E402
    FIT_PATH,
    FIT_YEAR,
    STATUSES,
    income_slices,
)
from fiscal_model.tax_expenditures_core import SALT_CAP_FLOOR, SALT_MFS_FRACTION  # noqa: E402

DATA = PROJECT_ROOT / "fiscal_model" / "data_files"
TABLE_1_2 = DATA / "irs_soi" / "table_1_2_2023.csv"
TABLE_2_1 = DATA / "tax_expenditures" / "soi_2023_itemized_deductions_by_agi.csv"
TABLE_3_5 = DATA / "capital_gains" / "soi_capital_gains_by_rate_bracket.csv"

LOWEST_INCOME = 15_000.0
#: The spread of taxes is taken from the class that starts at the first figure for
#: every class that starts at the second or above.
SPREAD_FROM, SPREAD_USED_FROM = 1_000_000.0, 1_500_000.0
#: Classes below this get no deduction for business income. What is left of their
#: income is mostly standard deductions larger than the income.
BUSINESS_FROM = 50_000.0

#: From here up the fit has to be exact.
EXACT_FROM = 30_000.0
#: Where the search for the spread of taxes starts. The taxes allowed fall as the
#: spread widens, so one spread fits. But among high incomes with a narrow spread
#: nearly every list is over the cap, and the taxes allowed hardly move. A search
#: that gets there does not come out, so this one starts wide. From 1.0, the last
#: digits of a machine's arithmetic decided whether the $1 million class got there.
FIRST_SPREAD = 1.5

#: Groups of equal size for income, and for state and local taxes.
SLICES, CELLS = 8, 24
_EDGES = ndtri(np.linspace(0.0, 1.0, CELLS + 1))
#: Points at which the other deductions of itemizers are read to add up their interest.
_RANKS, _RANK_WEIGHTS = np.polynomial.legendre.leggauss(24)

#: How Table 1.2 heads the columns of each filing status, and what the first eight hold.
_HEADINGS = {
    "all": "All returns",
    "joint": "Returns of married persons filing jointly and returns of surviving spouses",
    "separate": "Returns of married persons filing separately",
    "head_of_household": "Returns of heads of households",
    "single": "Returns of single persons",
}
_FIELDS = (
    "returns", "agi", "itemizing", "itemized", "standard_returns", "standard",
    "taxable_returns", "taxable",
)
_AMOUNTS = {"agi", "itemized", "standard", "taxable"}

COLUMNS = (
    "agi_lower", "agi_upper", "status", "returns", "mean_agi", "age_amount", "gains_share",
    "business_share", "taxes_center", "taxes_spread", "others_center", "others_spread",
    "interest_chance", "interest_middle", "gift_chance", "gift_share",
)
HEADER = """\
# Who itemizes in 2023: distributions fitted to IRS tables, by income class and filing status.
# Written by scripts/fit_salt_itemizers.py, which says how. Do not edit by hand.
# Read by fiscal_model/salt_itemizers.py and fiscal_model/mortgage_interest.py.
# Tables for tax year 2023, in this repository:
#   Table 1.2 (irs_soi/table_1_2_2023.csv), returns, income and deductions by filing status
#   Table 2.1 (tax_expenditures/soi_2023_itemized_deductions_by_agi.csv), taxes paid and allowed,
#     home mortgage interest and gifts
#   Table 3.5 (capital_gains/soi_capital_gains_by_rate_bracket.csv), gains and dividends
# mean_agi: dollars. age_amount: what the average standard deduction claimed is above the basic
#   amount, in dollars. Age and blindness raise it. Dependents with little income lower it.
# gains_share: income taxed at the capital gains rates, over adjusted gross income.
# business_share: the deduction for business income, over adjusted gross income.
# taxes_*, others_*: center and spread of the logarithm of state and local taxes, and of other
#   itemized deductions, over adjusted gross income.
# interest_chance: the share of itemizers who deduct mortgage interest.
# interest_middle: dollars, the middle of the interest of those who do, before it is cut off at
#   the return's own other deductions.
# gift_chance: the share of itemizers who deduct gifts to charity.
# gift_share: the average gifts of those who do, over the average income of itemizers.
"""


@dataclass(frozen=True)
class IncomeClass:
    """One income class of the IRS tables, in returns and dollars."""

    floor: float
    ceiling: float
    #: ``_FIELDS`` by filing status, and for all returns together.
    table_1_2: dict[str, dict[str, float]]
    taxes_paid: float
    taxes_allowed: float
    gains: float
    #: The share of itemizers who deduct mortgage interest, and what they deduct.
    interest_chance: float
    interest: float
    #: The share of itemizers who deduct gifts, and their average gifts over itemizers' income.
    gift_chance: float
    gift_share: float


@dataclass(frozen=True)
class Fit:
    taxes_center: float
    taxes_spread: float
    #: ``(center, spread)`` by filing status.
    others: dict[str, tuple[float, float]]


def _figure(text: str) -> float:
    """A published figure. The IRS stars one from few returns, and hides some in brackets."""
    text = text.replace(",", "").replace("*", "").strip()
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else 0.0


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _within(rows: list[dict[str, str]], column: str, floor: float, ceiling: float) -> float:
    """The dollars of one column over the finer classes inside a class."""
    inside = (
        _figure(row[column])
        for row in rows
        if float(row["agi_lower"]) >= floor and float(row["agi_upper"] or math.inf) <= ceiling
    )
    return 1e3 * sum(inside)


def read_classes() -> list[IncomeClass]:
    """The 15 income classes, from the three tables."""
    with TABLE_1_2.open(encoding="utf-8-sig", newline="") as fh:
        table = list(csv.reader(fh))
    headings = next(row for row in table if _HEADINGS["joint"] in row)
    first_column = {name: headings.index(text) for name, text in _HEADINGS.items()}
    end = next(i for i, row in enumerate(table) if row[0] == "Taxable returns, total")
    itemizers = _rows(TABLE_2_1)
    gains = [row for row in _rows(TABLE_3_5) if row["tax_year"] == str(FIT_YEAR)]

    classes = []
    for row in table[:end]:
        label = re.fullmatch(r"\$([\d,]+) (?:under \$([\d,]+)|or more)", row[0].strip())
        if not label or _figure(label[1]) < LOWEST_INCOME:
            continue
        floor, ceiling = _figure(label[1]), _figure(label[2]) if label[2] else math.inf
        by_status = {
            name: {
                field: _figure(cell) * (1e3 if field in _AMOUNTS else 1.0)
                for field, cell in zip(_FIELDS, row[first:], strict=False)
            }
            for name, first in first_column.items()
        }
        itemizing = _within(itemizers, "returns", floor, ceiling)
        givers = _within(itemizers, "charitable_returns", floor, ceiling)
        gifts = _within(itemizers, "charitable_amount", floor, ceiling)
        income = _within(itemizers, "agi_less_deficit", floor, ceiling)
        classes.append(
            IncomeClass(
                floor=floor,
                ceiling=ceiling,
                table_1_2=by_status,
                taxes_paid=_within(itemizers, "salt_amount", floor, ceiling),
                taxes_allowed=_within(itemizers, "salt_limited_amount", floor, ceiling),
                gains=_within(gains, "income_taxed_at_rate_thousands", floor, ceiling),
                interest_chance=_within(itemizers, "mortgage_interest_returns", floor, ceiling)
                / itemizing,
                interest=_within(itemizers, "mortgage_interest_amount", floor, ceiling),
                gift_chance=givers / itemizing,
                gift_share=(gifts / givers) / (income / itemizing),
            )
        )
    return classes


def average_standard_deduction(figures: dict[str, float]) -> float:
    return figures["standard"] / figures["standard_returns"]


class Cells(NamedTuple):
    """The returns of one class and status, cut by income and by state and local taxes."""

    #: Returns in each cell, the same number in all of them.
    each: float
    paid: np.ndarray
    allowed: np.ndarray
    #: The center and spread of the logarithm of other deductions, in dollars.
    log_others: np.ndarray
    spread: float
    #: Where a cell starts to itemize, in standard deviations from that center.
    line: np.ndarray


def cells_of(income_class: IncomeClass, status: str, fit: Fit) -> Cells:
    figures = income_class.table_1_2[status]
    mean = figures["agi"] / figures["returns"]
    income = income_slices(income_class.floor, income_class.ceiling, mean, SLICES)[:, None]
    # The average of a lognormal share within each cell.
    share = np.exp(fit.taxes_center + fit.taxes_spread**2 / 2.0) * CELLS * np.diff(
        ndtr(_EDGES - fit.taxes_spread)
    )
    paid = income * share
    cap = SALT_CAP_FLOOR * (SALT_MFS_FRACTION if status == "separate" else 1.0)
    allowed = np.minimum(paid, cap)

    center, spread = fit.others[status]
    log_others = np.log(income) + center
    # Itemize when other deductions are above what the allowed taxes leave to reach.
    line = np.maximum(average_standard_deduction(figures) - allowed, 0.0)
    with np.errstate(divide="ignore"):
        distance = (np.log(line) - log_others) / spread
    return Cells(
        figures["returns"] / distance.size, paid, allowed, log_others, spread, distance
    )


def itemizers_of(
    income_class: IncomeClass, status: str, fit: Fit
) -> tuple[float, float, float, float]:
    """``(returns that itemize, taxes paid, taxes allowed, other deductions)`` under a fit."""
    each, paid, allowed, log_others, spread, line = cells_of(income_class, status, fit)
    itemizes = ndtr(-line)
    others = np.exp(log_others + spread**2 / 2.0) * ndtr(spread - line)
    return (
        each * float(itemizes.sum()),
        each * float((itemizes * paid).sum()),
        each * float((itemizes * allowed).sum()),
        each * float(others.sum()),
    )


def interest_middle(income_class: IncomeClass, fit: Fit) -> float:
    """The middle of the interest with which a class deducts what the IRS says, in dollars."""
    lists, returns = [], []
    for status in STATUSES:
        cells = cells_of(income_class, status, fit)
        first = ndtr(cells.line)[..., None]
        rank = first + (1.0 - first) * (_RANKS + 1.0) / 2.0
        lists.append(np.exp(cells.log_others[..., None] + cells.spread * ndtri(rank)).ravel())
        returns.append((cells.each * (1.0 - first) * _RANK_WEIGHTS / 2.0).ravel())
    others, itemizers = np.concatenate(lists), np.concatenate(returns)

    def gap(log_middle: float) -> float:
        interest = average_interest(others, math.exp(log_middle))
        return income_class.interest_chance * float(itemizers @ interest) - income_class.interest

    return math.exp(brentq(gap, math.log(1e3), math.log(1e6), xtol=1e-12))


def fit_class(income_class: IncomeClass, taxes_spread: float | None = None) -> Fit:
    """The fit of one class. With ``taxes_spread`` given, taxes allowed are left out."""
    tables = income_class.table_1_2
    published = [tables[status]["itemizing"] for status in STATUSES]
    published += [tables[status]["itemized"] for status in STATUSES]
    published.append(income_class.taxes_paid)
    if taxes_spread is None:
        published.append(income_class.taxes_allowed)

    def unpack(values: np.ndarray) -> Fit:
        spread = float(np.exp(values[1])) if taxes_spread is None else taxes_spread
        pairs = values[-2 * len(STATUSES) :].reshape(-1, 2)
        others = {
            status: (float(center), float(np.exp(log_spread)))
            for status, (center, log_spread) in zip(STATUSES, pairs, strict=True)
        }
        return Fit(float(values[0]), spread, others)

    def gaps(values: np.ndarray) -> np.ndarray:
        """The logarithm of fitted over published, for each figure."""
        fit = unpack(values)
        by_status = [itemizers_of(income_class, status, fit) for status in STATUSES]
        returns, paid, allowed, others = np.array(by_status).T
        fitted = [*returns, *(allowed + others), paid.sum()]
        if taxes_spread is None:
            fitted.append(allowed.sum())
        return np.asarray(np.log(np.array(fitted) / published))

    everyone = tables["all"]
    paid_by_itemizers = income_class.taxes_paid / everyone["itemizing"]
    start = [math.log(paid_by_itemizers / (everyone["agi"] / everyone["returns"]))]
    if taxes_spread is None:
        start.append(math.log(FIRST_SPREAD))
    for status in STATUSES:
        mean = tables[status]["agi"] / tables[status]["returns"]
        start += [math.log(0.5 * average_standard_deduction(tables[status]) / mean), 0.0]
    # On its way the solver tries some spreads so wide that they overflow. It then
    # takes a shorter step.
    with np.errstate(all="ignore"):
        solution = least_squares(gaps, start, xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=400)
    if income_class.floor >= EXACT_FROM and np.abs(solution.fun).max() > 1e-6:
        raise RuntimeError(f"No fit for the class from ${income_class.floor:,.0f}")
    return unpack(solution.x)


def fit_all(classes: list[IncomeClass]) -> list[Fit]:
    fits: list[Fit] = []
    top_spread: float | None = None
    for income_class in classes:
        above = income_class.floor >= SPREAD_USED_FROM
        fits.append(fit_class(income_class, top_spread if above else None))
        if income_class.floor == SPREAD_FROM:
            top_spread = fits[-1].taxes_spread
    return fits


def table(classes: list[IncomeClass], fits: list[Fit]) -> list[dict[str, str | float]]:
    """The rows of the file: one for each class and status."""
    rows: list[dict[str, str | float]] = []
    for income_class, fit in zip(classes, fits, strict=True):
        everyone = income_class.table_1_2["all"]
        business = (
            everyone["agi"] - everyone["itemized"] - everyone["standard"] - everyone["taxable"]
        )
        has_business = income_class.floor >= BUSINESS_FROM
        middle = interest_middle(income_class, fit)
        for status in STATUSES:
            figures = income_class.table_1_2[status]
            basic = parameter(
                current_edition(),
                f"tp_std_deduction_{FILING_STATUS_SUFFIX[status]}",
                FIT_YEAR,
            )
            center, spread = fit.others[status]
            open_ended = math.isinf(income_class.ceiling)
            rows.append(
                {
                    "agi_lower": income_class.floor,
                    "agi_upper": "" if open_ended else income_class.ceiling,
                    "status": status,
                    "returns": figures["returns"],
                    "mean_agi": figures["agi"] / figures["returns"],
                    "age_amount": average_standard_deduction(figures) - basic,
                    "gains_share": income_class.gains / everyone["agi"],
                    "business_share": (
                        max(0.0, business / everyone["agi"]) if has_business else 0.0
                    ),
                    "taxes_center": fit.taxes_center,
                    "taxes_spread": fit.taxes_spread,
                    "others_center": center,
                    "others_spread": spread,
                    "interest_chance": income_class.interest_chance,
                    "interest_middle": middle,
                    "gift_chance": income_class.gift_chance,
                    "gift_share": income_class.gift_share,
                }
            )
    return rows


def render(rows: list[dict[str, str | float]]) -> str:
    out = io.StringIO()
    out.write(HEADER)
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {k: v if isinstance(v, str) else f"{v:.9g}" for k, v in row.items()}
        )
    return out.getvalue()


def differences(rows: list[dict[str, str | float]], path: Path) -> list[str]:
    """Where a new fit and the file disagree."""
    out = []
    for new, old in zip(rows, _rows(path), strict=True):
        where = f"{old['status']} from ${float(old['agi_lower']):,.0f}"
        for column, value in new.items():
            kept = old[column]
            if isinstance(value, str):
                same = value == kept
            elif column.endswith(("_center", "_spread")):
                # Below $30,000 several fits are almost equally good, and the solver
                # stops at slightly different ones on different machines.
                same = abs(value - float(kept)) < 2e-3
            elif column == "interest_middle":
                # It follows from the fit of the other deductions.
                same = math.isclose(value, float(kept), rel_tol=2e-3)
            else:
                same = math.isclose(value, float(kept), rel_tol=1e-6, abs_tol=1e-6)
            if not same:
                out.append(f"{where}: {column} is {kept} in the file and {value} now")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit who itemizes in 2023")
    parser.add_argument("--check", action="store_true", help="compare the file with a new fit")
    args = parser.parse_args()

    classes = read_classes()
    fits = fit_all(classes)
    rows = table(classes, fits)
    if args.check:
        wrong = differences(rows, FIT_PATH)
        if wrong:
            raise SystemExit("\n".join(wrong))
        print(f"{FIT_PATH.name} matches a new fit, {len(rows)} rows")
        return
    FIT_PATH.write_text(render(rows), encoding="utf-8", newline="\n")
    print(f"Wrote {FIT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
