import { test } from "node:test";
import assert from "node:assert/strict";
import {
  buildYearSankey,
  computeOverlay,
  overlayBandStyleForTier,
  type BudgetAnatomyYear,
  type OverlayBandStyle,
  type PresetOverlayInput,
} from "./anatomy";
import { budgetAnatomy, preset, presets } from "./data";
import { presetDisplayName } from "./format";
import { ownRowEvidenceSentence } from "./scoreparts";
import { FIGURE_TIER_KEYS, type FigureTierKey } from "./tiers";
import type { PresetFile, PresetInfo } from "./types";
import {
  buildDebtWaterfall,
  packageProposalStepLabel,
  PROPOSAL_STEP_LABEL,
  waterfallAriaLabel,
} from "./waterfall";

const HAND_MADE_FY2026: BudgetAnatomyYear = {
  year: 2026,
  projected: true,
  gdp: 30000,
  revenue: {
    individual_income: 2700,
    payroll: 1800,
    corporate_income: 400,
    customs: 400,
    other: 200,
    total: 5500,
  },
  offsetting_receipts: 400,
  mandatory: {
    social_security: 1650,
    medicare: 1250,
    medicaid: 700,
    income_security: 400,
    veterans_and_federal_retirement: 500,
    other: 400,
    total_gross: 4900,
  },
  discretionary: {
    defense: 900,
    nondefense: 1000,
    total: 1900,
  },
  net_interest: 1000,
  outlays_total: 7400,
  deficit: 1900,
  debt_held_by_public_end: 32000,
  other_means_of_financing: 50,
};

test("overlayBandStyleForTier covers every FigureTierKey and missing/unknown values", () => {
  const expected: Record<FigureTierKey, OverlayBandStyle> = {
    fitted: "solid",
    out_of_sample: "dashed",
    sealed: "dashed",
    reconstruction: "hatched",
    none: "hatched",
  };

  for (const key of FIGURE_TIER_KEYS) {
    assert.equal(
      overlayBandStyleForTier(key),
      expected[key],
      `unexpected band style for tier "${key}"`,
    );
  }

  assert.equal(overlayBandStyleForTier(null), "hatched");
  assert.equal(overlayBandStyleForTier(undefined), "hatched");
  assert.equal(overlayBandStyleForTier(""), "hatched");
  assert.equal(overlayBandStyleForTier("unknown_tier"), "hatched");
});

test("ownRowEvidenceSentence reuses scoreparts wording without raw internal tier names or dashes", () => {
  const preReg = ownRowEvidenceSentence({
    own_row_tier: "out_of_sample",
    own_row_tier_label: "Out-of-sample prediction",
    own_row_abs_pct_error: 12.34,
    own_row_window: "FY2025-2034",
    own_row_scored_window: "FY2025-2034",
    evidence_type: "out_of_sample_class_distribution",
  });
  assert.equal(
    preReg,
    "Option check: 12.3% from the published score, on that score's own terms.",
  );

  const sealed = ownRowEvidenceSentence({
    own_row_tier: "sealed",
    own_row_tier_label: "Sealed check",
    own_row_abs_pct_error: 4.56,
    evidence_type: "sealed",
  });
  assert.equal(
    sealed,
    // Sealed rows state no own-row error on preset pages (checkStage), so the overlay does not either.
    "Blind test.",
  );

  const recon = ownRowEvidenceSentence({
    own_row_tier: "reconstruction",
    own_row_tier_label: "Unfitted reconstruction",
    own_row_abs_pct_error: 29.08,
    own_row_window: "FY2022-2031",
    own_row_scored_window: "FY2025-2034",
    evidence_type: "no_out_of_sample_benchmark",
  });
  assert.equal(
    recon,
    "Real-policy check: 29.1% from the published score. The published figure covers FY2022-2031, and the calculator was run on FY2025-2034.",
  );

  const calibrated = ownRowEvidenceSentence({
    own_row_tier: "fitted",
    own_row_tier_label: "Calibrated reference",
    own_row_abs_pct_error: 0.4,
    evidence_type: "out_of_sample_class_distribution",
  });
  assert.equal(calibrated, "Tuned to match (not a test): its number is set from an existing figure.");
  assert.doesNotMatch(calibrated, /%/);

  const noRowWithClass = ownRowEvidenceSentence({
    own_row_tier: null,
    own_row_tier_label: null,
    own_row_abs_pct_error: null,
    evidence_type: "out_of_sample_class_distribution",
  });
  assert.equal(
    noRowWithClass,
    "No published benchmark for this exact policy; its kind of policy has option checks.",
  );

  const noRow = ownRowEvidenceSentence(null);
  assert.equal(noRow, "No published benchmark for this exact policy.");

  for (const line of [preReg, sealed, recon, calibrated, noRowWithClass, noRow]) {
    assert.doesNotMatch(line, /\bout[- ]of[- ]sample\b/i, line);
    assert.doesNotMatch(line, /\bfitted\b/i, line);
    assert.doesNotMatch(line, /[\u2013\u2014]/, line);
  }
});

test("multi-preset Sankey overlay sums hand-made inputs, stacks same-node bands, and lists out-of-window presets", () => {
  const model = buildYearSankey(HAND_MADE_FY2026);

  const corpA: PresetOverlayInput = {
    id: "corporate-28pct",
    name: "Corporate 28%",
    years: [{ year: 2026, effect: -60 }],
    credibility: {
      own_row_tier: "reconstruction",
      own_row_tier_label: "Unfitted reconstruction",
      own_row_abs_pct_error: 29.08,
      evidence_type: "no_out_of_sample_benchmark",
    },
  };
  const topB: PresetOverlayInput = {
    id: "top-rate-39-6",
    name: "Top Rate 39.6%",
    years: [{ year: 2026, effect: -20 }],
    credibility: {
      own_row_tier: "out_of_sample",
      own_row_tier_label: "Out-of-sample prediction",
      own_row_abs_pct_error: 1.3,
      evidence_type: "out_of_sample_class_distribution",
    },
  };
  const topC: PresetOverlayInput = {
    id: "top-rate-45",
    name: "Top Rate 45%",
    years: [{ year: 2026, effect: -40 }],
    credibility: {
      own_row_tier: null,
      own_row_tier_label: null,
      own_row_abs_pct_error: null,
      evidence_type: "no_out_of_sample_benchmark",
    },
  };
  // The id decides the budget line; the tuned label is invented for the test.
  const payrollCalibrated: PresetOverlayInput = {
    id: "ss-cap-90pct",
    name: "Tuned payroll example",
    years: [{ year: 2026, effect: -80 }],
    credibility: {
      own_row_tier: "fitted",
      own_row_tier_label: "Calibrated reference",
      own_row_abs_pct_error: 0,
      evidence_type: "out_of_sample_class_distribution",
    },
  };
  const severalD: PresetOverlayInput = {
    id: "tcja-full-extension",
    name: "TCJA Full Extension",
    years: [{ year: 2026, effect: 300 }],
    credibility: {
      own_row_tier: "fitted",
      own_row_tier_label: "Calibrated reference",
      own_row_abs_pct_error: 0.4,
      evidence_type: "no_out_of_sample_benchmark",
    },
  };
  const oldPreset: PresetOverlayInput = {
    id: "estate-repeal",
    name: "Past Estate Repeal",
    years: [
      { year: 2020, effect: 30 },
      { year: 2021, effect: 35 },
    ],
    credibility: null,
  };

  // Distinct target nodes + summed borrowing band
  const pair = computeOverlay(model, [corpA, topB], "dollars");
  assert.equal(pair.status, "active");
  if (pair.status !== "active") return;
  assert.equal(pair.effect, -80);
  assert.deepEqual(
    pair.nodeBands.map((b) => ({ nodeId: b.nodeId, delta: b.delta, style: b.style })),
    [
      { nodeId: "rev_corporate_income", delta: 60, style: "hatched" },
      { nodeId: "rev_individual_income", delta: 20, style: "dashed" },
      { nodeId: "borrowing", delta: -80, style: "hatched" },
    ],
  );
  assert.match(pair.message, /Together, these 2 proposals lower borrowing by \$80\.0B in FY2026\./);
  assert.equal(
    pair.packageNote,
    "This is the sum of 2 conventional scores, each worked out on its own. It does not adjust for how the policies interact.",
  );

  // Two presets targeting the same node (rev_individual_income) stack as separate bands
  const stacked = computeOverlay(model, [topB, topC], "dollars");
  assert.equal(stacked.status, "active");
  if (stacked.status !== "active") return;
  const indivBands = stacked.nodeBands.filter((b) => b.nodeId === "rev_individual_income");
  assert.deepEqual(
    indivBands.map((b) => ({ presetId: b.presetId, delta: b.delta, style: b.style })),
    [
      { presetId: "top-rate-39-6", delta: 20, style: "dashed" },
      { presetId: "top-rate-45", delta: 40, style: "hatched" },
    ],
  );
  const borrowBand = stacked.nodeBands.find((b) => b.nodeId === "borrowing");
  assert.ok(borrowBand);
  assert.equal(borrowBand.delta, -60);

  // Calibrated + "several" preset: only payroll gets a target band; borrowing is net +220B and solid
  const mixedSeveral = computeOverlay(model, [payrollCalibrated, severalD], "dollars");
  assert.equal(mixedSeveral.status, "active");
  if (mixedSeveral.status !== "active") return;
  assert.deepEqual(
    mixedSeveral.nodeBands.map((b) => ({ nodeId: b.nodeId, delta: b.delta, style: b.style })),
    [
      { nodeId: "rev_payroll", delta: 80, style: "solid" },
      { nodeId: "borrowing", delta: 220, style: "solid" },
    ],
  );
  assert.match(mixedSeveral.message, /span more than one line of the budget/);

  // Out-of-window preset is kept in items as "not in this year's overlay"
  const withOutside = computeOverlay(model, [corpA, oldPreset], "dollars");
  assert.equal(withOutside.status, "active");
  if (withOutside.status !== "active") return;
  assert.equal(withOutside.items.length, 2);
  assert.equal(withOutside.items[0].inWindow, true);
  assert.equal(withOutside.items[1].inWindow, false);
  assert.equal(
    withOutside.items[1].outsideWindowNote,
    "not in this year's overlay (score covers FY2020-FY2021)",
  );

  // All presets outside selected year
  const allOutside = computeOverlay(model, [oldPreset, { ...oldPreset, id: "salt-cap-repeal" }], "dollars");
  assert.equal(allOutside.status, "outside_window");
  if (allOutside.status !== "outside_window") return;
  assert.equal(allOutside.items.length, 2);
  for (const item of allOutside.items) {
    assert.match(item.outsideWindowNote ?? "", /not in this year's overlay/);
  }
});

test("committed corporate-28pct + top-rate-39-6 overlay and waterfall match exact exported JSON sums for FY2026", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const index = presets();
  const corpInfo = index.find((row) => row.id === "corporate-28pct");
  const topInfo = index.find((row) => row.id === "top-rate-39-6");
  const corpFile = preset("corporate-28pct");
  const topFile = preset("top-rate-39-6");
  if (!corpInfo || !topInfo || !corpFile || !topFile) {
    assert.fail("expected corporate-28pct and top-rate-39-6 in site_data");
  }

  const toInput = (info: PresetInfo, data: PresetFile): PresetOverlayInput => {
    const cred = data.conventional.credibility;
    return {
      id: info.id,
      name: presetDisplayName(info),
      years: data.conventional.year_by_year.map((row) => ({
        year: row.year,
        effect: row.final_effect,
      })),
      credibility: cred
        ? {
            own_row_tier: cred.own_row_tier,
            own_row_tier_label: cred.own_row_tier_label,
            own_row_abs_pct_error: cred.own_row_abs_pct_error,
            own_row_window: cred.own_row_window,
            own_row_scored_window: cred.own_row_scored_window,
            evidence_type: cred.evidence_type,
          }
        : null,
    };
  };

  const corpInput = toInput(corpInfo, corpFile);
  const topInput = toInput(topInfo, topFile);

  const fy2026Row = file.years.find((row) => row.year === 2026);
  assert.ok(fy2026Row);
  const sankeyModel = buildYearSankey(fy2026Row);

  // Single preset: corporate-28pct
  const single = computeOverlay(sankeyModel, [corpInput], "dollars");
  assert.equal(single.status, "active");
  if (single.status !== "active") return;
  const corp2026 = corpFile.conventional.year_by_year.find((r) => r.year === 2026)!.final_effect;
  assert.ok(Math.abs(single.effect - corp2026) < 1e-9);
  assert.equal(single.items[0].style, "hatched");
  assert.equal(
    single.evidenceLine,
    "Real-policy check: 32.0% from the published score, on that score's own terms.",
  );

  // Combined presets: corporate-28pct + top-rate-39-6
  const combined = computeOverlay(sankeyModel, [corpInput, topInput], "dollars");
  assert.equal(combined.status, "active");
  if (combined.status !== "active") return;

  const top2026 = topFile.conventional.year_by_year.find((r) => r.year === 2026)!.final_effect;
  const expectedSum2026 = corp2026 + top2026;
  assert.ok(Math.abs(combined.effect - expectedSum2026) < 1e-9);

  const corpBand = combined.nodeBands.find((b) => b.nodeId === "rev_corporate_income");
  const indivBand = combined.nodeBands.find((b) => b.nodeId === "rev_individual_income");
  const borrowBand = combined.nodeBands.find((b) => b.nodeId === "borrowing");
  assert.ok(corpBand);
  assert.ok(indivBand);
  assert.ok(borrowBand);
  assert.ok(Math.abs(corpBand.delta - -corp2026) < 1e-9);
  assert.equal(corpBand.style, "hatched");
  assert.ok(Math.abs(indivBand.delta - -top2026) < 1e-9);
  assert.equal(indivBand.style, "dashed");
  assert.ok(Math.abs(borrowBand.delta - expectedSum2026) < 1e-9);
  assert.equal(borrowBand.style, "hatched");

  assert.equal(combined.items.length, 2);
  assert.equal(
    combined.items[0].evidenceSentence,
    "Real-policy check: 32.0% from the published score, on that score's own terms.",
  );
  assert.equal(
    combined.items[1].evidenceSentence,
    "Option check: 40.0% from the published score, on that score's own terms.",
  );
  assert.doesNotMatch(combined.message, /[\u2013\u2014]/);
  assert.doesNotMatch(combined.packageNote ?? "", /[\u2013\u2014]/);

  // Waterfall: single preset keeps original label; two presets sum ten-year conventional effects
  const wfSingle = buildDebtWaterfall(file, "pct_gdp", [corpInput]);
  const wfSingleStep = wfSingle.steps.find((s) => s.id === "proposal");
  assert.ok(wfSingleStep);
  assert.equal(wfSingleStep.label, PROPOSAL_STEP_LABEL);

  const wfBothDollars = buildDebtWaterfall(file, "dollars", [corpInput, topInput]);
  const wfBothPct = buildDebtWaterfall(file, "pct_gdp", [corpInput, topInput]);
  assert.equal(wfBothDollars.overlay.status, "active");
  assert.equal(wfBothPct.overlay.status, "active");
  if (wfBothDollars.overlay.status !== "active" || wfBothPct.overlay.status !== "active") return;

  const byYear = new Map(file.years.map((row) => [row.year, row]));
  const inWindowRows = [...corpInput.years, ...topInput.years].filter(
    (entry) =>
      entry.year >= wfBothDollars.windowStartYear && entry.year <= wfBothDollars.windowEndYear,
  );
  const expectedTenYrDollars = inWindowRows.reduce((sum, entry) => sum + entry.effect, 0);
  const expectedTenYrPct = inWindowRows.reduce(
    (sum, entry) => sum + (entry.effect / byYear.get(entry.year)!.gdp) * 100,
    0,
  );

  assert.ok(Math.abs(wfBothDollars.overlay.totalDollars - expectedTenYrDollars) < 1e-6);
  assert.ok(Math.abs(wfBothPct.overlay.totalPctGdp - expectedTenYrPct) < 1e-6);
  assert.ok(
    Math.abs(
      wfBothDollars.overlay.endWithProposalDollars -
        (wfBothDollars.endDebtDollars + expectedTenYrDollars),
    ) < 1e-6,
  );
  assert.ok(
    Math.abs(
      wfBothPct.overlay.endWithProposalPctGdp - (wfBothPct.endDebtPctGdp + expectedTenYrPct),
    ) < 1e-6,
  );

  const multiStep = wfBothPct.steps.find((s) => s.id === "proposal");
  assert.ok(multiStep);
  assert.equal(multiStep.label, packageProposalStepLabel(2));
  assert.match(waterfallAriaLabel(wfBothPct), /Sum of 2 conventional scores \(without interactions or the change in interest costs\)/);
  assert.doesNotMatch(wfBothPct.overlay.message, /[\u2013\u2014]/);
  assert.doesNotMatch(wfBothDollars.overlay.message, /[\u2013\u2014]/);
});
