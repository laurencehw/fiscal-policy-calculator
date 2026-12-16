"""Single-source glossary loader and validator.

Reads ``fiscal_model/data_files/glossary.yaml`` and validates its schema,
entry identifiers, group names and ordering, parameter registry references,
word limits, dash rules, internal links, and repository support paths.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from fiscal_model.parameter_registry import REGISTRY

GLOSSARY_SCHEMA = "fiscal-policy-calculator/glossary/v1"
DEFAULT_GLOSSARY_PATH = Path(__file__).resolve().parent / "data_files" / "glossary.yaml"

GROUP_ORDER: tuple[str, ...] = (
    "Budget scoring",
    "Tax behavior",
    "Macro feedback",
    "Who pays and long run",
    "Checking the numbers",
)

MAX_SHORT_DEF_WORDS = 40
MAX_PLAIN_EXPLANATION_WORDS = 70

ENTRY_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")


@dataclass(frozen=True)
class GlossaryEntry:
    """One validated glossary term."""

    id: str
    term: str
    group: str
    short_def: str
    plain_explanation: str | None
    parameter_ids: tuple[str, ...]
    related: tuple[str, ...]
    drawn_from: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "term": self.term,
            "group": self.group,
            "short_def": self.short_def,
            "plain_explanation": self.plain_explanation,
            "parameter_ids": list(self.parameter_ids),
            "related": list(self.related),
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


def _is_internal_route(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith("/"):
        return False
    if " " in value or "\\" in value:
        return False
    route_part = value.split("#", 1)[0].split("?", 1)[0]
    first_segment = route_part.lstrip("/").split("/", 1)[0]
    return bool(first_segment)


def _validate_prose(entry_id: str, field: str, text: str, max_words: int) -> None:
    if DISALLOWED_DASH_RE.search(text):
        raise ValueError(f"{entry_id}: {field} must not contain em-dashes or en-dashes")
    word_count = len(text.split())
    if word_count > max_words:
        raise ValueError(f"{entry_id}: {field} has {word_count} words (max {max_words})")


def _validate_entry(
    raw: Any,
    index: int,
    seen_ids: set[str],
    known_params: frozenset[str],
) -> GlossaryEntry:
    if not isinstance(raw, dict):
        raise ValueError(f"entry[{index}]: expected a mapping")

    raw_id = raw.get("id")
    if not isinstance(raw_id, str) or not ENTRY_ID_RE.fullmatch(raw_id):
        raise ValueError(f"{raw_id!r}: invalid glossary id; expected kebab-case")
    if raw_id.startswith("tier-"):
        raise ValueError(f"{raw_id}: id must not start with 'tier-' (reserved for benchmark tiers)")
    if raw_id in seen_ids:
        raise ValueError(f"{raw_id}: duplicate glossary id")
    seen_ids.add(raw_id)
    entry_id = raw_id

    term = _normalize_text(raw.get("term"))
    if not term:
        raise ValueError(f"{entry_id}: term must be a non-empty string")
    if DISALLOWED_DASH_RE.search(term):
        raise ValueError(f"{entry_id}: term must not contain em-dashes or en-dashes")

    group = raw.get("group")
    if not isinstance(group, str) or group not in GROUP_ORDER:
        raise ValueError(f"{entry_id}: unknown group {group!r}; expected one of {list(GROUP_ORDER)}")

    short_def = _normalize_text(raw.get("short_def"))
    if not short_def:
        raise ValueError(f"{entry_id}: short_def must be a non-empty string")
    _validate_prose(entry_id, "short_def", short_def, MAX_SHORT_DEF_WORDS)

    raw_plain = raw.get("plain_explanation")
    plain_explanation: str | None
    if raw_plain is None:
        plain_explanation = None
    else:
        plain_explanation = _normalize_text(raw_plain)
        if not plain_explanation:
            raise ValueError(f"{entry_id}: plain_explanation must be omitted or non-empty")
        _validate_prose(
            entry_id, "plain_explanation", plain_explanation, MAX_PLAIN_EXPLANATION_WORDS
        )

    raw_params = raw.get("parameter_ids", [])
    if raw_params is None:
        raw_params = []
    if not isinstance(raw_params, list):
        raise ValueError(f"{entry_id}: parameter_ids must be a list")
    parameter_ids: list[str] = []
    seen_params: set[str] = set()
    for param_id in raw_params:
        if not isinstance(param_id, str) or param_id not in known_params:
            raise ValueError(f"{entry_id}: unknown parameter_id {param_id!r}")
        if param_id in seen_params:
            raise ValueError(f"{entry_id}: duplicate parameter_id {param_id!r}")
        seen_params.add(param_id)
        parameter_ids.append(param_id)

    raw_related = raw.get("related")
    if not isinstance(raw_related, list) or not raw_related:
        raise ValueError(f"{entry_id}: related must be a non-empty list of site paths")
    related: list[str] = []
    for rel in raw_related:
        if not _is_internal_route(rel):
            raise ValueError(f"{entry_id}: invalid related path {rel!r}")
        related.append(rel)

    raw_drawn = raw.get("drawn_from")
    if not isinstance(raw_drawn, list) or not raw_drawn:
        raise ValueError(f"{entry_id}: drawn_from must be a non-empty list of repository paths")
    drawn_from: list[str] = []
    for source_path in raw_drawn:
        if not _is_repo_relative_path(source_path):
            raise ValueError(f"{entry_id}: invalid drawn_from path {source_path!r}")
        drawn_from.append(source_path)

    return GlossaryEntry(
        id=entry_id,
        term=term,
        group=group,
        short_def=short_def,
        plain_explanation=plain_explanation,
        parameter_ids=tuple(parameter_ids),
        related=tuple(related),
        drawn_from=tuple(drawn_from),
    )


def load_glossary(path: Path = DEFAULT_GLOSSARY_PATH) -> tuple[GlossaryEntry, ...]:
    """Read and validate the glossary YAML file, returning entries in YAML order."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("glossary YAML must be a mapping")

    if "groups" in data:
        raw_groups = data["groups"]
        if not isinstance(raw_groups, list) or tuple(raw_groups) != GROUP_ORDER:
            raise ValueError(f"glossary groups must match {list(GROUP_ORDER)}")

    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise ValueError("glossary entries must be a non-empty list")

    known_params = frozenset(spec.id for spec in REGISTRY)
    seen_ids: set[str] = set()
    entries: list[GlossaryEntry] = []
    last_group_index = -1
    for index, raw_entry in enumerate(raw_entries):
        entry = _validate_entry(raw_entry, index, seen_ids, known_params)
        group_index = GROUP_ORDER.index(entry.group)
        if group_index < last_group_index:
            raise ValueError(
                f"{entry.id}: group {entry.group!r} appears out of order "
                f"(expected groups in order {list(GROUP_ORDER)})"
            )
        last_group_index = group_index
        entries.append(entry)

    return tuple(entries)


def glossary_payload(path: Path = DEFAULT_GLOSSARY_PATH) -> dict[str, Any]:
    """Build the JSON-ready glossary payload in YAML order."""
    entries = load_glossary(path)
    return {
        "schema": GLOSSARY_SCHEMA,
        "groups": list(GROUP_ORDER),
        "entries": [entry.to_dict() for entry in entries],
    }


__all__ = [
    "DEFAULT_GLOSSARY_PATH",
    "GLOSSARY_SCHEMA",
    "GROUP_ORDER",
    "MAX_PLAIN_EXPLANATION_WORDS",
    "MAX_SHORT_DEF_WORDS",
    "GlossaryEntry",
    "glossary_payload",
    "load_glossary",
]
