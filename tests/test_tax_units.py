"""The household file's tax returns: CBO's counts of people, and households sorted by hand.

CBO publishes the programs that sort the people of the Census Bureau's March survey into tax
returns, and how many people of each kind they find
(https://github.com/US-CBO/CPS-tax-filing-units, commit 94266abe, public domain). The reasons
for this file are in ``planning/lanes/REVIEW_household_file.md``.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import pytest

from fiscal_model.data.cps_asec import load_tax_microdata
from fiscal_model.microsim import tax_units, work_numbers
from fiscal_model.microsim.data_builder import AGE_BANDS, construct_tax_units

KINDS = ("head", "spouse", "qualifying child", "qualifying relative")
#: People in the survey of March 2024 after each of CBO's stages, and how many millions they
#: stand for (``Kinships_in_Tax_Units_CPS_CY_2023.csv``, added up over the kinships).
CBO_COUNTS = [
    ((71_967, 28_910, 40_407, 2_981), (173.220, 64.791, 86.848, 7.525)),
    ((71_499, 28_697, 40_543, 3_526), (172.207, 64.318, 87.133, 8.724)),
    ((71_499, 28_697, 40_543, 3_526), (172.207, 64.317, 87.136, 8.724)),
    ((71_499, 28_697, 40_543, 3_526), (172.207, 64.317, 87.136, 8.724)),
]
#: A folder with the three files of the survey, which are not in the repository.
SURVEY = os.environ.get("CPS_ASEC_2024_DIR", "")


def test_the_bundled_file_has_cbos_people():
    """Every return's filer, spouse, children and other dependents are those CBO finds."""
    returns, _ = load_tax_microdata()
    families = returns[returns["claimed"] == 0]
    children = families[list(AGE_BANDS)].to_numpy().sum()
    heads, spouses, cbo_children, relatives = CBO_COUNTS[-1][0]
    assert len(families) == heads
    assert families["married"].sum() == spouses
    assert children == cbo_children
    assert families["dependent_count"].sum() - children == relatives
    # A return has the weight of its first filer.
    assert families["weight"].sum() / 1e6 == pytest.approx(CBO_COUNTS[-1][1][0], abs=0.001)


def test_a_spouses_wages_are_part_of_the_couples():
    """Social Security's maximum is each person's, so the file has the spouse's part."""
    returns, _ = load_tax_microdata()
    couples = returns["married"] == 1
    assert (returns["wages_spouse"] <= returns["wages"]).all()
    assert (returns.loc[~couples, "wages_spouse"] == 0).all()
    assert (returns.loc[couples, "wages_spouse"] > 0).mean() > 0.5


@pytest.mark.skipif(not SURVEY, reason="CPS_ASEC_2024_DIR names no folder with the survey")
def test_every_stage_finds_cbos_people():
    persons = tax_units.add_incomes(tax_units.read_persons(SURVEY, 2024))
    for stage, (people, millions) in enumerate(CBO_COUNTS):
        sorted_people = tax_units.assign(persons, 2023, passes=stage)
        by_kind = sorted_people.groupby("status")["marsupwt"]
        assert by_kind.size().tolist() == list(people), stage
        # The weights have two implied decimals.
        assert (by_kind.sum() / 1e8).tolist() == pytest.approx(list(millions), abs=0.002), stage


# ------------------------------------------------------------ households sorted by hand

# Places in the household: the householder, the spouse, a child under 18, a grown child, another
# relative, a householder without relatives, and somebody who is related to nobody.
HOUSEHOLDER, SPOUSE, CHILD, GROWN_CHILD, RELATIVE = 1, 2, 4, 9, 42
ALONE, UNRELATED = 49, 50
LODGER = 55


def _person(place: int, age: int, **more) -> dict:
    return {"hhdfmx": place, "a_age": age, "a_maritl": 7, "pepar1": -1, "pepar2": -1} | more


def write_survey(folder: Path, *people: dict) -> None:
    """The survey's three files for one household, whose people are listed in order."""
    persons = []
    for line, person in enumerate(people, start=1):
        apart = person["hhdfmx"] == UNRELATED
        persons.append(
            dict.fromkeys(tax_units._PERSON_COLUMNS, 0)
            | {"ph_seq": 1, "p_seq": line, "a_lineno": line, "marsupwt": 150_000}
            | {"phf_seq": line if apart else 1}
            | person
        )
    families = [
        {"fh_seq": 1, "ffpos": p["phf_seq"], "ftype": 1, "fheadidx": p["p_seq"]}
        for p in persons
        if p["hhdfmx"] in (HOUSEHOLDER, ALONE, UNRELATED)
    ]
    household = [
        dict.fromkeys(work_numbers.HOUSEHOLD_COLUMNS, 0)
        | {"h_seq": 1, "hsup_wgt": 150_000, "gestfips": 6, "h_numper": len(people)}
    ]
    for name, rows in (("pppub24", persons), ("ffpub24", families), ("hhpub24", household)):
        pd.DataFrame(rows).to_csv(folder / f"{name}.csv", index=False)


def _returns(folder: Path, *people: dict) -> pd.DataFrame:
    write_survey(folder, *people)
    return construct_tax_units(tax_units.read_persons(folder, 2024))


def test_a_couple_with_a_child_and_a_student(tmp_path):
    """The student's wages are on a return of their own, and their person on the family's."""
    returns = _returns(
        tmp_path,
        _person(HOUSEHOLDER, 45, a_maritl=1, a_spouse=2, ws_val=80_000, trdint_val=500),
        _person(SPOUSE, 44, a_maritl=1, a_spouse=1, ws_val=40_000),
        _person(CHILD, 12, pepar1=1, pepar2=2),
        _person(GROWN_CHILD, 20, pepar1=1, pepar2=2, ws_val=3_000, prnlfsch=1, a_ftpt=1),
    )
    family, own = returns[returns["claimed"] == 0], returns[returns["claimed"] == 1]
    assert len(family) == len(own) == 1
    family, own = family.iloc[0], own.iloc[0]
    assert (family["married"], family["head_of_household"]) == (1, 0)
    assert (family["wages"], family["wages_spouse"], family["agi"]) == (120_000, 40_000, 120_500)
    assert (family["children"], family["dependents_19_and_over"]) == (1, 1)
    assert (family["member_count"], family["dependent_count"]) == (4, 2)
    assert (family["age_head"], family["age_spouse"]) == (45, 44)
    assert family["weight"] == 1_500.0
    assert (own["wages"], own["member_count"], own["student_head"]) == (3_000, 0, 1)


def test_children_are_counted_by_age(tmp_path):
    """At 22 a student is still a child for the earned income credit, and nobody else is."""
    ages = (5, 6, 16, 17, 18, 20, 22)
    studies = {20: {"prnlfsch": 1, "a_ftpt": 1}}
    returns = _returns(
        tmp_path,
        _person(HOUSEHOLDER, 47, ws_val=90_000),
        *(
            _person(CHILD if age < 18 else GROWN_CHILD, age, pepar1=1, **studies.get(age, {}))
            for age in ages
        ),
    )
    family = returns.iloc[0]
    assert family[list(AGE_BANDS)].tolist() == [1, 2, 1, 1, 1]
    # The child of 22 has no income, so they are another dependent.
    assert family["dependent_count"] == len(ages)
    assert family["children"] == 3


def test_a_parent_alone_is_a_head_of_household(tmp_path):
    returns = _returns(
        tmp_path, _person(HOUSEHOLDER, 30, ws_val=35_000), _person(CHILD, 4, pepar1=1)
    )
    assert len(returns) == 1
    assert returns.iloc[0]["head_of_household"] == 1
    assert returns.iloc[0]["dependents_under_6"] == returns.iloc[0]["children"] == 1


@pytest.mark.parametrize(("others_wages", "head"), [(20_000, 1), (60_000, 0)])
def test_a_household_has_one_head(tmp_path, others_wages, head):
    """The law asks who pays for more than half of the home. Here that is who has the most income."""
    returns = _returns(
        tmp_path,
        _person(HOUSEHOLDER, 30, ws_val=35_000),
        _person(CHILD, 4, pepar1=1),
        _person(RELATIVE, 34, perrp=51, ws_val=others_wages),
    )
    parent = returns[returns["dependent_count"] > 0].iloc[0]
    assert (parent["wages"], parent["children"], parent["head_of_household"]) == (35_000, 1, head)
    assert returns["head_of_household"].sum() == head


def test_people_who_share_a_flat_file_for_themselves(tmp_path):
    returns = _returns(
        tmp_path,
        _person(ALONE, 40, ws_val=80_000),
        _person(UNRELATED, 28, perrp=LODGER, ws_val=50_000),
    )
    assert returns["wages"].tolist() == [80_000, 50_000]
    assert not returns[["married", "head_of_household", "dependent_count", "claimed"]].any().any()


@pytest.mark.parametrize(("pension", "files"), [(3_000, False), (30_000, True)])
def test_a_mother_at_her_childs_place_is_a_dependent_if_she_has_little(tmp_path, pension, files):
    """Another relative may have $4,700 of income in 2023. Untaxed benefits don't count."""
    returns = _returns(
        tmp_path,
        _person(HOUSEHOLDER, 50, ws_val=60_000, pepar1=2),
        _person(RELATIVE, 76, perrp=51, pen_val1=pension, pen_sc1=1, ss_val=14_000),
    )
    worker = returns[returns["wages"] > 0].iloc[0]
    assert worker["dependent_count"] == worker["head_of_household"] == (0 if files else 1)
    # She is no child, so she brings neither of the two credits.
    assert worker[list(AGE_BANDS)].sum() == 0
    mother = returns[returns["retirement_income"] > 0].iloc[0]
    assert mother["claimed"] == (0 if files else 1)
    assert mother["social_security"] == 14_000


def test_a_grown_child_with_a_job_files_alone(tmp_path):
    returns = _returns(
        tmp_path,
        _person(HOUSEHOLDER, 60, ws_val=60_000),
        _person(GROWN_CHILD, 25, pepar1=1, ws_val=30_000),
    )
    assert returns["dependent_count"].tolist() == [0, 0]
    assert returns["claimed"].tolist() == [0, 0]


def test_the_taxed_part_of_social_security():
    """Section 86, by hand: nothing, half of the excess, and at most 85%."""
    income, benefits = pd.Series([10_000.0, 25_000.0, 100_000.0]), pd.Series([20_000.0] * 3)
    taxed = tax_units.taxable_benefits(income, benefits, 25_000.0, 34_000.0)
    # At $25,000 the combined income is $35,000: half of $9,000 and 85% of $1,000.
    assert taxed.tolist() == pytest.approx([0.0, 4_500.0 + 850.0, 17_000.0])
