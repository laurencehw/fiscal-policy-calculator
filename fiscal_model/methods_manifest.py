"""Curated module-by-module methods reference loader, validator, and payload builder.

Reads ``fiscal_model/data_files/methods_modules.yaml``, validates every field
against the repository and parameter registry, and joins each module with live
parameters and out-of-sample validation summaries for the ``/methods`` page.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from fiscal_model.parameter_registry import REGISTRY

METHODS_MODULES_SCHEMA = "fiscal-policy-calculator/methods-modules/v1"
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METHODS_MODULES_PATH = (
    Path(__file__).resolve().parent / "data_files" / "methods_modules.yaml"
)

MODULE_ORDER: tuple[str, ...] = (
    "individual_income",
    "capital_gains",
    "surtax",
    "receipts_timing",
    "corporate",
    "bonus_depreciation",
    "buyback_tax",
    "carbon_tax",
    "clean_energy_credits",
    "foreign_income",
    "estate",
    "payroll",
    "credits",
    "monthly_child_credit",
    "salt_deduction",
    "mortgage_interest",
    "gifts_limit",
    "tax_limit",
    "standard_deduction",
    "temporary_deductions",
    "law_of_2017",
    "tariffs",
    "health",
    "employer_health",
    "enforcement",
    "macro_feedback",
)

MODULE_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
PRESET_ID_RE = re.compile(r"^[a-z0-9-]+$")
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")
DIGIT_RE = re.compile(r"\d")


@dataclass(frozen=True)
class MethodEquation:
    """One plain-text equation and symbol definition cited from engine code."""

    text: str
    where: str
    source_symbol: str

    def to_dict(self) -> dict[str, str]:
        return {
            "text": self.text,
            "where": self.where,
            "source_symbol": self.source_symbol,
        }


@dataclass(frozen=True)
class MethodModule:
    """One validated engine module entry from methods_modules.yaml."""

    id: str
    title: str
    summary: str
    equations: tuple[MethodEquation, ...]
    source_file: str
    parameter_modules: tuple[str, ...]
    validation_classes: tuple[str, ...]
    worked_example: str
    shortcuts: tuple[str, ...]
    drawn_from: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "equations": [eq.to_dict() for eq in self.equations],
            "source_file": self.source_file,
            "parameter_modules": list(self.parameter_modules),
            "validation_classes": list(self.validation_classes),
            "worked_example": self.worked_example,
            "shortcuts": list(self.shortcuts),
            "drawn_from": list(self.drawn_from),
        }


def _normalize_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())


def _is_repo_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    if value.startswith("/") or "\\" in value:
        return False
    parts = value.split("/")
    return all(part and part not in {".", ".."} for part in parts)


def _validate_equation(
    module_id: str,
    index: int,
    raw: Any,
    source_text: str,
    source_file: str,
) -> MethodEquation:
    if not isinstance(raw, dict):
        raise ValueError(f"{module_id}: equations[{index}] must be a mapping")

    text = _normalize_text(raw.get("text"))
    if not text:
        raise ValueError(f"{module_id}: equations[{index}].text must be non-empty")
    if DISALLOWED_DASH_RE.search(text):
        raise ValueError(f"{module_id}: equations[{index}].text must not contain em/en dashes")

    where = _normalize_text(raw.get("where"))
    if not where:
        raise ValueError(f"{module_id}: equations[{index}].where must be non-empty")
    if DISALLOWED_DASH_RE.search(where):
        raise ValueError(f"{module_id}: equations[{index}].where must not contain em/en dashes")

    source_symbol = _normalize_text(raw.get("source_symbol"))
    if not source_symbol:
        raise ValueError(f"{module_id}: equations[{index}].source_symbol must be non-empty")
    if source_symbol not in source_text:
        raise ValueError(
            f"{module_id}: source_symbol {source_symbol!r} not found in {source_file}"
        )

    return MethodEquation(text=text, where=where, source_symbol=source_symbol)


def _validate_module(
    raw: Any,
    index: int,
    seen_ids: set[str],
    known_param_modules: frozenset[str],
    root: Path,
) -> MethodModule:
    if not isinstance(raw, dict):
        raise ValueError(f"modules[{index}]: expected a mapping")

    raw_id = raw.get("id")
    if not isinstance(raw_id, str) or not MODULE_ID_RE.fullmatch(raw_id):
        raise ValueError(f"{raw_id!r}: invalid module id; expected snake_case")
    if raw_id in seen_ids:
        raise ValueError(f"{raw_id}: duplicate module id")
    seen_ids.add(raw_id)
    module_id = raw_id

    title = _normalize_text(raw.get("title"))
    if not title:
        raise ValueError(f"{module_id}: title must be a non-empty string")
    if DISALLOWED_DASH_RE.search(title):
        raise ValueError(f"{module_id}: title must not contain em/en dashes")

    summary = _normalize_text(raw.get("summary"))
    if not summary:
        raise ValueError(f"{module_id}: summary must be a non-empty string")
    if DISALLOWED_DASH_RE.search(summary):
        raise ValueError(f"{module_id}: summary must not contain em/en dashes")
    if DIGIT_RE.search(summary):
        raise ValueError(f"{module_id}: summary must not contain digits")

    source_file = raw.get("source_file")
    if not _is_repo_relative_path(source_file):
        raise ValueError(f"{module_id}: invalid source_file {source_file!r}")
    source_path = root / source_file
    if not source_path.is_file():
        raise ValueError(f"{module_id}: source_file does not exist: {source_file}")
    source_text = source_path.read_text(encoding="utf-8")

    raw_equations = raw.get("equations", [])
    if raw_equations is None:
        raw_equations = []
    if not isinstance(raw_equations, list):
        raise ValueError(f"{module_id}: equations must be a list")
    equations = tuple(
        _validate_equation(module_id, eq_index, item, source_text, source_file)
        for eq_index, item in enumerate(raw_equations)
    )

    raw_param_modules = raw.get("parameter_modules", [])
    if raw_param_modules is None:
        raw_param_modules = []
    if not isinstance(raw_param_modules, list):
        raise ValueError(f"{module_id}: parameter_modules must be a list")
    parameter_modules: list[str] = []
    seen_param_modules: set[str] = set()
    for param_module in raw_param_modules:
        if not isinstance(param_module, str) or param_module not in known_param_modules:
            raise ValueError(f"{module_id}: unknown parameter_module {param_module!r}")
        if param_module in seen_param_modules:
            raise ValueError(f"{module_id}: duplicate parameter_module {param_module!r}")
        seen_param_modules.add(param_module)
        parameter_modules.append(param_module)

    raw_val_classes = raw.get("validation_classes", [])
    if raw_val_classes is None:
        raw_val_classes = []
    if not isinstance(raw_val_classes, list):
        raise ValueError(f"{module_id}: validation_classes must be a list")
    validation_classes: list[str] = []
    seen_val_classes: set[str] = set()
    for val_class in raw_val_classes:
        if not isinstance(val_class, str) or not val_class.strip():
            raise ValueError(f"{module_id}: validation_classes items must be non-empty strings")
        if val_class in seen_val_classes:
            raise ValueError(f"{module_id}: duplicate validation_class {val_class!r}")
        seen_val_classes.add(val_class)
        validation_classes.append(val_class)

    worked_example = raw.get("worked_example")
    if not isinstance(worked_example, str) or not PRESET_ID_RE.fullmatch(worked_example):
        raise ValueError(f"{module_id}: invalid worked_example preset id {worked_example!r}")
    preset_path = root / "site_data" / "presets" / f"{worked_example}.json"
    if not preset_path.is_file():
        raise ValueError(
            f"{module_id}: worked_example preset file does not exist: {worked_example}"
        )

    raw_shortcuts = raw.get("shortcuts")
    if not isinstance(raw_shortcuts, list) or not raw_shortcuts:
        raise ValueError(f"{module_id}: shortcuts must be a non-empty list of strings")
    shortcuts: list[str] = []
    for s_index, item in enumerate(raw_shortcuts):
        text = _normalize_text(item)
        if not text:
            raise ValueError(f"{module_id}: shortcuts[{s_index}] must be non-empty")
        if DISALLOWED_DASH_RE.search(text):
            raise ValueError(f"{module_id}: shortcuts[{s_index}] must not contain em/en dashes")
        if DIGIT_RE.search(text):
            raise ValueError(f"{module_id}: shortcuts[{s_index}] must not contain digits")
        shortcuts.append(text)

    raw_drawn = raw.get("drawn_from")
    if not isinstance(raw_drawn, list) or not raw_drawn:
        raise ValueError(f"{module_id}: drawn_from must be a non-empty list of repository paths")
    drawn_from: list[str] = []
    for rel_path in raw_drawn:
        if not _is_repo_relative_path(rel_path):
            raise ValueError(f"{module_id}: invalid drawn_from path {rel_path!r}")
        if not (root / rel_path).is_file():
            raise ValueError(f"{module_id}: drawn_from file does not exist: {rel_path}")
        drawn_from.append(rel_path)

    return MethodModule(
        id=module_id,
        title=title,
        summary=summary,
        equations=equations,
        source_file=source_file,
        parameter_modules=tuple(parameter_modules),
        validation_classes=tuple(validation_classes),
        worked_example=worked_example,
        shortcuts=tuple(shortcuts),
        drawn_from=tuple(drawn_from),
    )


def load_methods_modules(
    path: Path = DEFAULT_METHODS_MODULES_PATH,
    *,
    root: Path = REPO_ROOT,
) -> tuple[MethodModule, ...]:
    """Read and validate the methods module reference YAML file."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("methods_modules YAML must be a mapping")

    if "schema" in data and data["schema"] != METHODS_MODULES_SCHEMA:
        raise ValueError(
            f"methods_modules schema must be {METHODS_MODULES_SCHEMA!r}, got {data['schema']!r}"
        )

    raw_modules = data.get("modules")
    if not isinstance(raw_modules, list) or not raw_modules:
        raise ValueError("methods_modules must define a non-empty modules list")

    registry_modules = frozenset(spec.module for spec in REGISTRY)
    seen_ids: set[str] = set()
    modules = [
        _validate_module(raw_module, index, seen_ids, registry_modules, root)
        for index, raw_module in enumerate(raw_modules)
    ]
    return tuple(modules)


def _extract_parameters_list(parameters: Any) -> Sequence[Mapping[str, Any]]:
    if isinstance(parameters, Mapping):
        raw = parameters.get("parameters", [])
        if not isinstance(raw, list):
            raise ValueError("parameters payload must contain a 'parameters' list")
        return raw
    if isinstance(parameters, Sequence) and not isinstance(parameters, (str, bytes)):
        return parameters
    raise ValueError("parameters must be a parameters.json mapping or sequence of parameter dicts")


def methods_payload(
    parameters: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    evidence: Mapping[str, Any],
    *,
    path: Path = DEFAULT_METHODS_MODULES_PATH,
    root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Build the JSON-ready methods module reference payload joined with live data."""
    modules = load_methods_modules(path, root=root)
    param_rows = _extract_parameters_list(parameters)

    by_param_module: dict[str, list[dict[str, str]]] = {}
    for row in param_rows:
        mod_key = str(row["module"])
        by_param_module.setdefault(mod_key, []).append(
            {
                "id": str(row["id"]),
                "name": str(row["name"]),
                "display": str(row["display"]),
                "source": str(row.get("source", "")),
            }
        )

    raw_classes = evidence.get("out_of_sample_classes") if isinstance(evidence, Mapping) else {}
    out_of_sample_classes = raw_classes if isinstance(raw_classes, Mapping) else {}

    out_modules: list[dict[str, Any]] = []
    for mod in modules:
        joined_params: list[dict[str, str]] = []
        for mod_key in mod.parameter_modules:
            joined_params.extend(by_param_module.get(mod_key, ()))

        joined_validation: list[dict[str, Any]] = []
        for class_key in mod.validation_classes:
            summary = out_of_sample_classes.get(class_key)
            if not isinstance(summary, Mapping):
                continue
            joined_validation.append(
                {
                    "key": class_key,
                    "label": str(summary["label"]),
                    "n": int(summary["n"]),
                    "mean_abs_error": float(summary["mean_abs_error"]),
                    "within_15pct": int(summary["within_15pct"]),
                }
            )

        entry = mod.to_dict()
        entry["parameters"] = joined_params
        entry["validation"] = joined_validation
        out_modules.append(entry)

    return {
        "schema": METHODS_MODULES_SCHEMA,
        "modules": out_modules,
    }


__all__ = [
    "DEFAULT_METHODS_MODULES_PATH",
    "METHODS_MODULES_SCHEMA",
    "MODULE_ORDER",
    "MethodEquation",
    "MethodModule",
    "load_methods_modules",
    "methods_payload",
]
