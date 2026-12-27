import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  classBandSentence,
  estimateIdentity,
  identityLine,
  lineBesideBadge,
  shortProducer,
  tierBadge,
  withoutTier,
} from "./identity";
import { publishedWindow } from "./comparisonYears";
import type { Credibility, PresetFile } from "./types";

const corp = JSON.parse(readFileSync(new URL("../../site_data/presets/corporate-28pct.json", import.meta.url), "utf8")) as PresetFile;
const tcja = JSON.parse(readFileSync(new URL("../../site_data/presets/tcja-full-extension.json", import.meta.url), "utf8")) as PresetFile;
const top396 = JSON.parse(readFileSync(new URL("../../site_data/presets/top-rate-39-6.json", import.meta.url), "utf8")) as PresetFile;
const noRow = JSON.parse(
  readFileSync(new URL("../../site_data/presets/medicare-surcharge-2pp.json", import.meta.url), "utf8"),
) as PresetFile;

test("a fitted row's tag says tuned, not a test, and never out of sample", () => {
  const line = identityLine(estimateIdentity(tcja.conventional, "model"));
  assert.match(line, /Tuned to match \(not a test\)/);
  assert.doesNotMatch(line, /out of sample/i);
  assert.match(line, /This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline/);
});

test("the corporate 28% row's tag says real-policy check", () => {
  const line = identityLine(estimateIdentity(corp.conventional, "model"));
  assert.match(line, /Real-policy check/);
  assert.doesNotMatch(line, /tuned|calibrated/i);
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

test("the short form of a research group is its initials", () => {
  const short = (name: string) =>
    shortProducer(estimateIdentity({ ...corp.conventional, cbo_source: name }, "published"));
  assert.equal(short("Committee for a Responsible Federal Budget"), "CRFB");
  assert.equal(short("Congressional Research Service"), "CRS");
});

test("a policy with no own row takes the class band, withheld-class notice, or none", () => {
  const synthBand = estimateIdentity(
    {
      budget_window: "FY2026-2035",
      baseline_vintage: "February 2026",
      credibility: { n_tier1_rows: 11, own_row_tier: null, class_label: "ordinary rate change", limitations: [] } as unknown as Credibility,
    },
    "model",
  );
  assert.equal(synthBand.tier, "out_of_sample");
  assert.match(synthBand.tierLabel, /option checks, n=11/);
  assert.equal(synthBand.classBand, true);

  const synthWithheld = estimateIdentity(
    {
      budget_window: "FY2026-2035",
      baseline_vintage: "February 2026",
      credibility: {
        n_tier1_rows: 0,
        own_row_tier: null,
        class_label: null,
        no_band_reason: "the 4 option checks on income surtaxes cover 2 distinct designs, and I show a range only when there are at least 3",
        no_band_reason_code: "too_few_designs",
        withheld_class: "agi_inclusive_surtax",
        withheld_class_label: "AGI-inclusive surtax",
        withheld_class_rows: 4,
        withheld_class_designs: 2,
        limitations: [],
      } as unknown as Credibility,
    },
    "model",
  );
  assert.equal(synthWithheld.tier, "none");
  assert.equal(synthWithheld.withheldClass, true);
  assert.equal(
    synthWithheld.limitation,
    "The 4 option checks on income surtaxes cover 2 distinct designs, and I show a range only when there are at least 3.",
  );

  // A policy no option check is on: the same full sentence.
  const noClass = estimateIdentity(
    {
      budget_window: "FY2026-2035",
      baseline_vintage: "February 2026",
      credibility: {
        n_tier1_rows: 0,
        own_row_tier: null,
        no_band_reason: "none of the option checks is on a tariff",
        no_band_reason_code: "no_class_rows",
      } as Credibility,
    },
    "model",
  );
  assert.equal(noClass.limitation, "None of the option checks is on a tariff.");

  // Works against both committed site_data (class band) and freshly exported site_data (withheld_class).
  const live = estimateIdentity(noRow.conventional, "model");
  if ((noRow.conventional.credibility?.n_tier1_rows ?? 0) > 0) {
    assert.equal(live.tier, "out_of_sample");
    assert.match(live.tierLabel, /option checks, n=5/);
    assert.equal(live.classBand, true);
  } else {
    assert.equal(live.tier, "none");
    assert.equal(live.withheldClass, true);
  }

  const none = estimateIdentity(
    { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: { n_tier1_rows: 0, own_row_tier: null } as Credibility },
    "model",
  );
  assert.equal(none.tier, "none");
  assert.ok(!none.classBand);
  assert.ok(!none.withheldClass);
});

test("the class band is said in reader prose, with the same count (second review)", () => {
  const band = estimateIdentity(
    { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: { n_tier1_rows: 11, own_row_tier: null, class_label: "ordinary rate change", limitations: [] } as unknown as Credibility },
    "model",
  );
  assert.doesNotMatch(band.limitation, /row of its own/);
  assert.match(band.limitation, /I have no published score for this exact setting/);
  assert.match(band.limitation, /On 11 CBO, JCT and Treasury options of this kind \(income tax rate changes\)/);
  assert.match(band.limitation, /studied those misses/);
  assert.equal(classBandSentence(1, null).includes("On 1 similar CBO, JCT and Treasury option,"), true);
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
  assert.match(line, /with demand-side feedback, supply side for corporate rates and equipment write-offs only/);
  assert.doesNotMatch(line, /calibrated/i);
  assert.match(line, /not benchmarked/);
});

test("the published tag names the producer and carries no tier label", () => {
  const index = JSON.parse(readFileSync(new URL("../../site_data/presets/index.json", import.meta.url), "utf8")) as {
    presets: { id: string; cbo_source?: string }[];
  };
  const source = index.presets.find((row) => row.id === "corporate-28pct")?.cbo_source ?? "";
  assert.match(source, /Tax Foundation/, "the exported corporate 28% source should name Tax Foundation");
  const line = identityLine(estimateIdentity({ ...corp.conventional, cbo_source: source }, "published"));
  assert.doesNotMatch(line, /calibrated|pre-registered|out-of-sample|reconstruction/i);
  assert.doesNotMatch(line, /\bCBO\b/);
});

test("a column header with no named producer does not repeat the word published", () => {
  const line = identityLine(estimateIdentity({ cbo_source: "Published", credibility: null }, "published"));
  assert.equal(line, "Published");
});

test("sections the tier does not grade carry the producer and window but no tier", () => {
  const file = JSON.parse(readFileSync(new URL("../../site_data/presets/corporate-28pct.json", import.meta.url), "utf8")) as PresetFile;
  const full = estimateIdentity(file.conventional, "model");
  assert.match(identityLine(full), /Real-policy check/);
  const bare = withoutTier(full);
  assert.doesNotMatch(identityLine(bare), /Tuned|Real-policy|Option check|pre-registered|out-of-sample|reconstruction/i);
  assert.match(identityLine(bare), /This calculator · conventional · FY2026-2035/);
  assert.equal(tierBadge(bare), null);
});

test("beside its badge a figure's line does not name the tier a second time", () => {
  const model = estimateIdentity(corp.conventional, "model");
  assert.equal(lineBesideBadge(model), "This calculator · conventional · FY2026-2035 · CBO Feb 2026 baseline");
  // On its own, in a citation or a file name, the line still carries the tier.
  assert.match(identityLine(model), / · Real-policy check$/);
  assert.doesNotMatch(lineBesideBadge(estimateIdentity(corp.dynamic, "model-dynamic")), /not benchmarked/);
  // The badge of a class of option checks says only "No benchmark", so the count stays.
  const band = { ...model, tierLabel: "option checks, n=11", classBand: true };
  assert.match(lineBesideBadge(band), /option checks, n=11$/);
  // Without a badge nothing is left out.
  const published = estimateIdentity({ ...corp.conventional, cbo_source: "Tax Foundation" }, "published");
  assert.equal(lineBesideBadge(published), identityLine(published));
});

test("the published tag carries the published figure's own window, not the page's", () => {
  const identity = estimateIdentity({ ...corp.conventional, cbo_source: "Tax Foundation" }, "published");
  assert.equal(identity.window, "calendar 2027-2036");
  assert.equal(identityLine(identity), "Tax Foundation · published · calendar 2027-2036");
  const unstated = { ...corp.conventional.credibility!, own_row_window: "unstated" };
  assert.equal(publishedWindow(unstated), "");
  assert.equal(publishedWindow(null), "");
});

test("the audit identity names the baseline and keeps the groups separate", () => {
  const identity = estimateIdentity({ baseline_vintage: "February 2026" }, "audit");
  assert.equal(identity.kind, "audit");
  assert.equal(identity.window, "");
  assert.equal(identityLine(identity), "This calculator · benchmark audit · CBO Feb 2026 baseline · groups kept separate");
  assert.equal(shortProducer(identity), "audit");
  assert.equal(tierBadge(identity), null);
});

test("an out-of-sample row renders as an Option check even when site_data still has an old label", () => {
  const identity = estimateIdentity(top396.conventional, "model");
  assert.equal(identity.tier, "out_of_sample");
  assert.equal(identity.tierLabel, "Option check");
  assert.doesNotMatch(identityLine(identity), /out-of-sample|out of sample/i);
  const badge = tierBadge(identity);
  assert.ok(badge);
  assert.equal(badge.key, "out_of_sample");
  assert.equal(badge.label, "Option check");
  assert.equal(badge.href, "/audit#bench-biden_high_income_tax");
  assert.match(badge.title, /not tuned to match/);
  assert.match(badge.title, /studied the misses on option checks to improve the model/);
});

test("tierBadge links own benchmark rows to #bench-<id>, falls back to tier card, and distinguishes class-band vs unbenchmarked", () => {
  const fitBadge = tierBadge(estimateIdentity(tcja.conventional, "model"));
  assert.ok(fitBadge);
  assert.equal(fitBadge.key, "fitted");
  assert.equal(fitBadge.label, "Tuned (not a test)");
  assert.equal(fitBadge.href, "/audit#bench-tcja_full_extension");
  assert.match(fitBadge.title, /says nothing about accuracy/i);

  const recBadge = tierBadge(estimateIdentity(corp.conventional, "model"));
  assert.ok(recBadge);
  assert.equal(recBadge.key, "reconstruction");
  assert.equal(recBadge.label, "Real-policy check");
  assert.equal(recBadge.href, "/audit#bench-corporate_28_current_law");

  const ownWithoutId = estimateIdentity(
    {
      budget_window: "FY2026-2035",
      baseline_vintage: "February 2026",
      credibility: { n_tier1_rows: 11, own_row_tier: "out_of_sample", own_row_policy_id: null } as Credibility,
    },
    "model",
  );
  assert.equal(tierBadge(ownWithoutId)?.href, "/audit#tier-out-of-sample");

  // The live preset's class shows a range only while it holds three distinct
  // designs, and the nightly data can cross that line either way. Pin the
  // class-band wording on a fixed identity, and check the live preset against
  // whichever state it is in.
  const liveIdentity = estimateIdentity(noRow.conventional, "model");
  const liveBadge = tierBadge(liveIdentity);
  assert.ok(liveBadge);
  assert.equal(liveBadge.key, "none");
  assert.equal(liveBadge.label, "No benchmark");
  assert.equal(liveBadge.href, "/audit#by-class");
  assert.match(
    liveBadge.title,
    liveIdentity.classBand ? /option checks/i : /No published (benchmark|score) for this exact figure/,
  );

  const bandBadge = tierBadge({ ...liveIdentity, classBand: true });
  assert.ok(bandBadge);
  assert.equal(bandBadge.href, "/audit#by-class");
  assert.match(bandBadge.title, /option checks/i);

  const withheldBadge = tierBadge(
    estimateIdentity(
      {
        budget_window: "FY2026-2035",
        baseline_vintage: "February 2026",
        credibility: {
          n_tier1_rows: 0,
          own_row_tier: null,
          withheld_class: "payroll",
          withheld_class_label: "payroll",
          withheld_class_rows: 8,
          withheld_class_designs: 2,
          no_band_reason: "the 8 option checks on payroll tax changes cover 2 distinct designs, and I show a range only when there are at least 3",
          no_band_reason_code: "too_few_designs",
        } as Credibility,
      },
      "model",
    ),
  );
  assert.ok(withheldBadge);
  assert.equal(withheldBadge.key, "none");
  assert.equal(withheldBadge.label, "No benchmark");
  assert.equal(withheldBadge.href, "/audit#by-class");
  assert.match(withheldBadge.title, /8 option checks on payroll tax changes/);

  const noneBadge = tierBadge(
    estimateIdentity(
      { budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: { n_tier1_rows: 0, own_row_tier: null } as Credibility },
      "model",
    ),
  );
  assert.ok(noneBadge);
  assert.equal(noneBadge.key, "none");
  assert.equal(noneBadge.label, "No benchmark");
  assert.equal(noneBadge.href, "/audit#limits");

  const dynBadge = tierBadge(estimateIdentity(corp.dynamic, "model-dynamic"));
  assert.ok(dynBadge);
  assert.equal(dynBadge.key, "none");
  assert.equal(dynBadge.label, "No benchmark");
  assert.equal(dynBadge.href, "/audit#limits");

  // Non-model figures and column headers without credibility get no badge.
  assert.equal(tierBadge(estimateIdentity({ ...corp.conventional, cbo_source: "Treasury" }, "published")), null);
  assert.equal(tierBadge(estimateIdentity({ ...corp.conventional, cbo_source: "Internal" }, "unpublished")), null);
  assert.equal(tierBadge(estimateIdentity(corp.conventional, "package-sum")), null);
  assert.equal(
    tierBadge(estimateIdentity({ budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: null }, "model")),
    null,
  );
});
