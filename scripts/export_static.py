#!/usr/bin/env python3
"""Write the static export the new site reads (tools plan FPC-5 and FPC-6).

Everything a visitor can see without scoring something new is computed here,
once a night, and written as JSON under ``site_data/``:

- ``manifest.json``: schema version, baseline vintage, budget window, counts.
- ``parameters.json``: the live elasticities, multipliers, shares and rates
  the calculator's scoring paths read, with provenance and code locations
  (``fiscal_model.parameter_registry.registry_payload``).
- ``errata.json``: the permanent record of verified corrections and errata
  (``fiscal_model.errata.errata_payload``).
- ``glossary.json``: the single-source glossary of public-finance and
  budget-scoring terms (``fiscal_model.glossary.glossary_payload``), kept out
  of snapshots and the scores fingerprint.
- ``methods-modules.json``: the module-by-module methods reference joined with
  live parameters and out-of-sample validation summaries
  (``fiscal_model.methods_manifest.methods_payload``), kept out of snapshots
  and the scores fingerprint.
- ``schema/score-result.v1.json``: the JSON Schema of one score, the API's own
  ``ScorePolicyResponse``. The site generates its TypeScript types from it.
- ``presets/index.json``: the API's ``/presets`` answer, whose ``cbo_published``
  says whether a document prints the preset's ``cbo_score``
  (``fiscal_model.validation.published_figures``), plus ``status``, the
  preset's curated legal status
  (``fiscal_model.policy_status``) or null, with ``pre_2025_law`` true when the
  score is measured against law before P.L. 119-21. Such a status also carries
  ``current_law`` (``fiscal_model.current_law_view``): what the preset scores on
  the site's own current-law baseline. ``scored_against`` names what a tariff
  score is a change from (the tariffs in place in 2024), and the older law the
  IRS funding score starts from; it is null elsewhere. ``starts_from`` names the
  tariffs in force that a live tariff score starts from, which are not the ones the
  CBO baseline counts; it is null elsewhere too.
- ``presets/<id>.json``: one preset,
  ``{"id": …, "conventional": …, "dynamic": …, "derivation": …}``, where
  ``conventional`` and ``dynamic`` are the API's ``/score/preset`` answers for
  that id and ``derivation`` is the step-by-step arithmetic block
  (``fiscal_model.derivation.derivation_payload``).
- ``package-joint.json``: Build's interaction channels and the microsim's
  measured overlap shares, for the one-window calculator total (bet 4).
- ``build-catalog.json``: the Build page's checkable rows, in catalog order,
  each with the same ``cbo_published`` and ``status`` fields. ``source_url`` is
  the page that prints the list price, where the row records one. A policy with
  no published score on file is listed at the calculator's own figure, unlinked.
- ``validation/scorecard.json``: the API's ``/validation/scorecard`` answer.
- ``validation/cbo2027_blind.json``: the CBO 2027 blind test, read from its
  archived result; never recomputed and never pooled.
- ``validation/cross_check.json``: the calculator beside two open-source models on
  options CRS chose. It is no kind of check and enters no average.
- ``validation/feedback_checks.json``: the view with economic feedback beside CBO's own
  estimates of three laws. It is no kind of check either and enters no average.
- ``validation/household_checks.json``: what the IRS paid to families in 2021 and 2023 beside
  the same credits on the household file. It enters no average either.
- ``validation/sealed.json``: the sealed battery, scored, never pooled with the
  out-of-sample tier.
- ``validation/evidence.json``: the generated validation figures the app's About
  and Methodology pages quote (``current_evidence.json``), copied as is.
- ``validation/miss_explanations.json``: owner-approved explanations of
  benchmark misses (``fiscal_model.validation.miss_explanations.approved_explanations``).
- ``tracker/index.json``: the bills whose CBO cost estimate has been read in
  CBO's own document (``bill_tracker/cbo_estimates_read.csv``), each with the
  estimate, where the bill stands on congress.gov and the day that was read
  (``bill_tracker/bill_status.json``, which the nightly job writes).
- ``values.json``: Build's five starting philosophies and the package the
  deterministic composer picks for each, with the "why" line for every pick.
  ``off_limits`` lists what the position rules out, and ``off_the_table`` names
  the largest option that kept out.
- ``classroom/index.json``, ``classroom/<id>.json`` and ``classroom/rubrics.json``:
  the Classroom assignments as a student sees them (without instructor notes or
  the numbers an answer is checked against; the engine's ``/classroom/check``
  holds those) plus the open instructor rubrics (``classroom.rubrics.rubrics_payload``).
- ``ranges.json``: where a corporate-rate or published-range preset sits among
  the houses that scored it (``estimator_ranges.house_strip``).
- ``estimates.json``: published scores of each preset by other organizations, as published; see docs/PROVENANCE_POLICY.md
- ``baseline.json``: CBO's February 2026 deficit, debt held by the public and
  nominal GDP by fiscal year, so a proposal page can draw the policy on the
  baseline. Deficit keeps CBO's sign.
- ``budget-anatomy.json``: CBO historical and February 2026 baseline federal
  budget levels by fiscal year, built offline from pinned CBO source files
  (``scripts/build_budget_anatomy.py``).
- ``changes.json``: what moved since the previous export, kept for a year:
  preset scores that moved by more than 0.5% (old and new figures), bills added
  to the tracker's list, and a baseline vintage change. Each item says
  whether it is a score change or a data refresh. It is built only from
  exported files, so no visitor's scenario can ever appear in it.
- ``snapshots/``: a frozen copy of the scored figures for each scores
  fingerprint, written once and never rewritten (``scripts/site_snapshots.py``).
  The export keeps this directory when it replaces the rest of ``out``.
- ``social-security.json``: the Social Security page's inputs (Trustees
  baseline rates, OCACT options and their annual paths, the CRFB comparison)
  plus the ledger's own answers for current law and each option alone, which
  the site's TypeScript ledger is tested against.

The script calls the API's own endpoint functions, so an exported preset is the
API's answer by construction; ``tests/test_export_static.py`` checks it anyway.
The output carries no timestamps, so exporting twice on one day writes identical
files. The dates in it are the days the tracker's bills were last read, which the
nightly job moves, and ``manifest.json``'s ``scores_date``, the day the snapshot
content last changed: it moves when anything a snapshot holds changes (a figure, a
year-by-year path, a published comparison score, an error band, a list price or
a validation tier), and share links carry it as ``v=`` so a page can say when
the numbers behind an old link were recomputed.

Usage:
    python scripts/export_static.py                 # writes site_data/
    python scripts/export_static.py --out /tmp/x    # writes elsewhere
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from bill_tracker.cbo_list import CboEstimate
    from bill_tracker.status_file import BillRecord

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: Names the scored result's schema (``schema/``). Bump it when a field of that result is
#: removed or changes meaning; adding a field does not, and neither do the other files.
SCHEMA_VERSION = 1
DEFAULT_OUT = ROOT / "site_data"

#: What a Build row prints as its source when no document scores the policy and
#: the list price is the calculator's own figure.
OWN_LIST_PRICE_SOURCE = "This calculator (no published score)"


#: How many digits of a number the export keeps, and the size below which a number is written as
#: zero. The last few of a float's 17 digits depend on the processor and on how NumPy was built.
#: Written out in full, they made the nightly job commit up to 26 files in which nothing had changed.
SIGNIFICANT_DIGITS = 10
NEAR_ZERO = 1e-9


def _settled(value: Any) -> Any:
    """``value`` with every float in it cut to the digits that every machine agrees on."""
    if isinstance(value, float):
        return 0.0 if abs(value) < NEAR_ZERO else float(f"{value:.{SIGNIFICANT_DIGITS}g}")
    if isinstance(value, dict):
        return {key: _settled(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_settled(item) for item in value]
    return value


def _write(path: Path, payload: Any, *, compact: bool = False) -> None:
    """Indented JSON, or for large files one top-level entry per line.

    The compact layout keeps the file small and still gives git a line per entry,
    so a diff shows which entries changed.
    """
    payload = _settled(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not compact:
        text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    else:

        def line(value: Any) -> str:
            return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

        if isinstance(payload, list):
            text = "[\n" + ",\n".join(line(v) for v in payload) + "\n]"
        else:
            items = []
            for key, value in payload.items():
                if isinstance(value, list):
                    inner = ",\n".join(line(v) for v in value)
                    items.append(f"{line(key)}:[\n{inner}\n]")
                else:
                    items.append(f"{line(key)}:{line(value)}")
            text = "{\n" + ",\n".join(items) + "\n}"
    path.write_text(text + "\n", encoding="utf-8")


#: Presets the house strip can draw. A statutory-rate change with no direct
#: multi-house score uses the converted per-point record. A policy whose own
#: target is a published range uses that range, not a scaled rate.
STRIP_POLICY_IDS: dict[str, str] = {
    "corporate-28pct": "corporate_28_current_law",
    "corporate-15pct": "corporate_15_current_law",
    "pillar-two-adoption": "pillar_two_adoption",
    "tariff-reciprocal": "reciprocal_tariffs",
    "tariff-universal-10pct": "trump_universal_10",
    "tcja-full-extension": "tcja_full_extension",
}


def estimator_strips_payload(model_billions_by_preset: dict[str, float]) -> dict[str, Any]:
    """House strips for the presets that have one. Keyed by preset id."""
    import api
    from fiscal_model.preset_ids import resolve_preset
    from fiscal_model.ui.estimator_ranges import house_strip
    from fiscal_model.ui.preset_validation import TIER_FITTED, get_validation_badge

    strips: dict[str, Any] = {}
    for preset_id, policy_id in STRIP_POLICY_IDS.items():
        label = resolve_preset(preset_id) or preset_id
        policy, _use_real_data = api._build_preset_policy(label)
        badge = get_validation_badge(preset_id)
        fitted = None
        if badge is not None and badge.get("tier") == TIER_FITTED:
            fitted = float(badge["official"])
        strip = house_strip(
            policy_id=policy_id,
            policy=policy,
            model_billions=model_billions_by_preset[preset_id],
            fitted_target_billions=fitted,
        )
        if strip is not None:
            strips[preset_id] = strip
    return strips


def estimates_payload() -> dict[str, Any]:
    """Published estimates ledger plus per-preset model calibration metadata."""
    import api
    from fiscal_model.preset_ids import resolve_preset
    from fiscal_model.published_estimates import ESTIMATORS, published_estimates_payload
    from fiscal_model.ui.estimator_ranges import calibration_for

    payload = published_estimates_payload()
    for preset_id in sorted(payload["presets"]):
        if preset_id not in STRIP_POLICY_IDS:
            continue
        label = resolve_preset(preset_id) or preset_id
        policy, _use_real_data = api._build_preset_policy(label)
        houses, note = calibration_for(policy)
        if not houses:
            continue
        codes: list[str] = []
        for house_name in houses:
            matches = [
                code
                for code, est_label in ESTIMATORS.items()
                if house_name in est_label
            ]
            if len(matches) != 1:
                raise ValueError(
                    f"calibration house {house_name!r} matched {len(matches)} "
                    f"estimators in ESTIMATORS: {matches}"
                )
            codes.append(matches[0])
        # The channel is calibrated to two specific scores, named by
        # ``corporate.RATE_ONLY_CALIBRATION_SHARES`` as "<estimator>_fy<start>_<end>"
        # and both of the 21% to 28% step. Only those records carry the tag: an
        # organization's other editions, and its scores of other rate steps, do not.
        from fiscal_model.corporate import RATE_ONLY_CALIBRATION_SHARES

        estimate_ids = sorted(
            record["estimate_id"]
            for record in payload["presets"][preset_id]["estimates"]
            if (
                f"{record['estimator']}_fy{record['window']['start_year']}"
                f"_{record['window']['end_year']}"
            )
            in RATE_ONLY_CALIBRATION_SHARES
            and (record.get("policy_step") or {}).get("from") == 21.0
            and (record.get("policy_step") or {}).get("to") == 28.0
        )
        payload["presets"][preset_id]["calibration"] = {
            "estimators": sorted(codes),
            "estimate_ids": estimate_ids,
            "note": note,
        }
    return payload


def _commented_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return list(csv.DictReader(body))


def parameters_payload() -> dict[str, Any]:
    """The live parameter registry (``fiscal_model.parameter_registry``)."""
    from fiscal_model.parameter_registry import registry_payload

    return registry_payload()


def errata_payload() -> dict[str, Any]:
    """The permanent errata record (``fiscal_model.errata``)."""
    from fiscal_model.errata import errata_payload as load_errata

    return load_errata()


def glossary_payload() -> dict[str, Any]:
    """The single-source glossary (``fiscal_model.glossary``)."""
    from fiscal_model.glossary import glossary_payload as load_glossary_payload

    return load_glossary_payload()


def methods_modules_payload(
    parameters: dict[str, Any], evidence: dict[str, Any]
) -> dict[str, Any]:
    """The module-by-module methods reference (``fiscal_model.methods_manifest``)."""
    from fiscal_model.methods_manifest import methods_payload

    return methods_payload(parameters, evidence)


def baseline_payload() -> dict[str, Any]:
    """The live CBO edition's deficit, debt and nominal GDP over its ten years.

    Read from the transcribed CBO tables. ``deficit_billions`` keeps CBO's
    sign: negative is a deficit. The site flips it for display.
    """
    from fiscal_model.edition import LIVE_EDITION, edition_label, live_first_year

    data = ROOT / "fiscal_model" / "data_files" / "cbo_baseline"
    first = live_first_year()
    budget: dict[tuple[str, int], float] = {}
    for row in _commented_csv(data / "cbo_budget_baseline.csv"):
        if row["vintage"] != LIVE_EDITION:
            continue
        if row["variable"] not in {"deficit_total", "debt_held_by_public"}:
            continue
        budget[(row["variable"], int(row["fiscal_year"]))] = float(row["value"])
    gdp: dict[int, float] = {}
    for row in _commented_csv(data / "cbo_economic_baseline.csv"):
        if row["vintage"] == LIVE_EDITION and row["variable"] == "nominal_gdp":
            gdp[int(row["fiscal_year"])] = float(row["value"])
    years = []
    for year in range(first, first + 10):
        years.append(
            {
                "fiscal_year": year,
                "deficit_billions": budget[("deficit_total", year)],
                "debt_held_by_public_billions": budget[("debt_held_by_public", year)],
                "nominal_gdp_billions": gdp[year],
            }
        )
    return {
        "vintage": LIVE_EDITION,
        "vintage_label": edition_label(LIVE_EDITION),
        "window": f"FY{first}-{first + 9}",
        "years": years,
    }


def budget_anatomy_payload() -> dict[str, Any]:
    """CBO historical and February 2026 baseline budget levels (``scripts/build_budget_anatomy.py``)."""
    from scripts.build_budget_anatomy import build_payload

    return build_payload()


def score_preset_payload(preset_id: str, *, dynamic: bool) -> dict[str, Any]:
    """The API's ``/score/preset`` answer for ``preset_id``, as JSON-ready data."""
    import api

    response = api.score_preset(
        api.ScorePresetRequest(preset_name=preset_id, dynamic=dynamic),
        _api_key_label="static-export",
    )
    return response.model_dump(mode="json")


def preset_views_payload(
    preset_id: str,
    comparison_models: dict[bool, Any] | None = None,
    *,
    policy: Any = None,
    use_real_data: bool | None = None,
) -> dict[str, Any]:
    """Who pays, economic effects and other models for ``preset_id``, scored as ``/score/preset`` scores it."""
    import api
    from fiscal_model.models.comparison import build_default_comparison_models
    from fiscal_model.preset_ids import resolve_preset
    from fiscal_model.result_views import (
        bill_parts_view,
        distribution_view,
        economic_view,
        models_view,
        tariff_view,
    )

    if policy is None or use_real_data is None:
        label = resolve_preset(preset_id) or preset_id
        policy, use_real_data = api._build_preset_policy(label)
    scorer = api.FiscalPolicyScorer(
        start_year=max(int(getattr(policy, "start_year", api.APP_DEFAULT_START_YEAR)), api.APP_DEFAULT_START_YEAR),
        use_real_data=use_real_data,
    )
    result = scorer.score_policy(policy, dynamic=False)
    cache = comparison_models if comparison_models is not None else {}
    if use_real_data not in cache:
        cache[use_real_data] = build_default_comparison_models(api.FiscalPolicyScorer, use_real_data=use_real_data)
    views = {
        "id": preset_id,
        "distribution": distribution_view(policy, result),
        "economic": economic_view(policy, result),
        "models": models_view(policy, cache[use_real_data]),
    }
    extra = {
        "tariffs": tariff_view(policy, result),
        "parts": bill_parts_view(preset_id, policy, result),
    }
    return {**views, **{name: view for name, view in extra.items() if view is not None}}


def law_status_payload(label: str) -> dict[str, Any] | None:
    """The curated legal status of a preset (``fiscal_model.policy_status``), or None."""
    from fiscal_model.current_law_view import current_law_answer
    from fiscal_model.policy_status import STATUS_AS_OF, get_policy_status

    status = get_policy_status(label)
    if status is None:
        return None
    answer = current_law_answer(label)
    return {
        "status": status.status,
        "label": status.label,
        "note": status.note.replace("\\$", "$"),
        "pre_2025_law": status.pre_2025_law,
        "scored_against": status.scored_against or None,
        "starts_from": status.starts_from or None,
        "as_of": status.as_of or STATUS_AS_OF,
        "current_law": None if answer is None else answer.to_export(),
    }


def preset_index_payload() -> dict[str, Any]:
    import api

    payload = api.list_presets().model_dump(mode="json")
    for info in payload["presets"]:
        info["status"] = law_status_payload(info["name"])
    return payload


def build_catalog_payload(calculator: dict[str, float] | None = None) -> list[dict[str, Any]]:
    """Build's rows. ``calculator`` maps preset id to its conventional ten-year figure.

    A list price is a published estimate. Where no document prints one for the
    policy, the row carries the calculator's own score, says so in ``source``
    and is flagged unpublished, so a package never adds up a figure nobody
    stands behind (``planning/lanes/REVIEW_source_labels.md``).
    """
    from fiscal_model.app_data import CBO_SCORE_MAP
    from fiscal_model.ui.preset_validation import is_published_figure, published_range_for
    from fiscal_model.ui.tabs.deficit_target import build_catalog

    rows = []
    for option in build_catalog(CBO_SCORE_MAP).values():
        row = asdict(option)
        published = is_published_figure(option.build_id, option.score)
        if not published and calculator and option.build_id in calculator:
            row["score"] = round(float(calculator[option.build_id]), 1)
            row["source"] = OWN_LIST_PRICE_SOURCE
            row["source_date"] = row["source_url"] = ""
        row["exclusive_groups"] = list(option.exclusive_groups)
        row["subsumes"] = list(option.subsumes)
        row["tags"] = dict(option.tags)
        row["cbo_published"] = published
        ends = published_range_for(option.build_id)
        row["cbo_range"] = list(ends) if ends else None
        row["status"] = law_status_payload(option.label)
        rows.append(row)
    return rows


def package_joint_payload() -> dict[str, Any]:
    """What Build needs to total a package on one window (bet 4).

    Each catalog row's interaction channels, their plain names, and every pair
    whose relation is known, with its kind and, where one is measured, the
    overlap as a **share** of the reference member's own standalone yield and
    the method behind it. Shares only: the microsim's dollar levels are not on
    the list-price scale (``package_interactions``' own rule).
    """
    from itertools import combinations

    from fiscal_model import package_interactions as pi

    pairs = []
    for a, b in combinations(sorted(pi.INTERACTION_CHANNELS), 2):
        kind = pi.pair_kind(a, b)
        if kind is None:
            continue
        entry: dict[str, Any] = {
            "a": a, "b": b, "kind": kind, "share": None, "reference": None, "method": None
        }
        if kind == pi.KIND_INTERACTING:
            m = pi.measured_interaction_share(a, b)
            if m is not None and m.share is not None:
                entry["share"] = m.share
                entry["reference"] = m.reference
                entry["method"] = m.method
        pairs.append(entry)
    return {
        "channels": {k: sorted(v - {"tcja_composite"}) for k, v in sorted(pi.INTERACTION_CHANNELS.items())},
        "channel_labels": dict(pi._CHANNEL_LABELS),
        "measurable": sorted(pi.MICROSIM_MEASURABLE_IDS),
        "pairs": pairs,
    }


def evidence_payload() -> dict[str, Any]:
    """The generated validation figures, as ``current_evidence`` reads them."""
    from fiscal_model.validation import current_evidence

    return json.loads(current_evidence.EVIDENCE_PATH.read_text(encoding="utf-8"))


def sealed_payload() -> dict[str, Any]:
    """The sealed battery (``fiscal_model/validation/sealed.py``), as the Methods page shows it.

    Never pooled with the 44 out-of-sample rows: it has its own file, and the
    page prints it in its own table (6 Dec 2026 review, finding 2.3).
    """
    from fiscal_model.validation.sealed import SEALED_CASES
    from scripts.sealed_battery import build_report

    report = build_report()
    urls = {case.case_id: case.score.source_url for case in SEALED_CASES}
    names = {case.case_id: case.score.name for case in SEALED_CASES}
    for row in [*report["rows"], *report["retired"]]:
        row["source_url"] = urls.get(row["case_id"])
        row.setdefault("name", names.get(row["case_id"]))
    return report


def cross_check_payload() -> dict[str, Any]:
    """The calculator beside two open-source models, as the Audit page shows it."""
    from fiscal_model.validation.cross_check import cross_check

    return cross_check()


def feedback_checks_payload() -> dict[str, Any]:
    """Economic feedback beside CBO's estimates of three laws, and work under one of them."""
    from fiscal_model.validation.feedback_checks import (
        Check,
        check_on_rates,
        check_on_work,
        feedback_checks,
    )

    def as_dict(check: Check) -> dict[str, Any]:
        lines = [
            {"what": line.what, "unit": line.unit, "cbo": float(line.cbo), "here": float(line.here)}
            for line in check.lines
        ]
        return {**check._asdict(), "lines": lines}

    return {
        "laws": [as_dict(check) for check in feedback_checks()],
        "work": as_dict(check_on_work()),
        "rates": as_dict(check_on_rates()),
    }


def household_checks_payload() -> dict[str, Any]:
    """What the IRS paid to families, beside the same credits on the household file."""
    from fiscal_model.validation.household_checks import household_checks

    return {
        "checks": [
            {
                **check._asdict(),
                "rows": [row._asdict() for row in check.rows],
                "irs": check.irs,
                "here": check.here,
            }
            for check in household_checks()
        ]
    }


def cbo2027_blind_payload() -> dict[str, Any]:
    """The CBO 2027 blind test as the Audit page shows it.

    Read from the archived result of 2026-12-11 and the owner-approved public
    notes. Nothing here runs the engine, so the published blind figures cannot
    move when the model does.
    """
    from fiscal_model.validation.blind_cbo2027 import (
        BLIND_CASES,
        DATA_DIR,
        RETIRED_FROM_BLIND,
        STUDY_RECORD,
        load_archive,
    )

    archive = load_archive()
    notes = json.loads((DATA_DIR / "public_notes.json").read_text(encoding="utf-8"))
    cases = {case.case_id: case for case in BLIND_CASES}
    corrected = {r["case_id"]: r for r in archive["corrected_entry_reading"]["rows"]}
    rows = []
    for row in archive["rows"]:
        case = cases[row["case_id"]]
        fixed = corrected.get(row["case_id"])
        rows.append({
            "case_id": row["case_id"],
            "label": case.score.name.replace("CBO 2026 Option", "Option"),
            "group": row["group"],
            "source": row["source"],
            "source_url": row["page"],
            "published_10yr_billions": row["published_10yr_billions"],
            "model_10yr_billions": row["model_10yr_billions"],
            "percent_difference": row["percent_difference"],
            "corrected_model_10yr_billions": fixed["model_10yr_billions"] if fixed else None,
            "corrected_percent_difference": fixed["percent_difference"] if fixed else None,
            "retired_from_blind": list(RETIRED_FROM_BLIND[row["case_id"]])
            if row["case_id"] in RETIRED_FROM_BLIND else None,
            "study_record": STUDY_RECORD.get(row["case_id"]),
            "gap_note": notes["gap_notes"].get(row["case_id"]),
        })
    return {
        "volume": archive["volume"],
        "released": archive["released"],
        "scored_on": archive["scored_on"],
        "engine_pin": archive["engine_pin"],
        "options_in_volume": archive["classification"]["options"],
        "options_with_a_row": archive["classification"]["options_with_a_runnable_row"],
        "repeat_designs": archive["repeat_designs"],
        "repeat_designs_corrected": archive["corrected_entry_reading"]["repeat_designs"],
        "card": notes["card"],
        "surtax_rows": notes["surtax_rows"],
        "surtax_note": notes["surtax_note"],
        "caveats": notes["caveats"],
        "rows": rows,
    }


def scorecard_payload() -> dict[str, Any]:
    import api

    # Each entry carries ``budget_window`` so the Methods page can print it
    # (6 Dec 2026 review, finding 2.4).
    return api.validation_scorecard().model_dump(mode="json")


def miss_explanations_payload() -> dict[str, Any]:
    """Owner-approved benchmark miss explanations (``fiscal_model.validation.miss_explanations``)."""
    from fiscal_model.validation.miss_explanations import approved_explanations

    return approved_explanations()


def tracker_payload(
    estimates: dict[str, CboEstimate] | None = None,
    records: dict[str, BillRecord] | None = None,
    today: dt.date | None = None,
) -> dict[str, Any]:
    """The Bill tracker: the checked CBO estimates, each beside where its bill stands today."""
    from bill_tracker.cbo_list import load_estimates
    from bill_tracker.ingestor import congress_gov_url
    from bill_tracker.status_file import congress_ends, load_records, newer_estimate, standing

    if estimates is None:
        estimates = load_estimates()
    if records is None:
        records = load_records()
    if today is None:
        today = dt.datetime.now(dt.timezone.utc).date()

    rows = []
    for bill_id, estimate in sorted(
        estimates.items(), key=lambda item: (-abs(item[1].deficit_millions), item[0])
    ):
        bill_type, number, congress = bill_id.split("-")
        # A bill added to the list since the last nightly run has no reading yet.
        record = records.get(bill_id)
        status, reached = standing(bill_id, record, today) if record else (None, None)
        newer = newer_estimate(estimate, record) if record else None
        rows.append(
            {
                "id": bill_id,
                "type": bill_type,
                "number": number,
                "name": estimate.name,
                "status": status,
                "reached": reached,
                "law": record.law if record else None,
                "latest_action": record.latest_action if record else None,
                "latest_action_date": record.latest_action_date.isoformat() if record else None,
                "read_on": record.read_on.isoformat() if record else None,
                "url": congress_gov_url(int(congress), bill_type, number),
                "estimate": {
                    "published": estimate.published.isoformat(),
                    "version": estimate.version,
                    "first_year": estimate.first_year,
                    "last_year": estimate.last_year,
                    "direct_spending_millions": estimate.direct_spending_millions,
                    "revenues_millions": estimate.revenues_millions,
                    "deficit_millions": estimate.deficit_millions,
                    "later_appropriations_millions": estimate.later_appropriations_millions,
                    "url": estimate.cbo_url,
                    "document_url": estimate.document_url,
                    "read_on": estimate.read_on.isoformat(),
                },
                "newer_estimate": (
                    {"published": newer.published.isoformat(), "url": newer.url} if newer else None
                ),
                "note": estimate.note or None,
                "note_url": estimate.note_url or None,
            }
        )
    congresses = sorted({int(bill_id.split("-")[2]) for bill_id in estimates})
    readings = [records[bill_id].read_on for bill_id in estimates if bill_id in records]
    return {
        "listed": len(rows),
        "last_read": max(readings).isoformat() if readings else None,
        "congresses": [
            {
                "number": congress,
                "ends": congress_ends(congress).isoformat(),
                "over": today > congress_ends(congress),
            }
            for congress in congresses
        ],
        "sign_convention": "Millions of dollars over the years shown; a positive number raises the deficit.",
        "rows": rows,
    }


def values_payload() -> dict[str, Any]:
    """Build's "Start from your values": each archetype and its composed package."""
    from fiscal_model.composer.archetypes import load_archetypes
    from fiscal_model.composer.composer import compose_values_package
    from fiscal_model.composer.values_schema import off_limits

    archetypes = []
    for archetype in load_archetypes().values():
        package = compose_values_package(archetype.vector)
        vector = package.vector
        archetypes.append(
            {
                "id": archetype.id,
                "name": archetype.name,
                "one_line": archetype.one_line,
                "chips": list(archetype.chips),
                "target_pct_gdp": float(vector.target_pct_gdp),
                "off_limits": off_limits(vector),
                "off_the_table": package.off_the_table,
                "gap_billions": package.gap_billions,
                "total_billions": package.total_billions,
                "picks": [
                    {
                        "policy_id": pick.policy_id,
                        "label": pick.label,
                        "score": pick.score,
                        "why": pick.why,
                        "tags": dict(pick.tags),
                    }
                    for pick in package.picks
                ],
            }
        )
    return {"archetypes": archetypes}


def social_security_payload() -> dict[str, Any]:
    """Everything the Social Security page needs; the site runs the ledger itself."""
    from fiscal_model.social_security import trust_fund as tf
    from fiscal_model.social_security.crfb_benchmark import METRIC_LABELS, crfb_comparison
    from fiscal_model.social_security.options import BUILD_ID_TO_PROVISION, UNMAPPED_BUILD_IDS

    years = list(range(tf.FIRST_YEAR, tf.LAST_YEAR + 2))
    paths = tf.load_provision_paths()

    def checked(projection: tf.Projection) -> dict[str, Any]:
        return {
            "provision_ids": list(projection.provision_ids),
            "depletion_year": projection.depletion_year,
            "payable_at_depletion": projection.payable_at_depletion,
            "change_in_actuarial_balance": projection.change_in_actuarial_balance,
            "computed_actuarial_balance": projection.computed_actuarial_balance,
            "trust_fund_ratio": list(projection.trust_fund_ratio),
        }

    catalog = tf.load_catalog()
    return {
        "first_year": tf.FIRST_YEAR,
        "last_year": tf.LAST_YEAR,
        "reserves_end_2025": tf.RESERVES_END_2025,
        "baseline_cost_rate_2101": tf.BASELINE_COST_RATE_2101,
        "trustees": {
            "actuarial_balance": tf.TRUSTEES_ACTUARIAL_BALANCE,
            "oasdi_depletion_year": tf.TRUSTEES_OASDI_DEPLETION_YEAR,
            "oasdi_payable_pct": tf.TRUSTEES_OASDI_PAYABLE_PCT,
            "oasi_depletion": tf.TRUSTEES_OASI_DEPLETION,
            "oasi_payable_pct": tf.TRUSTEES_OASI_PAYABLE_PCT,
        },
        "baseline": [asdict(row) for row in tf.load_baseline() if row.year >= tf.FIRST_YEAR - 1],
        "categories": tf.CATEGORY_LABELS,
        "build_provisions": BUILD_ID_TO_PROVISION,
        "build_not_counted": UNMAPPED_BUILD_IDS,
        "provisions": [
            {**asdict(p), "source_url": p.source_url,
             "change_cost_rate": [paths[p.provision_id].change_cost_rate[y] for y in years],
             "change_income_rate": [paths[p.provision_id].change_income_rate[y] for y in years]}
            for p in catalog
        ],
        "crfb": [
            {
                "crfb_item": r.crfb_item,
                "measure": METRIC_LABELS[r.metric] + (" (OASI)" if r.framing == "oasi" else ""),
                "crfb": r.display(r.crfb_value, ours=False),
                "ours": r.display(r.our_value, ours=True),
                "our_basis": r.our_basis,
                "note": r.note,
                "source_url": r.source_url,
            }
            for r in crfb_comparison()
        ],
        "checks": [checked(tf.project(()))]
        + [checked(tf.project((p.provision_id,))) for p in catalog],
    }


def classroom_payloads() -> dict[str, Any]:
    """Classroom assignments as students see them: no instructor notes, no answers."""
    from classroom.engine import AssignmentLoader
    from classroom.web import assignment_payload, index_payload

    loader = AssignmentLoader()
    return {
        "index": index_payload(loader),
        "assignments": [assignment_payload(loader.load(i)) for i in loader.list_assignments()],
    }


def classroom_rubrics_payload() -> dict[str, Any]:
    """Open instructor rubrics and discussion questions (``classroom.rubrics``)."""
    from classroom.rubrics import rubrics_payload

    return rubrics_payload()


_COMMIT_SHA = re.compile(r"^[0-9a-fA-F]{40}$")


def _git(*args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def source_commit() -> tuple[str | None, bool]:
    """The commit checked out when the export ran, and whether tracked code was edited.

    ``source_tree_dirty`` is true when tracked files outside ``site_data/`` and
    ``bill_tracker/bill_status.json`` (the two paths the nightly job rewrites)
    have uncommitted edits on top of the checked-out commit.
    """
    env_sha = os.environ.get("GITHUB_SHA", "").strip()
    if _COMMIT_SHA.fullmatch(env_sha):
        sha: str | None = env_sha.lower()
    else:
        head = (_git("rev-parse", "HEAD") or "").strip()
        sha = head.lower() if _COMMIT_SHA.fullmatch(head) else None
    status = _git(
        "status",
        "--porcelain",
        "--untracked-files=no",
        "--",
        ".",
        ":(exclude)site_data",
        ":(exclude)bill_tracker/bill_status.json",
    )
    dirty = bool(status and status.strip())
    return sha, dirty


def scores_date(fingerprint: str, previous: dict[str, Any] | None, today: str) -> str:
    """Keep the previous date while the snapshot content is unchanged; otherwise today.

    Moves when anything a snapshot holds changes (a figure, a year-by-year path,
    a published comparison score, an error band, a list price or a validation tier).
    """
    if previous and previous.get("scores_fingerprint") == fingerprint and previous.get("scores_date"):
        return str(previous["scores_date"])
    return today


#: A preset figure must move by more than this share (or $0.1B near zero) to be listed.
CHANGE_THRESHOLD = 0.005
CHANGE_FLOOR_BILLIONS = 0.1
#: How long changes.json keeps an item, and the most it keeps.
CHANGES_KEEP_DAYS = 400
CHANGES_KEEP_MAX = 500


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def export_snapshot(out: Path) -> dict[str, Any] | None:
    """The figures an export published, read back from its files; None if there is no export."""
    index = _read_json(out / "presets" / "index.json")
    if not isinstance(index, dict):
        return None
    presets: dict[str, Any] = {}
    vintages: set[str] = set()
    for info in index.get("presets", []):
        data = _read_json(out / "presets" / f"{info['id']}.json")
        if not isinstance(data, dict):
            continue
        conventional = data.get("conventional") or {}
        dynamic = data.get("dynamic") or {}
        presets[info["id"]] = {
            "name": info.get("name") or conventional.get("policy_name") or info["id"],
            "conventional": conventional.get("ten_year_deficit_impact"),
            "dynamic": dynamic.get("dynamic_adjusted_impact"),
        }
        if conventional.get("baseline_vintage"):
            vintages.add(conventional["baseline_vintage"])
    # None when the export has no checked list, as none had before December 26, 2026.
    listed: dict[str, str] | None = None
    tracker = _read_json(out / "tracker" / "index.json")
    if isinstance(tracker, dict) and "listed" in tracker:
        listed = {row["id"]: row["name"] for row in tracker["rows"]}
    return {"presets": presets, "listed_bills": listed, "vintages": sorted(vintages)}


def _moved(old: Any, new: Any) -> bool:
    if old is None or new is None:
        return (old is None) != (new is None)
    diff = abs(float(new) - float(old))
    return diff > max(CHANGE_FLOOR_BILLIONS, CHANGE_THRESHOLD * abs(float(old)))


def _rounded(value: Any) -> Any:
    return None if value is None else round(float(value), 1)


def changes_between(
    before: dict[str, Any] | None, after: dict[str, Any], today: str
) -> list[dict[str, Any]]:
    """What moved from one export to the next. Nothing when there is no earlier export."""
    if not before:
        return []
    items: list[dict[str, Any]] = []
    if before["vintages"] != after["vintages"]:
        items.append(
            {
                "date": today,
                "category": "data",
                "kind": "baseline",
                "id": "baseline",
                "title": "Baseline vintage",
                "old": ", ".join(before["vintages"]),
                "new": ", ".join(after["vintages"]),
                "href": "/methods",
            }
        )
    for preset_id, now in sorted(after["presets"].items()):
        then = before["presets"].get(preset_id)
        if then is None:
            continue
        if _moved(then["conventional"], now["conventional"]) or _moved(then["dynamic"], now["dynamic"]):
            items.append(
                {
                    "date": today,
                    "category": "score",
                    "kind": "preset",
                    "id": preset_id,
                    "title": now["name"],
                    "old": _rounded(then["conventional"]),
                    "new": _rounded(now["conventional"]),
                    "old_dynamic": _rounded(then["dynamic"]),
                    "new_dynamic": _rounded(now["dynamic"]),
                    "href": f"/explore/{preset_id}",
                }
            )
    before_list, after_list = before["listed_bills"], after["listed_bills"]
    if before_list is not None and after_list is not None:
        for bill_id in sorted(set(after_list) - set(before_list)):
            items.append(
                {
                    "date": today,
                    "category": "data",
                    "kind": "cbo_listed",
                    "id": bill_id,
                    "title": after_list[bill_id],
                    "old": None,
                    "new": None,
                    "href": "/tracker",
                }
            )
    return items


def merged_changes(
    previous: list[dict[str, Any]], new: list[dict[str, Any]], today: str
) -> list[dict[str, Any]]:
    """New items first, then the kept ones, newest first, trimmed by age and count."""
    cutoff = (dt.date.fromisoformat(today) - dt.timedelta(days=CHANGES_KEEP_DAYS)).isoformat()
    # "cbo_estimate" items announced amounts typed in by hand, most of them another
    # bill's. They were withdrawn on 2026-12-26 (planning/lanes/REVIEW_bill_tracker_amounts.md).
    kept = [
        item
        for item in previous
        if str(item.get("date", "")) >= cutoff and item.get("kind") != "cbo_estimate"
    ]
    items = sorted(new + kept, key=lambda item: str(item.get("date", "")), reverse=True)
    return items[:CHANGES_KEEP_MAX]


def _previous_manifest(out: Path) -> dict[str, Any] | None:
    for path in (out / "manifest.json", DEFAULT_OUT / "manifest.json"):
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
    return None


def _set_aside_snapshots(out: Path) -> Path | None:
    """Move ``out/snapshots`` to a temporary directory, or None if there are none."""
    import tempfile

    source = out / "snapshots"
    if not source.is_dir():
        return None
    holding = Path(tempfile.mkdtemp(prefix="fpc-snapshots-"))
    shutil.copytree(source, holding / "snapshots")
    return holding


def _restore_snapshots(holding: Path | None, out: Path) -> None:
    if holding is None:
        return
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(holding / "snapshots", out / "snapshots")
    shutil.rmtree(holding, ignore_errors=True)


def export(
    out: Path,
    *,
    today: str | None = None,
    commit: tuple[str | None, bool] | None = None,
) -> dict[str, Any]:
    """Write the whole export to ``out`` (replacing it) and return the manifest."""
    import api

    previous = _previous_manifest(out)
    before = export_snapshot(out)
    previous_changes = _read_json(out / "changes.json")
    if not isinstance(previous_changes, dict):
        previous_changes = {"items": []}
    day = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    # The frozen research snapshots outlive every export: set them aside, then put them back.
    kept_snapshots = _set_aside_snapshots(out)
    if out.exists():
        shutil.rmtree(out)
    _restore_snapshots(kept_snapshots, out)

    parameters = parameters_payload()
    _write(out / "parameters.json", parameters)
    errata = errata_payload()
    _write(out / "errata.json", errata)
    _write(out / "glossary.json", glossary_payload())

    index = preset_index_payload()
    _write(out / "presets" / "index.json", index)

    from fiscal_model.derivation import derivation_payload
    from fiscal_model.preset_ids import resolve_preset

    vintages: set[str] = set()
    comparison_models: dict[bool, Any] = {}
    windows: set[str] = set()
    headlines: dict[str, float] = {}
    conventional_scores: dict[str, float] = {}
    for preset in index["presets"]:
        conventional = score_preset_payload(preset["id"], dynamic=False)
        dynamic = score_preset_payload(preset["id"], dynamic=True)
        label = resolve_preset(preset["id"]) or preset["id"]
        policy, use_real_data = api._build_preset_policy(label)
        derivation = derivation_payload(policy, conventional, dynamic)
        views = preset_views_payload(
            preset["id"],
            comparison_models,
            policy=policy,
            use_real_data=use_real_data,
        )
        if preset["id"] in STRIP_POLICY_IDS:
            headlines[preset["id"]] = float(conventional["ten_year_deficit_impact"])
        if conventional.get("ten_year_deficit_impact") is not None:
            conventional_scores[preset["id"]] = float(conventional["ten_year_deficit_impact"])
        vintages.add(conventional["baseline_vintage"])
        windows.add(conventional["budget_window"])
        _write(
            out / "presets" / f"{preset['id']}.json",
            {
                "id": preset["id"],
                "conventional": conventional,
                "dynamic": dynamic,
                "derivation": derivation,
            },
        )
        _write(out / "views" / f"{preset['id']}.json", views)

    catalog = build_catalog_payload(conventional_scores)
    _write(out / "build-catalog.json", catalog)
    _write(out / "package-joint.json", package_joint_payload())
    scorecard = scorecard_payload()
    _write(out / "validation" / "scorecard.json", scorecard)
    evidence = evidence_payload()
    _write(out / "validation" / "evidence.json", evidence)
    _write(out / "methods-modules.json", methods_modules_payload(parameters, evidence))
    _write(out / "validation" / "sealed.json", sealed_payload())
    _write(out / "validation" / "cbo2027_blind.json", cbo2027_blind_payload())
    _write(out / "validation" / "cross_check.json", cross_check_payload())
    _write(out / "validation" / "feedback_checks.json", feedback_checks_payload())
    _write(out / "validation" / "household_checks.json", household_checks_payload())
    _write(out / "validation" / "miss_explanations.json", miss_explanations_payload())
    tracker_index = tracker_payload(today=dt.date.fromisoformat(day))
    _write(out / "tracker" / "index.json", tracker_index)
    values = values_payload()
    _write(out / "values.json", values)
    from fiscal_model.result_views import states_view

    states = states_view()
    _write(out / "states.json", states)
    _write(out / "ranges.json", estimator_strips_payload(headlines))
    _write(out / "estimates.json", estimates_payload())
    _write(out / "baseline.json", baseline_payload())
    _write(out / "budget-anatomy.json", budget_anatomy_payload())
    social_security = social_security_payload()
    _write(out / "social-security.json", social_security, compact=True)
    classroom = classroom_payloads()
    _write(out / "classroom" / "index.json", classroom["index"])
    for assignment in classroom["assignments"]:
        _write(out / "classroom" / f"{assignment['id']}.json", assignment)
    _write(out / "classroom" / "rubrics.json", classroom_rubrics_payload())
    _write(
        out / "schema" / f"score-result.v{SCHEMA_VERSION}.json",
        api.ScorePolicyResponse.model_json_schema(),
    )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        # Presets that start later than the app window score their own window,
        # so these are lists; the site shows each result's own fields.
        "baseline_vintages": sorted(vintages),
        "budget_windows": sorted(windows),
        "presets": index["count"],
        "build_catalog_rows": len(catalog),
        "scorecard_entries": scorecard["total_entries"],
        "tracker_bills": tracker_index["listed"],
        "tracker_last_update": tracker_index["last_read"],
        "values_archetypes": len(values["archetypes"]),
        "social_security_options": len(social_security["provisions"]),
        "states": len(states["states"]),
        "classroom_assignments": len(classroom["index"]),
        "parameters": len(parameters["parameters"]),
        "errata": len(errata["entries"]),
        "sign_convention": (
            "Billions of dollars over the budget window; positive increases "
            "the deficit, negative reduces it."
        ),
    }
    _write(out / "manifest.json", manifest)
    from scripts import site_snapshots

    fingerprint = site_snapshots.content_fingerprint(site_snapshots.snapshot_content(out))
    manifest["scores_fingerprint"] = fingerprint
    manifest["scores_date"] = scores_date(fingerprint, previous, day)
    _write(out / "manifest.json", manifest)

    previous_id = (
        f"{previous['scores_date']}-{previous['scores_fingerprint']}"
        if previous and previous.get("scores_date") and previous.get("scores_fingerprint")
        else None
    )
    commit_sha, tree_dirty = source_commit() if commit is None else commit
    site_snapshots.write_snapshot(
        out,
        source_commit=commit_sha,
        source_tree_dirty=tree_dirty,
        previous_id=previous_id,
    )
    after = export_snapshot(out)
    new_items = changes_between(before, after, day) if after else []
    _write(
        out / "changes.json",
        {
            "threshold": CHANGE_THRESHOLD,
            "items": merged_changes(list(previous_changes.get("items", [])), new_items, day),
        },
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    manifest = export(args.out)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
