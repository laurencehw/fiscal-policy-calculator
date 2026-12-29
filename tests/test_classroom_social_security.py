"""The Social Security exercise quotes the ledger that the Social Security page runs.

Every plan the exercise links is worked out again here, and the figures its hints
and insights type are checked against the result, so that a new Trustees Report
or a new OCACT table cannot leave the exercise quoting old numbers.
"""

from __future__ import annotations

import re

import pytest

from classroom.engine import AssignmentLoader
from fiscal_model.social_security.trust_fund import project, provisions_by_id

ASSIGNMENT = AssignmentLoader().load("saving_social_security")
EXERCISES = {exercise.id: exercise for exercise in ASSIGNMENT.exercises}
OPTIONS_LINK = re.compile(r"/social-security\?options=([A-Za-z0-9.,]+?)(?=[.,]?(?:\s|$))")


def _said(exercise_id: str) -> str:
    exercise = EXERCISES[exercise_id]
    parts = [exercise.prompt, exercise.expected_insight, *(hint.text for hint in exercise.hints)]
    return " ".join(" ".join(part.split()) for part in parts)


def _share(ids: list[str]) -> int:
    return round(project(ids).share_of_shortfall_closed * 100)


def test_every_linked_plan_names_real_options():
    known = provisions_by_id()
    links = [OPTIONS_LINK.findall(_said(e.id)) for e in ASSIGNMENT.exercises]
    found = [ids for group in links for ids in group]
    assert len(found) >= 6
    for ids in found:
        for option in ids.split(","):
            assert option in known, option


def test_taxing_all_wages_quotes_the_ledger():
    plan = project(["E2.1"])
    said = _said("ss_ug_ex1")
    assert plan.depletion_year == 2058
    assert round(plan.actuarial_balance, 2) == -1.87
    assert round(plan.change_in_actuarial_balance, 2) == 2.55
    assert _share(["E2.1"]) == 58
    assert "from -4.42% to -1.87%" in said and "about 58%" in said
    spec = EXERCISES["ss_ug_ex1"].validation
    assert spec.min_acceptable <= plan.share_of_shortfall_closed * 100 <= spec.max_acceptable
    # Costs exceed income in every year of the projection.
    assert all(i < c for i, c in zip(plan.income_rate, plan.cost_rate))
    assert project([]).depletion_year == 2034


def test_the_plan_of_cuts_quotes_the_ledger():
    cuts = ["A3", "B1.2", "C1.4"]
    plan = project(cuts)
    said = _said("ss_ug_ex2")
    assert plan.depletion_year == 2035
    assert _share(cuts) == 85
    assert "about 85%" in said and "run out in 2035" in said
    spec = EXERCISES["ss_ug_ex2"].validation
    assert spec.min_acceptable <= plan.share_of_shortfall_closed * 100 <= spec.max_acceptable


def test_two_balanced_plans_run_out_decades_apart():
    taxes_first = project(["A3", "C1.4", "E2.1"])
    phased_in = project(["A3", "B1.2", "C1.4", "E3.1"])
    said = _said("ss_grad_ex1")
    assert taxes_first.depletion_year is None
    assert phased_in.depletion_year == 2040
    assert _share(["A3", "C1.4", "E2.1"]) == 105
    assert _share(["A3", "B1.2", "C1.4", "E3.1"]) == 104
    assert "about 105%" in said and "about 104%" in said and "run out in 2040" in said


def test_benefit_credit_quotes_the_ledger():
    without, with_credit = project(["E2.1"]), project(["E2.2"])
    said = _said("ss_grad_ex2")
    assert (without.depletion_year, with_credit.depletion_year) == (2058, 2055)
    assert _share(["E2.2"]) == 45
    gap = (without.share_of_shortfall_closed - with_credit.share_of_shortfall_closed) * 100
    assert round(gap) == 13
    assert "about 45%" in said and "about 13 percentage points" in said
    spec = EXERCISES["ss_grad_ex2"].validation
    assert spec.min_acceptable <= gap <= spec.max_acceptable


def test_each_authors_plan_quotes_the_ledger():
    trims, both = project(["B1.4", "H9"]), project(["B1.4", "E2.1", "H9"])
    said = _said("ss_grad_ex3")
    assert trims.depletion_year == 2034 and _share(["B1.4", "H9"]) == 31
    assert both.depletion_year == 2070 and _share(["B1.4", "E2.1", "H9"]) == 89
    assert "about 31%" in said and "run out in 2034" in said
    assert "about 89%" in said and "until 2070" in said
    spec = EXERCISES["ss_grad_ex3"].validation
    assert spec.min_acceptable <= trims.share_of_shortfall_closed * 100 <= spec.max_acceptable


@pytest.mark.parametrize("exercise_id", sorted(EXERCISES))
def test_the_exercise_attacks_no_one(exercise_id):
    # The exercise names the title of one reply as an example of a claim about
    # motives, and uses no such word of its own.
    said = _said(exercise_id).lower()
    if exercise_id == "ss_ug_ex3":
        said = said.replace("which calls riedl a hack", "")
    for word in ("hack", "stupid", "dishonest author", "liar"):
        assert word not in said, (exercise_id, word)
