// Pure logic for the benchmark audit page (/audit) and the /methods summary.
// No React or Node fs imports, so both node:test and client components can import it.
import type { Tier } from "./data";
import { longDate } from "./share";
import type { Evidence, ScorecardEntry, SealedBattery } from "./types";

/** A gap in percent to one decimal, so 9 prints as 9.0 beside 10.5. */
export function gapPct(value: number): string {
  return `${value.toFixed(1)}%`;
}

export const TIER_NAME: Record<Tier, string> = {
  out_of_sample: "Out-of-sample predictions",
  fitted: "Fitted to a target score",
  reconstruction: "Reconstructions, not fitted",
  retired: "Withdrawn targets",
};

export const TIER_NOTE: Record<Tier, string> = {
  out_of_sample:
    "These are built bottom-up from IRS filer counts, the CBO baseline and each module's revenue arithmetic. No constant is fitted to these targets, and I registered each one before it was first scored. One exception to read with them: the four corporate rows use a credit factor calibrated to Tax Foundation and Penn Wharton estimates of other corporate rate changes (see above).",
  fitted:
    "I chose a constant in the module so that the model reproduces this score. Small errors here follow by construction and say little about accuracy. Two of these targets are not published scores at all (marked below), so they test only that the module reproduces its own calibration.",
  reconstruction:
    "These are scored against a published figure that no constant is fitted to, so a miss here tells us something about the model.",
  retired:
    "On closer reading, the target turned out not to be a published score of this policy. I keep the row on the record, with the error it carried when I withdrew it.",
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
  // Out-of-sample facts
  distinct_designs?: number;
  by_design_mean_abs_error?: number;
  by_design_within_25pct?: number;
  tax_cuts?: number;
  corporate_credit_factor?: number;
  without_corporate_credit_factor_mean?: number;
  without_corporate_credit_factor_within_25pct?: number;
  // Fitted / reconstruction "held in place" facts
  held_in_place_n?: number;
  held_in_place_mean_abs_error?: number;
  retired_targets_n?: number;
  // Leave-one-out facts
  not_cross_validatable?: number;
};

/**
 * One summary record per validation tier, in reading order:
 * sealed checks (when present), out-of-sample predictions, reconstructions not fitted,
 * fitted to a target score, and leave-one-out. Never computes a pooled figure across tiers.
 */
export function tierCards(ev: Evidence, sealed: SealedBattery | null): TierCard[] {
  const cards: TierCard[] = [];

  if (sealed) {
    const s = sealed.summary;
    const cutWord = s.tax_cuts_entered === 1 ? "tax cut" : "tax cuts";
    cards.push({
      id: "sealed",
      name: "Sealed checks",
      n: s.scored,
      mean_abs_error: s.mean_abs_error,
      median_abs_error: null,
      within_15pct: null,
      within_25pct: null,
      reading:
        `Published scores locked on ${longDate(s.lock_date)} before the model was run against them, never debugged against, and never pooled with the other tiers. ` +
        `They are few (${s.scored} scored of ${s.entered} entered, including ${s.tax_cuts_entered} ${cutWord}), and any row read for a fix leaves the set.`,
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
      `The corporate rows are not fully independent: their credit factor${factor} is calibrated to Tax Foundation and Penn Wharton estimates of other corporate rate changes. Without the factor, this tier averages ${gapPct(wf.mean_abs_error)}${within25}.`,
    );
  }
  if (oos.distinct_designs !== undefined) {
    const byDesign = oos.by_design
      ? ` Counting each reform once, the average gap is ${gapPct(oos.by_design.mean_abs_error)}` +
        (oos.by_design.within_25pct !== undefined ? ` (${oos.by_design.within_25pct} of ${oos.by_design.n} within 25%).` : ".")
      : "";
    oosNotes.push(
      `${oos.n} rows cover ${oos.distinct_designs} distinct reforms across editions and rate steps; rows of one design are not independent tests.${byDesign}`,
    );
  }
  if (oos.tax_cuts === 0) {
    oosNotes.push(
      "None of these rows is a tax cut: CBO's Options volumes list deficit-reducing policies, so every tax row raises revenue.",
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
      "Each row is built bottom-up, with no constant fitted to its target, and I registered it before it was first scored. But several later fixes to the model were found by studying where these rows missed, so this tier is closer to a development set than to a sealed test.",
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
      "Scored against published figures that no constant is fitted to, so a miss here tells us something about the model. This is the fairer guide for policies unlike the standard rate and spending options above.",
    notes: [
      `With the ${retired.n} withdrawn ${retired.n === 1 ? "target" : "targets"} held in place at the error carried when withdrawn: ${gapPct(recHeld.mean_abs_error)} over ${recHeld.n}.`,
    ],
    held_in_place_n: recHeld.n,
    held_in_place_mean_abs_error: recHeld.mean_abs_error,
    retired_targets_n: retired.n,
  });

  const fit = ev.calibrated.fitted;
  const fitHeld = ev.calibrated.fitted_held_in_place;
  cards.push({
    id: "fitted",
    name: TIER_NAME.fitted,
    n: fit.n,
    mean_abs_error: fit.mean_abs_error,
    median_abs_error: fit.median_abs_error,
    within_15pct: fit.within_15pct,
    within_25pct: fit.within_25pct ?? null,
    reading:
      "I chose a constant in the relevant module so that the model reproduces each target score. Small gaps here follow by construction and say little about independent accuracy.",
    notes: [
      `Holding in place the rows whose published target was later corrected: ${gapPct(fitHeld.mean_abs_error)} over ${fitHeld.n}.`,
    ],
    held_in_place_n: fitHeld.n,
    held_in_place_mean_abs_error: fitHeld.mean_abs_error,
  });

  const loo = ev.leave_one_out;
  cards.push({
    id: "leave-one-out",
    name: "Leave-one-out",
    n: loo.n,
    mean_abs_error: loo.mean_abs_error,
    median_abs_error: loo.median_abs_error,
    within_15pct: loo.within_15pct,
    within_25pct: loo.within_25pct ?? null,
    reading:
      "Removes each fitted constant in turn and asks whether the module can recover its target from its shared base data or remaining targets alone. It measures how much of a fitted score rests on the fitted constant.",
    notes: [
      `A further ${loo.not_cross_validatable} fitted ${loo.not_cross_validatable === 1 ? "case" : "cases"} cannot be tested this way.`,
    ],
    not_cross_validatable: loo.not_cross_validatable,
  });

  return cards;
}

/**
 * Explicit map from scorecard `official_source` and sealed `source` strings to short
 * publishing-house names. Built from every distinct published source in
 * site_data/validation/scorecard.json and site_data/validation/sealed.json.
 * Anything unrecognized (e.g. "Biden proposal", "Obama/Biden proposal") is omitted.
 */
const BENCH_SOURCE_RULES: readonly [RegExp, string][] = [
  [/\bCBO\b|Congressional Budget Office/i, "CBO"],
  [/\bJCT\b|Joint Committee on Taxation/i, "JCT"],
  [/\bTreasury\b/i, "Treasury"],
  [/Penn Wharton Budget Model|\bPWBM\b/i, "Penn Wharton Budget Model"],
  [/Tax Foundation/i, "Tax Foundation"],
  [/Social Security Trustees/i, "Social Security Trustees"],
  [/\bCRFB\b/i, "CRFB"],
];

/**
 * Distinct publishing houses behind the published benchmark rows.
 * Rows with provenance "model_estimate" are not published scores and contribute nothing.
 */
export function benchSources(
  entries: Pick<ScorecardEntry, "official_source" | "provenance">[],
  sealed: SealedBattery | null,
): string[] {
  const texts: string[] = [];
  for (const entry of entries) {
    if (entry.provenance === "model_estimate") continue;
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

/** Join names in house prose style: "A, B and C". */
export function joinList(items: string[]): string {
  if (items.length <= 1) return items[0] ?? "";
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}

/** Redirect target for old /methods hash links that moved to /audit, or null to stay put. */
export function auditHashTarget(hash: string): string | null {
  if (hash === "#sealed" || /^#bench-[A-Za-z0-9_-]+$/.test(hash)) return `/audit${hash}`;
  return null;
}
