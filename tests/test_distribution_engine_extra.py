"""
Focused tests for lower-coverage distribution engine branches.
"""

from __future__ import annotations

import pandas as pd
import pytest

import fiscal_model.microsim.engine as microsim_engine
from fiscal_model import distribution_engine
from fiscal_model.distribution import DistributionalEngine, IncomeGroup, IncomeGroupType
from fiscal_model.distribution_laws import MicrosimLaw
from fiscal_model.edition import on_edition
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.result_views import distribution_view
from fiscal_model.scoring import FiscalPolicyScorer


def test_brackets_fall_back_to_synthetic_when_irs_year_missing(monkeypatch):
    engine = DistributionalEngine(data_year=2099)

    monkeypatch.setattr(
        engine.irs_data,
        "get_bracket_distribution",
        lambda year: (_ for _ in ()).throw(FileNotFoundError(f"missing {year}")),
    )

    groups = engine.create_income_groups(IncomeGroupType.QUINTILE)

    assert len(groups) == 5
    assert engine.total_returns > 0
    assert engine.brackets


def test_analyze_policy_microsim_handles_empty_groups_and_weighted_changes(monkeypatch):
    engine = DistributionalEngine(data_year=2022)
    policy = TaxPolicy(
        name="Microsim Test",
        description="Microsim branch coverage",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=0,
    )
    microdata = pd.DataFrame(
        {
            "agi": [2_000_000.0, 4_000_000.0],
            "weight": [1.0, 2.0],
            "married": [0, 0],
        }
    )
    groups = [
        IncomeGroup(name="Empty Group", floor=0, ceiling=100_000, num_returns=0),
        IncomeGroup(name="All Filers", floor=0, ceiling=None, num_returns=2),
    ]

    class _DummyMicroTaxCalculator:
        def __init__(self, year: int):
            self.year = year

        def calculate(self, pop: pd.DataFrame) -> pd.DataFrame:
            result = pop.copy()
            result["final_tax"] = [200_000.0, 500_000.0]
            return result

        def apply_reform(self, pop: pd.DataFrame, reforms: dict) -> pd.DataFrame:
            if not reforms:
                return self.calculate(pop)
            result = pop.copy()
            result["final_tax"] = [700_000.0, 1_200_000.0]
            return result

    monkeypatch.setattr(microsim_engine, "MicroTaxCalculator", _DummyMicroTaxCalculator)
    monkeypatch.setattr(
        "fiscal_model.distribution_engine.policy_to_microsim_law",
        lambda policy, year: MicrosimLaw(reform={"year": year, "policy": policy.name}),
    )
    monkeypatch.setattr(
        "fiscal_model.distribution_engine.create_groups_from_microdata",
        lambda merged, group_type: groups,
    )

    result = engine.analyze_policy_microsim(
        policy=policy,
        microdata=microdata,
        group_type=IncomeGroupType.QUINTILE,
        year=2026,
    )

    assert result.year == 2026
    assert result.engine == "microsim"
    assert result.total_tax_change == pytest.approx(0.0019)
    assert result.total_affected_returns == 2
    assert result.results[0].pct_unchanged == 100.0
    assert result.results[1].pct_with_increase == 100.0
    assert result.results[1].share_of_total_change == pytest.approx(1.0)


def test_analyze_policy_prefer_microsim_false_forces_synthetic():
    engine = DistributionalEngine(data_year=2022)
    policy = TaxPolicy(
        name="Synthetic Force",
        description="Force bracket path",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=400_000,
        ordinary_income_base=True,
    )
    result = engine.analyze_policy(
        policy, group_type=IncomeGroupType.QUINTILE, prefer_microsim=False
    )
    assert result.engine == "synthetic"
    assert len(result.results) == 5


def _two_points_above(threshold: float) -> TaxPolicy:
    return TaxPolicy(
        name="Two points",
        description="A change typed into Tailor",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=threshold,
        start_year=2026,
    )


@pytest.fixture
def worked_out(monkeypatch):
    """The questions for which every family's tax was worked out under two laws."""
    asked = []
    work_out = distribution_engine.tax_changes_by_record

    def recording(policy, year=None, microdata=None):
        asked.append((policy.rate_change, year))
        return work_out(policy, year, microdata)

    monkeypatch.setattr(distribution_engine, "tax_changes_by_record", recording)
    return asked


def test_a_page_works_out_the_tax_of_each_family_once(worked_out):
    policy = _two_points_above(400_000)
    result = FiscalPolicyScorer(start_year=2026, use_real_data=True).score_policy(policy)

    together = distribution_view(policy, result)["groupings"]

    assert len(together) == 3
    assert worked_out == [(0.02, 2026)]

    class Forgetful(DistributionalEngine):
        def analyze_policy(self, *args, **kwargs):
            self._last_changes = None
            return super().analyze_policy(*args, **kwargs)

    assert distribution_view(policy, result, Forgetful(data_year=2022))["groupings"] == together
    assert len(worked_out) == 4


def test_kept_results_answer_only_the_question_they_were_made_for(worked_out):
    engine = DistributionalEngine(data_year=2022)
    policy = _two_points_above(400_000)
    first = engine.analyze_policy(policy, year=2026).total_tax_change
    assert engine.analyze_policy(policy, year=2026).total_tax_change == first
    assert len(worked_out) == 1

    engine.analyze_policy(policy, year=2027)
    engine.analyze_policy(_two_points_above(400_000), year=2027)
    with on_edition("cbo_jan_2025"):
        engine.analyze_policy(policy, year=2027)
    assert len(worked_out) == 4

    policy.rate_change = 0.04
    assert engine.analyze_policy(policy, year=2026).total_tax_change > first * 1.9
    assert worked_out[-1] == (0.04, 2026)
