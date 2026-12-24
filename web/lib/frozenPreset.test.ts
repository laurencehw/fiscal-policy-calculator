import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { snapshotFile, snapshotIndex } from "./data";
import { frozenBanner, frozenIdentity, frozenView } from "./frozenPreset";
import { estimateIdentity } from "./identity";
import { latestEntry, type Snapshot, type SnapshotPreset } from "./research";
import { longDate } from "./share";
import { isFigureTierKey } from "./tiers";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));

function assertNoUndefined(value: unknown, where: string) {
  assert.notEqual(value, undefined, `${where} must not be undefined`);
  if (Array.isArray(value)) {
    value.forEach((item, i) => assertNoUndefined(item, `${where}[${i}]`));
  } else if (value !== null && typeof value === "object") {
    for (const [key, entry] of Object.entries(value)) {
      assertNoUndefined(entry, `${where}.${key}`);
    }
  }
}

function makePreset(overrides: Partial<SnapshotPreset> = {}): SnapshotPreset {
  return {
    id: "sample-policy",
    name: "🏢 Sample Policy",
    law_status: "proposed",
    published: { billions: -1347, source: "Treasury", date: "March 2024", is_published_score: true },
    conventional: {
      budget_window: "FY2026-2035",
      baseline_vintage: "February 2026",
      ten_year_deficit_impact: -1000,
      static_revenue_effect: 1200,
      behavioral_offset: 200,
      final_static_effect: 1000,
      year_by_year: [{ year: 2026, revenue_effect: 120, behavioral_offset: 20, final_effect: -100 }],
    },
    dynamic: {
      model: "FRB/US-Lite",
      dynamic_adjusted_impact: -1100,
      ten_year_deficit_impact: -1000,
      year_by_year: [{ year: 2026, final_effect: -100, dynamic_feedback: -5, debt_service: -15, dynamic_effect: -110 }],
    },
    error_band: {},
    ...overrides,
  };
}

function makeSnapshot(presets: SnapshotPreset[]): Snapshot {
  return {
    schema: "fiscal-policy-calculator/snapshot/v1",
    id: "2026-11-05-3fe9d5533318",
    scores_date: "2026-11-05",
    scores_fingerprint: "3fe9d5533318",
    export_schema_version: 1,
    baseline_vintages: ["February 2026"],
    budget_windows: ["FY2026-2035"],
    sign_convention: "Billions of dollars.",
    units: "Billions of nominal dollars.",
    fingerprint_covers: "",
    repository: "https://example.org",
    license: "CC BY 4.0",
    presets,
    build_catalog: [],
    validation: null,
  };
}

test("newest and oldest snapshots produce matching corporate-28pct views and year paths", () => {
  const index = snapshotIndex();
  assert.ok(index.snapshots.length >= 2, "expected at least two committed snapshots");
  const oldest = index.snapshots[0];
  const newest = latestEntry(index)!;

  for (const entry of [oldest, newest]) {
    const { data: snapshot } = snapshotFile(entry);
    const raw = snapshot.presets.find((item) => item.id === "corporate-28pct");
    assert.ok(raw, `${entry.id} should contain corporate-28pct`);

    const view = frozenView(snapshot, "corporate-28pct");
    assert.ok(view, `${entry.id}: frozenView returned null`);
    assert.equal(view.conventional, raw.conventional.ten_year_deficit_impact);
    assert.equal(view.years.length, raw.conventional.year_by_year.length);
    const lastRaw = raw.conventional.year_by_year[raw.conventional.year_by_year.length - 1];
    const lastView = view.years[view.years.length - 1];
    assert.equal(lastView.conventional, lastRaw.final_effect);
    assert.ok(view.modelIdentity.baseline.endsWith(`, frozen ${longDate(snapshot.scores_date)}`));
    assert.ok(view.dynamicIdentity.baseline.endsWith(`, frozen ${longDate(snapshot.scores_date)}`));
  }
});

test("frozenView returns null for an id absent from the snapshot", () => {
  const index = snapshotIndex();
  const { data: oldest } = snapshotFile(index.snapshots[0]);
  assert.equal(frozenView(oldest, "not-in-this-snapshot"), null);
});

test("oldest snapshot check is recorded or { recorded: false } and no field is undefined", () => {
  const index = snapshotIndex();
  const { data: oldest } = snapshotFile(index.snapshots[0]);
  const view = frozenView(oldest, "corporate-28pct");
  assert.ok(view);
  assertNoUndefined(view, "oldestView");
  if (view.check.recorded) {
    assert.ok(isFigureTierKey(view.check.tierKey));
    assert.ok(view.check.badge.length > 0);
    assert.ok(view.check.singular.length > 0);
  } else {
    assert.deepEqual(view.check, { recorded: false });
  }

  // Older snapshot shape lacking error_band own_row fields falls back cleanly.
  const sparse = frozenView(makeSnapshot([makePreset({ error_band: {} })]), "sample-policy");
  assert.ok(sparse);
  assert.deepEqual(sparse.check, { recorded: false });
  assertNoUndefined(sparse, "sparseView");
});

test("published rule separates published scores, unpublished references and missing scores", () => {
  const snap = makeSnapshot([
    makePreset({
      id: "pub",
      published: { billions: -1347, source: "Treasury", date: "March 2024", is_published_score: true },
    }),
    makePreset({
      id: "unpub",
      published: { billions: -500, source: "Internal estimate", date: "2024", is_published_score: false },
    }),
    makePreset({
      id: "none",
      published: { billions: null, source: null, date: null, is_published_score: false },
    }),
  ]);

  const pubView = frozenView(snap, "pub")!;
  assert.equal(pubView.published.kind, "published");
  if (pubView.published.kind === "published") {
    assert.equal(pubView.published.figure, "-$1,347.0B");
    assert.equal(pubView.published.source, "Treasury");
    assert.equal(pubView.published.date, "March 2024");
  }

  const unpubView = frozenView(snap, "unpub")!;
  assert.equal(unpubView.published.kind, "unpublished");
  if (unpubView.published.kind === "unpublished") {
    assert.match(unpubView.published.line, /not a published estimate/);
    // A snapshot that recorded the reason gives it instead.
    const told = makeSnapshot([
      makePreset({
        id: "unpub",
        published: { billions: -500, source: "Reference figure, no published score", date: null, is_published_score: false },
        error_band: { own_row_tier: null, no_score_reason: "Nobody has published a score of this." },
      }),
    ]);
    assert.deepEqual(frozenView(told, "unpub")!.published, { kind: "unpublished", line: "Nobody has published a score of this." });
  }

  const noneView = frozenView(snap, "none")!;
  assert.equal(noneView.published.kind, "none");
  if (noneView.published.kind === "none") {
    assert.equal(noneView.published.line, "None for this exact policy.");
  }
});

test("frozenBanner includes long date and snapshot id and uses no em-dash", () => {
  const index = snapshotIndex();
  const oldest = index.snapshots[0];
  const newest = latestEntry(index)!;
  const view = frozenView(snapshotFile(oldest).data, "corporate-28pct")!;
  const banner = frozenBanner(view);
  assert.ok(banner.includes(longDate(oldest.scores_date)), banner);
  assert.ok(banner.includes(oldest.id), banner);
  assert.doesNotMatch(banner, /—/);
});

test("frozenIdentity appends the frozen date to baseline", () => {
  const base = estimateIdentity({ budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: null }, "model");
  const tagged = frozenIdentity(base, "2026-11-05");
  assert.equal(tagged.baseline, "CBO Feb 2026 baseline, frozen 5 November 2026");

  const bare = estimateIdentity({ budget_window: "FY2026-2035", credibility: null }, "model-dynamic");
  const taggedBare = frozenIdentity(bare, "2026-11-05");
  assert.equal(taggedBare.baseline, "frozen 5 November 2026");
});

test("routing, page sharing, replay route and absence of middleware match the plan", () => {
  const nextConfig = fs.readFileSync(path.join(WEB_DIR, "next.config.ts"), "utf8");
  assert.ok(nextConfig.includes("/explore/:id/at/:v"), "next.config.ts should rewrite to /explore/:id/at/:v");

  const presetPage = fs.readFileSync(path.join(WEB_DIR, "app", "explore", "[id]", "page.tsx"), "utf8");
  assert.ok(presetPage.includes("PresetBody"), "explore/[id]/page.tsx should render PresetBody");

  const replayPage = fs.readFileSync(path.join(WEB_DIR, "app", "explore", "[id]", "at", "[v]", "page.tsx"), "utf8");
  assert.ok(replayPage.includes("resolveSnapshot"), "replay route should call resolveSnapshot");
  assert.ok(replayPage.includes("latestEntry"), "replay route should call latestEntry");
  assert.ok(replayPage.includes("index: false"), "replay route should set robots index: false when frozen");

  assert.equal(fs.existsSync(path.join(WEB_DIR, "middleware.ts")), false, "web/middleware.ts must not exist");
});

test("frozenBanner names the old listing only when the proposal is headed differently today", () => {
  const view = { scoresDate: "2026-11-05", snapshotId: "2026-11-05-3fe9d5533318", name: "Biden 2025 Proposal" };
  assert.ok(!frozenBanner(view, "Biden 2025 Proposal").includes("then listed as"));
  assert.ok(!frozenBanner(view, null).includes("then listed as"));
  assert.ok(frozenBanner(view, "Top Rate to 39.6% (Biden FY2025)").endsWith('The proposal was then listed as "Biden 2025 Proposal".'));
});

test("a frozen name drops the score label the old exports carried", () => {
  const index = snapshotIndex();
  const view = frozenView(snapshotFile(index.snapshots[0]).data, "corporate-28pct");
  assert.ok(view);
  assert.ok(!/\$/.test(view.name), view.name);
});
