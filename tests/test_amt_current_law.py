"""Repealing the individual AMT on today's law (lane REVIEW-todays-law)."""

from __future__ import annotations

import pytest

from fiscal_model import cbo_income_detail
from fiscal_model.amt import (
    AMT_MODE_CURRENT_LAW,
    AMT_PROJECTION_SERIES,
    AMTPolicy,
    AMTType,
    create_extend_tcja_amt_relief,
    create_repeal_corporate_amt,
    create_repeal_individual_amt,
    estimate_amt_revenue,
)
from fiscal_model.edition import current_edition
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _repeal(start_year: int = 2026) -> AMTPolicy:
    return create_repeal_individual_amt(start_year=start_year, mode=AMT_MODE_CURRENT_LAW)


def _score(policy: AMTPolicy):
    return FiscalPolicyScorer(
        start_year=policy.start_year, use_real_data=False
    ).score_policy(policy, dynamic=False)


#: By tax year they are 73.1 and 74.6. The ten fiscal years miss the late 70% of the last
#: one (planning/lanes/REVIEW_income_tax_timing.md).
@pytest.mark.parametrize(("start_year", "expected"), [(2026, 67.4), (2027, 68.7)])
def test_scores_match_the_pre_registration(start_year, expected):
    assert _score(_repeal(start_year)).total_10_year_cost == pytest.approx(expected, abs=0.1)


def test_repeal_loses_exactly_what_cbo_projects():
    result = _score(_repeal())
    printed = cbo_income_detail.series(current_edition(), AMT_PROJECTION_SERIES)
    by_year = dict(zip(result.years, -result.tax_year_revenue_effect, strict=True))
    assert by_year == pytest.approx({year: printed[year] for year in range(2026, 2036)})
    # No response is taken off the loss: a repeal cannot lose more than the tax raises.
    assert float(result.behavioral_offset.sum()) == 0.0


def test_the_summary_helper_agrees_with_the_engine():
    summary = estimate_amt_revenue(_repeal())
    in_engine = float(_score(_repeal()).tax_year_revenue_effect.sum())
    assert summary["net_effect"] == pytest.approx(in_engine)


def test_the_mode_reads_no_fitted_annual():
    assert _repeal().annual_revenue_change_billions is None


def test_years_cbo_does_not_project_are_refused():
    with pytest.raises(ValueError, match="does not cover 2040"):
        _repeal().current_law_effect(2040)


def test_only_a_full_repeal_is_priced():
    with pytest.raises(ValueError, match="prices a full repeal only"):
        create_extend_tcja_amt_relief(mode=AMT_MODE_CURRENT_LAW)
    with pytest.raises(ValueError, match="prices a full repeal only"):
        AMTPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.INCOME_TAX,
            amt_type=AMTType.CORPORATE,
            mode=AMT_MODE_CURRENT_LAW,
        )


def test_the_default_mode_is_unchanged():
    """The older comparison, and what Tailor and the bill tracker build."""
    repeal = create_repeal_individual_amt(start_year=2026)
    assert not repeal.scores_by_year()
    assert _score(repeal).total_10_year_cost == pytest.approx(450.9, abs=0.1)


def test_the_corporate_repeal_has_no_other_mode():
    assert create_repeal_corporate_amt().mode == AMT_MODE_CURRENT_LAW
