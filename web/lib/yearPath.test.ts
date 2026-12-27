import { test } from "node:test";
import assert from "node:assert/strict";
import { preset, presets } from "./data";
import { activeYears, quietYears, sameEveryYear } from "./yearPath";

const path = (...amounts: number[]) => amounts.map((final_effect, i) => ({ year: 2026 + i, final_effect }));
const exported = (id: string) => preset(id)!.conventional.year_by_year;

test("a yearly average says which years of the window the proposal leaves alone", () => {
  assert.equal(quietYears(path(-1, -2, -3)), "");
  assert.equal(quietYears(path(0, 0, -3)), "the deficit does not change before FY2028");
  assert.equal(quietYears(path(-1, 0, 0)), "the deficit does not change after FY2026");
  assert.equal(quietYears(path(0, 4, 0)), "the deficit does not change before FY2027 or after FY2027");
  assert.equal(quietYears(path(0, 0, 0)), "");
  assert.equal(quietYears([]), "");
  // An amount the page prints as $0.0B is no change to a reader.
  assert.equal(quietYears(path(0.01, -3, -3)), "the deficit does not change before FY2027");
  // A year near zero in the middle does not cut the path short.
  assert.deepEqual(activeYears(path(0, 2.2, -0.01, -8.4)), { first: 2027, last: 2029 });
});

test("a repeated amount is told from a path that only moves a little", () => {
  assert.equal(sameEveryYear(path(-138.1, -138.1, -138.1)), true);
  assert.equal(sameEveryYear(path(0.6958, 0.6958, 0.6958)), true);
  assert.equal(sameEveryYear(path(0.68, 0.7, 0.72)), false);
  assert.equal(sameEveryYear(path(2.3, 2.3, 2.4)), false);
  assert.equal(sameEveryYear(path(0, 0, 0)), false);
  assert.equal(sameEveryYear(path(5)), false);
});

test("the exported proposals carry the note their path calls for", () => {
  assert.equal(quietYears(exported("cap-employer-health-exclusion")), "the deficit does not change before FY2030");
  assert.equal(quietYears(exported("corporate-28pct")), "");
  // A tariff's yearly amount moves with imports and with how far buyers have switched.
  assert.equal(sameEveryYear(exported("tariff-china-60pct")), false);
  assert.equal(sameEveryYear(exported("corporate-28pct")), false);
  for (const { id } of presets()) {
    const rows = exported(id);
    assert.ok(!(sameEveryYear(rows) && quietYears(rows)), `${id} cannot both start late and repeat one amount`);
  }
});
