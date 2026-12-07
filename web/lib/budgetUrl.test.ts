import { test } from "node:test";
import assert from "node:assert/strict";
import { PRESET_NODE_MAP } from "./anatomy";
import {
  buildBudgetQuery,
  MAX_BUDGET_PRESETS,
  parseBudgetParams,
  parsePresetList,
  type BudgetUrlState,
} from "./budgetUrl";

const RANGE = { first_year: 1962, last_year: 2036 };

test("parseBudgetParams and buildBudgetQuery round-trip cleanly for empty, single, and multi-preset states", () => {
  const singleState: BudgetUrlState = {
    fy: 2000,
    unit: "pct_gdp",
    view: "over-time",
    basis: "actual",
    fund: "split",
    presets: ["corporate-28pct"],
  };
  const singleQs = buildBudgetQuery(singleState);
  assert.equal(
    singleQs,
    "?fy=2000&unit=gdp&view=over-time&basis=actual&fund=split&preset=corporate-28pct",
  );
  assert.deepEqual(parseBudgetParams(singleQs, RANGE), singleState);

  const multiState: BudgetUrlState = {
    fy: 2026,
    unit: "dollars",
    view: "sankey",
    basis: "baseline",
    fund: "unified",
    presets: ["corporate-28pct", "top-rate-39-6"],
  };
  const multiQs = buildBudgetQuery(multiState);
  assert.equal(
    multiQs,
    "?fy=2026&unit=dollars&view=sankey&basis=baseline&fund=unified&preset=corporate-28pct,top-rate-39-6",
  );
  assert.deepEqual(parseBudgetParams(multiQs, RANGE), multiState);

  // Encoded commas (%2C) also parse into the same list.
  assert.deepEqual(
    parseBudgetParams(
      "?fy=2026&unit=dollars&view=sankey&basis=baseline&fund=unified&preset=corporate-28pct%2Ctop-rate-39-6",
      RANGE,
    ),
    multiState,
  );

  const dollarState: BudgetUrlState = {
    fy: 1962,
    unit: "dollars",
    view: "sankey",
    basis: "baseline",
    fund: null,
    presets: [],
  };
  const dollarQs = buildBudgetQuery(dollarState);
  assert.equal(dollarQs, "?fy=1962&unit=dollars&view=sankey&basis=baseline");
  assert.deepEqual(parseBudgetParams(dollarQs, RANGE), dollarState);

  const emptyState: BudgetUrlState = {
    fy: null,
    unit: null,
    view: null,
    basis: null,
    fund: null,
    presets: [],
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

test("invalid unit, view, basis, and fund values are ignored while valid ones parse", () => {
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
  assert.equal(parseBudgetParams("?view=holders", RANGE).view, "holders");
  assert.equal(buildBudgetQuery({ view: "holders" }), "?view=holders");
  assert.equal(parseBudgetParams("?view=over-time", RANGE).view, "over-time");
  assert.equal(parseBudgetParams("?view=tax-expenditures", RANGE).view, "tax-expenditures");
  assert.equal(buildBudgetQuery({ view: "tax-expenditures" }), "?view=tax-expenditures");

  for (const badBasis of ["projection", "mts", "ACTUAL", "BASELINE", ""]) {
    const parsed = parseBudgetParams(`?basis=${encodeURIComponent(badBasis)}`, RANGE);
    assert.equal(parsed.basis, null, `expected basis="${badBasis}" to be ignored`);
  }
  assert.equal(parseBudgetParams("?basis=baseline", RANGE).basis, "baseline");
  assert.equal(parseBudgetParams("?basis=actual", RANGE).basis, "actual");

  for (const badFund of ["trust", "general", "SPLIT", "UNIFIED", ""]) {
    const parsed = parseBudgetParams(`?fund=${encodeURIComponent(badFund)}`, RANGE);
    assert.equal(parsed.fund, null, `expected fund="${badFund}" to be ignored`);
  }
  assert.equal(parseBudgetParams("?fund=unified", RANGE).fund, "unified");
  assert.equal(parseBudgetParams("?fund=split", RANGE).fund, "split");
});

test("single-id preset URLs stay unchanged and empty preset parses to empty list", () => {
  const parsed = parseBudgetParams(
    new URLSearchParams("preset=tcja-full-extension&fy=2030&unit=gdp&view=debt&basis=actual&fund=split"),
    RANGE,
  );
  assert.deepEqual(parsed, {
    fy: 2030,
    unit: "pct_gdp",
    view: "debt",
    basis: "actual",
    fund: "split",
    presets: ["tcja-full-extension"],
  });
  assert.equal(
    buildBudgetQuery(parsed),
    "?fy=2030&unit=gdp&view=debt&basis=actual&fund=split&preset=tcja-full-extension",
  );

  assert.deepEqual(parseBudgetParams("?preset=   ", RANGE).presets, []);
  assert.deepEqual(
    parseBudgetParams({ preset: "corporate-28pct", fy: "1999" }, RANGE).presets,
    ["corporate-28pct"],
  );
  assert.equal(buildBudgetQuery({ presets: ["corporate-28pct"] }), "?preset=corporate-28pct");
});

test("comma-separated preset parsing preserves order, drops unknown and duplicate ids, and caps at MAX_BUDGET_PRESETS", () => {
  assert.deepEqual(
    parseBudgetParams(
      "?preset=top-rate-39-6,unknown-policy,corporate-28pct,top-rate-39-6,,ss-cap-90pct,not-real",
      RANGE,
    ).presets,
    ["top-rate-39-6", "corporate-28pct", "ss-cap-90pct"],
  );

  assert.deepEqual(
    parsePresetList(" corporate-28pct , , top-rate-39-6 , corporate-28pct "),
    ["corporate-28pct", "top-rate-39-6"],
  );

  // Unknown-only input yields empty list.
  assert.deepEqual(parseBudgetParams("?preset=nope,also-nope", RANGE).presets, []);

  // Custom known set restricts parsing to that set.
  assert.deepEqual(
    parsePresetList("corporate-28pct,top-rate-39-6", { knownPresets: ["top-rate-39-6"] }),
    ["top-rate-39-6"],
  );

  // Cap at MAX_BUDGET_PRESETS (12), keeping the first 12 valid unique ids in order.
  const allKnown = Object.keys(PRESET_NODE_MAP);
  assert.ok(allKnown.length > MAX_BUDGET_PRESETS);
  const fifteen = allKnown.slice(0, MAX_BUDGET_PRESETS + 3);
  const parsedCapped = parseBudgetParams(`?preset=${fifteen.join(",")}`, RANGE);
  assert.equal(parsedCapped.presets.length, MAX_BUDGET_PRESETS);
  assert.deepEqual(parsedCapped.presets, fifteen.slice(0, MAX_BUDGET_PRESETS));

  const builtCapped = buildBudgetQuery({ presets: fifteen });
  assert.equal(builtCapped, `?preset=${fifteen.slice(0, MAX_BUDGET_PRESETS).join(",")}`);
});

test("parameter order in buildBudgetQuery is stable regardless of input order", () => {
  const a = parseBudgetParams(
    "?preset=corporate-28pct,top-rate-39-6&fund=split&basis=actual&view=debt&unit=dollars&fy=2028",
    RANGE,
  );
  const b = parseBudgetParams(
    "?fy=2028&preset=corporate-28pct,top-rate-39-6&unit=dollars&basis=actual&fund=split&view=debt",
    RANGE,
  );
  const c = buildBudgetQuery({
    presets: ["corporate-28pct", "top-rate-39-6"],
    fund: "split",
    basis: "actual",
    view: "debt",
    unit: "dollars",
    fy: 2028,
  });

  const expected =
    "?fy=2028&unit=dollars&view=debt&basis=actual&fund=split&preset=corporate-28pct,top-rate-39-6";
  assert.equal(buildBudgetQuery(a), expected);
  assert.equal(buildBudgetQuery(b), expected);
  assert.equal(c, expected);
});
