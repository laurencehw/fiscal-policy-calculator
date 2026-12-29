"""``POST /score/tariff`` — bounds, the sanity check, honest flags, error codes.

Reproduced before the fix: ``import_base_billions=1e12`` scored without a
bounds check; ``target_country`` was accepted and ignored (it has worked since
27 December 2026, when the module began to hold imports by country);
``include_retaliation`` / ``include_consumer_cost`` changed only the echoed
summary while the response implied otherwise; and every failure, including
a model bug, came back as a 400.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

import api as api_module
from fiscal_model.edition import live_first_year
from fiscal_model.tariff_model import load_flows
from fiscal_model.trade import create_all_imports_2_points

_ALL_IMPORTS = float(load_flows().imports.sum())


def _client() -> TestClient:
    return TestClient(api_module.app)


def _post(**overrides):
    return _client().post("/score/tariff", json={"tariff_rate": 0.1, **overrides})


def test_import_base_is_bounded():
    for value in (1e12, 1e308, 20_001):
        response = _post(import_base_billions=value)
        assert response.status_code == 422, value
    assert _post(import_base_billions=20_000).status_code == 200
    assert _post().status_code == 200  # every import, by default


def test_the_country_moves_the_score_and_an_unknown_one_is_rejected():
    everyone = _post().json()["ten_year_deficit_impact"]
    assert _post(target_country=None).json()["ten_year_deficit_impact"] == everyone
    china = _post(target_country="China").json()["ten_year_deficit_impact"]
    assert everyone < china < 0
    for value in ("Atlantis", "china", ""):
        response = _post(target_country=value)
        assert response.status_code == 422, value
        assert "no country called" in response.text


def test_a_base_narrows_the_tariff_in_proportion():
    whole = _post().json()
    half = _post(import_base_billions=_ALL_IMPORTS / 2).json()
    assert half["ten_year_deficit_impact"] == pytest.approx(
        whole["ten_year_deficit_impact"] / 2
    )
    assert half["trade_summary"]["gross_revenue"] == pytest.approx(
        whole["trade_summary"]["gross_revenue"] / 2
    )


def test_two_points_on_every_import_is_the_page_for_it():
    page = create_all_imports_2_points()
    page.start_year = live_first_year()
    score = _post(tariff_rate=0.02)
    assert score.json()["ten_year_deficit_impact"] == pytest.approx(
        -page.trade_summary()["net_revenue"]
    )


def test_the_flags_do_not_move_the_headline_and_the_response_says_so():
    full = _post().json()
    no_retaliation = _post(include_retaliation=False).json()
    no_consumer = _post(include_consumer_cost=False).json()
    neither = _post(include_retaliation=False, include_consumer_cost=False).json()

    for payload in (full, no_retaliation, no_consumer, neither):
        assert payload["headline_basis"] == "conventional"
        assert "include_retaliation" in payload["headline_note"]
        assert payload["ten_year_deficit_impact"] == pytest.approx(
            full["ten_year_deficit_impact"]
        )
        assert payload["uncertainty_range"] == full["uncertainty_range"]

    # What the flags do change is the reported column.
    assert full["trade_summary"]["retaliation_cost"] > 0
    assert no_retaliation["trade_summary"]["retaliation_cost"] == 0
    assert full["trade_summary"]["consumer_cost"] > 0
    assert no_consumer["trade_summary"]["consumer_cost"] == 0


class _ScorerReturning:
    """A scorer whose result is whatever the test hands it."""

    result: object = None
    error: Exception | None = None

    def __init__(self, *args, **kwargs) -> None:
        del args, kwargs

    def score_policy(self, policy, dynamic=False):
        del policy, dynamic
        if type(self).error is not None:
            raise type(self).error
        return type(self).result


def _result(values):
    arr = np.asarray(values, dtype=float)
    return SimpleNamespace(
        years=np.arange(2026, 2026 + arr.size),
        final_deficit_effect=arr,
        low_estimate=arr,
        high_estimate=arr,
    )


@pytest.fixture
def stub_scorer(monkeypatch):
    _ScorerReturning.result = None
    _ScorerReturning.error = None
    monkeypatch.setattr(api_module, "FiscalPolicyScorer", _ScorerReturning)
    return _ScorerReturning


def test_an_implausible_result_is_an_error_not_a_200(stub_scorer):
    stub_scorer.result = _result([-5e5] * 10)  # $500T a year
    response = _post()
    assert response.status_code == 400
    assert "plausible" in response.json()["detail"]


def test_a_non_finite_result_is_an_error_not_a_200(stub_scorer):
    stub_scorer.result = _result([float("nan")] * 10)
    assert _post().status_code == 400


def test_a_value_error_is_a_400(stub_scorer):
    stub_scorer.error = ValueError("bad input")
    response = _post()
    assert response.status_code == 400
    assert response.json()["detail"] == "bad input"


def test_an_unexpected_failure_is_a_500_without_leaking_the_message(stub_scorer):
    stub_scorer.error = RuntimeError("secret internals")
    response = _post()
    assert response.status_code == 500
    assert "secret internals" not in response.text
