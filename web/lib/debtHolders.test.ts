import { test } from "node:test";
import assert from "node:assert/strict";
import type { BudgetAnatomyDebt } from "./anatomy";
import { buildBudgetQuery, parseBudgetParams } from "./budgetUrl";
import { budgetAnatomy } from "./data";
import {
  type BudgetAnatomyDebtHoldersOnDate,
  buildDebtHoldersModel,
  computeDebtStockScale,
  formatDebtAxisTick,
  formatDebtRate,
  formatDebtStockDollars,
  formatIsoDate,
  OTHER_HOLDERS_RESIDUAL_LABEL,
} from "./debtHolders";
import { pct } from "./format";

const RANGE = { first_year: 1962, last_year: 2036 };

const SAMPLE_DEBT: BudgetAnatomyDebt = {
  holders: {
    quarter: "2026 Q1",
    observation_date: "2026-01-01",
    gross: 39065.421,
    held_by_public: 31454.811,
    intragovernmental: 7610.61,
    federal_reserve: 4693.551,
    foreign: 9355.0,
    other_domestic_residual: 17406.26,
    history: [
      {
        quarter: "2025 Q4",
        observation_date: "2025-10-01",
        gross: 38514.009,
        held_by_public: 30870.713,
        intragovernmental: 7643.296,
        federal_reserve: 4528.348,
        foreign: 9269.5,
        other_domestic_residual: 17072.865,
      },
      {
        quarter: "2026 Q1",
        observation_date: "2026-01-01",
        gross: 39065.421,
        held_by_public: 31454.811,
        intragovernmental: 7610.61,
        federal_reserve: 4693.551,
        foreign: 9355.0,
        other_domestic_residual: 17406.26,
      },
    ],
  },
  maturity: {
    record_date: "2026-09-30",
    marketable_held_by_public: {
      bills: 7117.937,
      notes: 16277.939,
      bonds: 5538.54,
      tips: 2172.034,
      frns: 707.947,
      total: 31814.397,
    },
    total_public_debt: {
      held_by_public: 32425.013,
      intragovernmental: 7746.813,
      total: 40171.825,
    },
  },
  rates: {
    record_date: "2026-09-30",
    bills: 3.87,
    notes: 3.383,
    bonds: 3.466,
    tips: 1.149,
    frns: 4.141,
    total_marketable: 3.518,
    total_interest_bearing: 3.531,
  },
  sources: [],
};

test("date, dollar, rate, and shared scale helpers format debt stocks cleanly", () => {
  assert.equal(formatIsoDate("2026-09-30"), "September 30, 2026");
  assert.equal(formatIsoDate("2026-01-01"), "January 1, 2026");
  assert.throws(() => formatIsoDate("2026/09/30"));

  assert.equal(formatDebtStockDollars(39065.421), "$39.07T");
  assert.equal(formatDebtStockDollars(39065.421, { trillions: false }), "$39,065.4B");
  assert.equal(formatDebtStockDollars(707.947), "$707.9B");
  assert.equal(formatDebtStockDollars(-0), "$0.0B");

  assert.equal(formatDebtRate(3.518, 2), "3.52%");
  assert.equal(formatDebtRate(3.518, 3), "3.518%");

  assert.equal(formatDebtAxisTick(0), "$0");
  assert.equal(formatDebtAxisTick(500), "$500B");
  assert.equal(formatDebtAxisTick(10000), "$10T");
  assert.equal(formatDebtAxisTick(2500), "$2.5T");

  const scale = computeDebtStockScale(39065.421);
  assert.equal(scale.max, 50000);
  assert.deepEqual(scale.ticks, [0, 10000, 20000, 30000, 40000, 50000]);
});

test("buildDebtHoldersModel verifies column sums, residual label, dates, and sentences", () => {
  const model = buildDebtHoldersModel(SAMPLE_DEBT);

  assert.equal(model.holdersDateLabel, "End of 2026 Q1");
  assert.equal(model.maturityDateLabel, "September 30, 2026");
  assert.ok(model.scaleMax >= SAMPLE_DEBT.holders.gross);
  assert.ok(model.scaleMax >= SAMPLE_DEBT.maturity.marketable_held_by_public.total);

  // Column 1 sums and residual label.
  assert.ok(Math.abs(model.holdersColumn.publicSegmentsSum - SAMPLE_DEBT.holders.held_by_public) <= 0.01);
  assert.ok(Math.abs(model.holdersColumn.totalSegmentsSum - SAMPLE_DEBT.holders.gross) <= 0.01);
  const residual = model.holdersColumn.segments.find((seg) => seg.id === "other_domestic_residual");
  assert.ok(residual);
  assert.equal(
    residual.label,
    "Other holders (public debt less the Federal Reserve and foreign holdings)",
  );
  assert.equal(residual.label, OTHER_HOLDERS_RESIDUAL_LABEL);

  // Column 2 sums and rates.
  assert.ok(
    Math.abs(model.maturityColumn.segmentsSum - SAMPLE_DEBT.maturity.marketable_held_by_public.total) <=
      0.01,
  );
  assert.equal(model.maturityColumn.segments.length, 5);
  assert.equal(model.maturityColumn.avgRateMarketableFormatted, "3.52%");
  assert.equal(model.maturityColumn.avgRateMarketableExact, "3.518%");

  // Intro notes different sources and dates; summary sentences compute figures from data.
  assert.match(model.introSentences[1], /different sources and dates/);
  assert.equal(
    model.summarySentences[0],
    "At the end of 2026 Q1, the Federal Reserve held 14.9% of debt held by the public and foreign investors held 29.7%.",
  );
  assert.equal(
    model.summarySentences[1],
    "On September 30, 2026, bills were 22.4% of marketable debt held by the public. The average interest rate on marketable debt was 3.52%.",
  );

  // No em-dash or en-dash in any generated string.
  const texts = [
    ...model.introSentences,
    ...model.summarySentences,
    model.residualMethodNote,
    model.mspdContextNote,
    model.sourceNote,
    model.ariaLabel,
    ...model.holdersColumn.segments.map((seg) => seg.label),
    ...model.maturityColumn.segments.map((seg) => seg.tableLabel),
  ];
  for (const text of texts) {
    assert.doesNotMatch(text, /[\u2013\u2014]/);
  }
});

test("committed budget-anatomy.json debt section satisfies column sums, residual label, and sentence numbers", () => {
  const file = budgetAnatomy();
  assert.ok(file && file.debt, "site_data/budget-anatomy.json has no debt section");

  const debt = file.debt as BudgetAnatomyDebt & {
    holders_on_date: BudgetAnatomyDebtHoldersOnDate;
    maturity: BudgetAnatomyDebt["maturity"] & { nonmarketable_held_by_public: number };
  };
  assert.ok(debt.holders_on_date, "debt section has no holders_on_date split");
  const onDate = debt.holders_on_date;
  const model = buildDebtHoldersModel(debt);

  // Both columns describe the same date, and column 1 uses the dated split.
  assert.equal(onDate.record_date, debt.maturity.record_date);
  assert.equal(model.sameDate, true);
  assert.equal(model.holdersDateLabel, formatIsoDate(debt.maturity.record_date));

  // Column 1 sums and positive residual.
  const holderPublicSum = model.holdersColumn.segments
    .filter((seg) => seg.group === "public")
    .reduce((acc, seg) => acc + seg.value, 0);
  const holderTotalSum = model.holdersColumn.segments.reduce((acc, seg) => acc + seg.value, 0);
  assert.ok(Math.abs(holderPublicSum - onDate.held_by_public) <= 0.01);
  assert.ok(Math.abs(holderTotalSum - onDate.gross) <= 0.01);
  assert.ok(onDate.other_domestic_residual > 0);
  assert.ok(onDate.intragovernmental > 0);

  // The subset is never taller than its parent: column 2 (marketable + nonmarketable)
  // equals column 1's debt held by the public on the same date.
  assert.ok(Math.abs(model.maturityColumn.columnTotal - model.holdersColumn.heldByPublic) <= 0.01);
  assert.ok(model.maturityColumn.totalMarketable < model.holdersColumn.heldByPublic);
  assert.ok(model.maturityColumn.nonmarketable);
  assert.ok(model.holderDefinitionNote);

  const residual = model.holdersColumn.segments.find((seg) => seg.id === "other_domestic_residual");
  assert.ok(residual);
  assert.equal(residual.label, OTHER_HOLDERS_RESIDUAL_LABEL);

  // Column 2 sums.
  const mktSum = model.maturityColumn.segments.reduce((acc, seg) => acc + seg.value, 0);
  assert.ok(Math.abs(mktSum - debt.maturity.marketable_held_by_public.total) <= 0.01);

  // Sentences match numbers computed directly from the committed JSON.
  const expectedFedPct = pct((onDate.federal_reserve / onDate.held_by_public) * 100, 1);
  const expectedForeignPct = pct((onDate.foreign / onDate.held_by_public) * 100, 1);
  const expectedBillsPct = pct(
    (debt.maturity.marketable_held_by_public.bills /
      debt.maturity.marketable_held_by_public.total) *
      100,
    1,
  );
  const expectedRate = pct(debt.rates.total_marketable, 2);
  const expectedMaturityDate = formatIsoDate(debt.maturity.record_date);

  assert.equal(
    model.summarySentences[0],
    `On ${expectedMaturityDate}, the Federal Reserve held ${expectedFedPct} of debt held by the public and foreign investors held ${expectedForeignPct}.`,
  );
  assert.equal(
    model.summarySentences[1],
    `On ${expectedMaturityDate}, bills were ${expectedBillsPct} of marketable debt held by the public. The average interest rate on marketable debt was ${expectedRate}.`,
  );

  for (const text of [
    ...model.introSentences,
    ...model.summarySentences,
    model.residualMethodNote,
    model.mspdContextNote,
    model.holderDefinitionNote ?? "",
    model.sourceNote,
    model.ariaLabel,
  ]) {
    assert.doesNotMatch(text, /[\u2013\u2014]/);
  }
});

test("a dated holder split puts both columns on one date with a nonmarketable cap", () => {
  const dated = {
    ...SAMPLE_DEBT,
    holders_on_date: {
      record_date: "2026-09-30",
      gross: 40171.825,
      held_by_public: 32425.013,
      intragovernmental: 7746.813,
      federal_reserve: 4564.161,
      federal_reserve_date: "2026-09-30",
      foreign: 9241.2,
      foreign_month: "2026-09",
      other_domestic_residual: 18619.652,
      foreign_cross_check: [
        { quarter: "2025 Q4", tic_month: "2025-12", tic: 9270.5, fred_fdhbfin: 9269.5 },
        { quarter: "2026 Q1", tic_month: "2026-03", tic: 9352.4, fred_fdhbfin: 9355.0 },
      ],
    },
    maturity: { ...SAMPLE_DEBT.maturity, nonmarketable_held_by_public: 610.616 },
  };
  const model = buildDebtHoldersModel(dated);
  assert.equal(model.sameDate, true);
  assert.equal(model.holdersDateLabel, "September 30, 2026");
  assert.equal(model.maturityColumn.heading, "Debt held by the public by type");
  assert.equal(model.maturityColumn.columnTotalFormatted, "$32.43T");
  assert.equal(model.maturityColumn.nonmarketable?.formatted, "$610.6B");
  assert.equal(
    model.summarySentences[0],
    "On September 30, 2026, the Federal Reserve held 14.1% of debt held by the public and foreign investors held 28.5%.",
  );
  assert.match(model.introSentences[1], /^Both columns show September 30, 2026/);
  assert.match(model.holderDefinitionNote ?? "", /\(TIC\) estimates for the end of September 2026/);
  assert.match(model.holderDefinitionNote ?? "", /For 2025 Q4 and 2026 Q1, TIC's quarter-end totals are within \$2\.6B/);
  assert.match(model.sourceNote, /FRED series TREAST, September 30, 2026/);
  // The old quarterly sample (no dated split) keeps its own wording.
  assert.equal(buildDebtHoldersModel(SAMPLE_DEBT).sameDate, false);
});

test("URL view=holders round-trips cleanly through parseBudgetParams and buildBudgetQuery", () => {
  assert.equal(parseBudgetParams("?view=holders", RANGE).view, "holders");
  assert.equal(buildBudgetQuery({ view: "holders" }), "?view=holders");

  const full = {
    fy: 2026,
    unit: "dollars" as const,
    view: "holders" as const,
    basis: "actual" as const,
    fund: "split" as const,
    presets: ["corporate-28pct"],
  };
  const qs = buildBudgetQuery(full);
  assert.equal(qs, "?fy=2026&unit=dollars&view=holders&basis=actual&fund=split&preset=corporate-28pct");
  assert.deepEqual(parseBudgetParams(qs, RANGE), full);
});
