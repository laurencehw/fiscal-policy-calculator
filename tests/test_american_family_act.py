"""The American Family Act's monthly child credit: the bill's terms, the families, the page.

H.R. 2763 and S. 1393 of the 119th Congress. The method and its reasons are in
``planning/lanes/REVIEW_congress_child_credit.md``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model import FiscalPolicyScorer, cbo_population, monthly_child_credit
from fiscal_model.cbo_income_detail import series
from fiscal_model.credits import create_restore_2021_child_credit
from fiscal_model.credits_current_law import (
    CHILD_BANDS,
    _families,
    calculator_for,
    child_credit_today,
    children_who_count,
    credits_today,
    families_in,
    with_projected_children,
)
from fiscal_model.distribution_households import income_before_transfers_and_taxes
from fiscal_model.monthly_child_credit import (
    AMERICAN_FAMILY_ACT,
    MonthlyChildCreditPolicy,
    create_american_family_act_credit,
)
from fiscal_model.package_interactions import KIND_NO_OVERLAP, pair_kind
from fiscal_model.receipts_timing import CHILD_CREDIT, PAID_MONTHLY
from fiscal_model.validation import cached_default_scorecard
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import TAX_CREDIT_VALIDATION_SCENARIOS
from fiscal_model.validation.scorecard import row_for, tier_of

pytestmark = pytest.mark.usefixtures("february_2026")

PRESET_ID = "american-family-act-child-credit"
ROW_ID = "tpc2026_american_family_act"
YEARS = range(2026, 2036)


def _score():
    policy = create_american_family_act_credit()
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
    return scorer.score_policy(policy, dynamic=False)


def _family(
    married=0, wages=0, under_6=0, older=0, seventeen=0, other_dependents=0
) -> dict[str, float]:
    return {
        "weight": 1.0,
        "married": married,
        "age_head": 40,
        "children": under_6 + older,
        "dependent_count": under_6 + older + seventeen + other_dependents,
        "dependents_under_6": under_6,
        "dependents_6_to_16": older,
        "dependents_age_17": seventeen,
        "wages": float(wages),
        "agi": float(wages),
        "interest_income": 0.0,
        "dividend_income": 0.0,
        "capital_gains": 0.0,
        "investment_income": 0.0,
        "social_security": 0.0,
        "unemployment": 0.0,
    }


# ---------------------------------------------------------------- the bill's terms


def test_the_amounts_and_the_first_threshold_rise_with_prices():
    credits = [AMERICAN_FAMILY_ACT.in_year(year) for year in YEARS]
    assert [c.amount for c in credits] == [310, 320, 330, 330, 340, 350, 360, 360, 370, 380]
    assert {
        year: (AMERICAN_FAMILY_ACT.in_year(year).first_married,
               AMERICAN_FAMILY_ACT.in_year(year).first_unmarried)
        for year in (2026, 2030, 2035)
    } == {2026: (170_000, 127_500), 2030: (185_000, 137_500), 2035: (205_000, 157_500)}
    # Neither the part that is kept nor the second threshold is indexed.
    assert {(c.kept, c.second_married, c.second_unmarried) for c in credits} == {
        (166.67, 400_000, 300_000)
    }


#: 2026, worked by hand from the bill: the family, and what it pays in a year. A child
#: aged 6 to 17 is $310 a month. The first $166.67 a month is out of the first
#: phase-out's reach.
PAID = {
    "couple on $100,000, age 8": (_family(1, 100_000, older=1), 3_720.00),
    "couple on $180,000, age 8": (_family(1, 180_000, older=1), 3_220.00),
    "couple on $300,000, age 8": (_family(1, 300_000, older=1), 2_000.04),
    "couple on $420,000, age 8": (_family(1, 420_000, older=1), 1_000.04),
    "couple on $450,000, age 8": (_family(1, 450_000, older=1), 0.00),
    "couple on $420,000, six aged 6 to 17": (_family(1, 420_000, older=5, seventeen=1), 11_000.24),
    "parent on $137,500, age 17": (_family(0, 137_500, seventeen=1), 3_220.00),
    "parent with no income, ages 8 and 17": (_family(older=1, seventeen=1), 7_440.00),
}


@pytest.mark.parametrize("name", PAID)
def test_what_the_bill_pays_worked_by_hand(name):
    family, paid = PAID[name]
    credit = AMERICAN_FAMILY_ACT.in_year(2026)
    assert credit.paid_in_the_year(pd.DataFrame([family]))[0] == pytest.approx(paid, abs=0.01)


def test_a_child_under_6_stands_for_the_share_born_in_the_year():
    """$372 a month, and $2,480 in the month of birth."""
    projected = cbo_population.children(2026)
    births = projected.under_1 / projected.under_6
    family = pd.DataFrame([_family(under_6=1)])
    paid = AMERICAN_FAMILY_ACT.in_year(2026).paid_in_the_year(family)[0]
    assert paid == pytest.approx(12 * 372 + births * (2_480 - 372))
    assert births == pytest.approx(0.163, abs=0.001)


#: 2026 law and the bill side by side: the change in what the family owes. Today's
#: credit is $2,200 a child under 17 and $500 for another dependent.
CHANGES = {
    "couple on $100,000, age 8": (_family(1, 100_000, older=1), 2_200 - 3_720),
    "parent with no income, age 8": (_family(older=1), -3_720),
    # Today: 15% of the $7,500 earned above $2,500.
    "parent on $10,000, age 10": (_family(wages=10_000, older=1), 1_125 - 3_720),
    "couple on $100,000, age 17": (_family(1, 100_000, seventeen=1), 500 - 3_720),
    # The new credit has fallen to $2,000, and today's is still paid in full.
    "couple on $300,000, age 8": (_family(1, 300_000, older=1), 2_200 - 2_000.04),
    "couple on $420,000, age 8": (_family(1, 420_000, older=1), 1_200 - 1_000.04),
    # The $500 for a dependent who is 18 or older stays.
    "couple on $100,000, age 19": (_family(1, 100_000, other_dependents=1), 0),
    "single adult on $50,000": (_family(wages=50_000), 0),
}


def test_the_change_for_families_worked_by_hand(monkeypatch):
    families = pd.DataFrame([row for row, _ in CHANGES.values()], index=list(CHANGES))
    monkeypatch.setattr(monthly_child_credit, "families_in", lambda year: families)
    # The undecorated function, so that these families stay out of the cache.
    changes = monthly_child_credit._changes.__wrapped__(AMERICAN_FAMILY_ACT, 2026, "by hand")
    expected = {name: change for name, (_, change) in CHANGES.items()}
    assert changes["tax_change"].to_dict() == pytest.approx(expected, abs=0.01)


# ------------------------------------------------------------- the families of the file


@pytest.mark.parametrize("year", [2026, 2035])
def test_no_family_gets_less_than_nothing_or_more_than_its_allowance(year):
    credit = AMERICAN_FAMILY_ACT.in_year(year)
    families = families_in(year)
    paid = credit.paid_in_the_year(families)
    under_6 = families["dependents_under_6"]
    older = families["dependents_6_to_16"] + families["dependents_age_17"]
    allowance = 12 * credit.amount * (older + credit.under_6 * under_6)
    allowance += credit.births * under_6 * credit.amount * (credit.birth - credit.under_6)
    assert paid.min() >= 0.0
    assert (paid <= allowance + 1e-6).all()
    assert (paid[(under_6 + older) == 0] == 0.0).all()


@pytest.mark.parametrize("year", [2026, 2030, 2035])
def test_the_number_of_children_is_cbos(year):
    """In the scores, and where the file takes another year's children and nothing else, as
    the checks of 2021 do (``fiscal_model/validation/household_checks.py``).
    """
    projected = cbo_population.children(year)
    expected = [projected.under_6, projected.age_6_to_16, projected.age_17]
    survey = _families()
    families = with_projected_children(survey, year)
    for counted in (families_in(year), families):
        children = counted[CHILD_BANDS].mul(counted["weight"], axis=0).sum()
        assert list(children) == pytest.approx(expected, rel=1e-9)
    childless = survey[CHILD_BANDS].sum(axis=1) == 0
    assert (families["weight"] == survey["weight"])[childless].all()
    # The match to the IRS's returns leaves too few children of 17, so their families gain most
    # (section 5 of planning/lanes/REVIEW_children_on_returns.md).
    change = (families["weight"] / survey["weight"])[~childless]
    assert 0.8 < change.min() <= change.max() < 1.35


def test_the_size_of_a_family_does_not_change_its_weight():
    families = with_projected_children(_families(), 2035)
    change = families["weight"] / _families()["weight"]
    only_older = (families["dependents_6_to_16"] > 0) & (
        families[["dependents_under_6", "dependents_age_17"]].sum(axis=1) == 0
    )
    assert families.loc[only_older, "dependents_6_to_16"].nunique() > 3
    assert np.ptp(change[only_older]) < 1e-9


# ------------------------------------------------------------------ the scores


def test_the_score_is_the_one_in_the_plan():
    result = _score()
    by_tax_year = [143.1, 142.7, 148.5, 141.3, 147.0, 148.5, 153.7, 147.2, 152.3, 152.7]
    assert list(-result.tax_year_revenue_effect) == pytest.approx(by_tax_year, abs=0.06)
    # On the families of each year (planning/lanes/REVIEW_families_in_credit_scores.md), 1,471.6
    # before them.
    expected = [140.6, 143.9, 146.8, 144.2, 145.3, 149.1, 152.2, 149.7, 150.8, 153.5]
    assert list(result.final_deficit_effect) == pytest.approx(expected, abs=0.06)
    assert result.total_10_year_cost == pytest.approx(1476.0, abs=0.1)
    assert float(np.abs(result.behavioral_offset).sum()) == 0.0


def test_the_new_credit_is_paid_monthly_and_todays_after_the_year():
    """Nine months of the new credit arrive in its own fiscal year, and 47% of today's."""
    policy = create_american_family_act_credit()
    parts = policy.timed_parts(2030, _score().tax_year_revenue_effect[4], 0.0)
    new, ended = sorted(parts, key=lambda part: part.static)
    assert (new.arrival, ended.arrival) == (PAID_MONTHLY, CHILD_CREDIT)
    assert new.static < 0 < ended.static
    assert -new.static == pytest.approx(policy.paid_monthly(2030))


def test_the_comparison_runs_the_page():
    scenario = TAX_CREDIT_VALIDATION_SCENARIOS[ROW_ID]
    row = next(e for e in cached_default_scorecard().entries if e.policy_id == ROW_ID)
    # The center takes the bill as law since January 2025, so fiscal 2026 holds a late part
    # of 2025 too. Everything else is the page's own policy.
    law_since_2025 = scenario["policy_factory"]()
    assert law_since_2025.start_year == 2025
    assert replace(law_since_2025, start_year=2026) == create_american_family_act_credit()
    scored = FiscalPolicyScorer(start_year=2026).score_policy(law_since_2025, dynamic=False)
    assert row.model_10yr_billions == pytest.approx(scored.total_10_year_cost, abs=0.05)
    assert 0 < scored.total_10_year_cost - _score().total_10_year_cost < 5
    # The page gives this amount too, so that its own score isn't taken for the comparison's.
    said = " ".join(PUBLIC_LIMITATIONS["american-family-act-child-credit"])
    assert f"Run that way, the calculator gives ${scored.total_10_year_cost:,.1f}B for the same years." in said
    assert row.official_10yr_billions == 1353.5
    assert tier_of(row) == "reconstruction"


def test_the_policy_answers_for_itself():
    """The credits of today's law and the who-pays table ask the policy, not its class."""
    policy = create_american_family_act_credit()
    assert isinstance(policy, MonthlyChildCreditPolicy)
    families = policy.changes_by_family(2026)
    total = (families["tax_change"] * families["weight"]).sum() / 1e9
    # The sign of a tax: a credit lowers it.
    assert total == pytest.approx(policy.annual_effect(2026)) == pytest.approx(-143.1, abs=0.1)
    today, proposal = policy.laws_in(2026)
    assert today["ctc_amount"] == 2_200
    assert proposal["monthly_child_credit"].amount == 310


def test_which_proposals_it_replaces():
    for other in ("ctc-expansion-2021", "ctc-extension"):
        assert pair_kind(PRESET_ID, other) != KIND_NO_OVERLAP
    assert pair_kind(PRESET_ID, "eitc-childless-expansion") == KIND_NO_OVERLAP


# ------------------------------------------------------------ what the page says


def _todays_credit_in_the_file() -> float:
    total = 0.0
    for year in YEARS:
        families = families_in(year)
        families = families[families["dependent_count"] > 0]
        law = child_credit_today(year)
        before = calculator_for(year).apply_reform(families, law)
        others = before["dependent_count"] - children_who_count(before, law)
        total += (credits_today(before, law, year, others) * before["weight"]).sum() / 1e9
    return total


def test_what_the_page_says_about_todays_credit():
    text = " ".join(PUBLIC_LIMITATIONS[PRESET_ID])
    in_file = _todays_credit_in_the_file()
    projected = series("cbo_feb_2026", "rev_iit_child_tax_credit")
    in_cbo = sum(projected[year] for year in YEARS)
    assert f"${in_file:,.0f}B over the ten years this way, and CBO projects ${in_cbo:,.0f}B" in text
    assert f"about ${in_cbo - in_file:.0f}B lower" in text
    # On the center's terms the law starts a year earlier than on the page.
    with_cbos = row_for(ROW_ID).model_10yr_billions - (in_cbo - in_file)
    assert f"{with_cbos / 1353.5 - 1:.0%} above the Tax Policy Center's" in text
    limitations = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS[ROW_ID]["limitations"])
    assert f"${in_file:,.1f}B" in limitations
    assert f"${in_cbo:,.1f}B" in limitations
    assert f"${with_cbos:,.1f}B, {with_cbos / 1353.5 - 1:.1%} over" in limitations


def test_what_the_page_says_about_families_that_get_less():
    text = " ".join(PUBLIC_LIMITATIONS[PRESET_ID])
    families = create_american_family_act_credit().changes_by_family(2026)
    less = families[families["tax_change"] > 0.5]
    count = less["weight"].sum()
    average = (less["tax_change"] * less["weight"]).sum() / count
    assert f"about {count / 1e6:.1f} million families would get less, by ${average:.0f}" in text


def _shares_ranked_as_the_center_does() -> list[float]:
    """Equal numbers of people in each fifth, by income over the root of family size."""
    families = families_in(2026)
    changes = create_american_family_act_credit().changes_by_family(2026)
    people = 1 + families["married"] + families["dependent_count"]
    income = income_before_transfers_and_taxes(families) / np.sqrt(people)
    order = np.argsort(income.to_numpy(), kind="stable")
    counted = (changes["weight"] * people).to_numpy()[order]
    fifth = np.minimum((counted.cumsum() / counted.sum() * 5).astype(int), 4)
    change = (changes["tax_change"] * changes["weight"]).to_numpy()[order]
    return [float(change[fifth == k].sum() / change.sum()) for k in range(5)]


def test_what_the_page_says_about_the_centers_fifths():
    text = " ".join(PUBLIC_LIMITATIONS[PRESET_ID])
    shares = _shares_ranked_as_the_center_does()
    assert f"the lowest fifth {shares[0]:.0%} and the top fifth {shares[4]:.0%}" in text
    fifths = [f"{share:.0%}" for share in shares]
    methods = (Path(__file__).parent.parent / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert f"give {', '.join(fifths[:4])} and {fifths[4]} from the lowest fifth to the highest" in methods


def test_the_older_page_uses_the_same_children():
    text = " ".join(PUBLIC_LIMITATIONS["ctc-expansion-2021"])
    policy = create_restore_2021_child_credit(start_year=2027, include_age_17=False)
    policy.calendar_years = True  # Tax Foundation's ten years
    policy.takes_any_number = True  # and its families, those without a Social Security number too
    scorer = FiscalPolicyScorer(start_year=2027, use_real_data=False)
    score = scorer.score_policy(policy, dynamic=False).total_10_year_cost
    assert f"${score:.0f} billion, {score / 553.2 - 1:.0%} above it" in text


def test_a_year_cbo_does_not_project_is_refused():
    with pytest.raises(ValueError, match="does not cover 2100"):
        cbo_population.children(2100)
