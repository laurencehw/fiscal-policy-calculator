import { test } from "node:test";
import assert from "node:assert/strict";
import { budgetAnatomy, preset } from "./data";
import type { PresetOverlayInput } from "./anatomy";
import {
  buildDebtWaterfall,
  computeNiceAxis,
  formatPctPoints,
  PROPOSAL_STEP_LABEL,
  waterfallAriaLabel,
  WINDOW_YEARS,
} from "./waterfall";

test("committed budget-anatomy.json satisfies dollar and % of GDP debt waterfall identities", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const dollars = buildDebtWaterfall(file, "dollars");
  const pctGdp = buildDebtWaterfall(file, "pct_gdp");

  // Window derived from file.first_projected_year.
  assert.equal(dollars.windowStartYear, file.first_projected_year);
  assert.equal(dollars.windowEndYear, file.first_projected_year + WINDOW_YEARS - 1);
  assert.equal(dollars.startStockYear, file.first_projected_year - 1);
  assert.equal(dollars.startLabel, `End of FY${file.first_projected_year - 1}`);
  assert.equal(dollars.endLabel, `End of FY${file.first_projected_year + WINDOW_YEARS - 1}`);
  assert.equal(dollars.years.length, WINDOW_YEARS);

  // Per-year identity: D_t - D_{t-1} = deficit_t + other_means_of_financing_t within $0.05B.
  const byYear = new Map(file.years.map((row) => [row.year, row]));
  for (let yr = dollars.windowStartYear; yr <= dollars.windowEndYear; yr += 1) {
    const prev = byYear.get(yr - 1);
    const curr = byYear.get(yr);
    assert.ok(prev, `missing FY${yr - 1}`);
    assert.ok(curr, `missing FY${yr}`);
    assert.notEqual(curr.other_means_of_financing, null, `FY${yr} missing other_means_of_financing`);
    const debtDiff = curr.debt_held_by_public_end - prev.debt_held_by_public_end;
    const flowSum = curr.deficit + (curr.other_means_of_financing ?? 0);
    assert.ok(
      Math.abs(debtDiff - flowSum) <= 0.05,
      `FY${yr}: debt change ${debtDiff.toFixed(3)} vs deficit + other financing ${flowSum.toFixed(3)}`,
    );
  }

  // Dollar waterfall: flow steps sum to end - start within $1B.
  const dollarFlows = dollars.steps.filter((step) => step.kind === "flow");
  assert.deepEqual(
    dollarFlows.map((step) => step.id),
    ["primary_deficits", "net_interest", "other_financing"],
  );
  const dollarFlowSum = dollarFlows.reduce((sum, step) => sum + step.delta, 0);
  const dollarDebtChange = dollars.endDebtDollars - dollars.startDebtDollars;
  assert.ok(
    Math.abs(dollarFlowSum - dollarDebtChange) <= 1.0,
    `dollar steps sum ${dollarFlowSum.toFixed(3)} vs end - start ${dollarDebtChange.toFixed(3)}`,
  );

  // % of GDP waterfall: steps telescope to end ratio - start ratio within 0.01pp.
  const pctFlows = pctGdp.steps.filter((step) => step.kind === "flow");
  assert.deepEqual(
    pctFlows.map((step) => step.id),
    ["primary_deficits", "net_interest", "other_financing", "growth_dilution"],
  );
  const pctFlowSum = pctFlows.reduce((sum, step) => sum + step.delta, 0);
  const pctRatioChange = pctGdp.endDebtPctGdp - pctGdp.startDebtPctGdp;
  assert.ok(
    Math.abs(pctFlowSum - pctRatioChange) <= 0.01,
    `% of GDP steps sum ${pctFlowSum.toFixed(4)} vs end - start ${pctRatioChange.toFixed(4)}`,
  );

  // Growth dilution is a downward step in the baseline.
  const growthStep = pctFlows.find((step) => step.id === "growth_dilution");
  assert.ok(growthStep);
  assert.ok(growthStep.delta < 0, `expected negative growth dilution, got ${growthStep.delta}`);
  assert.equal(growthStep.label, "Growth in GDP");
  assert.equal(growthStep.dollars, null);

  // Flow steps chain cleanly from start stock to end stock.
  let running = pctGdp.steps[0].end;
  for (const step of pctFlows) {
    assert.ok(Math.abs(step.start - running) < 1e-9, `step ${step.id} start mismatch`);
    running = step.end;
  }
  const endStep = pctGdp.steps[pctGdp.steps.length - 1];
  assert.equal(endStep.id, "end");
  assert.ok(Math.abs(running - endStep.end) <= 0.01);

  // Teaching sentence matches the computed % of GDP figures.
  const expectedSentence = `Net interest adds ${pctGdp.sentenceValues.netInterestPctGdp.toFixed(1)} points of GDP to the debt ratio over the decade; growth in GDP takes away ${pctGdp.sentenceValues.growthDilutionPctGdp.toFixed(1)}.`;
  assert.equal(pctGdp.sentence, expectedSentence);
  assert.equal(dollars.sentence, expectedSentence);

  // Accessible aria-labels include start, end, and step labels.
  const pctAria = waterfallAriaLabel(pctGdp);
  assert.match(pctAria, /End of FY2025|end of FY2025/);
  assert.match(pctAria, /end of FY2035/);
  assert.match(pctAria, /Primary deficits/);
  assert.match(pctAria, /Net interest/);
  assert.match(pctAria, /Other means of financing/);
  assert.match(pctAria, /Growth in GDP/);

  const dollarAria = waterfallAriaLabel(dollars);
  assert.match(dollarAria, /in dollars/);
  assert.match(dollarAria, /Primary deficits/);
  assert.match(dollarAria, /Net interest/);
  assert.doesNotMatch(dollarAria, /Growth in GDP/);
});

test("preset overlay adds exact sum of in-window conventional effects and handles out-of-window presets", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const corpFile = preset("corporate-28pct");
  assert.ok(corpFile, "expected corporate-28pct preset in site_data");

  const corpInput: PresetOverlayInput = {
    id: "corporate-28pct",
    name: "Biden Corporate 28%",
    years: corpFile.conventional.year_by_year.map((row) => ({
      year: row.year,
      effect: row.final_effect,
    })),
  };

  const wfDollars = buildDebtWaterfall(file, "dollars", corpInput);
  const wfPct = buildDebtWaterfall(file, "pct_gdp", corpInput);

  assert.equal(wfDollars.overlay.status, "active");
  assert.equal(wfPct.overlay.status, "active");
  if (wfDollars.overlay.status !== "active" || wfPct.overlay.status !== "active") return;

  const byYear = new Map(file.years.map((row) => [row.year, row]));
  const inWindow = corpInput.years.filter(
    (entry) => entry.year >= wfDollars.windowStartYear && entry.year <= wfDollars.windowEndYear,
  );
  const expectedDollars = inWindow.reduce((sum, entry) => sum + entry.effect, 0);
  const expectedPct = inWindow.reduce(
    (sum, entry) => sum + (entry.effect / byYear.get(entry.year)!.gdp) * 100,
    0,
  );

  // Proposal step sits right before the end column with exact label and values.
  const dollarProposalIndex = wfDollars.steps.findIndex((step) => step.id === "proposal");
  const dollarEndIndex = wfDollars.steps.findIndex((step) => step.id === "end");
  assert.equal(dollarProposalIndex, dollarEndIndex - 1);
  const dollarProposal = wfDollars.steps[dollarProposalIndex];
  assert.equal(dollarProposal.label, PROPOSAL_STEP_LABEL);
  assert.ok(Math.abs(dollarProposal.delta - expectedDollars) < 1e-6);
  assert.ok(wfDollars.endWithProposalStep);
  assert.ok(
    Math.abs(wfDollars.endWithProposalStep.end - (wfDollars.endDebtDollars + expectedDollars)) < 1e-6,
  );

  const pctProposalIndex = wfPct.steps.findIndex((step) => step.id === "proposal");
  const pctEndIndex = wfPct.steps.findIndex((step) => step.id === "end");
  assert.equal(pctProposalIndex, pctEndIndex - 1);
  const pctProposal = wfPct.steps[pctProposalIndex];
  assert.equal(pctProposal.label, PROPOSAL_STEP_LABEL);
  assert.ok(Math.abs(pctProposal.delta - expectedPct) < 1e-6);
  assert.ok(wfPct.endWithProposalStep);
  assert.ok(
    Math.abs(wfPct.endWithProposalStep.end - (wfPct.endDebtPctGdp + expectedPct)) < 1e-6,
  );
  assert.match(waterfallAriaLabel(wfPct), /This proposal \(conventional score/);

  // Preset with only out-of-window years adds no step and produces an explanatory line.
  const outOfWindowPreset: PresetOverlayInput = {
    id: "historical-only",
    name: "Past Proposal",
    years: [
      { year: 2020, effect: 100.0 },
      { year: 2021, effect: 120.0 },
    ],
  };
  const wfOutside = buildDebtWaterfall(file, "pct_gdp", outOfWindowPreset);
  assert.equal(wfOutside.overlay.status, "outside_window");
  assert.equal(
    wfOutside.steps.some((step) => step.id === "proposal"),
    false,
  );
  assert.equal(wfOutside.endWithProposalStep, null);
  if (wfOutside.overlay.status === "outside_window") {
    assert.match(wfOutside.overlay.message, /no scored years inside FY2026-FY2035/);
  }
});

test("waterfall axis and formatting helpers avoid negative zero and cover peak with headroom", () => {
  assert.equal(formatPctPoints(-0.001), "0.0 pp");
  assert.equal(formatPctPoints(21.35), "+21.4 pp");
  assert.equal(formatPctPoints(-41.19), "-41.2 pp");

  const pctAxis = computeNiceAxis(159.6, "pct_gdp");
  assert.equal(pctAxis.ticks[0], 0);
  assert.ok(pctAxis.max > 159.6);
  assert.equal(pctAxis.max, 170);
  assert.deepEqual(pctAxis.ticks, [0, 50, 100, 150]);

  const dollarAxis = computeNiceAxis(53316, "dollars");
  assert.equal(dollarAxis.ticks[0], 0);
  assert.ok(dollarAxis.max > 53316);
});
