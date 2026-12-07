import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { classBandSentence, estimateIdentity, identityLine, publishedWindow, shortProducer, withoutTier } from "./identity";
import type { Credibility, PresetFile } from "./types";

const corp = JSON.parse(readFileSync(new URL("../../site_data/presets/corporate-28pct.json", import.meta.url), "utf8")) as PresetFile;
const tcja = JSON.parse(readFileSync(new URL("../../site_data/presets/tcja-full-extension.json", import.meta.url), "utf8")) as PresetFile;
const noRow = JSON.parse(
  readFileSync(new URL("../../site_data/presets/medicare-surcharge-2pp.json", import.meta.url), "utf8"),
) as PresetFile;

test("a fitted row's tag says calibrated and never out of sample", () => {
  const line = identityLine(estimateIdentity(tcja.conventional, "model"));
  assert.match(line, /calibrated/i);
  assert.doesNotMatch(line, /out of sample/i);
  assert.match(line, /This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline/);
});

test("the corporate 28% row's tag says unfitted reconstruction", () => {
  const line = identityLine(estimateIdentity(corp.conventional, "model"));
  assert.match(line, /Unfitted reconstruction/);
  assert.doesNotMatch(line, /calibrated/i);
  assert.match(line, /This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline/);
});

test("the corporate 28% published tag names Treasury, not CBO", () => {
  const identity = estimateIdentity({ ...corp.conventional, cbo_source: "Treasury" }, "published");
  const line = identityLine(identity);
  assert.equal(identity.producer, "Treasury");
  assert.match(line, /Treasury/);
  assert.doesNotMatch(line, /\bCBO\b/);
  assert.equal(shortProducer(identity), "Treasury");
});

test("a policy with no own row takes the class band, and none when the class has no rows", () => {
  const band = estimateIdentity(noRow.conventional, "model");
  assert.equal(band.tier, "out_of_sample");
  assert.match(band.tierLabel, /n=4/);
  const none = estimateIdentity(
    { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: { n_tier1_rows: 0, own_row_tier: null } as Credibility },
    "model",
  );
  assert.equal(none.tier, "none");
});

test("the class band is said in reader prose, with the same count (second review)", () => {
  const band = estimateIdentity(
    { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: { n_tier1_rows: 11, own_row_tier: null, class_label: "ordinary rate change", limitations: [] } as unknown as Credibility },
    "model",
  );
  assert.doesNotMatch(band.limitation, /row of its own/);
  assert.match(band.limitation, /No published score for this exact proposal/);
  assert.match(band.limitation, /11 ordinary rate change proposals/);
  assert.equal(classBandSentence(1, null).includes("1 similar proposal "), true);
});

test("a package sum does not claim one baseline or one tier", () => {
  const identity = estimateIdentity(corp.conventional, "package-sum");
  assert.equal(identity.tier, "none");
  assert.equal(identity.baseline, "");
  assert.match(identity.limitation, /does not adjust for interactions between the policies/);
  assert.equal(shortProducer(identity), "sum");
  assert.doesNotMatch(identityLine(identity), /\bCBO\b/);
});

test("the dynamic tag names the feedback and does not inherit the conventional tier", () => {
  const identity = estimateIdentity(corp.dynamic, "model-dynamic");
  assert.equal(identity.tier, "none");
  const line = identityLine(identity);
  assert.match(line, /with demand-side feedback, supply side for corporate rates only/);
  assert.doesNotMatch(line, /calibrated/i);
  assert.match(line, /not benchmarked/);
});

test("the published tag names the producer and carries no tier label", () => {
  const index = JSON.parse(readFileSync(new URL("../../site_data/presets/index.json", import.meta.url), "utf8")) as {
    presets: { id: string; cbo_source?: string }[];
  };
  const source = index.presets.find((row) => row.id === "corporate-28pct")?.cbo_source ?? "";
  assert.match(source, /Treasury/, "the exported corporate 28% source should name Treasury");
  const line = identityLine(estimateIdentity({ ...corp.conventional, cbo_source: source }, "published"));
  assert.doesNotMatch(line, /calibrated|out-of-sample|reconstruction/i);
  assert.doesNotMatch(line, /\bCBO\b/);
});

test("a column header with no named producer does not repeat the word published", () => {
  const line = identityLine(estimateIdentity({ cbo_source: "Published", credibility: null }, "published"));
  assert.equal(line, "Published");
});

test("sections the tier does not grade carry the producer and window but no tier", () => {
  const file = JSON.parse(readFileSync(new URL("../../site_data/presets/corporate-28pct.json", import.meta.url), "utf8")) as PresetFile;
  const full = estimateIdentity(file.conventional, "model");
  assert.match(identityLine(full), /Unfitted reconstruction/);
  const bare = withoutTier(full);
  assert.doesNotMatch(identityLine(bare), /Calibrated reference|out-of-sample|reconstruction/i);
  assert.match(identityLine(bare), /This calculator · conventional · FY2026-2035/);
});

test("the published tag carries the published figure's own window, not the page's", () => {
  const identity = estimateIdentity({ ...corp.conventional, cbo_source: "Treasury" }, "published");
  assert.equal(identity.window, "FY2025-2034");
  assert.equal(identityLine(identity), "Treasury · published · FY2025-2034");
  const unstated = { ...corp.conventional.credibility!, own_row_window: "unstated" };
  assert.equal(publishedWindow(unstated), "");
  assert.equal(publishedWindow(null), "");
});

test("the audit identity names the baseline and keeps tiers separate", () => {
  const identity = estimateIdentity({ baseline_vintage: "February 2026" }, "audit");
  assert.equal(identity.kind, "audit");
  assert.equal(identity.window, "");
  assert.equal(identityLine(identity), "This calculator · benchmark audit · CBO Feb 2026 baseline · tiers kept separate");
  assert.equal(shortProducer(identity), "audit");
});
