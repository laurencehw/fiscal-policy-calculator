// A source that prints only a range gives no score, so no page may print one end of it as one.
import { test } from "node:test";
import assert from "node:assert/strict";
import { compareCards } from "./compareData";
import { buildCatalog, packageJoint, preset, presets } from "./data";
import { explainDisagreement } from "./disagreement";
import { buildPriceNote, scaleOf } from "./explore";
import { money } from "./format";
import { frozenView } from "./frozenPreset";
import { homeCandidateFor } from "./home";
import { missingComparisonNote } from "./houses";
import { estimateIdentity } from "./identity";
import { LAB_PRESET_IDS } from "./lab";
import { ogCard } from "./ogcard";
import { currentLawNotes, currentLawPackage } from "./package";
import { packageBrief } from "./packageBrief";
import { estimateNotes, packageEstimate } from "./packageEstimate";
import { outsideRangePct, publishedHeading, publishedText, rangeOrNull, rangePlace, smallerFirst } from "./publishedRange";
import { quoteGuide } from "./quoting";
import type { Snapshot, SnapshotPreset } from "./research";
import { checkStage, checkedExtraNote, checkedSentence, publishedScore, publishedStage, type PublishedInfo } from "./scoreparts";
import { checkClause } from "./takeaway";
import type { Credibility, PresetInfo } from "./types";

const RANGE: [number, number] = [-100, -200];
const info: PublishedInfo = { cbo_published: true, cbo_score: -100, cbo_range: RANGE, cbo_source: "Example House", cbo_date: "May 2026" };
const cred = (model: number, over: Partial<Credibility> = {}) =>
  ({
    own_row_policy_id: "example",
    own_row_tier: "reconstruction",
    own_row_tier_label: "Real-policy check",
    own_row_abs_pct_error: Math.abs(model + 100),
    own_row_official_billions: -100,
    own_row_model_billions: model,
    own_row_range_billions: RANGE,
    own_row_window: null,
    own_row_scored_window: "FY2026-2035",
    own_row_caption:
      "Real-policy check, 3.7% from -$100B (Example House) \u2014 no constant is fitted to this figure. Published range [-$200B, -$100B]: the model's -$104B is inside it, so the % is a distance from an anchor, not a measure of accuracy.",
    limitations: [],
    ...over,
  }) as unknown as Credibility;

test("a figure is placed inside a range, or at a distance from its nearer end", () => {
  assert.equal(publishedText(-100, RANGE), "-$100.0B to -$200.0B");
  assert.equal(publishedText(-100, null), "-$100.0B");
  assert.deepEqual([publishedHeading(RANGE), publishedHeading(null)], ["Published range", "Published score"]);
  assert.deepEqual([-100, -150, -200].map((v) => outsideRangePct(v, RANGE)), [0, 0, 0]);
  assert.equal(outsideRangePct(-90, RANGE), 10);
  assert.equal(outsideRangePct(-250, RANGE), 25);
  assert.equal(rangePlace(-103.7, RANGE), "inside the published range");
  assert.equal(rangePlace(-90, RANGE, "that range"), "10.0% outside that range");
  // A range of costs, smaller effect first.
  assert.equal(outsideRangePct(660, [600, 700]), 0);
  assert.equal(outsideRangePct(770, [600, 700]), 10);
  assert.deepEqual([smallerFirst(-200, -100), smallerFirst(595, 673.1)], [RANGE, [595, 673.1]]);
});

test("a snapshot's range is read only when both ends are numbers", () => {
  assert.deepEqual(rangeOrNull([-100, -200]), RANGE);
  for (const bad of [undefined, null, -100, [], [-100], [-100, null], [-100, "-200"], [-100, -150, -200]]) {
    assert.equal(rangeOrNull(bad), null, JSON.stringify(bad));
  }
});

test("the score panel shows both ends and no percentage", () => {
  const inside = cred(-103.7);
  assert.equal(publishedScore(info, inside)?.range, RANGE);
  assert.deepEqual(publishedStage(info, inside, "FY2026-2035"), {
    kind: "published",
    heading: "Published range",
    figure: "-$100.0B to -$200.0B",
    date: "May 2026",
    windowLine: null,
  });
  assert.equal(checkStage(inside).line, "Inside the published range.");
  assert.equal(checkStage(cred(-90)).line, "10.0% outside the published range.");
  assert.equal(
    checkedSentence(inside, -103.7, "FY2026-2035"),
    "Published range -$100.0B to -$200.0B; this estimate is inside it (real-policy check). A range is a weaker test than a single figure.",
  );
  assert.match(checkedSentence(inside, -84.8, "FY2026-2035"), /; in its check, the calculator gives -\$103\.7B, which is inside it /);
  // The caption's own words about the range would repeat it.
  assert.equal(checkedExtraNote(inside), "No constant is fitted to this figure.");
});

test("the opening sentence says where the figure sits", () => {
  const page = { point: -103.7, window: "FY2026-2035" };
  assert.equal(checkClause(cred(-103.7), true, page), "This calculator's figure is inside the published range of -$100.0B to -$200.0B.");
  assert.equal(checkClause(cred(-90), true, { ...page, point: -90 }), "This calculator's figure is 10.0% outside the published range of -$100.0B to -$200.0B.");
  assert.equal(
    checkClause(cred(-120), true, page),
    "In its check, the calculator gives -$120.0B, which is inside the published range of -$100.0B to -$200.0B.",
  );
});

test("the sentence to quote gives the range, and the guide warns against quoting one end", () => {
  const args = {
    name: "Example",
    modelBillions: -103.7,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "reconstruction" as const,
    pre2025Law: false,
    url: "https://example.test/",
  };
  const guide = quoteGuide({ ...args, published: { source: "Example House", billions: -100, range: RANGE, window: null } });
  assert.match(guide.sentence, / Example House's published estimate is a range, -\$100\.0B to -\$200\.0B\. /);
  assert.doesNotMatch(guide.sentence, /published score/);
  const warning = "Do not quote one end of the published range on its own. Its source gives no single figure.";
  assert.ok(guide.donts.includes(warning));
  const single = quoteGuide({ ...args, published: { source: "Example House", billions: -100, window: null } });
  assert.match(single.sentence, /published score is -\$100\.0B/);
  assert.ok(!single.donts.includes(warning));
});

test("no step-by-step explanation leads to a figure the source does not give", () => {
  const args = { pageValue: -103.7, pageWindow: "FY2026-2035", pageBaseline: "CBO Feb 2026 baseline", producer: "Example House", miss: null };
  assert.equal(explainDisagreement({ ...args, cred: cred(-103.7) }), null);
  assert.ok(explainDisagreement({ ...args, cred: cred(-103.7, { own_row_range_billions: null }) }));
});

test("Explore's bars and Build's price note cover the whole range", () => {
  const row = { id: "x", name: "Example", area: "IRS", conventional: -103.7, published: -100, publishedRange: RANGE };
  assert.equal(scaleOf([row]), 200);
  assert.match(
    buildPriceNote({ score: -100, source: "Example House", cbo_published: true, cbo_range: RANGE }, -103.7, money),
    /counts this policy at -\$100\.0B, the smaller end of Example House's published range \(-\$100\.0B to -\$200\.0B\), not the calculator's -\$103\.7B\./,
  );
});

test("the comparison note, the tag and the home picker follow the range", () => {
  assert.equal(
    missingComparisonNote([{ is_scorecard_target: false }], { source: "Example House", billions: -100, range: RANGE, window: null }),
    "This page is compared with Example House's range of -$100.0B to -$200.0B. That range is not in this table yet, because a figure joins it only after a second check against its source.",
  );
  const base = { budget_window: "FY2026-2035", baseline_vintage: "February 2026", cbo_source: "Example House" };
  assert.match(estimateIdentity({ ...base, credibility: cred(-103.7) }, "model").limitation ?? "", /^Checked against Example House's published range for a real proposal/);
  const candidate = { ...info, id: "x", name: "Example", display_name: "Example" };
  assert.equal(homeCandidateFor(candidate, cred(-103.7)), null);
  assert.ok(homeCandidateFor({ ...candidate, cbo_range: null }, cred(-103.7)));
});

test("a frozen page reads the range from its snapshot", () => {
  const record = {
    id: "example",
    name: "Example",
    law_status: "proposed",
    published: { billions: -100, source: "Example House", date: "May 2026", is_published_score: true, range_billions: RANGE },
    conventional: { budget_window: "FY2026-2035", baseline_vintage: "February 2026", ten_year_deficit_impact: -103.7, year_by_year: [] },
    dynamic: {},
    error_band: cred(-103.7),
  } as unknown as SnapshotPreset;
  const frozen = (p: SnapshotPreset) => frozenView({ id: "2026-12-24-aaaaaaaaaaaa", date: "2026-12-24", presets: [p] } as unknown as Snapshot, "example")!;
  const view = frozen(record);
  assert.ok(view.published.kind === "published");
  assert.deepEqual([view.published.heading, view.published.figure], ["Published range", "-$100.0B to -$200.0B"]);
  // A snapshot from before the field keeps the figure it was published with.
  const { range_billions: _omit, ...older } = record.published;
  const old = frozen({ ...record, published: older });
  assert.ok(old.published.kind === "published");
  assert.deepEqual([old.published.heading, old.published.figure], ["Published score", "-$100.0B"]);
});

const ranged: PresetInfo[] = presets().filter((p) => p.cbo_range);

test("the export marks one proposal, and each of its pages prints both ends", () => {
  assert.deepEqual(ranged.map((p) => p.id), ["irs-enforcement-double"]);
  const rows = buildCatalog();
  assert.deepEqual(rows.filter((r) => r.cbo_range).map((r) => r.build_id), ["irs-enforcement-double"]);
  for (const p of ranged) {
    const c = preset(p.id)!.conventional;
    const [near, far] = p.cbo_range!;
    assert.equal(p.cbo_score, near);
    assert.deepEqual(c.credibility?.own_row_range_billions, [near, far]);
    const both = `${money(near)} to ${money(far)}`;
    const stage = publishedStage(p, c.credibility, c.budget_window);
    assert.ok(stage.kind === "published" && stage.figure === both);
    assert.ok(ogCard(c, p, null, []).aside.startsWith(`Published range: ${both} (`));
    assert.deepEqual(compareCards([p.id])[0].published?.range, [near, far]);

    // In Build the list price is one end, and everything a reader copies says so.
    const law = currentLawPackage(rows, [p.id]);
    const estimate = packageEstimate({
      rows,
      selected: [p.id],
      law,
      lawNotes: currentLawNotes(rows, law),
      calculator: { [p.id]: c.ten_year_deficit_impact },
      joint: packageJoint(),
      basis: "list",
      budgetWindow: c.budget_window,
      baseline: "CBO February 2026 baseline",
      snapshot: "test",
    });
    assert.equal(estimate.value, near);
    assert.ok(estimateNotes(estimate).join(" ").includes(`has a published range, ${both}, and its list price is the smaller end.`));
    assert.match(packageBrief(estimate, { link: "x", dated: "today" }), /Source: the smaller end of .+'s published range for this one policy/);
  }
});

test("no proposal in the guided lab is compared with a range, which the lab prints as one figure", () => {
  assert.deepEqual(ranged.filter((p) => (LAB_PRESET_IDS as readonly string[]).includes(p.id)), []);
});
