import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, packageJoint, preset } from "./data";
import { total } from "./package";
import { calculatorTotal, interactionNotes, tierSentence, type PackageJoint } from "./packageJoint";

const rows = buildCatalog();
const joint = packageJoint();
const calculator: Record<string, number> = {};
const tiers: Record<string, string> = {};
for (const r of rows) {
  const c = preset(r.build_id)?.conventional;
  if (c && typeof c.ten_year_deficit_impact === "number") {
    calculator[r.build_id] = c.ten_year_deficit_impact;
    tiers[r.build_id] = c.credibility?.own_row_tier ?? "none";
  }
}

test("supported set: the measured overlap is applied and nothing is left out", () => {
  const s = ["top-rate-39-6", "salt-cap-repeal"];
  const t = calculatorTotal(rows, s, calculator, joint, tiers);
  assert.ok(t);
  assert.deepEqual(t.excluded, []);
  assert.equal(t.overlaps.length, 1);
  const o = t.overlaps[0];
  assert.equal(o.reference, "top-rate-39-6");
  assert.ok(o.share < 0, "less revenue together than apart");
  assert.ok(o.billions > 0, "so the deficit is higher");
  assert.equal(t.value, calculator["top-rate-39-6"] + calculator["salt-cap-repeal"] + o.billions);
  // The pre-registered figures: list-price sum +$923.1B, calculator total +$481.2B.
  // The list price of the SALT repeal moved on 25 December 2026 from Penn Wharton's
  // +$1,169.0B, on the 2017 law made permanent, to Tax Foundation's +$916.3B on today's.
  // The 39.6% preset's calculator score has moved twice since: +$546.7B after lane
  // SSG, +$390.6B after lane REVIEW_income_class_split. The overlap is a share of that
  // score, so it moves with it; the share itself did not. The SALT score has counted
  // people who would start to itemize since 26 December 2026, which made it +$825.7B.
  // Both scores have counted their money in the fiscal year it arrives in since 27
  // December 2026, and fewer dollars respond to the rate, which made it +$747.5B. The new
  // household file of 28 December 2026 has more income in the top bracket, so about the same
  // overlap is 10.4% of what the rate raises there (16.3% before), and the total was +$721.8B.
  // The 39.6% rate raises $513.5B since its income comes from CBO's brackets, the same day,
  // which made it +$649.5B. The two rules on gifts to charity of 29 December 2026 took
  // $58.9B off the SALT score. The same day the rate came before the minimum tax. Without the
  // cap more people owe that tax, and the higher rate collects less from them: the overlap is
  // 14.1% of what the rate raises, on incomes that grow kind by kind. Since the household file has
  // the IRS's amount of each kind of income, the same day again, it is 16.2%. CBO's incomes of each
  // year, 30 December 2026, took the SALT score to +$1,085.9B and the total from +$620.4B to +$655.3B.
  // With CBO's people and incomes of each year in the household file, 1 January 2027, it is 14.8%.
  assert.equal(Math.round(total(rows, s) * 10) / 10, 670.4);
  assert.equal(Math.round(t.value * 10) / 10, 648.1);
  const notes = interactionNotes(rows, s, joint);
  assert.equal(notes.length, 1);
  assert.match(notes[0], /about 15% of the standalone effect of Top Rate/);
  assert.doesNotMatch(notes.join(" "), /not modeled/);
});

test("the childless credit adds to a rate and a SALT change with no further overlap", () => {
  const s = ["top-rate-39-6", "salt-cap-repeal", "eitc-childless-expansion"];
  const t = calculatorTotal(rows, s, calculator, joint, tiers);
  assert.ok(t);
  assert.equal(t.overlaps.length, 1);
  assert.equal(Math.round(total(rows, s) * 10) / 10, 813.6);
  assert.equal(Math.round(t.value * 10) / 10, 788.6);
  // The law keeps the credit apart from the other two, so only their own overlap is named.
  const notes = interactionNotes(rows, s, joint);
  assert.equal(notes.length, 1);
  assert.doesNotMatch(notes[0], /EITC/);
});

test("a pair the calculator adds by construction is never called no interaction", () => {
  // Packages saved before December 23, 2026 carry this kind for a rate beside a credit.
  const saved: PackageJoint = {
    ...joint,
    pairs: joint.pairs.map((p) =>
      p.a === "eitc-childless-expansion" && p.b === "top-rate-39-6" ? { ...p, kind: "structurally_additive" } : p,
    ),
  };
  const text = interactionNotes(rows, ["top-rate-39-6", "eitc-childless-expansion"], saved).join(" ");
  assert.match(text, /one after the other, so it cannot see an overlap between them/);
  assert.match(text, /which does not mean there is none/);
  assert.doesNotMatch(text, /no interaction/i);
});

test("unsupported set: two tariffs are summed and the shared base is named", () => {
  const s = ["tariff-china-60pct", "tariff-auto-25pct"];
  const t = calculatorTotal(rows, s, calculator, joint, tiers);
  assert.ok(t);
  assert.deepEqual(t.overlaps, []);
  assert.equal(t.value, s.reduce((sum, id) => sum + calculator[id], 0));
  const text = interactionNotes(rows, s, joint).join(" ");
  assert.match(text, /\(tariffs\)/);
  assert.match(text, /no joint model/);
});

test("options in one program are named once, together", () => {
  const medicare = ["medicare-part-b-premiums", "medicare-advantage-benchmarks", "medicare-hospital-outpatient", "medicare-graduate-education"];
  const [note, rest] = interactionNotes(rows, [...medicare, "defense-budget-cut"], joint);
  assert.equal(
    note,
    "These act on the same tax or program and have no joint model, so their sum is not a joint score: Raise Medicare Part B Premiums, Reduce Medicare Advantage Benchmarks, Cut Medicare Payments to Hospital Outpatient Departments and Limit Medicare's Payments for Graduate Medical Education (Medicare).",
  );
  assert.equal(rest, "Other interactions are not modeled.");
  // With one of the pairs measured, the others are listed one by one.
  const [a, b] = [medicare[0], medicare[1]].sort();
  const measured: PackageJoint = { ...joint, pairs: [...joint.pairs, { a, b, kind: "interacting", share: 0.1, reference: a }] };
  const text = interactionNotes(rows, medicare.slice(0, 3), measured).join(" ");
  assert.match(text, /^Raise Medicare Part B Premiums and Reduce Medicare Advantage Benchmarks overlap\./);
  assert.match(
    text,
    /joint score: Raise Medicare Part B Premiums and Cut Medicare Payments to Hospital Outpatient Departments \(Medicare\); Reduce Medicare Advantage Benchmarks and Cut Medicare Payments to Hospital Outpatient Departments \(Medicare\)\./,
  );
});

test("a corporate rate changes what the foreign-income proposals raise", () => {
  const overlap = (s: string[]) => calculatorTotal(rows, s, calculator, joint, tiers)!.overlaps.map((o) => Math.round(o.billions * 10) / 10);
  // Pre-registered in planning/lanes/REVIEW_foreign_income.md, section 4.
  assert.deepEqual(overlap(["corporate-28pct", "fdii-repeal"]), [-51.6]);
  assert.deepEqual(overlap(["corporate-28pct", "gilti-reform"]), [-115.2]);
  assert.deepEqual(overlap(["corporate-15pct", "fdii-repeal"]), [51.8]);
  assert.deepEqual(overlap(["corporate-15pct", "gilti-reform"]), [210.7]);
  // Pillar Two is archived, so Build never adds it to a live proposal.
  assert.deepEqual(overlap(["gilti-reform", "pillar-two-adoption"]), []);
  const note = interactionNotes(rows, ["corporate-28pct", "gilti-reform"], joint).join(" ");
  assert.match(note, /with the calculator's own formulas/);
  assert.doesNotMatch(note, /not modeled|CPS/);
  // A measured pair beside an unmodeled one: "other" interactions, not "these".
  const mixed = interactionNotes(rows, ["corporate-28pct", "fdii-repeal", "top-rate-39-6"], joint).join(" ");
  assert.match(mixed, /Other interactions are not modeled/);
  assert.doesNotMatch(mixed, /between these policies are not modeled/);
});

test("deductions that end below the top rate get no overlap note", () => {
  assert.deepEqual(interactionNotes(rows, ["top-rate-39-6", "senior-deduction-permanent"], joint), []);
});

test("mixed set: a score-only row is named as left out with its list price", () => {
  const s = ["top-rate-39-6", "medicaid-matching-floor"];
  assert.equal(calculator["medicaid-matching-floor"], undefined);
  const t = calculatorTotal(rows, s, calculator, joint, tiers);
  assert.ok(t);
  assert.deepEqual(t.scored, ["top-rate-39-6"]);
  assert.equal(t.excluded.length, 1);
  assert.equal(t.excluded[0].id, "medicaid-matching-floor");
  assert.equal(t.value, calculator["top-rate-39-6"]);
  assert.match(interactionNotes(rows, s, joint).join(" "), /not modeled/);
});

test("nothing to show under two policies or when none is scored", () => {
  assert.equal(calculatorTotal(rows, ["top-rate-39-6"], calculator, joint, tiers), null);
  assert.equal(calculatorTotal(rows, ["medicaid-matching-floor", "medicare-part-b-premiums"], calculator, joint, tiers), null);
  assert.deepEqual(interactionNotes(rows, ["top-rate-39-6"], joint), []);
});

test("the sentence names every kind of check behind the total", () => {
  assert.equal(tierSentence({ fitted: 2 }), "How the scores were checked: 2 set from existing figures.");
  assert.equal(
    tierSentence({ reconstruction: 3, out_of_sample: 1 }),
    "How the scores were checked: 1 option check, 3 real-policy checks.",
  );
  assert.equal(tierSentence({ out_of_sample: 1 }), "How the score was checked: 1 option check.");
  assert.equal(tierSentence({ reconstruction: 1, none: 2 }), "How the scores were checked: 1 real-policy check, 2 with no published benchmark.");
});

test("every catalog row has an interaction channel entry", () => {
  for (const r of rows) assert.ok(r.build_id in joint.channels, r.build_id);
});
