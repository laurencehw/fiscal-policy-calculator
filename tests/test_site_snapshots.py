"""Frozen research snapshots (scripts/site_snapshots.py): append-only, hash-chained."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from itertools import pairwise
from pathlib import Path

import pytest

from scripts import site_snapshots

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "site_data"


def _export_copy(tmp_path: Path) -> Path:
    """The committed export without its tracker or snapshots, as a source to snapshot."""
    out = tmp_path / "site_data"
    shutil.copytree(COMMITTED, out, ignore=shutil.ignore_patterns("tracker", "snapshots"))
    return out


def test_the_committed_snapshots_verify():
    assert site_snapshots.verify(COMMITTED) == []
    entries = site_snapshots.index_entries(COMMITTED / "snapshots")
    manifest = json.loads((COMMITTED / "manifest.json").read_text(encoding="utf-8"))
    assert entries[-1]["id"] == f"{manifest['scores_date']}-{manifest['scores_fingerprint']}"
    # Every snapshot after the first names its predecessor and that file's sha256.
    for before, after in pairwise(entries):
        assert after["previous_snapshot_id"] == before["id"]
        assert after["previous_sha256"] == before["sha256"]


def test_a_snapshot_is_written_once_and_never_rewritten(tmp_path: Path):
    site = _export_copy(tmp_path)
    entry = site_snapshots.write_snapshot(site, previous_id="2026-01-01-0123456789ab")
    assert entry is not None
    path = site / "snapshots" / entry["file"]
    first = path.read_bytes()
    assert first.endswith(b"\n") and b"\r\n" not in first
    # The same export again: nothing to do.
    assert site_snapshots.write_snapshot(site) is None
    assert path.read_bytes() == first
    # A file under that name holding other figures is refused, not overwritten.
    payload = json.loads(first)
    payload["scores_fingerprint"] = "ffffffffffff"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(site_snapshots.SnapshotConflict):
        site_snapshots.write_snapshot(site)


def test_a_snapshot_holds_the_exported_figures(tmp_path: Path):
    site = _export_copy(tmp_path)
    snapshot = site_snapshots.snapshot_payload(site)
    assert snapshot["schema"] == site_snapshots.SNAPSHOT_SCHEMA
    assert snapshot["scores_fingerprint"] == site_snapshots.fingerprint_of(snapshot)
    assert snapshot["id"] == f"{snapshot['scores_date']}-{snapshot['scores_fingerprint']}"
    index = json.loads((site / "presets" / "index.json").read_text(encoding="utf-8"))["presets"]
    assert [row["id"] for row in snapshot["presets"]] == [row["id"] for row in index]
    for row in snapshot["presets"]:
        assert row["display_name"]
        assert "($" not in row["display_name"] and "(-$" not in row["display_name"]
        data = json.loads((site / "presets" / f"{row['id']}.json").read_text(encoding="utf-8"))
        conventional, dynamic = data["conventional"], data["dynamic"]
        assert row["conventional"]["ten_year_deficit_impact"] == pytest.approx(
            conventional["ten_year_deficit_impact"], abs=1e-4
        )
        if dynamic.get("dynamic_adjusted_impact") is not None:
            assert row["dynamic"]["dynamic_adjusted_impact"] == pytest.approx(
                dynamic["dynamic_adjusted_impact"], abs=1e-4
            )
        years = [y["final_effect"] for y in row["conventional"]["year_by_year"]]
        assert years == pytest.approx(
            [y["final_effect"] for y in conventional["year_by_year"]], abs=1e-4
        )
    catalog = json.loads((site / "build-catalog.json").read_text(encoding="utf-8"))
    assert [r["list_price_billions"] for r in snapshot["build_catalog"]] == pytest.approx(
        [r["score"] for r in catalog]
    )
    assert snapshot["sign_convention"].startswith("Billions of dollars")


def test_an_edit_to_an_old_snapshot_breaks_the_chain(tmp_path: Path):
    site = tmp_path / "site_data"
    shutil.copytree(COMMITTED / "snapshots", site / "snapshots")
    entries = site_snapshots.index_entries(site / "snapshots")
    oldest = site / "snapshots" / entries[0]["file"]
    oldest.write_bytes(oldest.read_bytes().replace(b'"presets":', b'"presets" :', 1))
    problems = site_snapshots.verify(site)
    assert any(entries[0]["file"] in problem and "changed after" in problem for problem in problems)
    # A stray file is reported too.
    (site / "snapshots" / "notes.txt").write_text("x", encoding="utf-8")
    assert any("notes.txt" in problem for problem in site_snapshots.verify(site))


def test_a_missing_parent_is_reported(tmp_path: Path):
    site = tmp_path / "site_data"
    shutil.copytree(COMMITTED / "snapshots", site / "snapshots")
    entries = site_snapshots.index_entries(site / "snapshots")
    assert len(entries) >= 2
    (site / "snapshots" / entries[0]["file"]).unlink()
    problems = site_snapshots.verify(site)
    assert len(problems) == 1
    assert entries[1]["file"] in problems[0]
    assert entries[0]["id"] in problems[0]
    assert "missing" in problems[0]


@pytest.mark.parametrize("mode", ["null", "omitted"])
def test_a_missing_previous_sha256_for_a_present_parent_is_reported(tmp_path: Path, mode: str):
    site = tmp_path / "site_data"
    shutil.copytree(COMMITTED / "snapshots", site / "snapshots")
    entries = site_snapshots.index_entries(site / "snapshots")
    assert len(entries) >= 2
    newest = site / "snapshots" / entries[-1]["file"]
    payload = json.loads(newest.read_text(encoding="utf-8"))
    if mode == "null":
        payload["previous_sha256"] = None
    else:
        payload.pop("previous_sha256", None)
    newest.write_text(site_snapshots._text(payload), encoding="utf-8", newline="\n")
    problems = site_snapshots.verify(site)
    assert len(problems) == 1
    assert entries[-1]["file"] in problems[0]
    assert entries[-2]["file"] in problems[0]
    assert "previous_sha256" in problems[0]


def test_crlf_snapshot_copies_verify_with_the_same_sha256(tmp_path: Path):
    lf_site = tmp_path / "lf"
    crlf_site = tmp_path / "crlf"
    (lf_site / "snapshots").mkdir(parents=True)
    (crlf_site / "snapshots").mkdir(parents=True)
    files = site_snapshots._snapshot_files(COMMITTED / "snapshots")
    assert files
    for src in files:
        lf_bytes = src.read_bytes().replace(b"\r\n", b"\n")
        crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")
        assert crlf_bytes != lf_bytes
        (lf_site / "snapshots" / src.name).write_bytes(lf_bytes)
        (crlf_site / "snapshots" / src.name).write_bytes(crlf_bytes)
    assert site_snapshots.verify(lf_site) == []
    assert site_snapshots.verify(crlf_site) == []
    lf_hashes = {
        entry["id"]: entry["sha256"]
        for entry in site_snapshots.index_entries(lf_site / "snapshots")
    }
    crlf_hashes = {
        entry["id"]: entry["sha256"]
        for entry in site_snapshots.index_entries(crlf_site / "snapshots")
    }
    assert lf_hashes == crlf_hashes


def test_gitattributes_pins_snapshots_to_lf():
    gitattributes = ROOT / ".gitattributes"
    assert gitattributes.is_file()
    rules = [
        line.strip()
        for line in gitattributes.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    assert any(
        rule.startswith("site_data/snapshots/") and "eol=lf" in rule.split()[1:] for rule in rules
    )


def test_content_fingerprint_ignores_float_noise_and_moves_on_real_changes():
    base = {"figure": 1361.6, "factor": 0.739, "label": "out_of_sample", "zero": 0.0, "count": 44}
    fp = site_snapshots.content_fingerprint(base)
    assert len(fp) == 12
    # Float noise does not move the hash; -0.0 and tiny noise around 0 hash like 0.0.
    noisy = {**base, "figure": 1361.6 + 1e-9, "factor": 0.739 + 1e-9, "zero": -0.0}
    assert site_snapshots.content_fingerprint(noisy) == fp
    assert site_snapshots.content_fingerprint({**base, "zero": 1e-6}) == fp
    # Real moves change the hash: $0.1B on a figure, 0.001 on a small factor, or a string change.
    assert site_snapshots.content_fingerprint({**base, "figure": 1361.7}) != fp
    assert site_snapshots.content_fingerprint({**base, "factor": 0.740}) != fp
    assert site_snapshots.content_fingerprint({**base, "label": "calibrated"}) != fp


def test_any_snapshot_content_change_moves_the_id_but_tracker_does_not(tmp_path: Path):
    base_site = _export_copy(tmp_path / "base")
    base_id = site_snapshots.snapshot_payload(base_site)["id"]

    # Changing validation/evidence.json moves the id.
    ev_site = _export_copy(tmp_path / "ev")
    ev_path = ev_site / "validation" / "evidence.json"
    ev = json.loads(ev_path.read_text(encoding="utf-8"))
    ev["out_of_sample"]["mean_abs_error"] += 0.1
    ev_path.write_text(json.dumps(ev), encoding="utf-8")
    assert site_snapshots.snapshot_payload(ev_site)["id"] != base_id

    # Changing one preset's conventional.credibility field moves the id.
    cred_site = _export_copy(tmp_path / "cred")
    first_preset = json.loads((cred_site / "presets" / "index.json").read_text(encoding="utf-8"))[
        "presets"
    ][0]["id"]
    preset_path = cred_site / "presets" / f"{first_preset}.json"
    preset_data = json.loads(preset_path.read_text(encoding="utf-8"))
    preset_data["conventional"]["credibility"]["no_band_reason"] = "changed reason"
    preset_path.write_text(json.dumps(preset_data), encoding="utf-8")
    assert site_snapshots.snapshot_payload(cred_site)["id"] != base_id

    # Changing one year_by_year value moves the id.
    yby_site = _export_copy(tmp_path / "yby")
    yby_path = yby_site / "presets" / f"{first_preset}.json"
    yby_data = json.loads(yby_path.read_text(encoding="utf-8"))
    yby_data["conventional"]["year_by_year"][0]["final_effect"] += 1.0
    yby_path.write_text(json.dumps(yby_data), encoding="utf-8")
    assert site_snapshots.snapshot_payload(yby_site)["id"] != base_id

    # Changing tracker/ or manifest fields outside snapshot content does not move the id.
    tr_site = _export_copy(tmp_path / "tracker")
    (tr_site / "tracker").mkdir()
    (tr_site / "tracker" / "index.json").write_text('{"bills": 99999}', encoding="utf-8")
    manifest_path = tr_site / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["tracker_last_update"] = "2099-01-01T00:00:00Z"
    manifest["scores_fingerprint"] = "000000000000"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert site_snapshots.snapshot_payload(tr_site)["id"] == base_id


def test_v2_snapshot_content_edit_fails_verify(tmp_path: Path):
    site = _export_copy(tmp_path)
    entry = site_snapshots.write_snapshot(site)
    assert entry is not None
    assert entry["schema"] == site_snapshots.SNAPSHOT_SCHEMA
    assert site_snapshots.verify(site) == []
    path = site / "snapshots" / entry["file"]
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["validation"]["out_of_sample"]["mean_abs_error"] += 0.5
    path.write_text(site_snapshots._text(payload), encoding="utf-8", newline="\n")
    problems = site_snapshots.verify(site)
    assert problems == [f"{entry['file']}: its content does not match its fingerprint"]


def test_source_commit_and_dirty_flag_do_not_change_snapshot_id(tmp_path: Path):
    site = _export_copy(tmp_path)
    sha = "a" * 40
    plain = site_snapshots.snapshot_payload(site)
    clean = site_snapshots.snapshot_payload(site, source_commit=sha, source_tree_dirty=False)
    dirty = site_snapshots.snapshot_payload(site, source_commit=sha, source_tree_dirty=True)
    assert plain["id"] == clean["id"] == dirty["id"]
    assert "source_commit" not in plain and "source_tree_dirty" not in plain
    assert clean["source_commit"] == sha and "source_tree_dirty" not in clean
    assert dirty["source_commit"] == sha and dirty["source_tree_dirty"] is True
    assert site_snapshots.fingerprint_of(plain) == plain["scores_fingerprint"]
    assert site_snapshots.fingerprint_of(dirty) == dirty["scores_fingerprint"]

    entry = site_snapshots.write_snapshot(site, source_commit=sha, source_tree_dirty=True)
    assert entry is not None
    assert entry["source_commit"] == sha
    written = json.loads((site / "snapshots" / entry["file"]).read_text(encoding="utf-8"))
    assert written["source_commit"] == sha
    assert written["source_tree_dirty"] is True
    assert site_snapshots.verify(site) == []


def test_row_tier_matches_data_ts_precedence():
    assert (
        site_snapshots.row_tier(
            {
                "holdout_status": "generic_reference",
                "target_retired": True,
                "calibrated_to_target": True,
            }
        )
        == "out_of_sample"
    )
    assert (
        site_snapshots.row_tier(
            {
                "holdout_status": "calibration_reference",
                "target_retired": True,
                "calibrated_to_target": True,
            }
        )
        == "retired"
    )
    assert (
        site_snapshots.row_tier(
            {
                "holdout_status": "calibration_reference",
                "target_retired": False,
                "calibrated_to_target": True,
            }
        )
        == "fitted"
    )
    assert (
        site_snapshots.row_tier(
            {
                "holdout_status": "calibration_reference",
                "target_retired": False,
                "calibrated_to_target": False,
            }
        )
        == "reconstruction"
    )


def test_snapshot_validation_carries_evidence_sealed_and_rows(tmp_path: Path):
    site = _export_copy(tmp_path)
    evidence = json.loads((site / "validation" / "evidence.json").read_text(encoding="utf-8"))
    sealed = json.loads((site / "validation" / "sealed.json").read_text(encoding="utf-8"))
    scorecard = json.loads((site / "validation" / "scorecard.json").read_text(encoding="utf-8"))

    validation = site_snapshots.snapshot_content(site)["validation"]
    assert validation is not None

    for key in (
        "out_of_sample",
        "out_of_sample_classes",
        "calibrated",
        "leave_one_out",
        "data_vintages",
    ):
        assert validation[key] == evidence[key]

    assert validation["sealed"]["summary"] == sealed["summary"]
    assert [r["case_id"] for r in validation["sealed"]["rows"]] == [
        r["case_id"] for r in sealed["rows"]
    ]
    assert [r["case_id"] for r in validation["sealed"]["retired"]] == [
        r["case_id"] for r in sealed["retired"]
    ]
    assert all(
        "limitations" not in r and "scoring_enabled" not in r for r in validation["sealed"]["rows"]
    )
    assert all("reason" in r for r in validation["sealed"]["retired"])

    rows = validation["rows"]
    assert [r["policy_id"] for r in rows] == [e["policy_id"] for e in scorecard["entries"]]
    assert Counter(r["tier"] for r in rows) == {
        "out_of_sample": evidence["out_of_sample"]["n"],
        "fitted": evidence["calibrated"]["fitted"]["n"],
        "reconstruction": evidence["calibrated"]["reconstruction"]["n"],
        "retired": evidence["calibrated"]["retired_targets"]["n"],
    }
    published = {e["policy_id"]: e["target_is_published"] for e in scorecard["entries"]}
    assert set(published.values()) == {True, False}
    assert all(r["is_published_score"] is published[r["policy_id"]] for r in rows)

    # Old exports without sealed.json or scorecard.json omit those keys and still build.
    (site / "validation" / "sealed.json").unlink()
    (site / "validation" / "scorecard.json").unlink()
    stripped = site_snapshots.snapshot_content(site)["validation"]
    assert stripped is not None
    assert "sealed" not in stripped
    assert "rows" not in stripped
    assert stripped["out_of_sample"] == evidence["out_of_sample"]


def test_snapshot_content_carries_parameters_when_present_and_omits_when_absent(tmp_path: Path):
    from fiscal_model.parameter_registry import registry_payload

    without = _export_copy(tmp_path / "without")
    (without / "parameters.json").unlink(missing_ok=True)
    content_without = site_snapshots.snapshot_content(without)
    assert "parameters" not in content_without

    with_params = _export_copy(tmp_path / "with")
    payload = registry_payload()
    (with_params / "parameters.json").write_text(json.dumps(payload), encoding="utf-8")
    content_with = site_snapshots.snapshot_content(with_params)
    assert content_with["parameters"] == payload["parameters"]
    assert site_snapshots.content_fingerprint(content_with) != site_snapshots.content_fingerprint(
        content_without
    )


def test_snapshot_carries_what_build_needs_to_replay_a_package(tmp_path: Path):
    """Outside review task 07: a cited package reopens on its own day's rules and overlaps."""
    site = _export_copy(tmp_path)
    content = site_snapshots.snapshot_content(site)
    catalog = json.loads((site / "build-catalog.json").read_text(encoding="utf-8"))
    by_id = {row["build_id"]: row for row in content["build_catalog"]}
    for source in catalog:
        row = by_id[source["build_id"]]
        status = source.get("status") or {}
        assert row["exclusive_groups"] == list(source.get("exclusive_groups") or [])
        assert row["subsumes"] == list(source.get("subsumes") or [])
        assert row["pre_2025_law"] is bool(status.get("pre_2025_law"))
        assert row["scored_against"] == (status.get("scored_against") or None)
        assert row["starts_from"] == (status.get("starts_from") or None)
        answer = status.get("current_law")
        if answer:
            assert row["current_law"] == {
                "kind": answer["kind"],
                "same_as": answer.get("same_as"),
                "reason": answer.get("reason"),
            }
        else:
            assert row["current_law"] is None
    # At least one archived row maps to a live twin, so the replay can swap it.
    assert any(r["pre_2025_law"] and r["current_law"] for r in content["build_catalog"])

    joint = json.loads((site / "package-joint.json").read_text(encoding="utf-8"))
    assert content["package_joint"]["measurable"] == joint["measurable"]
    assert content["package_joint"]["pairs"] == joint["pairs"]
    interacting = [p for p in content["package_joint"]["pairs"] if p["kind"] == "interacting"]
    assert interacting and all(isinstance(p["share"], float) for p in interacting)

    # Without the joint file the field is left out, and the fingerprint says the content differs.
    (site / "package-joint.json").unlink()
    without = site_snapshots.snapshot_content(site)
    assert "package_joint" not in without
    assert site_snapshots.content_fingerprint(without) != site_snapshots.content_fingerprint(content)
