import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, cbo2027Blind, missExplanations, packageJoint, preset, presets } from "./data";
import { blindLog, BLIND_OPEN_QUESTIONS } from "./cbo2027";
import { publishedWindow, termsOfRun } from "./comparisonYears";
import { explainDisagreement } from "./disagreement";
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
    subject: WORKED[id].subject,
    d,
    pageWindow: c.budget_window,
    pageBaseline,
    producer: pub.source,
    publishedTerms: publishedWindow(c.credibility),
    matchedTerms: termsOfRun(c.credibility),
  })!;
  return { c, d, w, pub };
}

test("the SALT worked comparison uses the proposal page's own figures", () => {
  const { c, d, w } = salt();
  assert.equal(w.pageValue, c.ten_year_deficit_impact);
  assert.equal(w.published, c.credibility!.own_row_official_billions);
  assert.equal(w.matched, c.credibility!.own_row_model_billions);
  assert.equal(d.steps.length, 3);
  // The reviewed figures: +$740.3B on the page, +$1,155.6B matched, +$1,169.0B Penn Wharton.
  assert.equal(Math.round(w.pageValue * 10) / 10, 740.3);
  assert.equal(Math.round(w.matched! * 10) / 10, 1155.6);
  assert.equal(w.published, 1169);
  assert.equal(w.visiblePct!.toFixed(1), "36.7");
  assert.equal(w.matchedPct!.toFixed(1), "1.1");
});

test("the prediction's answer is the step that moves the most dollars, and the reveal says 36.7% becomes 1.1%", () => {
  const { w } = salt();
  assert.equal(w.answer, "values");
  assert.ok(Math.abs(w.answerDollars) > Math.abs(w.gapDollars) * 0.9);
  assert.match(w.question, /^The calculator puts Repeal SALT Cap at \+\$740\.3B/);
  assert.match(w.question, /36\.7% apart/);
  assert.match(w.reveal, /^Values and judgment\./);
  // Penn Wharton scored FY2025-2034 and the check ran on FY2026-2035, so the question is not quite the same.
  assert.match(w.reveal, /Asked .+'s question for FY2026-2035 rather than FY2025-2034, the same calculator gives \+\$1,155\.6B/);
  assert.match(w.reveal, /36\.7% becomes 1\.1% once the calculator takes on the published estimate's terms, all but its years\.$/);
});

test("the reporter sentence names producer, years, both figures and the matched reading", () => {
  const { w, pub } = salt();
  const s = w.reporterSentence;
  assert.match(s, /^The Fiscal Policy Calculator estimates that repealing the cap on the state and local tax \(SALT\) deduction would add \$740\.3B to deficits over FY2026-2035/);
  assert.ok(s.includes(`${pub.source}'s +$1,169.0B`));
  assert.match(s, /\(FY2025-2034, against an extended-TCJA baseline\); asked that question for FY2026-2035, the calculator gives \+\$1,155\.6B, 1\.1% apart/);
  assert.match(s, /the choice of starting law, not a modeling error/);
  assert.doesNotMatch(s, /saves|would cut/);
});

test("the reporter export carries every figure, the steps, the sentence and the dated history", () => {
  const { w, d } = salt();
  const history = [
    { date: "2026-11-17", ref: "2026-11-17-8dc87a05969f", value: 1155.6 },
    { date: "2026-12-07", ref: "2026-12-07-bc62d88445e8", value: 740.3 },
  ];
  const text = workedExport(w, d, { link: "https://x.test/explore/salt-cap-repeal/worked", snapshot: "2026-12-12-c788c515eace", history, site: "https://x.test", presetId: "salt-cap-repeal" });
  for (const piece of ["+$740.3B", "+$1,155.6B", "+$1,169.0B", "36.7%", "1.1%", "terms except its years (FY2026-2035, against an extended-TCJA baseline)", "(FY2025-2034, against an extended-TCJA baseline): +$1,169.0B", w.reporterSentence, "https://x.test/explore/salt-cap-repeal?v=2026-12-07-bc62d88445e8", "not an official score"]) {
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
  assert.equal(workedHrefForRow("repeal_salt_cap"), "/explore/salt-cap-repeal/worked");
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
