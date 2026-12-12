// Review task 01 (12 Dec 2026): a package is read against current law before
// anything is added up, on every path a selection can arrive by.
import { test } from "node:test";
import assert from "node:assert/strict";
import { budgetAnatomy, buildCatalog, packageJoint, preset, presets } from "./data";
import { currentLawNotes, currentLawPackage, fromQuery, total, addToPackage, undoReplacement } from "./package";
import { calculatorTotal } from "./packageJoint";
import { isSubtotal, resolveCurrentLaw, resolutionIsTrivial } from "./lawStatus";
import { currentLawOverlays, type PresetOverlayInput } from "./anatomy";
import { buildDebtWaterfall } from "./waterfall";
import { buildPackageBudgetLink } from "./budgetLink";
import type { LawStatus } from "./types";

const rows = buildCatalog();
const joint = packageJoint();
const calculator: Record<string, number> = {};
for (const r of rows) {
  const v = preset(r.build_id)?.conventional?.ten_year_deficit_impact;
  if (typeof v === "number") calculator[r.build_id] = v;
}
const archived = rows.filter((r) => r.status?.pre_2025_law);
const live = rows.filter((r) => !r.status?.pre_2025_law);

/** Calculator and list totals exactly as Build computes them. */
function totals(selected: string[]) {
  const law = currentLawPackage(rows, selected);
  return {
    ids: law.ids,
    list: total(rows, law.ids),
    calc: calculatorTotal(rows, law.ids, calculator, joint)?.value ?? null,
    subtotal: isSubtotal(law),
  };
}

const MIXED = ["top-rate-39-6", "corporate-15pct", "amt-extend-tcja-relief"];
const PARENT = ["top-rate-39-6", "corporate-15pct"];

test("the review's mixed package reads the same as its two-row parent", () => {
  const three = totals(MIXED);
  const two = totals(PARENT);
  assert.deepEqual(three.ids, PARENT);
  assert.equal(three.calc, two.calc);
  assert.equal(three.list, two.list);
  assert.ok(three.calc !== null);
  // The archived row's own pre-2025-law figure is what used to leak in.
  assert.ok(Math.abs(calculator["amt-extend-tcja-relief"]) > 100);
});

test("the archived row is explained, not silently dropped", () => {
  const notes = currentLawNotes(rows, currentLawPackage(rows, MIXED));
  assert.equal(notes.length, 1);
  assert.match(notes[0], /already law under P\.L\. 119-21, so it adds \$0/);
});

test("every entry path resolves: share link, ?add=, philosophy picks, stored selection, Undo", () => {
  // ?policies= and stored selections both go through fromQuery.
  assert.deepEqual(totals(fromQuery(rows, MIXED.join(","))).ids, PARENT);
  // ?add= adds to the parent.
  const added = addToPackage(rows, PARENT, "amt-extend-tcja-relief").selected;
  assert.deepEqual(totals(added).ids, PARENT);
  // Undo of a swap that brought an archived row back in.
  const swap = addToPackage(rows, ["amt-extend-tcja-relief", "top-rate-39-6"], "amt-repeal-individual");
  assert.deepEqual(swap.replaced, ["amt-extend-tcja-relief"]);
  const undone = undoReplacement(rows, swap.selected, { added: "amt-repeal-individual", dropped: swap.replaced });
  assert.deepEqual(totals(undone).ids, ["top-rate-39-6"]);
});

test("a same-question row is swapped for its twin once, with the rules applied again", () => {
  const law = currentLawPackage(rows, ["tcja-extension-no-salt-cap", "top-rate-39-6"]);
  assert.deepEqual(law.ids, ["top-rate-39-6", "salt-cap-repeal"]);
  assert.equal(law.mapped.length, 1);
  assert.equal(totals(["tcja-extension-no-salt-cap", "top-rate-39-6"]).calc, totals(["top-rate-39-6", "salt-cap-repeal"]).calc);
});

test("a row with no current-law answer leaves a labelled subtotal", () => {
  const t = totals(["ira-clean-energy-repeal", "top-rate-39-6"]);
  assert.deepEqual(t.ids, ["top-rate-39-6"]);
  assert.equal(t.subtotal, true);
  assert.match(currentLawNotes(rows, currentLawPackage(rows, ["ira-clean-energy-repeal"]))[0], /subtotal/);
});

test("every permitted archived-plus-live pair equals its current-law reading", () => {
  let pairs = 0;
  let bothScored = 0;
  for (const a of archived) {
    for (const b of live) {
      const sel = fromQuery(rows, `${a.build_id},${b.build_id}`);
      if (sel.length !== 2) continue;
      pairs++;
      if (a.build_id in calculator && b.build_id in calculator) bothScored++;
      const got = totals(sel);
      const kind = a.status?.current_law?.kind;
      const expected =
        kind === "already_law" || kind !== "same_as"
          ? totals([b.build_id])
          : totals(fromQuery(rows, `${b.build_id},${a.status!.current_law!.same_as}`));
      // A same-question twin can conflict with the live row; then the live row stands alone.
      const exp = kind === "same_as" && expected.ids.length < 2 ? totals([b.build_id]) : expected;
      assert.equal(got.list, exp.list, `${a.build_id} + ${b.build_id}: list`);
      assert.equal(got.calc, exp.calc, `${a.build_id} + ${b.build_id}: calculator`);
      assert.ok(!got.ids.includes(a.build_id), `${a.build_id} + ${b.build_id}: archived row counted`);
    }
  }
  // The reviewed snapshot had 394 such pairs, 267 with two calculator figures; the
  // catalog can grow, so this only checks the enumeration is not empty.
  assert.ok(pairs > 300, `${pairs} pairs`);
  assert.ok(bothScored > 200, `${bothScored} pairs with two calculator figures`);
});

test("a selection with nothing archived is unchanged", () => {
  const law = currentLawPackage(rows, PARENT);
  assert.equal(resolutionIsTrivial(law), true);
  assert.deepEqual(law.ids, PARENT);
});

test("the resolver keeps a reader's live choice over an archived row's twin", () => {
  const status = (same_as: string): LawStatus => ({
    status: "superseded",
    label: "",
    note: "",
    pre_2025_law: true,
    as_of: "2026-12-12",
    current_law: { kind: "same_as", billions: null, same_as, already_ended_billions: null, reason: "Same question.", source: "", url: "" },
  });
  const statuses: Record<string, LawStatus> = { old: status("twin") };
  // An adder that says the twin conflicts with "mine".
  const add = (ids: string[], id: string) => (id === "twin" ? [...ids.filter((x) => x !== "mine"), id] : [...ids, id]);
  const r = resolveCurrentLaw(["old", "mine"], (id) => statuses[id], add);
  assert.deepEqual(r.ids, ["mine"]);
  assert.equal(r.unscored.length, 1);
});

// Budget: the overlay and the debt waterfall take the same resolution.
function overlays(): Record<string, PresetOverlayInput> {
  const out: Record<string, PresetOverlayInput> = {};
  for (const info of presets()) {
    const file = preset(info.id);
    if (!file) continue;
    out[info.id] = {
      id: info.id,
      name: info.name,
      status: info.status ?? null,
      years: file.conventional.year_by_year.map((row) => ({ year: row.year, effect: row.final_effect })),
    };
  }
  return out;
}

test("Budget's waterfall reads the mixed package the same as its parent", () => {
  const file = budgetAnatomy();
  if (!file) return;
  const o = overlays();
  const three = currentLawOverlays(MIXED, o);
  const two = currentLawOverlays(PARENT, o);
  assert.deepEqual(three.presets.map((p) => p.id), PARENT);
  assert.equal(three.notes.length, 1);
  assert.match(three.notes[0], /already law/);
  const a = buildDebtWaterfall(file, "dollars", three.presets);
  const b = buildDebtWaterfall(file, "dollars", two.presets);
  assert.deepEqual(a.steps, b.steps);
  assert.deepEqual(a.endWithProposalStep, b.endWithProposalStep);
  assert.deepEqual(a.years, b.years);
});

test("Build's budget link carries only the rows that count", () => {
  const law = currentLawPackage(rows, MIXED);
  const link = buildPackageBudgetLink(law.ids, Object.keys(calculator));
  assert.ok(!link.href.includes("amt-extend-tcja-relief"));
});
