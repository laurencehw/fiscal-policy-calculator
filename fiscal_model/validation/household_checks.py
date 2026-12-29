"""
The household file beside what the IRS paid out to families.

The pages on credits for families rest on the household file, and so do their answers to "Who
pays". Credits that were really paid test the file:

- **The child credit of 2021.** It went to nearly every family with a child, whatever the family
  earned. It is worked out here the way the pages work out a proposal: every family that
  qualifies is taken to claim it. The number of children is CBO's for 2021, and the incomes are
  the file's of 2023, taken back by CBO's pay per return.
- **The credits of 2023**, the year of the file's incomes: the child credit, and the earned
  income credit by the number of children.
- **The earned income credit of 2021 for workers without children**, by age. For that year alone
  it was nearly three times as large, and open from 19 on with no upper limit. It is worked out
  like the child credit of 2021. The IRS paid less than this gives, and one reason is known: 15.8
  million returns had unemployment pay in 2021 and 4.7 million in 2023 (IRS, table 1.4). That pay
  is income but not earnings, so it lowers this credit, and the file has the incomes of 2023.

What the file is matched to is not a test of it. In every class of income it has the IRS's number
of returns, their income, the number that get a child credit, and the number of workers without
children who get their earned income credit (:mod:`fiscal_model.microsim.population`). The dollars
below set no weight. They are still not a blind test, because I had seen them when I chose the
methods (``planning/lanes/REVIEW_children_on_returns.md``, ``REVIEW_workers_without_children.md``).
They are never averaged with the comparisons of scores.
"""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from fiscal_model.cbo_income_detail import series
from fiscal_model.credits_core import STUDENTS_QUALIFY_FROM
from fiscal_model.credits_current_law import (
    calculator_with_earned_income_credit,
    child_credit_today,
    children_who_count,
    credits_by_part,
    with_projected_children,
)
from fiscal_model.credits_factory import create_restore_2021_child_credit
from fiscal_model.credits_microdata import INCOME_COLUMNS
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.edition import on_edition
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import load_default_population, without_dependents

DATA = Path(__file__).resolve().parents[1] / "data_files" / "household_checks"

#: The projections that have the pay and the number of returns of the two years. They are past,
#: so they do not follow the projection that the site runs on.
_KNOWS_2021 = "cbo_feb_2024"
_KNOWS_2023 = "cbo_feb_2026"

#: The earned income credit of 2021 for workers without children (P.L. 117-2, sec. 9621, with the
#: amounts in https://www.everycrsreport.com/reports/IN11823.html).
_WORKERS_WITHOUT_CHILDREN_2021 = {
    "eitc_childless_max_credit": 1_502.0,
    "eitc_childless_phasein_rate": 0.153,
    "eitc_childless_phaseout_rate": 0.153,
    "eitc_childless_phaseout_start_single": 11_610.0,
    "eitc_childless_phaseout_start_married": 17_560.0,
    "eitc_childless_min_age": 19,
    "eitc_childless_min_age_student": STUDENTS_QUALIFY_FROM,
    "eitc_childless_max_age": 200,
}


class Row(NamedTuple):
    """One group of families, $ billions."""

    group: str
    irs: float
    here: float


class Check(NamedTuple):
    """One credit in one year."""

    id: str
    credit: str
    year: int
    #: How the rows split the credit, for use behind its name.
    groups: str
    document: str
    url: str
    rows: tuple[Row, ...]
    #: The part of the calculator's amounts that goes to families that file no return.
    to_families_that_file_nothing: float

    @property
    def irs(self) -> float:
        return sum(row.irs for row in self.rows)

    @property
    def here(self) -> float:
        return sum(row.here for row in self.rows)


def _printed(name: str) -> list[dict[str, float]]:
    with (DATA / name).open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return [{column: float(value) for column, value in row.items()} for row in rows]


@cache
def _families() -> pd.DataFrame:
    """Every family, with the part of its weight that files a return."""
    return without_dependents(load_default_population())


def _pay_per_return(edition: str, year: int) -> float:
    return series(edition, "rev_iit_wages")[year] / series(edition, "rev_iit_returns_total")[year]


def _incomes_of_2021(families: pd.DataFrame) -> pd.DataFrame:
    """``families`` with their incomes of 2023 taken back to 2021."""
    growth = _pay_per_return(_KNOWS_2021, 2021) / _pay_per_return(_KNOWS_2023, 2023)
    return families.assign(**{name: families[name] * growth for name in INCOME_COLUMNS})


def _income_class(floor: float, above: float | None) -> str:
    if above is None:
        return f"${floor:,.0f} and more"
    return f"${floor:,.0f} to ${above:,.0f}" if floor > 0 else f"Under ${above:,.0f}"


def _child_credit_of_2021() -> Check:
    """The payments in advance and the credit on the return, for the families that qualified.

    The credit was paid in full whatever the family's tax, so the brackets of 2021 don't matter.
    """
    families = _families()
    then = with_projected_children(_incomes_of_2021(families), 2021)
    law = create_restore_2021_child_credit().child_credit_parameters()
    credit = MicroTaxCalculator(year=2021).apply_reform(then, law)["ctc_value"].to_numpy(dtype=float)
    dollars = credit * then["weight"].to_numpy(dtype=float) / 1e9
    printed = _printed("child_credit_2021.csv")
    floors = [row["agi_floor"] for row in printed]
    income_class = np.searchsorted(floors, then["agi"].to_numpy(dtype=float), side="right") - 1
    income_class = np.maximum(income_class, 0)
    files = (families["filing_weight"] / families["weight"]).to_numpy(dtype=float)
    return Check(
        id="child_credit_of_2021",
        credit="The child credit of 2021",
        year=2021,
        groups="by income",
        document="IRS, Statistics of Income, preliminary data for 2021, table 1",
        url="https://www.irs.gov/pub/irs-soi/soi-a-inpre-id2303.pdf",
        rows=tuple(
            Row(
                _income_class(row["agi_floor"], above),
                (row["advance_thousands"] + row["credit_thousands"]) / 1e6,
                float(dollars[income_class == i].sum()),
            )
            for i, (row, above) in enumerate(zip(printed, [*floors[1:], None], strict=True))
        ),
        to_families_that_file_nothing=float((dollars * (1.0 - files)).sum()),
    )


def _credits_of_2023() -> tuple[Check, Check]:
    """The child credit and the earned income credit on the returns of 2023."""
    families = _families()
    weight = families["weight"].to_numpy(dtype=float) / 1e9
    files = (families["filing_weight"] / families["weight"]).to_numpy(dtype=float)
    with on_edition(_KNOWS_2023):
        law = child_credit_today(2023)
        calculator = calculator_with_earned_income_credit(2023)
        returns = calculator.apply_reform(families, law)
        others = returns["dependent_count"] - children_who_count(returns, law)
        against_tax, paid_out = (
            part.to_numpy(dtype=float) * weight
            for part in credits_by_part(returns, law, 2023, others)
        )
    earned = returns["eitc_value"].to_numpy(dtype=float) * weight
    children = np.minimum(calculator.eitc_qualifying_children(families), 3)
    irs = IRSSOIData().get_family_credits(2023)
    child_credit = Check(
        id="child_credit_of_2023",
        credit="The child credit of 2023",
        year=2023,
        groups="by how it is paid",
        document="IRS, Statistics of Income, table 3.3 for 2023",
        url="https://www.irs.gov/statistics/soi-tax-stats-individual-statistical-tables-by-size-of-adjusted-gross-income",
        rows=(
            Row("Taken off the tax", sum(row.against_tax for row in irs), float(against_tax.sum())),
            Row("Paid out", sum(row.refunded for row in irs), float(paid_out.sum())),
        ),
        to_families_that_file_nothing=float(((against_tax + paid_out) * (1.0 - files)).sum()),
    )
    earned_income_credit = Check(
        id="earned_income_credit_of_2023",
        credit="The earned income credit of 2023",
        year=2023,
        groups="by number of children",
        document="IRS, Statistics of Income, table 2.5 for 2023, as printed in CRS R43805",
        url="https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html",
        rows=tuple(
            Row(name, row["credit_thousands"] / 1e6, float(earned[children == row["children"]].sum()))
            for name, row in zip(
                ("None", "One", "Two", "Three or more"),
                _printed("earned_income_credit_2023.csv"),
                strict=True,
            )
        ),
        to_families_that_file_nothing=float((earned * (1.0 - files)).sum()),
    )
    return child_credit, earned_income_credit


def _workers_without_children_of_2021() -> Check:
    """The larger credit of 2021 for workers without children, for everybody who qualified."""
    then = _incomes_of_2021(_families())
    calculator = MicroTaxCalculator(year=2021)
    credit = calculator.apply_reform(then, _WORKERS_WITHOUT_CHILDREN_2021)["eitc_value"]
    without_children = calculator.eitc_qualifying_children(then) == 0
    dollars = np.where(without_children, credit * then["weight"], 0.0) / 1e9
    # The IRS's groups go by the spouse who is of the usual age, from 25 to 64, if there is one.
    head = then["age_head"].to_numpy(dtype=float)
    spouse = np.where(then["married"] == 1, then["age_spouse"], head)
    usual = ((head >= 25) & (head < 65)) | ((spouse >= 25) & (spouse < 65))
    group = np.where(usual, 1, np.where(np.maximum(head, spouse) < 25, 0, 2))
    files = (then["filing_weight"] / then["weight"]).to_numpy(dtype=float)
    return Check(
        id="workers_without_children_of_2021",
        credit="The earned income credit of 2021 for workers without children",
        year=2021,
        groups="by age",
        document="IRS data for 2021, as printed by the Tax Policy Center in September 2024, table 2A",
        url="https://taxpolicycenter.org/sites/default/files/2024-10/Final_2021_expanded_EITC_brief%20reformatted%2009052024.pdf",
        rows=tuple(
            Row(name, row["credit_thousands"] / 1e6, float(dollars[group == i].sum()))
            for i, (name, row) in enumerate(
                zip(
                    ("19 to 24", "25 to 64", "65 and over"),
                    _printed("workers_without_children_2021.csv"),
                    strict=True,
                )
            )
        ),
        to_families_that_file_nothing=float((dollars * (1.0 - files)).sum()),
    )


def household_checks() -> list[Check]:
    return [
        _child_credit_of_2021(),
        *_credits_of_2023(),
        _workers_without_children_of_2021(),
    ]


__all__ = ["Check", "Row", "household_checks"]
