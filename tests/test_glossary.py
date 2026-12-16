"""Tests for the single-source glossary (fiscal_model/glossary.py)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest
import yaml

from fiscal_model.glossary import (
    DEFAULT_GLOSSARY_PATH,
    GLOSSARY_SCHEMA,
    GROUP_ORDER,
    MAX_PLAIN_EXPLANATION_WORDS,
    MAX_SHORT_DEF_WORDS,
    glossary_payload,
    load_glossary,
)
from fiscal_model.parameter_registry import REGISTRY

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"
WEB_APP_DIR = ROOT / "web" / "app"

# Explicit allowlist for digits inside glossary prose: law names only.
ALLOWED_DIGIT_TOKENS: tuple[str, ...] = ("P.L. 119-21",)
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")
ENTRY_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def _strip_allowed_digits(text: str) -> str:
    cleaned = text
    for token in ALLOWED_DIGIT_TOKENS:
        cleaned = cleaned.replace(token, "")
    return cleaned


def _write_yaml(path: Path, payload: object) -> Path:
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return path


def test_committed_glossary_loads_and_meets_all_rules():
    entries = load_glossary()
    assert 20 <= len(entries) <= 30

    ids = [entry.id for entry in entries]
    assert len(ids) == len(set(ids))

    known_params = {spec.id for spec in REGISTRY}
    group_positions = [GROUP_ORDER.index(entry.group) for entry in entries]
    assert group_positions == sorted(group_positions)

    for entry in entries:
        assert ENTRY_ID_RE.fullmatch(entry.id), entry.id
        assert not entry.id.startswith("tier-"), entry.id
        assert entry.group in GROUP_ORDER, entry.id

        for param_id in entry.parameter_ids:
            assert param_id in known_params, (entry.id, param_id)

        assert entry.related, entry.id
        for rel in entry.related:
            assert rel.startswith("/"), (entry.id, rel)
            route = rel.split("#", 1)[0].split("?", 1)[0]
            first_segment = route.lstrip("/").split("/", 1)[0]
            assert first_segment, (entry.id, rel)
            assert (WEB_APP_DIR / first_segment).is_dir(), (entry.id, rel)

        assert entry.drawn_from, entry.id
        for source_path in entry.drawn_from:
            assert (ROOT / source_path).is_file(), (entry.id, source_path)

        assert len(entry.short_def.split()) <= MAX_SHORT_DEF_WORDS, entry.id
        assert not DISALLOWED_DASH_RE.search(entry.short_def), entry.id
        assert not re.search(r"\d", _strip_allowed_digits(entry.short_def)), (
            entry.id,
            entry.short_def,
        )

        if entry.plain_explanation is not None:
            assert len(entry.plain_explanation.split()) <= MAX_PLAIN_EXPLANATION_WORDS, entry.id
            assert not DISALLOWED_DASH_RE.search(entry.plain_explanation), entry.id
            assert not re.search(r"\d", _strip_allowed_digits(entry.plain_explanation)), (
                entry.id,
                entry.plain_explanation,
            )


def test_site_data_glossary_matches_exporter_payload():
    expected = glossary_payload()
    assert expected["schema"] == GLOSSARY_SCHEMA
    assert expected["groups"] == list(GROUP_ORDER)

    committed_path = COMMITTED / "glossary.json"
    assert committed_path.is_file()
    raw = committed_path.read_text(encoding="utf-8")
    assert json.loads(raw) == expected
    expected_text = json.dumps(expected, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    assert raw.replace("\r\n", "\n") == expected_text


def test_validator_rejects_duplicate_id(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_GLOSSARY_PATH.read_text(encoding="utf-8")))
    dup_id = data["entries"][0]["id"]
    data["entries"][1]["id"] = dup_id
    path = _write_yaml(tmp_path / "glossary.yaml", data)
    with pytest.raises(ValueError, match=dup_id):
        load_glossary(path)


def test_validator_rejects_unknown_group(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_GLOSSARY_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["group"] = "Unknown group"
    path = _write_yaml(tmp_path / "glossary.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_glossary(path)


def test_validator_rejects_unknown_parameter_id(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_GLOSSARY_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["parameter_ids"] = ["no_such_param"]
    path = _write_yaml(tmp_path / "glossary.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_glossary(path)


def test_validator_rejects_overlong_short_def(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_GLOSSARY_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["short_def"] = " ".join(["word"] * (MAX_SHORT_DEF_WORDS + 1))
    path = _write_yaml(tmp_path / "glossary.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_glossary(path)


def test_validator_rejects_em_dash(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_GLOSSARY_PATH.read_text(encoding="utf-8")))
    bad_id = data["entries"][0]["id"]
    data["entries"][0]["short_def"] = "A short definition \u2014 with an em-dash."
    path = _write_yaml(tmp_path / "glossary.yaml", data)
    with pytest.raises(ValueError, match=bad_id):
        load_glossary(path)
