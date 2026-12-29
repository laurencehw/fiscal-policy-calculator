"""A tax on gains at death that changes no rate, against figures fixed in advance.

``planning/lanes/REVIEW_typed_in_pages.md`` wrote these down. The page used to
repeat an annual amount from ``tax_expenditures.py``. It is now the capital gains
engine's own answer, on the inputs the engine already had.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.policies import CapitalGainsPolicy, PolicyType, create_gains_at_death_tax
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.core import validate_policy
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS


def _score(policy: CapitalGainsPolicy, *, use_real_data: bool = False):
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=use_real_data)
    return scorer.score_policy(policy, dynamic=False)


def _by_tax_year(result) -> np.ndarray:
    """The tax on the deaths of each year, before it is put in fiscal years."""
    return result.tax_years.response - result.tax_years.static


def test_the_page_matches_the_pre_registration():
    """The amounts by year of death are the registered ones. The tax is due with the
    last income tax return, in April of the next year, so none of it arrives in the
    fiscal year of the same number (``REVIEW_income_tax_timing.md``)."""
    result = _score(create_gains_at_death_tax())
    expected = [-27.4, -29.2, -31.1, -33.1, -35.2, -37.4, -39.7, -42.2, -44.9, -47.8]
    by_death = _by_tax_year(result)
    assert list(by_death) == pytest.approx(expected, abs=0.06)
    assert result.final_deficit_effect[0] == 0.0
    assert list(result.final_deficit_effect[1:]) == pytest.approx(list(by_death[:-1]))
    assert result.total_10_year_cost == pytest.approx(-320.1, abs=0.1)


@pytest.mark.parametrize(
    ("design", "by_death", "total"),
    [
        ({"start_year": 2027}, -391.6, -340.6),
        ({"exemption": 1_000_000.0}, -132.6, -113.6),
        ({"exemption": 5_000_000.0}, -51.8, -44.5),
    ],
)
def test_the_other_registered_designs(design, by_death, total):
    result = _score(create_gains_at_death_tax(**design))
    assert float(_by_tax_year(result).sum()) == pytest.approx(by_death, abs=0.1)
    assert result.total_10_year_cost == pytest.approx(total, abs=0.1)


def _tax_at_todays_rates(year: int) -> float:
    """Income tax on all gains held at death in one year, before anything is left out."""
    source = create_gains_at_death_tax()._baseline_source()
    return sum(
        gain * people.decedents_per_year * source.statutory_rate_on_gain(gain) / 1e9
        for people in source.decedent_classes(year)
        if (gain := people.gains_per_decedent_dollars) > 0
    )


def test_the_figures_the_page_quotes_beside_the_score():
    limits = " ".join(PUBLIC_LIMITATIONS["step-up-basis-eliminate"])
    assert f"The calculator has ${_tax_at_todays_rates(2026):.1f} billion" in limits
    # CBO's figure for the same years.
    ours = _score(create_gains_at_death_tax(start_year=2027)).total_10_year_cost
    assert -757.5 / ours == pytest.approx(2.22, abs=0.01)
    assert "more than twice the calculator's on the same years" in limits

    description = PRESET_POLICIES[resolve_preset("step-up-basis-eliminate")]["description"]
    exempt = _score(create_gains_at_death_tax(exemption=1_000_000.0)).total_10_year_cost
    assert f"the calculator's figure would be about \\${-exempt:.0f}B" in description


def test_the_option_check_on_the_same_design():
    """December 2024's Option 51 runs the same engine, on its own years and baseline.

    It was -345.93 while a year's tax counted in the fiscal year of the deaths."""
    row = validate_policy(KNOWN_SCORES["cbo_opt51_gains_at_death"])
    assert row is not None
    assert row.model_10yr == pytest.approx(-301.01, abs=0.01)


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
