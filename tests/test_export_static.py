"""The static export the new site reads equals the API's answers (tools plan FPC-6).

The export calls the API's endpoint functions directly; these tests ask the API
over HTTP, the way the site's live routes will, and compare every preset in both
modes. The committed ``site_data/`` is refreshed nightly, so its *values* may lag
a model change by a day; its *shape* (the preset ids, the schema) may not.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import api as api_module
from fiscal_model import api_security
from scripts import export_static, site_snapshots

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"


@pytest.fixture(scope="module")
def exported(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("site_data")
    export_static.export(out)
    return out


@pytest.fixture(scope="module")
def client():
    # ~110 requests in a few seconds: lift the per-caller limit for this module only.
    api_security.configure(per_minute=100_000, burst=100_000)
    yield TestClient(api_module.app)
    api_security.configure()


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_every_preset_equals_the_api_in_both_modes(exported: Path, client: TestClient):
    presets = client.get("/presets").json()["presets"]
    index = _read(exported / "presets" / "index.json")["presets"]
    assert [{k: v for k, v in p.items() if k != "status"} for p in index] == presets
    for preset in presets:
        data = _read(exported / "presets" / f"{preset['id']}.json")
        for mode, dynamic in (("conventional", False), ("dynamic", True)):
            response = client.post(
                "/score/preset", json={"preset_name": preset["id"], "dynamic": dynamic}
            )
            assert response.status_code == 200, (preset["id"], response.text)
            assert data[mode] == response.json(), (preset["id"], mode)


def test_the_scorecard_and_schema_equal_the_api(exported: Path, client: TestClient):
    assert _read(exported / "validation" / "scorecard.json") == client.get(
        "/validation/scorecard"
    ).json()
    schema = _read(exported / "schema" / "score-result.v1.json")
    assert schema == api_module.ScorePolicyResponse.model_json_schema()


def test_the_manifest_counts_what_was_written(exported: Path):
    manifest = _read(exported / "manifest.json")
    assert manifest["schema_version"] == export_static.SCHEMA_VERSION
    assert manifest["presets"] == len(list((exported / "presets").glob("*.json"))) - 1
    assert manifest["build_catalog_rows"] == len(_read(exported / "build-catalog.json"))
    assert manifest["baseline_vintages"] and manifest["budget_windows"]


def test_the_export_is_deterministic(exported: Path, tmp_path: Path):
    """No timestamps: a night with no model change has nothing to commit."""
    export_static.export(tmp_path)
    first = {p.relative_to(exported): p.read_bytes() for p in exported.rglob("*.json")}
    second = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*.json")}
    assert first == second


#: The proposals nobody has scored: ``CBO_SCORE_MAP`` keeps a reference figure
#: for each that no document prints.
NO_PUBLISHED_SCORE = {
    "aca-ptc-repeal",
    "charitable-deduction-cap",
    "ctc-extension",
    "drug-negotiation-expand",
    "drug-reference-pricing",
    "irs-enforcement-double",
    "pillar-two-adoption",
    "tariff-steel-aluminum-25pct",
}


def test_only_published_scores_are_flagged_published(exported: Path):
    """The site prints a ``cbo_score`` as "published" only when the flag is set."""
    index = _read(exported / "presets" / "index.json")["presets"]
    unpublished = {p["id"] for p in index if p["cbo_score"] is not None and not p["cbo_published"]}
    assert unpublished == NO_PUBLISHED_SCORE
    assert all(not p["cbo_published"] for p in index if p["cbo_score"] is None)


def test_a_build_row_links_the_page_that_prints_its_figure(exported: Path):
    """Each CBO spending option opens its own page, and the calculator's own figure links nothing."""
    from fiscal_model.app_data import CBO_SCORE_MAP
    from fiscal_model.preset_ids import label_for_preset_id
    from fiscal_model.spending_options import SPENDING_OPTIONS

    rows = {row["build_id"]: row for row in _read(exported / "build-catalog.json")}
    for option in SPENDING_OPTIONS:
        assert rows[option.build_id]["source_url"].startswith("https://www.cbo.gov/"), option.build_id
    for build_id, row in rows.items():
        entry = CBO_SCORE_MAP[label_for_preset_id(build_id)]
        assert row["source_url"] == ((entry.get("source_url") or "") if row["cbo_published"] else ""), build_id


def test_build_lists_an_unscored_policy_at_the_calculators_own_figure(exported: Path):
    """A list price is a published estimate, or this calculator's score and labeled so."""
    rows = {row["build_id"]: row for row in _read(exported / "build-catalog.json")}
    assert {build_id for build_id, row in rows.items() if not row["cbo_published"]} == NO_PUBLISHED_SCORE
    for build_id in NO_PUBLISHED_SCORE:
        own = _read(exported / "presets" / f"{build_id}.json")["conventional"]["ten_year_deficit_impact"]
        row = rows[build_id]
        assert row["score"] == round(own, 1), build_id
        assert row["source"] == export_static.OWN_LIST_PRICE_SOURCE
        assert row["source_date"] == row["source_url"] == ""
    published = [row for row in rows.values() if row["cbo_published"]]
    assert all("calculator" not in row["source"].lower() for row in published)


def test_law_status_reaches_the_site(exported: Path):
    """Presets scored against pre-2025 law say so, in the index and in Build."""
    index = {p["id"]: p for p in _read(exported / "presets" / "index.json")["presets"]}
    pre_2025 = {pid for pid, p in index.items() if p["status"] and p["status"]["pre_2025_law"]}
    assert {
        "tcja-full-extension",
        "tcja-rates-only",
        "tcja-extension-no-salt-cap",
        "estate-extend-tcja",
        "amt-extend-tcja-relief",
        "ctc-extension",
        "ev-credit-repeal",
        "ira-clean-energy-repeal",
        "ira-clean-energy-extend",
        "irs-enforcement-ira",
        "international-package",
        "pillar-two-adoption",
    } == pre_2025
    assert index["tcja-full-extension"]["status"]["status"] == "superseded"
    # The tariffs name what they are measured against, with the date they were checked.
    named = {pid for pid, p in index.items() if p["status"] and p["status"]["scored_against"]}
    assert named - pre_2025 == {pid for pid in index if pid.startswith("tariff-")}
    # The IRS funding starts from a law older than the other archived scores do.
    assert named & pre_2025 == {"irs-enforcement-ira"}
    assert "2022" in index["irs-enforcement-ira"]["status"]["scored_against"]
    assert index["tariff-reciprocal"]["status"]["status"] == "struck_down"
    assert index["tariff-reciprocal"]["status"]["scored_against"] == "the tariffs in place in 2024"
    assert index["tariff-reciprocal"]["status"]["as_of"] > index["tcja-full-extension"]["status"]["as_of"]
    assert "\\$" not in json.dumps([p["status"] for p in index.values()])
    catalog = {row["build_id"]: row for row in _read(exported / "build-catalog.json")}
    assert catalog["tcja-full-extension"]["status"]["pre_2025_law"] is True


def test_starting_packages_hold_only_current_law_published_figures(exported: Path):
    """Build's values packages never add a pre-2025, tariff, unpublished or illustrative list price.

    Nor one whose estimate covers mostly earlier years: Tax Foundation's figure
    for the $50 carbon tax is published, and is for 2020-2029.
    """
    catalog = {row["build_id"]: row for row in _read(exported / "build-catalog.json")}
    assert catalog["carbon-tax-50"]["cbo_published"] is True
    for archetype in _read(exported / "values.json")["archetypes"]:
        for pick in archetype["picks"]:
            row = catalog[pick["policy_id"]]
            assert row["cbo_published"], (archetype["id"], pick["policy_id"])
            assert not row["illustrative"], (archetype["id"], pick["policy_id"])
            status = row["status"] or {}
            assert not status.get("pre_2025_law"), (archetype["id"], pick["policy_id"])
            assert not status.get("scored_against"), (archetype["id"], pick["policy_id"])
            assert status.get("status") != "enacted", (archetype["id"], pick["policy_id"])
            assert pick["policy_id"] != "carbon-tax-50", archetype["id"]


def test_the_committed_export_has_the_current_shape(exported: Path):
    def names(root: Path) -> set[Path]:
        # Snapshots accumulate (one per scores fingerprint), so a fresh export has fewer.
        return {
            p.relative_to(root)
            for p in root.rglob("*.json")
            if p.relative_to(root).parts[0] != "snapshots"
        }

    assert names(COMMITTED) == names(exported), (
        "site_data/ is out of date: run python scripts/export_static.py"
    )
    for path in (Path("schema") / "score-result.v1.json", Path("presets") / "index.json"):
        assert _read(COMMITTED / path) == _read(exported / path), (
            f"site_data/{path} is out of date: run python scripts/export_static.py"
        )


def test_the_tracker_export_matches_the_nightly_database(exported: Path):
    import sqlite3

    index = _read(exported / "tracker" / "index.json")
    scored = _read(exported / "tracker" / "scored.json")
    conn = sqlite3.connect(f"file:{export_static.BILLS_DB}?mode=ro", uri=True)
    try:
        bills = conn.execute("SELECT COUNT(*) FROM bills").fetchone()[0]
        with_cbo = conn.execute(
            "SELECT COUNT(DISTINCT bill_id) FROM cbo_estimates WHERE bill_id IN "
            "(SELECT bill_id FROM bills)"
        ).fetchone()[0]
        last = conn.execute(
            "SELECT value FROM pipeline_state WHERE key = 'last_update'"
        ).fetchone()
    finally:
        conn.close()
    assert index["bills"] == len(index["rows"]) == bills
    assert index["with_cbo_estimate"] == with_cbo
    assert index["last_update"] == (last[0] if last else None)
    assert "with_auto_score" not in index
    assert not any(k.startswith("auto") for k in index)
    assert all(not any(k.startswith("auto") for k in r) for r in index["rows"])
    has_estimate = {
        r["id"]
        for r in index["rows"]
        if r["cbo_ten_year_billions"] is not None
    }
    assert set(scored) == has_estimate
    assert all("auto" not in entry for entry in scored.values())


def test_tracker_payloads_ignores_auto_scores_table(tmp_path: Path):
    import sqlite3

    db_path = tmp_path / "bills.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE bills (
                bill_id TEXT PRIMARY KEY,
                congress INTEGER,
                chamber TEXT,
                number TEXT,
                bill_type TEXT,
                title TEXT,
                sponsor TEXT,
                introduced_date TEXT,
                latest_action TEXT,
                latest_action_date TEXT,
                status TEXT,
                crs_subjects TEXT,
                summary TEXT,
                url TEXT,
                has_cbo_score INTEGER DEFAULT 0,
                last_fetched TEXT
            );
            CREATE TABLE cbo_estimates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_id TEXT,
                estimate_date TEXT,
                ten_year_cost_billions REAL,
                annual_costs TEXT,
                budget_function TEXT,
                dynamic_estimate REAL,
                pdf_url TEXT,
                cbo_url TEXT
            );
            CREATE TABLE auto_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_id TEXT,
                scored_at TEXT,
                ten_year_cost_billions REAL,
                annual_effects TEXT,
                static_cost REAL,
                behavioral_offset REAL,
                confidence TEXT,
                policies_json TEXT
            );
            CREATE TABLE pipeline_state (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )
        conn.executemany(
            """
            INSERT INTO bills (
                bill_id, congress, chamber, number, bill_type, title, sponsor,
                introduced_date, latest_action, latest_action_date, status,
                crs_subjects, summary, url, has_cbo_score, last_fetched
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "hr-10-119", 119, "house", "10", "hr", "CBO Scored Act", "Rep. A",
                    "2025-03-01", "Reported", "2025-04-01", "committee",
                    '["Taxation"]', "A bill with a CBO estimate.", "", 1, "2026-12-06T06:00:00Z",
                ),
                (
                    "hr-20-119", 119, "house", "20", "hr", "Auto Only Act", "Rep. B",
                    "2025-02-01", "Introduced", "2025-02-01", "introduced",
                    '["Taxation"]', "A bill with only an auto score.", "", 0, "2026-12-06T06:00:00Z",
                ),
                (
                    "s-30-119", 119, "senate", "30", "s", "Unscored Act", "Sen. C",
                    "2025-01-01", "Introduced", "2025-01-01", "introduced",
                    "[]", "A bill with neither score.", "", 0, "2026-12-06T06:00:00Z",
                ),
            ],
        )
        conn.execute(
            """
            INSERT INTO cbo_estimates (
                bill_id, estimate_date, ten_year_cost_billions, annual_costs,
                budget_function, dynamic_estimate, pdf_url, cbo_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "hr-10-119", "2025-05-01", 12.5, "[1.0, 1.5]",
                "Revenue", None, "", "https://www.cbo.gov/publication/99999",
            ),
        )
        conn.execute(
            """
            INSERT INTO auto_scores (
                bill_id, scored_at, ten_year_cost_billions, annual_effects,
                static_cost, behavioral_offset, confidence, policies_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "hr-20-119", "2025-05-02", -50.0, "[-5.0]",
                -55.0, 5.0, "high", '[{"policy_type": "income_tax"}]',
            ),
        )
        conn.execute(
            "INSERT INTO pipeline_state (key, value) VALUES ('last_update', '2026-12-06T06:00:00Z')"
        )
        conn.commit()
    finally:
        conn.close()

    index, scored = export_static.tracker_payloads(db_path)
    assert index["bills"] == 3
    assert len(index["rows"]) == 3
    assert index["with_cbo_estimate"] == 1
    assert "with_auto_score" not in index
    assert not any(k.startswith("auto") for k in index)
    assert all(not any(k.startswith("auto") for k in row) for row in index["rows"])
    assert set(scored) == {"hr-10-119"}
    assert "auto" not in scored["hr-10-119"]
    assert set(scored["hr-10-119"]) == {"summary", "subjects", "cbo"}
    assert scored["hr-10-119"]["cbo"]["ten_year_billions"] == 12.5


def test_the_evidence_export_is_the_generated_report(exported: Path):
    from fiscal_model.validation import current_evidence

    assert _read(exported / "validation" / "evidence.json") == json.loads(
        current_evidence.EVIDENCE_PATH.read_text(encoding="utf-8")
    )


def test_the_miss_explanations_export_matches_approved_entries(exported: Path):
    from fiscal_model.validation.miss_explanations import approved_explanations

    path = exported / "validation" / "miss_explanations.json"
    assert path.is_file()
    assert list(_read(path)["rows"]) == list(approved_explanations()["rows"])


def test_the_values_export_is_the_composer(exported: Path):
    from fiscal_model.composer.archetypes import load_archetypes
    from fiscal_model.composer.composer import compose_values_package
    from fiscal_model.composer.values_schema import off_limits

    written = _read(exported / "values.json")["archetypes"]
    archetypes = load_archetypes()
    assert [a["id"] for a in written] == list(archetypes)
    assert _read(exported / "manifest.json")["values_archetypes"] == len(written)
    catalog = {row["build_id"] for row in _read(exported / "build-catalog.json")}
    for entry in written:
        package = compose_values_package(archetypes[entry["id"]].vector)
        assert [p["policy_id"] for p in entry["picks"]] == [p.policy_id for p in package.picks]
        assert entry["total_billions"] == pytest.approx(package.total_billions)
        assert entry["off_limits"] == off_limits(package.vector) != []
        assert entry["off_the_table"] == package.off_the_table != ""
        assert {p["policy_id"] for p in entry["picks"]} <= catalog


def test_the_social_security_export_is_the_ledger(exported: Path):
    from fiscal_model.social_security import trust_fund as tf

    data = _read(exported / "social-security.json")
    assert _read(exported / "manifest.json")["social_security_options"] == len(tf.load_catalog())
    assert [p["provision_id"] for p in data["provisions"]] == [p.provision_id for p in tf.load_catalog()]
    span = tf.LAST_YEAR + 2 - tf.FIRST_YEAR
    assert all(len(p["change_cost_rate"]) == span for p in data["provisions"])
    law = data["checks"][0]
    assert law["provision_ids"] == []
    assert law["depletion_year"] == tf.TRUSTEES_OASDI_DEPLETION_YEAR
    for check in data["checks"]:
        expected = tf.project(check["provision_ids"])
        assert check["depletion_year"] == expected.depletion_year
        assert check["change_in_actuarial_balance"] == expected.change_in_actuarial_balance


def test_the_views_export_agrees_with_the_scores(exported: Path):
    """Economic effects reproduce the dynamic score; every preset has a views file."""
    presets = _read(exported / "presets" / "index.json")["presets"]
    assert {p.name for p in (exported / "views").glob("*.json")} == {
        f"{p['id']}.json" for p in presets
    }
    shown = 0
    for preset in presets:
        views = _read(exported / "views" / f"{preset['id']}.json")
        dynamic = _read(exported / "presets" / f"{preset['id']}.json")["dynamic"]
        econ = views["economic"]
        if econ["available"]:
            assert econ["dynamic_total_billions"] == pytest.approx(dynamic["dynamic_adjusted_impact"])
            assert econ["gdp_percent_years"] == pytest.approx(dynamic["gdp_effect"])
            assert len(econ["years"]) == len(econ["gdp_level_pct"]) == len(econ["employment_millions"])
        dist = views["distribution"]
        if dist["available"]:
            shown += 1
            for grouping in dist["groupings"].values():
                total = sum(g["share_of_total"] for g in grouping["groups"])
                assert (grouping["groups"] and abs(total - 1.0) < 0.02) or grouping["total_tax_change_billions"] == 0
        else:
            assert dist["groupings"] == {} and dist["reason"]
    assert shown > 0


def test_the_models_view_leads_with_the_headline(exported: Path):
    """CBO-Style in the comparison is the same scorer as the headline; other pilots may differ."""
    paired = 0
    for preset in _read(exported / "presets" / "index.json")["presets"]:
        models = _read(exported / "views" / f"{preset['id']}.json")["models"]
        headline = _read(exported / "presets" / f"{preset['id']}.json")["conventional"]
        cbo = [r for r in models["results"] if r["model"] == "CBO-Style"]
        assert cbo and cbo[0]["ten_year_billions"] == pytest.approx(headline["ten_year_deficit_impact"])
        assert all(s["reason"] for s in models["skipped"])
        paired += len(models["results"]) > 1
    assert paired > 0


def test_the_states_export_is_the_state_module(exported: Path):
    from fiscal_model.models.state.database import SUPPORTED_STATES

    states = _read(exported / "states.json")
    assert [s["code"] for s in states["states"]] == list(SUPPORTED_STATES)
    assert _read(exported / "manifest.json")["states"] == len(SUPPORTED_STATES)
    for s in states["states"]:
        assert s["rate_curve"] and all(
            r["combined_rate"] == pytest.approx(r["federal_rate"] + r["state_rate"]) for r in s["rate_curve"]
        )


def test_the_classroom_export_is_the_assignments_without_answers(exported: Path):
    from classroom.engine import AssignmentLoader

    ids = AssignmentLoader().list_assignments()
    index = _read(exported / "classroom" / "index.json")
    assert [row["id"] for row in index] == ids
    assert _read(exported / "manifest.json")["classroom_assignments"] == len(ids)
    for assignment_id in ids:
        text = (exported / "classroom" / f"{assignment_id}.json").read_text(encoding="utf-8")
        assert "min_acceptable" not in text and "policy_params" not in text


def test_the_scores_date_moves_only_when_the_figures_do(exported: Path):
    manifest = _read(exported / "manifest.json")
    assert len(manifest["scores_fingerprint"]) == 12
    assert len(manifest["scores_date"]) == 10  # YYYY-MM-DD
    assert manifest["scores_fingerprint"] == site_snapshots.content_fingerprint(
        site_snapshots.snapshot_content(exported)
    )
    fp = site_snapshots.content_fingerprint({"presets": {"a": [-100.0, -90.0]}})
    # Float noise below six significant figures is not a change.
    assert site_snapshots.content_fingerprint({"presets": {"a": [-100.00001, -90.0]}}) == fp
    assert site_snapshots.content_fingerprint({"presets": {"a": [-101.0, -90.0]}}) != fp
    previous = {"scores_fingerprint": fp, "scores_date": "2026-11-01"}
    assert export_static.scores_date(fp, previous, "2026-11-05") == "2026-11-01"
    assert export_static.scores_date("other", previous, "2026-11-05") == "2026-11-05"
    assert export_static.scores_date(fp, None, "2026-11-05") == "2026-11-05"


def test_source_commit_reads_github_sha_and_git_dirty_status(monkeypatch: pytest.MonkeyPatch):
    sha = "b" * 40
    monkeypatch.setenv("GITHUB_SHA", sha)
    monkeypatch.setattr(export_static, "_git", lambda *args: " M scripts/export_static.py\n")
    assert export_static.source_commit() == (sha, True)

    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.setattr(
        export_static,
        "_git",
        lambda *args: f"{'c' * 40}\n" if args == ("rev-parse", "HEAD") else "",
    )
    assert export_static.source_commit() == ("c" * 40, False)

    monkeypatch.setenv("GITHUB_SHA", "not-a-sha")
    monkeypatch.setattr(export_static, "_git", lambda *args: None)
    assert export_static.source_commit() == (None, False)


def _snapshot(presets: dict, cbo: dict | None = None, vintages: tuple = ("February 2026",)) -> dict:
    return {
        "presets": {
            k: {"name": k.upper(), "conventional": v[0], "dynamic": v[1]} for k, v in presets.items()
        },
        "cbo": cbo or {},
        "vintages": list(vintages),
    }


def test_one_moved_preset_and_one_new_cbo_estimate_are_exactly_two_changes():
    before = _snapshot(
        {"a": (-100.0, -90.0), "b": (500.0, 520.0)},
        {"hr-1-119": {"title": "Old", "ten_year": 3.0, "url": ""}},
    )
    after = _snapshot(
        {"a": (-102.0, -90.0), "b": (500.0, 520.0)},
        {
            "hr-1-119": {"title": "Old", "ten_year": 3.0, "url": ""},
            "s-2-119": {"title": "New bill", "ten_year": -40.0, "url": "https://congress.gov/x"},
        },
    )
    items = export_static.changes_between(before, after, "2026-11-06")
    assert len(items) == 2
    moved, estimate = items
    assert (moved["category"], moved["kind"], moved["id"]) == ("score", "preset", "a")
    assert (moved["old"], moved["new"]) == (-100.0, -102.0)
    assert moved["href"] == "/explore/a"
    assert (estimate["category"], estimate["kind"], estimate["id"]) == ("data", "cbo_estimate", "s-2-119")
    assert estimate["href"] == "https://congress.gov/x"


def test_float_jitter_and_sub_threshold_moves_are_not_changes():
    before = _snapshot({"a": (-1234.5678901, -1100.0), "b": (0.0, 0.0), "c": (1000.0, None)})
    after = _snapshot({"a": (-1234.5678904, -1100.0000001), "b": (0.04, 0.0), "c": (1004.9, None)})
    assert export_static.changes_between(before, after, "2026-11-06") == []
    # No earlier export: nothing to compare, so nothing is listed.
    assert export_static.changes_between(None, after, "2026-11-06") == []


def test_a_baseline_change_is_a_data_refresh_and_old_items_age_out():
    before = _snapshot({}, vintages=("January 2025",))
    after = _snapshot({})
    (item,) = export_static.changes_between(before, after, "2026-11-06")
    assert (item["category"], item["kind"]) == ("data", "baseline")
    old = {"date": "2025-01-01", "id": "x"}
    kept = {"date": "2026-10-01", "id": "y"}
    merged = export_static.merged_changes([kept, old], [item], "2026-11-06")
    assert [m["id"] for m in merged] == ["baseline", "y"]


def test_the_export_writes_a_changes_file(exported: Path):
    data = _read(exported / "changes.json")
    assert data["threshold"] == export_static.CHANGE_THRESHOLD
    assert isinstance(data["items"], list)


def test_the_export_writes_a_snapshot_of_its_own_figures(exported: Path):
    manifest = _read(exported / "manifest.json")
    snapshot_id = f"{manifest['scores_date']}-{manifest['scores_fingerprint']}"
    snapshot = _read(exported / "snapshots" / f"{snapshot_id}.json")
    assert snapshot["id"] == snapshot_id
    assert snapshot["schema"] == site_snapshots.SNAPSHOT_SCHEMA
    assert site_snapshots.fingerprint_of(snapshot) == manifest["scores_fingerprint"]
    assert len(snapshot["presets"]) == manifest["presets"]
    for row in snapshot["presets"]:
        data = _read(exported / "presets" / f"{row['id']}.json")
        assert row["conventional"]["ten_year_deficit_impact"] == pytest.approx(
            data["conventional"]["ten_year_deficit_impact"], abs=1e-4
        )


def test_the_export_keeps_existing_snapshots(tmp_path: Path):
    """A re-export keeps earlier snapshots, records the commit, and is idempotent across days."""
    old = tmp_path / "snapshots" / "2026-01-01-0123456789ab.json"
    old.parent.mkdir(parents=True)
    text = json.dumps(
        {
            "id": "2026-01-01-0123456789ab",
            "scores_date": "2026-01-01",
            "scores_fingerprint": "0123456789ab",
            "presets": [],
            "build_catalog": [],
        }
    )
    old.write_text(text, encoding="utf-8")
    commit_sha = "a" * 40
    first = export_static.export(tmp_path, today="2026-01-02", commit=(commit_sha, False))
    assert old.read_text(encoding="utf-8") == text
    assert len(list((tmp_path / "snapshots").glob("*.json"))) == 2
    snap_path = tmp_path / "snapshots" / f"{first['scores_date']}-{first['scores_fingerprint']}.json"
    snap_payload = _read(snap_path)
    assert snap_payload["source_commit"] == commit_sha
    assert "source_tree_dirty" not in snap_payload
    first_bytes = snap_path.read_bytes()

    second = export_static.export(tmp_path, today="2026-01-03", commit=(commit_sha, False))
    assert second["scores_date"] == first["scores_date"]
    assert second["scores_fingerprint"] == first["scores_fingerprint"]
    assert len(list((tmp_path / "snapshots").glob("*.json"))) == 2
    assert snap_path.read_bytes() == first_bytes
    assert old.read_text(encoding="utf-8") == text


def test_estimates_export_carries_calibration_for_corporate_presets(exported: Path):
    data = _read(exported / "estimates.json")
    for preset_id in ("corporate-28pct", "corporate-15pct"):
        calibration = data["presets"][preset_id].get("calibration")
        assert calibration is not None, preset_id
        assert calibration["estimators"] == ["pwbm", "tax_foundation"]
        assert isinstance(calibration["note"], str) and calibration["note"].strip()
    # The tag belongs to the two scores the channel was calibrated to, not to
    # every figure those two organizations ever published.
    assert data["presets"]["corporate-28pct"]["calibration"]["estimate_ids"] == [
        "corporate-28pct__pwbm_2024_05_fy2025_2034",
        "corporate-28pct__tax_foundation_2024_06_fy2025_2034",
    ]
    assert data["presets"]["corporate-15pct"]["calibration"]["estimate_ids"] == []
    assert "calibration" not in data["presets"]["tcja-full-extension"]
