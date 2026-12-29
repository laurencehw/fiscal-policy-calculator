"""The population behind the "Who pays" tables and the overlaps in Build.

Every surface that runs the household calculator on the bundled file reads it through
:func:`load_default_population`, so they all see the same people:

1. :func:`fiscal_model.data.cps_asec.load_tax_microdata` has every return that the people in the
   Census survey could file.
2. :func:`fiscal_model.microsim.top_tail.augment_top_tail` replaces the highest incomes, where the
   survey has few returns, with records made from the IRS's own classes. In them each kind of
   income has the share that :mod:`fiscal_model.microsim.income_mix` reads from the IRS, and
   ``income_mix.with_gains_split`` says for every return which gains are taxed at the lower rates.
3. :func:`fiscal_model.microsim.work_numbers.in_two_copies` splits the returns of people who may
   have no Social Security number into those who have one and those who do not.
4. :func:`match_to_returns` sets the weights of those who file to the IRS's returns and income
   by class of income and filing status. By class of income it also meets the IRS's returns with
   a child credit, those with an earned income credit and no child, and the amount of each kind
   of income. The people who file nothing stay in.

Each row has two weights. ``filing_weight`` counts the returns that are filed and adds up to
the IRS's number. ``weight`` counts all such families, filing or not. A comparison with IRS
tables reads the first (:func:`load_filed_returns`), and a table of all households the second.

A synthetic or fixture file (``MicrodataSource.is_synthetic``) is returned as it is: the IRS's
national totals would rescale a toy frame into nonsense.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .work_numbers import RETURNS_WITHOUT_NUMBER, in_two_copies, without_number

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .soi_calibration import AmountToMeet, CellCalibrationDiagnostics, ReturnsToCount

#: The year of the IRS tables, which is the year of the survey's incomes.
DEFAULT_CALIBRATION_YEAR = 2023
#: The projection that the tax amounts of that year are read from. They are law, so they do not
#: follow the projection that the site runs on.
_KNOWS_2023 = "cbo_feb_2026"


def survey_weight_that_files(
    units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR
) -> np.ndarray:
    """How much of each unit's survey weight files a return.

    Whoever has to file or has wages counts as a filer. Dependents who have wages and need not
    file are the exception: the same part of them all files, so that dependents have as many
    returns as at the IRS. Where the IRS has more returns of a class and status than that, the
    same part of the other units with income there files too, up to all of them. Dependents
    without wages are not among those.

    Of the families without a Social Security number the same part files everywhere, so that
    they have as many returns as the IRS counts.

    The IRS also has 2.2 million returns without income, most of them with a business loss.
    The survey has almost none, so they are left out.
    """
    from .filing_threshold import RETURNS_EXCEPT_DEPENDENTS_2023, likely_files, must_file
    from .soi_calibration import filing_status_cells, returns_by_cell

    income = units["agi"].to_numpy(dtype=float)
    survey = units["weight"].to_numpy(dtype=float)
    earns = income >= 1
    files = likely_files(units) & earns
    filing = np.where(files, survey, 0.0)
    floors, published = returns_by_cell(year)

    dependents = returns_of_dependents(units)
    due = must_file(units)
    may = dependents & files & ~due
    if may.any():
        everybody = float(sum(returns.sum() for returns in published.values()))
        wanted = everybody - RETURNS_EXCEPT_DEPENDENTS_2023 - survey[dependents & files & due].sum()
        filing[may] *= min(1.0, max(0.0, wanted / survey[may].sum()))

    income_class = np.searchsorted(floors, income, side="right") - 1
    status = filing_status_cells(units)
    for name, returns in published.items():
        for i, wanted in enumerate(returns):
            here = earns & (income_class == i) & (status == name)
            others = here & ~files & ~dependents
            missing, there = wanted - filing[here].sum(), survey[others].sum()
            if missing > 0 and there > 0:
                filing[others] = survey[others] * min(1.0, missing / there)
    unnumbered = families_without_number(units)
    if unnumbered.any():
        filing[unnumbered] *= min(1.0, RETURNS_WITHOUT_NUMBER / filing[unnumbered].sum())
    return filing


def families_without_number(units: pd.DataFrame) -> np.ndarray:
    """Which rows are families, not dependents, whose filer has no Social Security number."""
    return without_number(units) & ~returns_of_dependents(units)


def returns_of_dependents(units: pd.DataFrame) -> np.ndarray:
    """Which rows are returns that somebody's dependents file for themselves."""
    return np.asarray(units["claimed"].to_numpy() == 1)


def returns_with_credits(
    units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR
) -> list[ReturnsToCount]:
    """The returns that get a child credit, and workers without children who get theirs.

    Three numbers: the returns that take a child credit off their tax, those that are paid one,
    and those with an earned income credit and no child. Who gets which is worked out on each
    return with the law of ``year``. The first credit has the $500 for other dependents in it, as
    in the IRS's table. The numbers of returns are the IRS's. Its dollars, and the earned income
    credit of families with children, are left to check the file with
    (``planning/lanes/REVIEW_children_on_returns.md``, ``REVIEW_workers_without_children.md``).
    """
    from fiscal_model import credits_current_law as credits
    from fiscal_model.data.irs_soi import IRSSOIData
    from fiscal_model.edition import on_edition

    from .soi_calibration import ReturnsToCount

    with on_edition(_KNOWS_2023):
        law = credits.child_credit_today(year)
        calculator = credits.calculator_with_earned_income_credit(year)
        before = calculator.apply_reform(units, law)
        others = before["dependent_count"] - credits.children_who_count(before, law)
        against_tax, paid_out = credits.credits_by_part(before, law, year, others)
    without_children = calculator.eitc_qualifying_children(units) == 0
    loader = IRSSOIData()
    published = loader.get_family_credits(year)
    return [
        ReturnsToCount(
            "child credit against tax",
            against_tax.to_numpy(dtype=float) >= 1,
            np.array([income_class.against_tax_returns for income_class in published]),
        ),
        ReturnsToCount(
            "child credit paid out",
            paid_out.to_numpy(dtype=float) >= 1,
            np.array([income_class.refunded_returns for income_class in published]),
        ),
        ReturnsToCount(
            "earned income credit without children",
            without_children & (before["eitc_value"].to_numpy(dtype=float) >= 1),
            np.array(loader.get_workers_without_children(year)),
        ),
    ]


def incomes_by_kind(
    units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR
) -> list[AmountToMeet]:
    """The IRS's business income, interest, dividends, gains, pensions and taxed benefits.

    Wages are what these leave of a class's income, which is met already. The records added for
    the highest incomes have the mix of their class to begin with, so nothing is asked of them
    (``planning/lanes/REVIEW_income_mix.md``).
    """
    from .income_mix import counted_in, income_of_each_kind
    from .soi_calibration import AmountToMeet

    mix = counted_in(year)
    income = np.where(_made_up_classes(units, mix.floors), 0.0, mix.income)
    return [
        AmountToMeet(kind, dollars, mix.share_of(kind) * income)
        for kind, dollars in income_of_each_kind(units).items()
        if kind != "wages"
    ]


def _made_up_classes(units: pd.DataFrame, floors: np.ndarray) -> np.ndarray:
    """Which of the IRS's classes of income have records added for the highest incomes."""
    from .top_tail import SYNTHETIC_SOURCE_LABEL

    added = units.loc[units["source"] == SYNTHETIC_SOURCE_LABEL, "agi"].to_numpy(dtype=float)
    return np.bincount(_class_of(added, floors), minlength=len(floors)) > 0


def _class_of(income: np.ndarray, floors: np.ndarray) -> np.ndarray:
    return np.maximum(np.searchsorted(floors, income, side="right") - 1, 0)


def match_filers(
    units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR
) -> tuple[np.ndarray, CellCalibrationDiagnostics]:
    """How many returns each unit stands for, and how the IRS's numbers were met.

    The weights of :func:`survey_weight_that_files` move as little as they can to meet the
    IRS's count and income in each class and status, and in each class its returns with the
    credits of :func:`returns_with_credits` and its :func:`incomes_by_kind`. The dependents'
    returns of each class stay as many as they are, and so do those of families without a Social
    Security number. The children on a class's returns stay as many as they are without the
    amounts by kind, whose weights would move them to older people.
    """
    from fiscal_model.credits_current_law import CHILD_BANDS

    from .soi_calibration import (
        AmountToMeet,
        ReturnsToCount,
        calibrate_cells_to_soi,
        returns_by_cell,
    )

    filing = survey_weight_that_files(units, year)
    files = filing > 0
    returns = units[files].assign(weight=filing[files])
    floors, _ = returns_by_cell(year)
    income_class = _class_of(returns["agi"].to_numpy(dtype=float), floors)

    def in_each_class(amounts: np.ndarray, weights: pd.Series) -> np.ndarray:
        return np.bincount(income_class, weights=weights * amounts, minlength=len(floors))

    def as_they_are(name: str, rows: np.ndarray) -> ReturnsToCount:
        return ReturnsToCount(name, rows, in_each_class(rows, returns["weight"]))

    counts = [
        *returns_with_credits(returns, year),
        as_they_are("returns of dependents", returns_of_dependents(returns)),
        as_they_are("returns without a number", families_without_number(returns)),
    ]
    without_kinds, _ = calibrate_cells_to_soi(returns, year=year, counts=counts)
    children = returns[CHILD_BANDS].sum(axis=1).to_numpy(dtype=float)
    as_many = np.where(
        _made_up_classes(returns, floors), 0.0, in_each_class(children, without_kinds["weight"])
    )
    amounts = [*incomes_by_kind(returns, year), AmountToMeet("children", children, as_many)]
    matched, diagnostics = calibrate_cells_to_soi(
        returns, year=year, counts=counts, amounts=amounts
    )
    filing[files] = matched["weight"].to_numpy(dtype=float)
    return filing, diagnostics


def _who_files_nothing(
    units: pd.DataFrame, filing: np.ndarray, left_over: np.ndarray, year: int
) -> np.ndarray:
    """How many families each unit stands for that file nothing.

    They are what the returns leave over, in the same proportions, but only so many as there
    are. With the returns' own, the children under 18 are as many as CBO counts in ``year``. The
    families without a child are as many as the survey's, once for those with a filer or spouse
    of 65 or more and once for the others. The returns take more older people than their share of
    the survey, and without this the families that file nothing would not make up for it.
    """
    from fiscal_model import cbo_population
    from fiscal_model.credits_current_law import CHILD_BANDS

    counted = cbo_population.children(year)
    under_18 = counted.under_6 + counted.age_6_to_16 + counted.age_17
    children = units[CHILD_BANDS].sum(axis=1).to_numpy(dtype=float)
    survey = units["weight"].to_numpy(dtype=float)
    older = units[["age_head", "age_spouse"]].max(axis=1).to_numpy() >= 65
    childless = (children == 0) & ~returns_of_dependents(units)
    nothing = left_over.copy()
    for these, one_each, there_are in (
        (children > 0, children, under_18),
        (childless & older, np.ones(len(units)), survey[childless & older].sum()),
        (childless & ~older, np.ones(len(units)), survey[childless & ~older].sum()),
    ):
        left = float((left_over * one_each)[these].sum())
        missing = max(float(there_are) - float((filing * one_each)[these].sum()), 0.0)
        nothing[these] *= missing / left if left > 0 else 1.0
    return nothing


def match_to_returns(units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR) -> pd.DataFrame:
    """``units`` with the weights of those who file set to the IRS's returns.

    What :func:`match_filers` leaves of a unit's survey weight stays in ``weight`` as people
    who file nothing, unless the law asks for their return, as far as
    :func:`_who_files_nothing` goes.
    """
    from .filing_threshold import must_file

    survey = units["weight"].to_numpy(dtype=float)
    filing, _ = match_filers(units, year)
    due = must_file(units) & (units["agi"].to_numpy(dtype=float) >= 1)
    left_over = np.where(due, 0.0, np.maximum(survey - filing, 0.0))
    everybody = filing + _who_files_nothing(units, filing, left_over, year)
    return units.assign(weight=everybody, filing_weight=filing)


@lru_cache(maxsize=4)
def _calibrated(path: str | None, mtime_ns: int) -> pd.DataFrame:
    from fiscal_model.data.cps_asec import load_tax_microdata
    from fiscal_model.microsim.top_tail import augment_top_tail

    from .income_mix import with_gains_split

    raw, source = load_tax_microdata(path)
    if source.is_synthetic:
        return raw.assign(filing_weight=raw["weight"])
    augmented, _ = augment_top_tail(raw, year=DEFAULT_CALIBRATION_YEAR, by_status=True)
    units = with_gains_split(augmented, DEFAULT_CALIBRATION_YEAR)
    return match_to_returns(in_two_copies(units))


def load_default_population(path: str | Path | None = None) -> pd.DataFrame:
    """Every family and every return, matched to the IRS (a fresh copy on every call).

    Cached per process on the file's path and modification time, so a rebuilt
    file is picked up without a restart.

    Raises:
        FileNotFoundError / ValueError: as
            :func:`fiscal_model.data.cps_asec.load_tax_microdata`.
    """
    from fiscal_model.data.cps_asec import _default_microdata_path

    resolved = Path(path).resolve() if path else _default_microdata_path()
    mtime_ns = resolved.stat().st_mtime_ns if resolved.exists() else -1
    key = str(resolved) if path else None
    return _calibrated(key, mtime_ns).copy()


def load_filed_returns(path: str | Path | None = None) -> pd.DataFrame:
    """The returns that are filed, with ``weight`` as the IRS counts them."""
    population = load_default_population(path)
    filed = population[population["filing_weight"] > 0]
    return filed.assign(weight=filed["filing_weight"])


def without_dependents(returns: pd.DataFrame) -> pd.DataFrame:
    """``returns`` without the ones that dependents file for themselves.

    A dependent is on the family's return already, so a table of families leaves these out, as
    the Tax Policy Center's and the Joint Committee's tables do.
    """
    return returns[returns["claimed"] == 0] if "claimed" in returns.columns else returns


__all__ = [
    "DEFAULT_CALIBRATION_YEAR",
    "families_without_number",
    "load_default_population",
    "load_filed_returns",
    "match_filers",
    "match_to_returns",
    "returns_of_dependents",
    "returns_with_credits",
    "survey_weight_that_files",
    "without_dependents",
]
