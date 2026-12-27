"""
A daily spend and turn counter shared by every copy of the server.

The sqlite ledger in :mod:`.rate_limit` is one file per process. That is one
ledger for the Streamlit app, but on a serverless host every warm instance has
its own ``/tmp``, so the $5/day cap became $5/day *per instance*. This module
keeps the numbers the caps need, today's spend, the month's spend and each
session's turns today, in a Redis store reached over HTTPS (Upstash's REST API, which Vercel's
Upstash integration provisions). The sqlite ledger still keeps the per-turn
telemetry rows.

Configured by either pair of environment variables, whichever is set:

- ``UPSTASH_REDIS_REST_URL`` and ``UPSTASH_REDIS_REST_TOKEN``
- ``KV_REST_API_URL`` and ``KV_REST_API_TOKEN`` (the names Vercel sets)

Unset, :meth:`SharedLedger.from_env` returns ``None`` and the limiter uses
sqlite alone, as before.
"""

from __future__ import annotations

import os
from typing import Any

#: Counters outlive their day by two, so a request that straddles midnight
#: still finds yesterday's key, and the store cleans itself.
_TTL_SECONDS = 3 * 24 * 3600
#: A month's spend outlives the longest month by nine days.
_MONTH_TTL_SECONDS = 40 * 24 * 3600
_TIMEOUT_SECONDS = 3.0


class SharedLedgerError(RuntimeError):
    """The shared store could not be read or written."""


class SharedLedger:
    """Today's spend and per-session turn counts in a Redis store over REST."""

    def __init__(self, url: str, token: str, *, prefix: str = "ask", timeout: float = _TIMEOUT_SECONDS):
        self.url = url.rstrip("/")
        self._token = token
        self.prefix = prefix
        self.timeout = timeout

    @classmethod
    def from_env(cls) -> SharedLedger | None:
        for url_name, token_name in (
            ("UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN"),
            ("KV_REST_API_URL", "KV_REST_API_TOKEN"),
        ):
            url = os.environ.get(url_name, "").strip()
            token = os.environ.get(token_name, "").strip()
            if url.startswith("https://") and token:
                return cls(url, token)
        return None

    def __repr__(self) -> str:  # never print the token
        return f"SharedLedger({self.url!r})"

    # ------------------------------------------------------------------

    def _pipeline(self, commands: list[list[Any]]) -> list[Any]:
        import requests

        try:
            response = requests.post(
                f"{self.url}/pipeline",
                json=commands,
                headers={"Authorization": f"Bearer {self._token}"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise SharedLedgerError(f"shared ledger unreachable: {type(exc).__name__}") from exc
        if response.status_code != 200:
            raise SharedLedgerError(f"shared ledger returned HTTP {response.status_code}")
        try:
            replies = response.json()
        except ValueError as exc:
            raise SharedLedgerError("shared ledger returned a non-JSON reply") from exc
        if not isinstance(replies, list) or len(replies) != len(commands):
            raise SharedLedgerError("shared ledger returned an unexpected reply")
        results = []
        for reply in replies:
            if not isinstance(reply, dict) or "error" in reply:
                raise SharedLedgerError("shared ledger refused a command")
            results.append(reply.get("result"))
        return results

    def _spend_key(self, day: str) -> str:
        return f"{self.prefix}:spend:{day}"

    def _month_key(self, day: str) -> str:
        """The month's spend key; ``day`` is an ISO date, ``YYYY-MM-DD``."""
        return f"{self.prefix}:spend-month:{day[:7]}"

    def _turns_key(self, day: str, session_id: str) -> str:
        return f"{self.prefix}:turns:{day}:{session_id}"

    # ------------------------------------------------------------------

    def spend_usd(self, day: str) -> float:
        (value,) = self._pipeline([["GET", self._spend_key(day)]])
        return float(value or 0.0)

    def month_spend_usd(self, day: str) -> float:
        """Spend so far in the calendar month (UTC) that ``day`` falls in."""
        (value,) = self._pipeline([["GET", self._month_key(day)]])
        return float(value or 0.0)

    def add_spend(self, day: str, cost_usd: float) -> None:
        self.incr_spend_day_and_month(day, cost_usd)

    def session_turns(self, day: str, session_id: str) -> int:
        (value,) = self._pipeline([["GET", self._turns_key(day, session_id)]])
        return int(float(value or 0))

    def add_turn(self, day: str, session_id: str) -> None:
        key = self._turns_key(day, session_id)
        self._pipeline([["INCR", key], ["EXPIRE", key, _TTL_SECONDS]])

    # ---- atomic reservation primitives (see RateLimiter.reserve_turn) ----
    #
    # Each is a single Redis command whose reply is the post-update value, so
    # two instances reserving at once see different totals and cannot both
    # slip under a cap that only one of them fits beneath.

    def incr_spend(self, day: str, amount_usd: float) -> float:
        """Add ``amount_usd`` (may be negative) and return the day's new total."""
        return self.incr_spend_day_and_month(day, amount_usd)[0]

    def incr_spend_day_and_month(self, day: str, amount_usd: float) -> tuple[float, float]:
        """Add ``amount_usd`` to the day and to its month; return both new totals.

        One pipeline, so the two counters never disagree about a booking.
        """
        day_key, month_key = self._spend_key(day), self._month_key(day)
        amount = f"{amount_usd:.6f}"
        day_total, _, month_total, _ = self._pipeline(
            [
                ["INCRBYFLOAT", day_key, amount],
                ["EXPIRE", day_key, _TTL_SECONDS],
                ["INCRBYFLOAT", month_key, amount],
                ["EXPIRE", month_key, _MONTH_TTL_SECONDS],
            ]
        )
        return float(day_total or 0.0), float(month_total or 0.0)

    def incr_turn(self, day: str, session_id: str) -> int:
        """Count one turn and return the session's new count."""
        key = self._turns_key(day, session_id)
        value, _ = self._pipeline([["INCR", key], ["EXPIRE", key, _TTL_SECONDS]])
        return int(float(value or 0))

    def decr_turn(self, day: str, session_id: str) -> None:
        self._pipeline([["DECR", self._turns_key(day, session_id)]])

    def claim_cooldown(self, session_id: str, seconds: float) -> bool:
        """Start the session's cool-down; ``False`` when one is still running."""
        key = f"{self.prefix}:cooldown:{session_id}"
        millis = max(1, int(seconds * 1000))
        (value,) = self._pipeline([["SET", key, "1", "NX", "PX", millis]])
        return value is not None


__all__ = ["SharedLedger", "SharedLedgerError"]
