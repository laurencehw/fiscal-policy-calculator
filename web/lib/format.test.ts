import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, presets } from "./data";
import {
  capitalized,
  cleanLabel,
  direction,
  dollars,
  listOf,
  money,
  pct,
  plainDescription,
  possessive,
  presetDisplayName,
  shortLabel,
  signed,
  spokenNames,
  spokenSource,
  uncapitalized,
  wholeSentences,
  withArticle,
} from "./format";

test("money carries a sign and one decimal", () => {
  assert.equal(money(4581.937589), "+$4,581.9B");
  assert.equal(money(-302.23), "-$302.2B");
  assert.equal(money(0), "$0.0B");
  assert.equal(money(-0.015), "$0.0B");
  assert.equal(money(0.04), "$0.0B");
  assert.equal(money(-0.05), "-$0.1B");
  assert.equal(money(4581.9, { trillions: true }), "+$4.58T");
  assert.equal(money(-850, { trillions: true }), "-$850.0B");
});

test("a signed number loses its sign when it prints as zero", () => {
  assert.equal(signed(0.0004, 3), "0.000");
  assert.equal(signed(-0.002, 2), "0.00");
  assert.equal(signed(-0.002, 3), "-0.002");
  assert.equal(signed(12.4, 0), "+12");
  assert.equal(signed(0, 2), "0.00");
});

test("a percentage has no minus sign when it prints as zero", () => {
  assert.equal(pct(-0.0004, 2), "0.00%");
  assert.equal(pct(-0.32, 2), "-0.32%");
  assert.equal(pct(8.4), "8.4%");
  assert.equal(pct(0), "0.0%");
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

test("a sentence names the organization with its article and leaves the document out", () => {
  assert.equal(spokenSource("CBO/JCT (pub. 60557), Option 63"), "CBO and JCT");
  assert.equal(spokenSource("CBO, Options 2025-2034, Option 62 alternative 1"), "CBO");
  assert.equal(spokenSource("Tax Foundation (Options 3.0, Option 28)"), "Tax Foundation");
  assert.equal(spokenSource("Tax Policy Center"), "the Tax Policy Center");
  assert.equal(
    spokenSource("CRFB / Tax Foundation / Yale Budget Lab"),
    "the Committee for a Responsible Federal Budget, Tax Foundation and the Yale Budget Lab",
  );
  assert.equal(possessive(spokenSource("JCT (JCX-18-22)")), "JCT's");
  assert.equal(possessive("Example Actuaries"), "Example Actuaries'");
  assert.equal(capitalized(possessive(spokenSource("Tax Policy Center"))), "The Tax Policy Center's");
  assert.equal(uncapitalized("Different scoring rules"), "different scoring rules");
});

test("a search description ends with a sentence, never inside a figure", () => {
  const text = "Adds $799.6B to the deficit. Keep the credit (sec. 24) after 2025. Published estimate: $693B over ten years.";
  assert.equal(wholeSentences(text, 200), text);
  assert.equal(wholeSentences(text, 95), "Adds $799.6B to the deficit. Keep the credit (sec. 24) after 2025.");
  // One long sentence ends at a word, and never at a figure whose unit is the next word.
  assert.equal(wholeSentences("Takes the tariffs on steel back to 2024", 30), "Takes the tariffs on steel\u2026");
  assert.equal(wholeSentences("Raises about $1.4 trillion over the ten years", 20), "Raises about\u2026");
  for (const row of presets()) {
    const cut = wholeSentences(plainDescription(row.description), 150);
    assert.ok(cut.length <= 150 && /([.!?)]|[a-z]\u2026)$/.test(cut), `${row.id}: ${cut}`);
  }
});

test("every organization behind a published figure has a name a sentence can use", () => {
  // A new one fails here until someone decides whether it takes "the" (SPOKEN_NAMES in format.ts).
  const decided = new Set([
    "CBO",
    "JCT",
    "Treasury",
    "Tax Foundation",
    "the Committee for a Responsible Federal Budget",
    "the Congressional Research Service",
    "the Joint Committee on Taxation",
    "the Tax Policy Center",
    "the Budget Lab at Yale",
    "the Yale Budget Lab",
  ]);
  const sources = [
    ...presets().filter((p) => p.cbo_published).map((p) => p.cbo_source ?? ""),
    ...buildCatalog().filter((r) => r.cbo_published !== false).map((r) => r.source),
  ];
  assert.ok(sources.length > 60);
  for (const source of sources) {
    const names = spokenNames(source);
    assert.ok(names.length > 0 && names.every((name) => decided.has(name)), source);
  }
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
