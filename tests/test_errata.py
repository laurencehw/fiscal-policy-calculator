"""Tests for the permanent errata record (fiscal_model/errata.py)."""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

from fiscal_model.errata import ERRATA_SCHEMA, errata_payload
from scripts import site_snapshots

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"


def _write_json(path: Path, payload: object) -> Path:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _export_copy(tmp_path: Path) -> Path:
    out = tmp_path / "site_data"
    shutil.copytree(COMMITTED, out, ignore=shutil.ignore_patterns("tracker", "snapshots"))
    return out


def test_committed_errata_validates_and_support_files_exist():
    payload = errata_payload()
    assert payload["schema"] == ERRATA_SCHEMA
    entries = payload["entries"]
    # The record is permanent: an entry is added, never taken away.
    assert len(entries) >= 7

    for entry in entries:
        support = entry["support"]
        support_file = ROOT / support["path"]
        assert support_file.is_file(), (entry["id"], support["path"])
        normalized_text = " ".join(support_file.read_text(encoding="utf-8").split())
        assert support["quote"] in normalized_text, (entry["id"], support["path"])


def test_site_data_errata_matches_exporter_payload():
    expected = errata_payload()
    committed_path = COMMITTED / "errata.json"
    assert committed_path.is_file()
    raw = committed_path.read_text(encoding="utf-8")
    assert json.loads(raw) == expected
    expected_text = json.dumps(expected, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    assert raw.replace("\r\n", "\n") == expected_text


def test_validator_rejects_bad_severity(tmp_path: Path):
    payload = copy.deepcopy(errata_payload())
    bad_id = payload["entries"][0]["id"]
    payload["entries"][0]["severity"] = "critical"
    path = _write_json(tmp_path / "errata.json", payload)
    with pytest.raises(ValueError, match=bad_id):
        errata_payload(path)


def test_validator_rejects_duplicate_id(tmp_path: Path):
    payload = copy.deepcopy(errata_payload())
    assert len(payload["entries"]) >= 2
    dup_id = payload["entries"][0]["id"]
    payload["entries"][1]["id"] = dup_id
    path = _write_json(tmp_path / "errata.json", payload)
    with pytest.raises(ValueError, match=dup_id):
        errata_payload(path)


def test_validator_rejects_unsorted_entries(tmp_path: Path):
    payload = copy.deepcopy(errata_payload())
    assert len(payload["entries"]) >= 2
    payload["entries"].reverse()
    out_of_order_id = payload["entries"][1]["id"]
    path = _write_json(tmp_path / "errata.json", payload)
    with pytest.raises(ValueError, match=out_of_order_id):
        errata_payload(path)


@pytest.mark.parametrize("bad_date", ["2026-13-01", "2026-02-30", "11/23/2026", "2026-9-2"])
def test_validator_rejects_malformed_date(tmp_path: Path, bad_date: str):
    payload = copy.deepcopy(errata_payload())
    bad_id = payload["entries"][0]["id"]
    payload["entries"][0]["date_logged"] = bad_date
    path = _write_json(tmp_path / "errata.json", payload)
    with pytest.raises(ValueError, match=bad_id):
        errata_payload(path)


def test_snapshot_content_carries_errata_when_present_and_omits_when_absent(tmp_path: Path):
    without = _export_copy(tmp_path / "without")
    (without / "errata.json").unlink(missing_ok=True)
    content_without = site_snapshots.snapshot_content(without)
    assert "errata" not in content_without

    with_errata = _export_copy(tmp_path / "with")
    payload = errata_payload()
    (with_errata / "errata.json").write_text(json.dumps(payload), encoding="utf-8")
    content_with = site_snapshots.snapshot_content(with_errata)
    assert content_with["errata"] == payload["entries"]
    assert site_snapshots.content_fingerprint(content_with) != site_snapshots.content_fingerprint(
        content_without
    )
