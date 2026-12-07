"""``POST /score`` custom policies: the base a type names, and the duration.

Two defects, both reproduced against the real scorer (no stubs), because the
dummy scorer the contract tests use cannot tell a corporate base from an
individual one:

* ``policy_type`` of ``corporate_tax`` / ``payroll_tax`` built a plain
  individual-income ``TaxPolicy`` — +1pp at threshold 0 returned -$1,420.3B for
  both, against the corporate module's -$198.9B.
* ``duration_years`` was a no-op: the policy classes honour it only when
  ``sunset`` is set and the API never set it, so 1, 5 and 10 years all scored
  -$116.2B.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import api as api_module


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    """Each test here posts several scores, and the API's per-minute limiter is
    process-wide: without a reset, this file used up the budget of the API
    tests that run after it once the capital-gains cases were added."""
    from fiscal_model.api_security import reset_limiter

    reset_limiter()
    yield
    reset_limiter()


def _client() -> TestClient:
    return TestClient(api_module.app)


def _score(**overrides):
    body = {"rate_change": 0.01, "income_threshold": 0, **overrides}
    return _client().post("/score", json=body)


# ---------------------------------------------------------------------------
# 1. policy_type is priced on the base it names
# ---------------------------------------------------------------------------


def test_corporate_tax_is_scored_by_the_corporate_module():
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.corporate import CorporateTaxPolicy
    from fiscal_model.policies import PolicyType
    from fiscal_model.scoring import FiscalPolicyScorer

    response = _score(policy_type="corporate_tax")
    assert response.status_code == 200, response.text
    corporate = response.json()

    # The same answer the corporate module gives when called directly.
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=True)
    direct = scorer.score_policy(
        CorporateTaxPolicy(
            name="direct",
            description="direct",
            policy_type=PolicyType.CORPORATE_TAX,
            rate_change=0.01,
            start_year=APP_DEFAULT_START_YEAR,
        ),
        dynamic=False,
    )
    assert corporate["ten_year_deficit_impact"] == pytest.approx(
        float(direct.final_deficit_effect.sum())
    )

    # ...and not the individual income-tax answer it used to give.
    individual = _score(policy_type="income_tax").json()
    # -1284.99 before lane B2a aged the base on CBO's taxable-income path, and
    # -1317.00 before lane SSG's bracket-specific behavioural weight.
    assert individual["ten_year_deficit_impact"] == pytest.approx(-1375.35, abs=1.0)
    assert abs(corporate["ten_year_deficit_impact"]) < 0.25 * abs(
        individual["ten_year_deficit_impact"]
    )
    assert corporate["ten_year_deficit_impact"] < 0  # a rate rise cuts the deficit


def test_corporate_tax_names_the_corporate_class_and_withholds_its_range():
    """The accuracy context is the corporate class's, not 'no band: neither'.

    The corporate rows are one reform design, so the band gate
    (planning/lanes/NICHE_C_band_gate.md) withholds the range and says why.
    """
    credibility = _score(policy_type="corporate_tax").json()["credibility"]
    assert credibility["band_eligible"] is False
    assert credibility["no_band_reason_code"] == "too_few_designs"
    assert credibility["withheld_class"] == "corporate"
    assert credibility["withheld_class_rows"] > 0
    assert credibility["uncertainty_low"] is None
    assert credibility["uncertainty_high"] is None


def test_corporate_tax_rejects_an_income_threshold():
    response = _score(policy_type="corporate_tax", income_threshold=400000)
    assert response.status_code == 400
    assert "income_threshold" in response.json()["detail"]


def test_payroll_tax_is_rejected_not_scored_on_the_wrong_base():
    response = _score(policy_type="payroll_tax")
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "payroll_tax" in detail
    assert "not supported" in detail


def test_capital_gains_tax_is_scored_as_the_benchmark_rows_are():
    """Built as ``create_capital_gains_policy_from_score`` builds the seven
    pre-registered capital-gains rows, so +2 points for everyone is CBO
    Option 47's design and carries that class's band."""
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.policies import CapitalGainsPolicy, PolicyType
    from fiscal_model.scoring import FiscalPolicyScorer

    response = _score(policy_type="capital_gains_tax", rate_change=0.02)
    assert response.status_code == 200, response.text
    payload = response.json()
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=True)
    direct = scorer.score_policy(
        CapitalGainsPolicy(
            name="direct",
            description="direct",
            policy_type=PolicyType.CAPITAL_GAINS_TAX,
            rate_change=0.02,
            affected_income_threshold=0,
            baseline_capital_gains_rate=0.0,
            baseline_realizations_billions=0.0,
            start_year=APP_DEFAULT_START_YEAR,
        ),
        dynamic=False,
    )
    assert payload["ten_year_deficit_impact"] == pytest.approx(
        float(direct.final_deficit_effect.sum())
    )
    assert payload["ten_year_deficit_impact"] < 0
    assert payload["credibility"]["policy_class"] == "capital_gains"


def test_realization_elasticity_moves_only_the_capital_gains_response():
    """Tailor's elasticity control: omitted, the score is the module's frozen 0.72;
    sent, a weaker response raises more from a large increase at the top, and the
    field is refused for any other policy type rather than silently ignored."""
    base = dict(policy_type="capital_gains_tax", rate_change=0.092, income_threshold=1_000_000)
    default = _score(**base).json()["ten_year_deficit_impact"]
    same = _score(**base, realization_elasticity=0.72).json()["ten_year_deficit_impact"]
    weak = _score(**base, realization_elasticity=0.3).json()["ten_year_deficit_impact"]
    assert abs(default - same) < 1e-6
    assert weak < default - 100  # more revenue (a larger deficit reduction)
    refused = _score(policy_type="income_tax", rate_change=0.01, income_threshold=400_000, realization_elasticity=0.3)
    assert refused.status_code == 400
    assert "capital_gains_tax" in refused.json()["detail"]


def test_a_capital_gains_cut_below_zero_says_which_rate():
    response = _score(policy_type="capital_gains_tax", rate_change=-0.05)
    assert response.status_code == 400
    assert "cannot go below zero" in response.json()["detail"]


# ---------------------------------------------------------------------------
# 2. duration_years changes the score
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "extra",
    [
        {"policy_type": "income_tax", "income_threshold": 400000},
        {"policy_type": "corporate_tax", "income_threshold": 0},
        {"policy_type": "capital_gains_tax", "income_threshold": 0},
    ],
    ids=["income_tax", "corporate_tax", "capital_gains_tax"],
)
def test_duration_years_changes_the_total_monotonically(extra):
    totals = {}
    for duration in (1, 5, 10):
        response = _score(duration_years=duration, **extra)
        assert response.status_code == 200, response.text
        payload = response.json()
        totals[duration] = payload["ten_year_deficit_impact"]

        # Per-year rows beyond the duration are zero; inside it they are not.
        rows = payload["year_by_year"]
        assert len(rows) == 10
        for index, row in enumerate(rows):
            if index < duration:
                assert row["final_effect"] != 0.0
            else:
                assert row["final_effect"] == 0.0
                assert row["revenue_effect"] == 0.0
                assert row["behavioral_offset"] == 0.0

    # A revenue raiser's deficit effect gets more negative the longer it runs.
    assert totals[1] > totals[5] > totals[10]
    if extra["policy_type"] == "capital_gains_tax":
        # A one-year rise in the gains rate is a deficit increase: the
        # transitory elasticity is a retiming response, so holders defer sales
        # past a rate they know is temporary. That is the module working.
        assert totals[10] < 0
    else:
        assert totals[1] < 0


def test_a_duration_at_or_beyond_the_window_is_the_default_score():
    default = _score(income_threshold=400000).json()["ten_year_deficit_impact"]
    for duration in (10, 11, 30):
        got = _score(income_threshold=400000, duration_years=duration).json()
        assert got["ten_year_deficit_impact"] == pytest.approx(default)
