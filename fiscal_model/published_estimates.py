"""Single ledger of published fiscal estimates from outside organizations.

Each preset with published estimates has one YAML file under
``fiscal_model/data_files/published_estimates/<preset_id>.yaml``. Figures are
stored exactly as each organization published them, in billions of nominal
dollars on the repository sign convention (positive increases the deficit).
Nothing is rescaled or converted per percentage point.

This module keeps no engine, Streamlit, clock, or network imports at module
scope. Validation helpers return human-readable problem strings rather than
raising on malformed data, and :func:`published_estimates_payload` refuses to
export if any problem is present.
"""

from __future__ import annotations

import copy
import csv
import datetime as dt
import math
import re
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT: Path = Path(__file__).resolve().parents[1]
LEDGER_DIR: Path = Path(__file__).resolve().parent / "data_files" / "published_estimates"
SCHEMA_PATH: Path = LEDGER_DIR / "schema.json"

ESTIMATORS: dict[str, str] = {
    "cbo": "CBO",
    "jct": "JCT",
    "treasury_ota": "Treasury OTA",
    "pwbm": "Penn Wharton Budget Model",
    "tax_foundation": "Tax Foundation",
    "tpc": "Tax Policy Center",
    "yale_budget_lab": "Budget Lab at Yale",
    "crfb": "Committee for a Responsible Federal Budget",
    "ssa_ocact": "SSA Office of the Chief Actuary",
}

LAW_VINTAGES: tuple[str, ...] = (
    "pre_pl119_21",
    "current_law_pl119_21",
    "extended_tcja_pre_2025",
    "earlier_law",
)

SCORING_BASES: tuple[str, ...] = (
    "static",
    "conventional",
    "dynamic",
    "dynamic_with_interest",
)

VERIFICATION_STATUSES: tuple[str, ...] = (
    "verified_primary",
    "verified_secondary",
    "carried_over",
    "pending_check",
    "superseded",
    "withdrawn",
)

EXPORTED_STATUSES: tuple[str, ...] = (
    "verified_primary",
    "verified_secondary",
    "carried_over",
)

REASON_CODES: dict[str, str] = {
    "window": "Budget window",
    "baseline_vintage": "Baseline vintage",
    "law_vintage": "Law in the baseline",
    "scope_bundling": "Policy scope",
    "behavioral_parameter": "Behavioral response",
    "dynamic_channel": "Macro channel",
    "unit_convention": "Accounting basis",
}

SIGN_CONVENTION: str = (
    "Billions of dollars over the budget window; positive increases "
    "the deficit, negative reduces it."
)

_SIGNED_CONVENTION_VALUE = "positive_increases_deficit"
_TARGET_REVISIONS_REL_PATH = "fiscal_model/validation/target_revisions.py"

_TOP_LEVEL_KEYS: frozenset[str] = frozenset({"preset_id", "estimates"})
_RECORD_KEYS: frozenset[str] = frozenset(
    {
        "estimate_id",
        "estimator",
        "estimator_label",
        "publisher_label",
        "document_title",
        "published_date",
        "window",
        "baseline_vintage",
        "law_vintage",
        "scoring_basis",
        "deficit_effect_billions",
        "deficit_range_billions",
        "signed_convention",
        "includes_debt_service",
        "policy_step",
        "scope",
        "scope_notes",
        "is_scorecard_target",
        "divergence_reasons",
        "provenance",
    }
)
_OPTIONAL_RECORD_KEYS: frozenset[str] = frozenset({"variant_label"})
_WINDOW_KEYS: frozenset[str] = frozenset(
    {"label", "start_year", "end_year", "fiscal_years"}
)
_RANGE_KEYS: frozenset[str] = frozenset({"low", "high"})
_POLICY_STEP_KEYS: frozenset[str] = frozenset({"metric", "from", "to"})
_REASON_KEYS: frozenset[str] = frozenset({"code", "summary", "detail"})
_PROVENANCE_KEYS: frozenset[str] = frozenset(
    {
        "url",
        "archive_url",
        "page_or_table",
        "verbatim_figure_text",
        "verification_status",
        "verified_at",
        "verified_by",
        "carried_from",
        "repository_verified",
        "supersedes",
    }
)
_CARRIED_FROM_KEYS: frozenset[str] = frozenset({"file", "match"})

_ESTIMATE_ID_RE = re.compile(r"^[a-z0-9-]+__[a-z0-9_]+$")
_PUBLISHED_DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
_VERIFIED_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NUMBER_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?")
_MAX_REASON_SUMMARY_LEN = 180
_MAX_VARIANT_LABEL_LEN = 60
_CARRIED_OVER_TOL = 1e-9


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_repo_relative_path(value: Any) -> bool:
    if not _is_nonempty_str(value):
        return False
    if value.startswith("/") or "\\" in value:
        return False
    parts = value.split("/")
    return all(part and part not in {".", ".."} for part in parts)


def _is_valid_published_date(value: Any) -> bool:
    if not isinstance(value, str) or not _PUBLISHED_DATE_RE.fullmatch(value):
        return False
    if len(value) == 4:
        return True
    if len(value) == 7:
        month = int(value[5:7])
        return 1 <= month <= 12
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_valid_verified_at(value: Any) -> bool:
    if not isinstance(value, str) or not _VERIFIED_AT_RE.fullmatch(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _figure_digits_in_text(figure: float, text: str) -> bool:
    """Return True if the digits of abs(figure) appear in text at printed precision."""
    cleaned = text.replace(",", "")
    dec_val = Decimal(str(abs(figure)))
    for token in _NUMBER_TOKEN_RE.findall(cleaned):
        decimals = len(token.split(".")[1]) if "." in token else 0
        if decimals > 12:
            continue
        quant = Decimal(1) if decimals == 0 else Decimal(10) ** (-decimals)
        rounded_up = format(dec_val.quantize(quant, rounding=ROUND_HALF_UP), "f")
        rounded_even = format(dec_val.quantize(quant, rounding=ROUND_HALF_EVEN), "f")
        if token in (rounded_up, rounded_even):
            return True
    return False


@lru_cache(maxsize=1)
def _known_preset_ids() -> frozenset[str]:
    from fiscal_model.preset_ids import SELECTABLE_PRESET_IDS

    return frozenset(SELECTABLE_PRESET_IDS)


@lru_cache(maxsize=4)
def _load_ledger_cached(
    ledger_dir: Path,
) -> tuple[tuple[str, tuple[dict[str, Any], ...]], ...]:
    items: list[tuple[str, tuple[dict[str, Any], ...]]] = []
    if not ledger_dir.is_dir():
        return ()
    for path in sorted(ledger_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"{path.name}: top-level YAML must be a mapping")
        preset_id = raw.get("preset_id")
        estimates = raw.get("estimates")
        if not isinstance(preset_id, str) or not isinstance(estimates, list):
            raise ValueError(f"{path.name}: missing preset_id string or estimates list")
        ordered = sorted(
            estimates,
            key=lambda rec: str(rec.get("estimate_id", ""))
            if isinstance(rec, dict)
            else "",
        )
        items.append((preset_id, tuple(ordered)))
    items.sort(key=lambda pair: pair[0])
    return tuple(items)


def load_ledger() -> dict[str, list[dict[str, Any]]]:
    """Load all ledger files under LEDGER_DIR, sorted by preset_id and estimate_id."""
    cached = _load_ledger_cached(LEDGER_DIR)
    return {
        preset_id: [copy.deepcopy(record) for record in records]
        for preset_id, records in cached
    }


def estimates_for(preset_id: str) -> list[dict[str, Any]]:
    """Return all ledger records for ``preset_id``, or an empty list if none exist."""
    return list(load_ledger().get(preset_id, []))


def _check_keys(
    mapping: dict[str, Any],
    expected: frozenset[str],
    prefix: str,
    context: str,
    problems: list[str],
    optional: frozenset[str] = frozenset(),
) -> None:
    keys = set(mapping.keys())
    missing = sorted(expected - keys)
    extra = sorted(keys - (expected | optional))
    if missing:
        problems.append(f"{prefix}: {context} missing required keys: {', '.join(missing)}")
    if extra:
        problems.append(f"{prefix}: {context} has unknown keys: {', '.join(extra)}")


def _validate_record(
    file_name: str,
    preset_id: str,
    record: Any,
    index: int,
    seen_ids: dict[str, str],
    problems: list[str],
) -> tuple[str | None, str | None]:
    """Validate one record and return ``(estimate_id, supersedes)`` for second-pass checks."""
    if not isinstance(record, dict):
        problems.append(f"{file_name}: record[{index}]: expected a mapping")
        return None, None

    raw_id = record.get("estimate_id")
    est_label = raw_id if isinstance(raw_id, str) and raw_id else f"record[{index}]"
    prefix = f"{file_name}: {est_label}"

    _check_keys(record, _RECORD_KEYS, prefix, "record", problems, optional=_OPTIONAL_RECORD_KEYS)

    valid_id: str | None = None
    if not isinstance(raw_id, str) or not _ESTIMATE_ID_RE.fullmatch(raw_id):
        problems.append(
            f"{prefix}: estimate_id must match ^[a-z0-9-]+__[a-z0-9_]+$"
        )
    else:
        if not raw_id.startswith(f"{preset_id}__"):
            problems.append(
                f"{prefix}: estimate_id must start with '{preset_id}__'"
            )
        if raw_id in seen_ids:
            problems.append(
                f"{prefix}: duplicate estimate_id (already seen in {seen_ids[raw_id]})"
            )
        else:
            seen_ids[raw_id] = file_name
            valid_id = raw_id

    estimator = record.get("estimator")
    if not isinstance(estimator, str) or estimator not in ESTIMATORS:
        problems.append(f"{prefix}: unknown estimator {estimator!r}")

    estimator_label = record.get("estimator_label")
    if not _is_nonempty_str(estimator_label):
        problems.append(f"{prefix}: estimator_label must be a non-empty string")
    elif "/" in estimator_label or " and " in estimator_label:
        problems.append(
            f"{prefix}: estimator_label {estimator_label!r} must not contain '/' or ' and '"
        )

    publisher_label = record.get("publisher_label")
    if publisher_label is not None and not _is_nonempty_str(publisher_label):
        problems.append(f"{prefix}: publisher_label must be null or a non-empty string")

    variant_label = record.get("variant_label")
    if variant_label is not None and (
        not _is_nonempty_str(variant_label)
        or len(variant_label) > _MAX_VARIANT_LABEL_LEN
    ):
        problems.append(
            f"{prefix}: variant_label must be null or a 1 to "
            f"{_MAX_VARIANT_LABEL_LEN} character string"
        )

    document_title = record.get("document_title")
    if not _is_nonempty_str(document_title):
        problems.append(f"{prefix}: document_title must be a non-empty string")

    published_date = record.get("published_date")
    if published_date is not None and not _is_valid_published_date(published_date):
        problems.append(
            f"{prefix}: invalid published_date {published_date!r}; "
            "expected YYYY, YYYY-MM, or YYYY-MM-DD"
        )

    window = record.get("window")
    if not isinstance(window, dict):
        problems.append(f"{prefix}: window must be a mapping")
    else:
        _check_keys(window, _WINDOW_KEYS, prefix, "window", problems)
        if not _is_nonempty_str(window.get("label")):
            problems.append(f"{prefix}: window.label must be a non-empty string")
        start_year = window.get("start_year")
        end_year = window.get("end_year")
        if start_year is None and end_year is None:
            pass  # The document does not name its years, and window.label says so.
        elif not _is_int(start_year) or not _is_int(end_year):
            problems.append(
                f"{prefix}: window start_year and end_year must both be integers, or both "
                "null when the document does not name its years"
            )
        elif start_year > end_year:
            problems.append(
                f"{prefix}: window start_year ({start_year}) exceeds end_year ({end_year})"
            )
        fiscal_years = window.get("fiscal_years")
        if fiscal_years is not None and not isinstance(fiscal_years, bool):
            problems.append(f"{prefix}: window.fiscal_years must be boolean or null")

    baseline_vintage = record.get("baseline_vintage")
    if baseline_vintage is not None and not isinstance(baseline_vintage, str):
        problems.append(f"{prefix}: baseline_vintage must be string or null")

    law_vintage = record.get("law_vintage")
    if not isinstance(law_vintage, str) or law_vintage not in LAW_VINTAGES:
        problems.append(f"{prefix}: unknown law_vintage {law_vintage!r}")

    scoring_basis = record.get("scoring_basis")
    if not isinstance(scoring_basis, str) or scoring_basis not in SCORING_BASES:
        problems.append(f"{prefix}: unknown scoring_basis {scoring_basis!r}")

    point = record.get("deficit_effect_billions")
    rng = record.get("deficit_range_billions")
    has_point = point is not None
    has_range = rng is not None
    if has_point == has_range:
        problems.append(
            f"{prefix}: exactly one of deficit_effect_billions and "
            "deficit_range_billions must be non-null"
        )
    if has_point and not _is_number(point):
        problems.append(f"{prefix}: deficit_effect_billions must be a finite number")
    if has_range:
        if not isinstance(rng, dict):
            problems.append(f"{prefix}: deficit_range_billions must be a mapping or null")
        else:
            _check_keys(rng, _RANGE_KEYS, prefix, "deficit_range_billions", problems)
            low = rng.get("low")
            high = rng.get("high")
            if not _is_number(low) or not _is_number(high):
                problems.append(
                    f"{prefix}: deficit_range_billions low and high must be finite numbers"
                )
            elif float(low) > float(high):
                problems.append(
                    f"{prefix}: deficit_range_billions low ({low}) exceeds high ({high})"
                )

    if record.get("signed_convention") != _SIGNED_CONVENTION_VALUE:
        problems.append(
            f"{prefix}: signed_convention must be {_SIGNED_CONVENTION_VALUE!r}"
        )

    includes_debt_service = record.get("includes_debt_service")
    if includes_debt_service is not None and not isinstance(includes_debt_service, bool):
        problems.append(f"{prefix}: includes_debt_service must be boolean or null")

    policy_step = record.get("policy_step")
    if policy_step is not None:
        if not isinstance(policy_step, dict):
            problems.append(f"{prefix}: policy_step must be a mapping or null")
        else:
            _check_keys(policy_step, _POLICY_STEP_KEYS, prefix, "policy_step", problems)
            if not _is_nonempty_str(policy_step.get("metric")):
                problems.append(f"{prefix}: policy_step.metric must be a non-empty string")
            if not _is_number(policy_step.get("from")) or not _is_number(
                policy_step.get("to")
            ):
                problems.append(
                    f"{prefix}: policy_step from and to must be finite numbers"
                )

    scope = record.get("scope")
    if scope is not None and not isinstance(scope, str):
        problems.append(f"{prefix}: scope must be string or null")

    scope_notes = record.get("scope_notes")
    if scope_notes is not None and not isinstance(scope_notes, str):
        problems.append(f"{prefix}: scope_notes must be string or null")

    if not isinstance(record.get("is_scorecard_target"), bool):
        problems.append(f"{prefix}: is_scorecard_target must be boolean")

    reasons = record.get("divergence_reasons")
    if not isinstance(reasons, list):
        problems.append(f"{prefix}: divergence_reasons must be a list")
    else:
        for r_idx, reason in enumerate(reasons):
            if not isinstance(reason, dict):
                problems.append(
                    f"{prefix}: divergence_reasons[{r_idx}] must be a mapping"
                )
                continue
            _check_keys(
                reason,
                _REASON_KEYS,
                prefix,
                f"divergence_reasons[{r_idx}]",
                problems,
            )
            code = reason.get("code")
            if not isinstance(code, str) or code not in REASON_CODES:
                problems.append(
                    f"{prefix}: divergence_reasons[{r_idx}] unknown code {code!r}"
                )
            summary = reason.get("summary")
            if not _is_nonempty_str(summary) or len(summary) > _MAX_REASON_SUMMARY_LEN:
                problems.append(
                    f"{prefix}: divergence_reasons[{r_idx}].summary must be 1 to "
                    f"{_MAX_REASON_SUMMARY_LEN} characters"
                )
            detail = reason.get("detail")
            if detail is not None and not isinstance(detail, str):
                problems.append(
                    f"{prefix}: divergence_reasons[{r_idx}].detail must be string or null"
                )

    supersedes_ref: str | None = None
    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        problems.append(f"{prefix}: provenance must be a mapping")
        return valid_id, None

    _check_keys(provenance, _PROVENANCE_KEYS, prefix, "provenance", problems)

    for str_field in (
        "url",
        "archive_url",
        "page_or_table",
        "verbatim_figure_text",
        "verified_by",
        "repository_verified",
    ):
        val = provenance.get(str_field)
        if val is not None and not isinstance(val, str):
            problems.append(f"{prefix}: provenance.{str_field} must be string or null")

    status = provenance.get("verification_status")
    if not isinstance(status, str) or status not in VERIFICATION_STATUSES:
        problems.append(f"{prefix}: unknown verification_status {status!r}")

    verified_at = provenance.get("verified_at")
    if verified_at is not None and not _is_valid_verified_at(verified_at):
        problems.append(
            f"{prefix}: invalid provenance.verified_at {verified_at!r}; "
            "expected YYYY-MM-DD"
        )

    supersedes = provenance.get("supersedes")
    if supersedes is not None:
        if not isinstance(supersedes, str) or not _ESTIMATE_ID_RE.fullmatch(supersedes):
            problems.append(
                f"{prefix}: provenance.supersedes {supersedes!r} is not a valid estimate_id"
            )
        else:
            supersedes_ref = supersedes

    carried_from = provenance.get("carried_from")
    if carried_from is not None:
        if not isinstance(carried_from, dict):
            problems.append(f"{prefix}: provenance.carried_from must be a mapping or null")
        else:
            _check_keys(
                carried_from,
                _CARRIED_FROM_KEYS,
                prefix,
                "provenance.carried_from",
                problems,
            )
            cf_file = carried_from.get("file")
            cf_match = carried_from.get("match")
            if not _is_repo_relative_path(cf_file):
                problems.append(
                    f"{prefix}: provenance.carried_from.file must be a repository-relative path"
                )
            elif not (REPO_ROOT / cf_file).is_file():
                problems.append(
                    f"{prefix}: provenance.carried_from.file does not exist: {cf_file}"
                )
            if not isinstance(cf_match, dict) or not cf_match:
                problems.append(
                    f"{prefix}: provenance.carried_from.match must be a non-empty mapping"
                )

    if status in ("verified_primary", "verified_secondary"):
        required_verified = (
            ("url", provenance.get("url")),
            ("page_or_table", provenance.get("page_or_table")),
            ("verbatim_figure_text", provenance.get("verbatim_figure_text")),
            ("verified_at", provenance.get("verified_at")),
            ("verified_by", provenance.get("verified_by")),
            ("document_title", document_title),
        )
        for field_name, field_val in required_verified:
            if not _is_nonempty_str(field_val):
                problems.append(
                    f"{prefix}: {status} record requires non-empty {field_name}"
                )

    if status == "carried_over" and not isinstance(carried_from, dict):
        problems.append(
            f"{prefix}: carried_over record requires non-null provenance.carried_from"
        )

    verbatim = provenance.get("verbatim_figure_text")
    if isinstance(verbatim, str):
        if not verbatim.strip():
            problems.append(
                f"{prefix}: provenance.verbatim_figure_text must be null or non-empty"
            )
        elif has_point and not has_range and _is_number(point):
            if not _figure_digits_in_text(float(point), verbatim):
                problems.append(
                    f"{prefix}: provenance.verbatim_figure_text does not contain "
                    f"the digits of {abs(float(point))}"
                )
        elif (
            has_range
            and not has_point
            and isinstance(rng, dict)
            and _is_number(rng.get("low"))
            and _is_number(rng.get("high"))
        ):
            for bound_name in ("low", "high"):
                bound_val = float(rng[bound_name])
                if not _figure_digits_in_text(bound_val, verbatim):
                    problems.append(
                        f"{prefix}: provenance.verbatim_figure_text does not contain "
                        f"the digits of {bound_name} bound {abs(bound_val)}"
                    )

    return valid_id, supersedes_ref


def ledger_problems(
    ledger: dict[str, list[dict[str, Any]]] | None = None,
) -> list[str]:
    """Return every schema and consistency problem in the ledger, never raising."""
    problems: list[str] = []
    known_presets = _known_preset_ids()
    seen_ids: dict[str, str] = {}
    supersedes_checks: list[tuple[str, str, str]] = []

    entries: list[tuple[str, str, list[Any]]] = []
    if ledger is None:
        if not LEDGER_DIR.is_dir():
            return [f"{LEDGER_DIR}: <dir>: ledger directory does not exist"]
        for path in sorted(LEDGER_DIR.glob("*.yaml")):
            file_name = path.name
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError) as exc:
                problems.append(f"{file_name}: <file>: could not read YAML ({exc})")
                continue
            if not isinstance(raw, dict):
                problems.append(f"{file_name}: <file>: top-level YAML must be a mapping")
                continue
            _check_keys(raw, _TOP_LEVEL_KEYS, f"{file_name}: <file>", "file", problems)
            preset_id = raw.get("preset_id")
            if not isinstance(preset_id, str) or not preset_id:
                problems.append(f"{file_name}: <file>: preset_id must be a non-empty string")
                continue
            if preset_id != path.stem:
                problems.append(
                    f"{file_name}: <file>: preset_id {preset_id!r} does not match "
                    f"file stem {path.stem!r}"
                )
            estimates = raw.get("estimates")
            if not isinstance(estimates, list):
                problems.append(f"{file_name}: <file>: estimates must be a list")
                continue
            entries.append((file_name, preset_id, estimates))
    else:
        if not isinstance(ledger, dict):
            return ["<ledger>: <root>: expected a mapping of preset_id to record list"]
        for preset_id in sorted(ledger):
            file_name = f"{preset_id}.yaml"
            estimates = ledger[preset_id]
            if not isinstance(estimates, list):
                problems.append(f"{file_name}: <file>: estimates must be a list")
                continue
            entries.append((file_name, preset_id, estimates))

    for file_name, preset_id, estimates in entries:
        if preset_id not in known_presets:
            problems.append(f"{file_name}: <file>: unknown preset_id {preset_id!r}")
        by_signature: dict[
            tuple[str, str | None, str, str],
            list[tuple[str, Any]],
        ] = {}
        for idx, record in enumerate(estimates):
            valid_id, supersedes_ref = _validate_record(
                file_name, preset_id, record, idx, seen_ids, problems
            )
            if supersedes_ref is not None:
                est_label = valid_id or f"record[{idx}]"
                supersedes_checks.append((file_name, est_label, supersedes_ref))
            if isinstance(record, dict):
                est_label = valid_id or f"record[{idx}]"
                estimator = record.get("estimator")
                pub_date = record.get("published_date")
                basis = record.get("scoring_basis")
                window = record.get("window")
                win_label = window.get("label") if isinstance(window, dict) else None
                if (
                    isinstance(estimator, str)
                    and (pub_date is None or isinstance(pub_date, str))
                    and isinstance(basis, str)
                    and isinstance(win_label, str)
                ):
                    sig = (estimator, pub_date, basis, win_label)
                    by_signature.setdefault(sig, []).append(
                        (est_label, record.get("variant_label"))
                    )
        for group in by_signature.values():
            if len(group) < 2:
                continue
            seen_variants: dict[str, str] = {}
            for est_label, raw_variant in group:
                if not _is_nonempty_str(raw_variant):
                    problems.append(
                        f"{file_name}: {est_label}: records sharing estimator, "
                        "published_date, scoring_basis and window.label must "
                        "carry distinct non-empty variant_label values"
                    )
                else:
                    norm_variant = raw_variant.strip()
                    if norm_variant in seen_variants:
                        problems.append(
                            f"{file_name}: {est_label}: duplicate variant_label "
                            f"{raw_variant!r} (already used by {seen_variants[norm_variant]})"
                        )
                    else:
                        seen_variants[norm_variant] = est_label

    for file_name, est_label, target_id in supersedes_checks:
        if target_id == est_label:
            problems.append(f"{file_name}: {est_label}: provenance.supersedes names itself")
        elif target_id not in seen_ids:
            problems.append(
                f"{file_name}: {est_label}: provenance.supersedes names unknown "
                f"estimate_id {target_id!r}"
            )

    return problems


def _read_commented_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return list(csv.DictReader(body))


_TABULATED_FIGURE_RE = re.compile(
    r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(trillion|billion)"
)


def _tabulated_problems(
    prefix: str, record: dict[str, Any], match: dict[str, Any], published: Any
) -> list[str]:
    """Check a figure that sits inside a published range's quoted table row.

    Some ranges in ``target_revisions.py`` are a spread across organizations
    whose individual figures are quoted in the entry's ``source_row``. A record
    for one of the figures between the bounds names the exact quoted words
    (``source_row_text``, for example "$1.5 trillion (Tax Foundation)"). The
    words must appear in the live entry's ``source_row``, the dollar amount in
    them must equal the size of the ledger figure, and the figure must lie
    inside the published bounds, which also fixes its sign.
    """
    from fiscal_model.validation.target_revisions import live_target_for

    text = match.get("source_row_text")
    if not _is_nonempty_str(text):
        return [f"{prefix}: a tabulated match requires source_row_text"]
    target = live_target_for(match["policy_id"])
    source_row = getattr(target, "source_row", "") or ""
    if text not in source_row:
        return [
            f"{prefix}: source_row_text {text!r} is not in the source_row of "
            f"target_revisions {match['policy_id']}"
        ]
    found = _TABULATED_FIGURE_RE.search(text)
    if found is None:
        return [f"{prefix}: source_row_text {text!r} states no dollar amount"]
    scale = 1000.0 if found.group(2) == "trillion" else 1.0
    expected = float(found.group(1).replace(",", "")) * scale
    actual = record.get("deficit_effect_billions")
    if not _is_number(actual):
        return [f"{prefix}: a tabulated match requires numeric deficit_effect_billions"]
    problems: list[str] = []
    if abs(abs(float(actual)) - expected) > 1e-6:
        problems.append(
            f"{prefix}: deficit_effect_billions {actual} differs in size from "
            f"{text!r} ({expected})"
        )
    if not (
        published.low_billions - _CARRIED_OVER_TOL
        <= float(actual)
        <= published.high_billions + _CARRIED_OVER_TOL
    ):
        problems.append(
            f"{prefix}: deficit_effect_billions {actual} is outside the published "
            f"range [{published.low_billions}, {published.high_billions}]"
        )
    return problems


def carried_over_problems(
    ledger: dict[str, list[dict[str, Any]]] | None = None,
) -> list[str]:
    """Verify every carried_over record matches its repository source to 1e-9."""
    problems: list[str] = []
    if ledger is None:
        try:
            data = load_ledger()
        except (OSError, ValueError, yaml.YAMLError) as exc:
            return [f"<ledger>: <load>: could not load ledger ({exc})"]
    else:
        if not isinstance(ledger, dict):
            return ["<ledger>: <root>: expected a mapping of preset_id to record list"]
        data = ledger

    csv_cache: dict[str, list[dict[str, str]]] = {}

    for preset_id in sorted(data):
        file_name = f"{preset_id}.yaml"
        records = data[preset_id]
        if not isinstance(records, list):
            continue
        for idx, record in enumerate(records):
            if not isinstance(record, dict):
                continue
            provenance = record.get("provenance")
            if not isinstance(provenance, dict):
                continue
            if provenance.get("verification_status") != "carried_over":
                continue

            est_id = str(record.get("estimate_id") or f"record[{idx}]")
            prefix = f"{file_name}: {est_id}"
            carried_from = provenance.get("carried_from")
            if not isinstance(carried_from, dict):
                problems.append(f"{prefix}: carried_over record is missing carried_from")
                continue

            rel_file = carried_from.get("file")
            match = carried_from.get("match")
            if not _is_repo_relative_path(rel_file) or not isinstance(match, dict) or not match:
                problems.append(f"{prefix}: invalid carried_from file or match")
                continue

            source_path = REPO_ROOT / rel_file
            if not source_path.is_file():
                problems.append(f"{prefix}: carried_from file does not exist: {rel_file}")
                continue

            if rel_file.endswith(".csv"):
                if rel_file not in csv_cache:
                    try:
                        csv_cache[rel_file] = _read_commented_csv(source_path)
                    except (OSError, csv.Error) as exc:
                        problems.append(
                            f"{prefix}: could not read {rel_file} ({exc})"
                        )
                        continue
                rows = csv_cache[rel_file]
                matched = [
                    row
                    for row in rows
                    if all(
                        k in row and row[k].strip() == str(v).strip()
                        for k, v in match.items()
                    )
                ]
                if not matched:
                    problems.append(
                        f"{prefix}: carried_from match {match!r} found no row in {rel_file}"
                    )
                    continue
                if len(matched) > 1:
                    problems.append(
                        f"{prefix}: carried_from match {match!r} matched {len(matched)} "
                        f"rows in {rel_file}"
                    )
                    continue
                row = matched[0]
                value_col = (
                    "ten_year_billions"
                    if "ten_year_billions" in row
                    else "value_billions"
                    if "value_billions" in row
                    else None
                )
                if value_col is None:
                    problems.append(
                        f"{prefix}: {rel_file} has neither ten_year_billions nor value_billions"
                    )
                    continue
                try:
                    expected = float(row[value_col])
                except (TypeError, ValueError):
                    problems.append(
                        f"{prefix}: non-numeric {value_col} {row[value_col]!r} in {rel_file}"
                    )
                    continue
                actual = record.get("deficit_effect_billions")
                if not _is_number(actual):
                    problems.append(
                        f"{prefix}: CSV carried_over record must set numeric deficit_effect_billions"
                    )
                    continue
                if abs(float(actual) - expected) > _CARRIED_OVER_TOL:
                    problems.append(
                        f"{prefix}: deficit_effect_billions {actual} differs from "
                        f"{rel_file} {value_col} {expected}"
                    )

            elif rel_file == _TARGET_REVISIONS_REL_PATH:
                from fiscal_model.ui.estimator_ranges import published_range_for

                policy_id = match.get("policy_id")
                bound = match.get("bound")
                allowed_keys = {"policy_id", "bound"}
                if bound == "tabulated":
                    allowed_keys = allowed_keys | {"source_row_text"}
                extra_match_keys = set(match) - allowed_keys
                if (
                    extra_match_keys
                    or not _is_nonempty_str(policy_id)
                    or bound not in ("low", "high", "range", "tabulated")
                ):
                    problems.append(
                        f"{prefix}: target_revisions match requires policy_id and "
                        "bound in ('low', 'high', 'range', 'tabulated')"
                    )
                    continue
                published = published_range_for(policy_id)
                if published is None:
                    problems.append(
                        f"{prefix}: published_range_for({policy_id!r}) returned None"
                    )
                    continue
                if bound == "tabulated":
                    problems.extend(
                        _tabulated_problems(prefix, record, match, published)
                    )
                elif bound in ("low", "high"):
                    expected = (
                        published.low_billions
                        if bound == "low"
                        else published.high_billions
                    )
                    actual = record.get("deficit_effect_billions")
                    if not _is_number(actual):
                        problems.append(
                            f"{prefix}: target_revisions {bound} bound requires "
                            "numeric deficit_effect_billions"
                        )
                    elif abs(float(actual) - expected) > _CARRIED_OVER_TOL:
                        problems.append(
                            f"{prefix}: deficit_effect_billions {actual} differs from "
                            f"target_revisions {policy_id} {bound} bound {expected}"
                        )
                else:
                    rng = record.get("deficit_range_billions")
                    if not isinstance(rng, dict) or not _is_number(rng.get("low")) or not _is_number(
                        rng.get("high")
                    ):
                        problems.append(
                            f"{prefix}: target_revisions range bound requires "
                            "numeric deficit_range_billions low and high"
                        )
                    else:
                        if abs(float(rng["low"]) - published.low_billions) > _CARRIED_OVER_TOL:
                            problems.append(
                                f"{prefix}: deficit_range_billions.low {rng['low']} differs "
                                f"from target_revisions {policy_id} low {published.low_billions}"
                            )
                        if abs(float(rng["high"]) - published.high_billions) > _CARRIED_OVER_TOL:
                            problems.append(
                                f"{prefix}: deficit_range_billions.high {rng['high']} differs "
                                f"from target_revisions {policy_id} high {published.high_billions}"
                            )
            else:
                problems.append(
                    f"{prefix}: unsupported carried_from file {rel_file!r}"
                )

    return problems


def _sort_exported_estimates(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort by published_date descending (nulls last), then estimate_id ascending."""
    with_date = sorted(
        (rec for rec in records if rec.get("published_date") is not None),
        key=lambda rec: rec["estimate_id"],
    )
    with_date.sort(key=lambda rec: rec["published_date"], reverse=True)
    without_date = sorted(
        (rec for rec in records if rec.get("published_date") is None),
        key=lambda rec: rec["estimate_id"],
    )
    return with_date + without_date


def published_estimates_payload(
    ledger: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Build the static export payload, raising ValueError if the ledger has problems."""
    problems = ledger_problems(ledger) + carried_over_problems(ledger)
    if problems:
        raise ValueError(
            "Published estimates ledger has problems:\n  - " + "\n  - ".join(problems)
        )

    data = load_ledger() if ledger is None else ledger
    exported_set = set(EXPORTED_STATUSES)
    presets: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for preset_id in sorted(data):
        exported = [
            copy.deepcopy(rec)
            for rec in data[preset_id]
            if rec["provenance"]["verification_status"] in exported_set
        ]
        if exported:
            presets[preset_id] = {"estimates": _sort_exported_estimates(exported)}

    return {
        "schema_version": 1,
        "sign_convention": SIGN_CONVENTION,
        "units": (
            "Billions of nominal dollars, as each estimator published them. "
            "Nothing is rescaled."
        ),
        "exported_statuses": list(EXPORTED_STATUSES),
        "reason_codes": [
            {"code": code, "label": label} for code, label in REASON_CODES.items()
        ],
        "presets": presets,
    }


__all__ = [
    "ESTIMATORS",
    "EXPORTED_STATUSES",
    "LAW_VINTAGES",
    "LEDGER_DIR",
    "REASON_CODES",
    "REPO_ROOT",
    "SCHEMA_PATH",
    "SCORING_BASES",
    "SIGN_CONVENTION",
    "VERIFICATION_STATUSES",
    "carried_over_problems",
    "estimates_for",
    "ledger_problems",
    "load_ledger",
    "published_estimates_payload",
]
