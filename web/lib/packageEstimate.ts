// Build's selected estimate (outside review, 12 Dec 2026, task 02). One record
// says which total the package leads with, and every output (summary, bars,
// target, scale check, chart, CSV, citation, copied link) is drawn from it, so
// an export can never carry the other method's total as its only figure.
//
// Two bases exist. "calculator" is this calculator's conventional scores on one
// window, with every measured overlap applied. They share one baseline unless a
// tariff is among them (`scoredAgainst`). "list" is the sum of each row's list
// price on its source's own window. A difference between them is legitimate;
// losing the selected one on the way out is the defect.
import { listOf, money, shortLabel } from "./format";
import { LIST_SUM_NOTE, type EstimateIdentity } from "./identity";
import type { LawResolution } from "./lawStatus";
import { listPriceStatus, type ListPriceStatus } from "./package";
import { calculatorTotal, type Overlap, type PackageJoint } from "./packageJoint";
import { publishedText, type PublishedRange } from "./publishedRange";
import type { BuildRow } from "./types";

export type Basis = "calculator" | "list";

export const BASES: readonly Basis[] = ["calculator", "list"];

/** Read `?basis=`; anything else is null, so the default rule applies. */
export function parseBasis(value: string | null | undefined): Basis | null {
  return value === "calculator" || value === "list" ? value : null;
}

export type Component = {
  id: string;
  label: string;
  /** Unrounded billions in this basis, deficit convention. */
  amount: number;
  /** Who produced this component's figure. */
  producer: string;
  sourceStatus: ListPriceStatus;
  /** Both ends where a list price is the smaller end of a published range. */
  range?: PublishedRange | null;
};

export type PackageEstimate = {
  basis: Basis;
  /** Unrounded billions, deficit convention. Rounded only for display. */
  value: number;
  unit: "billions of dollars";
  /** "This calculator", or who stands behind a sum of list prices (`listProducer`). */
  producer: string;
  /** The calculator's years, or "each source's own years". */
  window: string;
  baseline: string;
  /**
   * The rows in the calculator's total whose scores start from something other than the
   * CBO baseline (the tariffs), with what that is; null when there are none. It is
   * `current` when that is today's law, the tariffs in force, and false in a package
   * cited before 27 December 2026, whose tariffs were measured against 2024's.
   */
  scoredAgainst: { phrase: string; labels: string[]; all: boolean; current: boolean } | null;
  legalStatus: "current law";
  /** The ids as ticked, which the link and citation reopen. */
  selected: string[];
  /** The ids that count against current law (task 01). */
  counted: string[];
  /** The ids whose figures are in `value`. */
  covered: string[];
  /** Counted ids left out of `value`, with why. */
  excluded: { id: string; label: string; reason: string; listPrice: number }[];
  /** Selected ids current law sets aside (task 01), with the sentence for each. */
  lawNotes: string[];
  components: Component[];
  /** Measured overlaps added to the calculator total; empty on the list basis. */
  interactions: Overlap[];
  snapshot: string;
  /** True when part of the package is not in `value`. */
  subtotal: boolean;
  /** "2 of 3 scored" style coverage. */
  coverage: { scored: number; of: number };
  /** How many of the policies the calculator scores, whichever total leads. */
  calculatorCoverage: { scored: number; of: number };
  /** The other basis's total, when it exists, so a reader can compare deliberately. */
  other: { basis: Basis; value: number; producer: string; window: string; subtotal: boolean } | null;
  /** True when the two totals point opposite ways (strictly, on unrounded values). */
  oppositeSign: boolean;
  /** True when they do so only because the calculator leaves some of the policies out. */
  oppositeByCoverage: boolean;
  /** The policy whose two figures differ by the most dollars, when both bases exist. */
  driver: { id: string; label: string; calculator: number; list: number; difference: number } | null;
  /** Which list prices no document prints or are one end of a range, and what stands in their place. */
  sourceTerms: string[];
};

export type EstimateInputs = {
  rows: BuildRow[];
  selected: string[];
  law: LawResolution;
  lawNotes: string[];
  calculator: Record<string, number>;
  joint: PackageJoint | null;
  tiers?: Record<string, string>;
  /** The reader's choice, from the URL; null means the default rule. */
  basis: Basis | null;
  budgetWindow: string;
  baseline: string;
  snapshot: string;
};

const PUBLISHED_LIST = "Published estimates";
const PART_OWN_LIST = "Published estimates and this calculator";
const MIXED_LIST = "Mixed reference prices";

/** Who stands behind a sum of list prices. */
function listProducer(list: BuildRow[]): string {
  const from = new Set(list.map(listPriceStatus));
  if (from.has("unpublished")) return MIXED_LIST;
  return from.has("calculator") ? PART_OWN_LIST : PUBLISHED_LIST;
}

/** The name a sum of list prices carries, by who stands behind it. */
const LIST_SUM_NAME: Record<string, string> = {
  [PUBLISHED_LIST]: "Sum of published list prices",
  [PART_OWN_LIST]: "Sum of published and calculated list prices",
  [MIXED_LIST]: "Sum of mixed reference prices",
};

/**
 * The default basis: the calculator whenever it scores at least one counted row,
 * so one policy reads the same conventional figure as its own page. The list sum
 * leads only when the calculator scores nothing in the package.
 */
export function defaultBasis(counted: string[], calculator: Record<string, number>): Basis {
  return counted.some((id) => typeof calculator[id] === "number") ? "calculator" : "list";
}

/**
 * True when a link without `basis=` would have led with a different total before
 * 12 Dec 2026. The old rule led with the list sum unless the calculator scored
 * every ticked policy and there were at least two.
 */
export function oldConventionDiffers(counted: string[], calculator: Record<string, number>, basis: Basis): boolean {
  const scored = counted.filter((id) => typeof calculator[id] === "number").length;
  const oldBasis: Basis = counted.length >= 2 && scored === counted.length ? "calculator" : "list";
  return counted.length > 0 && oldBasis !== basis;
}

/** The tariffs among the scored rows, and what their scores start from (LawStatus.starts_from, or scored_against). */
function tariffStartingPoint(scored: BuildRow[]): PackageEstimate["scoredAgainst"] {
  const older = scored.filter((r) => r.status?.scored_against);
  const tariffs = older.length ? older : scored.filter((r) => r.status?.starts_from);
  if (!tariffs.length) return null;
  const { scored_against, starts_from } = tariffs[0].status!;
  return {
    phrase: (scored_against || starts_from)!,
    labels: tariffs.map((r) => shortLabel(r.label)),
    all: tariffs.length === scored.length,
    current: !scored_against,
  };
}

/** "CBO February 2026 baseline", with the tariffs' own starting point added or in its place. */
function calculatorBaseline(baseline: string, tariffs: PackageEstimate["scoredAgainst"]): string {
  if (!tariffs) return baseline;
  if (tariffs.current) return baseline ? `${baseline}, with ${tariffs.phrase}` : "";
  if (tariffs.all) return tariffs.phrase.replace(/^the /, "");
  return baseline ? `${baseline} and, for ${listOf(tariffs.labels)}, ${tariffs.phrase}` : "";
}

/** The calculator total's tag and citation, naming everything the total is measured against. */
export function onPackageBaseline(identity: EstimateIdentity, e: Pick<PackageEstimate, "scoredAgainst">): EstimateIdentity {
  const older = e.scoredAgainst;
  if (!older) return identity;
  if (older.current) return identity.baseline ? { ...identity, baseline: `${identity.baseline}, with ${older.phrase}` } : identity;
  return { ...identity, baseline: older.all || !identity.baseline ? `against ${older.phrase}` : `${identity.baseline}, and ${older.phrase}` };
}

/** The list-price sum's tag and citation, naming the calculator where some of the prices are its own. */
export function onListPrices(identity: EstimateIdentity, e: Pick<PackageEstimate, "basis" | "producer" | "other">): EstimateIdentity {
  const producer = e.basis === "list" ? e.producer : e.other?.producer;
  return producer ? { ...identity, producer } : identity;
}

/** What a reader should know about list prices that no document prints, or that are one end of a range. */
function listPriceTerms(list: BuildRow[]): string[] {
  const own = list.filter((r) => listPriceStatus(r) === "calculator").map((r) => shortLabel(r.label));
  const unpublished = list.filter((r) => listPriceStatus(r) === "unpublished").map((r) => `${shortLabel(r.label)} (${r.source})`);
  const terms: string[] = [];
  if (own.length === 1) terms.push(`${own[0]} has no published score on file, so its list price is the calculator's own score.`);
  if (own.length > 1) terms.push(`${listOf(own)} have no published scores on file, so their list prices are the calculator's own scores.`);
  if (unpublished.length) terms.push(`Not every list price is a published estimate: ${unpublished.join(", ")}.`);
  for (const r of list) {
    if (r.cbo_range) terms.push(`${shortLabel(r.label)} has a published range, ${publishedText(r.score, r.cbo_range)}, and its list price is the smaller end.`);
  }
  return terms;
}

export function packageEstimate(inp: EstimateInputs): PackageEstimate {
  const { rows, law, calculator } = inp;
  const counted = law.ids;
  const ids = new Set(counted);
  const list = rows.filter((r) => ids.has(r.build_id));
  const scoredRows = list.filter((r) => typeof calculator[r.build_id] === "number");
  const canCalc = scoredRows.length > 0;
  // Where every list price is the calculator's own score, their sum would only repeat the calculator's total.
  const ownPricesOnly = canCalc && list.every((r) => listPriceStatus(r) === "calculator");
  const wanted = inp.basis ?? defaultBasis(counted, calculator);
  const basis: Basis = ownPricesOnly ? "calculator" : canCalc ? wanted : "list";
  const calc = canCalc && inp.joint ? calculatorTotal(rows, counted, calculator, inp.joint, inp.tiers ?? {}, 1) : null;
  // Without the joint file, the calculator total is the plain sum of its scored rows.
  const calcValue = calc ? calc.value : scoredRows.reduce((s, r) => s + calculator[r.build_id], 0);
  const listValue = list.reduce((s, r) => s + r.score, 0);
  const lawSubtotal = law.unscored.length > 0;
  const tariffs = tariffStartingPoint(scoredRows);
  const calcWindow = inp.budgetWindow;
  const listWindow = "each source's own years";

  let components: Component[];
  let excluded: PackageEstimate["excluded"] = [];
  if (basis === "calculator") {
    components = scoredRows.map((r) => ({
      id: r.build_id,
      label: shortLabel(r.label),
      amount: calculator[r.build_id],
      producer: "This calculator",
      sourceStatus: "calculator",
    }));
    excluded = list
      .filter((r) => typeof calculator[r.build_id] !== "number")
      .map((r) => ({
        id: r.build_id,
        label: shortLabel(r.label),
        reason: "The calculator does not score this policy.",
        listPrice: r.score,
      }));
  } else {
    components = list.map((r) => ({
      id: r.build_id,
      label: shortLabel(r.label),
      amount: r.score,
      producer: r.source,
      sourceStatus: listPriceStatus(r),
      range: r.cbo_range ?? null,
    }));
  }
  const value = basis === "calculator" ? calcValue : listValue;
  const other =
    basis === "calculator"
      ? list.length && !ownPricesOnly
        ? { basis: "list" as Basis, value: listValue, producer: listProducer(list), window: listWindow, subtotal: lawSubtotal }
        : null
      : canCalc
        ? {
            basis: "calculator" as Basis,
            value: calcValue,
            producer: "This calculator",
            window: calcWindow,
            subtotal: scoredRows.length < list.length || lawSubtotal,
          }
        : null;
  const oppositeSign = other !== null && value * other.value < 0;
  const scoredListValue = scoredRows.reduce((s, r) => s + r.score, 0);
  let driver: PackageEstimate["driver"] = null;
  for (const r of scoredRows) {
    const difference = calculator[r.build_id] - r.score;
    if (!driver || Math.abs(difference) > Math.abs(driver.difference)) {
      driver = { id: r.build_id, label: shortLabel(r.label), calculator: calculator[r.build_id], list: r.score, difference };
    }
  }
  return {
    basis,
    value,
    unit: "billions of dollars",
    producer: basis === "calculator" ? "This calculator" : listProducer(list),
    window: basis === "calculator" ? calcWindow : listWindow,
    baseline: basis === "calculator" ? calculatorBaseline(inp.baseline, tariffs) : "each source's own baseline",
    scoredAgainst: tariffs,
    legalStatus: "current law",
    selected: inp.selected,
    counted,
    covered: components.map((c) => c.id),
    excluded,
    lawNotes: inp.lawNotes,
    components,
    interactions: basis === "calculator" && calc ? calc.overlaps : [],
    snapshot: inp.snapshot,
    subtotal: excluded.length > 0 || lawSubtotal,
    coverage: { scored: components.length, of: counted.length + law.unscored.length },
    calculatorCoverage: { scored: scoredRows.length, of: counted.length + law.unscored.length },
    other,
    oppositeSign,
    oppositeByCoverage: oppositeSign && scoredRows.length < list.length && calcValue * scoredListValue >= 0,
    driver: other && driver ? driver : null,
    sourceTerms: listPriceTerms(list),
  };
}

/** "Adds $389.4B to the deficit" for a figure in the deficit convention. */
export function directionSentence(billions: number): string {
  if (billions > 0) return `Adds ${money(billions).replace("+", "")} to the deficit`;
  if (billions < 0) return `Reduces the deficit by ${money(billions).replace("-", "")}`;
  return "Leaves the deficit unchanged";
}

/** "add $389.4B to the deficit" as a verb phrase for a plural subject. */
export function directionPhrase(billions: number): string {
  if (billions > 0) return `add ${money(billions).replace("+", "")} to the deficit`;
  if (billions < 0) return `reduce the deficit by ${money(billions).replace("-", "")}`;
  return "leave the deficit unchanged";
}

/** Whose figures the total adds up, and for which years: "Calculator · conventional · FY2026-2035". */
export function basisWords(e: PackageEstimate): string {
  if (e.basis === "list") return `${e.producer} · each for its own years`;
  return `Calculator · conventional${e.window ? ` · ${e.window}` : ""}`;
}

/**
 * What there is to total. "figures": at least one policy counts. "nothing": no policy counts, and at least
 * one is already law, so the package adds $0. "none": no policy has an answer on current law, so there is no total.
 */
export function totalKind(e: Pick<PackageEstimate, "counted" | "coverage" | "selected">): "figures" | "nothing" | "none" {
  if (e.counted.length) return "figures";
  return e.selected.length > 0 && e.coverage.of === e.selected.length ? "none" : "nothing";
}

/** How much of the package the total covers: "2 of 3 scored". */
export function coverageWords(e: PackageEstimate): string {
  return `${e.coverage.scored} of ${e.coverage.of} ${e.basis === "calculator" ? "scored" : "priced"}`;
}

/** The name a total carries wherever it travels (summary, chart, CSV, citation). */
export function basisName(e: Pick<PackageEstimate, "basis" | "producer" | "window" | "subtotal">): string {
  const sub = e.subtotal ? " (subtotal)" : "";
  if (e.basis === "calculator") return `Calculator total${e.window ? `, ${e.window}` : ""}${sub}`;
  return `${LIST_SUM_NAME[e.producer] ?? "Sum of list prices"}${sub}`;
}

/**
 * Sentences that travel with the selected total: what it covers, what it leaves
 * out, and, when the other basis points the other way, both directions in words
 * with the policy that drives the difference. Differences are in dollars only,
 * so a zero total never produces a percentage.
 */
export function estimateNotes(e: PackageEstimate): string[] {
  const notes: string[] = [];
  if (e.basis === "calculator") {
    const joint = e.interactions.length;
    const terms = e.scoredAgainst && !e.scoredAgainst.current ? "" : " and baseline";
    if (e.components.length === 1) notes.push("My own conventional score of one policy.");
    else if (joint) {
      notes.push(
        `My own conventional scores for the same years${terms}, added up and adjusted for the ${joint > 1 ? "overlaps" : "overlap"} I measured. Otherwise each policy counts as if it stood alone.`,
      );
    } else notes.push(`My own conventional scores for the same years${terms}, added up as if each policy stood alone.`);
  } else {
    notes.push(e.components.length === 1 ? "The list price of one policy, for its own source's years." : LIST_SUM_NOTE);
  }
  if (e.excluded.length) {
    notes.push(
      `${e.coverage.scored} of ${e.coverage.of} scored. The calculator does not score ${listOf(e.excluded.map((x) => `${x.label} (list price ${money(x.listPrice)})`))}, so this is a subtotal, not a score of the whole package.`,
    );
  }
  notes.push(...e.lawNotes);
  notes.push(...e.sourceTerms);
  if (e.other && e.oppositeSign) {
    const otherName = e.other.basis === "calculator" ? "The calculator's own scores" : e.other.producer === PUBLISHED_LIST ? "The published figures" : "The list prices";
    const { scored, of } = e.calculatorCoverage;
    if (e.oppositeByCoverage && e.other.basis === "calculator") {
      const those = scored === 1 ? `That one alone would ${directionPhrase(e.other.value)}.` : `Together those ${scored} ${directionPhrase(e.other.value)}.`;
      return [...notes, `${otherName} point the other way, but they cover only ${scored} of these ${of} policies. ${those}`];
    }
    if (e.oppositeByCoverage) {
      const left = of - scored;
      const whole = `Together they ${directionPhrase(e.other.value)}, each for its own source's years.`;
      return [
        ...notes,
        `${otherName} point the other way, because they include the ${left === 1 ? "policy" : `${left} policies`} the calculator does not score. ${whole} None of these sources scored the package as a whole.`,
      ];
    }
    const lead = `${otherName} point the other way: together they ${directionPhrase(e.other.value)}${e.other.basis === "list" ? ", each for its own source's years" : ""}.`;
    const why = e.driver
      ? ` The largest difference is ${e.driver.label}: ${money(e.driver.calculator)} in the calculator and ${money(e.driver.list)} at list price, ${money(Math.abs(e.driver.difference)).replace("+", "")} apart.`
      : "";
    notes.push(`${lead}${why} None of these sources scored the package as a whole.`);
  }
  return notes;
}

/**
 * The notes a phone reader must see without opening the sheet (outside review,
 * task 06): which basis the total uses, how much of the package it covers, and
 * any historical-law warning. The rest may fold into the sheet.
 */
export function criticalNotes(e: PackageEstimate): Set<string> {
  const notes = estimateNotes(e);
  const keep = new Set<string>();
  if (notes[0]) keep.add(notes[0]);
  if (e.excluded.length && notes[1]) keep.add(notes[1]);
  for (const n of e.lawNotes) keep.add(n);
  return keep;
}
