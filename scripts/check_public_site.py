"""
Uptime check for the public Next.js site (fiscal.lwilsesamson.com).

``check_public_app.py`` watches the frozen Streamlit app; this watches the site
people now use: the home page, Explore, one preset page, and a live score
through ``/api/score`` (which proves the site can reach the engine). With
``--parity``, it also checks that live ``/api/score`` figures match the
published figures on ``/api/v1/presets/{id}`` for flagship rate-change presets.

Usage:
    python scripts/check_public_site.py
    python scripts/check_public_site.py --parity
    python scripts/check_public_site.py --url https://preview.example.app --json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any

import requests

DEFAULT_SITE_URL = os.getenv("FISCAL_SITE_URL", "https://fiscal.lwilsesamson.com").rstrip("/")
USER_AGENT = "fiscal-policy-calculator-healthcheck/1.0"
UTC = timezone.utc

# A page counts as up only if it carries text it always prints, so a blank
# shell or a hosting error page with status 200 still fails.
PAGES = (
    ("/", "Fiscal Policy Calculator"),
    ("/explore", "Explore"),
    ("/explore/tcja-full-extension", "TCJA Full Extension"),
)
SCORE_REQUEST: dict[str, Any] = {"kind": "income", "rate": 1, "who": 400_000, "duration": 10, "dynamic": False}

# Only these two flagship presets are checked for parity because they are
# single rate changes that the live /api/score endpoint accepts directly.
# If either proposal's definition changes, update or remove its entry here.
PARITY_PRESETS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("top-rate-39-6", {"kind": "income", "rate": 2.6, "who": 400_000, "duration": 10, "dynamic": False}),
    ("corporate-28pct", {"kind": "corporate", "rate": 7, "who": 0, "duration": 10, "dynamic": False}),
)
# The public API rounds to four decimals, so anything beyond a hundredth of a
# billion is a real difference.
PARITY_TOLERANCE_BILLIONS = 0.01


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _timed(fn):
    start = time.perf_counter()
    ok, message = fn()
    return ok, message, round((time.perf_counter() - start) * 1000, 1)


def check_page(base_url: str, path: str, marker: str, timeout_seconds: float) -> dict:
    url = f"{base_url}{path}"

    def run() -> tuple[bool, str]:
        try:
            response = requests.get(url, timeout=timeout_seconds, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
        except requests.RequestException as exc:
            return False, f"{url} failed: {exc}"
        if marker not in response.text:
            return False, f"{url} answered but does not contain {marker!r}."
        return True, f"{url} looks reachable."

    ok, message, latency = _timed(run)
    return {"url": url, "ok": ok, "latency_ms": latency, "message": message}


def check_score(base_url: str, timeout_seconds: float) -> dict:
    url = f"{base_url}/api/score"

    def run() -> tuple[bool, str]:
        try:
            response = requests.post(
                url, json=SCORE_REQUEST, timeout=timeout_seconds, headers={"User-Agent": USER_AGENT}
            )
            response.raise_for_status()
            body = response.json()
        except (requests.RequestException, ValueError) as exc:
            return False, f"{url} failed: {exc}"
        value = body.get("ten_year_deficit_impact") if isinstance(body, dict) else None
        if not isinstance(value, (int, float)):
            return False, f"{url} answered without a ten-year score."
        return True, f"{url} scored a test policy at {value:,.1f}B."

    ok, message, latency = _timed(run)
    return {"url": url, "ok": ok, "latency_ms": latency, "message": message}


def check_parity(
    base_url: str,
    preset_id: str,
    score_request: dict[str, Any],
    timeout_seconds: float,
) -> dict:
    preset_url = f"{base_url}/api/v1/presets/{preset_id}"
    score_url = f"{base_url}/api/score"

    def run() -> tuple[bool, str]:
        try:
            preset_response = requests.get(
                preset_url, timeout=timeout_seconds, headers={"User-Agent": USER_AGENT}
            )
            preset_response.raise_for_status()
            preset_body = preset_response.json()
        except (requests.RequestException, ValueError) as exc:
            return False, f"{preset_id}: {preset_url} failed: {exc}"

        preset = preset_body.get("preset") if isinstance(preset_body, dict) else None
        conventional = preset.get("conventional") if isinstance(preset, dict) else None
        published = conventional.get("ten_year_deficit_impact") if isinstance(conventional, dict) else None
        published_vintage = conventional.get("baseline_vintage") if isinstance(conventional, dict) else None
        if not _is_number(published):
            return False, f"{preset_id}: {preset_url} answered without a published ten-year score."

        try:
            score_response = requests.post(
                score_url, json=score_request, timeout=timeout_seconds, headers={"User-Agent": USER_AGENT}
            )
            score_response.raise_for_status()
            score_body = score_response.json()
        except (requests.RequestException, ValueError) as exc:
            return False, f"{preset_id}: {score_url} failed: {exc}"

        live = score_body.get("ten_year_deficit_impact") if isinstance(score_body, dict) else None
        live_vintage = score_body.get("baseline_vintage") if isinstance(score_body, dict) else None
        if not _is_number(live):
            return False, f"{preset_id}: {score_url} answered without a live ten-year score."

        if published_vintage and live_vintage and published_vintage != live_vintage:
            return (
                False,
                f"{preset_id}: baseline vintage mismatch (live {live_vintage!r} vs published {published_vintage!r}).",
            )

        diff = abs(live - published)
        if diff > PARITY_TOLERANCE_BILLIONS:
            return (
                False,
                f"{preset_id}: live score {live:.4f}B differs from published {published:.4f}B by {diff:.4f}B "
                f"(tolerance {PARITY_TOLERANCE_BILLIONS:.2f}B).",
            )
        return True, f"{preset_id}: live score {live:.4f}B matches the published {published:.4f}B."

    ok, message, latency = _timed(run)
    return {"url": preset_url, "ok": ok, "latency_ms": latency, "message": message}


def build_report(base_url: str, timeout_seconds: float, parity: bool = False) -> dict:
    score_timeout = max(timeout_seconds, 60.0)
    checks = [check_page(base_url, path, marker, timeout_seconds) for path, marker in PAGES]
    # The engine can take several seconds to wake, so the score gets a longer allowance.
    checks.append(check_score(base_url, score_timeout))
    if parity:
        for preset_id, score_request in PARITY_PRESETS:
            checks.append(check_parity(base_url, preset_id, score_request, score_timeout))
    issues = [
        {"surface": "public_site", "severity": "fail", **{k: c[k] for k in ("url", "latency_ms", "message")}}
        for c in checks
        if not c["ok"]
    ]
    return {
        "overall": "ok" if not issues else "failed",
        "checked_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "checks": checks,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the public site's availability.")
    parser.add_argument("--url", default=DEFAULT_SITE_URL, help="Base site URL")
    parser.add_argument("--timeout", type=float, default=20.0, help="HTTP timeout in seconds for pages")
    parser.add_argument(
        "--parity",
        action="store_true",
        help="Compare live /api/score results against published figures for flagship rate-change presets.",
    )
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable health report.")
    args = parser.parse_args()

    payload = build_report(args.url.rstrip("/"), args.timeout, parity=args.parity)
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        for check in payload["checks"]:
            print(f"{check['message']} ({check['latency_ms']} ms)")
        print("Public site checks passed." if payload["overall"] == "ok" else "Public site checks failed.")
    return 0 if payload["overall"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
