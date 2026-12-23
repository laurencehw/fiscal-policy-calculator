"""The 2021 child credit against today's (lane REVIEW-todays-law)."""

from __future__ import annotations

import pandas as pd
import pytest

from fiscal_model import credits_current_law
from fiscal_model.credits import (
    CREDIT_MODE_CURRENT_LAW,
    CreditType,
    TaxCreditPolicy,
    create_biden_ctc_2021,
    create_restore_2021_child_credit,
    estimate_credit_cost,
)
from fiscal_model.credits_current_law import annual_effect, changes_by_family, schedules
from fiscal_model.credits_microdata import INCOME_COLUMNS, credit_columns
from fiscal_model.data.cps_asec import DEPENDENT_COLUMNS
from fiscal_model.microsim.population import load_default_population
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer


def _score(policy: TaxCreditPolicy):
    return FiscalPolicyScorer(
        start_year=policy.start_year, use_real_data=False
    ).score_policy(policy, dynamic=False)


def test_the_page_matches_the_pre_registration():
    """§4.1 registered 700.6. The $500 credit is now worked out as the form does it."""
    result = _score(create_restore_2021_child_credit())
    expected = [83.1, 78.3, 77.2, 72.7, 71.6, 67.8, 66.6, 63.0, 61.8, 58.4]
    assert list(result.final_deficit_effect) == pytest.approx(expected, abs=0.06)
    assert result.total_10_year_cost == pytest.approx(700.4, abs=0.1)
    assert float(result.behavioral_offset.sum()) == 0.0


def test_the_published_comparison_matches_the_pre_registration():
    policy = create_restore_2021_child_credit(start_year=2027, include_age_17=False)
    assert _score(policy).total_10_year_cost == pytest.approx(580.8, abs=0.1)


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
    monkeypatch.setattr(credits_current_law, "_families", lambda: families)
    monkeypatch.setattr(credits_current_law, "_income_growth", lambda year: 1.0)

    changes = changes_by_family(create_restore_2021_child_credit(), 2026)["tax_change"]
    expected = {name: family[-1] for name, family in FAMILIES.items()}
    assert changes.to_dict() == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize("year", [2026, 2035])
def test_no_family_loses_and_the_families_add_up(year):
    policy = create_restore_2021_child_credit()
    families = changes_by_family(policy, year)
    assert families["tax_change"].max() <= 1e-6
    assert families["weight"].sum() == pytest.approx(191.1e6, rel=0.001)
    total = (families["tax_change"] * families["weight"]).sum() / 1e9
    assert total == pytest.approx(annual_effect(policy, year))


def _share_short_of_the_full_credit(population: pd.DataFrame, year: int) -> float:
    """Children under 17 whose family earns too little for the full credit."""
    growth = credits_current_law._income_growth(year)
    families = credit_columns(population)
    families = families.assign(**{name: families[name] * growth for name in INCOME_COLUMNS})
    today = credits_current_law._today(year)
    calculator = credits_current_law._calculator(year)
    with_credit = calculator.apply_reform(families, today)
    without = calculator.apply_reform(families, {**today, "ctc_amount": 0.0})
    children = families["dependents_under_6"] + families["dependents_6_to_16"]
    phase_out = 200_000 * (1 + families["married"])
    short = (families["agi"] <= phase_out) & (
        without["final_tax"] - with_credit["final_tax"] < today["ctc_amount"] * children - 1
    )
    weighted = children * families["weight"]
    return float(weighted[short].sum() / weighted.sum())


def test_the_survey_file_has_the_children_the_credit_misses():
    """Columbia and the Tax Policy Center both put 28% of children below the full credit."""
    survey = credits_current_law._families()
    assert _share_short_of_the_full_credit(survey, 2025) == pytest.approx(0.280, abs=0.001)
    assert _share_short_of_the_full_credit(survey, 2026) == pytest.approx(0.274, abs=0.001)
    adjusted = load_default_population()
    assert _share_short_of_the_full_credit(adjusted, 2026) == pytest.approx(0.170, abs=0.001)


def test_the_summary_helper_agrees_with_the_engine():
    policy = create_restore_2021_child_credit()
    assert estimate_credit_cost(policy)["net_cost"] == pytest.approx(
        _score(policy).total_10_year_cost
    )


def test_years_cbo_does_not_project_are_refused():
    with pytest.raises(ValueError, match="does not cover 2040"):
        annual_effect(create_restore_2021_child_credit(), 2040)


def test_only_a_child_credit_can_use_the_mode():
    with pytest.raises(ValueError, match="child tax credit only"):
        TaxCreditPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.TAX_CREDIT,
            credit_type=CreditType.EARNED_INCOME_CREDIT,
            mode=CREDIT_MODE_CURRENT_LAW,
        )


def test_the_older_proposal_is_unchanged():
    """The 2021 estimate's own row, and what the bill tracker builds."""
    older = create_biden_ctc_2021()
    assert not older.scores_by_year()
    assert _score(older).total_10_year_cost == pytest.approx(1600.0, abs=0.1)
