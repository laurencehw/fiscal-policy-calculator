"""The Millionaires Surtax Act: what the bill says, what the page says, and its comparison.

S. 4306 and H.R. 8294 of the 119th Congress. The method is in
``tests/test_surtax_response.py`` and the reasons in
``planning/lanes/REVIEW_congress_surtax.md``.
"""

from __future__ import annotations

import math
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy, surtax
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.cbo_income_detail import income_per_return_growth, series
from fiscal_model.distribution_laws import first_year_in_force
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.policies import IncomeSurtaxPolicy
from fiscal_model.preset_handler import create_policy_from_preset, scored_on_cbo_projection
from fiscal_model.preset_ids import LABEL_BY_PRESET_ID
from fiscal_model.receipts_timing import GAINS, is_on_gains
from fiscal_model.surtax import create_budget_lab_agi_surtax, create_millionaires_surtax_act
from fiscal_model.validation import cached_default_scorecard
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.core import (
    create_policy_from_score,
    score_built_policy,
    scorer_for,
)
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import SURTAX_VALIDATION_SCENARIOS_COMPARE
from scripts.validation_tables import DIRECTIONS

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
    """Only the tax on gains that people sell early arrives before 2027, at today's rates."""
    act, result = _scored(create_millionaires_surtax_act)
    assert act.first_taxed_year() == 2027
    assert not act.is_active(2026)
    assert act.is_active(2027)
    assert result.years[0] == 2026
    assert result.static_revenue_effect[0] == 0
    assert result.tax_years.response[0] == 0
    early = result.tax_years.early_sales
    assert result.behavioral_offset[0] == pytest.approx(-GAINS.share * early.tax)
    assert early.tax > 0
    assert result.static_revenue_effect[1] > 0


def test_the_first_year_of_the_tax_is_the_first_year_of_the_response():
    """People who can wait to sell do so in 2027, the year the tax starts.

    The loss is set beside the tax on gains alone, because gains are a larger part of the
    highest incomes in 2027 than in 2035.
    """
    act, _ = _scored(create_millionaires_surtax_act)
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=True)
    lost = []
    for year in range(2027, 2036):
        in_year = scorer.surtax_in_year(act, year)
        on_gains = in_year.amount * surtax.share_from_gains(in_year)
        lost.append(act.surtax_response(in_year.amount, year).gains / on_gains)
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
    """The results in ``planning/lanes/REVIEW_incomes_of_each_year.md``, section 9. They were
    -818.1 and -807.7 while the classes followed CBO's kinds of income without its top shares."""
    assert _ten_years(_scored(create_millionaires_surtax_act)[1]) == pytest.approx(-935.6, abs=0.05)
    assert _ten_years(_scored(create_budget_lab_agi_surtax)[1]) == pytest.approx(-926.0, abs=0.05)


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


def test_what_the_page_says_about_the_budget_labs_response(monkeypatch):
    """With the Budget Lab's response in place of its own, the calculator gives $1.59 trillion.

    The analysis names an elasticity of 0.62 for capital gains and none for other income.
    The Budget Lab's public code has a module for it, ``src/behavior/kg/62.R`` in its
    Tax-Simulator repository, read on December 27, 2026: long-term gains change by
    exp(-0.62 / 0.238 x the change in their rate), by the same share in every year.
    """

    def kept(self, bracket, years_since_start):
        added = self._reform_rate(bracket) - bracket.effective_rate
        return 1 - bracket.long_term_share * (1 - math.exp(-0.62 / 0.238 * added))

    monkeypatch.setattr(surtax._GainsUnderSurtax, "_realizations_ratio", kept)
    monkeypatch.setattr(surtax._GainsUnderSurtax, "stock_ratio", lambda self, *_, **__: 1.0)
    _, result = _scored.__wrapped__(create_budget_lab_agi_surtax)
    _, lost_on_gains = result.tax_years.fiscal_years(is_on_gains)
    raised = float(result.static_revenue_effect.sum() - lost_on_gains.sum())
    assert raised == pytest.approx(1_587, abs=0.5)

    said = next(text for text in PUBLIC_LIMITATIONS[PRESET_ID] if "Budget Lab" in text)
    assert "$1.59 trillion" in said
    row = SURTAX_VALIDATION_SCENARIOS_COMPARE["yale2025_agi_surtax_10pp"]
    assert any(f"-${raised:,.0f}B" in text for text in row["limitations"])

    # Above the Budget Lab's own figure, so its response accounts for the whole gap.
    assert raised > 1_500
    words = next(text for _, ids, text in DIRECTIONS if "yale2025_agi_surtax_10pp" in ids)
    assert "accounts for all of the gap to its figure and more" in words


def test_the_methods_document_gives_todays_figures():
    """The section on surtaxes in docs/METHODOLOGY.md, and the rule on fixed thresholds."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    text = " ".join(path.read_text(encoding="utf-8").replace("**", "").split())
    act, result = _scored(create_millionaires_surtax_act)
    taxed = [float(amount) for amount in result.tax_years.static]
    lost = [
        act.surtax_response(amount, int(year))
        for year, amount in zip(result.years, taxed, strict=True)
        if amount
    ]
    gains, other = sum(part.gains for part in lost), sum(part.other_income for part in lost)
    assert f"this part takes ${gains:,.1f}B of the ${sum(taxed):,.1f}B that the tax would" in text
    assert f"It takes another ${other:,.1f}B:" in text
    early = result.tax_years.early_sales.tax
    assert f"brings ${early:.1f}B at today's rates in fiscal 2026 and 2027" in text
    of_the_same_design = -_ten_years(_scored(create_budget_lab_agi_surtax)[1])
    assert f"the calculator has ${of_the_same_design:,.1f}B for the same design" in text


def test_most_of_what_the_2021_surcharge_would_raise_is_lost_to_responses():
    record = KNOWN_SCORES["jct2021_bbba_high_income_surcharge"]
    run = score_built_policy(scorer_for(record), create_policy_from_score(record))
    share = float(run.behavioral_offset.sum() / run.static_revenue_effect.sum())
    assert share > 0.5
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    text = " ".join(path.read_text(encoding="utf-8").split())
    assert f"where the two responses take {share:.0%} of what the calculator says" in text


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
