"""A rate that few people pay changes the hours worked by few people.

The older library engine once lowered everybody's work for a higher rate that reached only
the top. Lane R9 found it (``planning/lanes/R9_economic_model_supply_weighting.md``) and
weighted the response by the share of income above the threshold. That engine is gone since
December 2026. The view with economic feedback works out each household's own rate on the
household file, and this file holds it to the same rule.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest

from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy
from fiscal_model.dynamic_view import run_dynamic_view
from fiscal_model.household_response import Response, respond

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")
#: First year of the ten they are for.
FIRST_YEAR = 2026
THRESHOLDS = (0, 50_000, 100_000, 400_000, 1_000_000)


def _tax(rate: float, threshold: float, policy_type=PolicyType.INCOME_TAX) -> TaxPolicy:
    return TaxPolicy(
        name="t",
        description="t",
        policy_type=policy_type,
        rate_change=rate,
        affected_income_threshold=threshold,
        start_year=FIRST_YEAR,
    )


def _response(policy: TaxPolicy) -> Response:
    years = list(range(FIRST_YEAR, FIRST_YEAR + 10))
    return respond(policy, np.full(10, -100.0), np.zeros(10), years, "cbo_feb_2026")


def test_the_higher_the_threshold_the_less_work_changes():
    """A rise of 2.6 points. In percent of all hours worked, once people have adjusted."""
    changes = [_response(_tax(0.026, threshold)).hours[-1] for threshold in THRESHOLDS]
    assert all(lower < higher < 0 for lower, higher in pairwise(changes))
    assert changes == pytest.approx([-0.698, -0.572, -0.440, -0.156, -0.083], abs=0.002)


def test_a_cut_for_everybody_raises_work_a_little_less_than_a_rise_lowers_it():
    """After a cut more families owe the minimum tax, which has rates of its own, so they keep
    no more of what they earn on top. Without that tax the two would be -0.700 and +0.701."""
    rise, cut = (_response(_tax(rate, 0)).hours[-1] for rate in (0.026, -0.026))
    assert (rise, cut) == pytest.approx((-0.698, 0.661), abs=0.002)


@pytest.mark.parametrize(
    "policy_type",
    [PolicyType.CORPORATE_TAX, PolicyType.CAPITAL_GAINS_TAX, PolicyType.ESTATE_TAX],
)
def test_a_rate_on_capital_is_not_a_rate_on_pay(policy_type):
    found = _response(_tax(0.07, 0, policy_type))
    assert found.work == "not_counted"
    assert not found.hours.any()


def test_the_feedback_of_a_rate_that_few_people_pay_is_smaller():
    """The whole view, where a smaller score alone would also make the feedback smaller."""
    scorer = FiscalPolicyScorer(start_year=FIRST_YEAR)
    views = []
    for threshold in (0, 400_000):
        policy = _tax(0.026, threshold)
        views.append(run_dynamic_view(policy, scorer.score_policy(policy))[0])
    everybody, few = views
    assert everybody.feedback < few.feedback < 0
    assert few.conventional == pytest.approx(-513.4, abs=0.1)
