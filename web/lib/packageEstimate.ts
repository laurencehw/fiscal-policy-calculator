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
import type { EstimateIdentity } from "./identity";
import type { LawResolution } from "./lawStatus";
import { calculatorTotal, type Overlap, type PackageJoint } from "./packageJoint";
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
  /** "published", "unpublished" (this repository's own or a retired target), or "calculator". */
  sourceStatus: "published" | "unpublished" | "calculator";
};

export type PackageEstimate = {
  basis: Basis;
  /** Unrounded billions, deficit convention. Rounded only for display. */
  value: number;
  unit: "billions of dollars";
  /** "This calculator", "Published estimates" or "Mixed reference prices". */
  producer: string;
  /** The calculator's window, or "each source's own window". */
  window: string;
  baseline: string;
  /**
   * The rows in the calculator's total whose scores are changes from something older
   * than the CBO baseline (the tariffs), with what that is; null when there are none.
   */
  scoredAgainst: { phrase: string; labels: string[]; all: boolean } | null;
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
  /** Labels a list-price figure would carry that would be wrong if the basis changed. */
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

function listProducer(list: BuildRow[]): string {
  return list.some((r) => r.cbo_published === false) ? "Mixed reference prices" : "Published estimates";
}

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

/** The tariffs among the scored rows, and what their scores are changes from (LawStatus.scored_against). */
function olderStartingPoint(scored: BuildRow[]): PackageEstimate["scoredAgainst"] {
  const older = scored.filter((r) => r.status?.scored_against);
  if (!older.length) return null;
  return {
    phrase: older[0].status!.scored_against!,
    labels: older.map((r) => shortLabel(r.label)),
    all: older.length === scored.length,
  };
}

/** "CBO February 2026 baseline", with the tariffs' own starting point added or in its place. */
function calculatorBaseline(baseline: string, older: PackageEstimate["scoredAgainst"]): string {
  if (!older) return baseline;
  if (older.all) return older.phrase.replace(/^the /, "");
  return baseline ? `${baseline} and, for ${listOf(older.labels)}, ${older.phrase}` : "";
}

/** The calculator total's tag and citation, naming everything the total is measured against. */
export function onPackageBaseline(identity: EstimateIdentity, e: Pick<PackageEstimate, "scoredAgainst">): EstimateIdentity {
  const older = e.scoredAgainst;
  if (!older) return identity;
  return { ...identity, baseline: older.all || !identity.baseline ? `against ${older.phrase}` : `${identity.baseline}, and ${older.phrase}` };
}

export function packageEstimate(inp: EstimateInputs): PackageEstimate {
  const { rows, law, calculator } = inp;
  const counted = law.ids;
  const ids = new Set(counted);
  const list = rows.filter((r) => ids.has(r.build_id));
  const scoredRows = list.filter((r) => typeof calculator[r.build_id] === "number");
  const canCalc = scoredRows.length > 0;
  const basis: Basis = inp.basis === "calculator" && !canCalc ? "list" : (inp.basis ?? defaultBasis(counted, calculator));
  const calc = canCalc && inp.joint ? calculatorTotal(rows, counted, calculator, inp.joint, inp.tiers ?? {}, 1) : null;
  // Without the joint file, the calculator total is the plain sum of its scored rows.
  const calcValue = calc ? calc.value : scoredRows.reduce((s, r) => s + calculator[r.build_id], 0);
  const listValue = list.reduce((s, r) => s + r.score, 0);
  const lawSubtotal = law.unscored.length > 0;
  const older = olderStartingPoint(scoredRows);
  const calcWindow = inp.budgetWindow;
  const listWindow = "each source's own window";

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
      sourceStatus: r.cbo_published === false ? "unpublished" : "published",
    }));
  }
  const value = basis === "calculator" ? calcValue : listValue;
  const other =
    basis === "calculator"
      ? list.length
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
  const sourceTerms: string[] = [];
  if (list.some((r) => r.cbo_published === false)) {
    const names = list.filter((r) => r.cbo_published === false).map((r) => `${shortLabel(r.label)} (${r.source})`);
    sourceTerms.push(`Not every list price is a published estimate: ${names.join(", ")}.`);
  }
  return {
    basis,
    value,
    unit: "billions of dollars",
    producer: basis === "calculator" ? "This calculator" : listProducer(list),
    window: basis === "calculator" ? calcWindow : listWindow,
    baseline: basis === "calculator" ? calculatorBaseline(inp.baseline, older) : "each source's own baseline",
    scoredAgainst: older,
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
    sourceTerms,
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

/** The eyebrow over the headline, e.g. "Calculator · conventional · FY2026-2035 · 2 of 2 scored". */
export function basisEyebrow(e: PackageEstimate): string {
  const what = e.basis === "calculator" ? `Calculator · conventional${e.window ? ` · ${e.window}` : ""}` : `${e.producer} · each on its own window`;
  return `${what} · ${e.coverage.scored} of ${e.coverage.of} ${e.basis === "calculator" ? "scored" : "priced"}`;
}

/** The name a total carries wherever it travels (summary, chart, CSV, citation). */
export function basisName(e: Pick<PackageEstimate, "basis" | "producer" | "window" | "subtotal">): string {
  const sub = e.subtotal ? " (subtotal)" : "";
  if (e.basis === "calculator") return `Calculator total${e.window ? `, ${e.window}` : ""}${sub}`;
  return `${e.producer === "Mixed reference prices" ? "Sum of mixed reference prices" : "Sum of published list prices"}${sub}`;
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
    notes.push(
      `My own conventional scores on one window${e.scoredAgainst ? "" : " and one baseline"}${e.interactions.length ? `, with the measured ${e.interactions.length > 1 ? "overlaps" : "overlap"} applied` : ""}, added as standalone estimates otherwise.`,
    );
  } else {
    notes.push("Sum of standalone list prices, each on its source's own window. The sum does not adjust for interactions between the policies.");
  }
  if (e.excluded.length) {
    notes.push(
      `${e.coverage.scored} of ${e.coverage.of} scored. Leaves out ${e.excluded.map((x) => `${x.label} (${money(x.listPrice)} list price)`).join(", ")}, which the calculator does not score, so this is a subtotal, not a score of the whole package.`,
    );
  }
  notes.push(...e.lawNotes);
  notes.push(...e.sourceTerms);
  if (e.other && e.oppositeSign) {
    const otherName = e.other.basis === "calculator" ? "The calculator's own scores" : e.other.producer === "Mixed reference prices" ? "The list prices" : "The published figures";
    const { scored, of } = e.calculatorCoverage;
    if (e.oppositeByCoverage && e.other.basis === "calculator") {
      const those = scored === 1 ? `That one alone would ${directionPhrase(e.other.value)}.` : `Together those ${scored} ${directionPhrase(e.other.value)}.`;
      return [...notes, `${otherName} point the other way, but they cover only ${scored} of these ${of} policies. ${those}`];
    }
    if (e.oppositeByCoverage) {
      const left = of - scored;
      const whole = `Together they ${directionPhrase(e.other.value)}, each on its source's own window.`;
      return [
        ...notes,
        `${otherName} point the other way, because they include the ${left === 1 ? "policy" : `${left} policies`} the calculator does not score. ${whole} These sources did not score the package together.`,
      ];
    }
    const lead = `${otherName} point the other way: together they ${directionPhrase(e.other.value)}${e.other.basis === "list" ? ", each on its source's own window" : ""}.`;
    const why = e.driver
      ? ` The largest difference is ${e.driver.label}: ${money(e.driver.calculator)} in the calculator against ${money(e.driver.list)} list price, ${money(Math.abs(e.driver.difference)).replace("+", "")} apart.`
      : "";
    notes.push(`${lead}${why} These sources did not score the package together.`);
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
