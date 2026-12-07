import { test } from "node:test";
import assert from "node:assert/strict";
import { parameters } from "./data";
import { PARAMETERS_FALLBACK_NOTE, PARAMETERS_NOTE, snapshotParameters, type Snapshot } from "./research";
import type { Parameter } from "./types";

const BASE_SNAPSHOT: Snapshot = {
  schema: "fiscal-policy-calculator/snapshot/v2",
  id: "2026-12-06-aaaaaaaaaaaa",
  scores_date: "2026-12-06",
  scores_fingerprint: "aaaaaaaaaaaa",
  export_schema_version: 1,
  baseline_vintages: ["February 2026"],
  budget_windows: ["FY2026-2035"],
  sign_convention: "Billions of dollars over the budget window; positive increases the deficit, negative reduces it.",
  units: "Billions of nominal dollars.",
  fingerprint_covers: "",
  repository: "https://github.com/laurencehw/fiscal-policy-calculator",
  license: "Data CC BY 4.0; code MIT",
  presets: [],
  build_catalog: [],
  validation: null,
};

const SAMPLE_PARAMETER: Parameter = {
  id: "eti",
  name: "Elasticity of taxable income",
  module: "individual_income",
  value: 0.25,
  unit: "elasticity",
  display: "0.25",
  provenance: "literature",
  source: "Saez, Slemrod and Giertz (2012)",
  notes: "",
  source_file: "fiscal_model/policies_core.py",
  source_symbol: "TaxPolicy.taxable_income_elasticity",
  in_methods_table: true,
};

test("snapshotParameters returns the fallback note and an empty list for older snapshots", () => {
  const result = snapshotParameters(BASE_SNAPSHOT);
  assert.equal(result.note, PARAMETERS_FALLBACK_NOTE);
  assert.deepEqual(result.parameters, []);
});

test("snapshotParameters returns the snapshot's parameter list when present", () => {
  const result = snapshotParameters({ ...BASE_SNAPSHOT, parameters: [SAMPLE_PARAMETER] });
  assert.equal(result.note, PARAMETERS_NOTE);
  assert.deepEqual(result.parameters, [SAMPLE_PARAMETER]);
});

test("the committed parameters export has unique ids and non-empty displays for Methods rows", () => {
  const list = parameters();
  assert.ok(list.length > 0);
  const ids = list.map((entry) => entry.id);
  assert.equal(new Set(ids).size, ids.length);
  const methodsRows = list.filter((entry) => entry.in_methods_table);
  assert.ok(methodsRows.length > 0);
  for (const entry of methodsRows) {
    assert.ok(entry.display.trim().length > 0, entry.id);
  }
});
