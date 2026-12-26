import { test } from "node:test";
import assert from "node:assert/strict";
import { axisMoney, deficitPaths, gdpShareLine, pathGap, shareOfGdp, sum, trillions } from "./baseline";
import { baseline, preset } from "./data";

test("the February 2026 baseline deficit is $23.1T and the chart gap is the headline", () => {
  const file = baseline();
  const total = sum(file.years.map((row) => -row.deficit_billions));
  assert.ok(Math.abs(total - 23143.3) < 0.05, String(total));
  assert.equal(trillions(total), "$23.1T");

  const scored = preset("tcja-full-extension");
  assert.ok(scored);
  const points = deficitPaths(
    file.years,
    scored.conventional.year_by_year.map((row) => ({ year: row.year, value: row.final_effect })),
  );
  const gap = pathGap(points);
  assert.ok(Math.abs(gap - scored.conventional.ten_year_deficit_impact) < 0.01, `${gap} vs ${scored.conventional.ten_year_deficit_impact}`);
  assert.equal(points.length, scored.conventional.year_by_year.length);
});

test("axis labels stay short enough for a phone and print each tick exactly", () => {
  assert.deepEqual([0, 750, 1500, 2250, 20000].map(axisMoney), ["$0", "$750B", "$1.5T", "$2.25T", "$20T"]);
  assert.equal(axisMoney(-400), "-$400B");
});

test("a ten-year figure as a share of GDP sums both sides over the same years", () => {
  const years = [
    { fiscal_year: 2026, deficit_billions: 0, debt_held_by_public_billions: 0, nominal_gdp_billions: 1000 },
    { fiscal_year: 2027, deficit_billions: 0, debt_held_by_public_billions: 0, nominal_gdp_billions: 3000 },
  ];
  assert.equal(shareOfGdp(years, [{ year: 2026, value: -10 }, { year: 2027, value: -30 }]), -1);
  // A year the baseline does not carry means no share rather than a wrong one.
  assert.equal(shareOfGdp(years, [{ year: 2025, value: -10 }, { year: 2026, value: -10 }]), null);
  assert.equal(shareOfGdp(years, []), null);
  assert.equal(gdpShareLine(-0.2634, "FY2026-2035"), "0.26% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(0.0421, "FY2026-2035"), "0.04% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(0.0604, "FY2026-2035"), "0.06% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(0.0042, "FY2026-2035"), "0.004% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(0.0005, "FY2026-2035"), "0.001% of GDP over FY2026-2035");
  // $1.2B over ten years, the insulin cap for private insurance, is not nothing.
  assert.equal(gdpShareLine(0.0003, "FY2026-2035"), "less than 0.001% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(-0.0003, "FY2026-2035"), "less than 0.001% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(0, "FY2026-2035"), "0.000% of GDP over FY2026-2035");
  assert.equal(gdpShareLine(1.234, "FY2026-2035"), "1.2% of GDP over FY2026-2035");
});

test("the corporate 28% preset's conventional score is a fraction of a percent of GDP", () => {
  const c = preset("corporate-28pct")!.conventional;
  const share = shareOfGdp(
    baseline().years,
    c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect })),
  );
  assert.ok(share !== null && share < 0 && share > -1, `share ${share}`);
});
