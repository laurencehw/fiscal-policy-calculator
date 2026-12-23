// Review task 04 (12 Dec 2026): explain where a disagreement comes from.
import { test } from "node:test";
import assert from "node:assert/strict";
import { missExplanations, preset, presets } from "./data";
import { CAUSE_SOURCE, SOURCES, explainDisagreement } from "./disagreement";
import { publishedScore } from "./scoreparts";

function forPreset(id: string, withNote = true) {
  const file = preset(id)!;
  const c = file.conventional;
  const info = presets().find((p) => p.id === id)!;
  const pub = publishedScore(info, c.credibility)!;
  return explainDisagreement({
    pageValue: c.ten_year_deficit_impact,
    pageWindow: c.budget_window,
    pageBaseline: `CBO ${c.baseline_vintage} baseline`,
    cred: c.credibility,
    producer: pub.source,
    miss: withNote && c.credibility?.own_row_policy_id ? missExplanations()?.rows[c.credibility.own_row_policy_id] : null,
  });
}

const r1 = (x: number) => Math.round(x * 10) / 10;

test("SALT repeal: current law, matched reconstruction and Penn Wharton, with 1.1% bound to the matched pair", () => {
  const d = forPreset("salt-cap-repeal")!;
  assert.ok(d);
  assert.deepEqual(d.steps.map((s) => r1(s.value)), [740.3, 1155.6, 1169.0]);
  assert.equal(d.matchedPct!.toFixed(1), "1.1");
  assert.equal(d.visiblePct!.toFixed(1), "36.7");
  // The step from current law to the published question is a judgment, not an error.
  assert.deepEqual(d.steps[1].sources, ["values"]);
  assert.ok(Math.abs(d.steps[1].change! - 415.25) < 0.01);
  // Arithmetic on full precision: the steps add up to the published figure.
  const end = d.steps[0].value + d.steps.slice(1).reduce((s, x) => s + (x.change ?? 0), 0);
  assert.ok(Math.abs(end - d.steps[2].value) < 1e-9);
});

test("every approved cause code has a source, and every source is defined", () => {
  const m = missExplanations();
  assert.ok(m);
  for (const code of Object.keys(m!.cause_labels)) {
    if (code === "target_withdrawn") continue;
    assert.ok(code in CAUSE_SOURCE, `${code} has no source`);
  }
  for (const s of Object.values(CAUSE_SOURCE)) assert.ok(SOURCES[s]);
});

test("a calibrated row gets no disagreement table, since it agrees by construction", () => {
  for (const info of presets()) {
    const c = preset(info.id)?.conventional;
    if (c?.credibility?.own_row_tier !== "fitted") continue;
    assert.equal(forPreset(info.id), null);
    return;
  }
});

test("every preset with a matched run produces steps that reconcile", () => {
  let n = 0;
  for (const info of presets()) {
    const c = preset(info.id)?.conventional;
    const pub = c ? publishedScore(info, c.credibility) : null;
    if (!c || !pub) continue;
    const d = forPreset(info.id);
    if (!d) continue;
    n++;
    const last = d.steps[d.steps.length - 1];
    const end = d.steps[0].value + d.steps.slice(1).reduce((s, x) => s + (x.change ?? 0), 0);
    assert.ok(Math.abs(end - last.value) < 1e-6, info.id);
    assert.ok(d.steps.slice(1).every((s) => s.sources.length > 0), info.id);
  }
  assert.ok(n > 10, `${n}`);
});

test("a matched run that lands on the page figure adds no step, and mixed causes keep every source", () => {
  const aca = forPreset("aca-ptc-repeal")!;
  assert.equal(aca.steps.length, 2);
  // The 2024 international package: a simplified base (modeling) and a wider published scope (values).
  const intl = forPreset("international-package")!;
  assert.equal(intl.kind, "Related estimate");
  const last = intl.steps[intl.steps.length - 1];
  assert.ok(last.sources.includes("modeling") && last.sources.includes("values"), last.sources.join());
  // The 15% corporate preset is rate-only since review task 03, so its scope now
  // matches both published estimates and the comparison is a check again.
  const corp = forPreset("corporate-15pct")!;
  assert.equal(corp.kind, "Comparison");
  assert.deepEqual(corp.steps[corp.steps.length - 1].sources, ["modeling"]);
});

test("baseline law reads as values and baseline vintage as data (owner, 12 Dec 2026)", () => {
  assert.equal(CAUSE_SOURCE.baseline_law, "values");
  assert.equal(CAUSE_SOURCE.window_shift, "values");
  assert.equal(CAUSE_SOURCE.baseline_vintage, "data");
  assert.ok(!("window_or_baseline_shift" in CAUSE_SOURCE));
  const cred = { own_row_tier: "reconstruction", own_row_official_billions: -1100, own_row_model_billions: -900, own_row_window: "FY2026-2035" };
  const d = explainDisagreement({
    pageValue: -900,
    pageWindow: "FY2026-2035",
    pageBaseline: "CBO February 2026 baseline",
    cred: cred as never,
    producer: "CBO",
    miss: { tier: "reconstruction", approved_at: "2026-12-07", gap_kinds: ["data"], causes: [{ code: "baseline_vintage", label: "Older or newer baseline data", gap_kind: "data", summary: "Older baseline.", share_note: null }] } as never,
  })!;
  assert.deepEqual(d.steps.at(-1)!.sources, ["data"]);
});

test("a large gap with no approved note says so instead of calling itself small", () => {
  const senior = forPreset("senior-deduction-permanent", false)!;
  const why = senior.steps.at(-1)!.why;
  assert.doesNotMatch(why, /Gaps this small/);
  assert.match(why, /No approved note explains this gap yet/);
  // The owner approved this row's note on 2026-12-21, so the page shows it.
  assert.match(forPreset("senior-deduction-permanent")!.steps.at(-1)!.why, /leaves out pension income/);
});
