"""CBO's receipts by source, transcribed from its own file (lane REVIEW-todays-law)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from fiscal_model import cbo_revenue_detail

ROOT = Path(__file__).resolve().parents[1]


def _fetch_script():
    spec = importlib.util.spec_from_file_location(
        "fetch_cbo_revenue_detail", ROOT / "scripts" / "fetch_cbo_revenue_detail.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_vendored_sources_replay_offline():
    """Pins and identities verify against the vendored bytes, no network."""
    assert _fetch_script().main(["--offline-check"]) == 0


def test_check_refuses_a_local_tree():
    module = _fetch_script()
    with pytest.raises(SystemExit):
        module.main(["--check", "--source-dir", str(module.SOURCE_CACHE)])


def test_an_unpinned_file_is_refused():
    module = _fetch_script()
    with pytest.raises(SystemExit):
        module.read_source("data/not/pinned.csv", module.SOURCE_CACHE)


def test_vintages_are_graded_like_the_other_transcriptions():
    grades = {
        vintage: row["match"]
        for vintage, row in cbo_revenue_detail.provenance().items()
    }
    assert grades.pop("cbo_feb_2024") == "nearest_vintage"
    assert set(grades) >= {"cbo_jan_2025", "cbo_feb_2026"}
    assert set(grades.values()) == {"exact"}


def test_estate_and_gift_receipts_are_the_printed_ones():
    today = cbo_revenue_detail.series("cbo_feb_2026", "rev_estate_gift")
    assert today[2027] == pytest.approx(35.207, abs=5e-4)
    assert today[2036] == pytest.approx(50.675, abs=5e-4)
    before = cbo_revenue_detail.series("cbo_jan_2025", "rev_estate_gift")
    # The exemption was due to halve for deaths after 2025, so receipts jump in 2027.
    assert before[2027] == pytest.approx(54.229, abs=5e-4)
    assert before[2027] / before[2026] > 1.3


def test_an_unknown_series_is_empty():
    assert cbo_revenue_detail.series("cbo_feb_2026", "no_such_line") == {}
