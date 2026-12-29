"""The population behind the "Who pays" tables and the overlaps in Build.

Every surface that runs the household calculator on the bundled file reads it through
:func:`load_default_population`, so they all see the same people:

1. :func:`fiscal_model.data.cps_asec.load_tax_microdata` has every return that the people in the
   Census survey could file.
2. :func:`fiscal_model.microsim.top_tail.augment_top_tail` adds the high incomes that the survey
   misses, from the IRS's own classes.
3. :func:`match_to_returns` sets the weights of those who file to the IRS's returns and income,
   by class of income and filing status, and keeps the people who file nothing.

Each row has two weights. ``filing_weight`` counts the returns that are filed and adds up to
the IRS's number. ``weight`` counts all such families, filing or not. A comparison with IRS
tables reads the first (:func:`load_filed_returns`), and a table of all households the second.

A synthetic or fixture file (``MicrodataSource.is_synthetic``) is returned as it is: the IRS's
national totals would rescale a toy frame into nonsense.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

#: The year of the IRS tables, which is the year of the survey's incomes.
DEFAULT_CALIBRATION_YEAR = 2023


def survey_weight_that_files(
    units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR
) -> np.ndarray:
    """How much of each unit's survey weight files a return.

    Whoever has to file or has wages counts as a filer. Where the IRS has more returns of a
    class and status than that, the same part of the other units with income there files too,
    up to all of them.

    The IRS also has 2.2 million returns without income, most of them with a business loss.
    The survey has almost none, so they are left out.
    """
    from .filing_threshold import likely_files
    from .soi_calibration import filing_status_cells, returns_by_cell

    income = units["agi"].to_numpy(dtype=float)
    survey = units["weight"].to_numpy(dtype=float)
    earns = income >= 1
    files = likely_files(units) & earns
    filing = np.where(files, survey, 0.0)
    floors, published = returns_by_cell(year)
    income_class = np.searchsorted(floors, income, side="right") - 1
    status = filing_status_cells(units)
    for name, returns in published.items():
        for i, wanted in enumerate(returns):
            here = earns & (income_class == i) & (status == name)
            others = here & ~files
            missing, there = wanted - filing[here].sum(), survey[others].sum()
            if missing > 0 and there > 0:
                filing[others] = survey[others] * min(1.0, missing / there)
    return filing


def match_to_returns(units: pd.DataFrame, year: int = DEFAULT_CALIBRATION_YEAR) -> pd.DataFrame:
    """``units`` with the weights of those who file set to the IRS's returns and income.

    The weights of :func:`survey_weight_that_files` are tilted to meet the IRS's count and
    income in each class and status. What this leaves of a unit's survey weight stays in
    ``weight`` as people who file nothing, unless the law asks for their return.
    """
    from .filing_threshold import must_file
    from .soi_calibration import calibrate_cells_to_soi

    survey = units["weight"].to_numpy(dtype=float)
    filing = survey_weight_that_files(units, year)
    filers = filing > 0
    matched, _ = calibrate_cells_to_soi(units[filers].assign(weight=filing[filers]), year=year)
    filing[filers] = matched["weight"].to_numpy(dtype=float)
    due = must_file(units) & (units["agi"].to_numpy(dtype=float) >= 1)
    everybody = np.where(due, filing, np.maximum(filing, survey))
    return units.assign(weight=everybody, filing_weight=filing)


@lru_cache(maxsize=4)
def _calibrated(path: str | None, mtime_ns: int) -> pd.DataFrame:
    from fiscal_model.data.cps_asec import load_tax_microdata
    from fiscal_model.microsim.top_tail import augment_top_tail

    raw, source = load_tax_microdata(path)
    if source.is_synthetic:
        return raw.assign(filing_weight=raw["weight"])
    augmented, _ = augment_top_tail(raw, year=DEFAULT_CALIBRATION_YEAR, by_status=True)
    return match_to_returns(augmented)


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
    "load_default_population",
    "load_filed_returns",
    "match_to_returns",
    "survey_weight_that_files",
    "without_dependents",
]
