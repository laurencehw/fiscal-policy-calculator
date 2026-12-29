"""Who has a Social Security number for work: the survey's marks, the returns, each law's rules.

The method, its sources and what was expected of it are in
``planning/lanes/REVIEW_who_can_claim.md``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from itertools import accumulate
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model import credits_current_law as credits
from fiscal_model import law_of_2017
from fiscal_model.credits import create_restore_2021_child_credit
from fiscal_model.credits_microdata import current_law_ctc_schedule, pre_tcja_ctc_schedule
from fiscal_model.data.cps_asec import load_tax_microdata
from fiscal_model.microsim import tax_units, work_numbers
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import (
    families_without_number,
    load_default_population,
    without_dependents,
)
from fiscal_model.monthly_child_credit import create_american_family_act_credit
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

pytestmark = pytest.mark.usefixtures("february_2026")

NO_CITIZEN, BORN_HERE = 5, 1
#: A folder with the three files of the survey, which are not in the repository.
SURVEY = os.environ.get("CPS_ASEC_2024_DIR", "")
ROOT = Path(__file__).resolve().parents[1]
METHODS = " ".join(
    (ROOT / "docs" / "METHODOLOGY.md")
    .read_text(encoding="utf-8")
    .replace("\\$", "$")
    .split()
)


# ---------------------------------------------------------------- the survey's answers


def _people(*answers: dict) -> pd.DataFrame:
    """People of one household who answered nothing but what is given."""
    columns = (*work_numbers.PERSON_COLUMNS, *work_numbers.HOUSEHOLD_COLUMNS)
    blank = dict.fromkeys(columns, 0) | {"h_seq": 1, "a_spouse": 0, "prcitshp": NO_CITIZEN}
    return pd.DataFrame(
        [blank | {"a_lineno": line} | person for line, person in enumerate(answers, start=1)]
    )


def test_a_newcomer_without_any_sign_of_residence_may_lack_a_number():
    assert work_numbers.may_lack_number(_people({})).tolist() == [True]


@pytest.mark.parametrize(
    "sign",
    [
        {"prcitshp": BORN_HERE},
        {"prcitshp": 4},  # naturalized
        {"peinusyr": 6},  # came in 1975 to 1979
        {"penatvty": 327},  # born in Cuba
        {"ss_yn": 1},
        {"ssi_yn": 1},
        {"mcare": 1},
        {"mcaid": 1},
        {"mil": 1},
        {"champva": 1},
        {"vacare": 1},
        {"peafever": 1},  # served
        {"a_clswkr": 3},  # works for a state
        {"ljcw": 2},  # worked for the federal government last year
        {"hpublic": 1},
        {"hlorent": 1},
        {"peioocc": 3255},  # registered nurse
    ],
    ids=lambda sign: next(iter(sign)),
)
def test_each_sign_of_residence_counts(sign):
    assert work_numbers.may_lack_number(_people(sign)).tolist() == [False]


def test_an_answer_that_means_something_else_is_no_sign():
    people = _people({"peinusyr": 7}, {"ss_yn": 2}, {"a_clswkr": 1}, {"hpublic": 2}, {"peioocc": 5700})
    assert work_numbers.may_lack_number(people).all()


def test_a_spouse_who_is_a_citizen_is_a_sign_and_a_parent_who_is_one_is_not():
    couple_and_child = _people({"a_spouse": 2}, {"a_spouse": 1, "prcitshp": BORN_HERE}, {})
    assert work_numbers.may_lack_number(couple_and_child).tolist() == [False, False, True]


# ---------------------------------------------------------------- two copies of a return


def _units(**columns) -> pd.DataFrame:
    count = len(next(iter(columns.values())))
    blank = dict.fromkeys((*work_numbers.CHILD_BANDS, *work_numbers.SURVEY_COLUMNS), 0.0)
    return pd.DataFrame({name: [value] * count for name, value in blank.items()} | columns)


def test_a_return_with_somebody_who_may_lack_a_number_is_split():
    units = _units(
        weight=[100.0, 50.0, 10.0],
        filer_may_lack_number=[0.0, 1.0, np.nan],
        dependents_under_6=[1.0, 2.0, 1.0],
        dependents_under_6_may_lack_number=[0.0, 1.0, np.nan],
    )
    copies = work_numbers.in_two_copies(units)
    share = work_numbers.SHARE_WITHOUT_NUMBER
    assert share == 0.64
    assert copies["weight"].tolist() == pytest.approx([100.0, 50.0 * share, 50.0 * (1 - share), 10.0])
    assert work_numbers.without_number(copies).tolist() == [False, True, False, False]
    with_number = work_numbers.children_with_number(copies, "dependents_under_6")
    assert with_number.tolist() == [1.0, 1.0, 2.0, 1.0]


def test_a_file_without_the_surveys_answers_stays_as_it_is():
    units = pd.DataFrame({"weight": [1.0], "dependents_under_6": [2.0]})
    assert work_numbers.in_two_copies(units) is units
    assert work_numbers.without_number(units).tolist() == [False]
    assert work_numbers.children_with_number(units, "dependents_under_6").tolist() == [2.0]


# ---------------------------------------------------------------- the file


def test_whom_the_bundled_file_marks():
    returns, _ = load_tax_microdata()
    marked = returns[work_numbers.FILER_MAY_LACK] == 1
    assert marked.sum() == 3751
    assert returns.loc[marked, "weight"].sum() / 1e6 == pytest.approx(8.96, abs=0.01)
    children = {
        band: (returns[column] * returns["weight"]).sum() / 1e6
        for band, column in work_numbers.CHILD_MAY_LACK.items()
    }
    assert children["dependents_under_6"] == pytest.approx(0.17, abs=0.01)
    assert children["dependents_6_to_16"] == pytest.approx(1.06, abs=0.01)
    assert children["dependents_age_17"] == pytest.approx(0.14, abs=0.01)
    for band, column in work_numbers.CHILD_MAY_LACK.items():
        assert (returns[column] <= returns[band]).all()


def test_families_without_a_number_have_as_many_returns_as_the_irs_counts():
    """In every class but one. From $500,000 to $1 million 19 such records are left, and the match
    asks a class for a number only where 20 have what is counted."""
    units = load_default_population()
    rows = families_without_number(units)
    returns = units.loc[rows, "filing_weight"].sum()
    assert returns == pytest.approx(work_numbers.RETURNS_WITHOUT_NUMBER, rel=5e-4)
    assert returns / 1e6 == pytest.approx(2.76, abs=0.005)
    # Some file nothing and stay in the file.
    assert units.loc[rows, "weight"].sum() / 1e6 == pytest.approx(3.67, abs=0.01)


# ---------------------------------------------------------------- the law


def test_whose_number_each_years_credit_asks_for():
    def rules(year: int) -> tuple[bool, ...]:
        return tuple(work_numbers.number_rules(year).values())

    assert rules(2017) == (False, False)
    assert rules(2018) == rules(2024) == (True, False)
    assert rules(2025) == rules(2035) == (True, True)
    older, of_2017 = pre_tcja_ctc_schedule().params, current_law_ctc_schedule().params
    assert tuple(older[rule] for rule in work_numbers.RULES) == (False, False)
    assert tuple(of_2017[rule] for rule in work_numbers.RULES) == (True, False)
    today = credits.child_credit_today(2026)
    assert tuple(today[rule] for rule in work_numbers.RULES) == (True, True)


def _families(**columns) -> pd.DataFrame:
    """Couples who earn $60,000 and have two children of 10."""
    count = len(next(iter(columns.values())))
    blank = dict.fromkeys(
        (
            "interest_income", "dividend_income", "capital_gains", "investment_income",
            "social_security", "unemployment", *work_numbers.CHILD_BANDS, *work_numbers.COLUMNS,
        ),
        0.0,
    )
    couple = {
        "weight": 1.0, "married": 1, "age_head": 40, "children": 2, "dependent_count": 2,
        "dependents_6_to_16": 2.0, "wages": 60_000.0, "agi": 60_000.0,
    }
    return pd.DataFrame({name: [value] * count for name, value in (blank | couple).items()} | columns)


def test_the_child_credit_counts_the_children_whom_the_law_counts():
    """All have numbers, one child has none, and neither parent has one."""
    families = _families(
        dependents_6_to_16_without_number=[0.0, 1.0, 0.0], filer_without_number=[0.0, 0.0, 1.0]
    )

    def children(year: int) -> list[float]:
        return MicroTaxCalculator(year=year).ctc_qualifying_children(families)[1].tolist()

    assert children(2017) == [2.0, 2.0, 2.0]
    assert children(2021) == [2.0, 1.0, 2.0]
    assert children(2026) == [2.0, 1.0, 0.0]


def test_the_earned_income_credit_asks_everybody():
    families = _families(
        wages=[18_000.0] * 3,
        agi=[18_000.0] * 3,
        dependents_6_to_16_without_number=[0.0, 2.0, 0.0],
        filer_without_number=[0.0, 0.0, 1.0],
    )
    calculator = MicroTaxCalculator(year=2024)
    both, none_with_a_number, no_number = calculator.calculate(families)["eitc_value"]
    # Parents whose children have no number get the small credit of a worker without children.
    without_children = calculator.calculate(
        families.assign(dependents_6_to_16=0.0, children=0, dependent_count=0)
    )["eitc_value"].iloc[0]
    assert both > 5_000
    assert none_with_a_number == pytest.approx(without_children)
    assert 0 < without_children < 700
    assert no_number == 0.0


def test_a_child_who_does_not_count_brings_the_credit_for_other_dependents():
    families = _families(filer_without_number=[0.0, 1.0], wages=[150_000.0] * 2, agi=[150_000.0] * 2)
    law = credits.child_credit_today(2026)
    before = credits.calculator_for(2026).apply_reform(families, law)
    others = before["dependent_count"] - credits.children_who_count(before, law)
    assert others.tolist() == [0.0, 2.0]
    credit = credits.credits_today(before, law, 2026, others)
    assert credit.tolist() == pytest.approx([2 * law["ctc_amount"], 1_000.0])


# ---------------------------------------------------------------- what the two rules save


def _credits(families: pd.DataFrame, year: int, *, child: bool, parent: bool) -> float:
    """Today's credits for children and other dependents under these two rules, in $B."""
    rules = dict(zip(work_numbers.RULES, (child, parent), strict=True))
    law = credits.child_credit_today(year) | rules
    before = credits.calculator_for(year).apply_reform(families, law)
    others = before["dependent_count"] - credits.children_who_count(before, law)
    credit = credits.credits_today(before, law, year, others)
    return float((credit * before["weight"]).sum()) / 1e9


@pytest.mark.parametrize(
    ("year", "without", "childs", "parents"),
    [(2026, 129.5, 0.65, 1.97), (2030, 135.1, 0.70, 2.11), (2035, 143.0, 0.763, 2.296)],
)
def test_what_the_rules_take_off_todays_credits(year, without, childs, parents):
    families = credits.with_projected_children(credits.families_in(year), year)
    neither = _credits(families, year, child=False, parent=False)
    one = _credits(families, year, child=True, parent=False)
    both = _credits(families, year, child=True, parent=True)
    assert neither == pytest.approx(without, abs=0.06)
    assert neither - one == pytest.approx(childs, abs=0.006)
    assert one - both == pytest.approx(parents, abs=0.006)


def test_the_methods_document_has_the_ten_years():
    """The credits without the rules, and what each rule takes off them."""
    without, childs, parents = [], [], []
    for year in range(2026, 2036):
        families = credits.with_projected_children(credits.families_in(year), year)
        neither, one, both = (
            _credits(families, year, child=child, parent=parent)
            for child, parent in ((False, False), (True, False), (True, True))
        )
        without.append(neither)
        childs.append(neither - one)
        parents.append(one - both)
    assert f"would come to ${sum(without):,.1f}B over the tax years 2026 to 2035" in METHODS
    assert (
        f"The rule on the child takes off ${sum(childs):.1f}B and the one on the parents "
        f"${sum(parents):.1f}B."
    ) in METHODS
    to_2034 = list(accumulate(childs))[-2]
    assert f"The rule on the child alone comes to ${to_2034:.1f}B over the same tax years" in METHODS


_WITH_ANOTHER_SHARE = """
import sys
from fiscal_model.microsim import work_numbers
work_numbers.SHARE_WITHOUT_NUMBER = float(sys.argv[1])
from fiscal_model.credits import create_restore_2021_child_credit, create_restore_2021_childless_credit
for create in (create_restore_2021_childless_credit, create_restore_2021_child_credit):
    policy = create(start_year=2026)
    print(sum(policy.annual_effect(year) for year in range(2026, 2036)))
"""


def test_the_assumed_share_moves_the_credits_by_less_than_one_percent():
    """The two proposals that move most, each with 50%, today's 64% and 80%.

    A process of its own for each share, because the file and the scores are kept once worked out.
    """
    runs = [
        subprocess.Popen(
            [sys.executable, "-W", "ignore", "-c", _WITH_ANOTHER_SHARE, share],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            stdout=subprocess.PIPE,
            text=True,
        )
        for share in ("0.5", str(work_numbers.SHARE_WITHOUT_NUMBER), "0.8")
    ]
    low, today, high = (np.array(run.communicate()[0].split(), dtype=float) for run in runs)
    assert today.size == 2
    # A smaller share marks fewer people of the families that file, so more money is paid.
    assert (abs(low) > abs(today)).all() and (abs(today) > abs(high)).all()
    assert abs(low / today - 1).max() < 0.01
    assert abs(high / today - 1).max() < 0.01
    assert "With 50% or 80% in its place" in METHODS
    assert "move by less than 1%" in METHODS


def test_a_proposal_keeps_todays_rules_unless_it_says_otherwise():
    def rules(policy) -> list[tuple[bool, ...]]:
        laws = credits.schedules(policy, 2026)
        return [tuple(law[rule] for rule in work_numbers.RULES) for law in laws]

    restored = create_restore_2021_child_credit(start_year=2026)
    assert rules(restored) == [(True, True), (True, True)]
    restored.takes_any_number = True
    assert rules(restored) == [(True, True), (False, False)]


def test_the_page_on_the_2021_credit_says_what_either_number_would_cost():
    policy, use_real_data = api._build_preset_policy(
        resolve_preset("ctc-expansion-2021"), start_year=2026
    )
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=use_real_data)
    more = -scorer.score_policy(policy).total_10_year_cost
    policy.takes_any_number = True
    more += scorer.score_policy(policy).total_10_year_cost
    assert more == pytest.approx(45.6, abs=0.05)
    page = " ".join(PUBLIC_LIMITATIONS["ctc-expansion-2021"])
    assert f"If families without one could get it, it would cost ${more:.0f}B more." in page
    assert f"could get it, it would cost ${more:.0f}B more." in METHODS


def test_the_monthly_credit_of_the_bills_asks_for_no_number():
    """A family whose parents have none gets nothing today for the child but $500."""
    policy = create_american_family_act_credit()
    families = credits.families_in(2026)
    none = work_numbers.without_number(families) & (
        families["dependents_under_6"] + families["dependents_6_to_16"] > 0
    )
    changes = policy.changes_by_family(2026)["tax_change"][none]
    assert (changes < 0).mean() > 0.99
    share = float((changes * families["weight"][none]).sum()) / 1e9 / policy.annual_effect(2026)
    assert 0.02 < share < 0.06


@pytest.mark.parametrize(
    "preset_id",
    [
        "ctc-expansion-2021",
        "american-family-act-child-credit",
        "keep-your-pay-act",
        "eitc-childless-expansion",
    ],
)
def test_each_credit_page_says_whom_it_counts_and_what_it_leaves_out(preset_id):
    page = " ".join(PUBLIC_LIMITATIONS[preset_id])
    assert "The survey does not say who has a Social Security number." in page
    assert "The score leaves out a Treasury rule of 23 December 2026." in page


@pytest.mark.skipif(not SURVEY, reason="CPS_ASEC_2024_DIR names no folder with the survey")
def test_whom_the_survey_marks_and_the_houses_stricter_rule():
    """Pew counts 14.0 million people without legal status, 1.5 million of them under 18.

    The House's version of the 2025 rule asked both spouses. The Joint Committee put it at $39.2
    billion over fiscal 2025 to 2034, and it would have started with tax year 2025.
    """
    people = tax_units.assign(tax_units.add_incomes(tax_units.read_persons(SURVEY, 2024)), 2023)
    marked = work_numbers.may_lack_number(people)
    millions = people["marsupwt"] / 1e8
    assert millions[people["prcitshp"] == NO_CITIZEN].sum() == pytest.approx(26.4, abs=0.05)
    assert millions[marked].sum() == pytest.approx(13.76, abs=0.01)
    assert millions[marked & (people["a_age"] < 18)].sum() == pytest.approx(1.47, abs=0.01)

    # Couples in which one of the two would be marked if marriage were no sign.
    alone = work_numbers.may_lack_number(people.assign(a_spouse=0))
    filers = people["status"].isin((tax_units.HEAD, tax_units.SPOUSE))
    unit = people["h_seq"] * 100 + people["unit"]
    one_of_two = (alone & filers).groupby(unit).sum() == 1
    couples = (people["status"] == tax_units.SPOUSE).groupby(unit).any()
    mixed = one_of_two.index[one_of_two & couples]

    everyone = without_dependents(load_default_population())
    in_mixed = everyone["id"].isin(mixed) & ~work_numbers.without_number(everyone)
    saved = 0.0
    for year in range(2026, 2035):
        families = credits.with_projected_children(credits.families_in(year), year)
        assert families.index.equals(everyone.index)
        neither = families.assign(
            **{work_numbers.FILER_WITHOUT: families[work_numbers.FILER_WITHOUT] + in_mixed}
        )
        one = _credits(families, year, child=True, parent=False)
        parents = one - _credits(families, year, child=True, parent=True)
        with_mixed = one - _credits(neither, year, child=True, parent=True)
        saved += parents + work_numbers.SHARE_WITHOUT_NUMBER * (with_mixed - parents)
    assert saved == pytest.approx(36.7, abs=0.1)
    assert abs(saved / 39.2 - 1) < 1 / 3
    assert f"That comes to ${saved:.1f}B here for the tax years 2026 to 2034." in METHODS


# ---------------------------------------------------------------- the laws of 2017 and 2025


def test_each_law_on_tax_returns_counts_its_own_children():
    families = law_of_2017._families()
    with_children = families.share[:, 1:] > 0
    numbered = families.with_number[:, 1:][with_children]
    both = families.with_parents_number[:, 1:][with_children]
    assert (both <= numbered + 1e-12).all()
    assert (numbered <= 1).all()
    assert numbered.min() < 1
    edition, year = "cbo_jan_2025", 2026
    older = law_of_2017.older_law(edition, year).child_credit
    of_2017 = law_of_2017.law_of_2017(edition, year).child_credit
    of_2025 = law_of_2017.law_of_2025(edition, year).child_credit
    assert (older.child_needs_number, older.parent_needs_number) == (False, False)
    assert (of_2017.child_needs_number, of_2017.parent_needs_number) == (True, False)
    assert (of_2025.child_needs_number, of_2025.parent_needs_number) == (True, True)
    # The older credit was still that of 2017 in 2025.
    assert law_of_2017.older_law(edition, 2025).child_credit.child_needs_number
