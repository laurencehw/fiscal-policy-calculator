import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildCatalog, preset, presets } from "./data";
import {
  bandLine,
  checkStage,
  checkedExtraNote,
  checkedSentence,
  displayedGapPct,
  hasOther,
  jumpLinks,
  publishedStage,
  windowsDiffer,
  singleFigure,
  updatedPageNote,
  yearRows,
} from "./scoreparts";
import type { Credibility, PresetFile, PresetInfo, ScoreResult } from "./types";

const corp = JSON.parse(readFileSync(new URL("../../site_data/presets/corporate-28pct.json", import.meta.url), "utf8")) as PresetFile;

test("year table columns add across in the deficit convention", () => {
  for (const row of yearRows(corp.conventional, corp.dynamic)) {
    assert.ok(row.dynamic !== null);
    assert.deepEqual(row.lines.map((line) => line.key), ["feedback", "existing", "added"], `FY${row.year}`);
    const sum = row.lines.reduce((total, line) => total + line.value, row.conventional);
    assert.ok(Math.abs(sum - row.dynamic) < 1e-6, `FY${row.year}`);
  }
  // A tax rise lowers output, so revenue feedback adds to the deficit: positive.
  assert.ok(yearRows(corp.conventional, corp.dynamic)[0].lines[0].value > 0);
});

test("the gap sentence names which figure the scorecard error belongs to", () => {
  const cred = corp.conventional.credibility as Credibility;
  const point = corp.conventional.ten_year_deficit_impact;
  assert.ok(Math.abs(displayedGapPct(point, -1410) - 36.2) < 0.05);
  const text = checkedSentence(cred, point, corp.conventional.budget_window);
  assert.doesNotMatch(text, /this estimate is 32\.0% away/);
  assert.match(text, /own years \(calendar 2027-2036\) and terms/);
  assert.match(text, /32\.0% away/);
  assert.match(text, /36\.2% from the published number/);
});

test("when the page figure is the scorecard figure, the short sentence stands", () => {
  const cred = {
    own_row_official_billions: -100,
    own_row_abs_pct_error: 5,
    own_row_tier: "out_of_sample",
    own_row_tier_label: "Out-of-sample prediction",
  } as Credibility;
  assert.equal(
    checkedSentence(cred, -95, "FY2026-2035"),
    "Published score -$100.0B; this estimate is 5.0% away (option check).",
  );
  const fallback = {
    own_row_official_billions: -100,
    own_row_abs_pct_error: 5,
    own_row_tier_label: "Pre-registered",
  } as Credibility;
  assert.equal(
    checkedSentence(fallback, -95, "FY2026-2035"),
    "Published score -$100.0B; this estimate is 5.0% away (pre-registered).",
  );
  const none = { own_row_official_billions: null } as Credibility;
  assert.equal(checkedSentence(none, -95, "FY2026-2035"), "No published score for this exact policy is on file.");
});

test("the gap sentence names both sets of years when the check ran on others than the published score", () => {
  const cred = {
    own_row_official_billions: 1169,
    own_row_model_billions: 1155.6,
    own_row_abs_pct_error: 1.1,
    own_row_tier: "reconstruction",
    own_row_window: "FY2025-2034, against an extended-TCJA baseline",
    own_row_scored_window: "FY2026-2035",
  } as Credibility;
  assert.equal(
    checkedSentence(cred, 740.3, "FY2026-2035"),
    "Published score +$1,169.0B (real-policy check). It covers FY2025-2034, against an extended-TCJA baseline. " +
      "Run on its other terms but for FY2026-2035, the calculator gives +$1,155.6B, 1.1% away from it. " +
      "The figure above is scored on FY2026-2035 against this site's baseline, so it sits 36.7% from the published number.",
  );
  // An archived proposal or a tariff is not measured against the CBO baseline.
  assert.match(
    checkedSentence(cred, 740.3, "FY2026-2035", "pre-2025 law"),
    / The figure above is scored on FY2026-2035 against pre-2025 law, so it sits 36\.7% from the published number\.$/,
  );
  // An export from before the years were recorded claims nothing about them.
  assert.match(
    checkedSentence({ ...cred, own_row_scored_window: undefined }, 740.3, "FY2026-2035"),
    /\. In its check, the calculator gives \+\$1,155\.6B, 1\.1% away from it\. The figure above/,
  );
});

test("a tuned row's gap sentence does not put parentheses inside parentheses", () => {
  const cred = {
    own_row_official_billions: 5100,
    own_row_model_billions: 5049,
    own_row_abs_pct_error: 1,
    own_row_tier: "fitted",
    own_row_tier_label: "Fitted",
  } as Credibility;
  assert.equal(
    checkedSentence(cred, 5049, "FY2026-2035"),
    "Published score +$5,100.0B; this estimate is 1.0% away (tuned to match, not a test).",
  );
});

test("checkedExtraNote keeps only the non-redundant qualifier after the em-dash", () => {
  const cred = {
    own_row_official_billions: -2171.1,
    own_row_caption: "Real-policy check, 36.4% from -$2.17T (Tax Foundation (Fiscal Fact 861)) — no constant is fitted to this figure.",
  } as Credibility;
  assert.equal(checkedExtraNote(cred), "No constant is fitted to this figure.");
  assert.equal(checkedExtraNote({ own_row_official_billions: null, own_row_caption: "x — y" } as Credibility), "");
});

const top45 = JSON.parse(readFileSync(new URL("../../site_data/presets/top-rate-45.json", import.meta.url), "utf8")) as PresetFile;

test("the conventional deficit is minus revenue and the behavioral response (review B6)", () => {
  for (const file of [top45, corp]) {
    const rows = yearRows(file.conventional, file.dynamic);
    assert.equal(hasOther(rows), false);
    for (const row of rows) {
      assert.ok(Math.abs(-(row.revenue + row.behavioral) - row.conventional) < 1e-6, `FY${row.year}`);
    }
  }
  // A rate rise: the response takes some of the static revenue back.
  const first = yearRows(top45.conventional, top45.dynamic)[0];
  assert.ok(first.revenue > 0 && first.behavioral < 0);
});

test("the year table has a revenue column only where there is revenue, and a spending column only where there is spending", () => {
  const rowsOf = (id: string) => {
    const file = JSON.parse(readFileSync(new URL(`../../site_data/presets/${id}.json`, import.meta.url), "utf8")) as PresetFile;
    return yearRows(file.conventional, file.dynamic);
  };
  for (const id of ["ira-clean-energy-extend", "drug-negotiation-expand", "ss-chained-cpi-cola"]) {
    assert.equal(singleFigure(rowsOf(id)), true, id);
  }
  // A cap on what private insurance charges for insulin only loses tax.
  const insulin = rowsOf("insulin-cap-universal");
  assert.equal(hasOther(insulin), false);
  assert.equal(singleFigure(insulin), false);
  // With wider negotiation beside it, Medicare also spends less.
  const drugs = rowsOf("drug-reform-comprehensive");
  assert.equal(hasOther(drugs), true);
  assert.equal(singleFigure(drugs), false);
  assert.ok(drugs.some((row) => row.other < 0 && row.revenue < 0));
  const irs = rowsOf("irs-enforcement-double");
  assert.equal(hasOther(irs), true);
  assert.equal(singleFigure(irs), false);
  assert.ok(irs.some((row) => row.other > 0 && row.revenue > 0));
  for (const id of ["corporate-28pct", "carbon-tax-50", "carbon-tax-25"]) assert.equal(singleFigure(rowsOf(id)), false, id);
  // Nothing at all is not a single figure: a change that starts later keeps its columns.
  assert.equal(singleFigure([]), false);
});

test("rounding in a stored snapshot does not add a column of zeros to the year table", () => {
  const year = (revenue_effect: number, behavioral_offset: number, final_effect: number) =>
    ({ year_by_year: [{ year: 2026, revenue_effect, behavioral_offset, final_effect }] }) as Pick<ScoreResult, "year_by_year">;
  const rounded = year(152.4351, 15.4412, -136.994);
  assert.equal(hasOther(yearRows(rounded, rounded)), false);
  const spends = year(3.2, 0, -1.2);
  assert.equal(yearRows(spends, spends)[0].other.toFixed(4), "2.0000");
});

test("bandLine gives the range and the misses behind it, or the reason there is none, or null", () => {
  const withBand = bandLine({
    uncertainty_low: -252.3,
    uncertainty_high: -210.6,
    outer_low: -321.4,
    outer_high: -141.5,
    n_tier1_rows: 11,
    mean_abs_pct_error: 9,
    max_abs_pct_error: 38.8,
    class_label: "ordinary rate change",
    no_band_reason: "",
  } as Credibility);
  assert.deepEqual(withBand, {
    kind: "range",
    text:
      "Error range: -$252.3B to -$210.6B. The 11 option checks on income tax rate changes missed their published " +
      "scores by 9.0% on average, and the range applies that miss to the figure above. The worst check missed by " +
      "38.8%, which would mean -$321.4B to -$141.5B. This is not a statistical interval.",
  });

  const withheld = bandLine({
    uncertainty_low: null,
    uncertainty_high: null,
    n_tier1_rows: 0,
    class_label: null,
    no_band_reason: "the 4 option checks on income surtaxes cover 2 distinct designs, and I show a range only when there are at least 3",
    no_band_reason_code: "too_few_designs",
    withheld_class: "agi_inclusive_surtax",
    withheld_class_label: "AGI-inclusive surtax",
    withheld_class_rows: 4,
    withheld_class_designs: 2,
  } as Credibility);
  assert.deepEqual(withheld, {
    kind: "withheld",
    text: "No error range: the 4 option checks on income surtaxes cover 2 distinct designs, and I show a range only when there are at least 3.",
    linkText: "See the option checks by kind of policy",
    href: "/audit#by-class",
  });

  const noClass = bandLine({
    uncertainty_low: null,
    uncertainty_high: null,
    n_tier1_rows: 0,
    class_label: null,
    no_band_reason: "none of the option checks is on a tariff",
    no_band_reason_code: "no_class_rows",
    withheld_class: null,
  } as Credibility);
  assert.equal(noClass, null);

  // Older exports lack withheld_class altogether: bandLine stays null.
  const legacyNoBand = bandLine({
    uncertainty_low: null,
    uncertainty_high: null,
    n_tier1_rows: 0,
    class_label: null,
    no_band_reason: "none of the option checks is on the estate tax",
  } as Credibility);
  assert.equal(legacyNoBand, null);
});

test("checkStage formats each benchmark tier and never exposes raw internal tier words", () => {
  const preReg = checkStage({
    own_row_tier: "out_of_sample",
    own_row_abs_pct_error: 1.3024,
    own_row_policy_id: "biden_high_income_tax",
    own_row_window: "FY2025-2034",
    own_row_scored_window: "FY2025-2034",
  } as Credibility);
  assert.deepEqual(preReg, {
    tierKey: "out_of_sample",
    badge: "Option check",
    line: "1.3% from the published score, on that score's own terms.",
    benchHref: "/audit#bench-biden_high_income_tax",
  });

  const recon = checkStage({
    own_row_tier: "reconstruction",
    own_row_abs_pct_error: 29.08,
    own_row_policy_id: "biden_corporate_28",
  } as Credibility);
  assert.deepEqual(recon, {
    tierKey: "reconstruction",
    badge: "Real-policy check",
    line: "29.1% from the published score.",
    benchHref: "/audit#bench-biden_corporate_28",
  });

  // The same years, but the published figure is for a slightly different policy: no claim about terms.
  const apart = checkStage({
    own_row_tier: "reconstruction",
    own_row_abs_pct_error: 8.72,
    own_row_policy_id: "tariffs_in_force",
    own_row_window: "FY2026-2035",
    own_row_scored_window: "FY2026-2035",
    own_row_scope_differs: "The published total also counts the tariffs on drugs.",
  } as Credibility);
  assert.equal(apart.line, "8.7% from the published score. The two do not cover exactly the same policy.");

  const calibrated = checkStage({
    own_row_tier: "fitted",
    own_row_abs_pct_error: 0.4,
    own_row_policy_id: "expand_niit",
  } as Credibility);
  assert.deepEqual(calibrated, {
    tierKey: "fitted",
    badge: "Tuned (not a test)",
    line: "Its number is set from an existing figure.",
    benchHref: "/audit#bench-expand_niit",
  });
  assert.ok(calibrated.line);
  assert.match(calibrated.line, /set from an existing figure/);
  assert.doesNotMatch(calibrated.line, /%/);

  const noRow = checkStage({
    own_row_tier: null,
    own_row_abs_pct_error: null,
    own_row_policy_id: null,
  } as Credibility);
  assert.deepEqual(noRow, {
    tierKey: "none",
    badge: "No benchmark",
    line: null,
    benchHref: null,
  });

  const none = checkStage(null);
  assert.deepEqual(none, {
    tierKey: "none",
    badge: null,
    line: "No benchmark record.",
    benchHref: null,
  });

  for (const stage of [preReg, recon, calibrated, noRow, none]) {
    const shown = [stage.badge, stage.line].filter(Boolean).join(" ");
    assert.doesNotMatch(shown, /\bout[- ]of[- ]sample\b/i, shown);
    assert.doesNotMatch(shown, /\bfitted\b/i, shown);
  }
});

test("years a document does not call fiscal or calendar are read as its check was run", () => {
  const page = "FY2026-2035";
  assert.equal(windowsDiffer({ window: "2026-2035", scoredWindow: "FY2026-2035" }, page), false);
  assert.equal(windowsDiffer({ window: "2026-2035", scoredWindow: "CY2026-2035" }, page), true);
  assert.equal(windowsDiffer({ window: "2026-2035", scoredWindow: null }, page), true);
  assert.equal(windowsDiffer({ window: "CY2026-2035", scoredWindow: "FY2026-2035" }, page), true);
  assert.equal(windowsDiffer({ window: "2027-2036", scoredWindow: "FY2026-2035" }, page), true);
  assert.equal(windowsDiffer({ window: "FY2026–2035" }, page), false);
  assert.equal(windowsDiffer({ window: null }, page), false);
});

test("publishedStage distinguishes published windows, unpublished references and missing scores", () => {
  const pubInfo: Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_source" | "cbo_date"> = {
    cbo_published: true,
    cbo_score: -1347,
    cbo_source: "Treasury",
    cbo_date: "March 2024",
  };
  assert.deepEqual(
    publishedStage(pubInfo, { own_row_window: "FY2025-2034" } as Credibility, "FY2026-2035"),
    {
      kind: "published",
      heading: "Published score",
      figure: "-$1,347.0B",
      date: "March 2024",
      windowLine: "Published for FY2025-2034. The calculator's figure is for FY2026-2035.",
    },
  );
  assert.deepEqual(
    publishedStage(pubInfo, { own_row_window: "FY2026-2035" } as Credibility, "FY2026-2035"),
    {
      kind: "published",
      heading: "Published score",
      figure: "-$1,347.0B",
      date: "March 2024",
      windowLine: null,
    },
  );
  assert.deepEqual(
    publishedStage(pubInfo, { own_row_window: "unstated" } as Credibility, "FY2026-2035"),
    {
      kind: "published",
      heading: "Published score",
      figure: "-$1,347.0B",
      date: "March 2024",
      windowLine: null,
    },
  );
  assert.deepEqual(
    publishedStage(
      { cbo_published: false, cbo_score: -500, cbo_source: "CBO/Estimate", cbo_date: "2023" },
      null,
      "FY2026-2035",
    ),
    {
      kind: "unpublished",
      line: "None. The comparison figure on file is not a published estimate.",
    },
  );
  // An export since 24 December 2026 says why nobody's score checks it.
  assert.deepEqual(
    publishedStage(
      { cbo_published: false, cbo_score: -500, cbo_source: "Reference figure, no published score", cbo_date: null },
      { no_score_reason: "I found no published score of this." } as Credibility,
      "FY2026-2035",
    ),
    { kind: "unpublished", line: "I found no published score of this." },
  );
  assert.deepEqual(
    publishedStage(
      { cbo_published: false, cbo_score: null, cbo_source: null, cbo_date: null },
      null,
      "FY2026-2035",
    ),
    {
      kind: "none",
      line: "None for this exact policy.",
    },
  );
  assert.deepEqual(publishedStage(null, null, "FY2026-2035"), {
    kind: "none",
    line: "None for this exact policy.",
  });
});

test("jumpLinks lists rendered sections in reading order and omits absent ones", () => {
  assert.deepEqual(
    jumpLinks({ working: true, otherEstimates: true, views: true, limitations: true }),
    [
      { label: "Year by year", href: "#year-by-year" },
      { label: "Working", href: "#working" },
      { label: "Other estimates", href: "#other-estimates" },
      { label: "Baseline", href: "#baseline" },
      { label: "Who pays", href: "#who-pays" },
      { label: "Economy", href: "#economy" },
      { label: "Other models", href: "#models" },
      { label: "Limitations", href: "#limitations" },
      { label: "Cite", href: "#cite" },
    ],
  );
  assert.deepEqual(
    jumpLinks({ countries: true, working: true, otherEstimates: false, views: false, limitations: false }).slice(0, 3),
    [
      { label: "Year by year", href: "#year-by-year" },
      { label: "By country", href: "#by-country" },
      { label: "Working", href: "#working" },
    ],
  );
  assert.deepEqual(
    jumpLinks({ parts: true, working: true, otherEstimates: false, views: false, limitations: false }).slice(0, 3),
    [
      { label: "Year by year", href: "#year-by-year" },
      { label: "Part by part", href: "#parts" },
      { label: "Working", href: "#working" },
    ],
  );
  assert.deepEqual(
    jumpLinks({ working: false, otherEstimates: false, views: false, limitations: false }),
    [
      { label: "Year by year", href: "#year-by-year" },
      { label: "Baseline", href: "#baseline" },
      { label: "Cite", href: "#cite" },
    ],
  );
  // The published estimate comes first: why the two differ where that is worked out, and otherwise the check.
  const first = (check: "differ" | "checked" | null) =>
    jumpLinks({ check, working: true, otherEstimates: false, views: true, limitations: true })[0];
  assert.deepEqual(first("differ"), { label: "Why they differ", href: "#why-differ" });
  assert.deepEqual(first("checked"), { label: "The check", href: "#checked" });
  assert.deepEqual(first(null), { label: "Year by year", href: "#year-by-year" });
});

test("preset page renders sections in reading order", () => {
  const pagePath = path.join(fileURLToPath(new URL("..", import.meta.url)), "app", "explore", "[id]", "PresetBody.tsx");
  const source = readFileSync(pagePath, "utf8");
  // The figures, what to do with them and the links to the sections come before any of the sections.
  const markers = [
    'className="headline three"',
    'className="actions"',
    "<SectionNav",
    "<WhyDiffer",
    "<Checked",
    "<ScaleCheck",
    "Year by year",
    "<Working",
    "<HouseStrip",
    "<BaselineChart",
    "<ResultSections",
    'id="limitations"',
    "<CiteBlock",
  ];
  let prev = -1;
  for (const marker of markers) {
    const pos = source.indexOf(marker);
    assert.ok(pos > -1, `missing ${marker} in explore/[id]/PresetBody.tsx`);
    assert.ok(pos > prev, `${marker} appeared before the preceding section`);
    prev = pos;
  }
});

test("real exported presets produce the expected check and published stages", () => {
  const index = presets();

  const top = preset("top-rate-39-6");
  assert.ok(top);
  const topCheck = checkStage(top.conventional.credibility);
  assert.equal(topCheck.badge, "Option check");
  assert.match(topCheck.line ?? "", /\d+\.\d% from the published score, on that score's own terms\./);

  const corpFile = preset("corporate-28pct");
  const corpInfo = index.find((row) => row.id === "corporate-28pct");
  assert.ok(corpFile && corpInfo);
  const corpCheck = checkStage(corpFile.conventional.credibility);
  assert.equal(corpCheck.badge, "Real-policy check");
  const corpPub = publishedStage(corpInfo, corpFile.conventional.credibility, corpFile.conventional.budget_window);
  assert.ok(corpPub.kind === "published");
  assert.match(corpPub.windowLine ?? "", /calendar 2027-2036/);

  const niitFile = preset("niit-expand");
  assert.ok(niitFile);
  const niitCheck = checkStage(niitFile.conventional.credibility);
  assert.equal(niitCheck.badge, "Tuned (not a test)");
  assert.match(niitCheck.line ?? "", /set from an existing figure/);
  assert.doesNotMatch(niitCheck.line ?? "", /%/);

  // The Social Security cap designs were tuned until December 2026. Each now
  // has a real gap from CBO, so none may say its number is set from an existing figure.
  for (const id of ["ss-cap-eliminate", "ss-cap-90pct", "ss-donut-250k"]) {
    const file = preset(id);
    assert.ok(file, id);
    const check = checkStage(file.conventional.credibility);
    assert.equal(check.badge, "Real-policy check", id);
    assert.match(check.line ?? "", /\d+\.\d% from the published score/, id);
  }
});

test("every page with a published score links the document that prints it", () => {
  const rows = new Map(buildCatalog().map((row) => [row.build_id, row]));
  for (const info of presets()) {
    if (info.cbo_published) assert.match(rows.get(info.id)?.source_url ?? "", /^https:\/\//, info.id);
  }
});

test("a source its publisher keeps rewriting says the figure there may be newer", () => {
  const tracker = "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/";
  assert.equal(
    updatedPageNote(tracker, "Tax Foundation (tariff tracker)", "August 2026"),
    "Tax Foundation keeps updating that page, so it may now show a newer figure than this one from August 2026.",
  );
  assert.equal(
    updatedPageNote(tracker, "Tax Foundation", null),
    "Tax Foundation keeps updating that page, so it may now show a newer figure than this one.",
  );
  assert.equal(updatedPageNote("https://www.cbo.gov/budget-options/62994", "CBO", "December 2026"), null);
});
