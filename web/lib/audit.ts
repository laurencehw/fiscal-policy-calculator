// Pure logic for the benchmark audit page (/audit) and the /methods summary.
// No React or Node fs imports, so both node:test and client components can import it.
import type { Tier } from "./data";
import { capitalized, listOf } from "./format";
import type { JumpLink } from "./sectionNav";
import { longDate } from "./share";
import { pluralClass } from "./takeaway";
import { FIGURE_TIERS, LEDGER_TIER_NAMES, TUNING_STRESS_TEST } from "./tiers";
import type {
  ClassEvidenceSummary,
  Evidence,
  EvidenceSummary,
  MissExplanationRow,
  MissExplanations,
  ScorecardEntry,
  SealedBattery,
} from "./types";

/** How many distinct designs that move the deficit the same way an error range needs. */
export const MIN_DISTINCT_DESIGNS = 3;

export type ByClassRow = {
  label: string;
  n: number;
  mean_abs_error: number;
  within_15pct: number;
  distinct_designs?: number;
  range_shown?: string;
};

/** Format `band_shown_for` from the exported class summary for the /audit by-class table. */
export function rangeShownLabel(signs: readonly string[] | undefined): string {
  if (!signs || signs.length === 0) return "No";
  const hasReducing = signs.includes("deficit_reducing");
  const hasIncreasing = signs.includes("deficit_increasing");
  if (hasReducing && hasIncreasing) return "Yes, for deficit-reducing and deficit-increasing reforms";
  if (hasReducing) return "Yes, for deficit-reducing reforms";
  if (hasIncreasing) return "Yes, for deficit-increasing reforms";
  return "No";
}

/**
 * Prepare the /audit by-class table rows and whether the design/range columns
 * are present in the export. Older exports lack `distinct_designs`, so the
 * table renders its original four columns without guessing.
 */
export function byClassTable(classes: Record<string, ClassEvidenceSummary>): {
  showDesignColumns: boolean;
  ruleSentence: string | null;
  rows: ByClassRow[];
} {
  const sorted = Object.values(classes).sort((a, b) => a.mean_abs_error - b.mean_abs_error);
  const showDesignColumns = sorted.length > 0 && sorted.every((c) => typeof c.distinct_designs === "number");
  return {
    showDesignColumns,
    ruleSentence: showDesignColumns
      ? `I show an error range for a kind of policy only when its checks cover at least ${MIN_DISTINCT_DESIGNS} distinct designs that move the deficit the same way.`
      : null,
    rows: sorted.map((c) => ({
      label: capitalized(pluralClass(c.label)),
      n: c.n,
      mean_abs_error: c.mean_abs_error,
      within_15pct: c.within_15pct,
      ...(showDesignColumns
        ? {
            distinct_designs: c.distinct_designs,
            range_shown:
              (c.band_shown_for ?? []).length === 0 &&
              (c.designs_deficit_reducing ?? 0) > 0 &&
              (c.designs_deficit_increasing ?? 0) > 0
                ? `No (${c.designs_deficit_reducing} deficit-reducing, ${c.designs_deficit_increasing} deficit-increasing)`
                : rangeShownLabel(c.band_shown_for),
          }
        : {}),
    })),
  };
}

/** A gap in percent to one decimal, so 9 prints as 9.0 beside 10.5. */
export function gapPct(value: number): string {
  return `${value.toFixed(1)}%`;
}

export const TIER_NAME: Record<Tier, string> = LEDGER_TIER_NAMES;

export const TIER_NOTE: Record<Tier, string> = {
  out_of_sample:
    "I work each row out from IRS filer counts, the CBO baseline and each module's revenue arithmetic. No number is tuned to these targets, and I registered each row before it was first scored. The four corporate rows are an exception, because their credit factor is tuned to Tax Foundation and Penn Wharton estimates of other corporate rate changes (see above).",
  fitted:
    "I set the calculator's number from an existing figure for the policy, so the gap here says nothing about accuracy. For nearly all of these rows I chose an amount in the module to reach that figure. Some of those figures have since been replaced by better ones, so a row can show a wide gap. For the investment tax on business owners I repeat CBO's estimate for each year.",
  reconstruction:
    "No number is tuned to the figures these rows are compared with, so a miss here tells us something about the model.",
  retired:
    "On closer reading, the published figure turned out not to be a score of the policy, or another comparison already makes the same check. I keep the row on the record, with the gap it had when I withdrew it.",
};

export type TierCardId = "sealed" | "out-of-sample" | "reconstruction" | "fitted" | "leave-one-out";

export type TierCard = {
  id: TierCardId;
  name: string;
  n: number;
  mean_abs_error: number | null;
  median_abs_error: number | null;
  within_15pct: number | null;
  within_25pct: number | null;
  reading: string;
  notes: string[];
  // Sealed-tier facts
  lock_date?: string;
  entered?: number;
  scored?: number;
  tax_cuts_entered?: number;
  // Pre-registered tier facts
  distinct_designs?: number;
  by_design_mean_abs_error?: number;
  by_design_within_25pct?: number;
  tax_cuts?: number;
  corporate_credit_factor?: number;
  without_corporate_credit_factor_mean?: number;
  without_corporate_credit_factor_within_25pct?: number;
  // Withdrawn comparisons held in place among the reconstructions
  held_in_place_n?: number;
  held_in_place_mean_abs_error?: number;
  retired_targets_n?: number;
  // Leave-one-out facts
  not_cross_validatable?: number;
  held_out_n?: number;
};

/**
 * What the rows that use published amounts themselves are, for the tuned rows on Accuracy. ``n``
 * is how many there are.
 */
export function repeatedAmounts(n: number): string {
  return n === 1
    ? "For the other one, the investment tax on business owners, I repeat CBO's estimate for each year."
    : `For the other ${n} I repeat published amounts.`;
}

/**
 * Rows that left the real-policy checks because their amount had been set from an existing
 * figure, or because the calculator repeats a published one. The average is given
 * with them put back, so a group that got smaller is never read as a calculator that got
 * better or worse.
 */
export function putBackNote(ev: Evidence): string[] {
  const left = ev.calibrated.no_longer_tested_ids ?? [];
  const back = ev.calibrated.reconstruction_carried_put_back;
  if (!left.length || !back) return [];
  return [
    `${left.length} rows are no longer tests, because I had set their amount from an existing figure for the policy. With them put back at the gaps they last had, the average is ${gapPct(back.mean_abs_error)} over ${back.n}.`,
  ];
}

/**
 * How a group reads over the rows that have a published score, said beside the average over all
 * of them and never in its place. Null when every row has one, or when an export does not say.
 */
export function publishedOnlyNote(all: EvidenceSummary, published: EvidenceSummary | undefined): string | null {
  if (!published || published.n >= all.n || published.n === 0) return null;
  const without = all.n - published.n;
  return `${without} of the ${all.n} ${without === 1 ? "has" : "have"} no published score, only an older reference figure. Over the other ${published.n}, the average gap is ${gapPct(published.mean_abs_error)}.`;
}

/** What each comparison is called, by its id. */
export type RowNames = ReadonlyMap<string, string>;

/**
 * The rows that miss by more than their whole published figure, and the average without them.
 * They count like every other row, so this stands beside the average and never replaces it.
 * Given the names of the comparisons, it says which rows they are, unless one has no name.
 */
export function farOffNote(ev: Evidence, names: RowNames = new Map()): string | null {
  const block = ev.calibrated.reconstruction_over_100pct;
  if (!block || !block.rows.length) return null;
  const n = block.rows.length;
  const named = block.rows.flatMap((row) => names.get(row.policy_id) ?? []);
  const which = named.length === n ? ` ${n === 1 ? "It is" : "They are"}: ${named.join("; ")}.` : "";
  return `${n} of the ${ev.calibrated.reconstruction.n} ${n === 1 ? "misses by more than its" : "miss by more than their"} whole published figure and ${n === 1 ? "raises" : "raise"} the average a lot. Without ${n === 1 ? "that row" : "them"} it is ${gapPct(block.without_them.mean_abs_error)}.${which}`;
}

/**
 * What the stress test covers: the rows that still have a tuned amount to take away, told apart
 * from the ones the calculator works out from data already, and the rows it leaves out. An
 * export that does not count the first group gets the last sentence alone.
 */
export function stressTestNotes(loo: Evidence["leave_one_out"]): string[] {
  const { n, held_out_n: held, held_out_mean_abs_error: heldGap, not_cross_validatable: leftOut } = loo;
  return [
    ...(held !== undefined && heldGap !== undefined && held < n
      ? [
          `Only ${held} of the ${n} rows still have a tuned amount to take away, and their average gap is ${gapPct(heldGap)}. The other ${n - held} are worked out from data already and count at their ordinary gaps.`,
        ]
      : []),
    `A further ${leftOut} ${leftOut === 1 ? "row is" : "rows are"} left out, because there is no tuned amount to take away or because the only data to work it out from is the target itself.`,
  ];
}

/**
 * One summary record per validation tier, in reading order:
 * sealed checks (when present), pre-registered predictions, unfitted reconstructions,
 * calibrated references, and leave-one-out. Never computes a pooled figure across tiers.
 */
export function tierCards(ev: Evidence, sealed: SealedBattery | null, names?: RowNames): TierCard[] {
  const cards: TierCard[] = [];

  if (sealed) {
    const s = sealed.summary;
    const cutWord = s.tax_cuts_entered === 1 ? "tax cut" : "tax cuts";
    cards.push({
      id: "sealed",
      name: FIGURE_TIERS.sealed.name,
      n: s.scored,
      mean_abs_error: s.mean_abs_error,
      median_abs_error: null,
      within_15pct: null,
      within_25pct: null,
      reading:
        `I locked these published scores on ${longDate(s.lock_date)}, before I ran the model against them. I never use them to fix the model and never average them with the other groups. ` +
        `They are few (${s.scored} scored of ${s.entered} entered, including ${s.tax_cuts_entered} ${cutWord}), and any row I do use for a fix leaves the set.`,
      notes: [],
      lock_date: s.lock_date,
      entered: s.entered,
      scored: s.scored,
      tax_cuts_entered: s.tax_cuts_entered,
    });
  }

  const oos = ev.out_of_sample;
  const oosNotes: string[] = [];
  if (oos.without_corporate_credit_factor) {
    const wf = oos.without_corporate_credit_factor;
    const factor = oos.corporate_credit_factor !== undefined ? ` (${oos.corporate_credit_factor.toFixed(3)})` : "";
    const within25 = wf.within_25pct !== undefined ? ` (${wf.within_25pct} of ${wf.n} within 25%)` : "";
    oosNotes.push(
      `The corporate rows are not fully independent, because their credit factor${factor} is tuned to Tax Foundation and Penn Wharton estimates of other corporate rate changes. Without the factor, this group averages ${gapPct(wf.mean_abs_error)}${within25}.`,
    );
  }
  if (oos.distinct_designs !== undefined) {
    const byDesign = oos.by_design
      ? ` Counting each reform once, the average gap is ${gapPct(oos.by_design.mean_abs_error)}` +
        (oos.by_design.within_25pct !== undefined ? ` (${oos.by_design.within_25pct} of ${oos.by_design.n} within 25%).` : ".")
      : "";
    oosNotes.push(
      `The ${oos.n} rows cover ${oos.distinct_designs} distinct reforms, because some were priced in several editions or at several rates. Rows of the same reform are not independent tests.${byDesign}`,
    );
  }
  if (oos.tax_cuts === 0) {
    oosNotes.push(
      "None of these rows is a tax cut. CBO's Options volumes list policies that reduce the deficit, so every tax row raises revenue.",
    );
  }
  cards.push({
    id: "out-of-sample",
    name: TIER_NAME.out_of_sample,
    n: oos.n,
    mean_abs_error: oos.mean_abs_error,
    median_abs_error: oos.median_abs_error,
    within_15pct: oos.within_15pct,
    within_25pct: oos.within_25pct ?? null,
    reading:
      "I work each row out from data, with no number tuned to its target, and I registered it before it was first scored. I later studied where these rows missed to fix the model, which makes this group closer to a practice set than to a blind test.",
    notes: oosNotes,
    ...(oos.distinct_designs !== undefined ? { distinct_designs: oos.distinct_designs } : {}),
    ...(oos.by_design !== undefined ? { by_design_mean_abs_error: oos.by_design.mean_abs_error } : {}),
    ...(oos.by_design?.within_25pct !== undefined ? { by_design_within_25pct: oos.by_design.within_25pct } : {}),
    ...(oos.tax_cuts !== undefined ? { tax_cuts: oos.tax_cuts } : {}),
    ...(oos.corporate_credit_factor !== undefined ? { corporate_credit_factor: oos.corporate_credit_factor } : {}),
    ...(oos.without_corporate_credit_factor !== undefined
      ? { without_corporate_credit_factor_mean: oos.without_corporate_credit_factor.mean_abs_error }
      : {}),
    ...(oos.without_corporate_credit_factor?.within_25pct !== undefined
      ? { without_corporate_credit_factor_within_25pct: oos.without_corporate_credit_factor.within_25pct }
      : {}),
  });

  const rec = ev.calibrated.reconstruction;
  const recPublished = publishedOnlyNote(rec, ev.calibrated.reconstruction_published_targets);
  const recFarOff = farOffNote(ev, names);
  const recHeld = ev.calibrated.reconstruction_retired_held_in_place;
  const retired = ev.calibrated.retired_targets;
  cards.push({
    id: "reconstruction",
    name: TIER_NAME.reconstruction,
    n: rec.n,
    mean_abs_error: rec.mean_abs_error,
    median_abs_error: rec.median_abs_error,
    within_15pct: rec.within_15pct,
    within_25pct: rec.within_25pct ?? null,
    reading:
      "No number is tuned to the figures these rows are compared with, so a miss here tells us something about the model. This is the fairer guide for policies unlike the standard rate and spending options above.",
    notes: [
      ...(recFarOff ? [recFarOff] : []),
      ...(recPublished ? [recPublished] : []),
      `With the ${retired.n} withdrawn ${retired.n === 1 ? "comparison put back at the gap it" : "comparisons put back at the gaps they"} had when I withdrew ${retired.n === 1 ? "it" : "them"}, the average is ${gapPct(recHeld.mean_abs_error)} over ${recHeld.n}.`,
      ...putBackNote(ev),
    ],
    held_in_place_n: recHeld.n,
    held_in_place_mean_abs_error: recHeld.mean_abs_error,
    retired_targets_n: retired.n,
  });

  const fit = ev.calibrated.fitted;
  const fitPublished = publishedOnlyNote(fit, ev.calibrated.fitted_published_targets);
  cards.push({
    id: "fitted",
    name: TIER_NAME.fitted,
    n: fit.n,
    mean_abs_error: fit.mean_abs_error,
    median_abs_error: fit.median_abs_error,
    within_15pct: fit.within_15pct,
    within_25pct: fit.within_25pct ?? null,
    reading:
      "I set each number from an existing figure for the policy, either by choosing an amount in the module to reach it or by using the published amounts themselves. The gaps here say nothing about accuracy.",
    notes: fitPublished ? [fitPublished] : [],
  });

  const loo = ev.leave_one_out;
  cards.push({
    id: "leave-one-out",
    name: TUNING_STRESS_TEST.name,
    n: loo.n,
    mean_abs_error: loo.mean_abs_error,
    median_abs_error: loo.median_abs_error,
    within_15pct: loo.within_15pct,
    within_25pct: loo.within_25pct ?? null,
    reading:
      "This test takes a tuned amount away and lets the module work it out from shared base data, without using any of the targets. It shows how much of a tuned row's closeness comes from the tuning.",
    notes: stressTestNotes(loo),
    not_cross_validatable: loo.not_cross_validatable,
    ...(loo.held_out_n !== undefined ? { held_out_n: loo.held_out_n } : {}),
  });

  return cards;
}

/**
 * Explicit map from scorecard `official_source` and sealed `source` strings to short
 * publishing-house names. Built from every distinct published source in
 * site_data/validation/scorecard.json and site_data/validation/sealed.json.
 * Anything unrecognized is omitted.
 */
const BENCH_SOURCE_RULES: readonly [RegExp, string][] = [
  [/\bCBO\b|Congressional Budget Office/i, "CBO"],
  [/\bJCT\b|Joint Committee on Taxation/i, "JCT"],
  [/\bTreasury\b/i, "Treasury"],
  [/President's budget/i, "OMB"],
  [/Penn Wharton Budget Model|\bPWBM\b/i, "Penn Wharton Budget Model"],
  [/Tax Foundation/i, "Tax Foundation"],
  [/Tax Policy Center/i, "Tax Policy Center"],
  [/Social Security Trustees/i, "Social Security Trustees"],
  [/\bCRFB\b|Committee for a Responsible Federal Budget/i, "CRFB"],
  [/Budget Lab/i, "The Budget Lab at Yale"],
];

/**
 * Distinct publishing houses behind the published benchmark rows.
 * A row whose figure no document prints is not a published score and contributes nothing.
 */
export function benchSources(
  entries: Pick<ScorecardEntry, "official_source" | "provenance" | "target_is_published">[],
  sealed: SealedBattery | null,
): string[] {
  const texts: string[] = [];
  for (const entry of entries) {
    if (notPublishedNote(entry) !== null) continue;
    if (entry.official_source) texts.push(entry.official_source);
  }
  if (sealed) {
    for (const row of sealed.rows) {
      if (row.source) texts.push(row.source);
    }
  }
  const found = new Set<string>();
  for (const text of texts) {
    for (const [pattern, name] of BENCH_SOURCE_RULES) {
      if (pattern.test(text)) found.add(name);
    }
  }
  return BENCH_SOURCE_RULES.map(([, name]) => name).filter((name) => found.has(name));
}

/** What the ledger prints in place of a source when no document prints a row's figure, else null. */
export function notPublishedNote(
  entry: Pick<ScorecardEntry, "provenance" | "target_is_published">,
): string | null {
  if (entry.provenance === "model_estimate") return "Not a published score: this repository's own estimate";
  return entry.target_is_published === false ? "Not a published score" : null;
}

/** The heading over a ledger group's comparison figures: "Published" only where every row's figure is. */
export function comparisonHeading(
  tier: Tier,
  rows: readonly Pick<ScorecardEntry, "provenance" | "target_is_published">[],
): "Target" | "Published" | "Compared with" {
  if (tier === "fitted") return "Target";
  return rows.every((row) => notPublishedNote(row) === null) ? "Published" : "Compared with";
}

/**
 * How the ledger's rows divide, so a reader can add up the counts the page gives elsewhere:
 * "The 116 rows are 44 option checks, 48 real-policy checks, 22 rows tuned to match and
 * 2 withdrawn comparisons." `tiers` holds each row's group.
 */
export function ledgerDivision(tiers: readonly Tier[], blindTests: number): string {
  const counted = (tier: Tier, one: string, many: string): string[] => {
    const n = tiers.filter((t) => t === tier).length;
    return n ? [`${n} ${n === 1 ? one : many}`] : [];
  };
  const parts = [
    ...counted("out_of_sample", "option check", "option checks"),
    ...counted("reconstruction", "real-policy check", "real-policy checks"),
    ...counted("fitted", "row tuned to match", "rows tuned to match"),
    ...counted("retired", "withdrawn comparison", "withdrawn comparisons"),
  ];
  const blind = blindTests
    ? ` The ${blindTests === 1 ? "blind test has its" : `${blindTests} blind tests have their`} own section above.`
    : "";
  return `The ${tiers.length} rows are ${listOf(parts)}.${blind}`;
}

/** Join names in house prose style: "A, B and C". */
export function joinList(items: string[]): string {
  if (items.length <= 1) return items[0] ?? "";
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}

/** Links to the Audit page's sections in their order, without a section that has nothing to show today. */
export function auditLinks(has: {
  gaps: boolean;
  scorers: boolean;
  slices: boolean;
  sealed: boolean;
  cbo2027: boolean;
  twoModels: boolean;
}): JumpLink[] {
  const links: (JumpLink | false)[] = [
    { label: "Three kinds of check", href: "#first-look" },
    { label: "Reading a figure", href: "#read-a-figure" },
    has.gaps && { label: "Reading a gap", href: "#read-a-gap" },
    { label: "How checks shaped the tool", href: "#history" },
    has.scorers && { label: "Where scorers disagree", href: "#experts" },
    { label: "Plain and technical names", href: "#glossary" },
    { label: "Every group in detail", href: "#summary" },
    { label: "By kind of policy", href: "#by-class" },
    has.slices && { label: "By direction and size", href: "#by-sign-size" },
    { label: "Option checks, plotted", href: "#scatter" },
    has.sealed && { label: "Blind tests", href: "#sealed" },
    has.cbo2027 && { label: "CBO's December release", href: "#cbo-2027" },
    has.twoModels && { label: "Two open-source models", href: "#two-models" },
    { label: "Every benchmark", href: "#ledger" },
    { label: "Tuned rows", href: "#other-checks" },
    { label: "Limits", href: "#limits" },
    { label: "Cite", href: "#cite" },
  ];
  return links.filter((link) => link !== false);
}

/** Redirect target for old /methods hash links that moved to /audit, or null to stay put. */
export function auditHashTarget(hash: string): string | null {
  if (hash === "#sealed" || /^#bench-[A-Za-z0-9_-]+$/.test(hash)) return `/audit${hash}`;
  return null;
}

/**
 * A row's gap in dollars, unsigned like the percentage beside it: the distance between the
 * calculator's figure and the published one. Null when the row has not been scored.
 */
export function dollarGap(model: number | null | undefined, published: number | null | undefined): number | null {
  if (typeof model !== "number" || typeof published !== "number") return null;
  if (!Number.isFinite(model) || !Number.isFinite(published)) return null;
  return Math.abs(model - published);
}

/** The dollar gap as the ledger prints it ("$316.3B"), or "" when there is none. */
export function dollarGapText(model: number | null | undefined, published: number | null | undefined): string {
  const gap = dollarGap(model, published);
  if (gap === null) return "";
  return `$${gap.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}B`;
}

/** Look up one benchmark or sealed row's owner-approved miss explanation, or null if absent. */
export function missFor(
  file: MissExplanations | null | undefined,
  rowId: string,
): MissExplanationRow | null {
  if (!file || !file.rows || !Object.prototype.hasOwnProperty.call(file.rows, rowId)) {
    return null;
  }
  const row = file.rows[rowId];
  if (!row || typeof row.approved_at !== "string" || !Array.isArray(row.causes) || row.causes.length === 0) {
    return null;
  }
  return row;
}
