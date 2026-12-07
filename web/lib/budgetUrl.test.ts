import { test } from "node:test";
import assert from "node:assert/strict";
import { buildBudgetQuery, parseBudgetParams, type BudgetUrlState } from "./budgetUrl";

const RANGE = { first_year: 1962, last_year: 2036 };

test("parseBudgetParams and buildBudgetQuery round-trip cleanly", () => {
  const fullState: BudgetUrlState = {
    fy: 2000,
    unit: "pct_gdp",
    view: "over-time",
    preset: "corporate-28pct",
  };
  const qs = buildBudgetQuery(fullState);
  assert.equal(qs, "?fy=2000&unit=gdp&view=over-time&preset=corporate-28pct");
  assert.deepEqual(parseBudgetParams(qs, RANGE), fullState);

  const dollarState: BudgetUrlState = {
    fy: 1962,
    unit: "dollars",
    view: "sankey",
    preset: null,
  };
  const dollarQs = buildBudgetQuery(dollarState);
  assert.equal(dollarQs, "?fy=1962&unit=dollars&view=sankey");
  assert.deepEqual(parseBudgetParams(dollarQs, RANGE), dollarState);

  const emptyState: BudgetUrlState = {
    fy: null,
    unit: null,
    view: null,
    preset: null,
  };
  assert.equal(buildBudgetQuery(emptyState), "");
  assert.deepEqual(parseBudgetParams("", RANGE), emptyState);
});

test("invalid fy values outside first_year..last_year or non-integers are ignored", () => {
  for (const bad of ["1961", "2037", "0", "-2026", "2026.5", "2026abc", "abc", ""]) {
    const parsed = parseBudgetParams(`?fy=${encodeURIComponent(bad)}`, RANGE);
    assert.equal(parsed.fy, null, `expected fy="${bad}" to be ignored`);
  }

  assert.equal(parseBudgetParams("?fy=1962", RANGE).fy, 1962);
  assert.equal(parseBudgetParams("?fy=2026", RANGE).fy, 2026);
  assert.equal(parseBudgetParams("?fy=2036", RANGE).fy, 2036);
});

test("invalid unit and view values are ignored while valid ones parse", () => {
  for (const badUnit of ["pct_gdp", "GDP", "trillions", "percent", ""]) {
    const parsed = parseBudgetParams(`?unit=${encodeURIComponent(badUnit)}`, RANGE);
    assert.equal(parsed.unit, null, `expected unit="${badUnit}" to be ignored`);
  }
  assert.equal(parseBudgetParams("?unit=dollars", RANGE).unit, "dollars");
  assert.equal(parseBudgetParams("?unit=gdp", RANGE).unit, "pct_gdp");

  for (const badView of ["ribbons", "waterfall", "SANKEY", ""]) {
    const parsed = parseBudgetParams(`?view=${encodeURIComponent(badView)}`, RANGE);
    assert.equal(parsed.view, null, `expected view="${badView}" to be ignored`);
  }
  assert.equal(parseBudgetParams("?view=sankey", RANGE).view, "sankey");
  assert.equal(parseBudgetParams("?view=debt", RANGE).view, "debt");
  assert.equal(parseBudgetParams("?view=over-time", RANGE).view, "over-time");
});

test("preset is preserved alongside other params and empty preset is ignored", () => {
  const parsed = parseBudgetParams(
    new URLSearchParams("preset=tcja-full-extension&fy=2030&unit=gdp&view=debt"),
    RANGE,
  );
  assert.deepEqual(parsed, {
    fy: 2030,
    unit: "pct_gdp",
    view: "debt",
    preset: "tcja-full-extension",
  });
  assert.equal(buildBudgetQuery(parsed), "?fy=2030&unit=gdp&view=debt&preset=tcja-full-extension");

  assert.equal(parseBudgetParams("?preset=   ", RANGE).preset, null);
  assert.equal(
    parseBudgetParams({ preset: "corporate-28pct", fy: "1999" }, RANGE).preset,
    "corporate-28pct",
  );
});

test("parameter order in buildBudgetQuery is stable regardless of input order", () => {
  const a = parseBudgetParams("?preset=corporate-28pct&view=debt&unit=dollars&fy=2028", RANGE);
  const b = parseBudgetParams("?fy=2028&preset=corporate-28pct&unit=dollars&view=debt", RANGE);
  const c = buildBudgetQuery({
    preset: "corporate-28pct",
    view: "debt",
    unit: "dollars",
    fy: 2028,
  });

  assert.equal(buildBudgetQuery(a), "?fy=2028&unit=dollars&view=debt&preset=corporate-28pct");
  assert.equal(buildBudgetQuery(b), "?fy=2028&unit=dollars&view=debt&preset=corporate-28pct");
  assert.equal(c, "?fy=2028&unit=dollars&view=debt&preset=corporate-28pct");
});
