import { test } from "node:test";
import assert from "node:assert/strict";
import type { BudgetAnatomyDebt } from "./anatomy";
import { buildBudgetQuery, parseBudgetParams } from "./budgetUrl";
import { budgetAnatomy } from "./data";
import {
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

  const debt = file.debt;
  const model = buildDebtHoldersModel(debt);

  // Column 1 sums and positive residual.
  const holderPublicSum = model.holdersColumn.segments
    .filter((seg) => seg.group === "public")
    .reduce((acc, seg) => acc + seg.value, 0);
  const holderTotalSum = model.holdersColumn.segments.reduce((acc, seg) => acc + seg.value, 0);
  assert.ok(Math.abs(holderPublicSum - debt.holders.held_by_public) <= 0.01);
  assert.ok(Math.abs(holderTotalSum - debt.holders.gross) <= 0.01);
  assert.ok(debt.holders.other_domestic_residual > 0);
  assert.ok(debt.holders.intragovernmental > 0);

  const residual = model.holdersColumn.segments.find((seg) => seg.id === "other_domestic_residual");
  assert.ok(residual);
  assert.equal(residual.label, OTHER_HOLDERS_RESIDUAL_LABEL);

  // Column 2 sums.
  const mktSum = model.maturityColumn.segments.reduce((acc, seg) => acc + seg.value, 0);
  assert.ok(Math.abs(mktSum - debt.maturity.marketable_held_by_public.total) <= 0.01);

  // Sentences match numbers computed directly from the committed JSON.
  const expectedFedPct = pct((debt.holders.federal_reserve / debt.holders.held_by_public) * 100, 1);
  const expectedForeignPct = pct((debt.holders.foreign / debt.holders.held_by_public) * 100, 1);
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
    `At the end of ${debt.holders.quarter}, the Federal Reserve held ${expectedFedPct} of debt held by the public and foreign investors held ${expectedForeignPct}.`,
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
    model.sourceNote,
    model.ariaLabel,
  ]) {
    assert.doesNotMatch(text, /[\u2013\u2014]/);
  }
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
