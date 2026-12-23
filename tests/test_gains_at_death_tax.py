"""A tax on gains at death that changes no rate, against figures fixed in advance.

``planning/lanes/REVIEW_typed_in_pages.md`` wrote these down. The page used to
repeat an annual amount from ``tax_expenditures.py``. It is now the capital gains
engine's own answer, on the inputs the engine already had.
"""

from __future__ import annotations

import pytest

from fiscal_model.policies import CapitalGainsPolicy, PolicyType, create_gains_at_death_tax
from fiscal_model.scoring import FiscalPolicyScorer


def _score(policy: CapitalGainsPolicy, *, use_real_data: bool = False):
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=use_real_data)
    return scorer.score_policy(policy, dynamic=False)


def test_the_page_matches_the_pre_registration():
    result = _score(create_gains_at_death_tax())
    expected = [-27.4, -29.2, -31.1, -33.1, -35.2, -37.4, -39.7, -42.2, -44.9, -47.8]
    assert list(result.final_deficit_effect) == pytest.approx(expected, abs=0.06)
    assert result.total_10_year_cost == pytest.approx(-368.0, abs=0.1)


@pytest.mark.parametrize(
    ("design", "total"),
    [
        ({"start_year": 2027}, -391.6),
        ({"exemption": 1_000_000.0}, -132.6),
        ({"exemption": 5_000_000.0}, -51.8),
    ],
)
def test_the_other_registered_designs(design, total):
    policy = create_gains_at_death_tax(**design)
    assert _score(policy).total_10_year_cost == pytest.approx(total, abs=0.1)


def test_nothing_realized_in_life_is_priced():
    """No rate changes, so the realizations base and its elasticities are not read."""
    policy = create_gains_at_death_tax()
    assert policy.leaves_rates_alone
    assert policy.get_brackets(use_real_data=False) == []
    result = _score(policy)
    assert float(result.behavioral_offset.sum()) == 0.0
    assert _score(policy, use_real_data=True).total_10_year_cost == pytest.approx(
        result.total_10_year_cost
    )
    other = create_gains_at_death_tax()
    other.persistent_elasticity = 0.1
    other.transitory_elasticity = 0.0
    other.elasticity_reference_rate = 0.3
    assert _score(other).total_10_year_cost == pytest.approx(result.total_10_year_cost)


@pytest.mark.parametrize("change", [{"rate_change": 0.02}, {"new_rate": 0.30}])
def test_a_rate_change_still_needs_a_base(change):
    policy = CapitalGainsPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        start_year=2026,
        **change,
    )
    assert not policy.leaves_rates_alone
    with pytest.raises(ValueError, match="baseline_realizations_billions must be > 0"):
        policy.get_brackets(use_real_data=False)
