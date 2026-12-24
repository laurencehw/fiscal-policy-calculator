import { test } from "node:test";
import assert from "node:assert/strict";
import { packageCsv, packageSvg } from "./packageExport";
import { packageEstimate, type Basis } from "./packageEstimate";
import { resolveCurrentLaw } from "./lawStatus";
import type { BuildRow } from "./types";

function row(build_id: string, label: string, score: number, extra: Partial<BuildRow> = {}): BuildRow {
  return { build_id, label, score, area: "A", source: "CBO", source_date: "Dec 2024", exclusive_groups: [], subsumes: [], illustrative: false, ...extra };
}

const rows = [
  row("a", '📋 Cap, "charitable" deduction (CBO: -$200B)', -200),
  row("b", "Repeal SALT cap", 740.3),
  row("c", "Unpicked", 1),
  row("d", "Own estimate", 50, { cbo_published: false, source: "This repository" }),
  row("e", "Never scored", -30.2, { cbo_published: false, source: "This calculator (no published score)", source_date: "" }),
];
const colors = { ink: "#000", muted: "#555", rule: "#ccc", adds: "#b14c28", reduces: "#1f5e7a", paper: "#fff" };

function est(selected: string[], calculator: Record<string, number>, basis: Basis | null = null) {
  return packageEstimate({
    rows,
    selected,
    law: resolveCurrentLaw(selected, () => null),
    lawNotes: [],
    calculator,
    joint: null,
    basis,
    budgetWindow: "FY2026-2035",
    baseline: "CBO February 2026 baseline",
    snapshot: "2026-12-08",
  });
}

test("the CSV opens with the selected total and its name", () => {
  const e = est(["b", "a"], { a: -174.9 });
  const csv = packageCsv(rows, e, { a: -174.9 }, { link: "https://x.org/build?policies=b,a&v=2026-11-05", dated: "5 November 2026" });
  const lines = csv.trim().split("\n");
  assert.match(lines[0], /^# Calculator total, FY2026-2035 \(subtotal\): -\$174\.9B\. Basis: calculator\./);
  assert.ok(lines.some((l) => /1 of 2 scored/.test(l)));
  assert.ok(lines.some((l) => l === 'a,"Cap, ""charitable"" deduction",-200,CBO,Dec 2024,published,-174.9,yes'));
  assert.ok(lines.some((l) => l === "b,Repeal SALT cap,740.3,CBO,Dec 2024,published,,no"));
  assert.equal(lines.at(-2), "selected_total,\"Calculator total, FY2026-2035 (subtotal)\",,,,calculator,-174.9,");
  assert.equal(lines.at(-1), "other_total,Sum of published list prices (not the selected total),,,,list,540.3,");
  assert.ok(!csv.includes("Unpicked"));
});

test("a calculator total that leaves policies out is labeled a subtotal beside the list prices too", () => {
  const e = est(["b", "a"], { a: -174.9 }, "list");
  const csv = packageCsv(rows, e, { a: -174.9 }, { link: "x", dated: "" });
  assert.match(csv, /other_total,"Calculator total, FY2026-2035 \(subtotal\) \(not the selected total\)",,,,calculator,-174\.9,/);
  assert.match(packageSvg(e, 640, colors).svg, /Not the total above: calculator total, FY2026-2035 \(subtotal\) -\$174\.9B/);
});

test("a list-price CSV marks a price that is the calculator's own score", () => {
  const e = est(["b", "e"], { e: -30.2 }, "list");
  const csv = packageCsv(rows, e, { e: -30.2 }, { link: "x", dated: "" });
  assert.match(csv, /^# Sum of published and calculated list prices: \+\$710\.1B\. Basis: list\./);
  assert.match(csv, /e,Never scored,-30\.2,This calculator \(no published score\),,calculator,-30\.2,yes/);
  assert.match(csv, /Never scored has no published score on file, so its list price is the calculator's own score\./);
});

test("a list-price CSV names unpublished rows and calls the sum mixed", () => {
  const e = est(["b", "d"], {}, "list");
  const csv = packageCsv(rows, e, {}, { link: "x", dated: "" });
  assert.match(csv, /^# Sum of mixed reference prices: \+\$790\.3B\. Basis: list\./);
  assert.match(csv, /d,Own estimate,50,This repository,Dec 2024,unpublished,,yes/);
  assert.match(csv, /Not every list price is a published estimate: Own estimate \(This repository\)/);
});

test("the package picture draws the selected components and names the other total", () => {
  const e = est(["a", "b"], { a: -174.9, b: 740.3 });
  const { svg, height } = packageSvg(e, 640, colors);
  assert.match(svg, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  assert.match(svg, /Cap, &quot;charitable&quot; deduction/);
  assert.match(svg, /Calculator total, FY2026-2035/);
  assert.match(svg, /\+\$565\.4B/);
  assert.match(svg, /Not the total above: sum of published list prices \+\$540\.3B/);
  assert.ok(!svg.includes("Unpicked"));
  assert.ok(height > 2 * 34);
});
