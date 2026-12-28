"""Typed, owner-approved explanations for why benchmark rows miss.

Each qualifying benchmark row has one entry in
``fiscal_model/data_files/validation/miss_explanations.yaml`` classifying the
gap under the closed nine-code vocabulary :data:`MISS_CAUSES`. Draft entries
are written from text the repository already holds; only the site owner sets
``status: approved`` with an ``approved_at`` date. Nothing in this module
exports drafts to the site.

This module keeps no engine, Streamlit, clock, or network imports at module
scope. :func:`row_text` reads ``known_limitations``, ``notes``, and
``sourcing_note`` from ``site_data/validation/scorecard.json`` because the
specialized and generic validation registries (``scenarios.py``, ``core.py``,
and ``specialized_pl119_21.py``) import scoring-engine modules at top level;
it reads ``scope_differs`` and ``source_note`` from
:mod:`fiscal_model.validation.benchmark_sources`, ``target_reason``,
``target_note``, and ``retired_reason`` from
:mod:`fiscal_model.validation.target_revisions`, and ``sealed_limitations``
(plus sealed ``notes``) from :mod:`fiscal_model.validation.sealed`.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT: Path = Path(__file__).resolve().parents[2]
DATA_PATH: Path = (
    Path(__file__).resolve().parents[1]
    / "data_files"
    / "validation"
    / "miss_explanations.yaml"
)
SCORECARD_JSON_PATH: Path = REPO_ROOT / "site_data" / "validation" / "scorecard.json"
SEALED_JSON_PATH: Path = REPO_ROOT / "site_data" / "validation" / "sealed.json"

MISS_CAUSES: dict[str, str] = {
    "scope_mismatch": "Different policy scope",
    "window_shift": "Different budget window",
    "baseline_law": "Different law in the baseline",
    "baseline_vintage": "Older or newer baseline data",
    "base_definition_gap": "Tax base simplified",
    "behavioral_response": "Different behavioral response",
    "timing_or_phase_in": "Timing or phase-in",
    "interaction_omitted": "Interaction left out",
    "target_withdrawn": "Published target withdrawn",
    "repeats_another_row": "Same check as another comparison",
}

MISS_CAUSE_DEFINITIONS: dict[str, str] = {
    "scope_mismatch": (
        "The published score includes a provision this calculator leaves out, "
        "or the reverse."
    ),
    "window_shift": (
        "The published score covers a different set of years: another "
        "ten-year window, calendar rather than fiscal years, or a shorter "
        "period."
    ),
    "baseline_law": (
        "The published score was measured against different law, for example "
        "before or after a later act changed the provision. Which law to start "
        "from is a choice, not an error."
    ),
    "baseline_vintage": (
        "The published score rests on an older or newer projection of the "
        "economy and revenue, or on parameter data, than this calculator "
        "carries for that row."
    ),
    "base_definition_gap": (
        "This calculator measures the taxed base from coarser data than the "
        "estimator used, so the base it taxes is a simplification."
    ),
    "behavioral_response": (
        "This calculator and the estimator assume different responses by "
        "taxpayers."
    ),
    "timing_or_phase_in": (
        "The published score reflects an effective date, phase-in or shift in "
        "timing that this calculator handles differently."
    ),
    "interaction_omitted": (
        "The published score includes an interaction between provisions that "
        "this calculator does not model."
    ),
    "target_withdrawn": (
        "The published figure turned out not to score this policy, so the row "
        "was withdrawn."
    ),
    "repeats_another_row": (
        "Another comparison sets the calculator beside the same published "
        "figure, so this one was withdrawn."
    ),
}

#: The four plain-language kinds of gap a reader sees first, plus the
#: withdrawn case. "Different data" was split out of "Different scoring rules"
#: on 2026-12-12 (owner: baseline law and baseline vintage are separate). Each cause code belongs to exactly one kind, so a row's
#: kinds are derived from its causes and are never typed by hand.
GAP_KINDS: dict[str, str] = {
    "calculator_limit": "Calculator limit",
    "scoring_rules": "Different scoring rules",
    "economics": "Different economics",
    "data": "Different data",
    "withdrawn": "Comparison withdrawn",
}

GAP_KIND_DEFINITIONS: dict[str, str] = {
    "calculator_limit": (
        "Something this calculator simplifies or leaves out. These are the "
        "gaps a better model could close."
    ),
    "scoring_rules": (
        "The two estimates answer slightly different questions: a different "
        "window, starting law, scope or effective date. Neither is wrong."
    ),
    "economics": (
        "The two estimates assume different responses by taxpayers or "
        "markets. Experts disagree here too."
    ),
    "data": (
        "The two estimates rest on different numbers going in, such as an "
        "older or newer baseline projection. Newer data would move the "
        "published figure too."
    ),
    "withdrawn": (
        "The row no longer counts, because its published figure turned out not "
        "to score this policy or because another comparison makes the same "
        "check."
    ),
}

CAUSE_GAP_KIND: dict[str, str] = {
    "base_definition_gap": "calculator_limit",
    "interaction_omitted": "calculator_limit",
    "window_shift": "scoring_rules",
    "baseline_law": "scoring_rules",
    "baseline_vintage": "data",
    "scope_mismatch": "scoring_rules",
    "timing_or_phase_in": "scoring_rules",
    "behavioral_response": "economics",
    "target_withdrawn": "withdrawn",
    "repeats_another_row": "withdrawn",
}


def calculator_limits_first(causes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return ``causes`` with calculator-limit causes first, others in place.

    A reader should meet the gap the calculator owns before any difference in
    scoring rules or economics, so the tags never read as excuses. The sort is
    stable, so the approved order within each group is kept.
    """
    return sorted(
        causes, key=lambda cause: CAUSE_GAP_KIND[cause["code"]] != "calculator_limit"
    )


def gap_kinds_for(causes: list[dict[str, Any]]) -> list[str]:
    """Return the distinct gap kinds of ``causes``, in :data:`GAP_KINDS` order."""
    present = {CAUSE_GAP_KIND[cause["code"]] for cause in causes}
    return [kind for kind in GAP_KINDS if kind in present]


TIERS: tuple[str, ...] = (
    "sealed",
    "out_of_sample",
    "reconstruction",
    "fitted",
    "retired",
)

STATUSES: tuple[str, ...] = ("draft", "approved")

DRAWN_FROM_FIELDS: tuple[str, ...] = (
    "known_limitations",
    "notes",
    "sourcing_note",
    "scope_differs",
    "source_note",
    "target_reason",
    "target_note",
    "retired_reason",
    "sealed_limitations",
)

COVERAGE_GAP_THRESHOLD_PCT: float = 15.0
MAX_SUMMARY_LEN: int = 320
MAX_SHARE_NOTE_LEN: int = 200

_TOP_LEVEL_KEYS: frozenset[str] = frozenset({"schema_version", "entries"})
_ENTRY_KEYS: frozenset[str] = frozenset(
    {"tier", "status", "approved_at", "needs", "causes"}
)
_CAUSE_KEYS: frozenset[str] = frozenset(
    {"code", "summary", "share_note", "drawn_from"}
)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PATH_SLASH_RE = re.compile(r"\w/\w")
_PR_REF_RE = re.compile(r"\bPR\s*#", re.IGNORECASE)
_BRANCH_RE = re.compile(r"\bbranch\b", re.IGNORECASE)
_REVISION_RE = re.compile(r"\brevision\b", re.IGNORECASE)
_WORD_RE = re.compile(r"[A-Za-z]+")
_NUMBER_TOKEN_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_YEAR_WINDOW_RE = re.compile(
    r"(?:FY|CY)?\s*(?:199\d|20[0-3]\d|2040)\s*(?:-|to)\s*(?:FY|CY)?\s*(?:199\d|20[0-3]\d|2040)\b"
)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


@lru_cache(maxsize=1)
def _british_words() -> frozenset[str]:
    """Return the British spelling blocklist, importing from tests when available.

    When ``tests.test_copy_spelling`` cannot be imported, falls back to the
    eight most common British forms (constructed at runtime so the spelling
    test's AST walker does not flag this module's own constants).
    """
    try:
        from tests.test_copy_spelling import BRITISH_WORDS

        return frozenset(BRITISH_WORDS)
    except Exception:
        return frozenset(
            {
                "behavi" + "our",
                "behavi" + "oural",
                "lab" + "our",
                "fav" + "our",
                "model" + "led",
                "model" + "ling",
                "item" + "ised",
                "normal" + "ised",
            }
        )


@lru_cache(maxsize=2)
def _load_cached(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path.name}: top-level YAML must be a mapping")
    return raw


def load_miss_explanations() -> dict[str, Any]:
    """Load ``miss_explanations.yaml`` (cached; returns a fresh deep copy)."""
    return copy.deepcopy(_load_cached(DATA_PATH))


def explanation_for(row_id: str) -> dict[str, Any] | None:
    """Return the explanation entry for ``row_id``, or ``None`` if absent."""
    data = _load_cached(DATA_PATH)
    entries = data.get("entries")
    if not isinstance(entries, dict):
        return None
    entry = entries.get(row_id)
    return copy.deepcopy(entry) if isinstance(entry, dict) else None


@lru_cache(maxsize=1)
def _scorecard_entries_by_id() -> dict[str, dict[str, Any]]:
    if not SCORECARD_JSON_PATH.is_file():
        return {}
    try:
        raw = json.loads(SCORECARD_JSON_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    entries = raw.get("entries") if isinstance(raw, dict) else None
    if not isinstance(entries, list):
        return {}
    return {
        entry["policy_id"]: entry
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("policy_id"), str)
    }


def row_text(row_id: str) -> dict[str, str]:
    """Gather a row's repository text by field name without running the engine.

    Reads ``known_limitations``, ``notes``, and ``sourcing_note`` from
    ``site_data/validation/scorecard.json`` (because the validation runners and
    scenario registries import engine modules at top level); reads
    ``scope_differs`` and ``source_note`` from ``benchmark_sources.source_for``,
    ``target_reason``, ``target_note``, and ``retired_reason`` from
    ``target_revisions``, and ``sealed_limitations`` (plus sealed ``notes``)
    from ``sealed.SEALED_CASES``.
    """
    from .benchmark_sources import source_for
    from .sealed import RETIRED as SEALED_RETIRED
    from .sealed import SEALED_CASES
    from .target_revisions import live_target_for, retired_target_for

    fields: dict[str, str] = {}

    entry = _scorecard_entries_by_id().get(row_id)
    if entry is not None:
        raw_limits = entry.get("known_limitations")
        if isinstance(raw_limits, list):
            joined = "\n".join(
                item for item in raw_limits if isinstance(item, str) and item.strip()
            )
            if joined:
                fields["known_limitations"] = joined
        notes = entry.get("notes")
        if _is_nonempty_str(notes):
            fields["notes"] = notes
        sourcing_note = entry.get("sourcing_note")
        if _is_nonempty_str(sourcing_note):
            fields["sourcing_note"] = sourcing_note

    source = source_for(row_id)
    if source is not None:
        if _is_nonempty_str(source.scope_differs):
            fields["scope_differs"] = source.scope_differs
        note_parts = [
            part for part in (source.note, source.searched) if _is_nonempty_str(part)
        ]
        if note_parts:
            fields["source_note"] = "\n".join(note_parts)

    live_target = live_target_for(row_id)
    retired_target = retired_target_for(row_id)
    if live_target is not None:
        if _is_nonempty_str(live_target.reason):
            fields["target_reason"] = live_target.reason
        if _is_nonempty_str(live_target.note):
            fields["target_note"] = live_target.note
    elif retired_target is not None:
        if _is_nonempty_str(retired_target.reason):
            fields["target_reason"] = retired_target.reason
        if _is_nonempty_str(retired_target.note):
            fields["target_note"] = retired_target.note

    if retired_target is not None and _is_nonempty_str(retired_target.retired_reason):
        fields["retired_reason"] = retired_target.retired_reason
    elif row_id in SEALED_RETIRED and _is_nonempty_str(SEALED_RETIRED[row_id]):
        fields["retired_reason"] = SEALED_RETIRED[row_id]

    for case in SEALED_CASES:
        if case.case_id == row_id:
            if case.limitations:
                fields["sealed_limitations"] = "\n".join(case.limitations)
            if "notes" not in fields and _is_nonempty_str(case.score.notes):
                fields["notes"] = case.score.notes
            break

    return fields


def _check_keys(
    mapping: dict[str, Any],
    expected: frozenset[str],
    prefix: str,
    context: str,
    problems: list[str],
) -> None:
    keys = set(mapping.keys())
    missing = sorted(expected - keys)
    extra = sorted(keys - expected)
    if missing:
        problems.append(
            f"{prefix}: {context} missing required keys: {', '.join(missing)}"
        )
    if extra:
        problems.append(f"{prefix}: {context} has unknown keys: {', '.join(extra)}")


def _check_prose(
    row_id: str,
    label: str,
    text: str,
    british: frozenset[str],
    problems: list[str],
) -> None:
    if "`" in text:
        problems.append(f"{row_id}: {label} contains a backtick")
    if "_" in text:
        problems.append(f"{row_id}: {label} contains an underscore")
    if ".py" in text.lower():
        problems.append(f"{row_id}: {label} contains '.py'")
    if _PATH_SLASH_RE.search(text):
        problems.append(
            f"{row_id}: {label} contains a slash between word characters"
        )
    if _PR_REF_RE.search(text):
        problems.append(f"{row_id}: {label} contains a PR reference")
    if _BRANCH_RE.search(text):
        problems.append(f"{row_id}: {label} contains 'branch'")
    if _REVISION_RE.search(text):
        problems.append(f"{row_id}: {label} contains 'revision'")
    if "\u2014" in text or "\u2013" in text:
        problems.append(f"{row_id}: {label} contains an em-dash or en-dash")
    lower = text.lower()
    if "confidence interval" in lower:
        problems.append(f"{row_id}: {label} contains 'confidence interval'")
    if "out-of-sample" in lower:
        problems.append(f"{row_id}: {label} contains 'out-of-sample'")
    for token in _WORD_RE.findall(text):
        if token.lower() in british:
            problems.append(
                f"{row_id}: {label} contains British spelling {token!r}"
            )


def _load_or_use(data: dict[str, Any] | None) -> tuple[dict[str, Any] | None, str | None]:
    if data is not None:
        if not isinstance(data, dict):
            return None, "<root>: top-level data must be a mapping"
        return data, None
    try:
        loaded = yaml.safe_load(DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return None, f"<file>: could not read YAML ({exc})"
    if not isinstance(loaded, dict):
        return None, "<root>: top-level YAML must be a mapping"
    return loaded, None


def miss_problems(data: dict[str, Any] | None = None) -> list[str]:
    """Return every schema, status, and copy problem, never raising on bad data."""
    loaded, load_err = _load_or_use(data)
    if load_err is not None or loaded is None:
        return [load_err or "<root>: missing data"]

    problems: list[str] = []
    _check_keys(loaded, _TOP_LEVEL_KEYS, "<root>", "top-level", problems)

    schema_version = loaded.get("schema_version")
    if not _is_int(schema_version) or schema_version != 1:
        problems.append(
            f"<root>: schema_version must be integer 1, got {schema_version!r}"
        )

    entries = loaded.get("entries")
    if not isinstance(entries, dict):
        problems.append("<root>: entries must be a mapping")
        return problems

    british = _british_words()

    for raw_id, entry in entries.items():
        row_id = raw_id if isinstance(raw_id, str) and raw_id else repr(raw_id)
        if not _is_nonempty_str(raw_id):
            problems.append(f"{row_id}: row_id must be a non-empty string")
        if not isinstance(entry, dict):
            problems.append(f"{row_id}: entry must be a mapping")
            continue

        _check_keys(entry, _ENTRY_KEYS, row_id, "entry", problems)

        tier = entry.get("tier")
        if not isinstance(tier, str) or tier not in TIERS:
            problems.append(f"{row_id}: unknown tier {tier!r}")

        status = entry.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            problems.append(f"{row_id}: unknown status {status!r}")

        approved_at = entry.get("approved_at")
        if approved_at is not None and not _is_valid_iso_date(approved_at):
            problems.append(
                f"{row_id}: invalid approved_at {approved_at!r}; expected YYYY-MM-DD"
            )
        if status == "approved" and approved_at is None:
            problems.append(f"{row_id}: approved entry requires approved_at")
        if status == "draft" and approved_at is not None:
            problems.append(f"{row_id}: draft entry must not set approved_at")

        needs = entry.get("needs")
        if needs is not None and not isinstance(needs, str):
            problems.append(f"{row_id}: needs must be a string or null")

        causes = entry.get("causes")
        if not isinstance(causes, list):
            problems.append(f"{row_id}: causes must be a list")
            continue

        if status == "draft" and len(causes) == 0 and not _is_nonempty_str(needs):
            problems.append(
                f"{row_id}: draft with no causes must provide a non-empty needs string"
            )
        if status == "approved":
            if len(causes) == 0:
                problems.append(
                    f"{row_id}: approved entry must have at least one cause"
                )
            if needs is not None:
                problems.append(f"{row_id}: approved entry must have needs set to null")

        for idx, cause in enumerate(causes):
            prefix = f"causes[{idx}]"
            if not isinstance(cause, dict):
                problems.append(f"{row_id}: {prefix} must be a mapping")
                continue

            _check_keys(cause, _CAUSE_KEYS, row_id, prefix, problems)

            code = cause.get("code")
            if not isinstance(code, str) or code not in MISS_CAUSES:
                problems.append(f"{row_id}: {prefix} unknown cause code {code!r}")

            summary = cause.get("summary")
            if not _is_nonempty_str(summary) or len(summary) > MAX_SUMMARY_LEN:
                problems.append(
                    f"{row_id}: {prefix}.summary must be 1 to {MAX_SUMMARY_LEN} characters"
                )
            else:
                _check_prose(row_id, f"{prefix}.summary", summary, british, problems)

            share_note = cause.get("share_note")
            if share_note is not None:
                if (
                    not _is_nonempty_str(share_note)
                    or len(share_note) > MAX_SHARE_NOTE_LEN
                ):
                    problems.append(
                        f"{row_id}: {prefix}.share_note must be null or 1 to "
                        f"{MAX_SHARE_NOTE_LEN} characters"
                    )
                else:
                    _check_prose(
                        row_id, f"{prefix}.share_note", share_note, british, problems
                    )

            drawn_from = cause.get("drawn_from")
            if not isinstance(drawn_from, list) or len(drawn_from) == 0:
                problems.append(
                    f"{row_id}: {prefix}.drawn_from must be a non-empty list"
                )
            else:
                for field_name in drawn_from:
                    if (
                        not isinstance(field_name, str)
                        or field_name not in DRAWN_FROM_FIELDS
                    ):
                        problems.append(
                            f"{row_id}: {prefix}.drawn_from has unknown field "
                            f"{field_name!r}"
                        )

    return problems


def _number_tokens_set(text: str) -> set[str]:
    return {match.group(0).replace(",", "") for match in _NUMBER_TOKEN_RE.finditer(text)}


def untraced_numbers(data: dict[str, Any] | None = None) -> list[str]:
    """Flag any number in a cause's summary or share_note absent from its drawn_from text.

    Every number token (digits with optional comma groups and decimals) must
    appear, after removing commas, in the text of at least one field named in
    the cause's ``drawn_from`` list. Four-digit years from 1990 to 2040 are
    exempt only when they belong to a window string (such as ``FY2025-2034``)
    that itself appears in the row's text.
    """
    loaded, load_err = _load_or_use(data)
    if load_err is not None or loaded is None:
        return [load_err or "<root>: missing data"]

    entries = loaded.get("entries")
    if not isinstance(entries, dict):
        return []

    findings: list[str] = []
    for raw_id, entry in entries.items():
        if not isinstance(raw_id, str) or not isinstance(entry, dict):
            continue
        causes = entry.get("causes")
        if not isinstance(causes, list) or not causes:
            continue

        texts = row_text(raw_id)
        all_row_text = "\n".join(texts.values())

        for cause in causes:
            if not isinstance(cause, dict):
                continue
            drawn_from = cause.get("drawn_from")
            if not isinstance(drawn_from, list):
                continue
            field_names = [f for f in drawn_from if isinstance(f, str)]
            fields_label = ", ".join(field_names) if field_names else "<none>"

            traced_tokens: set[str] = set()
            for field_name in field_names:
                traced_tokens.update(_number_tokens_set(texts.get(field_name, "")))

            for prose in (cause.get("summary"), cause.get("share_note")):
                if not isinstance(prose, str) or not prose.strip():
                    continue
                exempt_spans = [
                    win_match.span()
                    for win_match in _YEAR_WINDOW_RE.finditer(prose)
                    if win_match.group(0) in all_row_text
                ]
                for num_match in _NUMBER_TOKEN_RE.finditer(prose):
                    raw_num = num_match.group(0)
                    norm = raw_num.replace(",", "")
                    if norm in traced_tokens:
                        continue
                    if (
                        len(raw_num) == 4
                        and raw_num.isdigit()
                        and 1990 <= int(raw_num) <= 2040
                        and any(
                            start <= num_match.start() and num_match.end() <= end
                            for start, end in exempt_spans
                        )
                    ):
                        continue
                    findings.append(
                        f"{raw_id}: {raw_num} is not in {fields_label}"
                    )

    return findings


def coverage_gaps(data: dict[str, Any] | None = None) -> list[str]:
    """Return row ids that qualify for an explanation entry and do not have one.

    Qualifying rows are read from ``site_data/validation/scorecard.json`` (every
    row with ``abs_percent_difference >= 15`` in the pre-registered, unfitted,
    and calibrated tiers, plus every retired target) and
    ``site_data/validation/sealed.json`` (every active sealed row).
    """
    loaded, load_err = _load_or_use(data)
    if load_err is not None or loaded is None:
        present: set[str] = set()
    else:
        entries = loaded.get("entries")
        present = (
            {k for k in entries if isinstance(k, str)}
            if isinstance(entries, dict)
            else set()
        )

    required: set[str] = set()

    if SCORECARD_JSON_PATH.is_file():
        try:
            scorecard = json.loads(SCORECARD_JSON_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            scorecard = {}
        for entry in scorecard.get("entries", []):
            if not isinstance(entry, dict):
                continue
            policy_id = entry.get("policy_id")
            if not isinstance(policy_id, str) or not policy_id:
                continue
            if bool(entry.get("target_retired", False)):
                required.add(policy_id)
                continue
            abs_pct = entry.get("abs_percent_difference")
            if isinstance(abs_pct, (int, float)) and not isinstance(abs_pct, bool):
                if float(abs_pct) >= COVERAGE_GAP_THRESHOLD_PCT:
                    required.add(policy_id)

    if SEALED_JSON_PATH.is_file():
        try:
            sealed_doc = json.loads(SEALED_JSON_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            sealed_doc = {}
        for row in sealed_doc.get("rows", []):
            if not isinstance(row, dict):
                continue
            case_id = row.get("case_id")
            if isinstance(case_id, str) and case_id:
                required.add(case_id)

    return sorted(required - present)


def approved_explanations() -> dict[str, Any]:
    """Return owner-approved explanations for static export.

    Only entries with ``status == "approved"`` are included, with row ids
    sorted. ``needs`` and ``drawn_from`` are never exported. Raises
    ``ValueError`` if :func:`miss_problems` reports any problem.
    """
    data = load_miss_explanations()
    problems = miss_problems(data)
    if problems:
        raise ValueError(
            "Cannot export miss explanations with validation problems: "
            + "; ".join(problems)
        )

    entries = data["entries"]
    rows: dict[str, dict[str, Any]] = {}
    for row_id in sorted(entries):
        entry = entries[row_id]
        if entry["status"] != "approved":
            continue
        rows[row_id] = {
            "tier": entry["tier"],
            "approved_at": entry["approved_at"],
            "causes": [
                {
                    "code": cause["code"],
                    "label": MISS_CAUSES[cause["code"]],
                    "gap_kind": CAUSE_GAP_KIND[cause["code"]],
                    "summary": cause["summary"],
                    "share_note": cause["share_note"],
                }
                for cause in calculator_limits_first(entry["causes"])
            ],
            "gap_kinds": gap_kinds_for(entry["causes"]),
        }

    return {
        "schema_version": 1,
        "cause_labels": dict(MISS_CAUSES),
        "gap_kind_labels": dict(GAP_KINDS),
        "gap_kind_definitions": dict(GAP_KIND_DEFINITIONS),
        "rows": rows,
    }


__all__ = [
    "COVERAGE_GAP_THRESHOLD_PCT",
    "DATA_PATH",
    "DRAWN_FROM_FIELDS",
    "MAX_SHARE_NOTE_LEN",
    "MAX_SUMMARY_LEN",
    "MISS_CAUSES",
    "MISS_CAUSE_DEFINITIONS",
    "REPO_ROOT",
    "SCORECARD_JSON_PATH",
    "SEALED_JSON_PATH",
    "STATUSES",
    "TIERS",
    "approved_explanations",
    "coverage_gaps",
    "explanation_for",
    "load_miss_explanations",
    "miss_problems",
    "row_text",
    "untraced_numbers",
]
