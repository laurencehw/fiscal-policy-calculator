import assert from "node:assert/strict";
import test from "node:test";
import {
  GAP_KIND_LABELS,
  blindPublisherNote,
  blindTestLabel,
  expertSpread,
  gapKindCounts,
  gapKindSentence,
  gapKindsLabel,
  historyItems,
  plainCards,
  spreadSentence,
  tunedLine,
} from "./auditPlain";
import { evidence, missExplanations, preset, presets, publishedEstimates, sealedBattery } from "./data";
import { publishedScore } from "./scoreparts";
import { FIGURE_TIERS } from "./tiers";
import type { Credibility, MissExplanations, PresetEstimates } from "./types";

const FIRST_LAYER_BANNED = /pre-registered|unfitted|calibrated|leave-one-out|development set|out-of-sample/i;

test("a row's kinds of gap read as one phrase", () => {
  assert.equal(gapKindsLabel(undefined), "");
  assert.equal(gapKindsLabel(["data"]), "Different data");
  assert.equal(gapKindsLabel(["calculator_limit", "scoring_rules"]), "Calculator limit and different scoring rules");
  assert.equal(gapKindsLabel(["calculator_limit", "scoring_rules", "economics"]), "Calculator limit, different scoring rules and different economics");
});

test("the first-screen cards read every figure from the export and never pool groups", () => {
  const ev = evidence();
  const sealed = sealedBattery();
  const cards = plainCards(ev, sealed);
  assert.deepEqual(
    cards.map((c) => c.id),
    sealed && sealed.rows.length ? ["option", "real-policy", "blind"] : ["option", "real-policy"],
  );
  const [option, real] = cards;
  assert.equal(option.name, FIGURE_TIERS.out_of_sample.name);
  assert.equal(option.headline, `${ev.out_of_sample.mean_abs_error.toFixed(1)}%`);
  assert.ok(option.lines[0].includes(`${ev.out_of_sample.n} published options`));
  assert.ok(option.lines.some((l) => /practice set, not a blind test/.test(l)));
  assert.equal(real.headline, `${ev.calibrated.reconstruction.mean_abs_error.toFixed(1)}%`);
  assert.ok(real.lines[0].includes(`${ev.calibrated.reconstruction.n} real proposals`));
  assert.ok(real.lines.some((l) => /have no published score, only an older reference figure\./.test(l)));
  for (const card of cards) {
    for (const line of card.lines) assert.doesNotMatch(line, FIRST_LAYER_BANNED, line);
  }
  if (sealed && sealed.rows.length) {
    const blind = cards[2];
    assert.equal(blind.headline, null, "blind tests lead with each row, not the average");
    for (const row of sealed.rows) {
      if (typeof row.abs_percent_error === "number") {
        assert.ok(blind.lines.some((l) => l.endsWith(`${row.abs_percent_error!.toFixed(1)}%`)), row.case_id);
      }
    }
  }
});

test("blind-test labels drop the publisher prefix and read percent as %", () => {
  assert.equal(
    blindTestLabel("Tax Foundation Option 4: Raise the Top Marginal Individual Income Tax Rate to 50 Percent"),
    "Raise the Top Marginal Individual Income Tax Rate to 50%",
  );
  assert.equal(blindTestLabel("Plain name"), "Plain name");
});

test("the tuned line names the stress test, and neither it nor the history uses technical words", () => {
  const ev = evidence();
  const line = tunedLine(ev);
  assert.match(line, /is not a test/);
  // Only the rows that still have a tuned number to take away say what the tuning is worth.
  const { held_out_n, held_out_mean_abs_error, ...older } = ev.leave_one_out;
  assert.ok(line.includes(`It covers ${held_out_n} of these rows, which then miss their targets by ${held_out_mean_abs_error!.toFixed(1)}% on average.`), line);
  assert.ok(tunedLine({ ...ev, leave_one_out: older }).includes(`It covers ${older.n} rows, which then miss their targets by ${older.mean_abs_error.toFixed(1)}% on average.`));
  assert.doesNotMatch(line, FIRST_LAYER_BANNED);
  for (const item of historyItems(ev, sealedBattery())) assert.doesNotMatch(item.body, FIRST_LAYER_BANNED, item.lead);
  const note = blindPublisherNote(sealedBattery());
  if (note) assert.match(note, /official scorekeepers/);
});

test("the tuned line counts the rows that repeat published amounts, and says nothing when an export has no count", () => {
  const ev = evidence();
  const without = { ...ev, calibrated: { ...ev.calibrated, carried_from_published: undefined } };
  assert.doesNotMatch(tunedLine(without), /published amounts/);
  const withCount = { ...ev, calibrated: { ...ev.calibrated, carried_from_published: 10 } };
  assert.match(tunedLine(withCount), /10 of them repeat published amounts, with no calculation of mine\./);
  const one = { ...ev, calibrated: { ...ev.calibrated, carried_from_published: 1 } };
  assert.match(tunedLine(one), /One of them repeats published amounts, with no calculation of mine\./);
  assert.match(tunedLine(withCount), /is not a test/);
});

test("gap kinds are counted by row, never by cause code, with withdrawn comparisons apart", () => {
  const sample: MissExplanations = {
    schema_version: 1,
    cause_labels: {},
    gap_kind_labels: GAP_KIND_LABELS,
    gap_kind_definitions: {},
    rows: {
      a: { tier: "reconstruction", approved_at: "2026-12-07", causes: [], gap_kinds: ["calculator_limit", "scoring_rules"] },
      b: { tier: "reconstruction", approved_at: "2026-12-07", causes: [], gap_kinds: ["scoring_rules"] },
      c: { tier: "out_of_sample", approved_at: "2026-12-07", causes: [], gap_kinds: ["economics"] },
      e: { tier: "out_of_sample", approved_at: "2026-12-07", causes: [], gap_kinds: ["data"] },
      d: { tier: "retired", approved_at: "2026-12-07", causes: [], gap_kinds: ["withdrawn"] },
    },
  };
  const counts = gapKindCounts(sample);
  assert.deepEqual(counts, { explained: 4, calculator_limit: 1, scoring_rules: 2, economics: 1, data: 1, mixed: 1, withdrawn: 1 });
  assert.equal(
    gapKindSentence(counts),
    "Of the 4 gaps with a note, 1 involve a calculator limit, 2 a difference in scoring rules, 1 a disputed economic response and 1 different data (1 involve more than one).",
  );
  assert.equal(gapKindSentence(gapKindCounts(null)), "");
});

test("the live gap-kind labels match the export and every approved row is counted", () => {
  const misses = missExplanations();
  if (!misses) return;
  assert.deepEqual(misses.gap_kind_labels, GAP_KIND_LABELS);
  const counts = gapKindCounts(misses);
  assert.equal(counts.explained + counts.withdrawn, Object.keys(misses.rows).length);
  // A calculator limit, when a row has one, is listed first.
  for (const [id, row] of Object.entries(misses.rows)) {
    const kinds = row.causes.map((c) => c.gap_kind);
    const firstOther = kinds.findIndex((k) => k !== "calculator_limit");
    if (firstOther >= 0) assert.ok(!kinds.slice(firstOther).includes("calculator_limit"), id);
  }
});

test("the experts' spread flags scores on a different window and says where my estimate sits", () => {
  const estimates = {
    estimates: [
      { estimate_id: "x__a", estimator: "a", estimator_label: "House A", publisher_label: null, document_title: "A", published_date: "2025-01", window: { label: "FY2025-2034", start_year: 2025, end_year: 2034, fiscal_years: true }, scoring_basis: "conventional", deficit_effect_billions: -1800 },
      { estimate_id: "x__b", estimator: "b", estimator_label: "House B", publisher_label: null, document_title: "B", published_date: "2025-01", window: { label: "FY2026-2035", start_year: 2026, end_year: 2035, fiscal_years: true }, scoring_basis: "conventional", deficit_effect_billions: -1400 },
    ],
  } as unknown as PresetEstimates;
  const cred = { own_row_window: "FY2025-2034", own_row_scored_window: "FY2025-2034", own_row_model_billions: -1500, own_row_tier: "reconstruction" } as Credibility;
  const spread = expertSpread("x", estimates, cred);
  assert.ok(spread);
  assert.equal(spread.low.who, "House A");
  assert.equal(spread.high.offWindow, true);
  assert.equal(spread.inside, true);
  assert.equal(spread.tierBadge, FIGURE_TIERS.reconstruction.badge);
  const sentence = spreadSentence(spread);
  assert.match(sentence, /from -\$1,800\.0B \(House A\) to -\$1,400\.0B \(House B, for FY2026-2035\)\./);
  assert.match(sentence, /My estimate for FY2025-2034 is -\$1,500\.0B, inside that range/);
  // The flag follows the years the calculator ran on, not the years of the figure it is compared with.
  const later = expertSpread("x", estimates, { ...cred, own_row_scored_window: "FY2026-2035" })!;
  assert.deepEqual([later.low.offWindow, later.high.offWindow], [true, false]);
  assert.match(spreadSentence(later), /My estimate for FY2026-2035 is/);
  assert.match(spreadSentence(expertSpread("x", estimates, { ...cred, own_row_scored_window: null })!), /My estimate in its check is/);
  assert.equal(expertSpread("x", { estimates: [estimates.estimates[0]] } as PresetEstimates, cred), null);
});

test("the experts' spread names the page's own comparison when the range leaves it out", () => {
  const spreadOf = (id: string) => {
    const info = presets().find((p) => p.id === id)!;
    const cred = preset(id)!.conventional.credibility;
    return expertSpread(id, publishedEstimates(id), cred, publishedScore(info, cred))!;
  };
  // Tax Foundation's 2026 figure for the 15% rate waits for a check, so the ledger range stops at 2024.
  assert.match(
    spreadSentence(spreadOf("corporate-15pct")),
    /outside that range\. The range leaves out Tax Foundation's \+\$1,104\.6B for calendar 2027-2036, the figure this proposal is compared with, because a figure joins the range only after a second check against its source\.$/,
  );
  // Both of its outside scores cover the same earlier years, which are named once.
  assert.match(
    spreadSentence(spreadOf("corporate-15pct")),
    /\(Penn Wharton Budget Model\) to \+\$673\.1B \(Tax Foundation\), both for FY2025-2034\. /,
  );
  // An end that counts more than the calculator does says what.
  assert.match(
    spreadSentence(spreadOf("tcja-full-extension")),
    /\(CBO\)\. CBO's figure counts \$605B of interest and \$550B of business provisions, which the calculator leaves out\. My estimate/,
  );
  assert.doesNotMatch(spreadSentence(spreadOf("corporate-28pct")), /leaves out/);
  assert.doesNotMatch(spreadSentence(spreadOf("tariff-reciprocal")), /leaves out/);
});

test("the reciprocal tariff preset carries a live experts' spread", () => {
  const spread = expertSpread(
    "tariff-reciprocal",
    publishedEstimates("tariff-reciprocal"),
    preset("tariff-reciprocal")?.conventional.credibility,
  );
  assert.ok(spread);
  assert.ok(spread.records.length >= 2);
  assert.ok(spread.low.figure <= spread.high.figure);
  // CRFB printed all three estimates; each is named by who made it.
  assert.match(
    spreadSentence(spread),
    /-\$1,800\.0B \(Committee for a Responsible Federal Budget\) to -\$1,400\.0B \(Budget Lab at Yale\)\./,
  );
});

test("one scorer's scenarios are not a disagreement between scorers", () => {
  const jct = publishedEstimates("pillar-two-adoption");
  assert.ok(jct && jct.estimates.length >= 2);
  assert.equal(expertSpread("pillar-two-adoption", jct, null), null);
});
