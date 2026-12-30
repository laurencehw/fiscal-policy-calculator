import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import {
  MODELS,
  REGISTERED_OUTCOME,
  closeSentence,
  gainsNotes,
  optionsLeftOut,
  ownFigure,
  payrollNote,
  scoredOptions,
} from "./crossCheck";
import { crossCheck, evidence, scorecardEntries } from "./data";

const data = crossCheck()!;

test("the report's eleven options are scored or have a reason", () => {
  assert.ok(data, "site_data/validation/cross_check.json is exported");
  assert.deepEqual(scoredOptions(data).map((o) => o.number), [1, 2, 4, 6, 11]);
  assert.equal(optionsLeftOut(data).length, 6);
  // The page says so of the first option in the table alone, and of two cells that they say "after responses".
  assert.deepEqual(data.options.filter((o) => o.read_before).map((o) => o.number), [scoredOptions(data)[0].number]);
  const cells = scoredOptions(data).flatMap((o) => MODELS.map((m) => ({ model: m, note: ownFigure(o, m) })));
  assert.deepEqual(
    cells.filter((c) => c.note.includes("after responses")).map((c) => c.model),
    ["tax_simulator", "tax_simulator"],
  );
  assert.equal(data.options.length, 11);
});

test("a cell names the calculator's figure on the model's years and the size of the gap", () => {
  const byNumber = new Map(scoredOptions(data).map((o) => [o.number, o]));
  assert.equal(ownFigure(byNumber.get(1)!, "tax_simulator"), "mine -$489.0B, 6.4% larger");
  assert.equal(ownFigure(byNumber.get(1)!, "tax_calculator"), "mine -$507.6B, 9.2% larger");
  // The money of the last of the four years arrives by fiscal 2030, so both kinds of year have all of it.
  // It was -$158.6B until the calculator had the two rules on gifts to charity (REVIEW_gift_rules.md), and
  // -$138.9B until the returns had CBO's incomes of each year (REVIEW_incomes_of_each_year.md).
  assert.equal(ownFigure(byNumber.get(6)!, "tax_simulator"), "mine -$129.5B, 16.7% smaller");
  assert.equal(ownFigure(byNumber.get(6)!, "tax_calculator"), "mine -$129.5B, 21.0% smaller");
  assert.equal(ownFigure(byNumber.get(2)!, "tax_calculator"), "mine +$3,008.2B, 2.8% larger");
  assert.equal(ownFigure(byNumber.get(11)!, "tax_simulator"), "mine -$2,005.1B after responses, 16.5% smaller");
});

test("the sentences say what the table shows", () => {
  assert.equal(
    closeSentence(data),
    "On two of the five options the calculator, before its responses, is within 10% of both models.",
  );
  const gains = gainsNotes(data, scorecardEntries());
  assert.match(gains[0], /80% apart/);
  assert.match(gains[1], /on calendar years 2026 to 2035, the calculator gives \+\$219\.3B before its response, between the two/);
  assert.match(gains[1], /The response then takes back 83% of the cost/);
  assert.match(gains[1], /16\.0% from CBO's figure/);
  assert.doesNotMatch(gainsNotes(data, [])[1], /CBO/);
  assert.match(payrollNote(data), /the calculator has 19% to 21% more new payroll tax than the two models\./);
  for (const m of MODELS) {
    const { calculator, model } = data.social_security.payroll_tax_billions[m];
    assert.ok(calculator > model, `${m}: the sentence says more`);
  }
  assert.match(payrollNote(data), /40% of the new tax in the calculator, 15% in Tax-Simulator and 1% in Tax-Calculator/);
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
