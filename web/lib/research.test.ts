import { linkVersion, staleNotice, versionRef, withVersion } from "./share";
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { evidence, scorecardEntries, sealedBattery, snapshotFile, snapshotIndex, tierOf } from "./data";
import {
  apiDirectory,
  latestEntry,
  orderSnapshots,
  presetSummaries,
  provenance,
  resolveSnapshot,
  snapshotRefs,
  validationRows,
  validationSummary,
  type Snapshot,
  type SnapshotIndex,
  type SnapshotIndexEntry,
  type SnapshotValidationRow,
} from "./research";

const entry = (id: string, extra: Partial<SnapshotIndexEntry> = {}): SnapshotIndexEntry => ({
  id,
  schema: "fiscal-policy-calculator/snapshot/v2",
  scores_date: id.slice(0, 10),
  scores_fingerprint: id.slice(11),
  file: `${id}.json`,
  sha256: "0".repeat(64),
  bytes: 1,
  presets: 1,
  build_rows: 1,
  previous_snapshot_id: null,
  previous_sha256: null,
  source_commit: null,
  ...extra,
});

const INDEX: SnapshotIndex = {
  note: "",
  snapshots: [entry("2026-11-05-aaaaaaaaaaaa"), entry("2026-11-17-bbbbbbbbbbbb"), entry("2026-11-17-cccccccccccc")],
};

test("a reference resolves by id, by date (that day's last), or latest", () => {
  assert.equal(resolveSnapshot(INDEX, "2026-11-17-bbbbbbbbbbbb")?.id, "2026-11-17-bbbbbbbbbbbb");
  assert.equal(resolveSnapshot(INDEX, "2026-11-17")?.id, "2026-11-17-cccccccccccc");
  assert.equal(resolveSnapshot(INDEX, "2026-11-05")?.id, "2026-11-05-aaaaaaaaaaaa");
  assert.equal(resolveSnapshot(INDEX, "latest")?.id, "2026-11-17-cccccccccccc");
  // A date with no snapshot, or anything else, is not guessed at.
  assert.equal(resolveSnapshot(INDEX, "2026-11-06"), null);
  assert.equal(resolveSnapshot(INDEX, "../manifest"), null);
  assert.equal(resolveSnapshot({ ...INDEX, snapshots: [] }, "latest"), null);
  assert.deepEqual(snapshotRefs(INDEX), [
    "2026-11-05-aaaaaaaaaaaa",
    "2026-11-17-bbbbbbbbbbbb",
    "2026-11-17-cccccccccccc",
    "2026-11-05",
    "2026-11-17",
    "latest",
  ]);
  assert.deepEqual(snapshotRefs({ ...INDEX, snapshots: [] }), []);
});

test("the directory lists every route the API serves", () => {
  const dir = apiDirectory(INDEX, "https://x.org");
  assert.equal(dir.latest_snapshot?.url, "https://x.org/api/v1/snapshots/2026-11-17-cccccccccccc");
  const routes = fs
    .readdirSync(path.join(process.cwd(), "app", "api", "v1"), { recursive: true })
    .map(String)
    .filter((file) => file.endsWith("route.ts"))
    .map((file) => `/api/v1/${path.dirname(file)}`.replace(/\/\.$/, "").replace(/\[(\w+)\]/g, "{$1}").replace(/\\/g, "/"))
    .sort();
  assert.deepEqual(dir.endpoints.map((row) => row.path).sort(), routes);
  assert.ok(dir.endpoints.some((row) => row.path === "/api/v1/validation/rows"));
  assert.match(dir.endpoints.find((row) => row.path === "/api/v1/validation")?.returns ?? "", /sealed/i);
  assert.ok(dir.endpoints.some((row) => row.path === "/api/v1/parameters"));
  assert.ok(dir.endpoints.some((row) => row.path === "/api/v1/errata"));
});

test("within a day, snapshots follow their previous_snapshot_id chain, not their ids", () => {
  const a = entry("2026-11-17-ffffffffffff", { previous_snapshot_id: "2026-11-06-aaaaaaaaaaaa" });
  const b = entry("2026-11-17-111111111111", { previous_snapshot_id: a.id });
  const c = entry("2026-11-19-000000000000", { previous_snapshot_id: b.id });
  const first = entry("2026-11-06-aaaaaaaaaaaa");
  assert.deepEqual(orderSnapshots([c, b, first, a]).map((row) => row.id), [first.id, a.id, b.id, c.id]);
  // A loop in the chain cannot hang the sort.
  const x = entry("2026-11-20-aaaaaaaaaaaa", { previous_snapshot_id: "2026-11-20-bbbbbbbbbbbb" });
  const y = entry("2026-11-20-bbbbbbbbbbbb", { previous_snapshot_id: x.id });
  assert.equal(orderSnapshots([x, y]).length, 2);
});

test("the committed snapshots form an unbroken hash chain, and the newest is the current export", () => {
  const index = snapshotIndex();
  assert.ok(index.snapshots.length > 0);
  const byId = new Map(index.snapshots.map((row) => [row.id, row]));
  index.snapshots.forEach((row, i) => {
    assert.equal(row.file, `${row.id}.json`);
    assert.equal(row.id, `${row.scores_date}-${row.scores_fingerprint}`);
    if (row.schema === "fiscal-policy-calculator/snapshot/v2") {
      assert.match(row.source_commit ?? "", /^[0-9a-f]{40}$/, row.id);
    }
    if (i > 0) {
      // Each snapshot names the one before it and that file's sha256; an edit to an old one breaks this.
      assert.equal(row.previous_snapshot_id, index.snapshots[i - 1].id, row.id);
      assert.equal(row.previous_sha256, byId.get(row.previous_snapshot_id!)!.sha256, row.id);
    }
  });
  const manifest = JSON.parse(fs.readFileSync(path.join(process.cwd(), "..", "site_data", "manifest.json"), "utf8"));
  const latest = latestEntry(index)!;
  assert.equal(latest.scores_fingerprint, manifest.scores_fingerprint);
  assert.equal(latest.scores_date, manifest.scores_date);

  const { data: snapshot } = snapshotFile(latest);
  const head = provenance(snapshot, "https://x.org");
  assert.equal(head.snapshot_id, latest.id);
  assert.equal(typeof head.source_tree_dirty, "boolean");
  assert.match(head.sign_convention ?? "", /positive increases the deficit/);
  const rows = presetSummaries(snapshot, "https://x.org");
  assert.equal(rows.length, manifest.presets);
  for (const row of rows) {
    // The summary is the preset's own figure, to within the fingerprint's rounding.
    const file = JSON.parse(fs.readFileSync(path.join(process.cwd(), "..", "site_data", "presets", `${row.id}.json`), "utf8"));
    assert.ok(Math.abs((row.conventional_billions ?? NaN) - file.conventional.ten_year_deficit_impact) < 0.06, row.id);
    assert.equal(row.page_url, `https://x.org/explore/${row.id}?v=${latest.id}`);
    assert.doesNotMatch(row.name, /^\p{Extended_Pictographic}/u, row.id);
    const item = snapshot.presets.find((p) => p.id === row.id)!;
    if (item.published.is_published_score === false) assert.equal(row.published_billions, null, row.id);
  }
});

test("a link can pin one of several snapshots made the same day", () => {
  assert.equal(versionRef("2026-11-19", "c504675255edabcdef"), "2026-11-19-c504675255ed");
  assert.equal(versionRef("2026-11-19", undefined), "2026-11-19");
  assert.equal(linkVersion("2026-11-19-e31865542f02"), "2026-11-19-e31865542f02");
  assert.equal(staleNotice("2026-11-19", "2026-11-19-c504675255ed"), null);
  assert.match(staleNotice("2026-11-19-e31865542f02", "2026-11-19-c504675255ed") ?? "", /earlier set of figures/);
  assert.match(withVersion("/explore/x", "2026-11-19-c504675255ed"), /v=2026-11-19-c504675255ed$/);
});

const makeSnapshot = (validation: Snapshot["validation"]): Snapshot => ({
  schema: "fiscal-policy-calculator/snapshot/v2",
  id: "2026-12-07-aaaaaaaaaaaa",
  scores_date: "2026-12-07",
  scores_fingerprint: "aaaaaaaaaaaa",
  export_schema_version: 1,
  baseline_vintages: ["February 2026"],
  budget_windows: ["FY2026-2035"],
  sign_convention: "Billions of dollars.",
  units: "Billions of nominal dollars.",
  fingerprint_covers: "",
  repository: "https://example.org",
  license: "CC BY 4.0",
  presets: [],
  build_catalog: [],
  validation,
});

const makeRow = (
  policy_id: string,
  tier: SnapshotValidationRow["tier"],
): SnapshotValidationRow => ({
  policy_id,
  policy_name: policy_id,
  tier,
  category: "Generic",
  budget_window: "FY2025-2034",
  published_billions: -100,
  published_range_low_billions: null,
  published_range_high_billions: null,
  calculator_billions: -105,
  abs_percent_difference: 5,
  source: "CBO",
  source_date: "2024-12",
  source_url: null,
  provenance: "line_item",
  is_published_score: true,
});

test("validationSummary drops rows and validationRows counts tiers and handles old snapshots", () => {
  const sealed = {
    summary: { lock_date: "2026-11-26", entered: 1, scored: 1, tax_cuts_entered: 0, mean_abs_error: 6.7 },
    rows: [{ case_id: "tf3_opt4_top_rate_50", published_10yr_billions: -1603.8, model_10yr_billions: -1495.8 }],
    retired: [],
  };
  const rows = [
    makeRow("oos_1", "out_of_sample"),
    makeRow("oos_2", "out_of_sample"),
    makeRow("fit_1", "fitted"),
    makeRow("rec_1", "reconstruction"),
  ];
  const current = makeSnapshot({ out_of_sample: { n: 2 }, sealed, rows });
  const summary = validationSummary(current);
  assert.ok(summary);
  assert.equal("rows" in summary, false);
  assert.deepEqual(summary.out_of_sample, { n: 2 });
  assert.deepEqual(summary.sealed, sealed);

  const rowResult = validationRows(current);
  assert.equal(rowResult.rows.length, 4);
  assert.deepEqual(rowResult.tiers, { out_of_sample: 2, fitted: 1, reconstruction: 1 });
  assert.deepEqual(rowResult.sealed_rows, sealed.rows);
  assert.match(rowResult.note, /separately/i);
  assert.match(rowResult.note, /set from existing figures/i);
  assert.match(rowResult.note, /is_published_score is false/);
  assert.match(rowResult.note, /tier/i);

  const old = makeSnapshot({ out_of_sample: { n: 44 } });
  assert.deepEqual(validationSummary(old), { out_of_sample: { n: 44 } });
  const oldRows = validationRows(old);
  assert.deepEqual(oldRows.rows, []);
  assert.deepEqual(oldRows.tiers, {});
  assert.equal("sealed_rows" in oldRows, false);
  assert.match(oldRows.note, /predates row-level export/i);

  const none = makeSnapshot(null);
  assert.equal(validationSummary(none), null);
  assert.deepEqual(validationRows(none).rows, []);
  assert.deepEqual(validationRows(none).tiers, {});
});

test("the newest committed snapshot's validation block agrees with what the pages read", () => {
  const latest = latestEntry(snapshotIndex())!;
  const { data: snapshot } = snapshotFile(latest);
  const validation = snapshot.validation;
  assert.ok(validation, "newest snapshot should carry a validation block");
  const ev = evidence() as unknown as Record<string, unknown>;
  let sharedKeys = 0;
  for (const [key, value] of Object.entries(validation)) {
    if (key in ev) {
      assert.deepEqual(value, ev[key], key);
      sharedKeys += 1;
    }
  }
  assert.ok(sharedKeys >= 5, "snapshot validation should share the five evidence keys");

  if ("sealed" in validation && validation.sealed && typeof validation.sealed === "object") {
    const sealedBlock = validation.sealed as { summary?: unknown };
    assert.deepEqual(sealedBlock.summary, sealedBattery()?.summary);
  }

  if (Array.isArray(validation.rows)) {
    const byId = new Map(scorecardEntries().map((item) => [item.policy_id, item]));
    const rows = validation.rows as SnapshotValidationRow[];
    assert.equal(rows.length, byId.size);
    for (const row of rows) {
      const scorecardRow = byId.get(row.policy_id);
      assert.ok(scorecardRow, row.policy_id);
      assert.equal(row.tier, tierOf(scorecardRow), row.policy_id);
      assert.ok(
        Math.abs((row.calculator_billions ?? NaN) - scorecardRow.model_10yr_billions) <= 1e-4,
        row.policy_id,
      );
      assert.ok(
        Math.abs((row.published_billions ?? NaN) - scorecardRow.official_10yr_billions) <= 1e-4,
        row.policy_id,
      );
    }
  }
});
