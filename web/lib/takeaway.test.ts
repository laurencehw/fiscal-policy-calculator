import { test } from "node:test";
import assert from "node:assert/strict";
import { preset, presets, views } from "./data";
import { currentLawFigure } from "./lawStatus";
import { checkClause, incidenceCaption, incomeFloor, leadClause, roughMoney, sizeClause, takeaway, whoClause } from "./takeaway";
import { quoteGuide } from "./quoting";
import { scoreMathRows, parametersLine } from "./scoreMath";
import type { Credibility, DistGrouping } from "./types";

const group = (floor: number, share: number) => ({
  name: `${floor}`,
  floor,
  ceiling: null,
  returns_millions: 1,
  avg_tax_change: 0,
  pct_of_income: 0,
  share_of_total: share,
  pct_with_increase: 0,
  pct_with_decrease: 0,
  baseline_etr: 0,
  new_etr: 0,
});
const table = (total: number, shares: [number, number][]): DistGrouping => ({
  engine: "microsim",
  unit: "tax_unit",
  year: 2026,
  total_tax_change_billions: total,
  pct_with_increase: 0,
  pct_with_decrease: 0,
  groups: shares.map(([f, s]) => group(f, s)),
});
const cred = (over: Partial<Credibility>): Credibility => ({
  category: "Generic",
  evidence_type: "",
  class_label: null,
  n_tier1_rows: 0,
  mean_abs_pct_error: null,
  max_abs_pct_error: null,
  uncertainty_low: null,
  uncertainty_high: null,
  outer_low: null,
  outer_high: null,
  no_band_reason: "",
  own_row_tier: null,
  own_row_tier_label: null,
  own_row_abs_pct_error: null,
  own_row_official_billions: null,
  own_row_caption: "",
  limitations: [],
  caption: "",
  ...over,
});

test("sizes read as a yearly average without a sign", () => {
  assert.equal(roughMoney(-1036.7), "$1.0T");
  assert.equal(roughMoney(103.7), "$104B");
  assert.equal(roughMoney(-6.06), "$6.1B");
  assert.equal(incomeFloor(1_000_000), "$1M");
  assert.equal(incomeFloor(200_000), "$200K");
  const years = Array.from({ length: 10 }, (_, i) => ({ year: 2026 + i }) as never);
  assert.equal(sizeClause({ ten_year_deficit_impact: -1036.7, year_by_year: years }), "Cuts the deficit by about $104B a year");
  assert.equal(sizeClause({ ten_year_deficit_impact: 600, year_by_year: years }), "Adds about $60B a year to the deficit");
  assert.equal(sizeClause({ ten_year_deficit_impact: 0, year_by_year: years }), "Leaves the deficit about where it is");
});

test("who pays names the fewest top bands, on the table's own first-year denominator", () => {
  const top = table(64, [[0, 0], [500_000, 0.107], [1_000_000, 0.893]]);
  assert.equal(
    whoClause(top),
    "In a separate illustration for 2026, returns with adjusted gross income of at least $1M account for about 89% of the estimated tax increase.",
  );
  const cut = table(-460, [[50_000, 0.1], [100_000, 0.4], [200_000, 0.2], [500_000, 0.1], [1_000_000, 0.2]]);
  assert.match(whoClause(cut), /at least \$100K account for about 90% of the estimated tax cut\.$/);
  // An approximate method says so.
  assert.match(whoClause({ ...top, engine: "synthetic" }), /The distribution is approximate\.$/);
  // Three quarters reached only at $50K: no floor worth naming.
  assert.equal(whoClause(table(-460, [[50_000, 0.3], [100_000, 0.3], [200_000, 0.4]])), "");
  assert.equal(whoClause(table(100, [[0, 0.5], [50_000, 0.5]])), "");
  // Bands pulling in opposite directions: say nothing.
  assert.equal(whoClause(table(10, [[200_000, -0.4], [1_000_000, 1.4]])), "");
  assert.equal(whoClause(undefined), "");
});

test("the check clause is honest about fitted, unpublished and class-only figures", () => {
  assert.match(checkClause(cred({ own_row_tier: "fitted", own_row_official_billions: -800, own_row_abs_pct_error: 0 })), /agree by design/);
  assert.match(
    checkClause(cred({ own_row_tier: "out_of_sample", own_row_official_billions: -245.9, own_row_abs_pct_error: 24.8 })),
    /about 25% off the published score of -\$245\.9B\.$/,
  );
  assert.match(
    checkClause(cred({ own_row_tier: "reconstruction", own_row_official_billions: -60, own_row_abs_pct_error: 258 })),
    /a large miss/,
  );
  assert.match(
    checkClause(cred({ own_row_tier: "reconstruction", own_row_official_billions: -500, own_row_abs_pct_error: 93 }), false),
    /not a published estimate/,
  );
  assert.match(
    checkClause(cred({ class_label: "ordinary rate change", n_tier1_rows: 11, mean_abs_pct_error: 15 })),
    /income tax rate changes\), this calculator has missed published scores by about 15% on average/,
  );
  assert.equal(checkClause(null), "There is no published score to check it against.");
});

test("every preset gets a takeaway built only from figures on its page", () => {
  for (const info of presets()) {
    const file = preset(info.id);
    assert.ok(file, info.id);
    const lawNow = currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
    const text = takeaway({
      c: file.conventional,
      table: views(info.id)?.distribution.groupings.jct_dollar,
      status: info.status,
      currentLaw: lawNow,
      isPublished: info.cbo_published !== false,
    });
    assert.ok(text.length > 30 && text.length < 480, `${info.id}: ${text}`);
    // A share in the lead always names its own year and denominator, never the ten-year figure.
    if (/account for/.test(text)) assert.match(text, /In a separate illustration for \d{4}, (returns|households) with/, info.id);
    assert.doesNotMatch(text, /undefined|NaN|null/, info.id);
    if (info.status?.pre_2025_law && info.status.current_law) assert.match(text, /P\.L\. 119-21/, info.id);
    // An unpublished reference figure is never called a published score.
    if (info.cbo_published === false) assert.doesNotMatch(text, /off the published score|calibrated to a published/, info.id);
  }
});

test("the top-rate page opens the way the review asked", () => {
  const file = preset("top-rate-45");
  assert.ok(file);
  const text = takeaway({ c: file.conventional, table: views("top-rate-45")?.distribution.groupings.jct_dollar });
  assert.match(text, /^The calculator estimates a \$[\d,.]+B reduction in federal deficits over FY2026-2035\. In a separate illustration for 2026, returns with adjusted gross income of at least \$1M account for/);
});

test("a check on another window names both gaps (6 Dec 2026 review)", () => {
  const text = checkClause(
    cred({ own_row_tier: "out_of_sample", own_row_official_billions: -245.9, own_row_abs_pct_error: 1.3, own_row_window: "FY2025-2034" }),
    true,
    { point: -231.4, window: "FY2026-2035" },
  );
  assert.match(text, /own terms \(FY2025-2034\) the calculator is about 1% from the published -\$245\.9B/);
  assert.match(text, /on FY2026-2035, is 6% from it/);
});

// Outside review, 12 Dec 2026, task 05: five cases, and the body, social description
// and copyable sentence agree on the ten-year figure.
function opener(id: string): string {
  const info = presets().find((p) => p.id === id)!;
  const file = preset(id)!;
  return takeaway({
    c: file.conventional,
    table: views(id)?.distribution.groupings.jct_dollar,
    status: info.status,
    currentLaw: currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null),
    isPublished: info.cbo_published !== false,
  });
}

test("task 05 case 1, a direct tax change: the lead is the ten-year figure, then the illustration", () => {
  const text = opener("top-rate-45");
  assert.match(text, /^The calculator estimates a \$[\d,.]+B reduction in federal deficits over FY2026-2035\./);
  assert.doesNotMatch(text, /approximate/); // microsimulation
});

test("task 05 case 2, a corporate allocation: the review's own replacement sentence", () => {
  const text = opener("corporate-28pct");
  assert.match(
    text,
    /^The calculator estimates a \$968\.8B reduction in federal deficits over FY2026-2035\. In a separate illustration for 2026, returns with adjusted gross income of at least \$100K account for about 76% of the estimated tax increase\. The distribution is approximate\./,
  );
  assert.doesNotMatch(text, /76% of it/);
});

test("task 05 case 3, a missing distribution: no incidence claim at all", () => {
  assert.equal(views("carbon-tax-50")?.distribution.groupings.jct_dollar, undefined);
  assert.doesNotMatch(opener("carbon-tax-50"), /illustration|account for/);
});

test("task 05 case 4, a mixed-sign distribution: no share is claimed", () => {
  const mixed = { ...table(10, [[0, -0.3], [200_000, 0.3], [1_000_000, 1.0]]), engine: "synthetic" as const };
  assert.equal(whoClause(mixed), "");
});

test("task 05 case 5, a historical proposal: today's answer leads", () => {
  assert.match(opener("tcja-full-extension"), /^This is already law under P\.L\. 119-21/);
});

test("body, social description and copyable sentence state the same ten-year figure", () => {
  for (const info of presets()) {
    if (info.status?.pre_2025_law) continue;
    const c = preset(info.id)!.conventional;
    const text = opener(info.id);
    const guide = quoteGuide({
      name: info.name,
      modelBillions: c.ten_year_deficit_impact,
      budgetWindow: c.budget_window,
      baseline: "CBO February 2026 baseline",
      tierKey: "reconstruction",
      published: null,
      pre2025Law: false,
      url: "https://example.org",
    });
    const figure = leadClause(c).match(/\$[\d,.]+[BT]/)?.[0];
    assert.ok(figure, info.id);
    assert.ok(text.startsWith(leadClause(c)), info.id);
    assert.ok(guide.sentence.includes(figure!), `${info.id}: ${guide.sentence}`);
  }
});

test("the incidence caption prints denominator, unit, ranking variable, year and method", () => {
  const g = views("corporate-28pct")!.distribution.groupings.jct_dollar!;
  const cap = incidenceCaption(g);
  assert.match(cap, /2026 static tax increase of \+\$138\.5B/);
  assert.match(cap, /not of the ten-year deficit figure/);
  assert.match(cap, /Returns are ranked by adjusted gross income/);
  assert.match(cap, /approximate bracket method/);
});

test("Show the math reconciles in one sign convention (28%: -1,248.5 + 279.7 = -968.8; +248.8 - 203.7 = -923.7)", () => {
  const rows = scoreMathRows(preset("corporate-28pct")!.derivation);
  const r1 = (x: number) => Math.round(x * 10) / 10;
  assert.deepEqual(
    rows.map((r) => [r.label, r1(r.value)]),
    [
      ["Direct change in receipts", -1248.5],
      ["Behavioral response", 279.7],
      ["Conventional estimate", -968.8],
      ["Economic feedback", 248.8],
      ["Debt service", -203.7],
      ["With economic feedback", -923.7],
    ],
  );
  // Every preset's rows add up: terms before a total sum to it.
  for (const info of presets()) {
    const math = scoreMathRows(preset(info.id)?.derivation);
    let running = 0;
    for (const row of math) {
      if (row.kind === "term") running += row.value;
      else {
        if (row.label === "Conventional estimate" && running === 0) running = row.value;
        assert.ok(Math.abs(running - row.value) < 0.06, `${info.id} ${row.label}`);
        running = row.value;
      }
    }
  }
});

test("the parameters line is the description's first sentence", () => {
  assert.equal(parametersLine("Raise corporate rate from 21% to 28%. Treasury estimate: raises ~$1.35T."), "Raise corporate rate from 21% to 28%.");
  assert.equal(parametersLine("Repeal the $7,500 clean-vehicle credit (sec. 30D). Scored by JCT."), "Repeal the $7,500 clean-vehicle credit (sec. 30D).");
  assert.equal(parametersLine("Repeal the federal estate tax"), "Repeal the federal estate tax");
});
