import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { estimatesFile, preset, presets } from "./data";
import {
  buildIndexEntries,
  entryMatches,
  entryOrganizations,
  estimatesQueryString,
  indexCounts,
  indexCountsSentence,
  orderEntries,
  organizationOptions,
  parseEstimatesQuery,
  reasonOptions,
  sanitizeFilter,
  type IndexEntry,
} from "./estimatesIndex";
import { presetDisplayName, shortLabel } from "./format";
import { REASONS, calculatorLawVintage } from "./houses";
import { checkStage } from "./scoreparts";
import type { PresetEstimates, PublishedEstimate } from "./types";

function sampleRecord(overrides: Partial<PublishedEstimate> = {}): PublishedEstimate {
  return {
    estimate_id: "sample__cbo_2024",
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

function makeEntry(
  overrides: Omit<Partial<IndexEntry>, "estimates" | "organizations"> & {
    presetId: string;
    name: string;
    estimates: PresetEstimates;
  },
): IndexEntry {
  return {
    modelBillions: -1000,
    budgetWindow: "FY2026-2035",
    tierKey: "reconstruction",
    lawVintage: "current_law_pl119_21",
    ...overrides,
    organizations: entryOrganizations(overrides.estimates),
  };
}

function threeEntryFixture(): {
  alpha: IndexEntry;
  beta: IndexEntry;
  gamma: IndexEntry;
  all: IndexEntry[];
} {
  const alpha = makeEntry({
    presetId: "alpha-cut",
    name: "Alpha cut",
    modelBillions: 500,
    budgetWindow: "FY2026-2035",
    lawVintage: "current_law_pl119_21",
    estimates: {
      estimates: [
        sampleRecord({
          estimate_id: "alpha-cut__pwbm_2024",
          estimator: "pwbm",
          estimator_label: "Penn Wharton Budget Model",
          deficit_effect_billions: 480,
          window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
          law_vintage: "pre_pl119_21",
        }),
        sampleRecord({
          estimate_id: "alpha-cut__tf_2026",
          estimator: "tax_foundation",
          estimator_label: "Tax Foundation",
          deficit_effect_billions: 520,
          window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
          law_vintage: "current_law_pl119_21",
        }),
      ],
    },
  });

  const beta = makeEntry({
    presetId: "beta-tariff",
    name: "Beta tariff",
    modelBillions: -1500,
    budgetWindow: "FY2026-2035",
    lawVintage: "current_law_pl119_21",
    estimates: {
      estimates: [
        sampleRecord({
          estimate_id: "beta-tariff__crfb_2025",
          estimator: "crfb",
          estimator_label: "Committee for a Responsible Federal Budget",
          published_date: "2025-04",
          deficit_effect_billions: -1800,
          window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
          law_vintage: "pre_pl119_21",
        }),
        sampleRecord({
          estimate_id: "beta-tariff__tf_2025",
          estimator: "tax_foundation",
          estimator_label: "Tax Foundation",
          published_date: "2025-04",
          deficit_effect_billions: -1500,
          window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
          law_vintage: "current_law_pl119_21",
          divergence_reasons: [
            { code: "scope_bundling", summary: "Includes reciprocal phase-in.", detail: null },
          ],
        }),
        sampleRecord({
          estimate_id: "beta-tariff__tf_2024",
          estimator: "tax_foundation",
          estimator_label: "Tax Foundation",
          published_date: "2024-04",
          deficit_effect_billions: -1400,
          window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
          law_vintage: "pre_pl119_21",
        }),
        sampleRecord({
          estimate_id: "beta-tariff__yale_2025",
          estimator: "yale_budget_lab",
          estimator_label: "Budget Lab at Yale",
          published_date: "2025-04",
          deficit_effect_billions: -1300,
          window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true },
          law_vintage: "current_law_pl119_21",
        }),
      ],
    },
  });

  const gamma = makeEntry({
    presetId: "gamma-corp",
    name: "Gamma corporate",
    modelBillions: -1000,
    budgetWindow: "FY2025-2034",
    tierKey: "fitted",
    lawVintage: "pre_pl119_21",
    estimates: {
      estimates: [
        sampleRecord({
          estimate_id: "gamma-corp__cbo_2024",
          estimator: "cbo",
          estimator_label: "CBO",
          deficit_effect_billions: -1000,
          window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
          law_vintage: "pre_pl119_21",
        }),
        sampleRecord({
          estimate_id: "gamma-corp__pwbm_2024",
          estimator: "pwbm",
          estimator_label: "Penn Wharton Budget Model",
          deficit_effect_billions: -950,
          window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true },
          law_vintage: "pre_pl119_21",
          divergence_reasons: [
            { code: "behavioral_parameter", summary: "Higher elasticity.", detail: null },
          ],
        }),
      ],
    },
  });

  return { alpha, beta, gamma, all: [gamma, alpha, beta] };
}

test("orderEntries, indexCounts, organizationOptions and reasonOptions on a three-entry fixture", () => {
  const { alpha, beta, gamma, all } = threeEntryFixture();

  assert.deepEqual(alpha.organizations, ["pwbm", "tax_foundation"]);
  assert.deepEqual(beta.organizations, ["crfb", "tax_foundation", "yale_budget_lab"]);
  assert.deepEqual(gamma.organizations, ["cbo", "pwbm"]);

  const ordered = orderEntries(all);
  assert.deepEqual(
    ordered.map((entry) => entry.presetId),
    ["beta-tariff", "alpha-cut", "gamma-corp"],
  );

  const counts = indexCounts(all);
  assert.deepEqual(counts, { records: 8, organizations: 5, proposals: 3 });
  assert.equal(
    indexCountsSentence(counts),
    "8 published figures from 5 organizations across 3 proposals.",
  );
  assert.equal(
    indexCountsSentence({ records: 1, organizations: 1, proposals: 1 }),
    "1 published figure from 1 organization across 1 proposal.",
  );

  assert.deepEqual(organizationOptions(all), [
    { code: "yale_budget_lab", label: "Budget Lab at Yale", proposals: 1 },
    { code: "cbo", label: "CBO", proposals: 1 },
    { code: "crfb", label: "Committee for a Responsible Federal Budget", proposals: 1 },
    { code: "pwbm", label: "Penn Wharton Budget Model", proposals: 2 },
    { code: "tax_foundation", label: "Tax Foundation", proposals: 2 },
  ]);

  assert.deepEqual(reasonOptions(all), [
    { code: "window", label: REASONS.window.label, proposals: 2 },
    { code: "law_vintage", label: REASONS.law_vintage.label, proposals: 2 },
    { code: "scope_bundling", label: REASONS.scope_bundling.label, proposals: 1 },
    { code: "behavioral_parameter", label: REASONS.behavioral_parameter.label, proposals: 1 },
  ]);

  assert.deepEqual(buildIndexEntries(null, () => null), []);
  assert.deepEqual(indexCounts([]), { records: 0, organizations: 0, proposals: 0 });
});

test("parseEstimatesQuery and estimatesQueryString round-trip, and sanitizeFilter drops unknown codes", () => {
  const { all } = threeEntryFixture();

  assert.equal(estimatesQueryString({ org: null, reason: null }), "");
  assert.deepEqual(parseEstimatesQuery(""), { org: null, reason: null });

  const cases = [
    { org: "pwbm", reason: null },
    { org: null, reason: "window" },
    { org: "tax_foundation", reason: "scope_bundling" },
  ];
  for (const filter of cases) {
    const qs = estimatesQueryString(filter);
    assert.ok(qs.startsWith("?"));
    assert.deepEqual(parseEstimatesQuery(qs), filter);
  }

  assert.deepEqual(sanitizeFilter({ org: "unknown_org", reason: "window" }, all), {
    org: null,
    reason: "window",
  });
  assert.deepEqual(sanitizeFilter({ org: "pwbm", reason: "baseline_vintage" }, all), {
    org: "pwbm",
    reason: null,
  });
  assert.deepEqual(sanitizeFilter({ org: "nope", reason: "nope" }, all), {
    org: null,
    reason: null,
  });
  assert.deepEqual(sanitizeFilter({ org: "cbo", reason: "behavioral_parameter" }, all), {
    org: "cbo",
    reason: "behavioral_parameter",
  });
});

test("entryMatches handles org only, reason only, both, and neither", () => {
  const { alpha, beta, gamma } = threeEntryFixture();

  // Neither set: every entry matches.
  assert.equal(entryMatches(alpha, { org: null, reason: null }), true);
  assert.equal(entryMatches(beta, { org: null, reason: null }), true);
  assert.equal(entryMatches(gamma, { org: null, reason: null }), true);

  // Org only.
  assert.equal(entryMatches(alpha, { org: "pwbm", reason: null }), true);
  assert.equal(entryMatches(beta, { org: "pwbm", reason: null }), false);
  assert.equal(entryMatches(gamma, { org: "pwbm", reason: null }), true);

  // Reason only.
  assert.equal(entryMatches(alpha, { org: null, reason: "scope_bundling" }), false);
  assert.equal(entryMatches(beta, { org: null, reason: "scope_bundling" }), true);
  assert.equal(entryMatches(gamma, { org: null, reason: "scope_bundling" }), false);

  // Both set: entry must carry both.
  assert.equal(entryMatches(alpha, { org: "pwbm", reason: "window" }), true);
  assert.equal(entryMatches(beta, { org: "pwbm", reason: "window" }), false);
  assert.equal(entryMatches(gamma, { org: "pwbm", reason: "window" }), false);

  // Both set with no matching entry.
  assert.equal(entryMatches(alpha, { org: "cbo", reason: "scope_bundling" }), false);
  assert.equal(entryMatches(beta, { org: "cbo", reason: "scope_bundling" }), false);
  assert.equal(entryMatches(gamma, { org: "cbo", reason: "scope_bundling" }), false);
});

test("committed site_data/estimates.json builds an entry for every preset with records", () => {
  const file = estimatesFile();
  assert.ok(file !== null, "expected committed site_data/estimates.json");

  const infoById = new Map(presets().map((row) => [row.id, row]));
  const entries = buildIndexEntries(file, (presetId) => {
    const presetData = preset(presetId);
    if (!presetData) return null;
    const conventional = presetData.conventional;
    const info = infoById.get(presetId);
    return {
      name: info ? presetDisplayName(info) : shortLabel(conventional.policy_name),
      modelBillions: conventional.ten_year_deficit_impact,
      budgetWindow: conventional.budget_window,
      tierKey: checkStage(conventional.credibility).tierKey,
      lawVintage: calculatorLawVintage(info?.status),
    };
  });

  const nonEmptyPresets = Object.entries(file.presets).filter(([, value]) => value.estimates.length > 0);
  assert.equal(entries.length, nonEmptyPresets.length);
  for (const [presetId] of nonEmptyPresets) {
    const entry = entries.find((item) => item.presetId === presetId);
    assert.ok(entry, `missing index entry for ${presetId}`);
    assert.ok(entry.name.trim().length > 0, `empty name for ${presetId}`);
  }

  const totalRecords = Object.values(file.presets).reduce(
    (sum, item) => sum + item.estimates.length,
    0,
  );
  assert.equal(indexCounts(entries).records, totalRecords);
});

test("estimatesIndex.ts and /estimates page contain no cross-organization statistics or verification claims", () => {
  const webRoot = fileURLToPath(new URL("..", import.meta.url));
  const files = [
    path.join(webRoot, "lib", "estimatesIndex.ts"),
    path.join(webRoot, "app", "estimates", "page.tsx"),
  ];
  const forbidden: { label: string; pattern: RegExp; allowedInPage?: RegExp }[] = [
    { label: "Math.min", pattern: /\bMath\.min\b/ },
    { label: "Math.max", pattern: /\bMath\.max\b/ },
    { label: "spread", pattern: /\bspread\b/i },
    // Mirror auditClaims.test.ts: the page intro states "I do not average or rank them".
    { label: "average", pattern: /\baverage\b/i, allowedInPage: /\bdo not average\b/i },
    { label: "midpoint", pattern: /\bmidpoint\b/i },
    { label: "verified", pattern: /\bverified\b/i },
    { label: "confidence interval", pattern: /\bconfidence intervals?\b/i },
  ];

  const failures: string[] = [];
  for (const file of files) {
    const rel = path.relative(webRoot, file).replace(/\\/g, "/");
    const lines = readFileSync(file, "utf8").split(/\r?\n/);
    lines.forEach((line, index) => {
      for (const rule of forbidden) {
        if (!rule.pattern.test(line)) continue;
        if (rule.allowedInPage && rel === "app/estimates/page.tsx" && rule.allowedInPage.test(line)) {
          continue;
        }
        failures.push(`${rel}:${index + 1}: forbidden "${rule.label}" in "${line.trim()}"`);
      }
    });
  }

  assert.deepEqual(failures, [], `Forbidden wording or calculation found:\n${failures.join("\n")}`);
});
