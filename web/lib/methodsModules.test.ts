import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { DATA_DIR, methodsModules, parameters, preset } from "./data";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));

const EXPECTED_MODULE_ORDER = [
  "individual_income",
  "capital_gains",
  "surtax",
  "receipts_timing",
  "corporate",
  "bonus_depreciation",
  "buyback_tax",
  "foreign_income",
  "estate",
  "payroll",
  "credits",
  "monthly_child_credit",
  "salt_deduction",
  "tax_limit",
  "standard_deduction",
  "tariffs",
  "health",
  "employer_health",
  "enforcement",
  "macro_feedback",
] as const;

// Pre-existing percentage literals in untouched prose on web/app/methods/page.tsx.
const PREEXISTING_METHODS_PCT_LINES: readonly string[] = [
  "Top Rate to 39.6%",
  "The 28% corporate rate therefore raises less once the economy responds.",
  "same sign, losing about 29% of its conventional score to feedback against",
  "the 28% corporate rate, its feedback within the ten years is close to Tax Foundation",
];

test("methods-modules.json ships every engine module in the required order", () => {
  const filePath = path.join(DATA_DIR, "methods-modules.json");
  assert.ok(fs.existsSync(filePath), "expected site_data/methods-modules.json to exist");

  const data = methodsModules();
  assert.equal(data.schema, "fiscal-policy-calculator/methods-modules/v1");
  assert.deepEqual(
    data.modules.map((mod) => mod.id),
    [...EXPECTED_MODULE_ORDER],
  );

  for (const mod of data.modules) {
    const presetFile = path.join(DATA_DIR, "presets", `${mod.worked_example}.json`);
    assert.ok(fs.existsSync(presetFile), `${mod.id}: missing preset file for ${mod.worked_example}`);
    assert.ok(preset(mod.worked_example), `${mod.id}: preset(${mod.worked_example}) returned null`);
  }
});

test("a number without a source is an assumption of mine, which is what the module tables call it", () => {
  const provenance = new Map(parameters().map((param) => [param.id, param.provenance]));
  const unsourced = methodsModules().modules.flatMap((mod) => mod.parameters).filter((param) => !param.source);
  assert.ok(unsourced.length > 0, "expected at least one parameter without a source");
  for (const param of unsourced) assert.equal(provenance.get(param.id), "assumption", param.id);
});

test("ModuleReference.tsx and methods/page.tsx contain no new hardcoded percentage or dollar figures", () => {
  const moduleRefSource = fs.readFileSync(
    path.join(WEB_DIR, "components", "ModuleReference.tsx"),
    "utf8",
  );
  assert.doesNotMatch(moduleRefSource, /\d%/, "ModuleReference.tsx must not contain digit + %");
  assert.doesNotMatch(moduleRefSource, /\$\d/, "ModuleReference.tsx must not contain $ + digit");
  assert.doesNotMatch(moduleRefSource, /["']use client["']/, "ModuleReference.tsx must stay a server component");
  assert.doesNotMatch(moduleRefSource, /dangerouslySetInnerHTML/, "ModuleReference.tsx must not use dangerouslySetInnerHTML");
  assert.doesNotMatch(moduleRefSource, /[\u2013\u2014]/, "ModuleReference.tsx must not contain em/en dashes");

  const methodsSource = fs.readFileSync(
    path.join(WEB_DIR, "app", "methods", "page.tsx"),
    "utf8",
  );
  assert.doesNotMatch(methodsSource, /\$\d/, "methods/page.tsx must not contain $ + digit");

  const unexpectedPctLines: string[] = [];
  methodsSource.split(/\r?\n/).forEach((line, index) => {
    if (!/\d%/.test(line)) return;
    if (PREEXISTING_METHODS_PCT_LINES.some((allowed) => line.includes(allowed))) return;
    unexpectedPctLines.push(`app/methods/page.tsx:${index + 1}: ${line.trim()}`);
  });
  assert.deepEqual(
    unexpectedPctLines,
    [],
    `Unexpected digit + % literal(s) in methods/page.tsx:\n${unexpectedPctLines.join("\n")}`,
  );
});
