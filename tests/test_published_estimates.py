"""Tests for the published estimates ledger, schema, checks, and export payload."""

from __future__ import annotations

import ast
import copy
import csv
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from fiscal_model.published_estimates import (
    ESTIMATORS,
    EXPORTED_STATUSES,
    LAW_VINTAGES,
    LEDGER_DIR,
    REASON_CODES,
    REPO_ROOT,
    SCHEMA_PATH,
    SCORING_BASES,
    SIGN_CONVENTION,
    VERIFICATION_STATUSES,
    carried_over_problems,
    estimates_for,
    ledger_problems,
    load_ledger,
    published_estimates_payload,
)

#: Files that hold figures the repository had before the ledger existed. Only
#: these reach the site.
CARRIED_OVER_PRESET_FILES = {
    "corporate-15pct",
    "corporate-28pct",
    "pillar-two-adoption",
    "tariff-reciprocal",
    "tariff-universal-10pct",
    "tcja-full-extension",
}

#: Files whose figures are all new to the repository and wait for the owner to
#: read the source. Nothing in them reaches the site.
PENDING_PRESET_FILES = {
    "amt-repeal-corporate",
    "amt-repeal-individual",
    "cap-employer-health-exclusion",
    "carbon-tax-25",
    "carbon-tax-50",
    "ctc-expansion-2021",
    "ctc-extension",
    "eitc-childless-expansion",
    "estate-exemption-3-5m",
    "estate-repeal",
    "fdii-repeal",
    "gilti-reform",
    "insulin-cap-universal",
    "irs-enforcement-double",
    "irs-enforcement-ira",
    "mortgage-deduction-eliminate",
    "niit-expand",
    "salt-cap-repeal",
    "salt-deduction-eliminate",
    "ss-cap-90pct",
    "ss-cap-eliminate",
    "step-up-basis-eliminate",
    "stock-buyback-tax-4pct",
    "tariff-steel-aluminum-25pct",
    "tcja-extension-no-salt-cap",
}

#: New figures added to a file that already had carried-over ones. They wait for
#: the owner too, and the site leaves them out one by one.
PENDING_RECORDS_IN_CARRIED_OVER_FILES = {
    "corporate-15pct__tax_foundation_2026_07",
    "tcja-full-extension__cbo_2024_05_individual_estate",
    "tcja-full-extension__crfb_2024_08",
    "tcja-full-extension__treasury_2025_01",
}

EXPECTED_PRESET_FILES = CARRIED_OVER_PRESET_FILES | PENDING_PRESET_FILES

CORPORATE_CSV = (
    REPO_ROOT / "fiscal_model" / "data_files" / "validation" / "corporate_rate_scores.csv"
)


def _read_commented_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return list(csv.DictReader(body))


def _valid_record(
    *,
    preset_id: str = "corporate-28pct",
    suffix: str = "sample_2024",
    status: str = "pending_check",
    published_date: str | None = "2024-05",
    deficit_effect_billions: float | None = -1000.0,
    variant_label: str | None = None,
) -> dict[str, Any]:
    """Return a fresh, schema-valid PublishedEstimate dict in memory."""
    rec: dict[str, Any] = {
        "estimate_id": f"{preset_id}__{suffix}",
        "estimator": "cbo",
        "estimator_label": "CBO",
        "publisher_label": None,
        "document_title": "Sample Published Estimate (May 2024)",
        "published_date": published_date,
        "window": {
            "label": "FY2025-2034",
            "start_year": 2025,
            "end_year": 2034,
            "fiscal_years": True,
        },
        "baseline_vintage": "CBO February 2024 baseline",
        "law_vintage": "pre_pl119_21",
        "scoring_basis": "conventional",
        "deficit_effect_billions": deficit_effect_billions,
        "deficit_range_billions": None,
        "signed_convention": "positive_increases_deficit",
        "includes_debt_service": False,
        "policy_step": None,
        "scope": None,
        "scope_notes": None,
        "is_scorecard_target": False,
        "divergence_reasons": [],
        "provenance": {
            "url": "https://example.org/report",
            "archive_url": None,
            "page_or_table": "Table 1",
            "verbatim_figure_text": None,
            "verification_status": status,
            "verified_at": None,
            "verified_by": None,
            "carried_from": None,
            "repository_verified": None,
            "supersedes": None,
        },
    }
    if variant_label is not None:
        rec["variant_label"] = variant_label
    return rec


# ---------------------------------------------------------------------------
# 1. Committed ledger integrity
# ---------------------------------------------------------------------------


def test_committed_ledger_has_no_problems_and_every_new_figure_is_pending() -> None:
    assert ledger_problems() == []
    assert carried_over_problems() == []

    yaml_stems = {path.stem for path in LEDGER_DIR.glob("*.yaml")}
    assert yaml_stems == EXPECTED_PRESET_FILES

    ledger = load_ledger()
    assert set(ledger) == EXPECTED_PRESET_FILES
    for preset_id, records in ledger.items():
        assert records, f"expected records for {preset_id}"
        for record in records:
            provenance = record["provenance"]
            if (
                preset_id in PENDING_PRESET_FILES
                or record["estimate_id"] in PENDING_RECORDS_IN_CARRIED_OVER_FILES
            ):
                assert provenance["verification_status"] == "pending_check"
                assert provenance["carried_from"] is None
                assert provenance["url"]
            else:
                assert provenance["verification_status"] == "carried_over"
                assert provenance["carried_from"] is not None
    assert estimates_for("corporate-28pct") == ledger["corporate-28pct"]
    assert estimates_for("no-such-preset") == []


def test_a_pending_scorecard_target_is_the_target_the_scorecard_uses() -> None:
    """A figure marked as the scorecard's target must be the live target.

    The target ledger holds only rows whose target once moved. A row that arrived
    with its published figure has just its source record, so that is what the
    figure is compared with.
    """
    from fiscal_model.validation.benchmark_sources import source_for
    from fiscal_model.validation.target_revisions import live_target_for

    policy_ids = {
        "amt-repeal-individual": "amt_repeal_current_law",
        "cap-employer-health-exclusion": "employer_health_limit_median",
        "carbon-tax-50": "carbon_tax_50",
        "corporate-15pct": "corporate_15_current_law",
        "ctc-expansion-2021": "ctc_2021_current_law",
        "ctc-extension": "ctc_extension",
        "eitc-childless-expansion": "eitc_childless_2021_indexed",
        "estate-exemption-3-5m": "biden_estate_reform",
        "estate-repeal": "eliminate_estate_tax",
        "fdii-repeal": "export_deduction_repeal",
        "gilti-reform": "foreign_profits_full_rate",
        "insulin-cap-universal": "insulin_private_2022",
        "irs-enforcement-double": "irs_money_restored",
        "irs-enforcement-ira": "ira_enforcement",
        "mortgage-deduction-eliminate": "eliminate_mortgage",
        "niit-expand": "expand_niit",
        "salt-cap-repeal": "salt_cap_repeal_current_law",
        "salt-deduction-eliminate": "salt_deduction_repeal_current_law",
        "ss-cap-90pct": "ss_cap_90_pct",
        "ss-cap-eliminate": "ss_eliminate_cap",
        "step-up-basis-eliminate": "gains_at_death_no_exemption",
        "stock-buyback-tax-4pct": "jct2024_buyback_tax_4pct",
        "tariff-steel-aluminum-25pct": "steel_tariff_25",
        "tcja-extension-no-salt-cap": "tcja_no_salt_cap",
        "tcja-full-extension": "tcja_full_extension",
    }
    assert set(policy_ids) == {
        preset_id
        for preset_id, records in load_ledger().items()
        for record in records
        if record["is_scorecard_target"]
        and record["provenance"]["verification_status"] == "pending_check"
    }
    for preset_id, policy_id in policy_ids.items():
        (target,) = [r for r in load_ledger()[preset_id] if r["is_scorecard_target"]]
        live = live_target_for(policy_id)
        source = source_for(policy_id)
        if live is not None and live.is_range and target["deficit_effect_billions"] is not None:
            # The document prints one end of the range, and the gap is measured from it.
            assert target["deficit_effect_billions"] == live.published_high_10yr_billions
            assert live.window.startswith(f"{target['window']['label']} (anchor)")
            continue
        if live is not None and live.is_range:
            assert target["deficit_range_billions"] == {
                "low": live.published_low_10yr_billions,
                "high": live.published_high_10yr_billions,
            }
            assert target["window"]["label"].startswith("ten years; the page")
            continue
        if live is None:
            figure, window = source.published_10yr_billions, source.window
        else:
            figure, window = live.official_10yr_billions, live.window
        assert target["deficit_effect_billions"] == figure
        assert target["window"]["label"] == window


# ---------------------------------------------------------------------------
# 2. Schema agreement and jsonschema validation
# ---------------------------------------------------------------------------


def test_schema_enums_match_python_constants() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    est_props = defs["PublishedEstimate"]["properties"]
    reason_props = defs["DivergenceReason"]["properties"]
    prov_props = defs["Provenance"]["properties"]

    assert est_props["estimator"]["enum"] == list(ESTIMATORS)
    assert est_props["law_vintage"]["enum"] == list(LAW_VINTAGES)
    assert est_props["scoring_basis"]["enum"] == list(SCORING_BASES)
    assert reason_props["code"]["enum"] == list(REASON_CODES)
    assert prov_props["verification_status"]["enum"] == list(VERIFICATION_STATUSES)


def test_every_ledger_file_validates_against_json_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    paths = sorted(LEDGER_DIR.glob("*.yaml"))
    assert len(paths) == len(EXPECTED_PRESET_FILES)
    for path in paths:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        validator.validate(doc)


# ---------------------------------------------------------------------------
# 3. Every ledger_problems check fires
# ---------------------------------------------------------------------------


def _mutate_unknown_estimator(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["estimator"] = "unknown_house"


def _mutate_unknown_status(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["provenance"]["verification_status"] = "unrecognized"


def _mutate_both_point_and_range(ledger: dict[str, list[dict[str, Any]]]) -> None:
    rec = ledger["corporate-28pct"][0]
    rec["deficit_effect_billions"] = -100.0
    rec["deficit_range_billions"] = {"low": -120.0, "high": -80.0}


def _mutate_neither_point_nor_range(ledger: dict[str, list[dict[str, Any]]]) -> None:
    rec = ledger["corporate-28pct"][0]
    rec["deficit_effect_billions"] = None
    rec["deficit_range_billions"] = None


def _mutate_low_greater_than_high(ledger: dict[str, list[dict[str, Any]]]) -> None:
    rec = ledger["corporate-28pct"][0]
    rec["deficit_effect_billions"] = None
    rec["deficit_range_billions"] = {"low": 50.0, "high": -10.0}


def _mutate_label_with_slash(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["estimator_label"] = "CBO/JCT"


def _mutate_label_with_and(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["estimator_label"] = "CBO and JCT"


def _mutate_bad_estimate_id_prefix(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["estimate_id"] = "corporate-15pct__sample_2024"


def _mutate_duplicate_estimate_id(ledger: dict[str, list[dict[str, Any]]]) -> None:
    dup = copy.deepcopy(ledger["corporate-28pct"][0])
    ledger["corporate-28pct"].append(dup)


def _mutate_verified_primary_missing_url(ledger: dict[str, list[dict[str, Any]]]) -> None:
    prov = ledger["corporate-28pct"][0]["provenance"]
    prov["verification_status"] = "verified_primary"
    prov["url"] = None
    prov["page_or_table"] = "Table 1"
    prov["verbatim_figure_text"] = "Reduces the deficit by $1,000 billion."
    prov["verified_at"] = "2026-12-07"
    prov["verified_by"] = "owner"


def _mutate_carried_over_missing_carried_from(
    ledger: dict[str, list[dict[str, Any]]],
) -> None:
    prov = ledger["corporate-28pct"][0]["provenance"]
    prov["verification_status"] = "carried_over"
    prov["carried_from"] = None


def _mutate_verbatim_missing_figure(ledger: dict[str, list[dict[str, Any]]]) -> None:
    rec = ledger["corporate-28pct"][0]
    rec["deficit_effect_billions"] = -1349.941
    rec["provenance"]["verbatim_figure_text"] = "Raises $500 billion over ten years."


def _mutate_unknown_reason_code(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["divergence_reasons"] = [
        {"code": "not_a_reason", "summary": "Unknown reason.", "detail": None}
    ]


def _mutate_unknown_key(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["unexpected_field"] = 123


def _mutate_window_start_after_end(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["window"]["start_year"] = 2035
    ledger["corporate-28pct"][0]["window"]["end_year"] = 2025


def _mutate_window_with_one_year(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["window"]["end_year"] = None


def _mutate_supersedes_unknown(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["provenance"]["supersedes"] = (
        "corporate-28pct__does_not_exist"
    )


def _mutate_unknown_preset_id(ledger: dict[str, list[dict[str, Any]]]) -> None:
    rec = _valid_record(preset_id="not-a-real-preset", suffix="sample_2024")
    ledger["not-a-real-preset"] = [rec]


def _mutate_variant_label_too_long(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["variant_label"] = "x" * 61


def _mutate_variant_label_empty(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["variant_label"] = "   "


def _mutate_variant_label_missing_on_sibling(ledger: dict[str, list[dict[str, Any]]]) -> None:
    sibling = _valid_record(preset_id="corporate-28pct", suffix="sample_2024_b")
    ledger["corporate-28pct"].append(sibling)


def _mutate_variant_label_duplicate_on_sibling(ledger: dict[str, list[dict[str, Any]]]) -> None:
    ledger["corporate-28pct"][0]["variant_label"] = "Same scenario"
    sibling = _valid_record(
        preset_id="corporate-28pct",
        suffix="sample_2024_b",
        variant_label="Same scenario",
    )
    ledger["corporate-28pct"].append(sibling)


@pytest.mark.parametrize(
    ("mutator", "expected_fragment"),
    [
        (_mutate_unknown_estimator, "unknown estimator"),
        (_mutate_unknown_status, "unknown verification_status"),
        (_mutate_both_point_and_range, "exactly one"),
        (_mutate_neither_point_nor_range, "exactly one"),
        (_mutate_low_greater_than_high, "exceeds high"),
        (_mutate_label_with_slash, "must not contain"),
        (_mutate_label_with_and, "must not contain"),
        (_mutate_bad_estimate_id_prefix, "must start with"),
        (_mutate_duplicate_estimate_id, "duplicate estimate_id"),
        (_mutate_verified_primary_missing_url, "requires non-empty url"),
        (_mutate_carried_over_missing_carried_from, "requires non-null provenance.carried_from"),
        (_mutate_verbatim_missing_figure, "does not contain the digits"),
        (_mutate_unknown_reason_code, "unknown code"),
        (_mutate_unknown_key, "unknown keys"),
        (_mutate_window_start_after_end, "exceeds end_year"),
        (_mutate_window_with_one_year, "must both be integers, or both null"),
        (_mutate_supersedes_unknown, "unknown estimate_id"),
        (_mutate_unknown_preset_id, "unknown preset_id"),
        (_mutate_variant_label_too_long, "variant_label must be null or a 1 to 60"),
        (_mutate_variant_label_empty, "variant_label must be null or a 1 to 60"),
        (_mutate_variant_label_missing_on_sibling, "distinct non-empty variant_label"),
        (_mutate_variant_label_duplicate_on_sibling, "duplicate variant_label"),
    ],
)
def test_ledger_problems_catches_each_violation(
    mutator: Callable[[dict[str, list[dict[str, Any]]]], None],
    expected_fragment: str,
) -> None:
    base = {"corporate-28pct": [_valid_record()]}
    assert ledger_problems(base) == []

    mutated = copy.deepcopy(base)
    mutator(mutated)
    problems = ledger_problems(mutated)
    assert problems, f"expected a problem containing {expected_fragment!r}"
    assert any(expected_fragment in msg for msg in problems), problems


def test_a_window_may_leave_out_the_years_its_document_does_not_name() -> None:
    """The label then says so. The schema and the ledger check agree on the rule."""
    jsonschema = pytest.importorskip("jsonschema")
    validator = jsonschema.Draft202012Validator(
        json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    )

    def verdicts(start_year: int | None, end_year: int | None) -> tuple[bool, bool]:
        record = _valid_record()
        record["window"].update(start_year=start_year, end_year=end_year)
        document = {"preset_id": "corporate-28pct", "estimates": [record]}
        return validator.is_valid(document), ledger_problems({"corporate-28pct": [record]}) == []

    assert verdicts(2025, 2034) == (True, True)
    assert verdicts(None, None) == (True, True)
    assert verdicts(2025, None) == (False, False)
    assert verdicts(None, 2034) == (False, False)
    (steel,) = load_ledger()["tariff-steel-aluminum-25pct"]
    assert (steel["window"]["start_year"], steel["window"]["end_year"]) == (None, None)
    assert "does not say which" in steel["window"]["label"]


def test_verified_primary_accepts_verbatim_figure_with_commas_or_rounding() -> None:
    rec = _valid_record(status="verified_primary", deficit_effect_billions=-1349.941)
    prov = rec["provenance"]
    prov["verbatim_figure_text"] = "Increases revenue by $1,349.9 billion over FY2025-2034."
    prov["verified_at"] = "2026-12-07"
    prov["verified_by"] = "owner"
    assert ledger_problems({"corporate-28pct": [rec]}) == []


# ---------------------------------------------------------------------------
# 4. carried_over_problems checks
# ---------------------------------------------------------------------------


def test_carried_over_problems_flags_value_drift_and_missing_row() -> None:
    ledger = load_ledger()

    drifted = copy.deepcopy(ledger)
    drifted["corporate-28pct"][0]["deficit_effect_billions"] += 0.1
    drift_problems = carried_over_problems(drifted)
    assert len(drift_problems) == 1
    assert "differs from" in drift_problems[0]

    missing_match = copy.deepcopy(ledger)
    missing_match["corporate-28pct"][0]["provenance"]["carried_from"]["match"]["date"] = (
        "1999-01"
    )
    missing_problems = carried_over_problems(missing_match)
    assert len(missing_problems) == 1
    assert "found no row" in missing_problems[0]


def _tabulated_record(ledger: dict) -> dict:
    (record,) = [
        r
        for r in ledger["tariff-reciprocal"]
        if r["provenance"]["carried_from"]["match"]["bound"] == "tabulated"
    ]
    return record


def test_a_tabulated_figure_is_checked_against_the_quoted_table_row() -> None:
    """A figure between a range's bounds must be quoted in the repository's own row."""
    ledger = load_ledger()
    assert _tabulated_record(ledger)["estimator"] == "tax_foundation"

    wrong_words = copy.deepcopy(ledger)
    _tabulated_record(wrong_words)["provenance"]["carried_from"]["match"][
        "source_row_text"
    ] = "$1.5 trillion (Somebody Else)"
    problems = carried_over_problems(wrong_words)
    assert len(problems) == 1
    assert "is not in the source_row" in problems[0]

    wrong_size = copy.deepcopy(ledger)
    _tabulated_record(wrong_size)["deficit_effect_billions"] = -1600.0
    problems = carried_over_problems(wrong_size)
    assert len(problems) == 1
    assert "differs in size" in problems[0]

    wrong_sign = copy.deepcopy(ledger)
    _tabulated_record(wrong_sign)["deficit_effect_billions"] = 1500.0
    problems = carried_over_problems(wrong_sign)
    assert len(problems) == 1
    assert "outside the published range" in problems[0]


def test_a_spread_across_organizations_is_one_record_per_organization() -> None:
    """A range record belongs to one estimator. Three organizations are three records."""
    for records in load_ledger().values():
        for record in records:
            if record["deficit_range_billions"] is None:
                continue
            carried = record["provenance"]["carried_from"]
            if carried is None:  # Not from the repository's files: its own range.
                assert record["publisher_label"] is None, record["estimate_id"]
                continue
            assert carried["match"].get("bound") == "range", record["estimate_id"]
    tariff = {r["estimator"]: r for r in load_ledger()["tariff-reciprocal"]}
    assert set(tariff) == {"crfb", "tax_foundation", "yale_budget_lab"}
    assert tariff["crfb"]["publisher_label"] is None
    for other in ("tax_foundation", "yale_budget_lab"):
        assert tariff[other]["publisher_label"] == tariff["crfb"]["estimator_label"]
        assert "as tabulated" in tariff[other]["scope_notes"].lower()


# ---------------------------------------------------------------------------
# 5. Export payload rules
# ---------------------------------------------------------------------------


def _manifest_sign_convention_from_export_static() -> str:
    source = (REPO_ROOT / "scripts" / "export_static.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "manifest" in targets and isinstance(node.value, ast.Dict):
                for key, val in zip(node.value.keys, node.value.values):
                    if (
                        isinstance(key, ast.Constant)
                        and key.value == "sign_convention"
                        and isinstance(val, ast.Constant)
                        and isinstance(val.value, str)
                    ):
                        return val.value
    raise AssertionError("could not locate manifest['sign_convention'] in export_static.py")


def test_payload_filters_statuses_sorts_and_matches_manifest_convention() -> None:
    committed = load_ledger()
    treasury_rec = next(
        rec
        for rec in committed["corporate-28pct"]
        if rec["estimator"] == "treasury_ota"
        and rec["window"]["label"] == "FY2025-2034"
    )

    in_memory = {
        "corporate-28pct": [
            copy.deepcopy(treasury_rec),
            _valid_record(
                preset_id="corporate-28pct",
                suffix="b_undated",
                status="verified_primary",
                published_date=None,
                deficit_effect_billions=-1000.0,
                variant_label="Variant B",
            ),
            _valid_record(
                preset_id="corporate-28pct",
                suffix="a_undated",
                status="verified_secondary",
                published_date=None,
                deficit_effect_billions=-1000.0,
                variant_label="Variant A",
            ),
            _valid_record(
                preset_id="corporate-28pct",
                suffix="pending_row",
                status="pending_check",
                published_date="2026-01",
            ),
            _valid_record(
                preset_id="corporate-28pct",
                suffix="withdrawn_row",
                status="withdrawn",
                published_date="2026-02",
            ),
        ],
        "corporate-15pct": [
            _valid_record(
                preset_id="corporate-15pct",
                suffix="pending_only",
                status="pending_check",
                published_date="2025-01",
            )
        ],
    }
    for rec in in_memory["corporate-28pct"]:
        if rec["provenance"]["verification_status"] in (
            "verified_primary",
            "verified_secondary",
        ):
            rec["provenance"]["verbatim_figure_text"] = "Reduces deficit by $1,000B."
            rec["provenance"]["verified_at"] = "2026-12-07"
            rec["provenance"]["verified_by"] = "owner"

    payload = published_estimates_payload(in_memory)
    assert payload["schema_version"] == 1
    assert payload["exported_statuses"] == list(EXPORTED_STATUSES)
    assert payload["sign_convention"] == SIGN_CONVENTION
    assert payload["sign_convention"] == _manifest_sign_convention_from_export_static()

    # Preset with only pending_check records is omitted.
    assert "corporate-15pct" not in payload["presets"]

    ids = [rec["estimate_id"] for rec in payload["presets"]["corporate-28pct"]["estimates"]]
    assert "corporate-28pct__pending_row" not in ids
    assert "corporate-28pct__withdrawn_row" not in ids
    # Dated record first, then nulls sorted by estimate_id ascending.
    assert ids == [
        treasury_rec["estimate_id"],
        "corporate-28pct__a_undated",
        "corporate-28pct__b_undated",
    ]


def test_committed_payload_contains_unrounded_treasury_fy2025_2034_and_sorts() -> None:
    payload = published_estimates_payload()
    assert set(payload["presets"]) == CARRIED_OVER_PRESET_FILES
    exported = {
        record["estimate_id"]
        for preset in payload["presets"].values()
        for record in preset["estimates"]
    }
    assert exported.isdisjoint(PENDING_RECORDS_IN_CARRIED_OVER_FILES)

    csv_rows = _read_commented_csv(CORPORATE_CSV)
    treasury_csv = next(
        row
        for row in csv_rows
        if row["source"] == "Treasury"
        and row["date"] == "2024-03"
        and row["window"] == "FY2025-2034"
    )
    corp_28 = payload["presets"]["corporate-28pct"]["estimates"]
    treasury_led = next(
        rec
        for rec in corp_28
        if rec["estimator"] == "treasury_ota"
        and rec["window"]["label"] == "FY2025-2034"
    )
    assert treasury_led["deficit_effect_billions"] == float(
        treasury_csv["ten_year_billions"]
    )
    # The page is compared with Tax Foundation's July 2026 figure since 2026-12-23.
    assert treasury_led["is_scorecard_target"] is False
    (target,) = [rec for rec in corp_28 if rec["is_scorecard_target"]]
    assert target["estimate_id"] == "corporate-28pct__tax_foundation_2026_07_fy2027_2036"

    # Verify descending published_date sort across corporate-28pct.
    dates = [rec["published_date"] for rec in corp_28]
    assert dates == sorted(dates, reverse=True)


def test_committed_payload_carries_pillar_two_variant_labels() -> None:
    payload = published_estimates_payload()
    by_id = {
        rec["estimate_id"]: rec
        for rec in payload["presets"]["pillar-two-adoption"]["estimates"]
    }
    assert by_id["pillar-two-adoption__jct_2023_06_scenario_4"]["variant_label"] == (
        "Scenario 4: rest of the world does not enact"
    )
    assert by_id["pillar-two-adoption__jct_2023_06_scenario_2"]["variant_label"] == (
        "Scenario 2: rest of the world enacts"
    )


def test_payload_raises_on_invalid_ledger() -> None:
    broken = {"corporate-28pct": [_valid_record()]}
    broken["corporate-28pct"][0]["estimator"] = "invalid"
    with pytest.raises(ValueError, match="unknown estimator"):
        published_estimates_payload(broken)


# ---------------------------------------------------------------------------
# 6. No per-point conversion in the corporate-28pct ledger
# ---------------------------------------------------------------------------


def test_corporate_28pct_records_use_ten_year_billions_never_per_point_times_seven() -> None:
    csv_rows = _read_commented_csv(CORPORATE_CSV)
    ten_year_21_to_28 = [
        float(row["ten_year_billions"])
        for row in csv_rows
        if float(row["rate_from_pct"]) == 21.0 and float(row["rate_to_pct"]) == 28.0
    ]
    all_per_point_times_seven = [
        float(row["per_point_billions"]) * 7.0 for row in csv_rows
    ]

    records = estimates_for("corporate-28pct")
    assert len(records) == len(ten_year_21_to_28)
    for rec in records:
        figure = rec["deficit_effect_billions"]
        assert figure is not None
        assert any(abs(figure - val) < 1e-9 for val in ten_year_21_to_28), (
            rec["estimate_id"],
            figure,
        )
        assert all(
            abs(figure - scaled) > 1e-6 for scaled in all_per_point_times_seven
        ), (rec["estimate_id"], figure)


# ---------------------------------------------------------------------------
# 7. Module purity and check script
# ---------------------------------------------------------------------------


def test_module_imports_no_engine_streamlit_or_network_at_top_level() -> None:
    source = (REPO_ROOT / "fiscal_model" / "published_estimates.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    top_imports: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            top_imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            top_imports.append(node.module or "")
    assert top_imports
    forbidden = ("streamlit", "fiscal_model", "requests", "urllib")
    for name in top_imports:
        assert not any(name.startswith(bad) for bad in forbidden), name


def test_check_script_exits_zero_on_committed_ledger(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts.check_published_estimates import main

    assert main([]) == 0
    captured = capsys.readouterr()
    assert "ERROR:" not in captured.out
    counts = Counter(
        record["provenance"]["verification_status"]
        for records in load_ledger().values()
        for record in records
    )
    assert f"{sum(counts.values())} total" in captured.out
    assert f"carried_over={counts['carried_over']}" in captured.out
    assert f"pending_check={counts['pending_check']}" in captured.out
