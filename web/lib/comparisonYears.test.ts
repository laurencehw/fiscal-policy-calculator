import { test } from "node:test";
import assert from "node:assert/strict";
import {
  comparisonYears,
  otherProjection,
  publishedWindow,
  sameYears,
  scopeDiffers,
  scopeSentence,
  termsOfRun,
  yearsSentence,
  yearsText,
} from "./comparisonYears";
import { preset, presets, scorecardEntries } from "./data";
import { explainDisagreement, disagreementLead } from "./disagreement";
import { gapWords } from "./explore";
import { scoredAgainst } from "./lawStatus";
import { checkedSentence, ownRowErrorLine, publishedScore } from "./scoreparts";
import { checkClause } from "./takeaway";
import type { Credibility } from "./types";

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
  // A figure for calendar years, and a run that only has fiscal ones.
  assert.equal(termsOfRun({ own_row_window: "CY2027-2036", own_row_scored_window: "FY2027-2036" }), "FY2027-2036");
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
  // The estate bill's table opens a year before anything happens. The other three documents print no years.
  assert.deepEqual(apart.sort(), [
    "estate-exemption-3-5m",
    "irs-enforcement-double",
    "tariff-auto-25pct",
    "tariff-steel-aluminum-25pct",
  ]);
});

test("a published figure for a slightly different policy is named only where the record says so", () => {
  assert.equal(scopeSentence({ own_row_scope_differs: " The bill did more than cap prices. " }), "The two do not cover exactly the same policy.");
  assert.equal(scopeDiffers({ own_row_scope_differs: " The bill did more than cap prices. " }), "The bill did more than cap prices.");
  // Exports before 27 December 2026 do not carry the field.
  for (const cred of [null, undefined, {}, { own_row_scope_differs: null }, { own_row_scope_differs: " " }]) assert.equal(scopeSentence(cred), "");
});

test("a page whose published figure covers another policy says so and never calls the two a match", () => {
  const found: string[] = [];
  for (const info of presets()) {
    const c = preset(info.id)!.conventional;
    const cred = c.credibility;
    const pub = publishedScore(info, cred);
    if (!cred || !pub || !scopeDiffers(cred)) continue;
    found.push(info.id);
    const point = c.ten_year_deficit_impact;
    const gap = gapWords(cred, point, c.budget_window);
    const beside = {
      line: ownRowErrorLine(cred) ?? "",
      takeaway: checkClause(cred, true, { point, window: c.budget_window, baseline: c.baseline_vintage }),
      box: checkedSentence(cred, point, c.budget_window, null, c.baseline_vintage),
      list: gap.title ?? "",
    };
    for (const [where, text] of Object.entries(beside)) assert.ok(text.includes(scopeSentence(cred)), `${info.id}, ${where}: ${text}`);
    const d = explainDisagreement({
      pageValue: point,
      pageWindow: c.budget_window,
      pageBaseline: `CBO ${c.baseline_vintage} baseline`,
      cred,
      producer: pub.source,
      miss: null,
    });
    assert.ok(d, info.id);
    assert.equal(d.kind, "Related estimate");
    const last = d.steps[d.steps.length - 1];
    assert.ok(last.why.includes(scopeDiffers(cred)), info.id);
    assert.ok(last.sources.includes("values"), info.id);
    // "On this page's own terms" speaks of the page's figure and claims no match.
    const said = [...Object.values(beside), gap.label, disagreementLead(d, pub.source), last.why]
      .join("\n")
      .replace(/on this page's own terms/g, "");
    assert.doesNotMatch(said, /own terms|matched terms|same question|question matches|estimate's terms/i, info.id);
  }
  assert.deepEqual(found.sort(), [
    "amt-extend-tcja-relief",
    "carbon-tax-50",
    "clean-energy-credits-halve",
    "estate-exemption-3-5m",
    "insulin-cap-universal",
    "ira-clean-energy-repeal",
    "stock-buyback-tax-4pct",
    "tariffs-end-added-since-2025",
    "tcja-full-extension",
  ]);
});

test("the Audit table and the pages have the same record of a difference in policy", () => {
  const rows = new Map(scorecardEntries().map((row) => [row.policy_id, row.scope_differs ?? ""]));
  assert.deepEqual(
    [...rows].filter(([, scope]) => scope).map(([id]) => id).sort(),
    [
      "biden_corporate_28",
      "biden_estate_reform",
      "carbon_tax_50",
      "extend_tcja_amt",
      "halve_clean_energy_credits",
      "insulin_private_2022",
      "jct2021_bbba_high_income_surcharge",
      "jct2024_buyback_tax_4pct",
      "pl119_21_qbi_199a",
      "repeal_ira_credits",
      "tariffs_in_force",
      "tcja_full_extension",
    ],
  );
  for (const info of presets()) {
    const cred = preset(info.id)!.conventional.credibility;
    if (cred?.own_row_policy_id) assert.equal(scopeDiffers(cred), rows.get(cred.own_row_policy_id), info.id);
  }
});

test("every benchmark row records the calculator's years", () => {
  // The tariff method works by calendar year, and seven of its ten checks count them as their documents do.
  // Tax Foundation's ten years are calendar years too, so an income tax is set beside its figures on whole tax years,
  // and so are the carbon tax and the clean-energy credits.
  const calendar = (row: { scored_window?: string | null }) => /^CY\d{4}-\d{4}$/.test(row.scored_window ?? "");
  assert.deepEqual(
    scorecardEntries().filter(calendar).map((row) => row.policy_id).sort(),
    [
      "amt_repeal_current_law",
      "auto_tariff_25",
      "carbon_tax_50",
      "ctc_2021_current_law",
      "eitc_childless_2021_indexed",
      "eliminate_mortgage",
      "halve_clean_energy_credits",
      "salt_cap_repeal_current_law",
      "salt_deduction_repeal_current_law",
      "steel_tariff_25",
      "tariffs_60_economies_in_force",
      "tariffs_in_force",
      "tariffs_metals_in_force",
      "tariffs_vehicles_in_force",
      "tf2026_agi_surtax_5_10_12",
      "tf2026_income_tax_limit",
      "tf2026_keep_your_pay_act",
      "trump_universal_10",
    ],
  );
  for (const row of scorecardEntries()) {
    if (!calendar(row)) assert.match(row.scored_window ?? "", /^FY\d{4}-\d{4}$/, row.policy_id);
  }
  assert.equal(comparisonYears({ own_row_scored_window: "CY2026-2035" }).run, "calendar 2026-2035");
});

/** The same policy over the same ten years, on this page's projection and on the older one its check keeps. */
const OLDER = {
  own_row_tier: "reconstruction",
  own_row_official_billions: -1410,
  own_row_model_billions: -958.6,
  own_row_abs_pct_error: 32,
  own_row_window: "CY2027-2036",
  own_row_scored_window: "FY2027-2036",
  own_row_scored_baseline: "February 2026",
} as Credibility;

test("a check's projection is named only where the page is on another one", () => {
  assert.equal(otherProjection(OLDER, "February 2027"), "February 2026");
  assert.equal(otherProjection(OLDER, "February 2026"), "");
  // A score measured against 2024's tariffs, and an export from before the projection was recorded.
  assert.equal(otherProjection(OLDER, null), "");
  assert.equal(otherProjection({ own_row_window: "CY2027-2036" }, "February 2027"), "");
});

test("over the same ten years, the sentences say that the two figures start from different projections", () => {
  assert.equal(
    checkedSentence(OLDER, -991.2, "FY2027-2036", null, "February 2027"),
    "Published score -$1,410.0B (real-policy check). Run on the published estimate's own years (calendar 2027-2036) and terms, the calculator gives -$958.6B, 32.0% away from it. " +
      "That run starts from CBO's February 2026 projection. " +
      "The figure above is scored on FY2027-2036 against this site's baseline, CBO's February 2027 projection, so it sits 29.7% from the published number.",
  );
  // A tariff or an archived proposal does not start from CBO's projection, so neither is named.
  assert.doesNotMatch(checkedSentence(OLDER, -991.2, "FY2027-2036", "pre-2025 law", "February 2027"), /projection/);
  assert.equal(
    checkClause(OLDER, true, { point: -991.2, window: "FY2027-2036", baseline: "February 2027" }),
    "The published score is -$1,410.0B. Run on CBO's February 2026 projection, the calculator is about 32% from it; the figure below, on the February 2027 one, is 30% from it.",
  );
  const d = explainDisagreement({
    pageValue: -991.2,
    pageWindow: "FY2027-2036",
    pageBaseline: "CBO February 2027 baseline",
    pageProjection: "February 2027",
    cred: OLDER,
    producer: "Tax Foundation",
    miss: null,
  })!;
  assert.equal(d.projection, "February 2026");
  assert.match(d.steps[1].why, /provisions\. That run starts from CBO's February 2026 projection, and this page from the February 2027 one\. Which terms/);
});

test("each page names the check's projection exactly where it differs from the page's own", () => {
  for (const info of presets()) {
    const file = preset(info.id)!;
    const c = file.conventional;
    const cred = c.credibility;
    if (!cred || cred.own_row_official_billions === null || cred.own_row_abs_pct_error === null || cred.own_row_range_billions) continue;
    assert.match(cred.own_row_scored_baseline ?? "", /^[A-Z][a-z]+ \d{4}$/, info.id);
    const measured = scoredAgainst(info.status);
    const text = checkedSentence(cred, c.ten_year_deficit_impact, c.budget_window, measured, c.baseline_vintage);
    const named = text.includes(`That run starts from CBO's ${cred.own_row_scored_baseline} projection.`);
    const onItsOwn = / away \(/.test(text);
    assert.equal(named, !measured && !onItsOwn && cred.own_row_scored_baseline !== c.baseline_vintage, info.id);
  }
});
