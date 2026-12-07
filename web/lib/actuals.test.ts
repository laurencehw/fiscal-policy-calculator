import { test } from "node:test";
import assert from "node:assert/strict";
import {
  buildActualComparison,
  buildActualComparisonRows,
  buildActualGapSentences,
  buildActualSankey,
  formatBudgetDollars,
  formatComparisonDiff,
  formatComparisonLevel,
  projectionBasisLabel,
  sankeyAriaLabel,
  type BudgetAnatomyActual,
  type BudgetAnatomyYear,
} from "./anatomy";
import { budgetAnatomy } from "./data";

const SAMPLE_FY2026_PROJECTION: BudgetAnatomyYear = {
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
    files: [
      "sources/actuals/mts_table_1_2026-09-30.json",
      "sources/actuals/mts_table_4_2026-09-30.json",
      "sources/actuals/mts_table_9_2026-09-30.json",
    ],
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
  cbo_review: {
    title: "Monthly Budget Review: Summary for Fiscal Year 2026",
    date: "November 9, 2026",
    url: "https://www.cbo.gov/publication/61986",
    revenue_reason:
      "smaller-than-expected customs duties, which were partially offset by larger receipts from individual income taxes",
  },
};

const EXPECTED_COMPARISON_ORDER = [
  "rev_individual_income",
  "rev_payroll",
  "rev_corporate_income",
  "rev_customs",
  "rev_other",
  "rev_total",
  "mand_social_security",
  "net_interest",
  "mand_medicare",
  "mand_medicaid",
  "mand_income_security",
  "mand_veterans_and_federal_retirement",
  "mand_other",
  "disc_defense",
  "disc_nondefense",
  "outlays_total",
  "deficit",
] as const;

const NON_COMPARABLE_IDS = new Set([
  "mand_medicare",
  "mand_medicaid",
  "mand_income_security",
  "mand_veterans_and_federal_retirement",
  "mand_other",
  "disc_defense",
  "disc_nondefense",
]);

test("buildActualSankey balances to actual net outlays with no offsetting receipts or group brackets", () => {
  const model = buildActualSankey(SAMPLE_FY2026_PROJECTION, SAMPLE_FY2026_ACTUAL);

  assert.equal(model.year, 2026);
  assert.equal(model.projected, false);
  assert.equal(model.basis, "actual");
  assert.equal(model.gdp, SAMPLE_FY2026_PROJECTION.gdp);
  assert.equal(model.offsettingReceipts, 0);
  assert.deepEqual(model.groups, []);

  assert.deepEqual(
    model.left.map((node) => node.id),
    [
      "rev_individual_income",
      "rev_payroll",
      "rev_corporate_income",
      "rev_customs",
      "rev_other",
      "borrowing",
    ],
  );
  assert.deepEqual(
    model.right.map((node) => node.id),
    ["mand_social_security", "net_interest", "all_other_outlays"],
  );
  assert.equal(model.right[0].label, "Social Security (function basis)");
  assert.equal(model.right[1].label, "Net interest (function basis)");
  assert.equal(model.right[2].label, "All other outlays");

  assert.ok(
    Math.abs(model.leftTotal - SAMPLE_FY2026_ACTUAL.outlays.total) <= 0.01,
    `left total ${model.leftTotal} vs actual net outlays ${SAMPLE_FY2026_ACTUAL.outlays.total}`,
  );
  assert.ok(
    Math.abs(model.rightTotal - SAMPLE_FY2026_ACTUAL.outlays.total) <= 0.01,
    `right total ${model.rightTotal} vs actual net outlays ${SAMPLE_FY2026_ACTUAL.outlays.total}`,
  );
  assert.ok(
    Math.abs(model.leftTotal - model.rightTotal) <= 0.01,
    `left total ${model.leftTotal} vs right total ${model.rightTotal}`,
  );

  const leftShareSum = model.left.reduce((sum, node) => sum + node.share, 0);
  const rightShareSum = model.right.reduce((sum, node) => sum + node.share, 0);
  assert.ok(Math.abs(leftShareSum - 100) < 0.05);
  assert.ok(Math.abs(rightShareSum - 100) < 0.05);

  assert.match(
    sankeyAriaLabel(model, "dollars"),
    /FY2026, Actual \(Treasury, September 2026 MTS\)\. Total net outlays/,
  );
});

test("buildActualComparisonRows preserves exact line order, basis labels, and blank differences", () => {
  const rows = buildActualComparisonRows(SAMPLE_FY2026_PROJECTION, SAMPLE_FY2026_ACTUAL);
  assert.deepEqual(
    rows.map((row) => row.id),
    [...EXPECTED_COMPARISON_ORDER],
  );

  const byId = new Map(rows.map((row) => [row.id, row]));
  assert.equal(byId.get("mand_social_security")?.basisNote, "function basis");
  assert.equal(byId.get("net_interest")?.basisNote, "function basis");

  for (const row of rows) {
    if (NON_COMPARABLE_IDS.has(row.id)) {
      assert.equal(row.actual, null, `${row.id} should have null actual`);
      assert.equal(row.difference, null, `${row.id} should have null difference`);
      assert.equal(formatComparisonDiff(row.difference, SAMPLE_FY2026_PROJECTION.gdp, "dollars"), "");
      assert.equal(formatComparisonDiff(row.difference, SAMPLE_FY2026_PROJECTION.gdp, "pct_gdp"), "");
    } else {
      assert.notEqual(row.actual, null, `${row.id} should have numeric actual`);
      assert.notEqual(row.difference, null, `${row.id} should have numeric difference`);
      assert.ok(Math.abs((row.actual! - row.projected) - row.difference!) < 1e-9, row.id);
    }
  }

  assert.equal(
    formatComparisonLevel(SAMPLE_FY2026_ACTUAL.revenue.total, SAMPLE_FY2026_PROJECTION.gdp, "dollars"),
    "$5,403.3B",
  );
  assert.equal(
    formatComparisonLevel(SAMPLE_FY2026_ACTUAL.revenue.total, SAMPLE_FY2026_PROJECTION.gdp, "pct_gdp"),
    "16.9%",
  );
  assert.equal(
    formatComparisonDiff(byId.get("rev_total")!.difference, SAMPLE_FY2026_PROJECTION.gdp, "dollars"),
    "-$192.6B",
  );
  assert.equal(
    formatComparisonDiff(byId.get("rev_total")!.difference, SAMPLE_FY2026_PROJECTION.gdp, "pct_gdp"),
    "-0.6 pp",
  );
  assert.equal(
    formatComparisonDiff(byId.get("deficit")!.difference, SAMPLE_FY2026_PROJECTION.gdp, "dollars"),
    "+$139.8B",
  );
  assert.equal(
    formatComparisonDiff(byId.get("deficit")!.difference, SAMPLE_FY2026_PROJECTION.gdp, "pct_gdp"),
    "+0.4 pp",
  );
  assert.equal(formatComparisonDiff(-0.01, SAMPLE_FY2026_PROJECTION.gdp, "pct_gdp"), "0.0 pp");
});

test("buildActualGapSentences adapts to sign and hides CBO review when revenue is above projection", () => {
  assert.equal(projectionBasisLabel("CBO, February 2026"), "February 2026 projection");

  const gaps = buildActualGapSentences(
    SAMPLE_FY2026_PROJECTION,
    SAMPLE_FY2026_ACTUAL,
    "CBO, February 2026",
  );
  assert.equal(
    gaps.revenue,
    "Revenue came in $192.6B below the February 2026 projection. Customs duties were $245.2B below it and individual income taxes $94.2B above it.",
  );
  assert.equal(
    gaps.customsRefunds,
    "Treasury's statement shows $144.6B of customs refunds in FY2026, against $7.5B in FY2025. It does not say which tariffs the refunds repaid.",
  );
  assert.ok(gaps.cboReview);
  assert.equal(
    gaps.cboReview.text,
    "CBO's Monthly Budget Review: Summary for Fiscal Year 2026 (November 9, 2026) attributes the revenue shortfall to smaller-than-expected customs duties, which were partially offset by larger receipts from individual income taxes.",
  );
  assert.equal(
    gaps.outlaysAndDeficit,
    "Outlays came in $52.8B below the projection and the deficit $139.8B above it.",
  );

  // Flip all signs so actual revenue is above projection, outlays above, deficit below.
  const flippedActual: BudgetAnatomyActual = {
    ...SAMPLE_FY2026_ACTUAL,
    revenue: {
      ...SAMPLE_FY2026_ACTUAL.revenue,
      individual_income: SAMPLE_FY2026_PROJECTION.revenue.individual_income - 40.0,
      customs: SAMPLE_FY2026_PROJECTION.revenue.customs + 120.0,
      total: SAMPLE_FY2026_PROJECTION.revenue.total + 80.0,
    },
    outlays: {
      ...SAMPLE_FY2026_ACTUAL.outlays,
      total: SAMPLE_FY2026_PROJECTION.outlays_total + 30.0,
    },
    deficit: SAMPLE_FY2026_PROJECTION.deficit - 50.0,
  };
  const flipped = buildActualGapSentences(
    SAMPLE_FY2026_PROJECTION,
    flippedActual,
    "CBO, February 2026",
  );
  assert.equal(
    flipped.revenue,
    "Revenue came in $80.0B above the February 2026 projection. Customs duties were $120.0B above it and individual income taxes $40.0B below it.",
  );
  assert.equal(flipped.cboReview, null);
  assert.equal(
    flipped.outlaysAndDeficit,
    "Outlays came in $30.0B above the projection and the deficit $50.0B below it.",
  );
});

test("committed budget-anatomy.json actuals balance and gap sentences equal direct computation", () => {
  const file = budgetAnatomy();
  assert.ok(file && file.actuals && file.actuals.length > 0, "site_data/budget-anatomy.json has no actuals");

  for (const actual of file.actuals) {
    const row = file.years.find((item) => item.year === actual.year);
    assert.ok(row, `missing baseline row for actuals year FY${actual.year}`);

    const sankey = buildActualSankey(row, actual);
    assert.ok(
      Math.abs(sankey.leftTotal - actual.outlays.total) <= 0.01,
      `FY${actual.year}: leftTotal ${sankey.leftTotal} vs actual outlays ${actual.outlays.total}`,
    );
    assert.ok(
      Math.abs(sankey.rightTotal - actual.outlays.total) <= 0.01,
      `FY${actual.year}: rightTotal ${sankey.rightTotal} vs actual outlays ${actual.outlays.total}`,
    );
    assert.ok(Math.abs(sankey.leftTotal - sankey.rightTotal) <= 0.01);

    const comparison = buildActualComparison(row, actual, file.source.vintage_label);
    assert.deepEqual(
      comparison.rows.map((r) => r.id),
      [...EXPECTED_COMPARISON_ORDER],
    );

    const revDiff = actual.revenue.total - row.revenue.total;
    const customsDiff = actual.revenue.customs - row.revenue.customs;
    const indivDiff = actual.revenue.individual_income - row.revenue.individual_income;
    const outlaysDiff = actual.outlays.total - row.outlays_total;
    const deficitDiff = actual.deficit - row.deficit;

    const projLabel = projectionBasisLabel(file.source.vintage_label);
    assert.ok(comparison.gaps.revenue.includes(formatBudgetDollars(Math.abs(revDiff), { trillions: true })));
    assert.ok(comparison.gaps.revenue.includes(revDiff < 0 ? "below" : "above"));
    assert.ok(comparison.gaps.revenue.includes(projLabel));
    assert.ok(comparison.gaps.revenue.includes(formatBudgetDollars(Math.abs(customsDiff), { trillions: true })));
    assert.ok(comparison.gaps.revenue.includes(formatBudgetDollars(Math.abs(indivDiff), { trillions: true })));

    assert.ok(
      comparison.gaps.customsRefunds.includes(
        formatBudgetDollars(actual.customs_refunds, { trillions: true }),
      ),
    );
    assert.ok(
      comparison.gaps.customsRefunds.includes(
        formatBudgetDollars(actual.customs_refunds_prior_year, { trillions: true }),
      ),
    );
    assert.ok(comparison.gaps.customsRefunds.includes(`FY${actual.year}`));
    assert.ok(comparison.gaps.customsRefunds.includes(`FY${actual.year - 1}`));

    if (revDiff < 0 && actual.cbo_review) {
      assert.ok(comparison.gaps.cboReview);
      assert.equal(comparison.gaps.cboReview.url, actual.cbo_review.url);
      assert.ok(comparison.gaps.cboReview.text.includes(actual.cbo_review.title));
      assert.ok(comparison.gaps.cboReview.text.includes(actual.cbo_review.date));
      assert.ok(comparison.gaps.cboReview.text.includes(actual.cbo_review.revenue_reason));
    } else {
      assert.equal(comparison.gaps.cboReview, null);
    }

    assert.ok(
      comparison.gaps.outlaysAndDeficit.includes(
        formatBudgetDollars(Math.abs(outlaysDiff), { trillions: true }),
      ),
    );
    assert.ok(
      comparison.gaps.outlaysAndDeficit.includes(
        formatBudgetDollars(Math.abs(deficitDiff), { trillions: true }),
      ),
    );
  }
});
