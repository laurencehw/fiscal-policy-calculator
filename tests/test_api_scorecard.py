"""
End-to-end tests for the GET /validation/scorecard endpoint.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import api as api_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("FISCAL_API_KEYS", raising=False)
    from api import app
    return TestClient(app)


def test_scorecard_endpoint_returns_consolidated_payload(client):
    r = client.get("/validation/scorecard")
    assert r.status_code == 200, r.text
    payload = r.json()

    # Top-level shape.
    for key in (
        "total_entries", "within_5pct", "within_10pct", "within_15pct",
        "within_20pct", "direction_match", "poor",
        "by_tier",
        "calibrated_entries", "generic_entries", "holdout_entries", "validation_note",
        "ratings_breakdown", "by_category", "entries", "issues",
    ):
        assert key in payload, f"missing key {key!r}"

    assert payload["total_entries"] == len(payload["entries"])
    assert payload["calibrated_entries"] + payload["generic_entries"] == payload["total_entries"]
    assert payload["holdout_entries"] >= 8
    assert "post-lock holdout protocol" in payload["validation_note"]
    assert isinstance(payload["issues"], list)
    # Each tolerance bucket nests inside the next.
    assert payload["within_5pct"] <= payload["within_10pct"] <= payload["within_15pct"] <= payload["within_20pct"]


def test_scorecard_entries_have_required_fields(client):
    payload = client.get("/validation/scorecard").json()
    assert payload["entries"], "scorecard returned zero entries"

    sample = payload["entries"][0]
    for key in (
        "category", "policy_id", "policy_name",
        "official_10yr_billions", "official_source",
        "model_10yr_billions", "percent_difference", "abs_percent_difference",
        "rating", "direction_match", "known_limitations", "notes",
        "evidence_type", "holdout_status",
    ):
        assert key in sample, f"entry missing field {key!r}"

    assert isinstance(sample["known_limitations"], list)
    assert sample["rating"] in {"Excellent", "Good", "Acceptable", "Poor", "Error"}
    assert sample["holdout_status"] in {
        "calibration_reference",
        "post_lock_holdout",
        "generic_reference",
    }

    holdouts = [entry for entry in payload["entries"] if entry["holdout_status"] == "post_lock_holdout"]
    assert holdouts
    assert all(entry["evidence_type"] == "locked_holdout_benchmark" for entry in holdouts)


def test_entry_model_carries_every_scorecard_entry_field():
    """``ScorecardEntryModel`` is built from ``**entry.__dict__``, and Pydantic
    ignores keys it has no field for. So a field added to ``ScorecardEntry``
    disappears from the API silently — which is what happened to
    ``transcribed``: the response exposed the summary's ``transcribed_entries``
    count while no entry said which rows it counted.

    Pinned as parity rather than as a list of names, so the next field added to
    the dataclass fails here instead of vanishing."""
    import dataclasses

    from fiscal_model.validation.scorecard import ScorecardEntry

    dataclass_fields = {f.name for f in dataclasses.fields(ScorecardEntry)}
    model_fields = set(api_module.ScorecardEntryModel.model_fields)
    missing = dataclass_fields - model_fields
    assert missing == set(), (
        f"ScorecardEntryModel would silently drop {sorted(missing)}"
    )


def test_scorecard_entries_expose_transcription_status(client):
    """The summary counts transcribed rows; the entries must say which ones."""
    payload = client.get("/validation/scorecard").json()
    assert all("transcribed" in e for e in payload["entries"])
    transcribed = [e for e in payload["entries"] if e["transcribed"]]
    assert transcribed, "no entry reports a transcribed target"
    # Only a line_item-family label can have been read out of a document.
    assert all(
        e["provenance"] in {"line_item", "line_item_differs"} for e in transcribed
    )
    assert len(transcribed) == payload["transcribed_entries"]


def test_scorecard_categories_cover_specialized_validators(client):
    payload = client.get("/validation/scorecard").json()
    cats = set(payload["by_category"].keys())
    # Specialized runners must all be represented; Generic is the catch-all.
    expected = {
        "TCJA", "Corporate", "Credits", "Estate", "Payroll",
        "AMT", "PTC", "CapitalGains", "Expenditures", "Generic",
    }
    assert expected.issubset(cats)


def test_scorecard_aggregate_arithmetic_matches_entries(client):
    payload = client.get("/validation/scorecard").json()
    abs_diffs = [e["abs_percent_difference"] for e in payload["entries"]]

    assert payload["within_15pct"] == sum(1 for d in abs_diffs if d <= 15.0)
    assert payload["poor"] == sum(1 for e in payload["entries"] if e["rating"] == "Poor")
    assert payload["direction_match"] == sum(1 for e in payload["entries"] if e["direction_match"])

    # No mean over every entry: the tiers answer different questions.
    assert "mean_abs_percent_difference" not in payload
    assert "median_abs_percent_difference" not in payload


def test_scorecard_reports_each_tier_and_the_tiers_partition_the_entries(client):
    payload = client.get("/validation/scorecard").json()
    tiers = payload["by_tier"]
    assert set(tiers) == {"out_of_sample", "fitted", "reconstruction", "retired"}
    assert sum(block["n"] for block in tiers.values()) == payload["total_entries"]
    assert tiers["out_of_sample"]["n"] == payload["generic_entries"]

    generic = [
        e["abs_percent_difference"] for e in payload["entries"] if e["category"] == "Generic"
    ]
    assert tiers["out_of_sample"]["mean_abs_percent_difference"] == pytest.approx(
        sum(generic) / len(generic)
    )
    # The typical fitted row agrees by construction and the typical reconstruction does not,
    # so a pooled figure would sit between the two and describe neither. The typical row is
    # the median, as in tests/test_cold_holdout.py. Until planning/lanes/REVIEW_payroll_offset.md
    # this compared the means, which are now 8.5%, 8.3% and 30.5%. Three quarters of the first
    # come from two rows on foreign income, set from a figure that was replaced, and from five
    # parts of the 2017 law, tuned as one total. The option checks came closer.
    assert (
        tiers["fitted"]["median_abs_percent_difference"]
        < tiers["out_of_sample"]["median_abs_percent_difference"]
        < tiers["reconstruction"]["median_abs_percent_difference"]
    )


def test_scorecard_endpoint_issues_match_material_entry_problems(client):
    payload = client.get("/validation/scorecard").json()
    issue_policy_ids = {issue["policy_id"] for issue in payload["issues"]}
    material_policy_ids = {
        entry["policy_id"]
        for entry in payload["entries"]
        if (
            entry["rating"] in {"Poor", "Error"}
            or not entry["direction_match"]
        )
    }

    assert issue_policy_ids == material_policy_ids
    assert all(issue["surface"] == "revenue_scorecard" for issue in payload["issues"])
    assert all(issue["severity"] in {"warn", "fail"} for issue in payload["issues"])


def test_scorecard_entry_issues_classify_failures_and_warnings():
    issues = api_module._scorecard_entry_issues([
        SimpleNamespace(
            category="TCJA",
            policy_id="ok",
            rating="Good",
            direction_match=True,
            known_limitations=[],
            abs_percent_difference=4.0,
            holdout_status="calibration_reference",
        ),
        SimpleNamespace(
            category="TCJA",
            policy_id="undocumented_poor",
            rating="Poor",
            direction_match=True,
            known_limitations=[],
            abs_percent_difference=40.0,
            holdout_status="calibration_reference",
        ),
        SimpleNamespace(
            category="Generic",
            policy_id="generic_poor",
            rating="Poor",
            direction_match=True,
            known_limitations=[],
            abs_percent_difference=40.0,
            holdout_status="generic_reference",
        ),
        SimpleNamespace(
            category="Credits",
            policy_id="wrong_direction",
            rating="Excellent",
            direction_match=False,
            known_limitations=[],
            abs_percent_difference=1.0,
            holdout_status="post_lock_holdout",
        ),
        SimpleNamespace(
            category="Payroll",
            policy_id="error_case",
            rating="Error",
            direction_match=True,
            known_limitations=[],
            abs_percent_difference=0.0,
            holdout_status="calibration_reference",
        ),
    ])

    by_policy = {issue.policy_id: issue for issue in issues}

    assert "ok" not in by_policy
    assert by_policy["undocumented_poor"].severity == "fail"
    assert by_policy["undocumented_poor"].details["reason"] == "undocumented_poor"
    assert by_policy["generic_poor"].severity == "warn"
    assert by_policy["wrong_direction"].severity == "fail"
    assert by_policy["wrong_direction"].details["reason"] == "direction_mismatch"
    assert by_policy["error_case"].severity == "fail"
    assert by_policy["error_case"].details["reason"] == "error_rating"
