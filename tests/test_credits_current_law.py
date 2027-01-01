"""The 2021 credits against today's law.

The plans are ``REVIEW_todays_law.md`` and ``REVIEW_typed_in_pages.md``. The figures are those of
``REVIEW_families_in_credit_scores.md``, which gave the credits the families of each year.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model import credits_core, credits_current_law
from fiscal_model.credits import (
    CREDIT_MODE_CURRENT_LAW,
    CreditType,
    TaxCreditPolicy,
    create_biden_ctc_2021,
    create_biden_eitc_childless,
    create_restore_2021_child_credit,
    create_restore_2021_childless_credit,
    estimate_credit_cost,
)
from fiscal_model.credits_current_law import annual_effect, changes_by_family, schedules
from fiscal_model.credits_microdata import INCOME_COLUMNS
from fiscal_model.data.cps_asec import DEPENDENT_COLUMNS
from fiscal_model.microsim import year_law
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import without_dependents
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import TAX_CREDIT_VALIDATION_SCENARIOS
from fiscal_model.validation.scorecard import row_for

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _score(policy: TaxCreditPolicy):
    return FiscalPolicyScorer(
        start_year=policy.start_year, use_real_data=False
    ).score_policy(policy, dynamic=False)


def _by_tax_year(result) -> np.ndarray:
    """What each tax year adds to the deficit, before it is put in fiscal years."""
    return result.tax_years.response - result.tax_years.static


def test_the_page_scores_what_the_plan_says():
    """The fiscal years follow ``REVIEW_income_tax_timing.md``: 47% of a year's credit
    arrives by September and the rest in the next fiscal year.
    """
    result = _score(create_restore_2021_child_credit())
    expected = [81.62, 75.27, 73.16, 67.74, 65.82, 61.28, 59.26, 54.73, 52.81, 48.73]
    assert list(_by_tax_year(result)) == pytest.approx(expected, abs=0.06)
    assert result.final_deficit_effect[0] == pytest.approx(0.47 * 81.62, abs=0.01)
    assert result.total_10_year_cost == pytest.approx(614.6, abs=0.1)
    assert float(result.behavioral_offset.sum()) == 0.0


def test_the_published_comparison_scores_what_the_plan_says():
    """Tax Foundation's estimate is for calendar years, and so is the row beside it.

    Its version leaves out 17-year-olds and accepts any taxpayer number (section 8 of
    ``planning/lanes/REVIEW_who_can_claim.md``). The row's notes give the cost with today's rules.
    """
    policy = create_restore_2021_child_credit(start_year=2027, include_age_17=False)
    todays_rules = float(_by_tax_year(_score(policy)).sum())
    note = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS["ctc_2021_current_law"]["limitations"])
    assert f"with them the calculator would give ${todays_rules:.1f}B here" in note
    policy.takes_any_number = True
    assert float(_by_tax_year(_score(policy)).sum()) == pytest.approx(558.6, abs=0.1)
    assert row_for("ctc_2021_current_law").model_10yr_billions == pytest.approx(558.6, abs=0.1)


def test_todays_credit_is_cbos_schedule():
    policy = create_restore_2021_child_credit()
    printed = {2026: (2200, 1700), 2027: (2300, 1800), 2035: (2700, 2100)}
    for year, (amount, refundable) in printed.items():
        today, proposed = schedules(policy, year)
        assert (today["ctc_amount"], today["actc_max_per_child"]) == (amount, refundable)
        # The part that keeps the higher phase-out is never below today's credit.
        assert proposed["ctc_protected_amount"] == amount
        assert (proposed["ctc_amount"], proposed["ctc_amount_under_6"]) == (3000, 3600)


#: 2026 law, worked by hand: married, wages, children under 6, 6 to 16, aged 17,
#: and the change in tax. A joint return deducts $32,200, a head of household
#: $24,150.
FAMILIES = {
    "couple on $100,000, ages 3 and 8": (1, 100_000, 1, 1, 0, -2_200),
    "parent with no income, age 3": (0, 0, 1, 0, 0, -3_600),
    # Today: 15% of the $7,500 earned above $2,500.
    "parent on $10,000, age 10": (0, 10_000, 0, 1, 0, -1_875),
    "couple on $100,000, age 17": (1, 100_000, 0, 0, 1, -2_500),
    "parent with no income, age 17": (0, 0, 0, 0, 1, -3_000),
    # No tax to offset, and the child's $1,700 already fills the refund limit.
    "parent on $20,000, ages 10 and 17": (0, 20_000, 0, 1, 1, -4_300),
    # $1,085 of tax. The refund limit has room for the rest of $2,200 + $500.
    "parent on $35,000, ages 10 and 17": (0, 35_000, 0, 1, 1, -3_300),
    # $1,500 is phased out: all of the $500, and all but $700 of the $2,200.
    "couple on $430,000, age 17": (1, 430_000, 0, 0, 1, -700),
    # The increase is phased out, and today's $2,200 is kept.
    "couple on $200,000, age 10": (1, 200_000, 0, 1, 0, 0),
    "single adult on $50,000": (0, 50_000, 0, 0, 0, 0),
}


def test_families_worked_by_hand(monkeypatch):
    rows = []
    for married, wages, under_6, older, seventeen, _ in FAMILIES.values():
        row = dict.fromkeys((*INCOME_COLUMNS, *DEPENDENT_COLUMNS), 0)
        row |= {
            "weight": 1.0,
            "married": married,
            "age_head": 40,
            "head_of_household": int(not married and under_6 + older + seventeen > 0),
            "children": under_6 + older,
            "dependent_count": under_6 + older + seventeen,
            "dependents_under_6": under_6,
            "dependents_6_to_16": older,
            "dependents_age_17": seventeen,
            "wages": float(wages),
            "agi": float(wages),
        }
        rows.append(row)
    families = pd.DataFrame(rows, index=list(FAMILIES))
    monkeypatch.setattr(credits_current_law, "families_in", lambda year: families)

    changes = changes_by_family(create_restore_2021_child_credit(), 2026)["tax_change"]
    expected = {name: family[-1] for name, family in FAMILIES.items()}
    assert changes.to_dict() == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize("year", [2023, 2026])
def test_the_families_are_those_of_who_pays(year):
    """The same file with the same numbers and incomes, without the deductions."""
    families = credits_current_law.families_in(year)
    of_the_tables = without_dependents(year_law.households_in(year))
    assert {"gains_at_lower_rates", "filing_weight", *INCOME_COLUMNS} <= set(families)
    pd.testing.assert_frame_equal(families, of_the_tables[list(families)], check_exact=True)
    # A change to them stays here, and the next year's are made from the file.
    families["agi"] = 0.0
    assert credits_current_law.families_in(year)["agi"].sum() > 0


def test_what_every_deduction_of_todays_law_would_add(monkeypatch):
    """The scores take the tax with the standard deduction, and "Who pays" all of today's law."""
    policy, year = create_restore_2021_child_credit(), 2026
    scored = annual_effect(policy, year)
    families = without_dependents(year_law.households_in(year))
    calculator = year_law.calculator_in(year)
    monkeypatch.setattr(credits_current_law, "families_in", lambda _: families)
    monkeypatch.setattr(credits_current_law, "calculator_for", lambda _: calculator)
    changes = changes_by_family(policy, year)
    more = float((changes["tax_change"] * changes["weight"]).sum()) / 1e9 / scored - 1
    methods = (Path(__file__).parent.parent / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert f"the proposal would cost {more:.1%} more in {year}" in methods


def test_the_2021_credit_has_three_income_limits():
    """26 U.S.C. 24(i)(4)(B): $150,000 for a couple, $112,500 for a head of household, else $75,000."""
    families = pd.DataFrame(
        {
            "married": [1, 0, 0],
            "head_of_household": [0, 1, 0],
            "children": 1,
            "dependent_count": 1,
            "dependents_under_6": 0,
            "dependents_6_to_16": 1,
            "dependents_age_17": 0,
        },
        index=["couple", "head of household", "single"],
    )
    for create in (create_restore_2021_child_credit, create_biden_ctc_2021):
        law = create().child_credit_parameters()

        def credit(income: float, law: dict = law) -> list[float]:
            at_income = families.assign(wages=income, agi=income, weight=1.0)
            return MicroTaxCalculator(year=2021).apply_reform(at_income, law)["ctc_value"].tolist()

        assert credit(70_000.0) == [3_000.0, 3_000.0, 3_000.0]
        # 5% of the income above the limit comes off the $1,000 that the law of 2021 added.
        assert credit(85_000.0) == [3_000.0, 3_000.0, 2_500.0]
        assert credit(120_000.0) == [3_000.0, 2_600.0, 2_000.0]


@pytest.mark.parametrize(("year", "millions"), [(2026, 179.2), (2035, 189.0)])
def test_no_family_loses_and_the_families_add_up(year, millions):
    policy = create_restore_2021_child_credit()
    families = changes_by_family(policy, year)
    assert families["tax_change"].max() <= 1e-6
    # The file has 173.8 million for 2023. They follow CBO's number of people.
    assert families["weight"].sum() == pytest.approx(millions * 1e6, rel=0.001)
    total = (families["tax_change"] * families["weight"]).sum() / 1e9
    assert total == pytest.approx(annual_effect(policy, year))


def _share_short_of_the_full_credit(families: pd.DataFrame, year: int) -> float:
    """Children under 17 whose family earns too little for the full credit."""
    today = credits_current_law.child_credit_today(year)
    calculator = credits_current_law.calculator_for(year)
    with_credit = calculator.apply_reform(families, today)
    without = calculator.apply_reform(families, {**today, "ctc_amount": 0.0})
    children = credits_current_law.children_who_count(families, today)
    phase_out = 200_000 * (1 + families["married"])
    short = (families["agi"] <= phase_out) & (
        without["final_tax"] - with_credit["final_tax"] < today["ctc_amount"] * children - 1
    )
    weighted = children * families["weight"]
    return float(weighted[short].sum() / weighted.sum())


def test_the_file_has_the_children_the_credit_misses():
    """Columbia and the Tax Policy Center both put 28% of children below the full credit."""
    of_2025, families = (credits_current_law.families_in(year) for year in (2025, 2026))
    assert _share_short_of_the_full_credit(of_2025, 2025) == pytest.approx(0.301, abs=0.001)
    assert _share_short_of_the_full_credit(families, 2026) == pytest.approx(0.296, abs=0.001)
    # Some of them are in families that file no return, so the filed ones miss a part.
    filed = families.assign(weight=families["filing_weight"])
    assert _share_short_of_the_full_credit(filed, 2026) == pytest.approx(0.286, abs=0.001)


def test_the_summary_helper_agrees_with_the_engine():
    """The helper adds up tax years."""
    policy = create_restore_2021_child_credit()
    assert estimate_credit_cost(policy)["net_cost"] == pytest.approx(
        float(_by_tax_year(_score(policy)).sum())
    )


def test_years_cbo_does_not_project_are_refused():
    for policy in (create_restore_2021_child_credit(), create_restore_2021_childless_credit()):
        with pytest.raises(ValueError, match="do not cover 2040"):
            annual_effect(policy, 2040)


def test_only_a_child_or_earned_income_credit_can_use_the_mode():
    with pytest.raises(ValueError, match="child or earned income credit only"):
        TaxCreditPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.TAX_CREDIT,
            credit_type=CreditType.EDUCATION_CREDIT,
            mode=CREDIT_MODE_CURRENT_LAW,
        )


def test_the_older_proposal_is_unchanged():
    """The 2021 estimate's own row, and what the bill tracker builds."""
    older = create_biden_ctc_2021()
    assert not older.scores_by_year()
    assert _score(older).total_10_year_cost == pytest.approx(1600.0, abs=0.1)


# The 2021 credit for workers without children.


def test_the_childless_page_scores_what_the_plan_says():
    """Nine tenths of a year's credit is paid the year after, when families file."""
    result = _score(create_restore_2021_childless_credit())
    expected = [16.48, 16.62, 16.90, 17.15, 17.35, 17.42, 17.67, 17.63, 17.88, 18.08]
    assert list(_by_tax_year(result)) == pytest.approx(expected, abs=0.03)
    assert result.final_deficit_effect[0] == pytest.approx(1.65, abs=0.01)
    assert result.total_10_year_cost == pytest.approx(156.9, abs=0.1)
    assert float(result.behavioral_offset.sum()) == 0.0


def test_the_childless_comparison_scores_what_the_plan_says():
    result = _score(create_restore_2021_childless_credit(start_year=2027))
    cost = float(_by_tax_year(result).sum())
    assert cost == pytest.approx(174.9, abs=0.1)
    assert row_for("eitc_childless_2021_indexed").model_10yr_billions == pytest.approx(cost)
    # Tax Foundation, December 2026, has $143.2 billion for the same years.
    limits = " ".join(PUBLIC_LIMITATIONS["eitc-childless-expansion"])
    assert f"gives ${cost:.0f} billion, {cost / 143.2 - 1:.0%} above it" in limits
    # Treasury's figure for the same credit in the President's budget is another comparison.
    treasurys = row_for("biden_eitc_childless")
    record = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS["eitc_childless_2021_indexed"]["limitations"])
    assert f"Treasury has ${treasurys.official_10yr_billions:.1f}B for the same credit" in record
    assert f"the same method gives ${treasurys.model_10yr_billions:.1f}B there" in record


#: The most a worker can get, and the income where the credit starts to shrink.
CHILDLESS_AMOUNTS = ("max_credit", "phaseout_start_single", "phaseout_start_married")


def _childless_amounts(settings: dict[str, float]) -> tuple[float, ...]:
    return tuple(settings[f"eitc_childless_{name}"] for name in CHILDLESS_AMOUNTS)


def _with_the_2021_amounts_in_2027() -> TaxCreditPolicy:
    """Tax Foundation's cheaper version: the 2021 dollar amounts, indexed from 2027."""
    return replace(
        create_restore_2021_childless_credit(start_year=2027),
        max_credit_per_unit=1_502.0,
        phase_in_end=9_820.0,
        phase_out_threshold_single=11_610.0,
        phase_out_threshold_married=19_070.0,
    )


def test_both_childless_credits_rise_with_prices():
    policy = create_restore_2021_childless_credit()
    today, proposed = schedules(policy, 2027)
    assert _childless_amounts(today) == (681, 11_140, 18_600)
    # Tax Foundation's 2027 amounts, December 2026.
    assert _childless_amounts(proposed) == pytest.approx((1_883, 14_560, 22_020))
    later, proposed_later = schedules(policy, 2035)
    for now, then in ((today, later), (proposed, proposed_later)):
        for before, after in zip(_childless_amounts(now), _childless_amounts(then), strict=True):
            assert after / before == pytest.approx(1.175, abs=0.003)


def test_the_2036_amounts_match_the_published_ones():
    """Table 4 of the same Tax Foundation estimate prints both versions for 2036."""
    _, larger = schedules(create_restore_2021_childless_credit(), 2036)
    assert _childless_amounts(larger) == pytest.approx((2_257, 17_450, 26_390), abs=4)
    _, cheaper = schedules(_with_the_2021_amounts_in_2027(), 2036)
    assert _childless_amounts(cheaper) == pytest.approx((1_801, 13_910, 22_850), abs=4)


def test_what_the_cheaper_version_costs():
    """The scorecard row quotes this figure beside Tax Foundation's $80.1 billion."""
    score = _score(_with_the_2021_amounts_in_2027())
    assert float(_by_tax_year(score).sum()) == pytest.approx(93.7, abs=0.05)


#: 2027 law, worked by hand: married, age, wages, what else is true of the worker, and
#: the change in tax. The phase-out starts at $14,560 ($22,020 for a couple) and
#: today's at $11,140 ($18,600).
STUDENT, DEPENDENT = {"student_head": 1}, {"claimed": 1}
ONE_CHILD = {"children": 1, "dependent_count": 1, "dependents_6_to_16": 1, "head_of_household": 1}
WORKERS = {
    "single, 30, earning $5,000": (0, 30, 5_000, {}, -382.5),
    "single, 30, earning $13,000": (0, 30, 13_000, {}, -(1_883 - (681 - 0.0765 * 1_860))),
    "single, 22, earning $5,000": (0, 22, 5_000, {}, -765.0),
    "student, 22, earning $5,000": (0, 22, 5_000, STUDENT, 0.0),
    "student, 24, earning $5,000": (0, 24, 5_000, STUDENT, -765.0),
    "student, 30, earning $5,000": (0, 30, 5_000, STUDENT, -382.5),
    "dependent, 22, earning $5,000": (0, 22, 5_000, DEPENDENT, 0.0),
    "single, 70, earning $20,000": (0, 70, 20_000, {}, -(1_883 - 0.153 * 5_440)),
    "couple, 40, earning $20,000": (1, 40, 20_000, {}, -(1_883 - (681 - 0.0765 * 1_400))),
    "single, 30, earning $27,000": (0, 30, 27_000, {}, 0.0),
    "single, 18, earning $5,000": (0, 18, 5_000, {}, 0.0),
    "single, 30, with no earnings": (0, 30, 0, {}, 0.0),
    "single parent, 30, earning $13,000": (0, 30, 13_000, ONE_CHILD, 0.0),
}


def test_workers_worked_by_hand(monkeypatch):
    rows = []
    others = ("children", "head_of_household", "student_head", "claimed")
    for married, age, wages, more, _ in WORKERS.values():
        row = dict.fromkeys((*INCOME_COLUMNS, *DEPENDENT_COLUMNS, *others), 0)
        row |= {
            "weight": 1.0,
            "married": married,
            "age_head": age,
            "wages": float(wages),
            "agi": float(wages),
        }
        rows.append(row | more)
    workers = pd.DataFrame(rows, index=list(WORKERS))
    monkeypatch.setattr(credits_current_law, "families_in", lambda year: workers)

    changes = changes_by_family(create_restore_2021_childless_credit(), 2027)["tax_change"]
    expected = {name: worker[-1] for name, worker in WORKERS.items()}
    assert changes.to_dict() == pytest.approx(expected, abs=0.6)


@pytest.mark.parametrize(("year", "gain_millions"), [(2026, 18.6), (2036, 16.6)])
def test_no_worker_loses_and_the_families_add_up(year, gain_millions):
    policy = create_restore_2021_childless_credit()
    families = changes_by_family(policy, year)
    assert families["tax_change"].max() <= 1e-6
    gaining = families.loc[families["tax_change"] < -0.5, "weight"].sum() / 1e6
    assert gaining == pytest.approx(gain_millions, abs=0.1)
    total = (families["tax_change"] * families["weight"]).sum() / 1e9
    assert total == pytest.approx(annual_effect(policy, year))


def test_the_budgets_childless_proposal_has_the_budgets_amounts():
    """The amounts for 2024 are in the Penn Wharton Budget Model's review of the budget."""
    budget = create_biden_eitc_childless()
    assert budget.scores_by_year()
    today, proposed = schedules(budget, 2024)
    assert _childless_amounts(today) == (632, 10_330, 17_250)
    assert _childless_amounts(proposed) == (1_749, 13_510, 20_430)
    assert proposed["eitc_childless_min_age"] == 19
    assert proposed["eitc_childless_min_age_student"] == 24
    # Tax years 2025 to 2034, a tenth of each in its own fiscal year.
    result = _score(replace(budget, start_year=2025))
    row = row_for("biden_eitc_childless")
    assert row.model_10yr_billions == pytest.approx(170.1, abs=0.1)
    assert float(_by_tax_year(result).sum()) == pytest.approx(171.9, abs=0.1)


def test_whom_the_budgets_credit_reaches_beside_the_white_houses_count(monkeypatch):
    """The White House counted 19 million workers and couples, by about $800 each."""
    said = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS["biden_eitc_childless"]["limitations"])

    def reached() -> tuple[float, float]:
        families = changes_by_family(create_biden_eitc_childless(), 2024)
        gaining = families[families["tax_change"] < -0.5]
        people = gaining["weight"].sum()
        return people / 1e6, -(gaining["tax_change"] * gaining["weight"]).sum() / people

    millions, average = reached()
    assert f"Here {millions:.0f} million would gain in 2024, by ${average:.0f} each." in said
    monkeypatch.setattr(credits_core, "STUDENTS_QUALIFY_FROM", 19)
    with_students, _ = reached()
    figure = FiscalPolicyScorer(start_year=2025, use_real_data=False).score_policy(
        create_biden_eitc_childless()
    ).total_10_year_cost
    assert f"With them {with_students:.0f} million would gain and the figure would be ${figure:.1f}B." in said
