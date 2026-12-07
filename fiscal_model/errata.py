"""Permanent errata record loader and validator.

Reads ``fiscal_model/data_files/errata.json`` and validates its schema,
entry identifiers, severities, ISO dates, descending sort order, references,
and repository support citations. Raises ``ValueError`` naming the offending
entry id on any violation.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

ERRATA_SCHEMA = "fiscal-policy-calculator/errata/v1"
DEFAULT_ERRATA_PATH = Path(__file__).resolve().parent / "data_files" / "errata.json"

VALID_SEVERITIES: frozenset[str] = frozenset(
    {"substantive", "methodological", "provenance", "editorial"}
)
VALID_REPORTED_BY: frozenset[str] = frozenset(
    {"outside reader", "outside review", "self-audit"}
)
REQUIRED_ENTRY_FIELDS: tuple[str, ...] = (
    "id",
    "date_logged",
    "severity",
    "affected_surfaces",
    "affected_presets",
    "snapshot_before",
    "snapshot_after",
    "summary",
    "reported_by",
    "reference",
    "support",
)

ENTRY_ID_RE = re.compile(r"^ERR-\d{4}-\d{3}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SNAPSHOT_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[0-9a-f]{12}$")
PR_URL_RE = re.compile(
    r"^https://github\.com/laurencehw/fiscal-policy-calculator/pull/[1-9]\d*$"
)
MAX_SUPPORT_QUOTE_WORDS = 15


def _is_repo_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    if value.startswith("/") or "\\" in value:
        return False
    parts = value.split("/")
    return all(part and part not in {".", ".."} for part in parts)


def _validate_iso_date(entry_id: str, value: Any) -> str:
    if not isinstance(value, str) or not ISO_DATE_RE.fullmatch(value):
        raise ValueError(f"{entry_id}: malformed date_logged {value!r}; expected YYYY-MM-DD")
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{entry_id}: invalid calendar date_logged {value!r}") from exc
    return value


def _validate_snapshot_id(entry_id: str, field: str, value: Any) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not SNAPSHOT_ID_RE.fullmatch(value):
        raise ValueError(f"{entry_id}: invalid {field} {value!r}")


def _validate_entry(entry: Any, index: int, seen_ids: set[str]) -> str:
    if not isinstance(entry, dict):
        raise ValueError(f"entry[{index}]: expected an object")

    raw_id = entry.get("id")
    if not isinstance(raw_id, str) or not ENTRY_ID_RE.fullmatch(raw_id):
        raise ValueError(f"{raw_id!r}: invalid errata id; expected ERR-YYYY-NNN")
    entry_id = raw_id
    if entry_id in seen_ids:
        raise ValueError(f"{entry_id}: duplicate errata id")
    seen_ids.add(entry_id)

    missing = [field for field in REQUIRED_ENTRY_FIELDS if field not in entry]
    if missing:
        raise ValueError(f"{entry_id}: missing required fields: {', '.join(missing)}")

    date_logged = _validate_iso_date(entry_id, entry["date_logged"])

    severity = entry["severity"]
    if severity not in VALID_SEVERITIES:
        raise ValueError(
            f"{entry_id}: invalid severity {severity!r}; expected one of {sorted(VALID_SEVERITIES)}"
        )

    surfaces = entry["affected_surfaces"]
    if (
        not isinstance(surfaces, list)
        or not surfaces
        or any(not isinstance(s, str) or not s.startswith("/") for s in surfaces)
    ):
        raise ValueError(f"{entry_id}: affected_surfaces must be a non-empty list of site paths")

    presets = entry["affected_presets"]
    if not isinstance(presets, list) or any(
        not isinstance(slug, str) or not slug.strip() for slug in presets
    ):
        raise ValueError(f"{entry_id}: affected_presets must be a list of preset slugs")

    _validate_snapshot_id(entry_id, "snapshot_before", entry["snapshot_before"])
    _validate_snapshot_id(entry_id, "snapshot_after", entry["snapshot_after"])

    summary = entry["summary"]
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError(f"{entry_id}: summary must be a non-empty string")

    reported_by = entry["reported_by"]
    if reported_by not in VALID_REPORTED_BY:
        raise ValueError(
            f"{entry_id}: invalid reported_by {reported_by!r}; "
            f"expected one of {sorted(VALID_REPORTED_BY)}"
        )

    reference = entry["reference"]
    if reference is not None and not (
        (isinstance(reference, str) and PR_URL_RE.fullmatch(reference))
        or _is_repo_relative_path(reference)
    ):
        raise ValueError(
            f"{entry_id}: reference must be null, a repository-relative path, "
            "or a pull request URL on this repository"
        )

    support = entry["support"]
    if not isinstance(support, dict):
        raise ValueError(f"{entry_id}: support must be an object with path and quote")
    support_path = support.get("path")
    support_quote = support.get("quote")
    if not _is_repo_relative_path(support_path):
        raise ValueError(f"{entry_id}: support.path must be a repository-relative file path")
    if not isinstance(support_quote, str) or not support_quote.strip():
        raise ValueError(f"{entry_id}: support.quote must be a non-empty string")
    if len(support_quote.split()) > MAX_SUPPORT_QUOTE_WORDS:
        raise ValueError(
            f"{entry_id}: support.quote exceeds {MAX_SUPPORT_QUOTE_WORDS} words"
        )

    return date_logged


def errata_payload(path: Path = DEFAULT_ERRATA_PATH) -> dict[str, Any]:
    """Read and validate the errata JSON file, returning its exportable payload."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("errata file must be a JSON object")
    if data.get("schema") != ERRATA_SCHEMA:
        raise ValueError(
            f"unexpected errata schema {data.get('schema')!r}; expected {ERRATA_SCHEMA!r}"
        )
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("errata entries must be a list")

    seen_ids: set[str] = set()
    previous_date: str | None = None
    for index, entry in enumerate(entries):
        date_logged = _validate_entry(entry, index, seen_ids)
        if previous_date is not None and date_logged > previous_date:
            raise ValueError(
                f"{entry['id']}: entries must be sorted newest first "
                f"({date_logged} after {previous_date})"
            )
        previous_date = date_logged

    return {"schema": ERRATA_SCHEMA, "entries": entries}
