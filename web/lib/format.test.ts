import { test } from "node:test";
import assert from "node:assert/strict";
import { cleanLabel, direction, dollars, listOf, money, plainDescription, presetDisplayName, shortLabel, withArticle } from "./format";

test("money carries a sign and one decimal", () => {
  assert.equal(money(4581.937589), "+$4,581.9B");
  assert.equal(money(-302.23), "-$302.2B");
  assert.equal(money(0), "$0.0B");
  assert.equal(money(4581.9, { trillions: true }), "+$4.58T");
  assert.equal(money(-850, { trillions: true }), "-$850.0B");
});

test("an amount takes the article it has when read aloud", () => {
  for (const amount of ["$8.0B", "$84.8B", "$899.6B", "$8,100.0B", "$11.7B", "$18.2B", "$11,500.0B"]) {
    assert.equal(withArticle(amount), `an ${amount}`);
  }
  for (const amount of ["$103.7B", "$1.0B", "$110.4B", "$180.4B", "$1,180.0B", "$75.0B"]) {
    assert.equal(withArticle(amount), `a ${amount}`);
  }
});

test("a list of names reads as a sentence does", () => {
  assert.equal(listOf([]), "");
  assert.equal(listOf(["A"]), "A");
  assert.equal(listOf(["A", "B"]), "A and B");
  assert.equal(listOf(["A", "B", "C"]), "A, B and C");
});

test("direction reads the deficit convention", () => {
  assert.equal(direction(10), "adds to the deficit");
  assert.equal(direction(-10), "reduces the deficit");
});

test("labels lose the emoji and the Markdown escapes", () => {
  assert.equal(cleanLabel("🏛️ TCJA Full Extension (CBO: $4.6T)"), "TCJA Full Extension (CBO: $4.6T)");
  assert.equal(shortLabel("🏛️ TCJA Full Extension (CBO: $4.6T)"), "TCJA Full Extension");
  assert.equal(cleanLabel("Repeal the \\$10K SALT cap"), "Repeal the $10K SALT cap");
  assert.equal(shortLabel("📋 Repeal SALT Cap"), "Repeal SALT Cap");
});

test("presetDisplayName prefers display_name and falls back to shortLabel", () => {
  assert.equal(
    presetDisplayName({
      name: "🏢 Biden Corporate 28% (Treasury: -$1.35T)",
      display_name: "Biden Corporate 28%",
    }),
    "Biden Corporate 28%",
  );
  assert.equal(
    presetDisplayName({ name: "🏢 Biden Corporate 28% (Treasury: -$1.35T)" }),
    "Biden Corporate 28%",
  );
  assert.equal(
    presetDisplayName({ name: "🌱 Carbon Tax \\$50/ton (-$1.88T)", display_name: "" }),
    "Carbon Tax $50/ton",
  );
  assert.equal(
    presetDisplayName({ name: "🏛️ TCJA Full Extension (CBO: $4.6T)", display_name: null }),
    "TCJA Full Extension",
  );
});

test("dollars rounds to whole dollars with a sign", () => {
  assert.equal(dollars(28272.51), "+$28,273");
  assert.equal(dollars(-1274.4), "-$1,274");
  assert.equal(dollars(0.3), "$0");
});

test("plainDescription drops Markdown and status emoji", () => {
  assert.equal(
    plainDescription("Raises \\$5B. **No official score**: a *combined* package, a 🟡 reconstruction."),
    "Raises $5B. No official score: a combined package, a reconstruction.",
  );
  assert.equal(plainDescription("2 * 3 and 4 * 5"), "2 * 3 and 4 * 5");
});
