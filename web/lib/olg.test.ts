import { test } from "node:test";
import assert from "node:assert/strict";
import { OLG_SLIDERS, againstTheEconomy, changedRates, olgFromQuery, olgToQuery, payrollFromQuery, sameRates, validateOlg, wageTax } from "./olg";
import type { OlgResult } from "./types";

test("validateOlg turns percents into the engine's fractions", () => {
  assert.deepEqual(validateOlg({ capital_tax_rate: 35, payroll_tax_rate: 14.4, replacement_rate: 40 }), {
    capital_tax_rate: 0.35,
    payroll_tax_rate: 0.144,
    replacement_rate: 0.4,
  });
});

test("a request without a payroll rate gets the rate the model starts from", () => {
  assert.deepEqual(validateOlg({ capital_tax_rate: 35, replacement_rate: 40 }), {
    capital_tax_rate: 0.35,
    payroll_tax_rate: 0.124,
    replacement_rate: 0.4,
  });
});

test("validateOlg refuses values outside the range", () => {
  assert.match(String(validateOlg({ capital_tax_rate: 70, replacement_rate: 40 })), /capital_tax_rate must be between 5 and 60/);
  assert.match(String(validateOlg({ capital_tax_rate: "30", replacement_rate: 40 })), /must be a number/);
  assert.match(String(validateOlg({ capital_tax_rate: 30 })), /replacement_rate must be a number/);
  assert.match(String(validateOlg({ capital_tax_rate: 30, payroll_tax_rate: 25, replacement_rate: 40 })), /payroll_tax_rate must be between 0 and 20/);
  assert.match(String(validateOlg(null)), /JSON object/);
});

test("the page has a slider for the capital tax and for benefits, and none for the payroll tax", () => {
  assert.deepEqual(OLG_SLIDERS.map((s) => s.key), ["capital_tax_rate", "replacement_rate"]);
});

test("the /generations link round-trips and clamps", () => {
  const values = { capital_tax_rate: 35, replacement_rate: 50 };
  assert.equal(olgToQuery(values), "capital=35&replacement=50");
  assert.deepEqual(olgFromQuery(new URLSearchParams(olgToQuery(values))), values);
  const odd = olgFromQuery(new URLSearchParams("capital=99&replacement=x"));
  assert.equal(odd.capital_tax_rate, 60);
  assert.equal(odd.replacement_rate, 40);
});

test("a link made when the payroll tax had a slider still opens, and the page can say what it left out", () => {
  const old = new URLSearchParams("capital=35&payroll=14.4&replacement=50");
  assert.deepEqual(olgFromQuery(old), { capital_tax_rate: 35, replacement_rate: 50 });
  assert.equal(payrollFromQuery(old), 14.4);
  for (const query of ["capital=35&payroll=12.4&replacement=50", "capital=35", "payroll=", "payroll=x"]) {
    assert.equal(payrollFromQuery(new URLSearchParams(query)), null, query);
  }
});

function result(gdp: number, later: number, tax: [number, number] | null = [0.3, 0.32]): OlgResult {
  const rates = { capital_tax_rate: 0.3, payroll_tax_rate: 0.124, replacement_rate: 0.4 };
  return {
    baseline_rates: rates,
    rates,
    changed: true,
    converged: true,
    long_run: {
      gdp_pct: gdp,
      capital_pct: 0,
      wage_pct: 0,
      interest_rate_ppts: 0,
      capital_output_baseline: 3,
      capital_output_reform: 3,
      ...(tax ? { wage_tax_rate_baseline: tax[0], wage_tax_rate_reform: tax[1] } : {}),
    },
    welfare_by_birth_year: [
      { born: 1960, pct: -later },
      { born: 2079, pct: later },
    ],
  };
}

test("the tax on wages is read in percent, and left out when an older engine does not send it", () => {
  assert.deepEqual(wageTax(result(1, 1, [0.25, 0.5]).long_run!), { from: 25, to: 50 });
  assert.equal(wageTax(result(1, 1, null).long_run!), null);
});

test("the page explains a result that runs against the size of the economy, and only then", () => {
  assert.match(againstTheEconomy(result(0.87, -0.5))!, /^The economy is larger, but generations to come are worse off\. They pay a higher tax/);
  assert.match(againstTheEconomy(result(-0.96, 0.41))!, /^The economy is smaller, but generations to come are better off\. They pay a lower tax/);
  assert.equal(againstTheEconomy(result(1.06, 1)), null);
  assert.equal(againstTheEconomy(result(-1.04, -1.05)), null);
  assert.equal(againstTheEconomy(result(2.69, -0.004)), null);
  assert.equal(againstTheEconomy(result(0.87, -0.5, null)), null);
  assert.equal(againstTheEconomy({ ...result(0.87, -0.5), welfare_by_birth_year: null }), null);
});

test("a result names the rates it was run on, and only those that differ from the starting ones", () => {
  const start = { capital_tax_rate: 30, replacement_rate: 40 };
  assert.equal(changedRates(start), "");
  assert.equal(changedRates({ ...start, capital_tax_rate: 20 }), "a capital tax rate of 20% instead of 30%");
  assert.equal(
    changedRates({ capital_tax_rate: 27.5, replacement_rate: 45 }),
    "a capital tax rate of 27.5% instead of 30% and a Social Security replacement rate of 45% instead of 40%",
  );
});

test("sliders that are back where a result was run count as the same rates", () => {
  const run = { capital_tax_rate: 20, replacement_rate: 40 };
  assert.ok(sameRates(run, { ...run }));
  assert.ok(sameRates(run, { ...run, capital_tax_rate: 20.0000001 }), "a rounding error is not a new rate");
  assert.ok(!sameRates(run, { ...run, replacement_rate: 41 }));
});
