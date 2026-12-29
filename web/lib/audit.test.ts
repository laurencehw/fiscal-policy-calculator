import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  MIN_DISTINCT_DESIGNS,
  TIER_NOTE,
  auditHashTarget,
  benchSources,
  byClassTable,
  comparisonHeading,
  dollarGap,
  dollarGapText,
  farOffNote,
  ledgerDivision,
  missFor,
  notPublishedNote,
  publishedOnlyNote,
  putBackNote,
  rangeShownLabel,
  stressTestNotes,
  tierCards,
} from "./audit";
import { evidence, scorecardEntries, sealedBattery, tierOf } from "./data";
import type { ClassEvidenceSummary, MissExplanations } from "./types";

function stripComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/(^|\s)\/\/.*$/gm, "$1");
}

function walkTsx(dir: string): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkTsx(full));
    else if (entry.name.endsWith(".tsx")) out.push(full);
  }
  return out;
}

test("tierCards reads each tier from the committed export without pooling", () => {
  const ev = evidence();
  const sealed = sealedBattery();
  const cards = tierCards(ev, sealed);
  const expectedOrder = sealed
    ? ["sealed", "out-of-sample", "reconstruction", "fitted", "leave-one-out"]
    : ["out-of-sample", "reconstruction", "fitted", "leave-one-out"];

  assert.deepEqual(
    cards.map((c) => c.id),
    expectedOrder,
  );
  assert.equal(new Set(cards.map((c) => c.id)).size, cards.length);

  for (const card of cards) {
    assert.doesNotMatch(card.id, /\b(overall|all|pooled)\b/i);
    assert.doesNotMatch(card.name, /\b(overall|all|pooled)\b/i);
    for (const key of Object.keys(card)) {
      assert.doesNotMatch(key, /\b(overall|all|pooled)\b/i);
    }
  }

  const oos = cards.find((c) => c.id === "out-of-sample");
  assert.ok(oos);
  assert.equal(oos.n, ev.out_of_sample.n);
  assert.equal(oos.mean_abs_error, ev.out_of_sample.mean_abs_error);
  assert.equal(oos.median_abs_error, ev.out_of_sample.median_abs_error);
  assert.equal(oos.within_15pct, ev.out_of_sample.within_15pct);
  assert.equal(oos.within_25pct, ev.out_of_sample.within_25pct ?? null);
  assert.equal(oos.distinct_designs, ev.out_of_sample.distinct_designs);
  assert.equal(oos.by_design_mean_abs_error, ev.out_of_sample.by_design?.mean_abs_error);
  assert.equal(oos.tax_cuts, ev.out_of_sample.tax_cuts);

  if (sealed) {
    const sealedCard = cards.find((c) => c.id === "sealed");
    assert.ok(sealedCard);
    assert.equal(sealedCard.n, sealed.summary.scored);
    assert.equal(sealedCard.mean_abs_error, sealed.summary.mean_abs_error);
    assert.equal(sealedCard.lock_date, sealed.summary.lock_date);
    assert.equal(sealedCard.entered, sealed.summary.entered);
    assert.equal(sealedCard.scored, sealed.summary.scored);
    assert.equal(sealedCard.tax_cuts_entered, sealed.summary.tax_cuts_entered);
  }

  // Without a sealed file, the sealed card is omitted and the four remaining tiers stay in order.
  assert.deepEqual(
    tierCards(ev, null).map((c) => c.id),
    ["out-of-sample", "reconstruction", "fitted", "leave-one-out"],
  );
});

test("a smaller real-policy group is shown beside its average with the untested rows put back", () => {
  const ev = evidence();
  const { no_longer_tested_ids: _ids, reconstruction_carried_put_back: _back, ...rest } = ev.calibrated;
  assert.deepEqual(putBackNote({ ...ev, calibrated: rest }), []);

  const summary = { n: 47, mean_abs_error: 34.8, median_abs_error: 28.4, within_15pct: 14, within_25pct: 21 };
  const moved = {
    ...ev,
    calibrated: { ...ev.calibrated, no_longer_tested_ids: ["a", "b"], reconstruction_carried_put_back: summary },
  };
  const [note] = putBackNote(moved);
  assert.match(note, /^2 rows are no longer tests/);
  assert.match(note, /put back at the gaps they last had, the average is 34\.8% over 47\.$/);
  const card = tierCards(moved, null).find((c) => c.id === "reconstruction");
  assert.ok(card);
  assert.ok(card.notes.includes(note), "the card carries the note");
});

test("a few rows far off are named as such beside the average they raise, and stay in it", () => {
  const ev = evidence();
  const without = { n: 58, mean_abs_error: 24.9, median_abs_error: 20.1, within_15pct: 24, within_25pct: 34 };
  const at = (gaps: number[]) => ({
    ...ev,
    calibrated: {
      ...ev.calibrated,
      reconstruction: { ...ev.calibrated.reconstruction, n: 61 },
      reconstruction_over_100pct: {
        rows: gaps.map((gap, i) => ({ policy_id: `row-${i}`, abs_percent_error: gap })),
        without_them: without,
      },
    },
  });
  const { reconstruction_over_100pct: _far, ...older } = ev.calibrated;
  assert.equal(farOffNote({ ...ev, calibrated: older }), null, "an older export has no such block");
  assert.equal(farOffNote(at([])), null);
  assert.equal(
    farOffNote(at([167.5])),
    "1 of the 61 misses by more than its whole published figure and raises the average a lot. Without that row it is 24.9%.",
  );
  const note = farOffNote(at([167.5, 144.2, 115.6]));
  assert.equal(
    note,
    "3 of the 61 miss by more than their whole published figure and raise the average a lot. Without them it is 24.9%.",
  );
  const names = new Map([["row-0", "One rate"], ["row-1", "Another rate"], ["row-2", "A tax on buybacks"]]);
  assert.equal(
    farOffNote(at([167.5, 144.2, 115.6]), names),
    `${note} They are: One rate; Another rate; A tax on buybacks.`,
  );
  assert.match(farOffNote(at([167.5]), names)!, / Without that row it is 24\.9%\. It is: One rate\.$/);
  assert.equal(farOffNote(at([167.5, 144.2, 115.6, 101.0]), names)!.includes("They are"), false, "one has no name");
  const card = tierCards(at([167.5, 144.2, 115.6]), null).find((c) => c.id === "reconstruction");
  assert.ok(card?.notes.includes(note!), "the card carries the note");
});

test("the stress test says how many rows still have a tuned amount to take away", () => {
  const loo = { n: 19, mean_abs_error: 31.5, median_abs_error: 22.9, within_15pct: 6, not_cross_validatable: 9 };
  const leftOut =
    "A further 9 rows are left out, because there is no tuned amount to take away or because the only data to work it out from is the target itself.";
  // An export from before 25 December 2026 does not count them.
  assert.deepEqual(stressTestNotes(loo), [leftOut]);
  assert.deepEqual(stressTestNotes({ ...loo, held_out_n: 19, held_out_mean_abs_error: 31.5 }), [leftOut], "nothing to tell apart when every row holds one out");
  assert.deepEqual(stressTestNotes({ ...loo, held_out_n: 5, held_out_mean_abs_error: 51.5 }), [
    "Only 5 of the 19 rows still have a tuned amount to take away, and their average gap is 51.5%. The other 14 are worked out from data already and count at their ordinary gaps.",
    leftOut,
  ]);
  const ev = evidence();
  const card = tierCards(ev, null).find((c) => c.id === "leave-one-out")!;
  assert.equal(card.held_out_n, ev.leave_one_out.held_out_n);
  assert.deepEqual(card.notes, stressTestNotes(ev.leave_one_out));
});

test("a tuned row is never said to test the calculator, however wide its gap", () => {
  const card = tierCards(evidence(), null).find((c) => c.id === "fitted")!;
  assert.match(card.reading, /say nothing about accuracy/);
  assert.equal(card.held_in_place_n, undefined);
  // Some of these rows miss by a lot, because the figure they were set from has been replaced.
  const wide = scorecardEntries().filter((e) => e.calibrated_to_target && e.abs_percent_difference > 15);
  assert.ok(wide.length > 0);
  assert.match(TIER_NOTE.fitted, /have since been replaced by better ones, so a row can show a wide gap/);
});

test("benchSources returns only houses from published rows and ignores model_estimate rows", () => {
  const entries = scorecardEntries();
  const sealed = sealedBattery();
  const houses = benchSources(entries, sealed);
  assert.ok(houses.length > 0);

  const publishedEntries = entries.filter((e) => e.provenance !== "model_estimate");
  const publishedTexts = [
    ...publishedEntries.map((e) => e.official_source),
    ...(sealed ? sealed.rows.map((r) => r.source) : []),
  ];
  // Every returned house must be backed by at least one published row.
  for (const house of houses) {
    const single = publishedTexts.filter((text) => benchSources([{ official_source: text, provenance: "line_item" }], null).includes(house));
    assert.ok(single.length > 0, `house ${house} has no published row`);
  }

  // A model_estimate row never contributes a house, even when its official_source names one.
  assert.deepEqual(benchSources([{ official_source: "CBO", provenance: "model_estimate" }], null), []);
  assert.deepEqual(
    benchSources(
      [
        { official_source: "CBO", provenance: "line_item" },
        { official_source: "CRFB", provenance: "model_estimate" },
      ],
      null,
    ),
    ["CBO"],
  );

  // Neither does a row whose figure no document prints, whatever its source line says.
  assert.deepEqual(benchSources([{ official_source: "CBO", provenance: "line_item", target_is_published: false }], null), []);

  // Every organization in the data is on the list.
  for (const entry of entries.filter((e) => notPublishedNote(e) === null)) {
    assert.ok(benchSources([entry], null).length > 0, `${entry.policy_id}: ${entry.official_source}`);
  }

  // Unrecognized sources are omitted rather than guessed.
  assert.deepEqual(benchSources([{ official_source: "Biden proposal", provenance: "secondhand" }], null), []);
});

test("a group with rows nobody has scored prints its average over the others beside the full one", () => {
  const ev = evidence();
  const { fitted, reconstruction, fitted_published_targets: fitPub, reconstruction_published_targets: recPub } = ev.calibrated;
  const cards = tierCards(ev, null);
  for (const [id, all, published] of [["fitted", fitted, fitPub!], ["reconstruction", reconstruction, recPub!]] as const) {
    const note = publishedOnlyNote(all, published)!;
    const without = all.n - published.n;
    assert.equal(
      note,
      `${without} of the ${all.n} have no published score, only an older reference figure. ` +
        `Over the other ${published.n}, the average gap is ${published.mean_abs_error.toFixed(1)}%.`,
    );
    const card = cards.find((c) => c.id === id)!;
    assert.equal(card.mean_abs_error, all.mean_abs_error, "the headline stays the average over every row");
    // Only what a few very large gaps do to the average comes before it.
    const far = id === "reconstruction" ? farOffNote(ev) : null;
    assert.deepEqual(card.notes.slice(0, far ? 2 : 1), far ? [far, note] : [note], `${id}: said first`);
  }
  // Nothing to say when every row has a published score, or when an older export does not tell.
  assert.equal(publishedOnlyNote(reconstruction, reconstruction), null);
  assert.equal(publishedOnlyNote(reconstruction, undefined), null);
  assert.match(publishedOnlyNote({ ...recPub!, n: recPub!.n + 1 }, recPub)!, /^1 of the \d+ has no published score/);
});

test("the ledger marks every row whose figure no document prints, and heads no such group Published", () => {
  const entries = scorecardEntries();
  const marked = entries.filter((e) => notPublishedNote(e) !== null);
  assert.deepEqual(marked.map((e) => e.policy_id).sort(), entries.filter((e) => e.target_is_published === false).map((e) => e.policy_id).sort());
  assert.ok(marked.length > 0);
  for (const e of marked) {
    assert.match(notPublishedNote(e)!, /^Not a published score/, e.policy_id);
    assert.equal(e.benchmark_url, null, `${e.policy_id} links a document that does not print its figure`);
    assert.equal(e.benchmark_date, null, e.policy_id);
  }
  const published = entries.filter((e) => notPublishedNote(e) === null);
  assert.equal(comparisonHeading("out_of_sample", published), "Published");
  assert.equal(comparisonHeading("reconstruction", [...published, marked[0]]), "Compared with");
  assert.equal(comparisonHeading("fitted", marked), "Target");
  // An export from before the flag still marks this repository's own estimates and nothing else.
  assert.equal(notPublishedNote({ provenance: "line_item" }), null);
  assert.match(notPublishedNote({ provenance: "model_estimate" })!, /this repository's own estimate$/);
});

test("auditHashTarget redirects only #sealed and #bench-<id>", () => {
  assert.equal(auditHashTarget("#sealed"), "/audit#sealed");
  assert.equal(auditHashTarget("#bench-x"), "/audit#bench-x");
  assert.equal(auditHashTarget("#bench-cbo_opt45_all_rates_1pp"), "/audit#bench-cbo_opt45_all_rates_1pp");
  assert.equal(auditHashTarget("#other"), null);
  assert.equal(auditHashTarget(""), null);
});

test("byClassTable shows design and range columns only when distinct_designs is present", () => {
  const legacy: Record<string, ClassEvidenceSummary> = {
    ordinary_rate_change: { label: "ordinary rate change", n: 11, mean_abs_error: 9.0, median_abs_error: 7.3, within_15pct: 8 },
    payroll: { label: "payroll", n: 8, mean_abs_error: 18.6, median_abs_error: 16.4, within_15pct: 4 },
  };
  const legacyTable = byClassTable(legacy);
  assert.equal(legacyTable.showDesignColumns, false);
  assert.equal(legacyTable.ruleSentence, null);
  assert.equal(legacyTable.rows[0].distinct_designs, undefined);
  assert.equal(legacyTable.rows[0].range_shown, undefined);

  const fresh: Record<string, ClassEvidenceSummary> = {
    ordinary_rate_change: {
      ...legacy.ordinary_rate_change,
      distinct_designs: 4,
      designs_deficit_reducing: 4,
      designs_deficit_increasing: 0,
      band_shown_for: ["deficit_reducing"],
    },
    payroll: {
      ...legacy.payroll,
      distinct_designs: 2,
      designs_deficit_reducing: 2,
      designs_deficit_increasing: 0,
      band_shown_for: [],
    },
  };
  const freshTable = byClassTable(fresh);
  assert.equal(freshTable.showDesignColumns, true);
  assert.ok(freshTable.ruleSentence && freshTable.ruleSentence.includes(`${MIN_DISTINCT_DESIGNS} distinct designs`));
  assert.deepEqual(freshTable.rows.map((row) => row.label), ["Income tax rate changes", "Payroll tax changes"]);
  assert.equal(freshTable.rows[0].distinct_designs, 4);
  assert.equal(freshTable.rows[0].range_shown, "Yes, for deficit-reducing reforms");
  assert.equal(freshTable.rows[1].distinct_designs, 2);
  assert.equal(freshTable.rows[1].range_shown, "No");
  assert.equal(rangeShownLabel(["deficit_increasing"]), "Yes, for deficit-increasing reforms");
  assert.equal(rangeShownLabel([]), "No");

  // Works against both committed site_data (no distinct_designs) and freshly exported site_data.
  const live = evidence().out_of_sample_classes;
  const hasDesigns = Object.values(live).every((c) => typeof c.distinct_designs === "number");
  const liveTable = byClassTable(live);
  assert.equal(liveTable.showDesignColumns, hasDesigns);
  assert.equal(liveTable.rows.length, Object.keys(live).length);
});

test("copy guard: audit sources hardcode no data percentages and no site page uses forbidden accuracy claims", () => {
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const auditPage = path.join(webDir, "app", "audit", "page.tsx");
  const auditComponentsDir = path.join(webDir, "components", "audit");
  const auditFiles = [auditPage, ...walkTsx(auditComponentsDir)];

  const FIXED_THRESHOLDS = new Set(["15%", "25%"]);

  for (const file of auditFiles) {
    const code = stripComments(fs.readFileSync(file, "utf8"));
    const matches = code.match(/\b\d+(\.\d+)?%/g) ?? [];
    for (const pct of matches) {
      assert.ok(FIXED_THRESHOLDS.has(pct), `${path.relative(webDir, file)} contains literal percentage ${pct}`);
    }
  }

  const allTsx = [
    ...walkTsx(path.join(webDir, "app")),
    ...walkTsx(path.join(webDir, "components")),
  ];
  assert.ok(allTsx.length > 0);

  for (const file of allTsx) {
    const rel = path.relative(webDir, file);
    const code = stripComments(fs.readFileSync(file, "utf8"));
    assert.doesNotMatch(code, /CBO-verified|certified accurate|official accuracy/i, rel);

    if (/confidence interval/i.test(code)) {
      const plain = code.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
      const sentences = plain.split(/[.!?]+/);
      for (const sentence of sentences) {
        if (/confidence interval/i.test(sentence)) {
          assert.match(sentence, /\bnot (?:a )?(?:[a-z-]+\s+)?confidence interval/i, `${rel}: "${sentence.trim()}"`);
        }
      }
    }
  }
});

test("dollarGap is the unsigned distance between the calculator's figure and the published one", () => {
  assert.equal(dollarGap(-333.7, -650), 316.3);
  assert.equal(dollarGap(7, 11.4), 4.4);
  assert.equal(dollarGap(-61.2, 56.5), 117.7);
  assert.equal(dollarGap(undefined, -650), null);
  assert.equal(dollarGap(-650, null), null);
  assert.equal(dollarGapText(-333.7, -650), "$316.3B");
  assert.equal(dollarGapText(-1500, 1500.04), "$3,000.0B");
  assert.equal(dollarGapText(undefined, -650), "");
});

test("every scored row in the committed export has a dollar gap consistent with its percentage gap", () => {
  for (const entry of scorecardEntries()) {
    const gap = dollarGap(entry.model_10yr_billions, entry.official_10yr_billions);
    assert.ok(gap !== null, entry.policy_id);
    if (entry.official_10yr_billions !== 0) {
      const pct = (gap / Math.abs(entry.official_10yr_billions)) * 100;
      assert.ok(Math.abs(pct - entry.abs_percent_difference) < 0.05, `${entry.policy_id}: ${pct} vs ${entry.abs_percent_difference}`);
    }
  }
});

test("missFor returns approved causes for a known row and null when absent or missing file", () => {
  const sample: MissExplanations = {
    schema_version: 1,
    cause_labels: {
      scope_mismatch: "Different policy scope",
    },
    gap_kind_labels: { scoring_rules: "Different scoring rules" },
    gap_kind_definitions: { scoring_rules: "The two estimates answer slightly different questions." },
    rows: {
      biden_corporate_28: {
        tier: "reconstruction",
        approved_at: "2026-12-07",
        causes: [
          {
            code: "scope_mismatch",
            label: "Different policy scope",
            gap_kind: "scoring_rules",
            summary: "Treasury includes GILTI; I score the statutory rate alone.",
            share_note: "Treasury does not print the GILTI piece separately.",
          },
        ],
        gap_kinds: ["scoring_rules"],
      },
      empty_causes_row: {
        tier: "reconstruction",
        approved_at: "2026-12-07",
        causes: [],
        gap_kinds: [],
      },
    },
  };

  const found = missFor(sample, "biden_corporate_28");
  assert.ok(found);
  assert.equal(found.approved_at, "2026-12-07");
  assert.deepEqual(found.causes, sample.rows.biden_corporate_28.causes);

  assert.equal(missFor(sample, "no_such_row"), null);
  assert.equal(missFor(sample, "toString"), null);
  assert.equal(missFor(sample, "empty_causes_row"), null);
  assert.equal(missFor(null, "biden_corporate_28"), null);
  assert.equal(missFor(undefined, "biden_corporate_28"), null);
});

test("the ledger says how its rows divide, and the parts add up to the whole", () => {
  const tiers = scorecardEntries().map(tierOf);
  const line = ledgerDivision(tiers, sealedBattery()!.rows.length);
  const [rows, blind] = line.split(". ");
  const [total, ...parts] = [...rows.matchAll(/\d+/g)].map((m) => Number(m[0]));
  assert.equal(total, tiers.length);
  assert.equal(parts.reduce((sum, n) => sum + n, 0), total);
  assert.equal(parts.length, new Set(tiers).size);
  assert.match(blind, /^The \d+ blind tests have their own section above\.$/);
});

test("the ledger's division handles one row of a kind, no blind tests and an absent group", () => {
  assert.equal(
    ledgerDivision(["out_of_sample", "out_of_sample", "fitted"], 0),
    "The 3 rows are 2 option checks and 1 row tuned to match.",
  );
  assert.equal(
    ledgerDivision(["reconstruction", "retired", "retired"], 1),
    "The 3 rows are 1 real-policy check and 2 withdrawn comparisons. The blind test has its own section above.",
  );
});

test("a small gap that hides larger ones says so in its row", () => {
  const named = scorecardEntries().filter((row) => row.offsetting_gaps);
  assert.deepEqual(named.map((row) => row.policy_id), ["pl119_21_gift_floor"]);
  for (const row of named) {
    assert.ok(row.abs_percent_difference < 15, row.policy_id);
    assert.match(row.offsetting_gaps ?? "", /^The small gap says less than it seems to\. .+\.$/);
  }
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const table = fs.readFileSync(path.join(webDir, "components", "audit", "Benchmarks.tsx"), "utf8");
  assert.match(table, /<Offsetting row=\{e\} \/>/);
});
