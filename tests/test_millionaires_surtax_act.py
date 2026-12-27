"""The Millionaires Surtax Act: what the bill says, what the page says, and its comparison.

S. 4306 and H.R. 8294 of the 119th Congress. The method is in
``tests/test_surtax_response.py`` and the reasons in
``planning/lanes/REVIEW_congress_surtax.md``.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.cbo_income_detail import income_per_return_growth, series
from fiscal_model.distribution_laws import first_year_in_force
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.policies import CapitalGainsPolicy, IncomeSurtaxPolicy
from fiscal_model.preset_handler import create_policy_from_preset, scored_on_cbo_projection
from fiscal_model.preset_ids import LABEL_BY_PRESET_ID
from fiscal_model.surtax import create_budget_lab_agi_surtax, create_millionaires_surtax_act
from fiscal_model.validation import cached_default_scorecard
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

pytestmark = pytest.mark.usefixtures("february_2026")

PRESET_ID = "millionaires-surtax-act"


@cache
def _scored(factory):
    policy = factory()
    result = FiscalPolicyScorer(start_year=2026, use_real_data=True).score_policy(
        policy, dynamic=False
    )
    return policy, result


def _ten_years(result) -> float:
    return float((result.static_deficit_effect + result.behavioral_offset).sum())


# ---------------------------------------------------------------------------
# The bill
# ---------------------------------------------------------------------------


def test_the_terms_are_the_bills():
    """Section 2 of S. 4306: 10 percent above $1,000,000, twice that on a joint return, from 2027."""
    act = create_millionaires_surtax_act()
    assert act.rate_change == 0.10
    assert act.affected_income_threshold == 1_000_000
    assert act.threshold_by_filing_status == {"joint": 2_000_000}
    assert act.first_tax_year == 2027
    assert act.is_surtax()
    assert act.income_measure == "agi"
    # It has no inflation adjustment, so the thresholds of any year are the same.
    for year in (2027, 2035):
        (floors, points), = act.steps_in_year(year)
        assert (floors["joint"], floors["single"], points) == (2_000_000, 1_000_000, 0.10)


def test_nothing_is_taxed_before_the_first_year():
    act, result = _scored(create_millionaires_surtax_act)
    assert act.first_taxed_year() == 2027
    assert not act.is_active(2026)
    assert act.is_active(2027)
    assert result.years[0] == 2026
    assert result.static_revenue_effect[0] == 0
    assert result.behavioral_offset[0] == 0
    assert result.static_revenue_effect[1] > 0


def test_the_first_year_of_the_tax_is_the_first_year_of_the_response():
    """People who can wait to sell do so in 2027, the year the tax starts."""
    act, result = _scored(create_millionaires_surtax_act)
    lost = [
        act.surtax_response(float(amount), int(year)).gains / amount
        for year, amount in zip(result.years, result.static_revenue_effect, strict=True)
        if amount
    ]
    assert lost[0] > 1.2 * lost[1]
    assert lost[1] == pytest.approx(lost[-1], rel=0.1)


def test_a_first_year_inside_the_window_is_the_only_one_that_counts():
    fields = {"name": "x", "description": "x", "policy_type": PolicyType.INCOME_TAX}
    assert TaxPolicy(**fields, start_year=2026).first_taxed_year() == 2026
    assert IncomeSurtaxPolicy(**fields, start_year=2026).first_taxed_year() == 2026
    early = IncomeSurtaxPolicy(**fields, start_year=2026, first_tax_year=2024)
    assert early.first_taxed_year() == 2026


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------


def test_the_page_is_scored_on_cbos_projection_of_incomes():
    label = LABEL_BY_PRESET_ID[PRESET_ID]
    policy = create_policy_from_preset(PRESET_POLICIES[label])
    assert isinstance(policy, IncomeSurtaxPolicy)
    assert scored_on_cbo_projection(policy)
    built, on_projection = api._build_preset_policy(label, start_year=2026)
    assert isinstance(built, IncomeSurtaxPolicy)
    assert on_projection is True
    assert built == create_millionaires_surtax_act()


def test_a_page_with_its_own_amounts_is_not():
    label = LABEL_BY_PRESET_ID["corporate-28pct"]
    assert not scored_on_cbo_projection(create_policy_from_preset(PRESET_POLICIES[label]))


def test_the_score_of_the_page_and_of_the_comparison():
    assert _ten_years(_scored(create_millionaires_surtax_act)[1]) == pytest.approx(-749.7, abs=0.05)
    assert _ten_years(_scored(create_budget_lab_agi_surtax)[1]) == pytest.approx(-781.6, abs=0.05)


def test_the_comparison_runs_the_budget_labs_own_design():
    """The bill starts a year later and keeps its thresholds, so the two are not the same policy."""
    row = next(
        entry
        for entry in cached_default_scorecard().entries
        if entry.policy_id == "yale2025_agi_surtax_10pp"
    )
    budget_lab, result = _scored(create_budget_lab_agi_surtax)
    assert row.model_10yr_billions == pytest.approx(_ten_years(result), abs=0.05)
    assert row.official_10yr_billions == CBO_SCORE_MAP[LABEL_BY_PRESET_ID[PRESET_ID]]["official_score"]
    assert budget_lab.first_taxed_year() == 2026
    first, last = (budget_lab.steps_in_year(year)[0][0]["single"] for year in (2026, 2035))
    assert first == 1_000_000 < last


def test_what_the_page_says_about_the_budget_labs_responses():
    """With the Budget Lab's responses in place of its own, the calculator gives its figure or a bit less.

    The Budget Lab gives capital gains an elasticity of 0.62 and names no response of
    other income. It does not say what form the first one has, so three are tried.
    """
    said = next(text for text in PUBLIC_LIMITATIONS[PRESET_ID] if "Budget Lab" in text)
    assert "$1.4 to $1.5 trillion" in said

    policy, result = _scored(create_budget_lab_agi_surtax)
    taxed = [float(amount) for amount in result.static_revenue_effect]
    lost = [
        policy.surtax_response(amount, int(year)).gains
        for year, amount in zip(result.years, taxed, strict=True)
    ]
    # Today's top rate on gains, and the rate with the surtax on top of it.
    before, after = 0.238, 0.338
    added = after - before
    rules = CapitalGainsPolicy(
        name="x", description="x", policy_type=PolicyType.CAPITAL_GAINS_TAX, rate_change=0.0
    )
    at = rules.elasticity_reference_rate
    own = [1 - math.exp(-rules.transitory_elasticity / at * added)] + [
        1 - math.exp(-rules.persistent_elasticity / at * added)
    ] * (len(taxed) - 1)
    budget_lab = (
        1 - (after / before) ** -0.62,
        0.62 * added / ((before + after) / 2),
        1 - math.exp(-0.62 / before * added),
    )
    scores = [
        sum(
            amount - gains * fall / mine
            for amount, gains, mine in zip(taxed, lost, own, strict=True)
        )
        for fall in budget_lab
    ]
    assert round(min(scores), -2) == 1_400
    assert round(max(scores), -2) == 1_500


# ---------------------------------------------------------------------------
# "Who pays"
# ---------------------------------------------------------------------------


def test_income_per_return_grows_with_cbos_two_tables():
    income = series("cbo_feb_2026", "rev_iit_agi")
    returns = series("cbo_feb_2026", "rev_iit_returns_total")
    growth = income_per_return_growth("cbo_feb_2026", 2023, 2027)
    assert growth == pytest.approx(
        (income[2027] / income[2023]) / (returns[2027] / returns[2023])
    )
    assert 1.1 < growth < 1.4
    assert income_per_return_growth("cbo_feb_2026", 2027, 2027) == 1.0
    assert income_per_return_growth("cbo_feb_2026", 1950, 2027) == 1.0


def test_the_table_is_for_the_first_year_of_the_tax():
    assert first_year_in_force(create_millionaires_surtax_act()) == 2027
    assert first_year_in_force(create_budget_lab_agi_surtax()) == 2026


def _families(**columns: list[float]) -> pd.DataFrame:
    n = len(next(iter(columns.values())))
    names = (
        "wages", "interest_income", "dividend_income", "capital_gains",
        "social_security", "unemployment", "children", "married",
    )
    frame = pd.DataFrame({name: np.zeros(n) for name in names})
    frame["weight"] = 1.0
    frame["age_head"] = 45
    for name, values in columns.items():
        frame[name] = values
    frame["agi"] = frame["wages"] + frame["capital_gains"] + frame["dividend_income"]
    return frame


def test_a_step_adds_its_points_to_all_income_above_its_threshold():
    families = _families(
        wages=[900_000.0, 1_500_000.0, 1_500_000.0, 500_000.0],
        capital_gains=[0.0, 1_000_000.0, 1_000_000.0, 6_000_000.0],
        married=[0, 0, 1, 1],
    )
    calculator = MicroTaxCalculator(year=2027)
    before = calculator.calculate(families)["final_tax"]
    one_step = ((0.10, 2_000_000.0, 1_000_000.0),)
    after = calculator.apply_reform(families, {"income_surtax_steps": one_step})["final_tax"]
    np.testing.assert_allclose(after - before, [0.0, 150_000.0, 50_000.0, 450_000.0])

    two_steps = (*one_step, (0.02, 5_000_000.0, 2_000_000.0))
    after = calculator.apply_reform(families, {"income_surtax_steps": two_steps})["final_tax"]
    np.testing.assert_allclose(after - before, [0.0, 160_000.0, 50_000.0, 480_000.0])
