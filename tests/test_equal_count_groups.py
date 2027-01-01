"""Quintiles and deciles on the site hold equal counts (6 Dec 2026 review, finding 2.2).

The engine's fixed-dollar "quintiles" (cut at $35K/$65K/$105K/$170K) put 35-39%
of returns in the "Lowest Quintile" and about 12% in the "Top Quintile". The
site's who-pays tables now ask for ``equal_count=True``; the gated benchmarks
keep the fixed thresholds they were registered on.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from fiscal_model.data.irs_soi import TaxBracketData
from fiscal_model.distribution_core import IncomeGroupType
from fiscal_model.distribution_grouping import (
    create_groups_from_microdata,
    equal_count_thresholds_from_brackets,
    equal_count_thresholds_from_microdata,
    generate_synthetic_brackets,
    get_group_thresholds,
)


def test_microdata_quintiles_hold_equal_weighted_counts():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {"agi": rng.lognormal(11, 1, 5_000) - 2_000, "weight": rng.uniform(500, 1500, 5_000)}
    )
    thresholds = equal_count_thresholds_from_microdata(frame, IncomeGroupType.QUINTILE)
    assert [t[0] for t in thresholds] == [t[0] for t in get_group_thresholds(IncomeGroupType.QUINTILE)]
    assert thresholds[0][1] == frame["agi"].min()  # negative AGI sits in the bottom group
    groups = create_groups_from_microdata(frame, IncomeGroupType.QUINTILE, thresholds)
    shares = np.array([g.num_returns for g in groups]) / frame["weight"].sum()
    assert np.allclose(shares, 0.2, atol=0.005)


def test_bracket_deciles_hold_equal_returns():
    brackets = generate_synthetic_brackets(2022)
    thresholds = equal_count_thresholds_from_brackets(brackets, IncomeGroupType.DECILE)
    from fiscal_model.distribution_grouping import aggregate_brackets_into_groups

    total = sum(b.num_returns for b in brackets)
    groups = aggregate_brackets_into_groups(brackets, thresholds, total)
    shares = np.array([g.num_returns for g in groups]) / total
    assert np.allclose(shares, 0.1, atol=0.01), shares


def test_a_cut_in_the_open_top_bracket_lands_on_its_floor():
    brackets = [
        TaxBracketData(year=2022, agi_floor=0, agi_ceiling=10, num_returns=10, total_agi=1, taxable_income=1, total_tax=0),
        TaxBracketData(year=2022, agi_floor=10, agi_ceiling=None, num_returns=90, total_agi=1, taxable_income=1, total_tax=0),
    ]
    thresholds = equal_count_thresholds_from_brackets(brackets, IncomeGroupType.QUINTILE)
    assert thresholds[1][1] == 10.0


def _site_table(preset_id: str) -> dict:
    """The table the site shows on one proposal's page."""
    import api
    from fiscal_model.preset_ids import resolve_preset
    from fiscal_model.result_views import distribution_view

    policy, use_real_data = api._build_preset_policy(resolve_preset(preset_id))
    scorer = api.FiscalPolicyScorer(
        start_year=api.APP_DEFAULT_START_YEAR, use_real_data=use_real_data
    )
    return distribution_view(policy, scorer.score_policy(policy, dynamic=False))


@pytest.mark.parametrize("preset_id", ["top-rate-39-6", "niit-expand"])
def test_the_exported_quintiles_are_fifths(preset_id):
    view = _site_table(preset_id)
    quintile = view["groupings"]["quintile"]
    assert quintile["equal_count"] is True
    counts = np.array([g["returns_millions"] for g in quintile["groups"]])
    assert np.allclose(counts / counts.sum(), 0.2, atol=0.01)
    assert view["groupings"]["jct_dollar"]["equal_count"] is False


def test_the_bracket_method_reports_no_paying_more_count():
    """No page rests on it since January 2027. The package still gives its tables."""
    from fiscal_model.distribution import DistributionalEngine
    from fiscal_model.result_views import _grouping_view
    from fiscal_model.tax_expenditures import create_cap_employer_health_exclusion

    policy = create_cap_employer_health_exclusion()
    analysis = DistributionalEngine(data_year=2022).analyze_policy(
        policy, group_type=IncomeGroupType.QUINTILE
    )
    quintile = _grouping_view(policy, analysis, None, None, 2022)
    assert quintile["engine"] == "synthetic"
    assert quintile["counts_measured"] is False
    assert all(g["pct_with_increase"] is None for g in quintile["groups"])
