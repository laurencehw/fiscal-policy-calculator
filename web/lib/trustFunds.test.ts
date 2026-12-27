import { test } from "node:test";
import assert from "node:assert/strict";
import {
  formatBudgetDollars,
  type BudgetAnatomyActual,
  type BudgetAnatomyTrustFunds,
  type BudgetAnatomyTrustFundsYear,
  type BudgetAnatomyYear,
} from "./anatomy";
import { budgetAnatomy } from "./data";
import {
  buildOasiOutflowSentence,
  buildTrustFundsSplitModel,
  buildTrustFundsSummarySentence,
  formatSignedTrustDollars,
  formatTrustAxisTick,
  formatTrustBalanceStock,
  NOT_REPORTED_TEXT,
  resolveTrustFundsCoverage,
  TREASURY_BASIS_DIFF_NOTE,
  TREASURY_BASIS_DIFF_THRESHOLD,
} from "./trustFunds";

const SAMPLE_FY2026_TF: BudgetAnatomyTrustFundsYear = {
  year: 2026,
  funds: [
    {
      name: "Federal Old-Age and Survivors Insurance",
      receipts: 1284.047,
      outlays: 1504.618,
      surplus: -220.571,
      end_balance: 2180.424,
    },
    {
      name: "Federal Disability Insurance",
      receipts: 208.156,
      outlays: 162.85,
      surplus: 45.306,
      end_balance: 260.637,
    },
    {
      name: "Federal Hospital Insurance",
      receipts: 488.096,
      outlays: 470.774,
      surplus: 17.322,
      end_balance: 267.475,
    },
    {
      name: "Federal Supplementary Medical Insurance",
      receipts: 842.738,
      outlays: 816.646,
      surplus: 26.092,
      end_balance: 176.529,
    },
    {
      name: "Highways",
      receipts: 50.925,
      outlays: 74.323,
      surplus: -23.398,
      end_balance: 43.997,
    },
  ],
  all_trust: {
    receipts: 3491.964,
    outlays: 3378.894,
    surplus: 113.07,
    end_balance: 6521.221,
  },
  interfund: 1597.735,
  trust_net: {
    receipts: 1894.229,
    outlays: 1781.159,
    surplus: 113.07,
  },
  federal_net: {
    receipts: 3509.097,
    outlays: 5614.641,
    surplus: -2105.543,
  },
  federal_interfund: 1.481,
  unified: {
    receipts: 5403.327,
    outlays: 7395.8,
    surplus: -1992.473,
  },
};

const SAMPLE_FY2020_TF: BudgetAnatomyTrustFundsYear = {
  year: 2020,
  funds: [
    {
      name: "Federal Old-Age and Survivors Insurance",
      receipts: 955.597,
      outlays: 948.809,
      surplus: 6.788,
      end_balance: 2811.213,
    },
    {
      name: "Federal Disability Insurance",
      receipts: 147.489,
      outlays: 146.834,
      surplus: 0.655,
      end_balance: 97.209,
    },
    {
      name: "Federal Hospital Insurance",
      receipts: 347.874,
      outlays: 412.407,
      surplus: -64.533,
      end_balance: null,
    },
    {
      name: "Federal Supplementary Medical Insurance",
      receipts: 496.734,
      outlays: 511.878,
      surplus: -15.144,
      end_balance: 87.477,
    },
    {
      name: "Highways",
      receipts: 42.961,
      outlays: 58.047,
      surplus: -15.086,
      end_balance: 12.081,
    },
  ],
  all_trust: {
    receipts: 2462.071,
    outlays: 2514.095,
    surplus: -52.024,
    end_balance: 5226.239,
  },
  interfund: 1091.657,
  trust_net: {
    receipts: 1370.414,
    outlays: 1422.438,
    surplus: -52.024,
  },
  federal_net: {
    receipts: 2049.541,
    outlays: 5129.434,
    surplus: -3079.893,
  },
  federal_interfund: 0.964,
  unified: {
    receipts: 3419.955,
    outlays: 6551.872,
    surplus: -3131.917,
  },
};

const SAMPLE_TRUST_FUNDS: BudgetAnatomyTrustFunds = {
  source: {
    publisher: "U.S. Treasury, Monthly Treasury Statement, Table 8",
    files: [
      "sources/trust_funds/mts_table_8_2020-09-30.json",
      "sources/trust_funds/mts_table_8_2026-09-30.json",
    ],
  },
  first_year: 2015,
  last_year: 2026,
  years: [SAMPLE_FY2020_TF, SAMPLE_FY2026_TF],
};

const SAMPLE_FY2026_ROW: BudgetAnatomyYear = {
  year: 2026,
  projected: true,
  gdp: 31902.6,
  revenue: {
    individual_income: 2751.291,
    payroll: 1825.573,
    corporate_income: 403.979,
    customs: 418.388,
    other: 196.685,
    total: 5595.916,
  },
  offsetting_receipts: 412.416,
  mandatory: {
    social_security: 1665.942,
    medicare: 1286.868,
    medicaid: 707.865,
    income_security: 389.09,
    veterans_and_federal_retirement: 519.185,
    other: 372.805,
    total_gross: 4941.755,
  },
  discretionary: {
    defense: 884.513,
    nondefense: 995.791,
    total: 1880.304,
  },
  net_interest: 1038.976,
  outlays_total: 7448.619,
  deficit: 1852.703,
  debt_held_by_public_end: 32095.165,
  other_means_of_financing: 70.06,
};

const SAMPLE_FY2026_ACTUAL: BudgetAnatomyActual = {
  year: 2026,
  label: "Actual (Treasury, September 2026 MTS)",
  source: {
    publisher: "U.S. Treasury, Monthly Treasury Statement",
    record_date: "2026-09-30",
    files: [],
  },
  revenue: {
    individual_income: 2845.527,
    payroll: 1811.795,
    corporate_income: 381.415,
    customs: 173.219,
    other: 191.372,
    total: 5403.327,
  },
  customs_gross: 317.804,
  customs_refunds: 144.586,
  customs_refunds_prior_year: 7.492,
  outlays: {
    social_security_function: 1667.097,
    net_interest_function: 1051.754,
    total: 7395.8,
  },
  deficit: 1992.473,
};

const SAMPLE_FY2020_ROW: BudgetAnatomyYear = {
  ...SAMPLE_FY2026_ROW,
  year: 2020,
  projected: false,
  gdp: 21336.9,
  revenue: {
    ...SAMPLE_FY2026_ROW.revenue,
    total: 3421.164,
  },
  outlays_total: 6553.62,
  deficit: 3132.456,
};

test("resolveTrustFundsCoverage gates years outside coverage and formats the explanation sentence from data", () => {
  const inside = resolveTrustFundsCoverage(SAMPLE_TRUST_FUNDS, 2026);
  assert.equal(inside.available, true);
  assert.equal(inside.yearRecord?.year, 2026);
  assert.equal(inside.disabledMessage, null);

  const before = resolveTrustFundsCoverage(SAMPLE_TRUST_FUNDS, 2014);
  assert.equal(before.available, false);
  assert.equal(before.yearRecord, null);
  assert.equal(
    before.disabledMessage,
    "Treasury's trust fund table on this site covers FY2015 to FY2026.",
  );

  const after = resolveTrustFundsCoverage(SAMPLE_TRUST_FUNDS, 2027);
  assert.equal(after.available, false);
  assert.equal(
    after.disabledMessage,
    "Treasury's trust fund table on this site covers FY2015 to FY2026.",
  );

  const missing = resolveTrustFundsCoverage(undefined, 2026);
  assert.equal(missing.available, false);
  assert.equal(missing.disabledMessage, null);
});

test("buildTrustFundsSplitModel checks identities, sentences, basis notes, and nullable balances", () => {
  const fy26Baseline = buildTrustFundsSplitModel({
    trustFunds: SAMPLE_TRUST_FUNDS,
    yearRecord: SAMPLE_FY2026_TF,
    sankeyRow: SAMPLE_FY2026_ROW,
    sankeyBasis: "baseline",
    sankeyActual: SAMPLE_FY2026_ACTUAL,
    vintageLabel: "CBO, February 2026",
  });

  // Panel model identities.
  assert.ok(
    Math.abs(fy26Baseline.federal.receipts + fy26Baseline.trust.receipts - fy26Baseline.unified.receipts) <=
      0.01,
  );
  assert.ok(
    Math.abs(fy26Baseline.federal.outlays + fy26Baseline.trust.outlays - fy26Baseline.unified.outlays) <=
      0.01,
  );
  assert.ok(
    Math.abs(fy26Baseline.federal.surplus + fy26Baseline.trust.surplus - fy26Baseline.unified.surplus) <=
      0.01,
  );
  assert.ok(
    Math.abs(fy26Baseline.allTrust.receipts - fy26Baseline.interfund - fy26Baseline.trust.receipts) <=
      0.01,
  );
  assert.ok(
    Math.abs(fy26Baseline.allTrust.outlays - fy26Baseline.interfund - fy26Baseline.trust.outlays) <=
      0.01,
  );

  // Projected year badge and context note.
  assert.equal(fy26Baseline.heading, "Trust funds and federal funds, FY2026");
  assert.equal(fy26Baseline.headingBadge, "Actual, from Treasury");
  assert.equal(fy26Baseline.showTreasuryBasisNote, false);
  assert.equal(
    fy26Baseline.projectionContextNote,
    "This split uses Treasury's actual figures, while the chart above shows the February 2026 projection.",
  );

  // FY2026 sentences (trust surplus + OASI deficit).
  assert.equal(
    fy26Baseline.summarySentence,
    "In FY2026, federal funds ran a deficit of $2.11T and trust funds a surplus of $113.1B; together they make the unified deficit of $1.99T.",
  );
  assert.equal(
    fy26Baseline.oasiSentence,
    "Federal Old-Age and Survivors Insurance paid out $220.6B more than it took in.",
  );

  // FY2026 on actual basis: matches actuals exactly, no projection context note and no basis diff note.
  const fy26Actual = buildTrustFundsSplitModel({
    trustFunds: SAMPLE_TRUST_FUNDS,
    yearRecord: SAMPLE_FY2026_TF,
    sankeyRow: SAMPLE_FY2026_ROW,
    sankeyBasis: "actual",
    sankeyActual: SAMPLE_FY2026_ACTUAL,
    vintageLabel: "CBO, February 2026",
  });
  assert.equal(fy26Actual.showTreasuryBasisNote, false);
  assert.equal(fy26Actual.projectionContextNote, null);

  // FY2020: historical year with >0.5B gap vs CBO, trust deficit, OASI surplus (no OASI outflow sentence), null HI balance.
  const fy20 = buildTrustFundsSplitModel({
    trustFunds: SAMPLE_TRUST_FUNDS,
    yearRecord: SAMPLE_FY2020_TF,
    sankeyRow: SAMPLE_FY2020_ROW,
    sankeyBasis: "baseline",
    vintageLabel: "CBO, February 2026",
  });
  assert.equal(fy20.headingBadge, "Per year, FY2020");
  assert.equal(fy20.showTreasuryBasisNote, true);
  assert.equal(fy20.treasuryBasisNote, TREASURY_BASIS_DIFF_NOTE);
  assert.equal(fy20.projectionContextNote, null);
  assert.equal(
    fy20.summarySentence,
    "In FY2020, federal funds ran a deficit of $3.08T and trust funds a deficit of $52.0B; together they make the unified deficit of $3.13T.",
  );
  assert.equal(fy20.oasiSentence, null);
  assert.equal(formatTrustBalanceStock(fy20.funds[2].end_balance), NOT_REPORTED_TEXT);
  assert.equal(formatTrustBalanceStock(fy20.funds[0].end_balance), "$2,811.2B");
  assert.equal(formatSignedTrustDollars(-220.571), "-$220.6B");
  assert.equal(formatSignedTrustDollars(45.306), "+$45.3B");
  assert.equal(formatSignedTrustDollars(-0.01), "$0.0B");
  assert.equal(formatTrustAxisTick(0), "$0");
  assert.equal(formatTrustAxisTick(2000), "$2T");
  assert.equal(formatTrustAxisTick(500), "$500B");

  // No em-dash or en-dash in any generated string.
  for (const model of [fy26Baseline, fy26Actual, fy20]) {
    for (const text of [
      model.heading,
      model.headingBadge,
      model.flowTag,
      model.summarySentence,
      model.oasiSentence ?? "",
      model.treasuryBasisNote ?? "",
      model.projectionContextNote ?? "",
      model.ariaLabel,
    ]) {
      assert.doesNotMatch(text, /[\u2013\u2014]/);
    }
  }
});

test("committed budget-anatomy.json trust_funds satisfy identities, coverage gating, and sentence numbers", () => {
  const file = budgetAnatomy();
  assert.ok(
    file && file.trust_funds && file.trust_funds.years.length > 0,
    "site_data/budget-anatomy.json has no trust_funds",
  );
  const tf = file.trust_funds;

  // Coverage gating at boundaries.
  assert.equal(resolveTrustFundsCoverage(tf, tf.first_year - 1).available, false);
  assert.equal(
    resolveTrustFundsCoverage(tf, tf.first_year - 1).disabledMessage,
    `Treasury's trust fund table on this site covers FY${tf.first_year} to FY${tf.last_year}.`,
  );
  assert.equal(resolveTrustFundsCoverage(tf, tf.first_year).available, true);
  assert.equal(resolveTrustFundsCoverage(tf, tf.last_year).available, true);
  assert.equal(resolveTrustFundsCoverage(tf, tf.last_year + 1).available, false);

  const rowByYear = new Map(file.years.map((row) => [row.year, row]));
  const actualByYear = new Map((file.actuals ?? []).map((row) => [row.year, row]));

  for (const yearRecord of tf.years) {
    const sankeyRow = rowByYear.get(yearRecord.year);
    assert.ok(sankeyRow, `missing baseline row for trust_funds year FY${yearRecord.year}`);
    const actual = actualByYear.get(yearRecord.year) ?? null;

    const model = buildTrustFundsSplitModel({
      trustFunds: tf,
      yearRecord,
      sankeyRow,
      sankeyBasis: actual ? "actual" : "baseline",
      sankeyActual: actual,
      vintageLabel: file.source.vintage_label,
    });

    // Accounting identities on the panel model.
    assert.ok(
      Math.abs(model.federal.receipts + model.trust.receipts - model.unified.receipts) <= 0.01,
      `FY${yearRecord.year}: federal + trust receipts != unified`,
    );
    assert.ok(
      Math.abs(model.federal.outlays + model.trust.outlays - model.unified.outlays) <= 0.01,
      `FY${yearRecord.year}: federal + trust outlays != unified`,
    );
    assert.ok(
      Math.abs(model.federal.surplus + model.trust.surplus - model.unified.surplus) <= 0.01,
      `FY${yearRecord.year}: federal + trust surplus != unified`,
    );
    assert.ok(
      Math.abs(model.allTrust.receipts - model.interfund - model.trust.receipts) <= 0.01,
      `FY${yearRecord.year}: all_trust - interfund receipts != trust_net`,
    );
    assert.ok(
      Math.abs(model.allTrust.outlays - model.interfund - model.trust.outlays) <= 0.01,
      `FY${yearRecord.year}: all_trust - interfund outlays != trust_net`,
    );

    // Sentence numbers equal direct computation from the committed JSON.
    const summary = buildTrustFundsSummarySentence(yearRecord);
    assert.equal(model.summarySentence, summary);
    assert.ok(summary.includes(`FY${yearRecord.year}`));
    assert.ok(
      summary.includes(formatBudgetDollars(Math.abs(yearRecord.federal_net.surplus), { trillions: true })),
    );
    assert.ok(
      summary.includes(formatBudgetDollars(Math.abs(yearRecord.trust_net.surplus), { trillions: true })),
    );
    assert.ok(
      summary.includes(formatBudgetDollars(Math.abs(yearRecord.unified.surplus), { trillions: true })),
    );

    const oasi = yearRecord.funds.find((fund) => /old-age and survivors insurance/i.test(fund.name));
    assert.ok(oasi, `FY${yearRecord.year} missing OASI fund`);
    const oasiSentence = buildOasiOutflowSentence(yearRecord);
    assert.equal(model.oasiSentence, oasiSentence);
    if (oasi.surplus < -0.05) {
      assert.ok(oasiSentence);
      assert.ok(oasiSentence.includes(oasi.name));
      assert.ok(oasiSentence.includes(formatBudgetDollars(-oasi.surplus, { trillions: true })));
    } else {
      assert.equal(oasiSentence, null);
    }

    // Historical basis-difference note gating matches the 0.5B threshold.
    if (!sankeyRow.projected) {
      const maxDiff = Math.max(
        Math.abs(yearRecord.unified.receipts - sankeyRow.revenue.total),
        Math.abs(yearRecord.unified.outlays - sankeyRow.outlays_total),
      );
      assert.equal(model.showTreasuryBasisNote, maxDiff > TREASURY_BASIS_DIFF_THRESHOLD);
    } else {
      assert.equal(model.headingBadge, "Actual, from Treasury");
    }

    assert.doesNotMatch(model.summarySentence, /[\u2013\u2014]/);
    assert.doesNotMatch(model.oasiSentence ?? "", /[\u2013\u2014]/);
    assert.doesNotMatch(model.ariaLabel, /[\u2013\u2014]/);
  }
});
