import assert from "node:assert/strict";
import test from "node:test";
import { cbo2027Blind } from "./data";
import { blindLog, gapPhrase, headlinePair, surtaxTable } from "./cbo2027";

test("a gap says which side of the published score the calculator is on", () => {
  assert.equal(gapPhrase(32.8), "32.8% low");
  assert.equal(gapPhrase(-11.0), "11.0% high");
  assert.equal(gapPhrase(0.04), "0.0%");
});

test("the frozen December 2026 result keeps its as-entered headline beside the corrected one", () => {
  const blind = cbo2027Blind();
  assert.ok(blind, "site_data/validation/cbo2027_blind.json is exported");
  assert.deepEqual(headlinePair(blind), { entered: "16.8%", corrected: "13.1%" });
  assert.equal(blind.repeat_designs.scored, 14);
  assert.equal(blind.rows.length, 15);
  assert.equal(blind.rows.filter((r) => r.group === "new").length, 1);
});

test("all three surtaxes show both readings, and the new threshold crosses the benchmark", () => {
  const blind = cbo2027Blind();
  assert.ok(blind);
  const table = surtaxTable(blind);
  assert.equal(table.length, 3);
  assert.deepEqual(
    table.map(({ row }) => [gapPhrase(row.percent_difference), gapPhrase(row.corrected_percent_difference as number)]),
    [
      ["32.8% low", "2.9% low"],
      ["29.5% low", "7.6% low"],
      ["10.9% low", "11.0% high"],
    ],
  );
  assert.equal(table[2].row.group, "new");
});

test("six rows carry an approved note and the card text quotes both averages", () => {
  const blind = cbo2027Blind();
  assert.ok(blind);
  assert.equal(blind.rows.filter((r) => r.gap_note).length, 6);
  const text = blind.card.paragraphs.join(" ");
  assert.match(text, /16\.8%/);
  assert.match(text, /13\.1%/);
});

test("the log gives reasons a reader can follow, and the record of each study", () => {
  const blind = cbo2027Blind();
  assert.ok(blind);
  const log = blindLog(blind);
  assert.ok(log.studied.length > 0);
  // Words and file names from the project's own planning notes, which mean nothing to a reader.
  const internal = /\blanes?\b|\bBT\d\b|\.md\b|outturn/i;
  for (const { why, record } of log.studied) {
    // The page swaps this opening for "Their gaps were" when one study covers several rows.
    assert.match(why, /^Its gap was /);
    assert.doesNotMatch(why, internal);
    assert.ok(record?.startsWith("planning/lanes/"), why);
  }
  for (const { question, waitsOn } of log.open) assert.doesNotMatch(`${question} ${waitsOn}`, internal);
});
