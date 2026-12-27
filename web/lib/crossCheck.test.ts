import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import {
  MODELS,
  REGISTERED_OUTCOME,
  calculatorFigures,
  closeSentence,
  gainsNotes,
  gapNote,
  optionsLeftOut,
  payrollNote,
  scoredOptions,
} from "./crossCheck";
import { crossCheck, evidence, scorecardEntries } from "./data";

const data = crossCheck()!;

test("the report's eleven options are scored or have a reason", () => {
  assert.ok(data, "site_data/validation/cross_check.json is exported");
  assert.deepEqual(scoredOptions(data).map((o) => o.number), [1, 2, 4, 6, 11]);
  assert.equal(optionsLeftOut(data).length, 6);
  // The page says so of the first option in the table alone, and of two cells that they are marked "after".
  assert.deepEqual(data.options.filter((o) => o.read_before).map((o) => o.number), [scoredOptions(data)[0].number]);
  const cells = scoredOptions(data).flatMap((o) => MODELS.map((m) => ({ model: m, note: gapNote(o, m) })));
  assert.deepEqual(cells.filter((c) => c.note.endsWith("after")).map((c) => c.model), ["tax_simulator", "tax_simulator"]);
  assert.equal(data.options.length, 11);
});

test("a cell names the calculator's figure and the size of the gap", () => {
  const byNumber = new Map(scoredOptions(data).map((o) => [o.number, o]));
  assert.deepEqual(calculatorFigures(byNumber.get(1)!), ["-$435.5B before", "-$333.7B after"]);
  assert.deepEqual(calculatorFigures(byNumber.get(6)!), ["-$158.6B", "no response"]);
  assert.equal(gapNote(byNumber.get(1)!, "tax_simulator"), "5.2% smaller");
  assert.equal(gapNote(byNumber.get(2)!, "tax_calculator"), "2.9% larger");
  assert.equal(gapNote(byNumber.get(11)!, "tax_simulator"), "15.8% smaller, after");
});

test("the sentences say what the table shows", () => {
  assert.equal(
    closeSentence(data),
    "On three of the five options the calculator, before its responses, is within 7% of both models.",
  );
  const gains = gainsNotes(data, scorecardEntries());
  assert.match(gains[0], /80% apart/);
  assert.match(gains[1], /\+\$210\.0B before its response, between the two\. The response then takes back 79% of the cost/);
  assert.match(gains[1], /10\.5% from CBO's figure/);
  assert.doesNotMatch(gainsNotes(data, [])[1], /CBO/);
  assert.match(payrollNote(data), /within 5% of both models/);
  assert.match(payrollNote(data), /31% of the new tax in the calculator, 15% in Tax-Simulator and 1% in Tax-Calculator/);
});

test("the count of gaps inside their ranges is the plan's", () => {
  const plan = fs.readFileSync(new URL("../../planning/lanes/REVIEW_crs_cross_check.md", import.meta.url), "utf-8");
  assert.match(plan, /\*\*Six of the eight new gaps are inside the range written down for them\. Both misses are on the gains\s+option\.\*\*/);
  assert.match(REGISTERED_OUTCOME, /eight new gaps/);
  assert.match(REGISTERED_OUTCOME, /Six are inside/);
});

test("the two models are in no kind of check", () => {
  const text = JSON.stringify([evidence(), scorecardEntries()]);
  assert.ok(!text.includes("R49052"));
  for (const model of MODELS) assert.ok(!text.includes(data.models[model].name));
});
