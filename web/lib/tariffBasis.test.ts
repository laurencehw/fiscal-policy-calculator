// Three starting points sit side by side on the site. The live tariff scores start from
// the tariffs in force in December 2026, the five archived ones from the tariffs in place
// in 2024, and everything else from CBO's February 2026 baseline, which still counts the
// tariffs of November 2025. Each surface has to say which one it shows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { currentLawOverlays, type PresetOverlayInput } from "./anatomy";
import { buildCatalog, manifest, preset, presets, views, yearCsv } from "./data";
import { explainDisagreement } from "./disagreement";
import { calculatorLawVintage, reasonsFor } from "./houses";
import { PRE_2025_BASELINE, estimateIdentity, onItsBaseline } from "./identity";
import {
  againstPhrase,
  alreadyPhrase,
  baselineEyebrow,
  baselineGapNote,
  baselineTariffNote,
  chipText,
  chipWorthy,
  currentLawLine,
  isArchived,
  listChipText,
  scoredAgainst,
  startsFrom,
} from "./lawStatus";
import { ogCard } from "./ogcard";
import { currentLawNotes, currentLawPackage } from "./package";
import { quoteGuide } from "./quoting";
import { presetSummaries, type Snapshot, type SnapshotPreset } from "./research";
import { publishedScore } from "./scoreparts";
import { currentLawClause, leadClause } from "./takeaway";
import type { BuildRow, LawStatus, PublishedEstimate } from "./types";

const IN_2024 = "the tariffs in place in 2024";
const IN_FORCE = "the tariffs in force in December 2026";
const OLDER_IDS = [
  "tariff-auto-25pct",
  "tariff-china-60pct",
  "tariff-reciprocal",
  "tariff-steel-aluminum-25pct",
  "tariff-universal-10pct",
];
const LIVE_IDS = [
  "tariff-all-imports-2pt",
  "tariffs-end-60-economies",
  "tariffs-end-added-since-2025",
  "tariffs-end-metals",
  "tariffs-end-vehicles",
];

const proposed: LawStatus = { status: "proposed", label: "Proposed", note: "n", pre_2025_law: false, as_of: "2026-11-17" };
const archived: LawStatus = { ...proposed, status: "superseded", label: "Superseded by later law", pre_2025_law: true };
const live: LawStatus = { ...proposed, starts_from: IN_FORCE };
const answer = (kind: "already_law" | "not_computed") => ({
  kind,
  billions: kind === "already_law" ? 0 : null,
  same_as: null,
  already_ended_billions: null,
  reason: "r",
  source: "s",
  url: "u",
});
const tariff: LawStatus = {
  status: "in_effect",
  label: "A version is already in effect",
  note: "n",
  pre_2025_law: true,
  scored_against: IN_2024,
  as_of: "2026-12-27",
  current_law: answer("already_law"),
};
/** As a package cited before 27 December 2026 carries one: measured against 2024's tariffs and counted. */
const cited: LawStatus = { ...tariff, pre_2025_law: false, current_law: null };

const top396 = preset("top-rate-39-6")!.conventional;
const saltRepeal = preset("salt-cap-repeal")!.conventional;

test("the chip says a tariff is in effect, struck down, or partly overtaken", () => {
  assert.equal(chipText(tariff), "A version is already in effect");
  assert.equal(chipText({ ...tariff, status: "struck_down" }), "Struck down by the Supreme Court");
  assert.equal(chipText({ ...tariff, status: "partially" }), "Scored against 2024's tariffs");
  assert.equal(chipText({ ...cited, status: "partially" }), "Partly overtaken since proposed");
  assert.equal(listChipText({ ...tariff, status: "proposed" }), `Scored against ${IN_2024}`);
  assert.ok(chipWorthy(tariff));
  assert.ok(chipWorthy({ ...tariff, status: "struck_down" }));
});

test("only an archived proposal is measured against something older", () => {
  assert.equal(scoredAgainst(tariff), IN_2024);
  assert.equal(scoredAgainst(archived), "pre-2025 law");
  assert.equal(scoredAgainst(proposed), null);
  assert.equal(scoredAgainst(live), null);
  assert.equal(scoredAgainst({ ...proposed, scored_against: "" }), null);
  assert.equal(scoredAgainst(null), null);
  assert.equal(againstPhrase(tariff), ` against ${IN_2024}`);
  assert.equal(againstPhrase(proposed), "");
  assert.equal(
    baselineEyebrow("FY2026-2035", "February 2026", tariff),
    `Archived proposal · FY2026-2035 · scored against ${IN_2024}, not the CBO February 2026 baseline`,
  );
});

test("a live tariff names the CBO baseline and the tariffs in force together", () => {
  assert.equal(startsFrom(live), IN_FORCE);
  for (const other of [tariff, proposed, null]) assert.equal(startsFrom(other), null);
  assert.equal(
    baselineEyebrow("FY2026-2035", "February 2026", live),
    `FY2026-2035 · CBO February 2026 baseline, with ${IN_FORCE}`,
  );
});

test("an archived tariff in force is not credited to the July 2025 tax law", () => {
  assert.equal(alreadyPhrase(tariff), "already in force");
  assert.equal(alreadyPhrase(archived), "already law under P.L. 119-21");
  assert.equal(currentLawLine(tariff, 0), "$0 on current law: already in force");
  assert.equal(currentLawClause(tariff, 0), "This is already in force, so against today's baseline it changes nothing.");
  assert.equal(
    currentLawClause({ ...tariff, current_law: answer("not_computed") }, null),
    "The calculator does not score this against today's tariffs.",
  );
  const info = { cbo_score: null, cbo_source: null, cbo_published: false, name: "25% Steel Tariff", status: tariff };
  const card = ogCard(top396, info, null);
  assert.equal(card.figure, "$0");
  assert.equal(card.meaning, "Already in force");
  assert.match(card.measures, /^Ten-year deficit effect against the tariffs in force$/);
  assert.match(card.aside!, /^Against the tariffs in place in 2024: /);
});

test("the tag on a figure names what the figure is measured against", () => {
  const identity = estimateIdentity(top396, "model");
  assert.equal(onItsBaseline(identity, tariff).baseline, `against ${IN_2024}`);
  assert.equal(onItsBaseline(identity, archived).baseline, PRE_2025_BASELINE);
  assert.equal(onItsBaseline(identity, live).baseline, `${identity.baseline}, with ${IN_FORCE}`);
  assert.equal(onItsBaseline(identity, proposed), identity);
  assert.equal(onItsBaseline(identity, null), identity);
});

test("a chart that lays a score on a baseline it does not start from says so", () => {
  const vintage = "February 2026";
  assert.match(baselineGapNote(tariff, vintage)!, /counts some of that revenue twice/);
  assert.match(baselineGapNote(archived, vintage)!, /already includes the July 2025 law/);
  assert.equal(baselineGapNote(proposed, vintage), null);
  const note = baselineGapNote(live, vintage)!;
  assert.ok(note.startsWith(`This score starts from ${IN_FORCE}. CBO's February 2026 baseline assumes that the tariffs in place in November 2025 stay.`), note);
  // A later baseline needs a sentence of its own about what it counts.
  assert.equal(baselineGapNote(live, "January 2027"), `This score starts from ${IN_FORCE}.`);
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
    pre2025Law: true,
    scoredAgainst: IN_2024,
    url: "https://fiscal.lwilsesamson.com/explore/example?v=2026-12-23",
  });
  assert.match(guide.sentence, /^Measured against the tariffs in place in 2024, the Fiscal Policy Calculator estimates/);
  assert.doesNotMatch(guide.sentence, /Feb 2026 baseline/);
  assert.ok(guide.donts.some((line) => /new revenue on top of today's tariffs/.test(line)));
  assert.ok(!guide.donts.some((line) => /cost of enacting the proposal today/.test(line)));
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
  assert.equal(calculatorLawVintage(live), null);
  assert.equal(calculatorLawVintage(archived), "pre_pl119_21");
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
    ogCard(top396, { ...info, status: { ...tariff, current_law: answer("not_computed") } }, null).measures,
    `Ten-year deficit effect, ${top396.budget_window}, against ${IN_2024}`,
  );
  assert.equal(ogCard(top396, { ...info, status: proposed }, null).measures, `Ten-year deficit effect, ${top396.budget_window}`);
});

test("the CSV header names the starting point in place of the baseline", () => {
  const file = preset("top-rate-39-6")!;
  assert.match(yearCsv(file.conventional, file.dynamic, IN_2024), /# Measured against the tariffs in place in 2024, FY/);
  assert.match(yearCsv(file.conventional, file.dynamic), /# Baseline February 2026, FY/);
  assert.match(
    yearCsv(file.conventional, file.dynamic, null, IN_FORCE),
    /# Baseline February 2026, with the tariffs in force in December 2026, FY/,
  );
});

test("a package says where its tariffs start, and leaves an archived one out", () => {
  const catalog = buildCatalog();
  const rowsWith = (status: LawStatus): BuildRow[] =>
    ["tariff-auto-25pct", "tariff-china-60pct", "top-rate-39-6"].map((id) => {
      const row = catalog.find((r) => r.build_id === id)!;
      return { ...row, status: id.startsWith("tariff-") ? status : proposed };
    });
  const notes = (status: LawStatus, ids: string[]) => {
    const rows = rowsWith(status);
    return currentLawNotes(rows, currentLawPackage(rows, ids));
  };
  assert.deepEqual(notes(live, ["top-rate-39-6"]), []);
  assert.deepEqual(notes(live, ["top-rate-39-6", "tariff-auto-25pct"]), [
    `The score for 25% Auto Tariff starts from ${IN_FORCE}.`,
  ]);
  assert.match(notes(live, ["tariff-auto-25pct", "tariff-china-60pct"])[0], /^The scores for 25% Auto Tariff and .* start from the tariffs in force/);

  const left = notes(tariff, ["top-rate-39-6", "tariff-auto-25pct"]);
  assert.equal(left.length, 1);
  assert.match(left[0], /^25% Auto Tariff \(.* against the tariffs in place in 2024\) is already in force, so it adds \$0 to this current-law total\.$/);

  // A package cited before 27 December 2026 counted them.
  assert.deepEqual(notes(cited, ["top-rate-39-6", "tariff-auto-25pct"]), [
    `The score for 25% Auto Tariff is a change from ${IN_2024}, so it is not new revenue on top of today's tariffs.`,
  ]);
  assert.match(notes(cited, ["tariff-auto-25pct", "tariff-china-60pct"])[0], /^The scores for 25% Auto Tariff and .* are changes from .*, so they are not new revenue/);
});

test("Budget draws a live tariff, says where it starts, and leaves an archived one out", () => {
  const overlay = (id: string, status: LawStatus): PresetOverlayInput => ({ id, name: id, years: [{ year: 2026, effect: -50 }], status, credibility: null });
  const drawn = currentLawOverlays(["two", "top"], { two: overlay("two", live), top: overlay("top", proposed) });
  assert.deepEqual(drawn.presets.map((p) => p.id), ["two", "top"]);
  assert.deepEqual(drawn.notes, [`The score for two starts from ${IN_FORCE}.`]);
  const older = currentLawOverlays(["steel", "top"], { steel: overlay("steel", tariff), top: overlay("top", proposed) });
  assert.deepEqual(older.presets.map((p) => p.id), ["top"]);
  assert.deepEqual(older.notes, ["steel is already in force, so it changes nothing against the current-law baseline and is not drawn."]);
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
  const snapshot = {
    id: "2026-12-27-aaaaaaaaaaaa",
    presets: [item("older", { scored_against: IN_2024 }), item("live", { starts_from: IN_FORCE }), item("old", {})],
  } as unknown as Snapshot;
  const rows = presetSummaries(snapshot, "https://x.org");
  assert.deepEqual(rows.map((row) => row.scored_against), [IN_2024, null, null]);
  assert.deepEqual(rows.map((row) => row.starts_from), [null, IN_FORCE, null]);
});

test("in the export, every tariff names what its score starts from, and nothing else does", () => {
  const older = presets().filter((info) => info.status?.scored_against === IN_2024);
  assert.deepEqual(older.map((info) => info.id).sort(), OLDER_IDS);
  for (const info of older) {
    assert.ok(isArchived(info.status), info.id);
    assert.ok(chipWorthy(info.status), info.id);
    // Checked after the ruling of February 20, 2026.
    assert.ok(info.status!.as_of > "2026-02-20", info.id);
    assert.doesNotMatch(baselineEyebrow("FY2026-2035", manifest().baseline_vintages[0], info.status), /· CBO/, info.id);
  }
  const started = presets().filter((info) => startsFrom(info.status));
  assert.deepEqual(started.map((info) => info.id).sort(), LIVE_IDS);
  for (const info of started) {
    assert.equal(startsFrom(info.status), IN_FORCE, info.id);
    assert.equal(isArchived(info.status), false, info.id);
  }
  const inBuild = buildCatalog();
  assert.deepEqual(inBuild.filter((row) => row.status?.scored_against === IN_2024).map((row) => row.build_id).sort(), OLDER_IDS);
  assert.deepEqual(inBuild.filter((row) => startsFrom(row.status)).map((row) => row.build_id).sort(), LIVE_IDS);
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

test("in the export, a live tariff score is split by country, and each list adds up to the score", () => {
  const sum = (parts: { ten_year: number }[]) => parts.reduce((total, part) => total + part.ten_year, 0);
  for (const id of LIVE_IDS) {
    const split = views(id)!.tariffs!;
    const score = preset(id)!.conventional.ten_year_deficit_impact;
    assert.ok(Math.abs(sum(split.by_country) - score) < 0.01, id);
    assert.equal(split.by_country.at(-1)!.name, "All other countries", id);
    if (split.by_tariff.length) assert.ok(Math.abs(sum(split.by_tariff) - score) < 0.01, id);
    // Every part points the way the score does, so a share is never negative.
    for (const part of [...split.by_tariff, ...split.by_country]) assert.ok(part.ten_year * score > 0, `${id}: ${part.name}`);
  }
  const several = LIVE_IDS.filter((id) => views(id)!.tariffs!.by_tariff.length);
  assert.deepEqual(several, ["tariffs-end-added-since-2025", "tariffs-end-vehicles"]);
  for (const id of [...OLDER_IDS, "corporate-28pct"]) assert.equal(views(id)!.tariffs, undefined, id);
});
