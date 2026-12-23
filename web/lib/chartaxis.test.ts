import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { zeroAxis } from "@/lib/chartaxis";

test("the year chart's axis always reaches zero, on round steps", () => {
  const { ticks } = zeroAxis([-25.2, -26.3, -35.6]);
  assert.equal(ticks[ticks.length - 1], 0);
  assert.ok(ticks[0] <= -35.6);
  const steps = ticks.slice(1).map((t, i) => t - ticks[i]);
  assert.ok(steps.every((s) => Math.abs(s - steps[0]) < 1e-9));
  assert.deepEqual(ticks, [-40, -30, -20, -10, 0]);
});

test("mixed and positive paths keep zero inside the axis", () => {
  const pos = zeroAxis([120, 460]).ticks;
  assert.equal(pos[0], 0);
  assert.ok(pos[pos.length - 1] >= 460);
  const mixed = zeroAxis([-30, 80]).ticks;
  assert.ok(mixed.includes(0) && mixed[0] <= -30 && mixed[mixed.length - 1] >= 80);
});

// The 2021 child credit gives every fifth of families between $334 and $506. An axis cut to
// those values ran from -$330 to -$550 and showed the top fifth getting almost nothing.
test("a tax cut of similar size for every group is still drawn from zero", () => {
  const { ticks } = zeroAxis([-506, -414, -448, -476, -334]);
  assert.deepEqual(ticks, [-600, -400, -200, 0]);
});

test("both bar charts on a proposal page take their axis from zeroAxis", () => {
  for (const file of ["YearChart", "WhoPays"]) {
    const source = readFileSync(new URL(`../components/${file}.tsx`, import.meta.url), "utf8");
    assert.match(source, /<BarChart/, file);
    assert.match(source, /zeroAxis\(rows\.map\(\(r\) => r\.value\)\)/, file);
  }
});
