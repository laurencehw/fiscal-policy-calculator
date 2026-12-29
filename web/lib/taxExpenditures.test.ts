import { test } from "node:test";
import assert from "node:assert/strict";
import type { BudgetAnatomyTaxExpenditures } from "./anatomy";
import { budgetAnatomy, presets } from "./data";
import {
  buildTaxExpendituresModel,
  computeSharedDollarScale,
  formatTaxExpAxisTick,
  formatTaxExpBarDollars,
  formatTaxExpProvisionDollars,
  NO_MATCHING_OUTLAY_LABEL,
  TAX_EXPENDITURE_CAVEAT,
  TAX_EXPENDITURE_PRESET_MAP,
  TOP_PROVISIONS_LIMIT,
} from "./taxExpenditures";

const SAMPLE_TAX_EXPENDITURES: BudgetAnatomyTaxExpenditures = {
  source: {
    publisher: "U.S. Treasury, Office of Tax Analysis",
    title: "Tax Expenditures FY2027",
    table: "Table 1",
    year: 2026,
    file: "sources/tax_expenditures/Tax-Expenditures-FY2027.xlsx",
  },
  outlays_source: {
    publisher: "U.S. Treasury, Monthly Treasury Statement, Table 9",
    year: 2026,
    record_date: "2026-09-30",
    file: "sources/actuals/mts_table_9_2026-09-30.json",
  },
  functions: [
    {
      name: "Health",
      te_sum: 359.72,
      provision_count: 2,
      outlays: 2098.213,
      outlays_note: "Combines the Health and Medicare budget functions in Treasury MTS Table 9.",
      provisions: [
        {
          line: 130,
          name: "Exclusion of employer contributions for medical insurance premiums and medical care",
          footnotes: ["6/"],
          group: null,
          value: 295.66,
        },
        {
          line: 135,
          name: "Refundable Premium Assistance Tax Credit",
          footnotes: ["1/"],
          group: null,
          value: 11.65,
        },
      ],
    },
    {
      name: "Commerce and housing",
      te_sum: 764.55,
      provision_count: 6,
      outlays: -15.465,
      outlays_note: "Matches the Commerce and Housing Credit function in Treasury MTS Table 9.",
      provisions: [
        { line: 65, name: "Exclusion of net imputed rental income", footnotes: [], group: "Housing", value: 157.41 },
        { line: 73, name: "Capital gains", footnotes: [], group: "Commerce", value: 135.34 },
        { line: 64, name: "Capital gains exclusion on home sales", footnotes: [], group: "Housing", value: 85.42 },
        { line: 80, name: "Accelerated depreciation of machinery and equipment", footnotes: [], group: "Commerce", value: 81.65 },
        { line: 83, name: "Allow 20-percent deduction to certain pass-through income", footnotes: [], group: "Commerce", value: 68.12 },
        { line: 75, name: "Step-up basis of capital gains at death", footnotes: [], group: "Commerce", value: 40.26 },
      ],
    },
    {
      name: "General purpose fiscal assistance",
      te_sum: 66.6,
      provision_count: 2,
      outlays: null,
      outlays_note: "No matching outlay function in Treasury MTS Table 9.",
      provisions: [
        { line: 172, name: "Exclusion of interest on public purpose State and local bonds", footnotes: [], group: null, value: 40.48 },
        { line: 174, name: "Deductibility of nonbusiness State and local taxes other than on owner-occupied homes", footnotes: ["5/"], group: null, value: 26.12 },
      ],
    },
  ],
};

test("formatters and shared dollar scale handle positive, negative, and zero values", () => {
  assert.equal(formatTaxExpBarDollars(2098.213), "$2.10T");
  assert.equal(formatTaxExpBarDollars(359.72), "$359.7B");
  assert.equal(formatTaxExpBarDollars(-15.465), "-$15.5B");
  assert.equal(formatTaxExpBarDollars(-0.01), "$0.0B");

  assert.equal(formatTaxExpProvisionDollars(156.48), "$156.48B");
  assert.equal(formatTaxExpProvisionDollars(37.25), "$37.25B");
  assert.equal(formatTaxExpProvisionDollars(0.03), "$0.03B");
  assert.equal(formatTaxExpProvisionDollars(-0.65), "-$0.65B");
  assert.equal(formatTaxExpProvisionDollars(-0.001), "$0.00B");

  assert.equal(formatTaxExpAxisTick(-500), "-$500B");
  assert.equal(formatTaxExpAxisTick(0), "$0");
  assert.equal(formatTaxExpAxisTick(500), "$500B");
  assert.equal(formatTaxExpAxisTick(1000), "$1T");
  assert.equal(formatTaxExpAxisTick(2500), "$2.5T");

  const withNeg = computeSharedDollarScale([2098.213, 764.55, -15.465]);
  assert.equal(withNeg.min, -500);
  assert.equal(withNeg.max, 2500);
  assert.deepEqual(withNeg.ticks, [-500, 0, 500, 1000, 1500, 2000, 2500]);
  assert.ok(Math.abs(withNeg.zeroPct - (500 / 3000) * 100) < 1e-6);

  const posOnly = computeSharedDollarScale([400, 120]);
  assert.equal(posOnly.min, 0);
  assert.equal(posOnly.zeroPct, 0);
});

test("buildTaxExpendituresModel handles negative outlays, null outlays, top-5 sorting, and preset links", () => {
  const model = buildTaxExpendituresModel(SAMPLE_TAX_EXPENDITURES, {
    "cap-employer-health-exclusion": "Limit the Employer Health Exclusion",
    "step-up-basis-eliminate": "Tax Gains at Death",
    "salt-cap-repeal": "Repeal SALT Cap",
  });

  assert.equal(model.year, 2026);
  assert.equal(model.outlaysYear, 2026);
  assert.equal(model.caveat, TAX_EXPENDITURE_CAVEAT);

  const health = model.functions[0];
  assert.ok(health.outlaysBar);
  assert.equal(health.outlaysBar.isNegative, false);
  assert.equal(health.outlaysBar.labelInside, true);
  assert.equal(health.outlaysBar.formatted, "$2.10T");
  assert.equal(health.teBar.formatted, "$359.7B");
  assert.equal(health.topProvisions[0].presets[0].name, "Limit the Employer Health Exclusion");

  const commerce = model.functions[1];
  assert.ok(commerce.outlaysBar);
  assert.equal(commerce.outlaysBar.isNegative, true);
  assert.ok(commerce.outlaysBar.leftPct < model.zeroPct);
  assert.equal(commerce.outlaysBar.endPct, model.zeroPct);
  assert.equal(commerce.outlaysBar.formatted, "-$15.5B");
  assert.equal(commerce.topProvisions.length, TOP_PROVISIONS_LIMIT);
  // Step-up basis (line 75) is 6th in Commerce and housing, so it surfaces in otherLinkedProvisions.
  assert.deepEqual(
    commerce.otherLinkedProvisions.map((p) => p.line),
    [75],
  );
  assert.equal(commerce.otherLinkedProvisions[0].presets[0].id, "step-up-basis-eliminate");

  const gpfa = model.functions[2];
  assert.equal(gpfa.outlays, null);
  assert.equal(gpfa.outlaysBar, null);
  assert.equal(gpfa.outlaysFormatted, null);
  // Three proposals change line 174: the two on the cap and the end of the deduction.
  assert.equal(gpfa.linkedPresetCount, 3);

  assert.equal(
    model.summarySentences[0],
    "In FY2026, Treasury estimates the health provisions at $359.7B as a plain sum, against $2.10T of direct Health and Medicare outlays.",
  );
  assert.equal(
    model.summarySentences[1],
    "The largest plain sum among these functions is Commerce and housing at $764.6B, where direct net outlays were -$15.5B.",
  );

  // No em-dash or en-dash in any generated string.
  for (const text of [...model.summarySentences, model.caveat, model.ariaLabel, NO_MATCHING_OUTLAY_LABEL]) {
    assert.doesNotMatch(text, /[\u2013\u2014]/);
  }
});

test("every preset id in TAX_EXPENDITURE_PRESET_MAP exists in site_data/presets/index.json", () => {
  const indexIds = new Set(presets().map((row) => row.id));
  const mappedIds = Object.keys(TAX_EXPENDITURE_PRESET_MAP);
  assert.ok(mappedIds.length > 0);
  for (const presetId of mappedIds) {
    assert.ok(indexIds.has(presetId), `mapped preset id ${presetId} missing from presets/index.json`);
  }
});

test("committed budget-anatomy.json tax_expenditures match preset map lines, sums, and sentences", () => {
  const file = budgetAnatomy();
  assert.ok(
    file && file.tax_expenditures && file.tax_expenditures.functions.length > 0,
    "site_data/budget-anatomy.json has no tax_expenditures",
  );
  const te = file.tax_expenditures;
  assert.equal(te.source.year, 2026);
  assert.equal(te.outlays_source.year, 2026);

  const byFunction = new Map(te.functions.map((fn) => [fn.name, fn]));

  // Every mapped (functionName, line) must exist in the committed JSON's parsed provisions.
  for (const [presetId, target] of Object.entries(TAX_EXPENDITURE_PRESET_MAP)) {
    const fn = byFunction.get(target.functionName);
    assert.ok(fn, `${presetId} maps to unknown function "${target.functionName}"`);
    const prov = fn.provisions.find((item) => item.line === target.line);
    assert.ok(
      prov,
      `${presetId} maps to missing line ${target.line} in function "${target.functionName}"`,
    );
  }

  // Every function's te_sum equals the plain sum of its provisions.
  for (const fn of te.functions) {
    assert.equal(fn.provision_count, fn.provisions.length);
    const sum = fn.provisions.reduce((acc, item) => acc + item.value, 0);
    assert.ok(Math.abs(fn.te_sum - sum) <= 0.01, `${fn.name}: te_sum ${fn.te_sum} != ${sum}`);
  }

  const presetNames = Object.fromEntries(presets().map((row) => [row.id, row.display_name ?? row.name]));
  const model = buildTaxExpendituresModel(te, presetNames);

  assert.equal(model.functions.length, 7);
  const commerce = model.functions.find((fn) => fn.name === "Commerce and housing");
  assert.ok(commerce && commerce.outlaysBar && commerce.outlaysBar.isNegative);
  const gpfa = model.functions.find((fn) => fn.name === "General purpose fiscal assistance");
  assert.ok(gpfa && gpfa.outlays === null && gpfa.outlaysBar === null);

  for (const fn of model.functions) {
    assert.ok(fn.topProvisions.length <= TOP_PROVISIONS_LIMIT);
    for (let i = 1; i < fn.topProvisions.length; i += 1) {
      assert.ok(fn.topProvisions[i - 1].value >= fn.topProvisions[i].value);
    }
    assert.doesNotMatch(fn.detailsSummary, /[\u2013\u2014]/);
  }
  for (const sentence of model.summarySentences) {
    assert.doesNotMatch(sentence, /[\u2013\u2014]/);
  }
  assert.doesNotMatch(model.ariaLabel, /[\u2013\u2014]/);
});
