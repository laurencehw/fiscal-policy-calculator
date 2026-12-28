"""Frozen research snapshots of the site's scored figures, one per scores fingerprint.

``scripts/export_static.py`` rewrites ``site_data/`` every night, so the figures a
reader saw last month are gone from the live export. A snapshot keeps them: each
time the scores fingerprint changes, the export writes
``site_data/snapshots/<scores_date>-<fingerprint>.json``. A snapshot is
written once and never rewritten (``write_snapshot`` refuses), and each records
the sha256 of the one before it, so the files form a hash chain that
``--verify`` checks.

What a snapshot holds, read back from the exported files only (so the same
function can rebuild a snapshot from an old export in git history):

- every Explore preset's conventional and dynamic ten-year figures, their
  components and year-by-year paths, the published score it is checked
  against, its law status, and the error band the page draws;
- Build's list prices;
- the validation tiers, the sealed checks and every benchmark row with its
  tier;
- the parameter registry the Methods and Parameters pages quote, when
  ``parameters.json`` is present in the export;
- the permanent errata record, when ``errata.json`` is present in the export.

From schema v2, the scores fingerprint covers everything in the file except its
id, dates, notes, the commit and the chain fields, with floats rounded to six
significant figures. Schema v1 snapshots (written before this change) used a
fingerprint over the ten-year figures, Build's list prices and the baseline
vintages only; those files are never rewritten and keep their v1 schema.

Usage:
    python scripts/site_snapshots.py                       # snapshot site_data/ if new
    python scripts/site_snapshots.py --verify              # check the hash chain
    python scripts/site_snapshots.py --list                # every snapshot, oldest first
    python scripts/site_snapshots.py --from OLD_EXPORT \\
        --source-commit SHA --previous ID                  # backfill from an old export

When backfilling with ``--from``, any ``scores_fingerprint`` in the old export's
manifest is ignored: the snapshot is named by its content fingerprint and its
manifest's ``scores_date``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fiscal_model.preset_ids import display_name  # noqa: E402

DEFAULT_SITE_DATA = ROOT / "site_data"
SNAPSHOT_DIR = "snapshots"
SNAPSHOT_SCHEMA = "fiscal-policy-calculator/snapshot/v2"
REPOSITORY = "https://github.com/laurencehw/fiscal-policy-calculator"
#: Billions to four decimals is $0.1M, finer than any figure the site prints.
DECIMALS = 4

#: Payload keys that carry identity, provenance or notes rather than content.
IDENTITY_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "id",
        "scores_date",
        "scores_fingerprint",
        "fingerprint_covers",
        "repository",
        "license",
        "source_commit",
        "source_tree_dirty",
        "previous_snapshot_id",
        "previous_sha256",
    }
)

COVERED_NOTE = (
    "From schema v2, the scores fingerprint covers everything in this file except "
    "its id, dates, notes, source commit and chain fields, with floats rounded to "
    "six significant figures. Snapshots written under schema v1 used a narrower "
    "fingerprint covering only the ten-year preset figures, Build's list prices "
    "and the baseline vintages."
)


class SnapshotConflict(RuntimeError):
    """A snapshot that already exists would be rewritten with different bytes."""


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _num(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return round(float(value), DECIMALS) + 0.0
    return value


def _pick(source: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {key: _num(source.get(key)) for key in keys if key in source}


def _years(rows: list[dict[str, Any]] | None, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    return [{"year": row.get("year"), **_pick(row, keys)} for row in rows or []]


CONVENTIONAL_KEYS = (
    "ten_year_deficit_impact",
    "static_revenue_effect",
    "behavioral_offset",
    "final_static_effect",
)
DYNAMIC_KEYS = (
    "dynamic_adjusted_impact",
    "ten_year_deficit_impact",
    "revenue_feedback",
    "interest_on_existing_debt",
    "debt_service",
    "gdp_effect",
    "employment_effect",
)
CREDIBILITY_KEYS = (
    "evidence_type",
    "class_label",
    "n_tier1_rows",
    "mean_abs_pct_error",
    "max_abs_pct_error",
    "uncertainty_low",
    "uncertainty_high",
    "outer_low",
    "outer_high",
    "no_band_reason",
    "own_row_policy_id",
    "own_row_tier",
    "own_row_tier_label",
    "own_row_abs_pct_error",
    "own_row_official_billions",
    "own_row_model_billions",
    "own_row_window",
    "own_row_scored_window",
    "own_row_scored_baseline",
    "own_row_scope_differs",
    "no_score_reason",
    "closest_published",
    "own_row_range_billions",
)


def _preset(info: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    conventional = data.get("conventional") or {}
    dynamic = data.get("dynamic") or {}
    status = info.get("status") or {}
    credibility = conventional.get("credibility") or {}
    name = info.get("name") or conventional.get("policy_name") or info["id"]
    return {
        "id": info["id"],
        "name": name,
        "display_name": info.get("display_name") or display_name(name),
        "law_status": status.get("status") if isinstance(status, dict) else None,
        "scored_against": _scored_against(status),
        "starts_from": _starts_from(status),
        "published": {
            "billions": _num(info.get("cbo_score")),
            "source": info.get("cbo_source"),
            "date": info.get("cbo_date"),
            "is_published_score": info.get("cbo_published"),
            "range_billions": info.get("cbo_range"),
        },
        "conventional": {
            "budget_window": conventional.get("budget_window"),
            "baseline_vintage": conventional.get("baseline_vintage"),
            **_pick(conventional, CONVENTIONAL_KEYS),
            "year_by_year": _years(
                conventional.get("year_by_year"),
                ("revenue_effect", "behavioral_offset", "final_effect"),
            ),
        },
        "dynamic": {
            "model": dynamic.get("dynamic_model"),
            **_pick(dynamic, DYNAMIC_KEYS),
            "year_by_year": _years(
                dynamic.get("year_by_year"),
                (
                    "final_effect",
                    "dynamic_feedback",
                    "interest_on_existing_debt",
                    "debt_service",
                    "dynamic_effect",
                ),
            ),
        },
        "error_band": _pick(credibility, CREDIBILITY_KEYS) if isinstance(credibility, dict) else {},
    }


def _build_row(row: dict[str, Any]) -> dict[str, Any]:
    status = row.get("status") or {}
    return {
        "build_id": row.get("build_id"),
        "label": row.get("label"),
        "area": row.get("area"),
        "list_price_billions": _num(row.get("score")),
        "source": row.get("source"),
        "source_date": row.get("source_date"),
        "is_published_score": row.get("cbo_published"),
        "published_range_billions": row.get("cbo_range"),
        "illustrative": row.get("illustrative"),
        "law_status": status.get("status") if isinstance(status, dict) else None,
        # What Build needs to replay a cited package exactly (outside review, task 07):
        # the package rules, and how current law treats a row scored on pre-2025 law.
        "exclusive_groups": list(row.get("exclusive_groups") or []),
        "subsumes": list(row.get("subsumes") or []),
        "pre_2025_law": bool(status.get("pre_2025_law")) if isinstance(status, dict) else False,
        "scored_against": _scored_against(status),
        "starts_from": _starts_from(status),
        "current_law": _current_law(status.get("current_law") if isinstance(status, dict) else None),
    }


def _scored_against(status: Any) -> str | None:
    """What the score is a change from when that is not the CBO baseline, such as 2024's tariffs."""
    return (status.get("scored_against") or None) if isinstance(status, dict) else None


def _starts_from(status: Any) -> str | None:
    """What today's law is where the CBO baseline counts something older: the tariffs in force."""
    return (status.get("starts_from") or None) if isinstance(status, dict) else None


def _current_law(answer: Any) -> dict[str, Any] | None:
    """The current-law answer for a pre-2025-law row: kind, the twin it maps to, and why."""
    if not isinstance(answer, dict):
        return None
    return {
        "kind": answer.get("kind"),
        "same_as": answer.get("same_as"),
        "reason": answer.get("reason"),
    }


def _package_joint(site_data: Path) -> dict[str, Any] | None:
    """Build's measured interactions between policies, so a cited package total can be replayed."""
    path = site_data / "package-joint.json"
    if not path.exists():
        return None
    joint = _read(path)
    return {
        "measurable": list(joint.get("measurable") or []),
        "pairs": [
            {
                "a": pair.get("a"),
                "b": pair.get("b"),
                "kind": pair.get("kind"),
                # Unrounded, so a replayed overlap matches the one Build showed to the cent.
                "share": pair.get("share"),
                "reference": pair.get("reference"),
                "method": pair.get("method"),
            }
            for pair in joint.get("pairs") or []
        ],
    }


SEALED_ROW_KEYS = (
    "case_id",
    "name",
    "source",
    "source_url",
    "window",
    "direction",
    "entered_date",
    "published_10yr_billions",
    "model_10yr_billions",
    "abs_percent_error",
    "direction_match",
)
SEALED_RETIRED_KEYS = (*SEALED_ROW_KEYS, "reason")


def row_tier(entry: dict[str, Any]) -> str:
    """The validation tier a scorecard entry reports in, never pooled.

    Twin of ``tierOf`` in ``web/lib/data.ts``; tests hold the two together.
    """
    if entry.get("holdout_status") == "generic_reference":
        return "out_of_sample"
    if entry.get("target_retired"):
        return "retired"
    return "fitted" if entry.get("calibrated_to_target") else "reconstruction"


def _sealed(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": data.get("summary"),
        "rows": [_pick(row, SEALED_ROW_KEYS) for row in data.get("rows") or []],
        "retired": [_pick(row, SEALED_RETIRED_KEYS) for row in data.get("retired") or []],
    }


def _scorecard_row(entry: dict[str, Any]) -> dict[str, Any]:
    provenance = entry.get("provenance")
    return {
        "policy_id": entry.get("policy_id"),
        "policy_name": entry.get("policy_name"),
        "tier": row_tier(entry),
        "category": entry.get("category"),
        "budget_window": entry.get("budget_window"),
        "scored_window": entry.get("scored_window"),
        "scored_baseline": entry.get("scored_baseline"),
        "scope_differs": entry.get("scope_differs") or None,
        "published_billions": _num(entry.get("official_10yr_billions")),
        "published_range_low_billions": _num(entry.get("published_range_low_billions")),
        "published_range_high_billions": _num(entry.get("published_range_high_billions")),
        "calculator_billions": _num(entry.get("model_10yr_billions")),
        "abs_percent_difference": _num(entry.get("abs_percent_difference")),
        "source": entry.get("official_source"),
        "source_date": entry.get("benchmark_date"),
        "source_url": entry.get("benchmark_url"),
        "provenance": provenance,
        "is_published_score": bool(entry.get("target_is_published")),
    }


def _validation(site_data: Path) -> dict[str, Any] | None:
    path = site_data / "validation" / "evidence.json"
    if not path.exists():
        return None
    evidence = _read(path)
    keep = (
        "out_of_sample",
        "out_of_sample_classes",
        "calibrated",
        "leave_one_out",
        "data_vintages",
    )
    block: dict[str, Any] = {key: evidence[key] for key in keep if key in evidence}
    sealed_path = site_data / "validation" / "sealed.json"
    if sealed_path.exists():
        block["sealed"] = _sealed(_read(sealed_path))
    scorecard_path = site_data / "validation" / "scorecard.json"
    if scorecard_path.exists():
        scorecard = _read(scorecard_path)
        block["rows"] = [_scorecard_row(entry) for entry in scorecard.get("entries") or []]
    return block


def _parameters(site_data: Path) -> list[dict[str, Any]] | None:
    path = site_data / "parameters.json"
    if not path.exists():
        return None
    data = _read(path)
    if isinstance(data, dict) and isinstance(data.get("parameters"), list):
        return data["parameters"]
    return None


def _errata(site_data: Path) -> list[dict[str, Any]] | None:
    path = site_data / "errata.json"
    if not path.exists():
        return None
    data = _read(path)
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        return data["entries"]
    return None


def snapshot_content(site_data: Path) -> dict[str, Any]:
    """The content a snapshot freezes, read from the exported files in ``site_data``."""
    manifest = _read(site_data / "manifest.json")
    index = _read(site_data / "presets" / "index.json")["presets"]
    presets = [_preset(info, _read(site_data / "presets" / f"{info['id']}.json")) for info in index]
    catalog_path = site_data / "build-catalog.json"
    catalog = [_build_row(row) for row in _read(catalog_path)] if catalog_path.exists() else []
    content: dict[str, Any] = {
        "export_schema_version": manifest.get("schema_version"),
        "baseline_vintages": manifest.get("baseline_vintages", []),
        "budget_windows": manifest.get("budget_windows", []),
        "sign_convention": manifest.get("sign_convention"),
        "units": "Billions of nominal dollars.",
        "presets": presets,
        "build_catalog": catalog,
        "validation": _validation(site_data),
    }
    parameters = _parameters(site_data)
    if parameters is not None:
        content["parameters"] = parameters
    errata = _errata(site_data)
    if errata is not None:
        content["errata"] = errata
    joint = _package_joint(site_data)
    if joint is not None:
        content["package_joint"] = joint
    return content


def _stable(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return 0.0 if abs(value) < 5e-5 else float(f"{value:.6g}") + 0.0
    if isinstance(value, dict):
        return {k: _stable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_stable(v) for v in value]
    return value


def content_fingerprint(content: dict[str, Any]) -> str:
    """First 12 hex characters of the SHA-256 of ``content`` as canonical JSON.

    Floats are rounded to six significant figures (with values below 5e-5
    clamped to 0.0) so floating-point noise does not change the hash. Six
    significant figures keeps $0.1B resolution on any figure below $100,000B
    and also resolves small non-dollar values (a 0.739 factor, a 0.12 percent
    GDP effect, a 10.5 percent error), which rounding to one decimal would not.
    """
    text = json.dumps(
        _stable(content),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def fingerprint_of(payload: dict[str, Any]) -> str:
    """Content fingerprint recomputed from a full snapshot payload."""
    return content_fingerprint({k: v for k, v in payload.items() if k not in IDENTITY_KEYS})


def snapshot_payload(
    site_data: Path,
    *,
    source_commit: str | None = None,
    source_tree_dirty: bool = False,
) -> dict[str, Any]:
    """The snapshot of the export in ``site_data``, built from its files alone."""
    manifest = _read(site_data / "manifest.json")
    scores_date = manifest.get("scores_date")
    if not scores_date:
        raise ValueError(f"{site_data}/manifest.json has no scores_date")
    content = snapshot_content(site_data)
    fingerprint = content_fingerprint(content)
    payload: dict[str, Any] = {
        "schema": SNAPSHOT_SCHEMA,
        "id": f"{scores_date}-{fingerprint}",
        "scores_date": scores_date,
        "scores_fingerprint": fingerprint,
        "fingerprint_covers": COVERED_NOTE,
        "repository": REPOSITORY,
        "license": "Data CC BY 4.0; code MIT (see the repository)",
        **content,
    }
    if source_commit:
        payload["source_commit"] = source_commit
    if source_tree_dirty:
        payload["source_tree_dirty"] = True
    return payload


def _text(payload: dict[str, Any]) -> str:
    # Compact: a snapshot is never edited, so there is no diff to keep readable.
    return json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"


def sha256_of(path: Path) -> str:
    """SHA-256 of ``path`` with CRLF normalized to LF so every platform agrees."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _snapshot_files(snapshot_dir: Path) -> list[Path]:
    return sorted(
        path for path in snapshot_dir.glob("*.json") if SNAPSHOT_NAME.fullmatch(path.name)
    )


SNAPSHOT_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[0-9a-f]{12}\.json")


def index_entries(snapshot_dir: Path) -> list[dict[str, Any]]:
    """Every snapshot in ``snapshot_dir``, oldest first.

    There is no committed index file: two branches that each add a snapshot
    would conflict on it, and the nightly job would overwrite one. The order is
    the scores date, then each snapshot's ``previous_snapshot_id`` chain within
    a day, then the id. ``web/lib/research.ts`` orders the same way.
    """
    entries: dict[str, dict[str, Any]] = {}
    for path in _snapshot_files(snapshot_dir):
        payload = _read(path)
        entries[payload["id"]] = {
            "id": payload["id"],
            "schema": payload.get("schema"),
            "scores_date": payload["scores_date"],
            "scores_fingerprint": payload["scores_fingerprint"],
            "file": path.name,
            "sha256": sha256_of(path),
            "bytes": path.stat().st_size,
            "presets": len(payload.get("presets", [])),
            "build_rows": len(payload.get("build_catalog", [])),
            "previous_snapshot_id": payload.get("previous_snapshot_id"),
            "previous_sha256": payload.get("previous_sha256"),
            "source_commit": payload.get("source_commit"),
        }

    def depth(entry: dict[str, Any]) -> int:
        seen, count, current = set(), 0, entry
        while True:
            parent = entries.get(current.get("previous_snapshot_id") or "")
            if not parent or parent["scores_date"] != entry["scores_date"] or parent["id"] in seen:
                return count
            seen.add(parent["id"])
            count, current = count + 1, parent

    return sorted(entries.values(), key=lambda e: (e["scores_date"], depth(e), e["id"]))


def write_snapshot(
    site_data: Path,
    *,
    source: Path | None = None,
    source_commit: str | None = None,
    source_tree_dirty: bool = False,
    previous_id: str | None = None,
) -> dict[str, Any] | None:
    """Add the snapshot of ``source`` (default ``site_data``) under ``site_data/snapshots``.

    ``previous_id`` names the snapshot the site showed before this one (the
    previous export's scores date and fingerprint); its sha256 is recorded too,
    so the snapshots form a hash chain and an edit to an old one shows.

    Returns the new entry, or None when this snapshot already exists with the
    same figures. Raises ``SnapshotConflict`` rather than rewrite one.
    """
    snapshot_dir = site_data / SNAPSHOT_DIR
    payload = snapshot_payload(
        source or site_data,
        source_commit=source_commit,
        source_tree_dirty=source_tree_dirty,
    )
    path = snapshot_dir / f"{payload['id']}.json"
    if path.exists():
        existing = _read(path)
        if existing.get("scores_fingerprint") != payload["scores_fingerprint"]:
            raise SnapshotConflict(
                f"{path} holds a different fingerprint; refusing to overwrite it"
            )
        return None
    if previous_id and previous_id != payload["id"]:
        previous = snapshot_dir / f"{previous_id}.json"
        payload["previous_snapshot_id"] = previous_id
        payload["previous_sha256"] = sha256_of(previous) if previous.exists() else None
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(_text(payload), encoding="utf-8", newline="\n")
    return next(entry for entry in index_entries(snapshot_dir) if entry["id"] == payload["id"])


def verify(site_data: Path) -> list[str]:
    """Problems with the committed snapshots: a misnamed file, or a broken hash chain."""
    snapshot_dir = site_data / SNAPSHOT_DIR
    problems: list[str] = []
    for path in snapshot_dir.glob("*"):
        if not SNAPSHOT_NAME.fullmatch(path.name):
            problems.append(f"{path.name}: not a snapshot file name")
    entries = {entry["id"]: entry for entry in index_entries(snapshot_dir)}
    for entry in entries.values():
        payload = _read(snapshot_dir / entry["file"])
        if f"{payload.get('scores_date')}-{payload.get('scores_fingerprint')}" != entry["id"]:
            problems.append(f"{entry['file']}: its id does not match its date and fingerprint")
        if entry["file"] != f"{entry['id']}.json":
            problems.append(f"{entry['file']}: file name differs from its id {entry['id']}")
        if (
            payload.get("schema") == SNAPSHOT_SCHEMA
            and fingerprint_of(payload) != payload.get("scores_fingerprint")
        ):
            problems.append(f"{entry['file']}: its content does not match its fingerprint")
        parent_id = entry.get("previous_snapshot_id")
        if parent_id:
            parent = entries.get(parent_id)
            if parent is None:
                problems.append(f"{entry['file']}: previous_snapshot_id {parent_id} is missing")
            elif not entry.get("previous_sha256"):
                problems.append(f"{entry['file']}: missing previous_sha256 for {parent['file']}")
            elif parent["sha256"] != entry["previous_sha256"]:
                problems.append(
                    f"{parent['file']}: changed after {entry['file']} recorded its sha256"
                )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--site-data", type=Path, default=DEFAULT_SITE_DATA)
    parser.add_argument(
        "--from", dest="source", type=Path, default=None, help="an older export to snapshot"
    )
    parser.add_argument(
        "--source-commit", default=None, help="the commit the older export came from"
    )
    parser.add_argument("--previous", default=None, help="the id of the snapshot before this one")
    parser.add_argument(
        "--verify", action="store_true", help="check the committed snapshots and exit"
    )
    parser.add_argument("--list", action="store_true", help="print every snapshot, oldest first")
    args = parser.parse_args(argv)
    if args.verify:
        problems = verify(args.site_data)
        print("\n".join(problems) or "snapshots OK")
        return 1 if problems else 0
    if args.list:
        print(json.dumps(index_entries(args.site_data / SNAPSHOT_DIR), indent=2))
        return 0
    entry = write_snapshot(
        args.site_data,
        source=args.source,
        source_commit=args.source_commit,
        previous_id=args.previous,
    )
    print(json.dumps(entry, indent=2) if entry else "No new snapshot: this one already exists.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
