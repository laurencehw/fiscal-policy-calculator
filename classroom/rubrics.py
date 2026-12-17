"""Open instructor rubrics loader and validator for Classroom Mode.

Reads ``fiscal_model/data_files/classroom_rubrics.yaml`` and validates its
schema, entry identifiers (matching ``classroom/assignments/*.yaml`` plus
``lab``), sentence counts, dash rules, no-digit rule, and repository support
paths.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .engine import AssignmentLoader

RUBRICS_SCHEMA = "fiscal-policy-calculator/classroom-rubrics/v1"
LAB_RUBRIC_ID = "lab"
DEFAULT_RUBRICS_PATH = (
    Path(__file__).resolve().parents[1]
    / "fiscal_model"
    / "data_files"
    / "classroom_rubrics.yaml"
)

ENTRY_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
DISALLOWED_DASH_RE = re.compile(r"[\u2013\u2014]")
DIGIT_RE = re.compile(r"\d")

FULL_CREDIT_RANGE = (2, 4)
MISCONCEPTIONS_RANGE = (2, 3)
DEBRIEF_RANGE = (2, 3)


@dataclass(frozen=True)
class RubricEntry:
    """One validated Classroom rubric entry."""

    id: str
    full_credit: tuple[str, ...]
    misconceptions: tuple[str, ...]
    debrief: tuple[str, ...]
    drawn_from: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "full_credit": list(self.full_credit),
            "misconceptions": list(self.misconceptions),
            "debrief": list(self.debrief),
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


def _validate_text_list(
    entry_id: str,
    field: str,
    raw_items: Any,
    count_range: tuple[int, int],
) -> tuple[str, ...]:
    lo, hi = count_range
    if not isinstance(raw_items, list) or not (lo <= len(raw_items) <= hi):
        raise ValueError(f"{entry_id}: {field} must be a list of {lo} to {hi} items")
    items: list[str] = []
    for idx, raw_item in enumerate(raw_items):
        text = _normalize_text(raw_item)
        if not text:
            raise ValueError(f"{entry_id}: {field}[{idx}] must be a non-empty string")
        if DISALLOWED_DASH_RE.search(text):
            raise ValueError(
                f"{entry_id}: {field}[{idx}] must not contain em-dashes or en-dashes"
            )
        if DIGIT_RE.search(text):
            raise ValueError(f"{entry_id}: {field}[{idx}] must not contain digits")
        items.append(text)
    return tuple(items)


def _validate_entry(raw: Any, index: int, seen_ids: set[str]) -> RubricEntry:
    if not isinstance(raw, dict):
        raise ValueError(f"entry[{index}]: expected a mapping")

    raw_id = raw.get("id")
    if not isinstance(raw_id, str) or not ENTRY_ID_RE.fullmatch(raw_id):
        raise ValueError(f"{raw_id!r}: invalid rubric id")
    if raw_id in seen_ids:
        raise ValueError(f"{raw_id}: duplicate rubric id")
    seen_ids.add(raw_id)
    entry_id = raw_id

    full_credit = _validate_text_list(
        entry_id, "full_credit", raw.get("full_credit"), FULL_CREDIT_RANGE
    )
    misconceptions = _validate_text_list(
        entry_id, "misconceptions", raw.get("misconceptions"), MISCONCEPTIONS_RANGE
    )
    debrief = _validate_text_list(entry_id, "debrief", raw.get("debrief"), DEBRIEF_RANGE)

    raw_drawn = raw.get("drawn_from")
    if not isinstance(raw_drawn, list) or not raw_drawn:
        raise ValueError(f"{entry_id}: drawn_from must be a non-empty list of repository paths")
    drawn_from: list[str] = []
    for source_path in raw_drawn:
        if not _is_repo_relative_path(source_path):
            raise ValueError(f"{entry_id}: invalid drawn_from path {source_path!r}")
        drawn_from.append(source_path)

    return RubricEntry(
        id=entry_id,
        full_credit=full_credit,
        misconceptions=misconceptions,
        debrief=debrief,
        drawn_from=tuple(drawn_from),
    )


def expected_rubric_ids(loader: AssignmentLoader | None = None) -> tuple[str, ...]:
    """Assignment ids in loader order followed by the guided lab id."""
    assignment_loader = loader or AssignmentLoader()
    return (*assignment_loader.list_assignments(), LAB_RUBRIC_ID)


def load_rubrics(
    path: Path = DEFAULT_RUBRICS_PATH,
    *,
    expected_ids: Iterable[str] | None = None,
) -> tuple[RubricEntry, ...]:
    """Read and validate the classroom rubrics YAML file in YAML order."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("classroom rubrics YAML must be a mapping")

    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise ValueError("classroom rubrics entries must be a non-empty list")

    seen_ids: set[str] = set()
    entries = tuple(_validate_entry(raw, idx, seen_ids) for idx, raw in enumerate(raw_entries))

    expected = set(expected_rubric_ids()) if expected_ids is None else set(expected_ids)
    missing = sorted(expected - seen_ids)
    extra = sorted(seen_ids - expected)
    if missing or extra:
        raise ValueError(
            f"classroom rubrics ids do not match assignments plus {LAB_RUBRIC_ID!r} "
            f"(missing={missing}, extra={extra})"
        )

    return entries


def rubrics_payload(path: Path = DEFAULT_RUBRICS_PATH) -> dict[str, Any]:
    """Build the JSON-ready classroom rubrics payload in YAML order."""
    entries = load_rubrics(path)
    return {
        "schema": RUBRICS_SCHEMA,
        "entries": [entry.to_dict() for entry in entries],
    }


__all__ = [
    "DEBRIEF_RANGE",
    "DEFAULT_RUBRICS_PATH",
    "FULL_CREDIT_RANGE",
    "LAB_RUBRIC_ID",
    "MISCONCEPTIONS_RANGE",
    "RUBRICS_SCHEMA",
    "RubricEntry",
    "expected_rubric_ids",
    "load_rubrics",
    "rubrics_payload",
]
