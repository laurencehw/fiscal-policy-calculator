// Review task 04 (12 Dec 2026): explain where a disagreement comes from.
import { test } from "node:test";
import assert from "node:assert/strict";
import { missExplanations, preset, presets } from "./data";
import { CAUSE_SOURCE, SOURCES, disagreementLead, explainDisagreement } from "./disagreement";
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

/** A check on the published estimate's law but on other years, as the SALT page's was until 25 December 2026. */
const OTHER_YEARS = explainDisagreement({
  pageValue: 740.3,
  pageWindow: "FY2026-2035",
  pageBaseline: "CBO February 2026 baseline",
  cred: {
    own_row_tier: "reconstruction",
    own_row_official_billions: 1169,
    own_row_model_billions: 1155.6,
    own_row_window: "FY2025-2034, against an extended-TCJA baseline",
    own_row_scored_window: "FY2026-2035",
  } as never,
  producer: "Penn Wharton",
  miss: null,
})!;

/** A check that ran on the page's own years, which are not the published figure's, so its run is the page's figure. */
const onPageYears = (summary: string | null) =>
  explainDisagreement({
    pageValue: -900,
    pageWindow: "FY2026-2035",
    pageBaseline: "CBO February 2026 baseline",
    cred: {
      own_row_tier: "reconstruction",
      own_row_official_billions: -1100,
      own_row_model_billions: -900,
      own_row_window: "FY2025-2034",
      own_row_scored_window: "FY2026-2035",
    } as never,
    producer: "CBO",
    miss: summary
      ? ({
          tier: "reconstruction",
          approved_at: "2026-12-07",
          gap_kinds: ["data"],
          causes: [{ code: "baseline_vintage", label: "Older or newer baseline data", gap_kind: "data", summary, share_note: null }],
        } as never)
      : null,
  })!;

test("SALT repeal: this page, the same years as Tax Foundation, and Tax Foundation, with 35.7% bound to the matched pair", () => {
  const d = forPreset("salt-cap-repeal")!;
  assert.ok(d);
  assert.deepEqual(d.steps.map((s) => r1(s.value)), [1085.9, 1243.1, 916.3]);
  assert.equal(d.matchedPct!.toFixed(1), "35.7");
  assert.equal(d.visiblePct!.toFixed(1), "18.5");
  // The step to the published years is a judgment, not an error.
  assert.deepEqual(d.steps[1].sources, ["values"]);
  assert.ok(Math.abs(d.steps[1].change! - 157.21) < 0.05, `${d.steps[1].change}`);
  assert.equal(d.steps[1].label, "Calculator on the published estimate's terms: calendar 2027-2036");
  assert.match(d.steps[1].why, /its years, the law it starts from/);
  // The last step's reason is the row's approved note.
  assert.deepEqual(d.steps[2].sources, ["modeling"]);
  assert.equal(
    d.steps[2].why,
    missExplanations()!.rows["salt_cap_repeal_current_law"].causes.map((c) => c.summary).join(" "),
  );
  // Arithmetic on full precision: the steps add up to the published figure.
  const end = d.steps[0].value + d.steps.slice(1).reduce((s, x) => s + (x.change ?? 0), 0);
  assert.ok(Math.abs(end - d.steps[2].value) < 1e-9);
});

test("a check on the published law but other years says so, and keeps the years under values", () => {
  const d = OTHER_YEARS;
  assert.deepEqual(d.steps.map((s) => r1(s.value)), [740.3, 1155.6, 1169]);
  assert.equal(d.steps[1].label, "Calculator on the published estimate's terms except its years: FY2026-2035, against an extended-TCJA baseline");
  assert.match(d.steps[1].why, /The published figure covers FY2025-2034, and the calculator was run on FY2026-2035\./);
  assert.deepEqual(d.steps[2].sources, ["modeling", "values", "data"]);
  assert.equal(
    d.steps[2].why,
    "What is left: 1.1%. Gaps this small have no separate note; " +
      "they come from the different years, how each model is built and the data each reads.",
  );
});

test("every approved cause code has a source, and every source is defined", () => {
  const m = missExplanations();
  assert.ok(m);
  for (const code of Object.keys(m!.cause_labels)) {
    if (code === "target_withdrawn" || code === "repeats_another_row") continue;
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
  assert.equal(forPreset("tariff-china-60pct")!.steps.length, 2);
  // CBO counts the AMT relief inside a full extension of the 2017 law. The note says so, once, and
  // comparing with such a figure is a judgment as well as a limit of the calculator.
  const amt = forPreset("amt-extend-tcja-relief")!;
  assert.equal(amt.kind, "Related estimate");
  assert.equal(amt.steps.length, 3);
  assert.deepEqual(amt.steps[2].sources, ["modeling", "values"]);
  assert.equal(amt.steps[2].why, missExplanations()!.rows["extend_tcja_amt"].causes[0].summary);
  // The export deduction: taxes left out (modeling) and a judgment about how much profit moves (values).
  const fdii = forPreset("fdii-repeal")!;
  const last = fdii.steps[fdii.steps.length - 1];
  assert.ok(last.sources.includes("modeling") && last.sources.includes("values"), last.sources.join());
  // JCT scored a whole bill of which this page has two provisions, so its figure is only related.
  assert.equal(forPreset("estate-exemption-3-5m")!.kind, "Related estimate");
  // The 15% corporate proposal changes only the rate, as Tax Foundation's option
  // does, so the two figures answer the same question.
  const corp = forPreset("corporate-15pct")!;
  assert.equal(corp.kind, "Comparison");
  assert.ok(corp.steps[corp.steps.length - 1].sources.includes("modeling"));
});

test("the opening sentence claims matched years only where the check ran on them", () => {
  // Penn Wharton scored other years than this check ran on, and Tax Foundation the same ones.
  assert.match(
    disagreementLead(OTHER_YEARS, "Penn Wharton"),
    /Asked the same question for FY2026-2035 rather than FY2025-2034, the calculator is 1\.1% from it\.$/,
  );
  // The document stays in the table's last row; the sentence names the organization.
  assert.match(
    disagreementLead(forPreset("corporate-15pct")!, "Tax Foundation (Options 3.0, Option 48)"),
    /^As printed, this page's figure is \d+\.\d% from Tax Foundation's, but the two answer different questions\. Asked the same question, the calculator is \d+\.\d% from it\.$/,
  );
  assert.equal(
    disagreementLead(onPageYears(null), "CBO"),
    "The calculator is 18.2% from CBO's figure. The published figure covers FY2025-2034, and the calculator was run on FY2026-2035.",
  );
  assert.match(
    disagreementLead(forPreset("amt-extend-tcja-relief")!, "CRS"),
    /^CRS's figure is a related estimate, not a check: even on its own years the two cover different policies, and the calculator is \d+\.\d% from it\./,
  );
  assert.match(
    disagreementLead(forPreset("estate-exemption-3-5m")!, "JCT"),
    /^JCT's figure is a related estimate, not a check: the two cover different policies as well as different years, and the calculator is/,
  );
});

test("the last row does not repeat the years a note or the row above already gave", () => {
  // An approved note that covers the window, and a row for the check's run.
  const last = forPreset("estate-exemption-3-5m")!.steps.at(-1)!;
  assert.doesNotMatch(last.why, /the calculator was run on/);
  assert.ok(last.sources.includes("values"));
  // A note about something else that names both windows in passing has said it too.
  const why = (summary: string) => onPageYears(summary).steps.at(-1)!.why;
  assert.doesNotMatch(why("I start from CBO's cost for FY2026-2035, and the published one was for FY2025-2034."), /the calculator was run on/);
  assert.match(why("I start from a newer projection."), /^I start from a newer projection\. The published figure covers FY2025-2034, and the calculator was run on FY2026-2035\.$/);
});

test("a check whose run lands on the page's figure is not called a different question", () => {
  // The same amount to the decimal.
  for (const id of ["tariff-china-60pct", "tcja-extension-no-salt-cap"]) {
    const d = forPreset(id)!;
    assert.equal(d.steps.length, 2, id);
    assert.doesNotMatch(disagreementLead(d, "the publisher"), /different questions/, id);
    const end = d.steps[0].value + d.steps[1].change!;
    assert.ok(Math.abs(end - d.steps[1].value) < 1e-9, id);
  }
  // A real difference in years keeps its row, however small.
  assert.equal(forPreset("eitc-childless-expansion")!.steps.length, 3);
  // The Treasury's amounts differ by year, so ending the vehicle credits over other years does too.
  assert.equal(forPreset("ev-credit-repeal")!.steps.length, 3);
});

test("the run claims the published figure's years only where both are on record", () => {
  const cred = { own_row_tier: "reconstruction", own_row_official_billions: -100, own_row_model_billions: -90, own_row_scored_window: "FY2025-2034" };
  const label = (own_row_window?: string) =>
    explainDisagreement({
      pageValue: -120,
      pageWindow: "FY2026-2035",
      pageBaseline: "CBO February 2026 baseline",
      cred: { ...cred, own_row_window } as never,
      producer: "Tax Foundation",
      miss: null,
    })!.steps[1].label;
  assert.equal(label("FY2025-2034"), "Calculator on the published estimate's terms: FY2025-2034");
  assert.equal(label("FY2027-2036"), "Calculator on the published estimate's terms except its years: FY2025-2034");
  assert.equal(label(), "Calculator on the published estimate's terms except its years: FY2025-2034");
});

test("a published figure for a slightly different policy says how, in the record's words or an approved note's", () => {
  const scope = "The published total also counts the tariffs on drugs. Without them the gap would be about 19%.";
  const run = (miss: unknown) =>
    explainDisagreement({
      pageValue: 1542.8,
      pageWindow: "FY2026-2035",
      pageBaseline: "CBO February 2026 baseline",
      cred: {
        own_row_tier: "reconstruction",
        own_row_official_billions: 1426.1,
        own_row_model_billions: 1550.5,
        own_row_abs_pct_error: 8.72,
        own_row_window: "FY2026-2035",
        own_row_scored_window: "FY2026-2035",
        own_row_scope_differs: scope,
      } as never,
      producer: "Tax Foundation",
      miss: miss as never,
    })!;
  const plain = run(null);
  assert.equal(plain.kind, "Related estimate");
  assert.equal(plain.steps.at(-1)!.why, `What is left: 8.7%. ${scope} Apart from that, the gap comes from how each model is built and the data each reads.`);
  assert.ok(plain.steps.at(-1)!.sources.includes("values"));
  const cause = { code: "scope_mismatch", label: "A different policy", gap_kind: "definition", summary: "The approved words.", share_note: null };
  const noted = run({ tier: "reconstruction", approved_at: "2026-12-27", gap_kinds: ["definition"], causes: [cause] });
  assert.equal(noted.kind, "Related estimate");
  assert.match(noted.steps.at(-1)!.why, /^The approved words\./);
  assert.ok(!noted.steps.at(-1)!.why.includes(scope), "the note already says it");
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
  const overtime = forPreset("overtime-deduction-permanent", false)!;
  const why = overtime.steps.at(-1)!.why;
  assert.doesNotMatch(why, /Gaps this small/);
  assert.match(why, /I have not written up the reasons for this gap yet/);
  // The owner approved this row's note on 2026-12-21, so the page shows it.
  assert.match(forPreset("overtime-deduction-permanent")!.steps.at(-1)!.why, /relabeling pay as overtime/);
});
