import { test } from "node:test";
import assert from "node:assert/strict";
import { preset, presets, views } from "./data";
import { againstTariffs, currentLawFigure } from "./lawStatus";
import { checkClause, effectLine, incomeFloor, leadClause, proposalTitle, roughMoney, shareTakeaway, sizeClause, takeaway, whoClause } from "./takeaway";
import { quoteGuide } from "./quoting";
import { descriptionParts, parametersLine, scoreMathRows } from "./scoreMath";
import { plainDescription } from "./format";
import type { Credibility, DistGrouping, Distribution } from "./types";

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
  year_basis: "first_year",
  income_year: 2023,
  scaled_to_score: true,
  total_tax_change_billions: total,
  pct_with_increase: 0,
  pct_with_decrease: 0,
  groups: shares.map(([f, s]) => group(f, s)),
});
/** The clause for a page whose income-bracket table is `jct_dollar`. */
const clause = (jct_dollar: DistGrouping | undefined, sources?: Distribution["sources"]) =>
  whoClause({ groupings: { jct_dollar }, sources });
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

test("a search description opens with the ten-year effect in words", () => {
  assert.equal(effectLine(-899.6, "FY2026-2035"), "Reduces the deficit by $899.6B over FY2026-2035.");
  assert.equal(effectLine(1542.8, "FY2026-2035", " against the tariffs in force"), "Adds $1,542.8B to the deficit over FY2026-2035 against the tariffs in force.");
  assert.equal(effectLine(0, "FY2026-2035"), "Leaves the deficit about where it is over FY2026-2035.");
  // A dated export can lack its years.
  assert.equal(effectLine(-12, null), "Reduces the deficit by $12.0B.");
});

test("proposal titles state the sign word and ten-year figure", () => {
  assert.equal(
    proposalTitle("Keep No Tax on Tips After 2028", 42.16346902),
    "Keep No Tax on Tips After 2028: adds $42.2B over ten years",
  );
  assert.equal(
    proposalTitle("Raise the Corporate Rate to 28%", -899.6),
    "Raise the Corporate Rate to 28%: cuts $899.6B over ten years",
  );
  assert.equal(
    proposalTitle("Revenue-Neutral Change", 0),
    "Revenue-Neutral Change: leaves the deficit unchanged over ten years",
  );
});

test("share descriptions stand alone with no positional words like below or above", () => {
  for (const info of presets()) {
    const file = preset(info.id)!;
    const lawNow = currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
    const args = {
      c: file.conventional,
      dist: views(info.id)?.distribution,
      status: info.status,
      currentLaw: lawNow,
      isPublished: info.cbo_published !== false,
      source: info.cbo_source,
    };
    const shared = shareTakeaway(args);
    assert.ok(shared.length > 30, info.id);
    assert.doesNotMatch(shared, /\b(below|above)\b/i, `${info.id}: ${shared}`);
  }
  const olderProj = checkClause(
    cred({
      own_row_tier: "reconstruction",
      own_row_official_billions: -200,
      own_row_abs_pct_error: 5,
      own_row_window: "FY2026-2035",
      own_row_scored_window: "FY2026-2035",
      own_row_scored_baseline: "February 2024",
    }),
    true,
    { point: -230, window: "FY2026-2035", baseline: "February 2026" },
    "CBO",
    true,
  );
  assert.match(olderProj, /the calculator's figure, on the February 2026 one, is 15% from it\.$/);
  assert.doesNotMatch(olderProj, /\b(below|above)\b/i);

  const otherWindow = checkClause(
    cred({
      own_row_tier: "out_of_sample",
      own_row_official_billions: -245.9,
      own_row_abs_pct_error: 1.3,
      own_row_window: "FY2025-2034",
      own_row_scored_window: "FY2025-2034",
    }),
    true,
    { point: -231.4, window: "FY2026-2035" },
    null,
    true,
  );
  assert.equal(
    otherWindow,
    "The published score is -$245.9B. Run on its terms (FY2025-2034), the calculator is about 1% from it; the calculator's figure, on FY2026-2035, is 6% from it.",
  );
  assert.doesNotMatch(otherWindow, /\b(below|above)\b/i);
});

test("who pays names the fewest top bands, in the table's own year", () => {
  const top = table(64, [[0, 0], [500_000, 0.107], [1_000_000, 0.893]]);
  assert.equal(
    clause(top),
    "In FY2026, tax filers with adjusted gross income of at least $1M (in 2023 dollars) would pay about 89% of the added tax.",
  );
  // Incomes of the table's own year are not explained.
  assert.equal(
    clause({ ...top, income_year: 2026 }),
    "In FY2026, tax filers with adjusted gross income of at least $1M would pay about 89% of the added tax.",
  );
  const cut = table(-460, [[50_000, 0.1], [100_000, 0.4], [200_000, 0.2], [500_000, 0.1], [1_000_000, 0.2]]);
  assert.match(clause(cut), /at least \$100K \(in 2023 dollars\) would get about 90% of the tax cut\.$/);
  // The year is explained when it is not the first one.
  assert.match(clause({ ...top, year: 2027, year_basis: "first_full_year" }), /^In FY2027, its first full year, tax filers/);
  assert.match(clause({ ...top, year: 2035, year_basis: "phasing_in" }), /^In FY2035, when the phase-in has gone furthest, tax filers/);
  // A score worked out by tax year has its table for a tax year.
  assert.match(clause({ ...top, tax_year: true }), /^In tax year 2026, tax filers/);
  // An approximate method says so.
  assert.match(clause({ ...top, engine: "synthetic" }), /The split is approximate\.$/);
  // A published split names its publisher, and its incomes are not adjusted gross income.
  const jct = { publisher: "Joint Committee on Taxation", title: "", table: "", date: "", url: "" };
  assert.match(
    clause({ ...top, engine: "published" }, [jct]),
    /tax filers with income of at least \$1M .* The split is from the Joint Committee on Taxation\.$/,
  );
  // A table that could not be put on the score makes no claim about the score.
  assert.equal(clause({ ...top, scaled_to_score: false }), "");
  // Three quarters reached only at $50K: no floor worth naming.
  assert.equal(clause(table(-460, [[50_000, 0.3], [100_000, 0.3], [200_000, 0.4]])), "");
  assert.equal(clause(table(100, [[0, 0.5], [50_000, 0.5]])), "");
  // Bands pulling in opposite directions: say nothing.
  assert.equal(clause(table(10, [[200_000, -0.4], [1_000_000, 1.4]])), "");
  assert.equal(whoClause(undefined), "");
});

test("the check clause is honest about fitted, unpublished and class-only figures", () => {
  // A tuned amount can match a figure or, once that figure has been replaced, miss the new one by a lot.
  for (const gap of [0, 44.1]) {
    assert.equal(
      checkClause(cred({ own_row_tier: "fitted", own_row_official_billions: -800, own_row_abs_pct_error: gap })),
      "The calculator's amount here was set from an existing figure, so how close it comes to the published score of -$800.0B says nothing about accuracy.",
    );
  }
  assert.match(
    checkClause(cred({ own_row_tier: "out_of_sample", own_row_official_billions: -245.9, own_row_abs_pct_error: 24.8 })),
    /about 25% off the published score of -\$245\.9B\.$/,
  );
  assert.match(
    checkClause(cred({ own_row_tier: "reconstruction", own_row_official_billions: -60, own_row_abs_pct_error: 258 })),
    /a large miss/,
  );
  // A gap against a figure nobody published says nothing, so only the class can speak for it.
  const unpublished = { own_row_tier: "reconstruction" as const, own_row_official_billions: -500, own_row_abs_pct_error: 93 };
  assert.equal(checkClause(cred(unpublished), false), "There is no published score on file to check it against.");
  assert.match(
    checkClause(cred({ ...unpublished, class_label: "ordinary rate change", n_tier1_rows: 11, mean_abs_pct_error: 15 }), false),
    /this calculator has missed published scores by about 15% on average/,
  );
  assert.match(
    checkClause(cred({ class_label: "ordinary rate change", n_tier1_rows: 11, mean_abs_pct_error: 15 })),
    /income tax rate changes\), this calculator has missed published scores by about 15% on average/,
  );
  assert.equal(checkClause(null), "There is no published score on file to check it against.");
});

test("every preset gets a takeaway built only from figures on its page", () => {
  for (const info of presets()) {
    const file = preset(info.id);
    assert.ok(file, info.id);
    const lawNow = currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
    const text = takeaway({
      c: file.conventional,
      dist: views(info.id)?.distribution,
      status: info.status,
      currentLaw: lawNow,
      isPublished: info.cbo_published !== false,
      source: info.cbo_source,
    });
    assert.ok(text.length > 30 && text.length < 480, `${info.id}: ${text}`);
    // A share in the lead always names its own year, a fiscal or a tax year, never the ten-year figure.
    if (/of the added tax|of the tax cut/.test(text)) assert.match(text, /In (FY|tax year )\d{4},( its first full year,| when the phase-in has gone furthest,)? (tax filers|families) with/, info.id);
    assert.doesNotMatch(text, /undefined|NaN|null/, info.id);
    const today = info.status?.pre_2025_law ? info.status.current_law : null;
    if (today?.kind === "not_computed" && today.already_ended_billions === null) {
      assert.match(text, /^The calculator does not score this against today's (law|tariffs)\. The figures below measure it against /, info.id);
      assert.equal(text.includes("today's tariffs"), againstTariffs(info.status), info.id);
    } else if (today && againstTariffs(info.status)) {
      assert.match(text, /^This is already in force, so against today's baseline it changes nothing\./, info.id);
    } else if (today) {
      assert.match(text, /P\.L\. 119-21/, info.id);
    }
    // An unpublished reference figure is never called a published score, or quoted at all.
    if (info.cbo_published === false) {
      assert.doesNotMatch(text, /published (score|range) (of|is)\b|calibrated to a published|reference figure/, info.id);
    }
  }
});

test("the top-rate page opens the way the review asked", () => {
  const file = preset("top-rate-45");
  assert.ok(file);
  const text = takeaway({ c: file.conventional, dist: views("top-rate-45")?.distribution });
  assert.match(text, /^The calculator estimates a \$[\d,.]+B reduction in federal deficits over FY2026-2035\. In tax year 2026, families with adjusted gross income of at least \$1M would pay nearly all of the added tax\./);
});

test("a check on another window names both gaps (6 Dec 2026 review)", () => {
  const text = checkClause(
    cred({ own_row_tier: "out_of_sample", own_row_official_billions: -245.9, own_row_abs_pct_error: 1.3, own_row_window: "FY2025-2034", own_row_scored_window: "FY2025-2034" }),
    true,
    { point: -231.4, window: "FY2026-2035" },
  );
  assert.equal(
    text,
    "The published score is -$245.9B. Run on its terms (FY2025-2034), the calculator is about 1% from it; the figure below, on FY2026-2035, is 6% from it.",
  );
});

test("a check on the page's years but not the published ones says so", () => {
  const row = { own_row_tier: "reconstruction" as const, own_row_official_billions: 1169, own_row_abs_pct_error: 1.1, own_row_window: "FY2025-2034, against an extended-TCJA baseline" };
  const page = { point: 740.3, window: "FY2026-2035" };
  assert.equal(
    checkClause(cred({ ...row, own_row_scored_window: "FY2026-2035" }), true, page),
    "The published score is +$1,169.0B. Run on its terms, but for FY2026-2035 rather than FY2025-2034, the calculator is about 1% from it; the figure below, on this page's own terms, is 37% from it.",
  );
  // A dated export that does not record the check's years makes no claim about them.
  assert.equal(
    checkClause(cred(row), true, page),
    "The published score is +$1,169.0B. In its check, the calculator is about 1% from it; the figure below, on FY2026-2035, is 37% from it.",
  );
});

test("a check on the page's years but on other terms names both gaps", () => {
  const row = {
    own_row_tier: "reconstruction" as const,
    own_row_official_billions: -1500,
    own_row_abs_pct_error: 47.9,
    own_row_window: "2026-2035",
    own_row_scored_window: "FY2026-2035",
  };
  const page = { point: -749.7, window: "FY2026-2035" };
  assert.equal(
    checkClause(cred({ ...row, own_row_model_billions: -781.6 }), true, page),
    "The published score is -$1,500.0B. Run on its terms (2026-2035), the calculator is about 48% from it; the figure below, on this page's own terms, is 50% from it.",
  );
  // The same run as the page's: one gap, however it rounds.
  assert.equal(
    checkClause(cred({ ...row, own_row_model_billions: -750, own_row_abs_pct_error: 50 }), true, page),
    "This calculator's figure is about 50% off the published score of -$1,500.0B.",
  );
});

test("a published figure for a slightly different policy is not on the same terms, and the clause says so", () => {
  const row = {
    own_row_tier: "reconstruction" as const,
    own_row_official_billions: 7.3,
    own_row_abs_pct_error: 80.1,
    own_row_window: "FY2023-2032",
    own_row_scope_differs: "The bill did more than cap prices.",
  };
  const page = { point: 1.2, window: "FY2026-2035" };
  assert.equal(
    checkClause(cred({ ...row, own_row_scored_window: "FY2023-2032" }), true, page),
    "The published score is +$7.3B. Run for its years (FY2023-2032), the calculator is about 80% from it; the figure below, on FY2026-2035, is 84% from it. The two do not cover exactly the same policy.",
  );
  assert.equal(
    checkClause(cred({ ...row, own_row_scored_window: "FY2026-2035" }), true, { point: 2.5, window: "FY2026-2035" }),
    "The published score is +$7.3B. Run for FY2026-2035 rather than its FY2023-2032, the calculator is about 80% from it; the figure below, on this page's own terms, is 66% from it. The two do not cover exactly the same policy.",
  );
});

test("a gap under 1% on either window reads as within 1%, never as 0%", () => {
  const row = { own_row_tier: "reconstruction" as const, own_row_official_billions: -429.6, own_row_window: "FY2022-2031", own_row_scored_window: "FY2022-2031" };
  const page = checkClause(cred({ ...row, own_row_abs_pct_error: 22.9 }), true, { point: -431.7, window: "FY2026-2035" });
  assert.match(page, /^The published score is -\$429\.6B\. Run on its terms \(FY2022-2031\), the calculator is about 23% from it; the figure below, on FY2026-2035, is within 1% of it\.$/);
  const matched = checkClause(cred({ ...row, own_row_abs_pct_error: 0.4 }), true, { point: -400, window: "FY2026-2035" });
  assert.match(matched, /the calculator is within 1% of it; the figure below, on FY2026-2035, is 7% from it\.$/);
});

test("the check clause names whose score it is", () => {
  const row = { own_row_tier: "reconstruction" as const, own_row_official_billions: -148.8, own_row_abs_pct_error: 16.4, own_row_window: "FY2025-2034", own_row_scored_window: "FY2025-2034" };
  const page = { point: -110.2, window: "FY2026-2035" };
  assert.equal(
    checkClause(cred(row), true, page, "CBO/JCT (pub. 60557), Option 63"),
    "CBO and JCT's published score is -$148.8B. Run on its terms (FY2025-2034), the calculator is about 16% from it; the figure below, on FY2026-2035, is 26% from it.",
  );
  assert.equal(
    checkClause(cred({ ...row, own_row_tier: "fitted" }), true, page, "JCT"),
    "The calculator's amount here was set from an existing figure, so how close it comes to JCT's published score of -$148.8B says nothing about accuracy.",
  );
  assert.equal(
    checkClause(cred({ ...row, own_row_range_billions: [-100, -200] }), true, { ...page, point: -148.8 }, "Committee for a Responsible Federal Budget"),
    "This calculator's figure is inside the Committee for a Responsible Federal Budget's published range of -$100.0B to -$200.0B.",
  );
  // A figure no document prints is nobody's score, whoever the index names.
  assert.equal(checkClause(cred(row), false, page, "Treasury"), "There is no published score on file to check it against.");
});

// Outside review, 12 Dec 2026, task 05: five cases, and the body, social description
// and copyable sentence agree on the ten-year figure.
function opener(id: string): string {
  const info = presets().find((p) => p.id === id)!;
  const file = preset(id)!;
  return takeaway({
    c: file.conventional,
    dist: views(id)?.distribution,
    status: info.status,
    currentLaw: currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null),
    isPublished: info.cbo_published !== false,
    source: info.cbo_source,
  });
}

test("task 05 case 1, a direct tax change: the lead is the ten-year figure, then who pays", () => {
  const text = opener("top-rate-45");
  assert.match(text, /^The calculator estimates a \$[\d,.]+B reduction in federal deficits over FY2026-2035\./);
  assert.doesNotMatch(text, /approximate/); // microsimulation
});

test("task 05 case 2, a corporate allocation: the share names its own year and says whose split it is", () => {
  const text = opener("corporate-28pct");
  assert.match(
    text,
    /^The calculator estimates an \$899\.6B reduction in federal deficits over FY2026-2035\. In FY2027, its first full year, tax filers with income of at least \$100K \(in 2021 dollars\) would pay about 84% of the added tax\. The split is from the Joint Committee on Taxation\./,
  );
  assert.doesNotMatch(text, /84% of it/);
});

test("task 05 case 3, a missing distribution: no incidence claim at all", () => {
  assert.equal(views("carbon-tax-50")?.distribution.groupings.jct_dollar, undefined);
  assert.doesNotMatch(opener("carbon-tax-50"), /tax filers|added tax/);
});

test("task 05 case 4, a mixed-sign distribution: no share is claimed", () => {
  const mixed = { ...table(10, [[0, -0.3], [200_000, 0.3], [1_000_000, 1.0]]), engine: "synthetic" as const };
  assert.equal(clause(mixed), "");
});

test("task 05 case 5, a historical proposal: today's answer leads", () => {
  assert.match(opener("tcja-full-extension"), /^This is already law under P\.L\. 119-21/);
});

test("body, social description and copyable sentence state the same ten-year figure", () => {
  for (const info of presets()) {
    if (info.status?.pre_2025_law) continue;
    const c = preset(info.id)!.conventional;
    const text = opener(info.id);
    // A tariff's lead and its sentence both say what the score is measured against.
    const measured = info.status?.scored_against;
    const guide = quoteGuide({
      name: info.name,
      modelBillions: c.ten_year_deficit_impact,
      budgetWindow: c.budget_window,
      baseline: "CBO February 2026 baseline",
      tierKey: "reconstruction",
      published: null,
      pre2025Law: false,
      scoredAgainst: measured,
      url: "https://example.org",
    });
    const lead = leadClause(c, measured);
    const figure = lead.match(/\$[\d,.]+[BT]/)?.[0];
    assert.ok(figure, info.id);
    assert.ok(text.startsWith(lead), info.id);
    if (measured) assert.ok(guide.sentence.startsWith(`Measured against ${measured}`), info.id);
    assert.ok(guide.sentence.includes(figure!), `${info.id}: ${guide.sentence}`);
  }
});

test("Show the math reconciles in one sign convention (28%: -1,159.2 + 259.7 = -899.6; +114.2 - 71.4 - 169.6 = -1,026.4)", () => {
  const rows = scoreMathRows(preset("corporate-28pct")!.derivation);
  const r1 = (x: number) => Math.round(x * 10) / 10;
  assert.deepEqual(
    rows.map((r) => [r.label, r1(r.value)]),
    [
      ["Direct change in receipts", -1159.2],
      ["Behavioral response", 259.7],
      ["Conventional estimate", -899.6],
      ["Revenue feedback", 114.2],
      ["Interest on existing debt", -71.4],
      ["Interest on added debt", -169.6],
      ["With economic feedback", -1026.4],
    ],
  );
  // A proposal scored with one figure starts from that figure.
  const credits = scoreMathRows(preset("ira-clean-energy-extend")!.derivation);
  assert.equal(credits[0].label, "Conventional estimate");
  assert.equal(credits[0].note, "The main result. The calculator reports it as one figure.");
  assert.equal(credits.length, 5);
  // Every preset has rows, and they add up: terms before a total sum to it.
  for (const info of presets()) {
    const math = scoreMathRows(preset(info.id)?.derivation);
    assert.ok(math.length > 0, info.id);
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

test("a description is cut into its opening, a warning and its published estimate, and no word is lost", () => {
  assert.deepEqual(
    descriptionParts("Cap it at $35. Medicare has one. Illustrative: read it as a sketch. Published estimate: costs $7B. It covers more."),
    {
      params: "Cap it at $35.",
      design: "Medicare has one.",
      warning: "Illustrative: read it as a sketch.",
      published: "Published estimate: costs $7B. It covers more.",
    },
  );
  const words = (text: string) => text.split(/\s+/).filter(Boolean).sort();
  for (const { id } of presets()) {
    const c = preset(id)!.conventional;
    const description = plainDescription(c.policy_description);
    const parts = descriptionParts(description);
    assert.equal(parts.params, parametersLine(description), id);
    assert.deepEqual(words(Object.values(parts).join(" ")), words(description), id);
    // The page shows the published estimate with the check, so a page without a check would lose it.
    if (parts.published) assert.ok(c.credibility, id);
    // A warning not to quote the figure stands beside it, never in the running text.
    assert.equal(/don't quote/.test(parts.warning), /don't quote/.test(description), id);
  }
});
