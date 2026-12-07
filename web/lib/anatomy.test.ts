import { test } from "node:test";
import assert from "node:assert/strict";
import {
  buildSankeyLedger,
  presetPickerGroups,
  buildYearSankey,
  closedYearProjectionNote,
  computeOverlay,
  formatBudgetValue,
  PRESET_NODE_MAP,
  sankeyAriaLabel,
  TARGET_NODE_IDS,
  type BudgetAnatomyYear,
  type PresetOverlayInput,
} from "./anatomy";
import { budgetAnatomy, presets } from "./data";

const SAMPLE_DEFICIT_YEAR: BudgetAnatomyYear = {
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

const SAMPLE_SURPLUS_YEAR: BudgetAnatomyYear = {
  year: 2000,
  projected: false,
  gdp: 10117.4,
  revenue: {
    individual_income: 1004.462,
    payroll: 652.852,
    corporate_income: 207.289,
    customs: 19.914,
    other: 140.674,
    total: 2025.191,
  },
  offsetting_receipts: 81.114,
  mandatory: {
    social_security: 406.048,
    medicare: 216.022,
    medicaid: 117.921,
    income_security: 133.939,
    veterans_and_federal_retirement: 110.061,
    other: 48.498,
    total_gross: 1032.489,
  },
  discretionary: {
    defense: 294.965,
    nondefense: 319.661,
    total: 614.626,
  },
  net_interest: 222.949,
  outlays_total: 1788.95,
  deficit: -236.241,
  debt_held_by_public_end: 3409.804,
  other_means_of_financing: null,
};

test("committed budget-anatomy.json balances on every year with positive nodes", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  assert.ok(file.years.length > 0);
  const surplusYears: number[] = [];

  for (const row of file.years) {
    const model = buildYearSankey(row);
    assert.ok(
      Math.abs(model.leftTotal - model.rightTotal) <= 1.0,
      `FY${row.year}: left ${model.leftTotal} vs right ${model.rightTotal}`,
    );
    for (const node of [...model.left, ...model.right]) {
      assert.ok(node.value > 0, `FY${row.year}: non-positive node ${node.id} (${node.value})`);
    }
    const leftShareSum = model.left.reduce((sum, node) => sum + node.share, 0);
    const rightShareSum = model.right.reduce((sum, node) => sum + node.share, 0);
    assert.ok(Math.abs(leftShareSum - 100) < 0.2, `FY${row.year}: left share sum ${leftShareSum}`);
    assert.ok(Math.abs(rightShareSum - 100) < 0.2, `FY${row.year}: right share sum ${rightShareSum}`);

    if (row.deficit < 0) {
      surplusYears.push(row.year);
      assert.ok(model.right.some((node) => node.id === "surplus"), `FY${row.year} missing surplus node`);
      assert.ok(!model.left.some((node) => node.id === "borrowing"), `FY${row.year} should not have borrowing`);
    }
    if (row.year < 1967) {
      assert.ok(!model.right.some((node) => node.id === "mand_medicare"), `FY${row.year} should omit zero Medicare`);
    }
  }

  assert.deepEqual(surplusYears, [1969, 1998, 1999, 2000, 2001]);
});

test("surplus year produces a Surplus node on the right and no Borrowing node", () => {
  const model = buildYearSankey(SAMPLE_SURPLUS_YEAR);
  assert.equal(model.isSurplus, true);
  assert.ok(!model.left.some((node) => node.id === "borrowing"));
  const surplus = model.right.find((node) => node.id === "surplus");
  assert.ok(surplus);
  assert.ok(Math.abs(surplus.value - 236.241) < 1e-6);
  assert.ok(Math.abs(model.leftTotal - model.rightTotal) < 0.01);
});

test("zero-value nodes are dropped instead of drawing zero ribbons", () => {
  const preMedicare: BudgetAnatomyYear = {
    ...SAMPLE_DEFICIT_YEAR,
    year: 1965,
    projected: false,
    mandatory: {
      ...SAMPLE_DEFICIT_YEAR.mandatory,
      medicare: 0,
      total_gross: SAMPLE_DEFICIT_YEAR.mandatory.total_gross - SAMPLE_DEFICIT_YEAR.mandatory.medicare,
    },
    deficit: SAMPLE_DEFICIT_YEAR.deficit - SAMPLE_DEFICIT_YEAR.mandatory.medicare,
  };
  const model = buildYearSankey(preMedicare);
  assert.ok(!model.right.some((node) => node.id === "mand_medicare"));
  assert.ok(Math.abs(model.leftTotal - model.rightTotal) < 0.01);
});

test("negative other mandatory outlays move to the left side as net repayments", () => {
  const repaymentYear: BudgetAnatomyYear = {
    ...SAMPLE_DEFICIT_YEAR,
    year: 2010,
    projected: false,
    mandatory: {
      ...SAMPLE_DEFICIT_YEAR.mandatory,
      other: -11.501,
      total_gross: SAMPLE_DEFICIT_YEAR.mandatory.total_gross - SAMPLE_DEFICIT_YEAR.mandatory.other - 11.501,
    },
    deficit: SAMPLE_DEFICIT_YEAR.deficit - SAMPLE_DEFICIT_YEAR.mandatory.other - 11.501,
  };
  const model = buildYearSankey(repaymentYear);
  assert.equal(model.hasRepaymentInflow, true);
  assert.ok(!model.right.some((node) => node.id === "mand_other"));
  const inflow = model.left.find((node) => node.id === "mand_other_repayments");
  assert.ok(inflow);
  assert.ok(Math.abs(inflow.value - 11.501) < 1e-6);
  assert.ok([...model.left, ...model.right].every((node) => node.value > 0));
  assert.ok(Math.abs(model.leftTotal - model.rightTotal) < 0.01);
});

test("every preset id in site_data/presets/index.json maps to a known node id or several", () => {
  const indexIds = presets().map((row) => row.id).sort();
  const mappedIds = Object.keys(PRESET_NODE_MAP).sort();
  assert.deepEqual(mappedIds, indexIds);

  const validTargets = new Set<string>([...TARGET_NODE_IDS, "several"]);
  for (const [presetId, target] of Object.entries(PRESET_NODE_MAP)) {
    assert.ok(validTargets.has(target), `${presetId} maps to unknown target ${target}`);
  }
});

test("policy overlay computes bands and legend text for single-node, several, and out-of-window years", () => {
  const model = buildYearSankey(SAMPLE_DEFICIT_YEAR);
  const corpPreset: PresetOverlayInput = {
    id: "corporate-28pct",
    name: "Biden Corporate 28%",
    years: [
      { year: 2026, effect: -71.0 },
      { year: 2035, effect: -108.8 },
    ],
  };

  const active = computeOverlay(model, corpPreset, "dollars");
  assert.equal(active.status, "active");
  if (active.status !== "active") return;
  assert.deepEqual(
    active.nodeBands.map((band) => ({ nodeId: band.nodeId, delta: band.delta })),
    [
      { nodeId: "rev_corporate_income", delta: 71.0 },
      { nodeId: "borrowing", delta: -71.0 },
    ],
  );
  assert.match(active.message, /Biden Corporate 28% lowers borrowing by \$71\.0B in FY2026/);

  const multiPreset: PresetOverlayInput = {
    id: "tcja-full-extension",
    name: "TCJA Full Extension",
    years: [{ year: 2026, effect: 398.25 }],
  };
  const multi = computeOverlay(model, multiPreset, "dollars");
  assert.equal(multi.status, "active");
  if (multi.status !== "active") return;
  assert.deepEqual(
    multi.nodeBands.map((band) => band.nodeId),
    ["borrowing"],
  );
  assert.match(multi.message, /more than one line of the budget/);

  const surplusModel = buildYearSankey(SAMPLE_SURPLUS_YEAR);
  const outside = computeOverlay(surplusModel, corpPreset, "dollars");
  assert.equal(outside.status, "outside_window");
  if (outside.status !== "outside_window") return;
  assert.equal(outside.message, "This proposal's score covers FY2026-FY2035.");

  const surplusActive = computeOverlay(
    surplusModel,
    { id: "corporate-28pct", name: "Biden Corporate 28%", years: [{ year: 2000, effect: -50.0 }] },
    "pct_gdp",
  );
  assert.equal(surplusActive.status, "active");
  if (surplusActive.status !== "active") return;
  assert.deepEqual(
    surplusActive.nodeBands.map((band) => band.nodeId),
    ["rev_corporate_income", "surplus"],
  );
  assert.match(surplusActive.message, /raises the surplus by 0\.5% of GDP in FY2000/);

  assert.equal(formatBudgetValue(2751.291, 31902.6, "dollars"), "$2.75T");
  assert.equal(formatBudgetValue(403.979, 31902.6, "pct_gdp"), "1.3%");
  assert.match(sankeyAriaLabel(model, "dollars"), /FY2026 \(CBO projection\)/);
});

test("ledger collapses the left side into revenues + offsetting receipts + borrowing", () => {
  const model = buildYearSankey(SAMPLE_DEFICIT_YEAR);
  const ledger = buildSankeyLedger(model);
  assert.deepEqual(
    ledger.terms.map((t) => t.label),
    ["Revenues", "Offsetting receipts", "Borrowing"],
  );
  assert.ok(Math.abs(ledger.terms[0].billions - SAMPLE_DEFICIT_YEAR.revenue.total) < 1e-6);
  const sum = ledger.terms.reduce((acc, t) => acc + t.billions, 0);
  assert.ok(Math.abs(sum - model.leftTotal) < 1e-6);
  assert.ok(Math.abs(ledger.total.billions - model.rightTotal) < 1e-6);
  assert.ok(ledger.netOutlays);
  assert.equal(ledger.netOutlays.billions, SAMPLE_DEFICIT_YEAR.outlays_total);
  // Revenue share of GDP is CBO's headline ratio.
  assert.equal(ledger.terms[0].pctGdp.toFixed(1), ((5595.916 / 31902.6) * 100).toFixed(1));
});

test("ledger on every year sums to the drawn flows", () => {
  const file = budgetAnatomy();
  assert.ok(file);
  for (const row of file.years) {
    const model = buildYearSankey(row);
    const ledger = buildSankeyLedger(model);
    const sum = ledger.terms.reduce((acc, t) => acc + t.billions, 0);
    assert.ok(Math.abs(sum - model.leftTotal) < 1e-6, `FY${row.year}`);
  }
});

test("net interest carries a plain-English gloss instead of repeating its own label", () => {
  const model = buildYearSankey(SAMPLE_DEFICIT_YEAR);
  const node = model.right.find((n) => n.id === "net_interest");
  assert.ok(node?.note && node.note.length > 10);
});

test("closed-year note names the projection and the actual deficit", () => {
  const actual = budgetAnatomy()?.actuals?.[0];
  assert.ok(actual, "site data carries FY2026 actuals");
  const text = closedYearProjectionNote(actual, "February 2026 projection");
  assert.match(text, /CBO's February 2026 projection/);
  assert.match(text, /\$1\.99T deficit/);
  assert.match(text, /\$173\.2B of customs receipts/);
});

test("proposal picker lists every preset once, grouped by the budget part it changes", () => {
  const list = presets().map((p) => ({ id: p.id, name: p.name }));
  assert.ok(list.length > 0);
  const groups = presetPickerGroups(list);
  const ids = groups.flatMap((g) => g.options.map((o) => o.id));
  assert.equal(ids.length, list.length);
  assert.equal(new Set(ids).size, list.length);
  assert.ok(groups.every((g) => g.options.length > 0));
  assert.equal(groups[groups.length - 1].label, "Several parts of the budget");
  const corporate = groups.find((g) => g.label === "Corporate income");
  assert.ok(corporate?.options.some((o) => o.id === "corporate-28pct"));
});
