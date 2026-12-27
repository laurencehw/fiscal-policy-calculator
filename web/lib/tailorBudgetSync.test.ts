// Review task 06 (12 Dec 2026): Tailor and Budget stay in sync with what the reader ran.
import { test } from "node:test";
import assert from "node:assert/strict";
import { budgetAnatomy, buildCatalog, packageJoint, preset, presets } from "./data";
import { budgetOverlapNote, type BudgetPairOverlap } from "./budgetLink";
import { money } from "./format";
import { criticalNotes, estimateNotes, packageEstimate } from "./packageEstimate";
import { currentLawNotes, currentLawPackage, fromQuery } from "./package";
import { DEFAULT_INPUT, isStaleDraft, runDelta, type TailorInput } from "./tailor";
import { buildDebtWaterfall } from "./waterfall";
import type { PresetOverlayInput } from "./anatomy";

const rows = buildCatalog();
const calculator: Record<string, number> = {};
for (const r of rows) {
  const v = preset(r.build_id)?.conventional?.ten_year_deficit_impact;
  if (typeof v === "number") calculator[r.build_id] = v;
}
function est(ids: string[]) {
  const selected = fromQuery(rows, ids.join(","));
  const law = currentLawPackage(rows, selected);
  return packageEstimate({
    rows,
    selected,
    law,
    lawNotes: currentLawNotes(rows, law),
    calculator,
    joint: packageJoint(),
    basis: "calculator",
    budgetWindow: "FY2026-2035",
    baseline: "CBO February 2026 baseline",
    snapshot: "test",
  });
}

const corp = (rate: number): TailorInput => ({ ...DEFAULT_INPUT, kind: "corporate", rate, who: 0 });

test("a changed form is a draft, not the result on screen", () => {
  assert.equal(isStaleDraft(corp(5), corp(7)), true);
  assert.equal(isStaleDraft(corp(7), corp(7)), false);
});

test("+7 to +5 reads as a $262.5B smaller deficit reduction", () => {
  const text = runDelta({ input: corp(7), tenYear: -968.8 }, { input: corp(5), tenYear: -706.3 }, money);
  assert.equal(
    text,
    "This run leaves deficits $262.5B higher over ten years than your last run (Corporate rate +7 points, -$968.8B), so it is a smaller deficit reduction.",
  );
});

test("+7 to -6, the sign test, reads the direction off the deficit change", () => {
  const text = runDelta({ input: corp(7), tenYear: -968.8 }, { input: corp(-6), tenYear: 941.7 }, money);
  assert.match(text, /^This run leaves deficits \$1,910\.5B higher/);
  assert.doesNotMatch(text, /smaller|larger/);
  assert.equal(runDelta(null, { input: corp(5), tenYear: -706.3 }, money), "");
  assert.equal(runDelta({ input: corp(5), tenYear: -706.3 }, { input: corp(5), tenYear: -706.3 }, money), "");
});

function overlays(ids: string[]): PresetOverlayInput[] {
  return ids.map((id) => {
    const file = preset(id)!;
    const info = presets().find((p) => p.id === id)!;
    return {
      id,
      name: info.name,
      status: info.status ?? null,
      years: file.conventional.year_by_year.map((row) => ({ year: row.year, effect: row.final_effect })),
    };
  });
}

const pairs: BudgetPairOverlap[] = packageJoint()
  .pairs.filter((p) => p.kind === "interacting" && p.share !== null && p.reference)
  .map((p) => ({ a: p.a, b: p.b, reference: p.reference!, share: p.share! }));

test("Budget names the measured SALT overlap its standalone paths leave out", () => {
  const ids = ["top-rate-39-6", "salt-cap-repeal"];
  const tenYear = Object.fromEntries(ids.map((id) => [id, preset(id)!.conventional.ten_year_deficit_impact]));
  const names = Object.fromEntries(ids.map((id) => [id, id]));
  const note = budgetOverlapNote(ids, pairs, tenYear, names, money);
  assert.match(note, /measures a \+\$68\.3B ten-year overlap/);
  assert.match(note, /combined conventional effect is \+\$825\.7B, not \+\$757\.3B/);
  assert.match(note, /not spread across the years/);
  // Build's calculator total agrees with the figure Budget names.
  assert.ok(Math.abs(est(ids).value - 825.7) < 0.06, String(est(ids).value));
  // A pair that does not interact gets no sentence.
  assert.equal(budgetOverlapNote(["top-rate-39-6", "corporate-28pct"], pairs, tenYear, names, money), "");
});

test("a plural overlay takes a plural verb", () => {
  const file = budgetAnatomy();
  if (!file) return;
  const two = buildDebtWaterfall(file, "dollars", overlays(["corporate-28pct", "top-rate-39-6"]));
  const one = buildDebtWaterfall(file, "dollars", overlays(["corporate-28pct"]));
  const msg = (m: typeof two) => (m.overlay.status === "none" ? "" : m.overlay.message);
  assert.match(msg(two), /these 2 proposals (subtract|add|leave) /);
  assert.doesNotMatch(msg(two), /proposals (subtracts|adds|leaves) /);
  assert.match(msg(one), / (subtracts|adds|leaves) /);
});

test("basis, coverage and historical-law notes stay outside the folded phone notes", () => {
  const e = est(["top-rate-39-6", "salt-cap-repeal", "amt-extend-tcja-relief"]);
  assert.ok(e.lawNotes.length > 0);
  const keep = criticalNotes(e);
  const notes = estimateNotes(e);
  assert.ok(keep.has(notes[0]));
  for (const n of e.lawNotes) assert.ok(keep.has(n));
});
