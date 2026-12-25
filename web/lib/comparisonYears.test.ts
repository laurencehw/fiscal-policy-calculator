import { test } from "node:test";
import assert from "node:assert/strict";
import { comparisonYears, publishedWindow, sameYears, termsOfRun, yearsSentence, yearsText } from "./comparisonYears";
import { preset, presets, scorecardEntries } from "./data";
import { explainDisagreement, disagreementLead } from "./disagreement";
import { gapWords } from "./explore";
import { ownRowErrorLine, publishedScore } from "./scoreparts";
import { checkClause } from "./takeaway";

const PWBM = {
  own_row_window: "FY2025-2034, against an extended-TCJA baseline",
  own_row_scored_window: "FY2026-2035",
};

test("fiscal and calendar years of one span are the same years", () => {
  assert.ok(sameYears("FY2027–2036", "CY2027-2036"));
  assert.ok(sameYears("2026-2035", "FY2026-2035"));
  assert.ok(sameYears("FY2026-2035, against an extended-TCJA baseline", "FY2026-2035"));
  assert.ok(!sameYears("FY2025-2034", "FY2026-2035"));
});

test("a calendar window is spelled out for a reader and still matches its fiscal years", () => {
  assert.equal(yearsText("CY2027-2036"), "calendar 2027-2036");
  assert.equal(yearsText("FY2025-2034, against an extended-TCJA baseline"), "FY2025-2034, against an extended-TCJA baseline");
  assert.equal(yearsText(null), "");
  assert.equal(publishedWindow({ own_row_window: "CY2027-2036" }), "calendar 2027-2036");
  assert.ok(sameYears("calendar 2027-2036", "FY2027-2036"));
});

test("a comparison on other years names both, and one with unknown years claims nothing", () => {
  const apart = comparisonYears(PWBM);
  assert.deepEqual(apart, { published: "FY2025-2034", run: "FY2026-2035", same: false });
  assert.equal(yearsSentence(apart), "The published figure covers FY2025-2034, and the calculator was run on FY2026-2035.");
  const matched = comparisonYears({ own_row_window: "CY2027-2036", own_row_scored_window: "FY2027-2036" });
  assert.equal(matched.same, true);
  assert.equal(yearsSentence(matched), "");
  // Exports before 23 December 2026 do not say which years the check ran on.
  for (const cred of [null, { own_row_window: "FY2025-2034" }, { own_row_window: "unstated", own_row_scored_window: "FY2025-2034" }]) {
    assert.equal(comparisonYears(cred).same, null);
    assert.equal(yearsSentence(comparisonYears(cred)), "");
  }
  assert.equal(publishedWindow({ own_row_window: "unstated" }), "");
});

test("the terms of the run keep the published baseline and swap in the run's own years", () => {
  assert.equal(termsOfRun(PWBM), "FY2026-2035, against an extended-TCJA baseline");
  assert.equal(termsOfRun({ own_row_window: "CY2027-2036", own_row_scored_window: "FY2027-2036" }), "calendar 2027-2036");
  assert.equal(termsOfRun({ own_row_window: null, own_row_scored_window: "FY2025-2034" }), "FY2025-2034");
  assert.equal(termsOfRun({ own_row_window: "FY2025-2034" }), "");
});

test("no proposal page claims the published figure's own years unless the check ran on them", () => {
  const apart: string[] = [];
  for (const info of presets()) {
    const c = preset(info.id)!.conventional;
    const cred = c.credibility;
    const pub = publishedScore(info, cred);
    if (!cred || !pub || cred.own_row_tier === "fitted") continue;
    const years = comparisonYears(cred);
    const d = explainDisagreement({
      pageValue: c.ten_year_deficit_impact,
      pageWindow: c.budget_window,
      pageBaseline: `CBO ${c.baseline_vintage} baseline`,
      cred,
      producer: pub.source,
      miss: null,
    });
    const said = [
      ownRowErrorLine(cred) ?? "",
      checkClause(cred, true, { point: c.ten_year_deficit_impact, window: c.budget_window }),
      gapWords(cred, c.ten_year_deficit_impact, c.budget_window).title ?? "",
      ...(d ? [disagreementLead(d, pub.source), ...d.steps.map((s) => `${s.label} ${s.why}`)] : []),
    ].join("\n");
    if (years.same) {
      assert.doesNotMatch(said, /except its years|rather than (FY|CY)?\d{4}/, info.id);
      continue;
    }
    apart.push(info.id);
    assert.doesNotMatch(said, /(score|estimate|figure)'s own|on matched terms|its years, the law|own years|once the question matches/i, info.id);
    if (years.same === false) assert.ok(said.includes(yearsSentence(years)), `${info.id}: ${said}`);
  }
  assert.ok(apart.includes("ctc-extension") && apart.includes("amt-extend-tcja-relief"), apart.join());
  assert.ok(!apart.includes("corporate-28pct") && !apart.includes("salt-cap-repeal"));
});

test("every benchmark row records the calculator's years", () => {
  for (const row of scorecardEntries()) assert.match(row.scored_window ?? "", /^FY\d{4}-\d{4}$/, row.policy_id);
});
