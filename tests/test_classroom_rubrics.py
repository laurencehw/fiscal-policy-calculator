"""Tests for Classroom open rubrics (classroom/rubrics.py)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest
import yaml

from classroom.engine import AssignmentLoader
from classroom.rubrics import (
    DEBRIEF_RANGE,
    DEFAULT_RUBRICS_PATH,
    FULL_CREDIT_RANGE,
    LAB_RUBRIC_ID,
    MISCONCEPTIONS_RANGE,
    RUBRICS_SCHEMA,
    load_rubrics,
    rubrics_payload,
)

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")
DIGIT_RE = re.compile(r"\d")


def _write_yaml(path: Path, payload: object) -> Path:
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return path


def test_committed_rubrics_match_assignments_plus_lab_and_have_no_digits():
    raw_yaml = DEFAULT_RUBRICS_PATH.read_text(encoding="utf-8")
    assert not DIGIT_RE.search(raw_yaml), "classroom_rubrics.yaml must not contain any digits"

    entries = load_rubrics()
    ids = [entry.id for entry in entries]
    assert len(ids) == len(set(ids))

    expected_ids = [*AssignmentLoader().list_assignments(), LAB_RUBRIC_ID]
    assert set(ids) == set(expected_ids)

    for entry in entries:
        assert FULL_CREDIT_RANGE[0] <= len(entry.full_credit) <= FULL_CREDIT_RANGE[1], entry.id
        assert MISCONCEPTIONS_RANGE[0] <= len(entry.misconceptions) <= MISCONCEPTIONS_RANGE[1], (
            entry.id
        )
        assert DEBRIEF_RANGE[0] <= len(entry.debrief) <= DEBRIEF_RANGE[1], entry.id

        for sentence in (*entry.full_credit, *entry.misconceptions, *entry.debrief):
            assert not DIGIT_RE.search(sentence), (entry.id, sentence)
            assert not DISALLOWED_DASH_RE.search(sentence), (entry.id, sentence)

        assert entry.drawn_from, entry.id
        for source_path in entry.drawn_from:
            assert (ROOT / source_path).is_file(), (entry.id, source_path)


def test_site_data_rubrics_matches_exporter_payload():
    expected = rubrics_payload()
    assert expected["schema"] == RUBRICS_SCHEMA

    committed_path = COMMITTED / "classroom" / "rubrics.json"
    assert committed_path.is_file()
    raw = committed_path.read_text(encoding="utf-8")
    assert json.loads(raw) == expected
    expected_text = json.dumps(expected, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    assert raw.replace("\r\n", "\n") == expected_text


def test_validator_rejects_digits_in_rubric_text(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_RUBRICS_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["full_credit"][0] = "Mentions 10 years explicitly."
    path = _write_yaml(tmp_path / "classroom_rubrics.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_rubrics(path)


def test_validator_rejects_em_dash_in_rubric_text(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_RUBRICS_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["misconceptions"][0] = "Confuses two things \u2014 badly."
    path = _write_yaml(tmp_path / "classroom_rubrics.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_rubrics(path)


def test_validator_rejects_missing_assignment_id(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_RUBRICS_PATH.read_text(encoding="utf-8")))
    removed_id = data["entries"].pop()["id"]
    path = _write_yaml(tmp_path / "classroom_rubrics.yaml", data)
    with pytest.raises(ValueError, match=removed_id):
        load_rubrics(path)


def test_validator_rejects_duplicate_id(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_RUBRICS_PATH.read_text(encoding="utf-8")))
    dup_id = data["entries"][0]["id"]
    data["entries"][1]["id"] = dup_id
    path = _write_yaml(tmp_path / "classroom_rubrics.yaml", data)
    with pytest.raises(ValueError, match=dup_id):
        load_rubrics(path)
