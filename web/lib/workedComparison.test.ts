import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, cbo2027Blind, missExplanations, packageJoint, preset, presets, scorecardEntries } from "./data";
import { blindLog, BLIND_OPEN_QUESTIONS } from "./cbo2027";
import { publishedWindow, scopeDiffers, termsOfRun } from "./comparisonYears";
import { explainDisagreement, type Disagreement } from "./disagreement";
import { presetDisplayName } from "./format";
import { currentLawNotes, currentLawPackage, fromQuery } from "./package";
import { packageBrief } from "./packageBrief";
import { packageEstimate, type Basis } from "./packageEstimate";
import { publishedScore } from "./scoreparts";
import { WORKED, presetHistory, workedComparison, workedExport, workedHref, workedHrefForRow } from "./workedComparison";

function salt() {
  const id = "salt-cap-repeal";
  const file = preset(id)!;
  const c = file.conventional;
  const info = presets().find((r) => r.id === id)!;
  const pub = publishedScore(info, c.credibility)!;
  const pageBaseline = `CBO ${c.baseline_vintage} baseline`;
  const d = explainDisagreement({
    pageValue: c.ten_year_deficit_impact,
    pageWindow: c.budget_window,
    pageBaseline,
    cred: c.credibility,
    producer: pub.source,
    miss: missExplanations()?.rows[WORKED[id].row] ?? null,
  })!;
  const w = workedComparison({
    name: presetDisplayName(info),
    spec: WORKED[id],
    d,
    pageWindow: c.budget_window,
    pageBaseline,
    producer: pub.source,
    publishedTerms: publishedWindow(c.credibility),
    matchedTerms: termsOfRun(c.credibility),
  })!;
  return { c, d, w, pub };
}

/** A made-up check, for the wording the SALT page does not use today. */
function made(args: { page: number; model: number; published: number; window: string; run: string; projection?: string }) {
  const cred = {
    own_row_tier: "reconstruction",
    own_row_official_billions: args.published,
    own_row_model_billions: args.model,
    own_row_window: args.window,
    own_row_scored_window: args.run,
    own_row_scored_baseline: args.projection,
  } as never;
  const d: Disagreement = explainDisagreement({
    pageValue: args.page,
    pageWindow: "FY2026-2035",
    pageBaseline: "CBO February 2026 baseline",
    pageProjection: "February 2026",
    cred,
    producer: "Penn Wharton (Table 3)",
    miss: null,
  })!;
  return workedComparison({
    name: "Example",
    spec: { subject: "doing the example", remainder: "The rest is the example's own." },
    d,
    pageWindow: "FY2026-2035",
    pageBaseline: "CBO February 2026 baseline",
    producer: "Penn Wharton (Table 3)",
    publishedTerms: publishedWindow(cred),
    matchedTerms: termsOfRun(cred),
  })!;
}

test("a worked comparison is written only where the published figure covers the same policy", () => {
  // Its steps say the last gap is on one question, which a figure for another policy could not support.
  for (const id of Object.keys(WORKED)) assert.equal(scopeDiffers(preset(id)!.conventional.credibility), "", id);
});

test("the SALT worked comparison uses the proposal page's own figures", () => {
  const { c, d, w } = salt();
  assert.equal(w.pageValue, c.ten_year_deficit_impact);
  assert.equal(w.published, c.credibility!.own_row_official_billions);
  assert.equal(w.matched, c.credibility!.own_row_model_billions);
  assert.equal(d.steps.length, 3);
  // The reviewed figures: +$1,085.9B on the page, +$1,243.1B on Tax Foundation's years, +$916.3B Tax Foundation.
  assert.equal(Math.round(w.pageValue * 10) / 10, 1085.9);
  assert.equal(Math.round(w.matched! * 10) / 10, 1243.1);
  assert.equal(w.published, 916.3);
  assert.equal(w.visiblePct!.toFixed(1), "18.5");
  assert.equal(w.matchedPct!.toFixed(1), "35.7");
});

test("the prediction's answer is the step that moves the most dollars, and the reveal says how much of the gap is left", () => {
  const { w } = salt();
  // An approved note on the row's gap names its source; until then it is modeling and data together.
  const noted = Boolean(missExplanations()?.rows[WORKED["salt-cap-repeal"].row]);
  assert.deepEqual(w.answer, noted ? ["modeling"] : ["modeling", "data"]);
  assert.ok(Math.abs(w.answerDollars) > Math.abs(w.gapDollars) / 2);
  assert.match(w.question, /^The calculator puts Repeal SALT Cap at \+\$1,085\.9B/);
  assert.match(w.question, /Tax Foundation puts it at \+\$916\.3B, 18\.5% apart/);
  assert.match(w.question, /or more than one of them\?$/);
  assert.ok(
    w.reveal.startsWith(
      `${noted ? "Modeling" : "Modeling and data"}. Asked Tax Foundation's own question (calendar 2027-2036), the same calculator gives +$1,243.1B, which is further from Tax Foundation's figure. ` +
        "So the choice of years explains none of the $169.6B. On matched terms the two are $326.8B apart, and 18.5% becomes 35.7%. Most of that difference is unexplained.",
    ),
    w.reveal,
  );
});

test("where the published years close part of the gap, the reveal says how much", () => {
  // The SALT page's comparison from 25 to 26 December 2026, with a made-up producer.
  const w = made({ page: 740.3, model: 786.5, published: 916.3, window: "calendar 2027-2036", run: "calendar 2027-2036" });
  assert.ok(
    w.reveal.startsWith(
      "Modeling and data. Asked Penn Wharton's own question (calendar 2027-2036), the same calculator gives +$786.5B, so the choice of years explains $46.2B of the $176.0B. " +
        "The other $129.8B is still there on matched terms, and 19.2% becomes 14.2%.",
    ),
    w.reveal,
  );
});

test("the text to quote names producer, years, both figures and what is left", () => {
  const { w } = salt();
  const s = w.reporterSentence;
  assert.match(s, /^The Fiscal Policy Calculator estimates that repealing the cap on the state and local tax \(SALT\) deduction would add \$1,085\.9B to deficits over FY2026-2035 under current law\./);
  assert.ok(s.includes("Tax Foundation's +$916.3B answers a different question (calendar 2027-2036); asked that question, the calculator gives +$1,243.1B, 35.7% apart."), s);
  assert.ok(s.endsWith(WORKED["salt-cap-repeal"].remainder), s);
  // It goes into someone else's article, so it is in the third person.
  assert.doesNotMatch(s, /\b(I|my|we|our)\b|saves|would cut/);
});

test("where the starting law moves the most, the answer is values and the quote says so", () => {
  // The SALT page's comparison until 25 December 2026, with Penn Wharton's 2024 figure.
  const w = made({ page: 740.3, model: 1155.6, published: 1169, window: "FY2025-2034, against an extended-TCJA baseline", run: "FY2026-2035" });
  assert.deepEqual(w.answer, ["values"]);
  assert.match(w.reveal, /^Values and judgment\. Asked Penn Wharton's question for FY2026-2035 rather than FY2025-2034, the same calculator gives \+\$1,155\.6B/);
  assert.match(w.reveal, /36\.7% becomes 1\.1% once the calculator takes on the published estimate's terms, all but its years\.$/);
  assert.match(w.reporterSentence, /\(FY2025-2034, against an extended-TCJA baseline\); asked that question for FY2026-2035, the calculator gives \+\$1,155\.6B, 1\.1% apart, so most of the gap is the choice of starting law, not a modeling error\.$/);
  // On the published years as well as the published law, both are named.
  const both = made({ page: 740.3, model: 1100, published: 1169, window: "FY2025-2034, against an extended-TCJA baseline", run: "FY2025-2034" });
  assert.match(both.reporterSentence, /most of the gap is the choice of starting law and years, not a modeling error\.$/);
  assert.match(both.reveal, /once both estimates answer the same question\.$/);
});

test("a check on the page's own terms goes straight to what is left", () => {
  const w = made({ page: 100, model: 100, published: 130, window: "FY2026-2035", run: "FY2026-2035" });
  assert.equal(w.matched, null);
  assert.deepEqual(w.answer, ["modeling", "data"]);
  assert.match(w.reveal, /^Modeling and data\. What is left once the question matches: 23\.1%\./);
  assert.match(w.reporterSentence, /Penn Wharton estimates \+\$130\.0B, 23\.1% apart\. The rest is the example's own\.$/);
});

test("what the worked SALT page says about its gap stands on the proposal page too", () => {
  const limits = preset("salt-cap-repeal")!.conventional.credibility!.limitations!.join(" ");
  const { remainder, forClass, forClassSource } = WORKED["salt-cap-repeal"];
  for (const phrase of ["far apart", "$946B", "$817B", "$912B"]) {
    assert.ok(remainder.includes(phrase) && limits.includes(phrase), phrase);
  }
  assert.match(limits, /I found no explanation for most of the difference/);
  // The class question's two figures are on the record of the older row that Penn Wharton's estimate belongs to.
  const row = scorecardEntries().find((e) => e.policy_id === "repeal_salt_cap")!;
  assert.equal(row.official_10yr_billions, 1169);
  assert.ok(forClass.includes("$1,169B") && forClass.includes("$197B") && row.notes?.includes("$197B"));
  assert.equal(forClassSource.href, row.benchmark_url);
});

test("the reporter export carries every figure, the steps, the text to quote and the dated history", () => {
  const { w, d, pub } = salt();
  const history = [
    { date: "2026-11-17", ref: "2026-11-17-8dc87a05969f", value: 1155.6 },
    { date: "2026-12-07", ref: "2026-12-07-bc62d88445e8", value: 740.3 },
  ];
  const text = workedExport(w, d, { link: "https://x.test/explore/salt-cap-repeal/worked", snapshot: "2026-12-12-c788c515eace", history, site: "https://x.test", presetId: "salt-cap-repeal" });
  for (const piece of ["+$740.3B", "+$1,085.9B", "+$1,243.1B", "18.5%", "35.7%", "- Calculator on Tax Foundation's terms (calendar 2027-2036): +$1,243.1B", `- ${pub.source}, calendar 2027-2036: +$916.3B`, w.reporterSentence, "https://x.test/explore/salt-cap-repeal?v=2026-12-07-bc62d88445e8", "not an official score"]) {
    assert.ok(text.includes(piece), piece);
  }
});

test("history keeps only the snapshots where the figure moved", () => {
  const h = presetHistory([
    { date: "a", ref: "1", value: 1155.61 },
    { date: "b", ref: "2", value: 1155.64 },
    { date: "c", ref: "3", value: null },
    { date: "d", ref: "4", value: 740.3 },
    { date: "e", ref: "5", value: 740.3 },
  ]);
  assert.deepEqual(h.map((p) => p.ref), ["1", "4"]);
});

test("the worked comparison is linked from the proposal, the audit row, the change log and Classroom", () => {
  assert.equal(workedHref("salt-cap-repeal"), "/explore/salt-cap-repeal/worked");
  assert.equal(workedHrefForRow("salt_cap_repeal_current_law"), "/explore/salt-cap-repeal/worked");
  assert.equal(workedHrefForRow("repeal_salt_cap"), null, "Penn Wharton's older row has no page of its own");
  assert.equal(workedHref("corporate-28pct"), null);
});

test("the blind log leaves the frozen headline first and separates studied rows from blind ones", () => {
  const blind = cbo2027Blind()!;
  assert.equal(blind.repeat_designs.mean_abs_error, 16.8);
  assert.equal(blind.repeat_designs_corrected.mean_abs_error, 13.1);
  assert.equal(blind.repeat_designs.scored, 14);
  assert.equal(blind.rows.length, 15);
  const log = blindLog(blind);
  const studied = log.studied.reduce((n, g) => n + g.labels.length, 0);
  assert.equal(studied + log.stillBlind.length, blind.rows.length);
  assert.equal(studied, blind.rows.filter((r) => r.retired_from_blind).length);
  assert.ok(log.studied.every((g) => /^\d{4}-\d{2}-\d{2}$/.test(g.date) && g.why.length > 0));
  assert.equal(log.open, BLIND_OPEN_QUESTIONS);
  assert.ok(log.open.every((q) => q.waitsOn.length > 0));
});

test("no copied package brief states the wrong direction", () => {
  const rows = buildCatalog();
  const calculator: Record<string, number> = {};
  for (const r of rows) {
    const v = preset(r.build_id)?.conventional.ten_year_deficit_impact;
    if (typeof v === "number") calculator[r.build_id] = v;
  }
  const joint = packageJoint();
  let checked = 0;
  for (let i = 0; i < rows.length; i++) {
    for (let j = i + 1; j < rows.length; j++) {
      const selected = fromQuery(rows, `${rows[i].build_id},${rows[j].build_id}`);
      if (selected.length !== 2) continue;
      const law = currentLawPackage(rows, selected);
      for (const basis of ["calculator", "list"] as Basis[]) {
        const e = packageEstimate({ rows, selected, law, lawNotes: currentLawNotes(rows, law), calculator, joint, basis, budgetWindow: "FY2026-2035", baseline: "CBO February 2026 baseline", snapshot: "x" });
        const brief = packageBrief(e, { link: "L", dated: "D" });
        const rounded = Math.round(e.value * 10) / 10;
        if (rounded > 0) assert.match(brief, /would add \$[\d,.]+B to federal deficits/, brief);
        else if (rounded < 0) assert.match(brief, /would reduce federal deficits by \$[\d,.]+B/, brief);
        else assert.match(brief, /would leave federal deficits unchanged/, brief);
        assert.doesNotMatch(brief, /(CBO|JCT|Treasury)'s (estimate|score) of (this|the) package/);
        checked++;
      }
    }
  }
  assert.ok(checked > 2000, `${checked}`);
});

test("a check on an older projection says so, and counts it among the terms", () => {
  const years = made({ page: -900, model: -700, published: -650, window: "FY2025-2034", run: "FY2025-2034", projection: "February 2024" });
  assert.match(years.reveal, /^\S.*Asked Penn Wharton's own question \(FY2025-2034, on CBO's February 2024 projection\), the same calculator gives -\$700\.0B/);
  assert.match(years.reporterSentence, /the choice of years and CBO projection, not a modeling error\.$/);
  const alone = made({ page: -900, model: -700, published: -650, window: "FY2026-2035", run: "FY2026-2035", projection: "February 2024" });
  assert.match(alone.reporterSentence, /the choice of CBO projection, not a modeling error\.$/);
  // The same projection as the page's is not a term that differs.
  const same = made({ page: -900, model: -700, published: -650, window: "FY2025-2034", run: "FY2025-2034", projection: "February 2026" });
  assert.doesNotMatch(same.reveal + same.reporterSentence, /projection/);
});
