import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { axisMoney } from "@/lib/baseline";
import { labelRoom, nameAxis, tickDigits, verticalAxis, zeroAxis } from "@/lib/chartaxis";
import { dollars } from "@/lib/format";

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

// Two decimals for every axis gave 0.00% five times on the insulin cap's page, and
// 0.00, 0.04, 0.09, 0.14 and 0.18 on the auto tariff's.
test("an axis prints as many decimals as its steps need", () => {
  const labels = (...args: Parameters<typeof verticalAxis>) => {
    const { ticks, tickFormatter } = verticalAxis(...args);
    return ticks.map(tickFormatter);
  };
  assert.deepEqual(labels([0.0017, 0.0019, 0.0002]), ["0.0000%", "0.0005%", "0.0010%", "0.0015%", "0.0020%"]);
  assert.deepEqual(labels([-0.145, -0.167, -0.012]), ["-0.20%", "-0.15%", "-0.10%", "-0.05%", "0.00%"]);
  assert.deepEqual(labels([5.8, 7.1]), ["0%", "2%", "4%", "6%", "8%"]);
  assert.deepEqual(labels([-0.4, 0.3], (tick, digits) => `${tick.toFixed(digits)} pt`), ["-0.4 pt", "-0.2 pt", "0.0 pt", "0.2 pt", "0.4 pt"]);
  assert.deepEqual(labels([1853, 3115], axisMoney), ["$0", "$1T", "$2T", "$3T", "$4T"]);
  assert.equal(tickDigits([0, 0.25, 0.5]), 2);
});

test("the economy, baseline and generations charts take their labels from their own steps", () => {
  for (const file of ["EconomicEffects", "BaselineChart", "Generations"]) {
    const source = readFileSync(new URL(`../components/${file}.tsx`, import.meta.url), "utf8");
    assert.match(source, /verticalAxis\(rows\./, file);
    assert.doesNotMatch(source, /tickFormatter=\{/, file);
  }
});

test("both bar charts on a proposal page take their axis from zeroAxis", () => {
  for (const file of ["YearChart", "WhoPays"]) {
    const source = readFileSync(new URL(`../components/${file}.tsx`, import.meta.url), "utf8");
    assert.match(source, /<BarChart/, file);
    assert.match(source, /zeroAxis\(rows\.map\(\(r\) => r\.value\)\)/, file);
  }
});

// All 20 names of the tenths of households were turned and set at 10 pixels, on a computer with room to spare.
test("the names under the bars stay level while they fit, and are turned together when one does not", () => {
  const fifths = ["Lowest Quintile", "Second Quintile", "Middle Quintile", "Fourth Quintile", "Top Quintile"];
  assert.deepEqual(nameAxis(fifths, 160), { turned: false, height: 26 }, "one line each on a computer");
  assert.deepEqual(nameAxis(fifths, 90), { turned: false, height: 40 }, "a name with a space may take two lines");
  assert.equal(nameAxis(fifths, 58).turned, true, "no word may be wider than the space of its bar");
  const long = nameAxis(["Under $10K", "$10K-$20K", "$1M and over"], 30);
  const short = nameAxis(["<$10K", "$10K", ">$1M"], 30);
  assert.ok(long.turned && short.turned && long.height > short.height, "a turned axis is as tall as its longest name needs");
});

// The page on ending the Social Security cap showed "+$150,000" without its plus sign.
test("an axis is as wide as its longest label, sign included", () => {
  const usual = zeroAxis([336, 28_493]).ticks.map(dollars);
  assert.equal(labelRoom(usual), 64);
  const large = zeroAxis([131, 7_281, 39_229, 151_157]).ticks.map(dollars);
  assert.ok(large.includes("+$150,000"));
  assert.ok(labelRoom(large) > 64);
  assert.equal(labelRoom(["-$200,000"]), labelRoom(large));
});

test("every chart sets its axis text in the same type", () => {
  for (const file of ["YearChart", "BaselineChart", "EconomicEffects", "Generations", "StateExplorer", "SocialSecurity", "WhoPays"]) {
    const source = readFileSync(new URL(`../components/${file}.tsx`, import.meta.url), "utf8");
    const axes = source.match(/<[XY]Axis\b/g)?.length ?? 0;
    assert.ok(axes >= 2, `${file} draws its axes with recharts`);
    assert.equal(source.match(/tick=\{(AXIS_TEXT|\{ \.\.\.AXIS_TEXT)/g)?.length, axes, `${file} has an axis with its own type`);
  }
});
