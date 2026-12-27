import { test } from "node:test";
import assert from "node:assert/strict";
import { errata } from "./data";
import {
  entryParts,
  referenceLink,
  severityLabel,
  snapshotHref,
  snapshotLinkText,
  sortErrata,
  surfaceLabel,
} from "./errata";
import { ERRATA_FALLBACK_NOTE, ERRATA_NOTE, snapshotErrata, type Snapshot } from "./research";
import type { ErrataEntry } from "./types";

const BASE_SNAPSHOT: Snapshot = {
  schema: "fiscal-policy-calculator/snapshot/v2",
  id: "2026-12-06-aaaaaaaaaaaa",
  scores_date: "2026-12-06",
  scores_fingerprint: "aaaaaaaaaaaa",
  export_schema_version: 1,
  baseline_vintages: ["February 2026"],
  budget_windows: ["FY2026-2035"],
  sign_convention: "Billions of dollars over the budget window; positive increases the deficit, negative reduces it.",
  units: "Billions of nominal dollars.",
  fingerprint_covers: "",
  repository: "https://github.com/laurencehw/fiscal-policy-calculator",
  license: "Data CC BY 4.0; code MIT",
  presets: [],
  build_catalog: [],
  validation: null,
};

const makeEntry = (overrides: Partial<ErrataEntry> = {}): ErrataEntry => ({
  id: "ERR-2026-001",
  date_logged: "2026-09-02",
  severity: "substantive",
  affected_surfaces: ["/audit"],
  affected_presets: [],
  snapshot_before: null,
  snapshot_after: null,
  summary: "Corrected a wrong sign on a published comparison target.",
  reported_by: "self-audit",
  reference: "docs/CHANGELOG.md",
  support: { path: "docs/CHANGELOG.md", quote: "Material changes to the Fiscal Policy Calculator." },
  ...overrides,
});

test("sortErrata orders newest first with id descending as tie-breaker", () => {
  const oldest = makeEntry({ id: "ERR-2026-001", date_logged: "2026-09-02" });
  const midA = makeEntry({ id: "ERR-2026-002", date_logged: "2026-09-11" });
  const midB = makeEntry({ id: "ERR-2026-003", date_logged: "2026-09-11" });
  const newest = makeEntry({ id: "ERR-2026-004", date_logged: "2026-11-23" });

  const sorted = sortErrata([oldest, midA, newest, midB]);
  assert.deepEqual(
    sorted.map((entry) => entry.id),
    ["ERR-2026-004", "ERR-2026-003", "ERR-2026-002", "ERR-2026-001"],
  );
});

test("severityLabel, snapshotLinkText, snapshotHref, referenceLink and surfaceLabel format cleanly", () => {
  assert.equal(severityLabel("substantive"), "Substantive correction");
  assert.equal(severityLabel("methodological"), "Methodological correction");
  assert.equal(severityLabel("provenance"), "Source or target correction");
  assert.equal(severityLabel("editorial"), "Editorial correction");

  assert.equal(snapshotHref("2026-11-19-c504675255ed"), "/api/v1/snapshots/2026-11-19-c504675255ed");
  assert.equal(snapshotLinkText(null, null), null);
  assert.equal(
    snapshotLinkText("2026-11-17-bbbbbbbbbbbb", "2026-11-19-cccccccccccc"),
    "Snapshots: 2026-11-17-bbbbbbbbbbbb to 2026-11-19-cccccccccccc",
  );
  assert.equal(snapshotLinkText("2026-11-17-bbbbbbbbbbbb", null), "Snapshot before: 2026-11-17-bbbbbbbbbbbb");
  assert.equal(snapshotLinkText(null, "2026-11-19-cccccccccccc"), "Snapshot after: 2026-11-19-cccccccccccc");

  assert.equal(referenceLink(null), null);
  assert.deepEqual(referenceLink("https://github.com/laurencehw/fiscal-policy-calculator/pull/160"), {
    href: "https://github.com/laurencehw/fiscal-policy-calculator/pull/160",
    label: "PR #160",
  });
  assert.deepEqual(referenceLink("planning/lanes/PROVENANCE_amt_insulin.md"), {
    href: "https://github.com/laurencehw/fiscal-policy-calculator/blob/main/planning/lanes/PROVENANCE_amt_insulin.md",
    label: "planning/lanes/PROVENANCE_amt_insulin.md",
  });

  assert.equal(surfaceLabel("/audit"), "Audit");
  assert.equal(surfaceLabel("/tracker"), "Bill tracker");
  assert.equal(surfaceLabel("/custom"), "/custom");
});

test("snapshotErrata returns the fallback note and an empty list for older snapshots", () => {
  const result = snapshotErrata(BASE_SNAPSHOT);
  assert.equal(result.note, ERRATA_FALLBACK_NOTE);
  assert.deepEqual(result.entries, []);
});

test("snapshotErrata returns the snapshot's errata entries when present", () => {
  const sample = makeEntry();
  const result = snapshotErrata({ ...BASE_SNAPSHOT, errata: [sample] });
  assert.equal(result.note, ERRATA_NOTE);
  assert.deepEqual(result.entries, [sample]);
});

test("the committed errata export reads and is sorted newest first", () => {
  const list = errata();
  assert.ok(list.length > 0);
  const ids = list.map((entry) => entry.id);
  assert.equal(new Set(ids).size, ids.length);
  for (let i = 1; i < list.length; i += 1) {
    assert.ok(list[i - 1].date_logged >= list[i].date_logged, `${list[i].id} out of order`);
  }
  for (const entry of list) {
    assert.match(entry.id, /^ERR-\d{4}-\d{3}$/);
    assert.ok(entry.summary.trim().length > 0, entry.id);
    assert.doesNotMatch(entry.summary, /out-of-sample/i, entry.id);
    assert.doesNotMatch(entry.summary, /—/, entry.id);
  }
});

test("an entry's first sentence stands on its own, and none of its words is lost", () => {
  for (const { id, summary } of errata()) {
    const { headline, rest } = entryParts(summary);
    assert.ok(headline.length <= 260 && /[.?!]$/.test(headline), `${id}: ${headline}`);
    assert.ok(rest.length > 40, `${id} has nothing after its first sentence`);
    assert.equal([headline, rest].join(" "), summary.trim(), id);
  }
  // A stop in the name of a law or a bill ends no sentence.
  assert.equal(entryParts("The page ignored P.L. 119-21 and H.R. 1. It no longer does.").headline, "The page ignored P.L. 119-21 and H.R. 1.");
  assert.deepEqual(entryParts("One sentence."), { headline: "One sentence.", rest: "" });
});
