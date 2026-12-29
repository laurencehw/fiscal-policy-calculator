"""Who files a return: the law's limits for 2023, and how the household file is matched to the IRS.

The limits are in tables 1 to 3 of IRS Publication 501 for 2023, and the reasons for the match
in ``planning/lanes/REVIEW_household_file.md``, and in ``REVIEW_children_on_returns.md`` and
``REVIEW_workers_without_children.md`` beside it. ``REVIEW_income_mix.md`` has the count of the
families that file nothing.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model import cbo_population
from fiscal_model.credits_current_law import CHILD_BANDS
from fiscal_model.data.cps_asec import load_tax_microdata
from fiscal_model.microsim.filing_threshold import (
    RETURNS_EXCEPT_DEPENDENTS_2023,
    likely_files,
    must_file,
)
from fiscal_model.microsim.population import (
    load_default_population,
    load_filed_returns,
    returns_of_dependents,
    survey_weight_that_files,
    without_dependents,
)
from fiscal_model.microsim.soi_calibration import filing_status_cells, returns_by_cell

ROOT = Path(__file__).resolve().parents[1]

#: A single person of 45 without income, whom each case changes.
NOBODY = {
    "agi": 0.0,
    "wages": 0.0,
    "self_employment": 0.0,
    "married": 0,
    "head_of_household": 0,
    "claimed": 0,
    "age_head": 45,
    "age_spouse": 0,
}


def _returns(*cases: dict) -> pd.DataFrame:
    return pd.DataFrame([NOBODY | case for case in cases])


@pytest.mark.parametrize(
    ("who", "limit"),
    [
        ({}, 13_850),
        ({"age_head": 65}, 15_700),
        ({"head_of_household": 1}, 20_800),
        ({"head_of_household": 1, "age_head": 70}, 22_650),
        ({"married": 1, "age_spouse": 45}, 27_700),
        ({"married": 1, "age_spouse": 65}, 29_200),
        ({"married": 1, "age_head": 66, "age_spouse": 65}, 30_700),
    ],
)
def test_a_return_is_due_from_the_laws_limit_on(who, limit):
    returns = _returns({**who, "agi": limit - 1}, {**who, "agi": limit})
    assert must_file(returns).tolist() == [False, True]
    assert likely_files(returns).tolist() == [False, True]


def test_a_dependent_owes_a_return_much_earlier():
    """Above $1,250 of interest, or above $400 beside their earnings."""
    returns = _returns(
        {"claimed": 1, "agi": 1_249},
        {"claimed": 1, "agi": 1_250},
        {"claimed": 1, "wages": 5_000, "agi": 5_399},
        {"claimed": 1, "wages": 5_000, "agi": 5_400},
        {"claimed": 1, "wages": 13_849, "agi": 13_849},
        {"claimed": 1, "wages": 13_850, "agi": 13_850},
    )
    assert must_file(returns).tolist() == [False, True] * 3


def test_wages_bring_a_return_that_the_law_does_not_ask_for():
    """To get back what was withheld, or a credit."""
    returns = _returns({"wages": 900, "agi": 900}, {"agi": 900})
    assert must_file(returns).tolist() == [False, False]
    assert likely_files(returns).tolist() == [True, False]


def test_work_for_oneself_brings_a_return_from_400_dollars_on():
    returns = _returns({"self_employment": 399, "agi": 399}, {"self_employment": 400, "agi": 400})
    assert must_file(returns).tolist() == [False, True]


# ------------------------------------------------------------ the file


def _by_class(returns: pd.DataFrame, status: str) -> np.ndarray:
    """How many of ``returns`` there are in each of the IRS's classes. The first has no income."""
    floors, _ = returns_by_cell(2023)
    here = returns[filing_status_cells(returns) == status]
    income_class = np.searchsorted(floors, here["agi"].to_numpy(float), side="right") - 1
    return np.bincount(income_class, here["weight"], minlength=len(floors))


def test_dependents_have_as_many_returns_as_at_the_irs():
    """Those who owe one file it. Of the others with wages the same part files, and nobody else."""
    units, _ = load_tax_microdata()
    dependents = returns_of_dependents(units)
    survey = units["weight"].to_numpy(float)
    filing = survey_weight_that_files(units)
    all_returns = sum(sum(returns) for returns in returns_by_cell(2023)[1].values())
    wanted = all_returns - RETURNS_EXCEPT_DEPENDENTS_2023
    assert wanted == 7_525_665
    assert filing[dependents].sum() == pytest.approx(wanted, rel=1e-6)

    income = units["agi"].to_numpy(float) >= 1
    due = dependents & income & must_file(units)
    may = dependents & income & likely_files(units) & ~due
    assert np.allclose(filing[due], survey[due])
    share = filing[may] / survey[may]
    assert share.max() - share.min() < 1e-9
    text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert f"with wages who owe no return, {share.mean():.0%} file one" in text
    assert f"That makes {wanted / 1e6:.1f} million returns of dependents" in text
    assert filing[dependents & ~due & ~may].sum() == 0
    # The match keeps their number.
    filed = load_filed_returns()
    after = filed.loc[returns_of_dependents(filed), "weight"].sum()
    assert after == pytest.approx(wanted, rel=1e-3)


def test_the_law_and_wages_leave_out_returns_only_below_25_000():
    """That is where people file who don't have to, so the match has to add some of them."""
    units, _ = load_tax_microdata()
    files = units[likely_files(units) & (units["agi"] >= 1)]
    assert files["weight"].sum() / 1e6 == pytest.approx(150.1, abs=0.1)
    floors, published = returns_by_cell(2023)
    low = np.asarray(floors) < 25_000
    low[0] = False
    mine = sum(_by_class(files, status) for status in published)
    irs = sum(np.asarray(returns, dtype=float) for returns in published.values())
    assert mine[low].sum() < 0.75 * irs[low].sum()
    high = np.asarray(floors) >= 25_000
    assert mine[high].sum() == pytest.approx(irs[high].sum(), rel=0.05)


def test_more_people_file_where_the_irs_has_more_returns():
    """The same part of everybody else with income there, and at most all of them."""
    units, _ = load_tax_microdata()
    filing = survey_weight_that_files(units)
    survey = units["weight"].to_numpy(float)
    rule = likely_files(units) & (units["agi"].to_numpy(float) >= 1)
    dependents = returns_of_dependents(units)
    assert (filing <= survey + 1e-6).all()
    assert np.allclose(filing[rule & ~dependents], survey[rule & ~dependents])
    # Nobody without income files, and some of the others do.
    assert filing[units["agi"].to_numpy(float) < 1].sum() == 0
    assert 3e6 < filing[~rule].sum() < 12e6
    assert filing[~rule & dependents].sum() == 0


def test_the_filed_returns_match_the_irs_and_nobody_is_lost():
    everybody = load_default_population()
    filed = load_filed_returns()
    # The IRS's 160.6 million returns less the 2.2 million that report no income.
    assert filed["weight"].sum() / 1e6 == pytest.approx(158.4, abs=0.1)
    # The file has no head of household from $1 million up, and the IRS has 19,000 in five classes.
    for status, returns in returns_by_cell(2023)[1].items():
        wanted = np.asarray(returns, dtype=float)[1:]
        assert _by_class(filed, status)[1:] == pytest.approx(wanted, rel=1e-3, abs=9_200)
    # Whatever the match does to the filers, the families that file nothing stay in.
    assert (everybody["weight"] >= everybody["filing_weight"] - 1e-6).all()
    families = without_dependents(everybody)
    nothing = (families["weight"] - families["filing_weight"]).sum()
    assert nothing / 1e6 == pytest.approx(22.9, abs=0.1)
    text = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert f"- **Families that file nothing** stay in, {nothing / 1e6:.1f} million of them" in text
    assert families["weight"].sum() / 1e6 == pytest.approx(173.8, abs=0.1)
    # Those with children stay as far as CBO's number of children goes.
    counted = cbo_population.children(2023)
    children = float(everybody[CHILD_BANDS].sum(axis=1) @ everybody["weight"])
    assert children == pytest.approx(
        counted.under_6 + counted.age_6_to_16 + counted.age_17, rel=1e-6
    )


def test_there_are_as_many_families_without_children_as_in_the_survey():
    """Counted once for those with somebody of 65 or more and once for the others.

    The returns stand for more older people than the survey has among its filers, because they
    have the pensions. So fewer of the families that file nothing are old.
    """

    def without_children(families: pd.DataFrame) -> list[float]:
        childless = without_dependents(families).loc[
            lambda rows: rows[CHILD_BANDS].sum(axis=1) == 0
        ]
        older = childless[["age_head", "age_spouse"]].max(axis=1) >= 65
        return [float(childless.loc[rows, "weight"].sum()) / 1e6 for rows in (older, ~older)]

    survey, _ = load_tax_microdata()
    everybody = load_default_population()
    assert without_children(survey) == pytest.approx([41.0, 92.3], abs=0.1)
    # The records made up for the highest incomes have a filer of 55, whatever the survey had.
    assert without_children(everybody) == pytest.approx(without_children(survey), rel=0.005)
    files_nothing = everybody.assign(weight=everybody["weight"] - everybody["filing_weight"])
    assert without_children(files_nothing) == pytest.approx([8.5, 13.7], abs=0.1)
