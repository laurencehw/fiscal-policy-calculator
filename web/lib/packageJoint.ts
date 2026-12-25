// Build's second total (bet 4): the calculator's own conventional scores for the
// ticked rows, on one window and, unless a tariff is among them, one baseline,
// with every measured overlap applied, and plain sentences about every other pair.
//
// Everything comes from site_data/package-joint.json, which export_static.py
// writes from fiscal_model/package_interactions.py. Nothing here invents a
// number: a measured overlap is a share of the reference member's own yield,
// applied to the calculator's score for that member.
import { listOf, shortLabel } from "./format";
import { FIGURE_TIERS, RETIRED_TIER } from "./tiers";
import type { BuildRow } from "./types";

export type JointPair = {
  a: string;
  b: string;
  kind: "interacting" | "structurally_additive" | "no_overlap" | "unmodelled";
  /** The overlap as a share of the reference member's standalone yield (revenue convention). */
  share: number | null;
  reference: string | null;
  /** How the overlap was measured; absent in snapshots made before 21 December 2026, all microsim. */
  method?: "microsim" | "calculator" | null;
};

export type PackageJoint = {
  channels: Record<string, string[]>;
  channel_labels: Record<string, string>;
  measurable: string[];
  pairs: JointPair[];
};

export type Overlap = { a: string; b: string; reference: string; share: number; billions: number };

export type CalculatorTotal = {
  /** Billions over the calculator's window, deficit convention. */
  value: number;
  /** Ticked rows the calculator scores, in catalog order. */
  scored: string[];
  /** Ticked rows it does not score, with their list prices. */
  excluded: { id: string; label: string; score: number }[];
  overlaps: Overlap[];
  /** How many of the scored rows sit in each validation tier. */
  tiers: Record<string, number>;
};

function pairOf(joint: PackageJoint, x: string, y: string): JointPair | undefined {
  const [a, b] = x < y ? [x, y] : [y, x];
  return joint.pairs.find((p) => p.a === a && p.b === b);
}

function ticked(rows: BuildRow[], selected: string[]): BuildRow[] {
  const ids = new Set(selected);
  return rows.filter((r) => ids.has(r.build_id));
}

/**
 * The calculator's total for the ticked rows, or null when there is nothing to
 * show beside the list-price sum (fewer than two policies, or none it scores).
 * `tiers` maps a build id to its scorecard tier; a row with none counts as "none".
 */
export function calculatorTotal(
  rows: BuildRow[],
  selected: string[],
  calculator: Record<string, number>,
  joint: PackageJoint,
  tiers: Record<string, string> = {},
  /** Fewest ticked rows before a total is shown. Build's selected estimate passes 1. */
  minimum = 2,
): CalculatorTotal | null {
  const list = ticked(rows, selected);
  if (list.length < minimum) return null;
  const scored = list.filter((r) => typeof calculator[r.build_id] === "number").map((r) => r.build_id);
  if (!scored.length) return null;
  const excluded = list
    .filter((r) => !scored.includes(r.build_id))
    .map((r) => ({ id: r.build_id, label: shortLabel(r.label), score: r.score }));
  let value = scored.reduce((sum, id) => sum + calculator[id], 0);
  const overlaps: Overlap[] = [];
  for (let i = 0; i < scored.length; i++) {
    for (let j = i + 1; j < scored.length; j++) {
      const pair = pairOf(joint, scored[i], scored[j]);
      if (!pair || pair.kind !== "interacting" || pair.share === null || !pair.reference) continue;
      // A negative share is less revenue than the two alone, so the deficit is higher.
      const billions = -pair.share * Math.abs(calculator[pair.reference]);
      overlaps.push({ a: pair.a, b: pair.b, reference: pair.reference, share: pair.share, billions });
      value += billions;
    }
  }
  const counts: Record<string, number> = {};
  for (const id of scored) {
    const tier = tiers[id] || "none";
    counts[tier] = (counts[tier] ?? 0) + 1;
  }
  return { value, scored, excluded, overlaps, tiers: counts };
}

/** [one in a count, several in a count, "all are …", "the one is …"] for each scorecard tier. */
const TIER_WORDS: Record<string, [string, string, string, string]> = {
  fitted: ["set from an existing figure", "set from existing figures", "set from existing figures", "set from an existing figure"],
  out_of_sample: [
    FIGURE_TIERS.out_of_sample.singular.toLowerCase(),
    FIGURE_TIERS.out_of_sample.name.toLowerCase(),
    FIGURE_TIERS.out_of_sample.name.toLowerCase(),
    `an ${FIGURE_TIERS.out_of_sample.singular.toLowerCase()}`,
  ],
  reconstruction: [
    FIGURE_TIERS.reconstruction.singular.toLowerCase(),
    FIGURE_TIERS.reconstruction.name.toLowerCase(),
    FIGURE_TIERS.reconstruction.name.toLowerCase(),
    `a ${FIGURE_TIERS.reconstruction.singular.toLowerCase()}`,
  ],
  retired: [
    `with a ${RETIRED_TIER.singular.toLowerCase()}`,
    `with ${RETIRED_TIER.name.toLowerCase()}`,
    `scored against ${RETIRED_TIER.name.toLowerCase()}`,
    `scored against a ${RETIRED_TIER.singular.toLowerCase()}`,
  ],
  none: [
    `with ${FIGURE_TIERS.none.singular}`,
    `with ${FIGURE_TIERS.none.singular}`,
    "without a published benchmark",
    "without a published benchmark",
  ],
};

/** Which kinds of check the scored rows had, e.g. "Mixes kinds of check: 1 option check, 3 real-policy checks." */
export function tierSentence(tiers: Record<string, number>): string {
  const keys = [...Object.keys(TIER_WORDS), ...Object.keys(tiers).filter((k) => !(k in TIER_WORDS))].filter((k) => tiers[k]);
  const words = (k: string, n: number) => (TIER_WORDS[k] ? TIER_WORDS[k][n === 1 ? 0 : 1] : k);
  if (keys.length === 1) {
    const k = keys[0];
    const n = tiers[k];
    const lead = n === 1 ? "The one I score is" : n === 2 ? "Both are" : `All ${n} are`;
    return `${lead} ${TIER_WORDS[k] ? TIER_WORDS[k][n === 1 ? 3 : 2] : k}.`;
  }
  return `Mixes kinds of check: ${keys.map((k) => `${tiers[k]} ${words(k, tiers[k])}`).join(", ")}.`;
}

const LIMIT = 4;

/** One tax or program and the pairs of ticked policies that act on it with no joint model. */
type SharedChannel = { what: string; ids: string[]; pairs: [string, string][] };

/**
 * The pairs of each tax or program, named once: "A, B and C (Medicare)". A program where
 * some pairs do have a joint model lists its other pairs one by one, so that the sentence
 * never says a modeled pair has none.
 */
function sharedGroups(channels: Iterable<SharedChannel>, name: (id: string) => string): string[] {
  const groups: string[] = [];
  for (const { what, ids, pairs } of channels) {
    const every = pairs.length === (ids.length * (ids.length - 1)) / 2;
    for (const members of every ? [ids] : pairs) groups.push(`${listOf(members.map(name))} (${what})`);
  }
  return groups;
}

/** The first few, then how many are left; never "and 1 more", which would save nothing. */
function listPairs(names: string[]): string {
  if (names.length <= LIMIT + 1) return names.join("; ");
  return `${names.slice(0, LIMIT).join("; ")}; and ${names.length - LIMIT} more`;
}

/**
 * Plain sentences about how the ticked policies interact, from the microsim's
 * classification. Empty for fewer than two policies. A pair the calculator adds
 * by construction is said to be that, never "no interaction".
 */
export function interactionNotes(rows: BuildRow[], selected: string[], joint: PackageJoint): string[] {
  const list = ticked(rows, selected);
  if (list.length < 2) return [];
  const name = (id: string) => shortLabel(rows.find((r) => r.build_id === id)?.label ?? id);
  const notes: string[] = [];
  const additive: string[] = [];
  const shared = new Map<string, SharedChannel>();
  let unmodeled = false;
  for (let i = 0; i < list.length; i++) {
    for (let j = i + 1; j < list.length; j++) {
      const x = list[i].build_id;
      const y = list[j].build_id;
      const pair = pairOf(joint, x, y);
      if (pair && pair.kind !== "unmodelled") {
        if (pair.kind === "interacting" && pair.share !== null && pair.reference) {
          const pct = Math.abs(pair.share * 100).toFixed(0);
          const way = pair.share < 0 ? "less" : "more";
          notes.push(
            `${name(x)} and ${name(y)} overlap. Scored together ${pair.method === "calculator" ? "with the calculator's own formulas" : "on the CPS microsimulation"} they raise ${way} revenue than the two alone, by about ${pct}% of the standalone effect of ${name(pair.reference)}. That share is applied in the calculator total.`,
          );
        } else if (pair.kind === "interacting") {
          notes.push(`${name(x)} and ${name(y)} overlap, and the overlap has not been measured.`);
        } else if (pair.kind === "structurally_additive") {
          additive.push(`${name(x)} and ${name(y)}`);
        }
        continue;
      }
      unmodeled = true;
      const cx = joint.channels[x] ?? [];
      const both = (joint.channels[y] ?? []).filter((c) => cx.includes(c));
      if (both.length) {
        const what = both.map((c) => joint.channel_labels[c] ?? c).join(", ");
        const group = shared.get(what) ?? { what, ids: [], pairs: [] };
        for (const id of [x, y]) if (!group.ids.includes(id)) group.ids.push(id);
        group.pairs.push([x, y]);
        shared.set(what, group);
      }
    }
  }
  if (additive.length) {
    notes.push(
      `${listPairs(additive)} add by construction in this model: the calculator applies one after the other, so it cannot see an overlap. That is not a measurement of zero.`,
    );
  }
  if (shared.size) {
    notes.push(`These act on the same tax or program and have no joint model, so their sum is not a joint score: ${listPairs(sharedGroups(shared.values(), name))}.`);
  }
  if (unmodeled) notes.push(notes.length ? "Other interactions are not modeled." : "Interactions between these policies are not modeled.");
  return notes;
}
