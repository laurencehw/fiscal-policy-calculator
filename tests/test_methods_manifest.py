"""Tests for the methods module reference manifest (fiscal_model/methods_manifest.py)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest
import yaml

from fiscal_model.methods_manifest import (
    DEFAULT_METHODS_MODULES_PATH,
    METHODS_MODULES_SCHEMA,
    MODULE_ORDER,
    load_methods_modules,
    methods_payload,
)
from fiscal_model.parameter_registry import REGISTRY

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")
DIGIT_RE = re.compile(r"\d")


def _write_yaml(path: Path, payload: object) -> Path:
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return path


def test_committed_methods_modules_load_and_meet_all_rules():
    modules = load_methods_modules()
    assert tuple(mod.id for mod in modules) == MODULE_ORDER

    registry_modules = {spec.module for spec in REGISTRY}

    for mod in modules:
        source_path = ROOT / mod.source_file
        assert source_path.is_file(), (mod.id, mod.source_file)
        source_text = source_path.read_text(encoding="utf-8")

        for eq in mod.equations:
            assert eq.source_symbol in source_text, (mod.id, eq.source_symbol, mod.source_file)
            assert not DISALLOWED_DASH_RE.search(eq.text), (mod.id, eq.text)
            assert not DISALLOWED_DASH_RE.search(eq.where), (mod.id, eq.where)

        preset_path = COMMITTED / "presets" / f"{mod.worked_example}.json"
        assert preset_path.is_file(), (mod.id, mod.worked_example)

        for param_mod in mod.parameter_modules:
            assert param_mod in registry_modules, (mod.id, param_mod)

        assert not DISALLOWED_DASH_RE.search(mod.summary), mod.id
        assert not DIGIT_RE.search(mod.summary), (mod.id, mod.summary)

        assert mod.shortcuts, mod.id
        for shortcut in mod.shortcuts:
            assert not DISALLOWED_DASH_RE.search(shortcut), (mod.id, shortcut)
            assert not DIGIT_RE.search(shortcut), (mod.id, shortcut)

        assert mod.drawn_from, mod.id
        for rel in mod.drawn_from:
            assert (ROOT / rel).is_file(), (mod.id, rel)


def test_site_data_methods_modules_matches_exporter_payload():
    parameters = json.loads((COMMITTED / "parameters.json").read_text(encoding="utf-8"))
    evidence = json.loads((COMMITTED / "validation" / "evidence.json").read_text(encoding="utf-8"))

    expected = methods_payload(parameters, evidence)
    assert expected["schema"] == METHODS_MODULES_SCHEMA

    committed_path = COMMITTED / "methods-modules.json"
    assert committed_path.is_file()
    raw = committed_path.read_text(encoding="utf-8")
    assert json.loads(raw) == expected
    expected_text = json.dumps(expected, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    assert raw.replace("\r\n", "\n") == expected_text


def test_methods_payload_omits_absent_validation_classes():
    parameters = json.loads((COMMITTED / "parameters.json").read_text(encoding="utf-8"))
    payload = methods_payload(parameters, {"out_of_sample_classes": {}})
    for mod in payload["modules"]:
        assert mod["validation"] == []


def test_validator_rejects_duplicate_id(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8")))
    dup_id = data["modules"][0]["id"]
    data["modules"][1]["id"] = dup_id
    path = _write_yaml(tmp_path / "methods_modules.yaml", data)
    with pytest.raises(ValueError, match=dup_id):
        load_methods_modules(path)


def test_validator_rejects_missing_source_file(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8")))
    mod_id = data["modules"][0]["id"]
    data["modules"][0]["source_file"] = "fiscal_model/does_not_exist.py"
    path = _write_yaml(tmp_path / "methods_modules.yaml", data)
    with pytest.raises(ValueError, match=mod_id):
        load_methods_modules(path)


def test_validator_rejects_missing_worked_example(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8")))
    mod_id = data["modules"][0]["id"]
    data["modules"][0]["worked_example"] = "no-such-preset"
    path = _write_yaml(tmp_path / "methods_modules.yaml", data)
    with pytest.raises(ValueError, match=mod_id):
        load_methods_modules(path)


def test_validator_rejects_unknown_parameter_module(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8")))
    mod_id = data["modules"][0]["id"]
    data["modules"][0]["parameter_modules"] = ["unknown_module"]
    path = _write_yaml(tmp_path / "methods_modules.yaml", data)
    with pytest.raises(ValueError, match=mod_id):
        load_methods_modules(path)


def test_validator_rejects_digit_in_summary(tmp_path: Path):
    data = copy.deepcopy(yaml.safe_load(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8")))
    mod_id = data["modules"][0]["id"]
    data["modules"][0]["summary"] = "This summary mentions 25 percent."
    path = _write_yaml(tmp_path / "methods_modules.yaml", data)
    with pytest.raises(ValueError, match=mod_id):
        load_methods_modules(path)
