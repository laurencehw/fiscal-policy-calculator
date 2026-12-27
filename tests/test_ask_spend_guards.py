"""Guards against running up Ask's bill: the monthly cap, caps that cannot be
switched off by a bad value, and no per-instance ledger on a serverless host."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
import requests

from fiscal_model.assistant.rate_limit import (
    RateLimitConfig,
    RateLimiter,
    budget_allows,
    running_serverless,
)
from fiscal_model.assistant.shared_ledger import SharedLedger
from tests.test_ask_input_caps_and_reservation import _FakeRedis as FakeRedis

_SERVERLESS = ("VERCEL", "AWS_LAMBDA_FUNCTION_NAME", "K_SERVICE", "FUNCTIONS_WORKER_RUNTIME")


@pytest.fixture(autouse=True)
def _not_serverless(monkeypatch):
    for name in _SERVERLESS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("ASSISTANT_ALLOW_LOCAL_LEDGER", raising=False)


@pytest.fixture
def redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(requests, "post", fake.post)
    return fake


def _limiter(tmp_path, shared=None, **config):
    return RateLimiter(RateLimitConfig(**config), db_path=tmp_path / "usage.db", shared=shared)


def _earlier_this_month(limiter: RateLimiter, cost: float) -> None:
    """Book ``cost`` on another day of the current month, straight into sqlite."""
    today = datetime.now(timezone.utc).date()
    other = today.replace(day=1 if today.day != 1 else 2)
    conn = limiter._connect()
    conn.execute(
        "INSERT INTO assistant_events (ts_utc, day_utc, session_id, role, cost_usd) "
        "VALUES (?, ?, 'old', 'assistant', ?)",
        (f"{other.isoformat()}T12:00:00+00:00", other.isoformat(), cost),
    )
    conn.commit()
    conn.close()


# ---- the monthly cap -------------------------------------------------------


def test_monthly_cap_refuses_a_turn_when_the_day_still_has_room(tmp_path):
    limiter = _limiter(tmp_path, daily_cost_cap_usd=5.0, monthly_cost_cap_usd=10.0)
    _earlier_this_month(limiter, 9.95)
    decision = limiter.reserve_turn(session_id="s", session_message_count=0)
    assert not decision.allowed
    assert "month" in decision.reason
    assert decision.month_spend_usd == pytest.approx(9.95)
    checked = limiter.check(session_id="s", session_message_count=0, last_message_ts=None)
    assert checked.allowed  # 9.95 < 10: check() reads spend only, without the estimate
    _earlier_this_month(limiter, 0.10)
    checked = limiter.check(session_id="s", session_message_count=0, last_message_ts=None)
    assert not checked.allowed and "month" in checked.reason
    assert not budget_allows(limiter)


def test_monthly_cap_leaves_a_turn_that_fits(tmp_path):
    limiter = _limiter(tmp_path, monthly_cost_cap_usd=10.0)
    _earlier_this_month(limiter, 3.0)
    decision = limiter.reserve_turn(session_id="s", session_message_count=0)
    assert decision.allowed and decision.reservation is not None
    assert limiter.month_spend_usd() == pytest.approx(3.10)
    assert budget_allows(limiter)


def test_last_month_does_not_count(tmp_path):
    limiter = _limiter(tmp_path, monthly_cost_cap_usd=1.0)
    conn = limiter._connect()
    conn.execute(
        "INSERT INTO assistant_events (ts_utc, day_utc, session_id, role, cost_usd) "
        "VALUES ('2000-01-31T12:00:00+00:00', '2000-01-31', 'old', 'assistant', 50.0)"
    )
    conn.commit()
    conn.close()
    assert limiter.month_spend_usd() == 0.0
    assert limiter.reserve_turn(session_id="s", session_message_count=0).allowed


def test_shared_ledger_keeps_the_month_across_instances(redis, tmp_path):
    ledger = SharedLedger("https://example.upstash.io", "secret")
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    a = _limiter(tmp_path / "a", ledger, daily_cost_cap_usd=100.0, monthly_cost_cap_usd=1.0)
    b = _limiter(tmp_path / "b", ledger, daily_cost_cap_usd=100.0, monthly_cost_cap_usd=1.0)
    a.record_turn(session_id="s1", role="assistant", usage_dict={"cost_usd": 0.95})
    assert b.month_spend_usd() == pytest.approx(0.95)
    refused = b.reserve_turn(session_id="s2", session_message_count=0)
    assert not refused.allowed and "month" in refused.reason
    # The refused estimate was taken back off both counters.
    assert ledger.spend_usd(datetime.now(timezone.utc).date().isoformat()) == pytest.approx(0.95)
    assert b.month_spend_usd() == pytest.approx(0.95)


def test_a_settled_reservation_books_its_actual_cost_in_the_month(redis, tmp_path):
    ledger = SharedLedger("https://example.upstash.io", "secret")
    limiter = _limiter(tmp_path, ledger)
    decision = limiter.reserve_turn(session_id="s", session_message_count=0)
    assert limiter.month_spend_usd() == pytest.approx(0.10)
    limiter.record_turn(
        session_id="s",
        role="assistant",
        usage_dict={"cost_usd": 0.04},
        reservation=decision.reservation,
    )
    assert limiter.month_spend_usd() == pytest.approx(0.04)


def test_an_unreadable_month_refuses(redis, tmp_path):
    limiter = _limiter(tmp_path, SharedLedger("https://example.upstash.io", "secret"))
    redis.fail = True
    assert not limiter.check(session_id="s", session_message_count=0, last_message_ts=None).allowed
    assert not budget_allows(limiter)


# ---- caps a bad value cannot switch off -------------------------------------


@pytest.mark.parametrize("raw", ["nan", "inf", "-inf", "-1", "lots", "NaN"])
def test_a_cap_that_is_not_a_finite_amount_keeps_its_default(monkeypatch, raw):
    monkeypatch.setenv("ASSISTANT_DAILY_COST_CAP_USD", raw)
    monkeypatch.setenv("ASSISTANT_MONTHLY_COST_CAP_USD", raw)
    config = RateLimitConfig.from_env()
    assert config.daily_cost_cap_usd == 5.0
    assert config.monthly_cost_cap_usd == 60.0


def test_caps_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("ASSISTANT_DAILY_COST_CAP_USD", "2.5")
    monkeypatch.setenv("ASSISTANT_MONTHLY_COST_CAP_USD", "25")
    config = RateLimitConfig.from_env()
    assert (config.daily_cost_cap_usd, config.monthly_cost_cap_usd) == (2.5, 25.0)


def test_a_zero_cap_refuses_everything(tmp_path):
    limiter = _limiter(tmp_path, monthly_cost_cap_usd=0.0)
    assert not limiter.reserve_turn(session_id="s", session_message_count=0).allowed
    assert not budget_allows(limiter)


# ---- no per-instance ledger on a serverless host ---------------------------


@pytest.mark.parametrize("marker", _SERVERLESS)
def test_serverless_without_a_shared_ledger_refuses_every_paid_call(monkeypatch, tmp_path, marker):
    monkeypatch.setenv(marker, "1")
    assert running_serverless()
    limiter = _limiter(tmp_path)
    assert limiter.unshared_on_serverless
    reserved = limiter.reserve_turn(session_id="s", session_message_count=0)
    assert not reserved.allowed and "shared spending counter" in reserved.reason
    checked = limiter.check(session_id="s", session_message_count=0, last_message_ts=None)
    assert not checked.allowed and "shared spending counter" in checked.reason
    assert not budget_allows(limiter)


def test_serverless_with_a_shared_ledger_answers(monkeypatch, redis, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    limiter = _limiter(tmp_path, SharedLedger("https://example.upstash.io", "secret"))
    assert not limiter.unshared_on_serverless
    assert limiter.reserve_turn(session_id="s", session_message_count=0).allowed


def test_serverless_shared_ledger_from_vercel_names(monkeypatch, redis, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("KV_REST_API_URL", "https://example.upstash.io")
    monkeypatch.setenv("KV_REST_API_TOKEN", "secret")
    limiter = RateLimiter(RateLimitConfig(), db_path=tmp_path / "usage.db")
    assert limiter.shared is not None and not limiter.unshared_on_serverless


def test_the_override_is_explicit(monkeypatch, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("ASSISTANT_ALLOW_LOCAL_LEDGER", "1")
    limiter = RateLimiter(RateLimitConfig.from_env(), db_path=tmp_path / "usage.db", shared=None)
    assert not limiter.unshared_on_serverless
    assert limiter.reserve_turn(session_id="s", session_message_count=0).allowed


def test_a_developer_machine_is_not_serverless(tmp_path):
    assert not running_serverless()
    assert not _limiter(tmp_path).unshared_on_serverless
