"""
Tests for scripts/check_public_site.py, the uptime check for the Next.js site.
"""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "check_public_site.py"


@pytest.fixture
def site_check():
    spec = importlib.util.spec_from_file_location("_public_site_check_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _response(text="", payload=None, status_error=None):
    def raise_for_status():
        if status_error is not None:
            raise status_error

    def json():
        if payload is None:
            raise ValueError("not JSON")
        return payload

    return SimpleNamespace(text=text, raise_for_status=raise_for_status, json=json)


def _preset_body(value, vintage="February 2026"):
    conventional = {}
    if vintage is not None:
        conventional["baseline_vintage"] = vintage
    if value is not None:
        conventional["ten_year_deficit_impact"] = value
    return {"preset": {"conventional": conventional}}


def _healthy(monkeypatch, site_check, score_payload=None):
    pages = {f"https://site.test{path}": marker for path, marker in site_check.PAGES}
    presets = {
        f"https://site.test/api/v1/presets/{preset_id}": _preset_body(-116.2)
        for preset_id, _ in site_check.PARITY_PRESETS
    }

    def fake_get(url, **kw):
        if url in presets:
            return _response(payload=presets[url])
        return _response(f"<html>{pages[url]}</html>")

    monkeypatch.setattr(site_check.requests, "get", fake_get)
    payload = (
        {"ten_year_deficit_impact": -116.2, "baseline_vintage": "February 2026"}
        if score_payload is None
        else score_payload
    )
    monkeypatch.setattr(site_check.requests, "post", lambda url, **kw: _response(payload=payload))


def test_healthy_site_passes_every_check(site_check, monkeypatch):
    _healthy(monkeypatch, site_check)
    report = site_check.build_report("https://site.test", 5)
    assert report["overall"] == "ok"
    assert len(report["checks"]) == len(site_check.PAGES) + 1
    assert "-116.2B" in report["checks"][-1]["message"]


def test_a_page_without_its_marker_fails(site_check, monkeypatch):
    _healthy(monkeypatch, site_check)
    monkeypatch.setattr(site_check.requests, "get", lambda url, **kw: _response("<html>Application error</html>"))
    report = site_check.build_report("https://site.test", 5)
    assert report["overall"] == "failed"
    assert all(i["surface"] == "public_site" for i in report["issues"])
    assert len(report["issues"]) == len(site_check.PAGES)


def test_score_without_a_number_fails(site_check, monkeypatch):
    _healthy(monkeypatch, site_check, score_payload={"error": "Live scoring is not connected yet."})
    report = site_check.build_report("https://site.test", 5)
    assert report["overall"] == "failed"
    assert report["issues"][0]["url"].endswith("/api/score")


def test_http_errors_are_reported_not_raised(site_check, monkeypatch):
    _healthy(monkeypatch, site_check)

    def boom(url, **kw):
        raise requests.ConnectionError("unreachable")

    monkeypatch.setattr(site_check.requests, "post", boom)
    report = site_check.build_report("https://site.test", 5)
    assert report["overall"] == "failed"
    assert "unreachable" in report["issues"][0]["message"]


def test_parity_matching_figures_pass(site_check, monkeypatch):
    preset_id, score_request = site_check.PARITY_PRESETS[0]
    monkeypatch.setattr(
        site_check.requests, "get", lambda url, **kw: _response(payload=_preset_body(-231.4447))
    )
    monkeypatch.setattr(
        site_check.requests,
        "post",
        lambda url, **kw: _response(
            payload={"ten_year_deficit_impact": -231.44466, "baseline_vintage": "February 2026"}
        ),
    )
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is True
    assert result["url"] == f"https://site.test/api/v1/presets/{preset_id}"
    assert result["message"] == f"{preset_id}: live score -231.4447B matches the published -231.4447B."


def test_parity_difference_beyond_tolerance_fails(site_check, monkeypatch):
    preset_id, score_request = site_check.PARITY_PRESETS[0]
    monkeypatch.setattr(
        site_check.requests, "get", lambda url, **kw: _response(payload=_preset_body(-231.4447))
    )
    monkeypatch.setattr(
        site_check.requests,
        "post",
        lambda url, **kw: _response(
            payload={"ten_year_deficit_impact": -230.1234, "baseline_vintage": "February 2026"}
        ),
    )
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is False
    assert "-230.1234" in result["message"]
    assert "-231.4447" in result["message"]
    assert "1.3213" in result["message"]


def test_parity_differing_vintages_fail_even_when_figures_agree(site_check, monkeypatch):
    preset_id, score_request = site_check.PARITY_PRESETS[0]
    monkeypatch.setattr(
        site_check.requests,
        "get",
        lambda url, **kw: _response(payload=_preset_body(-231.4447, vintage="February 2026")),
    )
    monkeypatch.setattr(
        site_check.requests,
        "post",
        lambda url, **kw: _response(
            payload={"ten_year_deficit_impact": -231.4447, "baseline_vintage": "May 2026"}
        ),
    )
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is False
    assert "February 2026" in result["message"]
    assert "May 2026" in result["message"]


def test_parity_missing_preset_figure_fails(site_check, monkeypatch):
    preset_id, score_request = site_check.PARITY_PRESETS[0]
    monkeypatch.setattr(
        site_check.requests, "get", lambda url, **kw: _response(payload=_preset_body(None))
    )
    monkeypatch.setattr(
        site_check.requests,
        "post",
        lambda url, **kw: _response(
            payload={"ten_year_deficit_impact": -231.4447, "baseline_vintage": "February 2026"}
        ),
    )
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is False
    assert result["url"] == f"https://site.test/api/v1/presets/{preset_id}"


def test_parity_failed_request_is_reported_not_raised(site_check, monkeypatch):
    preset_id, score_request = site_check.PARITY_PRESETS[0]

    def boom(url, **kw):
        raise requests.ConnectionError("preset endpoint unreachable")

    monkeypatch.setattr(site_check.requests, "get", boom)
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is False
    assert "preset endpoint unreachable" in result["message"]

    monkeypatch.setattr(
        site_check.requests, "get", lambda url, **kw: _response(payload=_preset_body(-231.4447))
    )

    def score_boom(url, **kw):
        raise requests.Timeout("engine timed out")

    monkeypatch.setattr(site_check.requests, "post", score_boom)
    result = site_check.check_parity("https://site.test", preset_id, score_request, 5)
    assert result["ok"] is False
    assert "engine timed out" in result["message"]


def test_build_report_without_parity_makes_no_preset_request(site_check, monkeypatch):
    pages = {f"https://site.test{path}": marker for path, marker in site_check.PAGES}

    def fake_get(url, **kw):
        if "/api/v1/presets" in url:
            raise AssertionError(f"unexpected request to presets endpoint: {url}")
        return _response(f"<html>{pages[url]}</html>")

    monkeypatch.setattr(site_check.requests, "get", fake_get)
    monkeypatch.setattr(
        site_check.requests,
        "post",
        lambda url, **kw: _response(payload={"ten_year_deficit_impact": -116.2}),
    )
    report = site_check.build_report("https://site.test", 5)
    assert report["overall"] == "ok"
    assert len(report["checks"]) == len(site_check.PAGES) + 1


def test_build_report_with_parity_passes_on_healthy_site(site_check, monkeypatch):
    _healthy(monkeypatch, site_check)
    report = site_check.build_report("https://site.test", 5, parity=True)
    assert report["overall"] == "ok"
    assert report["issues"] == []
    assert len(report["checks"]) == len(site_check.PAGES) + 1 + len(site_check.PARITY_PRESETS)
    parity_urls = {c["url"] for c in report["checks"]}
    for preset_id, _ in site_check.PARITY_PRESETS:
        assert f"https://site.test/api/v1/presets/{preset_id}" in parity_urls
