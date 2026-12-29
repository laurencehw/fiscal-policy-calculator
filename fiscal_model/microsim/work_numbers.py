"""Who has a Social Security number that is valid for work.

Two credits ask for one. The earned income credit asks the filer, the spouse and every child who
counts (26 U.S.C. 32(m)). The child credit asks the child since 2018 and, since 2025, the taxpayer
or one of the two on a joint return (26 U.S.C. 24(h)(7)). The Census Bureau's survey does not ask
about it, so this module works it out in three steps.

1. :func:`may_lack_number` marks the people whose answers show no sign that they live in the
   country legally. The signs are those of George Borjas, "The Labor Supply of Undocumented
   Immigrants" (https://www.nber.org/papers/w22102.pdf), who sorted the people of this same survey.
2. :data:`SHARE_WITHOUT_NUMBER` of them are taken to have no number. :func:`in_two_copies` lets a
   return with such a person stand in the file twice, once without numbers and once with them.
3. Those without a number file :data:`RETURNS_WITHOUT_NUMBER` returns, as many as the IRS counts
   (:mod:`fiscal_model.microsim.population`).

The household calculator then follows the rules of each law (:mod:`fiscal_model.microsim.engine`).
The marks serve for totals only. They cannot tell whether one person in the survey has a number.
Plan and checks: ``planning/lanes/REVIEW_who_can_claim.md``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

#: The dependents who can be qualifying children for one of the two credits, by age.
CHILD_BANDS = (
    "dependents_under_6",
    "dependents_6_to_16",
    "dependents_age_17",
    "dependents_age_18",
    "dependents_19_and_over",
)

#: The household file's columns: does the filer show no sign of legal residence, and how many
#: children of each band show none.
FILER_MAY_LACK = "filer_may_lack_number"
CHILD_MAY_LACK = {band: f"{band}_may_lack_number" for band in CHILD_BANDS}
SURVEY_COLUMNS = (FILER_MAY_LACK, *CHILD_MAY_LACK.values())

#: The same after :func:`in_two_copies`: who is taken to have no number.
FILER_WITHOUT = "filer_without_number"
CHILD_WITHOUT = {band: f"{band}_without_number" for band in CHILD_BANDS}
COLUMNS = (FILER_WITHOUT, *CHILD_WITHOUT.values())

#: Pew Research Center counts 14.0 million people without legal status in 2023. About 6.0 million
#: had some protection from deportation, 1.0 million of them because they were released at the
#: border. The other 5.0 million applied for asylum, were paroled, or are in a program such as
#: DACA. They are taken to have a work permit and the number that comes with it. No document
#: gives this share, so it is an assumption.
#: https://www.pewresearch.org/race-and-ethnicity/2025/08/21/u-s-unauthorized-immigrant-population-reached-a-record-14-million-in-2023/
SHARE_WITHOUT_NUMBER = round((14.0 - 6.0 + 1.0) / 14.0, 2)

#: The IRS gives people without a Social Security number one of its own, the ITIN. It counts
#: 3,791,421 returns for 2022 with an ITIN on them. Of the 3.3 million counted for 2023 by
#: September 2024, 2.4 million had it for the first filer.
#: https://taxpayeradvocate.irs.gov/wp-content/uploads/2024/12/ARC24_RR_Research_3.pdf
RETURNS_WITHOUT_NUMBER = 3_791_421 * 2.4 / 3.3

#: Tax years from which the child credit asks for the child's number and for a parent's
#: (P.L. 115-97, sec. 11022, and P.L. 119-21, sec. 70104).
CHILD_NEEDS_NUMBER_FROM, PARENT_NEEDS_NUMBER_FROM = 2018, 2025
#: The household calculator's names for the two rules.
RULES = ("ctc_child_needs_number", "ctc_parent_needs_number")

# The survey's codes. PRCITSHP 5 is a person born abroad who is not a citizen, PEINUSYR 1 to 6 an
# arrival before 1980, and PENATVTY 327 Cuba. Classes of work 2 to 4 are the federal, state and
# local governments.
_NOT_A_CITIZEN, _CUBA, _YES = 5, 327, 1
_BEFORE_1980 = (1, 6)
_GOVERNMENT = (2, 3, 4)
#: Occupations that need a license: the four that Borjas names as examples. Physicians and
#: surgeons, registered nurses (with those in advanced practice), air traffic controllers, lawyers.
_LICENSED = (3090, 3100, 3255, 3256, 3257, 3258, 9040, 2100)

#: What :func:`may_lack_number` reads from the survey's person and household files.
PERSON_COLUMNS = (
    "prcitshp", "peinusyr", "penatvty", "peafever", "a_clswkr", "ljcw", "peioocc",
    "ss_yn", "ssi_yn", "mcare", "mcaid", "mil", "champva", "vacare",
)
HOUSEHOLD_COLUMNS = ("hpublic", "hlorent")


def may_lack_number(persons: pd.DataFrame) -> pd.Series:
    """Which of the survey's people are not citizens and show no sign of legal residence.

    The signs are an arrival before 1980; Social Security, SSI, Medicare, Medicaid (the survey's
    answer has similar programs in it) or military insurance; service in the armed forces; work
    for a government; public housing or a rent subsidy; birth in Cuba; an occupation that needs a
    license; and a spouse who is a citizen or shows a sign.
    """
    p = persons
    resident = (
        (p["prcitshp"] != _NOT_A_CITIZEN)
        | p["peinusyr"].between(*_BEFORE_1980)
        | (p[["ss_yn", "ssi_yn", "mcare", "mcaid", "mil", "champva", "vacare"]] == _YES).any(axis=1)
        | (p["peafever"] == _YES)
        | p["a_clswkr"].isin(_GOVERNMENT)
        | p["ljcw"].isin(_GOVERNMENT)
        | (p["hpublic"] == _YES)
        | (p["hlorent"] == _YES)
        | (p["penatvty"] == _CUBA)
        | p["peioocc"].isin(_LICENSED)
    )
    residents = pd.MultiIndex.from_frame(p.loc[resident, ["h_seq", "a_lineno"]])
    spouse = pd.MultiIndex.from_frame(p[["h_seq", "a_spouse"]])
    with_resident = (p["a_spouse"] > 0) & spouse.isin(residents)
    return ~(resident | with_resident)


def in_two_copies(units: pd.DataFrame) -> pd.DataFrame:
    """``units`` with each return that somebody without a number may be on split into two rows.

    One has :data:`SHARE_WITHOUT_NUMBER` of the weight and none of those people has a number. In
    the other they all have one. The rows of a family stay together. A file without the survey's
    columns comes back as it is.
    """
    if FILER_MAY_LACK not in units.columns:
        return units
    # The top incomes that were added from the IRS's classes come without an answer.
    may = np.nan_to_num(units[list(SURVEY_COLUMNS)].to_numpy(dtype=float))
    some = may.any(axis=1)
    rows = np.repeat(np.arange(len(units)), np.where(some, 2, 1))
    second = np.concatenate([[False], rows[1:] == rows[:-1]]) if len(rows) else some
    without = some[rows] & ~second
    share = np.where(without, SHARE_WITHOUT_NUMBER, 1.0 - SHARE_WITHOUT_NUMBER)
    copies = units.iloc[rows].reset_index(drop=True)
    return copies.assign(
        weight=copies["weight"].to_numpy(dtype=float) * np.where(some[rows], share, 1.0),
        **{name: may[rows, i] * without for i, name in enumerate(COLUMNS)},
    )


def without_number(returns: pd.DataFrame) -> np.ndarray:
    """Which rows are returns whose filer has no number. None is where the file does not know."""
    if FILER_WITHOUT not in returns.columns:
        return np.zeros(len(returns), dtype=bool)
    return np.asarray(returns[FILER_WITHOUT].to_numpy(dtype=float) > 0)


def number_rules(year: int) -> dict[str, bool]:
    """Whose number the child credit of tax year ``year`` asks for, as calculator settings."""
    first_years = (CHILD_NEEDS_NUMBER_FROM, PARENT_NEEDS_NUMBER_FROM)
    return {rule: year >= first for rule, first in zip(RULES, first_years, strict=True)}


def children_who_count(
    returns: pd.DataFrame, band: str, *, child_needs_number: bool, parent_needs_number: bool
) -> np.ndarray:
    """The children of ``band`` who bring a child credit under a law's rules on numbers."""
    children = (
        children_with_number(returns, band)
        if child_needs_number
        else returns[band].to_numpy(dtype=float)
    )
    return np.where(without_number(returns), 0.0, children) if parent_needs_number else children


def children_with_number(returns: pd.DataFrame, band: str) -> np.ndarray:
    """The children of ``band`` on each return, without those who have no number."""
    children = returns[band].to_numpy(dtype=float)
    column = CHILD_WITHOUT[band]
    if column not in returns.columns:
        return np.asarray(children)
    return np.asarray(children - returns[column].to_numpy(dtype=float))


__all__ = [
    "CHILD_BANDS",
    "CHILD_MAY_LACK",
    "CHILD_NEEDS_NUMBER_FROM",
    "CHILD_WITHOUT",
    "COLUMNS",
    "FILER_MAY_LACK",
    "FILER_WITHOUT",
    "HOUSEHOLD_COLUMNS",
    "PARENT_NEEDS_NUMBER_FROM",
    "PERSON_COLUMNS",
    "RETURNS_WITHOUT_NUMBER",
    "RULES",
    "SHARE_WITHOUT_NUMBER",
    "SURVEY_COLUMNS",
    "children_who_count",
    "children_with_number",
    "in_two_copies",
    "may_lack_number",
    "number_rules",
    "without_number",
]
