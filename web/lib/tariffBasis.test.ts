// The five tariff scores are changes from the tariffs in place in 2024. Every other
// current-law score is a change from CBO's February 2026 baseline, which already
// counts the tariffs imposed since. Each surface has to say which one it shows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { currentLawOverlays, type PresetOverlayInput } from "./anatomy";
import { buildCatalog, manifest, missExplanations, preset, presets, yearCsv } from "./data";
import { explainDisagreement } from "./disagreement";
import { calculatorLawVintage, reasonsFor } from "./houses";
import { PRE_2025_BASELINE, estimateIdentity, onItsBaseline } from "./identity";
import {
  againstPhrase,
  baselineEyebrow,
  baselineGapNote,
  baselineTariffNote,
  chipText,
  chipWorthy,
  isArchived,
  scoredAgainst,
} from "./lawStatus";
import { ogCard } from "./ogcard";
import { currentLawNotes, currentLawPackage } from "./package";
import { quoteGuide } from "./quoting";
import { presetSummaries, type Snapshot, type SnapshotPreset } from "./research";
import { publishedScore } from "./scoreparts";
import { leadClause } from "./takeaway";
import type { BuildRow, LawStatus, PublishedEstimate } from "./types";

const IN_2024 = "the tariffs in place in 2024";
const TARIFF_IDS = [
  "tariff-auto-25pct",
  "tariff-china-60pct",
  "tariff-reciprocal",
  "tariff-steel-aluminum-25pct",
  "tariff-universal-10pct",
];

const proposed: LawStatus = { status: "proposed", label: "Proposed", note: "n", pre_2025_law: false, as_of: "2026-11-17" };
const archived: LawStatus = { ...proposed, status: "superseded", label: "Superseded by later law", pre_2025_law: true };
const tariff: LawStatus = {
  status: "in_effect",
  label: "A version is already in effect",
  note: "n",
  pre_2025_law: false,
  scored_against: IN_2024,
  as_of: "2026-12-23",
};

const top396 = preset("top-rate-39-6")!.conventional;
const saltRepeal = preset("salt-cap-repeal")!.conventional;

test("the chip says a tariff is in effect, struck down, or partly overtaken", () => {
  assert.equal(chipText(tariff), "A version is already in effect");
  assert.equal(chipText({ ...tariff, status: "struck_down" }), "Struck down by the Supreme Court");
  assert.equal(chipText({ ...tariff, status: "partially" }), "Partly overtaken since proposed");
  assert.ok(chipWorthy(tariff));
  assert.ok(chipWorthy({ ...tariff, status: "struck_down" }));
});

test("only a tariff and an archived proposal name another starting point", () => {
  assert.equal(scoredAgainst(tariff), IN_2024);
  assert.equal(scoredAgainst(archived), "pre-2025 law");
  assert.equal(scoredAgainst(proposed), null);
  assert.equal(scoredAgainst({ ...proposed, scored_against: "" }), null);
  assert.equal(scoredAgainst(null), null);
  assert.equal(againstPhrase(tariff), ` against ${IN_2024}`);
  assert.equal(againstPhrase(proposed), "");
  assert.equal(
    baselineEyebrow("FY2026-2035", "February 2026", tariff),
    `FY2026-2035 · scored against ${IN_2024}, not the CBO February 2026 baseline`,
  );
});

test("the tag on a figure names what the figure is measured against", () => {
  const identity = estimateIdentity(top396, "model");
  assert.equal(onItsBaseline(identity, tariff).baseline, `against ${IN_2024}`);
  assert.equal(onItsBaseline(identity, archived).baseline, PRE_2025_BASELINE);
  assert.equal(onItsBaseline(identity, proposed), identity);
  assert.equal(onItsBaseline(identity, null), identity);
});

test("a chart that lays an older-basis score on the baseline says what the gap is not", () => {
  assert.match(baselineGapNote(tariff)!, /counts some of that revenue twice/);
  assert.match(baselineGapNote(archived)!, /already includes the July 2025 law/);
  assert.equal(baselineGapNote(proposed), null);
});

test("the note on what the baseline assumes about tariffs belongs to one vintage", () => {
  // The two pages spell the vintage differently.
  for (const vintage of ["February 2026", "CBO, February 2026"]) {
    assert.match(baselineTariffNote(vintage)!, /tariffs in place in November 2025 stay/);
  }
  assert.equal(baselineTariffNote("CBO, January 2027"), null);
});

test("the sentence to quote opens with the tariffs in place in 2024", () => {
  const guide = quoteGuide({
    name: "25% Auto Tariff",
    modelBillions: -576.6,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "reconstruction",
    published: null,
    pre2025Law: false,
    scoredAgainst: IN_2024,
    url: "https://fiscal.lwilsesamson.com/explore/example?v=2026-12-23",
  });
  assert.match(guide.sentence, /^Measured against the tariffs in place in 2024, the Fiscal Policy Calculator estimates/);
  assert.doesNotMatch(guide.sentence, /Feb 2026 baseline/);
  assert.ok(guide.donts.some((line) => /new revenue on top of today's tariffs/.test(line)));
});

test("the lead sentence ends with the starting point, and only for a tariff", () => {
  const auto = { ten_year_deficit_impact: -576.6, budget_window: "FY2026-2035" };
  assert.equal(
    leadClause(auto, IN_2024),
    `The calculator estimates a $576.6B reduction in federal deficits over FY2026-2035, measured against ${IN_2024}.`,
  );
  assert.equal(leadClause(auto), "The calculator estimates a $576.6B reduction in federal deficits over FY2026-2035.");
});

test("the first step of 'Why the numbers differ' does not call a tariff score a current-law one", () => {
  const info = presets().find((row) => row.id === "salt-cap-repeal")!;
  const args = {
    pageValue: saltRepeal.ten_year_deficit_impact,
    pageWindow: saltRepeal.budget_window,
    pageBaseline: "baseline",
    cred: saltRepeal.credibility,
    producer: publishedScore(info, saltRepeal.credibility)!.source,
    miss: null,
  };
  assert.match(explainDisagreement(args)!.steps[0].why, /against current law\.$/);
  assert.match(explainDisagreement({ ...args, scoredAgainst: IN_2024 })!.steps[0].why, /against the tariffs in place in 2024\.$/);
});

test("the July 2025 tax law is not given as the reason a tariff estimate differs", () => {
  assert.equal(calculatorLawVintage(tariff), null);
  const record = {
    window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
    law_vintage: "pre_pl119_21",
    divergence_reasons: [],
  } as Pick<PublishedEstimate, "window" | "law_vintage" | "divergence_reasons">;
  const codes = (lawVintage: ReturnType<typeof calculatorLawVintage>) =>
    reasonsFor(record, { window: "FY2026-2035", lawVintage }).map((reason) => reason.code);
  assert.deepEqual(codes(null), ["window"]);
  assert.deepEqual(codes("current_law_pl119_21"), ["window", "law_vintage"]);
});

test("the share card names the starting point", () => {
  const info = { cbo_score: null, cbo_source: null, cbo_published: false, name: "25% Auto Tariff" };
  assert.equal(
    ogCard(top396, { ...info, status: tariff }, null).measures,
    `Ten-year deficit effect, ${top396.budget_window}, against ${IN_2024}`,
  );
  assert.equal(ogCard(top396, { ...info, status: proposed }, null).measures, `Ten-year deficit effect, ${top396.budget_window}`);
});

test("the CSV header names the starting point in place of the baseline", () => {
  const file = preset("top-rate-39-6")!;
  assert.match(yearCsv(file.conventional, file.dynamic, IN_2024), /# Measured against the tariffs in place in 2024, FY/);
  assert.match(yearCsv(file.conventional, file.dynamic), /# Baseline February 2026, FY/);
});

test("a package with tariffs in it says their figures are not new revenue", () => {
  const catalog = buildCatalog();
  const rows: BuildRow[] = ["tariff-auto-25pct", "tariff-china-60pct", "top-rate-39-6"].map((id) => {
    const row = catalog.find((r) => r.build_id === id)!;
    return { ...row, status: id.startsWith("tariff-") ? tariff : proposed };
  });
  const notes = (ids: string[]) => currentLawNotes(rows, currentLawPackage(rows, ids));
  assert.deepEqual(notes(["top-rate-39-6"]), []);
  assert.deepEqual(notes(["top-rate-39-6", "tariff-auto-25pct"]), [
    `The score for 25% Auto Tariff is a change from ${IN_2024}, so it is not new revenue on top of today's tariffs.`,
  ]);
  assert.match(notes(["tariff-auto-25pct", "tariff-china-60pct"])[0], /^The scores for 25% Auto Tariff and .* are changes from .*, so they are not new revenue/);
});

test("Budget draws a tariff and says that customs duties already count part of it", () => {
  const overlay = (id: string, status: LawStatus): PresetOverlayInput => ({ id, name: id, years: [{ year: 2026, effect: -50 }], status, credibility: null });
  const drawn = currentLawOverlays(["auto", "top"], { auto: overlay("auto", tariff), top: overlay("top", proposed) });
  assert.deepEqual(drawn.presets.map((p) => p.id), ["auto", "top"]);
  assert.equal(drawn.notes.length, 1);
  assert.match(drawn.notes[0], /^The score for auto is a change from the tariffs in place in 2024\..*counts some of that revenue twice\.$/);
  assert.deepEqual(currentLawOverlays(["top"], { top: overlay("top", proposed) }).notes, []);
});

test("the API's summary carries the starting point, and an older snapshot reads as null", () => {
  const item = (id: string, extra: Partial<SnapshotPreset>): SnapshotPreset =>
    ({
      id,
      name: id,
      law_status: "proposed",
      published: { billions: null, source: null, date: null, is_published_score: null },
      conventional: { budget_window: "FY2026-2035", baseline_vintage: "February 2026", ten_year_deficit_impact: -1, year_by_year: [] },
      dynamic: { model: null, year_by_year: [] },
      error_band: null,
      ...extra,
    }) as unknown as SnapshotPreset;
  const snapshot = { id: "2026-12-23-aaaaaaaaaaaa", presets: [item("new", { scored_against: IN_2024 }), item("old", {})] } as unknown as Snapshot;
  assert.deepEqual(
    presetSummaries(snapshot, "https://x.org").map((row) => row.scored_against),
    [IN_2024, null],
  );
});

test("in the export, the five tariffs and nothing else are measured against 2024's tariffs", () => {
  // One archived proposal also names its own starting point (lawStatus.test.ts).
  const named = presets().filter((info) => info.status?.scored_against && !isArchived(info.status));
  assert.deepEqual(named.map((info) => info.id).sort(), TARIFF_IDS);
  for (const info of named) {
    assert.equal(info.status!.scored_against, IN_2024, info.id);
    assert.ok(chipWorthy(info.status), info.id);
    // Checked after the ruling of February 20, 2026.
    assert.ok(info.status!.as_of > "2026-02-20", info.id);
    assert.doesNotMatch(baselineEyebrow("FY2026-2035", manifest().baseline_vintages[0], info.status), /· CBO/, info.id);
  }
  const byBuild = buildCatalog().filter((row) => row.status?.scored_against && !isArchived(row.status));
  assert.deepEqual(byBuild.map((row) => row.build_id).sort(), TARIFF_IDS);
});

test("in the export, the pages say what the Supreme Court did", () => {
  const status = (id: string) => presets().find((info) => info.id === id)!.status!;
  assert.equal(status("tariff-reciprocal").status, "struck_down");
  for (const id of ["tariff-reciprocal", "tariff-universal-10pct", "tariff-china-60pct"]) {
    assert.match(status(id).note, /February 20, 2026/, id);
  }
  // Section 232 tariffs were not part of the case.
  for (const id of ["tariff-auto-25pct", "tariff-steel-aluminum-25pct"]) {
    assert.equal(status(id).status, "in_effect", id);
    assert.match(status(id).note, /Section 232/, id);
  }
});

test("the approved note on the universal tariff states the whole of Canada's and Mexico's share", () => {
  const note = JSON.stringify(missExplanations()!.rows["trump_universal_10"]);
  assert.match(note, /about two thirds of the gap/);
  assert.doesNotMatch(note, /two-fifths|USMCA-qualifying/);
});
