import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, manifest, packageJoint, preset, snapshotFile, snapshotIndex } from "./data";
import { replayComparison, replayPackage, requestedIds, snapshotPackageData } from "./frozenPackage";
import { currentLawNotes, currentLawPackage, fromQuery } from "./package";
import { briefCaveat, briefDirection, packageBrief, briefSource } from "./packageBrief";
import { packageEstimate } from "./packageEstimate";
import { latestEntry, resolveSnapshot, type Snapshot } from "./research";
import { versionRef } from "./share";

function load(ref: string): Snapshot {
  const entry = resolveSnapshot(snapshotIndex(), ref);
  assert.ok(entry, `snapshot ${ref} is committed`);
  return snapshotFile(entry).data;
}

function synthetic(overrides: Partial<Snapshot> = {}): Snapshot {
  const preset = (id: string, value: number, tier = "out_of_sample") => ({
    id,
    name: id,
    law_status: "proposed",
    published: { billions: null, source: null, date: null, is_published_score: null },
    conventional: { budget_window: "FY2026-2035", baseline_vintage: "February 2026", ten_year_deficit_impact: value, year_by_year: [] },
    dynamic: { model: null, year_by_year: [] },
    error_band: { own_row_tier: tier },
  });
  const row = (build_id: string, list: number, extra: Record<string, unknown> = {}) => ({
    build_id,
    label: `📋 ${build_id} (CBO: $1B)`,
    area: "Area",
    list_price_billions: list,
    source: "CBO",
    source_date: "2025",
    is_published_score: true,
    illustrative: false,
    law_status: "proposed",
    exclusive_groups: [],
    subsumes: [],
    pre_2025_law: false,
    current_law: null,
    ...extra,
  });
  return {
    schema: "fpc-snapshot/v2",
    id: "2026-12-12-aaaaaaaaaaaa",
    scores_date: "2026-12-12",
    scores_fingerprint: "aaaaaaaaaaaa",
    export_schema_version: 1,
    baseline_vintages: ["February 2026"],
    budget_windows: ["FY2026-2035"],
    sign_convention: null,
    units: "Billions of nominal dollars.",
    fingerprint_covers: "",
    repository: "",
    license: "",
    presets: [preset("salt", 740.3), preset("top", -300), preset("new-twin", 50)],
    build_catalog: [
      row("salt", 1169),
      row("top", -250),
      row("new-twin", 60),
      row("old", 4600, {
        law_status: "superseded",
        pre_2025_law: true,
        current_law: { kind: "same_as", same_as: "new-twin", reason: "Same question on current law." },
      }),
      row("enacted", 100, {
        law_status: "superseded",
        pre_2025_law: true,
        current_law: { kind: "already_law", same_as: null, reason: "Already law." },
      }),
    ],
    validation: null,
    package_joint: {
      measurable: ["salt", "top"],
      pairs: [{ a: "salt", b: "top", kind: "interacting", share: -0.163463829183665, reference: "top" }],
    },
    ...overrides,
  };
}

test("a replay applies the snapshot's own overlap, law answers and basis", () => {
  const data = snapshotPackageData(synthetic());
  assert.deepEqual(data.missing, []);
  const r = replayPackage(data, "salt,top,old,enacted", "calculator", "2026-12-12-aaaaaaaaaaaa");
  // salt + top + new-twin (swapped in for old) + enacted at $0, with the measured overlap.
  const overlap = 0.163463829183665 * 300;
  assert.ok(Math.abs(r.estimate.value - (740.3 - 300 + 50 + overlap)) < 1e-9);
  assert.equal(r.estimate.basis, "calculator");
  assert.equal(r.estimate.interactions.length, 1);
  assert.deepEqual([...r.estimate.counted].sort(), ["new-twin", "salt", "top"]);
  assert.ok(r.notes.some((n) => n.includes("already law")));
  assert.ok(r.notes.some((n) => n.includes("same question")));
  assert.deepEqual(r.caveats, []);
  // The list basis is the list prices, as cited.
  const list = replayPackage(data, "salt,top", "list", "x");
  assert.equal(list.estimate.value, 1169 - 250);
});

test("a snapshot without package_joint names the field and keeps the recorded subtotal", () => {
  const data = snapshotPackageData(synthetic({ package_joint: undefined }));
  assert.deepEqual(data.missing, ["package_joint"]);
  const r = replayPackage(data, "salt,top", null, "x");
  assert.equal(r.estimate.value, 740.3 - 300);
  assert.ok(r.caveats[0].includes("package_joint"));
  assert.ok(r.caveats[0].includes("plain sum of the standalone scores"));
  // One scored policy has no overlap to lose, so no caveat.
  assert.deepEqual(replayPackage(data, "salt", null, "x").caveats, []);
});

test("a snapshot without the law fields says so and counts every ticked policy", () => {
  const old = synthetic();
  old.build_catalog = old.build_catalog.map((row) => {
    const { pre_2025_law, current_law, ...rest } = row as Record<string, unknown>;
    void pre_2025_law;
    void current_law;
    return rest;
  });
  const data = snapshotPackageData(old);
  assert.deepEqual(data.missing, ["current_law"]);
  const r = replayPackage(data, "salt,old", "list", "x");
  assert.equal(r.estimate.value, 1169 + 4600);
  assert.ok(r.caveats.some((c) => c.includes("current_law and pre_2025_law")));
});

test("an id the snapshot never listed is named, not dropped silently", () => {
  const r = replayPackage(snapshotPackageData(synthetic()), "salt,not-a-policy", null, "x");
  assert.deepEqual(r.unknown, ["not-a-policy"]);
  assert.ok(r.caveats[0].startsWith("not-a-policy was not in Build's list on that date"));
  assert.deepEqual(requestedIds(" a, b ,a,,"), ["a", "b"]);
});

test("two snapshots from one date replay to their own figures, and a bare date means the day's last", () => {
  const first = load("2026-11-19-fe0a93d1aa37");
  const last = load("2026-11-19-c504675255ed");
  assert.equal(resolveSnapshot(snapshotIndex(), "2026-11-19")?.id, "2026-11-19-c504675255ed");
  const policies = "ss-donut-250k";
  const a = replayPackage(snapshotPackageData(first), policies, "calculator", first.id);
  const b = replayPackage(snapshotPackageData(last), policies, "calculator", last.id);
  const own = (s: Snapshot) => s.presets.find((p) => p.id === "ss-donut-250k")?.conventional.ten_year_deficit_impact;
  assert.equal(a.estimate.value, own(first));
  assert.equal(b.estimate.value, own(last));
  assert.notEqual(a.estimate.value, b.estimate.value);
  // Both predate the package fields, and the replay says which ones a two-policy package needs.
  const pair = replayPackage(snapshotPackageData(last), "ss-donut-250k,corporate-28pct", "calculator", last.id);
  assert.ok(pair.caveats.some((c) => c.includes("package_joint")));
});

test("the newest snapshot replays a package exactly as Build computes it today", () => {
  const entry = latestEntry(snapshotIndex());
  assert.ok(entry);
  const m = manifest();
  assert.equal(entry.id, versionRef(m.scores_date, m.scores_fingerprint));
  const snapshot = snapshotFile(entry).data;
  const data = snapshotPackageData(snapshot);
  assert.deepEqual(data.missing, []);
  const rows = buildCatalog();
  const calculator: Record<string, number> = {};
  for (const row of rows) {
    const value = preset(row.build_id)?.conventional.ten_year_deficit_impact;
    if (typeof value === "number") calculator[row.build_id] = value;
  }
  for (const policies of ["salt-cap-repeal,top-rate-39-6,eitc-childless-expansion", "tcja-full-extension,corporate-28pct", "corporate-15pct"]) {
    for (const basis of ["calculator", "list"] as const) {
      const selected = fromQuery(rows, policies);
      const law = currentLawPackage(rows, selected);
      const live = packageEstimate({
        rows,
        selected,
        law,
        lawNotes: currentLawNotes(rows, law),
        calculator,
        joint: packageJoint(),
        basis,
        budgetWindow: m.budget_windows[0] ?? "",
        baseline: `CBO ${m.baseline_vintages[0]} baseline`,
        snapshot: entry.id,
      });
      const replay = replayPackage(data, policies, basis, entry.id);
      assert.ok(Math.abs(replay.estimate.value - live.value) < 0.01, `${policies} ${basis}: ${replay.estimate.value} vs ${live.value}`);
      assert.deepEqual(replay.estimate.counted, live.counted);
      assert.equal(replay.estimate.interactions.length, live.interactions.length);
    }
  }
});

test("the comparison never subtracts across bases", () => {
  const data = snapshotPackageData(synthetic());
  const calc = replayPackage(data, "salt", "calculator", "x").estimate;
  const list = replayPackage(data, "salt", "list", "x").estimate;
  assert.match(replayComparison(calc, list, "2026-12-12"), /not subtracted/);
  assert.match(replayComparison(calc, calc, "2026-12-12"), /unchanged/);
  const later = { ...calc, value: calc.value + 10 };
  assert.match(replayComparison(calc, later, "2026-12-12"), /leaves deficits \$10\.0B higher than the cited figures did/);
});

test("the brief carries amount, direction, terms, producer, caveat and link", () => {
  const data = snapshotPackageData(synthetic());
  const e = replayPackage(data, "salt,top", "calculator", "x").estimate;
  const text = packageBrief(e, { link: "https://example.test/build?policies=salt,top&basis=calculator&v=2026-12-12-aaaaaaaaaaaa", dated: "12 December 2026" });
  assert.match(text, /^A package of 2 policies \(salt; top\) would add \$489\.3B to federal deficits over FY2026-2035, measured against the CBO February 2026 baseline: \+\$489\.3B/);
  assert.match(text, /not an official score from any agency/);
  assert.match(text, /Key caveat: It applies the overlap the calculator measures/);
  assert.ok(text.endsWith("Figures as of 12 December 2026: https://example.test/build?policies=salt,top&basis=calculator&v=2026-12-12-aaaaaaaaaaaa"));
  assert.equal(briefDirection(-968.84), "would reduce federal deficits by $968.8B");
  assert.equal(briefDirection(0), "would leave federal deficits unchanged");
});

test("a list-price sum is never labeled as one agency's score", () => {
  const data = snapshotPackageData(synthetic());
  const e = replayPackage(data, "salt,top", "list", "x").estimate;
  const source = briefSource(e);
  assert.match(source, /sum of standalone published estimates from CBO/);
  assert.match(source, /No agency scored this package as a whole/);
  // Options from one volume name CBO once; the link opens each option's own source.
  const sources = ["CBO, Options 2027-2036, Option 10", "CBO, Options 2027-2036, Option 15", "JCT (JCX-18-22)"];
  const options = { ...e, components: sources.map((producer, i) => ({ ...e.components[0], id: `${i}`, producer })) };
  assert.match(briefSource(options), /published estimates from CBO and JCT, added up by/);
  const text = packageBrief(e, { link: "L", dated: "D" });
  assert.doesNotMatch(text, /CBO (estimates|scores) (that|the package)/);
  assert.match(text, /each figure on its own source's budget window and baseline/);
  assert.match(briefCaveat(e), /does not adjust for interactions/);
  // A replay caveat leads when there is one.
  assert.equal(briefCaveat(e, ["Snapshot note."]), "Snapshot note.");
});

test("a link naming figures the site does not hold says exactly what is missing", async () => {
  const { unavailableSentence } = await import("./frozenPackage");
  const index = snapshotIndex();
  assert.match(unavailableSentence(index, "2026-10-01"), /^This link names figures dated 1 October 2026, and this site holds no snapshot from that date/);
  const text = unavailableSentence(index, "2026-11-19-000000000000");
  assert.match(text, /names snapshot 2026-11-19-000000000000, which this site has no record of/);
  assert.match(text, /Snapshots from that date: 2026-11-19-/);
  assert.match(text, /c504675255ed/);
});
