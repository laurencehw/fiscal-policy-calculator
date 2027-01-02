import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { estimateReasonCodes, preset, presets, publishedEstimates } from "./data";
import {
  BASIS_LABELS,
  LAW_LABELS,
  REASONS,
  basisText,
  calculatorLawVintage,
  estimatesSummary,
  figureText,
  missingComparisonNote,
  plottedRecords,
  reasonsFor,
  recordLabel,
  recordTag,
  statusNote,
  stripLayout,
  tableRows,
  windowYears,
} from "./houses";
import { checkStage, publishedScore } from "./scoreparts";
import type { DivergenceReasonCode, EstimatesFile, PublishedEstimate } from "./types";

function parseCsvLine(line: string): string[] {
  const fields: string[] = [];
  let current = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"') {
        if (line[i + 1] === '"') {
          current += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        current += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      fields.push(current);
      current = "";
    } else {
      current += ch;
    }
  }
  fields.push(current);
  return fields;
}

function readCommentedCsv(url: URL): Record<string, string>[] {
  const lines = readFileSync(url, "utf8")
    .split(/\r?\n/)
    .filter((line) => line.length > 0 && !line.startsWith("#"));
  const header = parseCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const values = parseCsvLine(line);
    const row: Record<string, string> = {};
    header.forEach((key, idx) => {
      row[key] = values[idx] ?? "";
    });
    return row;
  });
}

function sampleRecord(overrides: Partial<PublishedEstimate> = {}): PublishedEstimate {
  return {
    estimate_id: "corporate-28pct__sample_2024",
    estimator: "cbo",
    estimator_label: "CBO",
    publisher_label: null,
    variant_label: null,
    document_title: "Sample Report (2024)",
    published_date: "2024-05",
    window: {
      label: "FY2025-2034",
      start_year: 2025,
      end_year: 2034,
      fiscal_years: true,
    },
    baseline_vintage: null,
    law_vintage: "pre_pl119_21",
    scoring_basis: "conventional",
    deficit_effect_billions: -1000.0,
    deficit_range_billions: null,
    signed_convention: "positive_increases_deficit",
    includes_debt_service: null,
    policy_step: null,
    scope: null,
    scope_notes: null,
    is_scorecard_target: false,
    divergence_reasons: [],
    provenance: {
      url: "https://example.org/report",
      archive_url: null,
      page_or_table: "Table 1",
      verbatim_figure_text: null,
      verification_status: "carried_over",
      verified_at: null,
      verified_by: null,
      carried_from: null,
      repository_verified: null,
      supersedes: null,
    },
    ...overrides,
  };
}

test("REASONS lists the seven closed codes in order and matches site_data/estimates.json", () => {
  const expectedOrder: DivergenceReasonCode[] = [
    "window",
    "baseline_vintage",
    "law_vintage",
    "scope_bundling",
    "behavioral_parameter",
    "dynamic_channel",
    "unit_convention",
  ];
  assert.deepEqual(Object.keys(REASONS), expectedOrder);
  const exported = estimateReasonCodes();
  assert.deepEqual(
    exported,
    expectedOrder.map((code) => ({ code, label: REASONS[code].label })),
  );
});

test("windowYears parses FY, bare, and en-dash forms and rejects garbage", () => {
  assert.deepEqual(windowYears("FY2026-2035"), { start: 2026, end: 2035 });
  assert.deepEqual(windowYears("2026-2035"), { start: 2026, end: 2035 });
  assert.deepEqual(windowYears("FY2026\u20132035"), { start: 2026, end: 2035 });
  assert.deepEqual(windowYears("2026\u20132035"), { start: 2026, end: 2035 });
  for (const bad of ["", "unstated", "ten years", "FY2026", "2035-2026", "FY2026-2035 extra"]) {
    assert.equal(windowYears(bad), null, bad);
  }
});

test("calculatorLawVintage maps pre-2025 presets, current-law presets and tariffs", () => {
  assert.equal(calculatorLawVintage({ pre_2025_law: true }), "pre_pl119_21");
  assert.equal(calculatorLawVintage({ pre_2025_law: false }), "current_law_pl119_21");
  assert.equal(calculatorLawVintage({ pre_2025_law: false, scored_against: "the tariffs in place in 2024" }), null);
  assert.equal(calculatorLawVintage(null), "current_law_pl119_21");
  assert.equal(calculatorLawVintage(undefined), "current_law_pl119_21");
});

test("reasonsFor derives window and law reasons without duplicating curated ones", () => {
  const matching = sampleRecord({
    window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
    law_vintage: "current_law_pl119_21",
  });
  assert.deepEqual(
    reasonsFor(matching, { window: "FY2026-2035", lawVintage: "current_law_pl119_21" }),
    [],
  );

  const pre2025 = sampleRecord({
    divergence_reasons: [
      { code: "scope_bundling", summary: "Includes GILTI changes.", detail: null },
    ],
  });
  const derivedBoth = reasonsFor(pre2025, {
    window: "FY2026-2035",
    lawVintage: "current_law_pl119_21",
  });
  assert.deepEqual(
    derivedBoth.map((r) => [r.code, r.derived]),
    [
      ["scope_bundling", false],
      ["window", true],
      ["law_vintage", true],
    ],
  );
  assert.equal(derivedBoth[1].summary, "Covers FY2025-2034. This calculator covers FY2026-2035.");
  assert.match(derivedBoth[2].summary, /^Scored before the July 2025 tax law/);

  const curatedWindow = sampleRecord({
    divergence_reasons: [
      { code: "window", summary: "Custom window note.", detail: null },
    ],
  });
  const noDuplicate = reasonsFor(curatedWindow, {
    window: "FY2026-2035",
    lawVintage: "current_law_pl119_21",
  });
  assert.deepEqual(
    noDuplicate.map((r) => [r.code, r.derived]),
    [
      ["window", false],
      ["law_vintage", true],
    ],
  );

  assert.deepEqual(
    reasonsFor(sampleRecord(), { window: "FY2025-2034", lawVintage: "pre_pl119_21" }),
    [],
  );

  const post2025 = sampleRecord({
    window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
    law_vintage: "current_law_pl119_21",
  });
  const againstPre = reasonsFor(post2025, {
    window: "FY2026-2035",
    lawVintage: "pre_pl119_21",
  });
  assert.equal(againstPre.length, 1);
  assert.equal(againstPre[0].code, "law_vintage");
  assert.match(againstPre[0].summary, /^Scored after the July 2025 tax law/);

  const extended = reasonsFor(
    sampleRecord({
      window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
      law_vintage: "extended_tcja_pre_2025",
    }),
    { window: "unstated", lawVintage: "current_law_pl119_21" },
  );
  assert.deepEqual(extended.map((r) => r.code), ["law_vintage"]);
  assert.match(extended[0].summary, /assumes the 2017 tax law is extended/);

  const earlier = reasonsFor(
    sampleRecord({
      window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
      law_vintage: "earlier_law",
    }),
    { window: "FY2026-2035", lawVintage: "current_law_pl119_21" },
  );
  assert.equal(earlier[0].summary, "Scored against the law before the 2017 tax act.");
});

test("plottedRecords selects latest document per organization on the committed ledger", () => {
  const corp28 = publishedEstimates("corporate-28pct");
  assert.ok(corp28);
  const plotted28 = plottedRecords(corp28.estimates);
  assert.equal(plotted28.length, 4);
  assert.deepEqual(
    plotted28.map((r) => r.estimator).sort(),
    ["pwbm", "tax_foundation", "tpc", "treasury_ota"],
  );
  for (const rec of plotted28) {
    const dates: string[] = corp28.estimates
      .filter((other) => other.estimator === rec.estimator && other.published_date !== null)
      .map((other) => other.published_date as string);
    const latestDate: string | null = dates.sort().at(-1) ?? null;
    assert.equal(rec.published_date, latestDate, rec.estimate_id);
  }

  const p2 = publishedEstimates("pillar-two-adoption");
  assert.ok(p2);
  const plottedP2 = plottedRecords(p2.estimates);
  assert.equal(plottedP2.length, 2);
  assert.ok(plottedP2.every((r) => r.estimator === "jct"));

  const tariff = publishedEstimates("tariff-reciprocal");
  assert.ok(tariff);
  const plottedTariff = plottedRecords(tariff.estimates);
  assert.equal(plottedTariff.length, 3);
  assert.deepEqual(
    plottedTariff.map((r) => r.estimator).sort(),
    ["crfb", "tax_foundation", "yale_budget_lab"],
  );

  assert.equal(publishedEstimates("estate-repeal"), null);
  assert.equal(publishedEstimates("../manifest"), null);
});

test("no plotted or tabulated figure differs from site_data/estimates.json or rescales per-point yields", () => {
  const rawFile = JSON.parse(
    readFileSync(new URL("../../site_data/estimates.json", import.meta.url), "utf8"),
  ) as EstimatesFile;

  for (const [presetId, rawEntry] of Object.entries(rawFile.presets)) {
    const loaded = publishedEstimates(presetId);
    assert.ok(loaded, presetId);
    const byId = new Map(rawEntry.estimates.map((rec) => [rec.estimate_id, rec]));
    const checked = [
      ...plottedRecords(loaded.estimates),
      ...tableRows(loaded.estimates).map((row) => row.record),
    ];
    for (const rec of checked) {
      const raw = byId.get(rec.estimate_id);
      assert.ok(raw, rec.estimate_id);
      assert.equal(rec.deficit_effect_billions, raw.deficit_effect_billions, rec.estimate_id);
      assert.deepEqual(rec.deficit_range_billions, raw.deficit_range_billions, rec.estimate_id);
    }
  }

  const csvRows = readCommentedCsv(
    new URL("../../fiscal_model/data_files/validation/corporate_rate_scores.csv", import.meta.url),
  );
  // A row that scored the page's own step is a published figure of that reform, so
  // its yield times the step gives the published total back. Every other row's
  // would be a rescaled figure.
  const perPointsFromOtherSteps = (step: number) =>
    csvRows
      .filter((row) => Number(row.rate_change_pp) !== step)
      .map((row) => Number(row.per_point_billions));

  const corp28 = publishedEstimates("corporate-28pct")!;
  for (const rec of [...plottedRecords(corp28.estimates), ...tableRows(corp28.estimates).map((r) => r.record)]) {
    const fig = rec.deficit_effect_billions;
    assert.ok(fig !== null);
    for (const pp of perPointsFromOtherSteps(7)) {
      assert.ok(
        Math.abs(fig - pp * 7.0) > 1e-6,
        `${rec.estimate_id}: ${fig} matched per-point * 7`,
      );
    }
  }

  const corp15 = publishedEstimates("corporate-15pct")!;
  for (const rec of [...plottedRecords(corp15.estimates), ...tableRows(corp15.estimates).map((r) => r.record)]) {
    const fig = rec.deficit_effect_billions;
    assert.ok(fig !== null);
    for (const pp of perPointsFromOtherSteps(-6)) {
      assert.ok(
        Math.abs(fig - pp * -6.0) > 1e-6,
        `${rec.estimate_id}: ${fig} matched per-point * -6`,
      );
    }
  }
});

test("stripLayout positions are monotone in [6, 94] and set zeroLeft only when zero is inside", () => {
  const corp28 = publishedEstimates("corporate-28pct")!;
  const corpModel = preset("corporate-28pct")!.conventional.ten_year_deficit_impact;
  const corpLayout = stripLayout(plottedRecords(corp28.estimates), corpModel);
  assert.equal(corpLayout.zeroLeft, null);
  assert.ok(corpLayout.modelLeft >= 6 && corpLayout.modelLeft <= 94);
  for (let i = 0; i < corpLayout.rows.length; i++) {
    assert.ok(corpLayout.rows[i].left >= 6 && corpLayout.rows[i].left <= 94);
    if (i > 0) assert.ok(corpLayout.rows[i].left >= corpLayout.rows[i - 1].left);
  }

  const p2 = publishedEstimates("pillar-two-adoption")!;
  const p2Model = preset("pillar-two-adoption")!.conventional.ten_year_deficit_impact;
  const p2Layout = stripLayout(plottedRecords(p2.estimates), p2Model);
  const p2Zero = p2Layout.zeroLeft;
  assert.ok(p2Zero !== null);
  assert.ok(p2Zero > 6 && p2Zero < 94);
  assert.ok(p2Layout.rows[0].left < p2Zero && p2Layout.rows[1].left > p2Zero);

  const rangeRec = sampleRecord({
    deficit_effect_billions: null,
    deficit_range_billions: { low: -200, high: 100 },
  });
  const rangeLayout = stripLayout([rangeRec], -50);
  const { rangeLeft, rangeWidth } = rangeLayout.rows[0];
  assert.ok(rangeLeft !== undefined);
  assert.ok(rangeWidth !== undefined);
  assert.ok(rangeWidth > 0);
  assert.ok(rangeLayout.zeroLeft !== null);

  const flat = stripLayout([sampleRecord({ deficit_effect_billions: -100 })], -100);
  assert.equal(flat.rows[0].left, 6);
  assert.equal(flat.modelLeft, 6);
  assert.equal(flat.zeroLeft, null);
});

test("recordTag, statusNote, estimatesSummary, recordLabel, figureText and basisText cover every case", () => {
  const ids = ["a__tf_2024", "a__pwbm_2024"];
  assert.equal(
    recordTag({ estimate_id: "a__cbo", is_scorecard_target: true }, { tierKey: "fitted", calibratedIds: [] }),
    "compared here, not a test",
  );
  assert.equal(
    recordTag({ estimate_id: "a__ota", is_scorecard_target: true }, { tierKey: "reconstruction", calibratedIds: [] }),
    "this calculator's benchmark",
  );
  assert.equal(
    recordTag({ estimate_id: "a__pwbm_2024", is_scorecard_target: false }, { tierKey: "reconstruction", calibratedIds: ids }),
    "used to set the calculator",
  );
  // Another edition from the same organization was not used.
  assert.equal(
    recordTag({ estimate_id: "a__tf_2026", is_scorecard_target: false }, { tierKey: "reconstruction", calibratedIds: ids }),
    "",
  );
  // A benchmark that was also used keeps the benchmark's wording.
  assert.equal(
    recordTag({ estimate_id: "a__tf_2024", is_scorecard_target: true }, { tierKey: "reconstruction", calibratedIds: ids }),
    "this calculator's benchmark",
  );

  const carried = sampleRecord();
  const verified = sampleRecord({
    provenance: { ...sampleRecord().provenance, verification_status: "verified_primary" },
  });
  assert.equal(
    statusNote([carried, carried]),
    "These figures come from this site's earlier records, which they still match. I have not yet re-read them against the source tables.",
  );
  assert.equal(statusNote([verified, verified]), "");
  assert.equal(
    statusNote([carried, verified, verified]),
    "I have not yet re-read 1 of these 3 figures from earlier site records against the source tables. The rest carry the date I read them.",
  );

  assert.equal(
    estimatesSummary([{ estimator: "cbo" }]),
    "1 published figure from 1 organization, shown as published. Nothing is rescaled to this calculator's years.",
  );
  assert.equal(
    estimatesSummary([{ estimator: "jct" }, { estimator: "jct" }]),
    "2 published figures from 1 organization, shown as published. Nothing is rescaled to this calculator's years.",
  );
  assert.equal(
    estimatesSummary([{ estimator: "cbo" }, { estimator: "pwbm" }, { estimator: "cbo" }]),
    "3 published figures from 2 organizations, shown as published. Nothing is rescaled to this calculator's years.",
  );

  assert.equal(recordLabel({ estimator_label: "JCT", variant_label: null }), "JCT");
  assert.equal(
    recordLabel({ estimator_label: "JCT", variant_label: "Scenario 2: rest of the world enacts" }),
    "JCT, Scenario 2: rest of the world enacts",
  );

  assert.equal(figureText({ deficit_effect_billions: -102.6, deficit_range_billions: null }), "-$102.6B");
  assert.equal(
    figureText({ deficit_effect_billions: null, deficit_range_billions: { low: -102.6, high: 56.5 } }),
    "-$102.6B to +$56.5B",
  );

  assert.equal(basisText({ scoring_basis: "conventional", includes_debt_service: true }), "Conventional, with debt service");
  assert.equal(basisText({ scoring_basis: "dynamic_with_interest", includes_debt_service: true }), BASIS_LABELS.dynamic_with_interest);
});

test("a page compared with a figure that waits for my check says so", () => {
  const comparison = { source: "Tax Foundation", billions: 1104.6, window: "calendar 2027-2036" };
  const inTable = { is_scorecard_target: true };
  const other = { is_scorecard_target: false };
  assert.equal(
    missingComparisonNote([other, other], comparison),
    "This page is compared with Tax Foundation's +$1,104.6B for calendar 2027-2036. That figure is not in this table yet, because a figure joins it only after a second check against its source.",
  );
  assert.match(missingComparisonNote([other], { ...comparison, window: null }), /compared with Tax Foundation's \+\$1,104\.6B\. That/);
  assert.equal(missingComparisonNote([other, inTable], comparison), "");
  assert.equal(missingComparisonNote([other], null), "");

  // On the live pages: the table has the page's own comparison, or the page says it does not.
  for (const info of presets()) {
    const entry = publishedEstimates(info.id);
    if (!entry || info.status?.pre_2025_law) continue;
    const pub = publishedScore(info, preset(info.id)!.conventional.credibility);
    if (!pub) continue;
    const note = missingComparisonNote(entry.estimates, pub);
    const listed = entry.estimates.some((rec) => rec.is_scorecard_target);
    assert.equal(note === "", listed, info.id);
    assert.doesNotMatch(note, /[\u2013\u2014]/, info.id);
  }
});

test("generated copy for all committed presets avoids dashes and forbidden phrases", () => {
  const rawFile = JSON.parse(
    readFileSync(new URL("../../site_data/estimates.json", import.meta.url), "utf8"),
  ) as EstimatesFile;
  const index = presets();
  const texts: string[] = [
    ...Object.values(REASONS).flatMap((r) => [r.label, r.definition]),
    ...Object.values(BASIS_LABELS),
    ...Object.values(LAW_LABELS),
  ];

  for (const presetId of Object.keys(rawFile.presets)) {
    const entry = publishedEstimates(presetId)!;
    const file = preset(presetId)!;
    const info = index.find((p) => p.id === presetId);
    const tierKey = checkStage(file.conventional.credibility).tierKey;
    const lawVintage = calculatorLawVintage(info?.status);
    const calcWindow = file.conventional.budget_window;
    const calibratedIds = entry.calibration?.estimate_ids ?? [];

    texts.push(estimatesSummary(entry.estimates), statusNote(entry.estimates));
    for (const rec of entry.estimates) {
      texts.push(
        recordLabel(rec),
        recordTag(rec, { tierKey, calibratedIds }),
        figureText(rec),
        basisText(rec),
        LAW_LABELS[rec.law_vintage],
      );
      for (const reason of reasonsFor(rec, { window: calcWindow, lawVintage })) {
        // Strip copied window labels before checking for dashes.
        const cleanedSummary = reason.summary.replace(rec.window.label, "").replace(calcWindow, "");
        texts.push(reason.label, cleanedSummary);
      }
    }
  }

  for (const line of texts) {
    assert.doesNotMatch(line, /[\u2013\u2014]/, `dash in: ${line}`);
    assert.doesNotMatch(line, /confidence|rescaled to match|adjusted for/i, `forbidden phrase in: ${line}`);
  }
});

test("HouseStrip is a server component with expected heading and tablewrap", () => {
  const componentPath = path.join(
    fileURLToPath(new URL("..", import.meta.url)),
    "components",
    "HouseStrip.tsx",
  );
  const source = readFileSync(componentPath, "utf8");
  assert.ok(source.includes("Among other estimates"));
  assert.ok(source.includes('className="tablewrap"'));
  assert.ok(!source.includes('"use client"'));
  assert.ok(!source.includes("'use client'"));
});
