// Where a disagreement between two estimates comes from (outside review,
// 12 Dec 2026, task 04). A reader should leave a proposal page knowing why two
// estimates of apparently the same reform differ, and which part of the
// difference is a question of modeling, of values (assumptions and judgment),
// or of data.
//
// This builds on the owner-approved miss explanations rather than a parallel
// scheme: each of their cause codes maps to one of the three sources, and
// the existing gap-kind tags (Calculator limit, Different scoring rules,
// Different economics, Different data) are kept as the finer label. Baseline
// law (a choice of question) and baseline vintage (data) are separate codes
// since 12 Dec 2026, at the owner's request.
import { comparisonYears, otherProjection, scopeDiffers, termsOfRun, yearsSentence, type ComparisonYears } from "./comparisonYears";
import { capitalized, money, possessive, spokenSource } from "./format";
import type { Credibility, MissExplanationRow } from "./types";

export type Source = "modeling" | "values" | "data";

export const SOURCES: Record<Source, { label: string; definition: string }> = {
  modeling: {
    label: "Modeling",
    definition:
      "How the estimate is built: what a model simplifies, leaves out or times differently. A better model could close these gaps.",
  },
  values: {
    label: "Values and judgment",
    definition:
      "Choices a careful economist could make either way: which law is the starting point, which years and which scope count, and how strongly people respond. Neither side is wrong.",
  },
  data: {
    label: "Data",
    definition: "Which numbers go in: an older or newer baseline projection, a different year of tax returns, a different survey.",
  },
};

/** Each miss-explanation cause code, sorted into one of the three sources. */
export const CAUSE_SOURCE: Record<string, Source> = {
  base_definition_gap: "modeling",
  interaction_omitted: "modeling",
  timing_or_phase_in: "modeling",
  behavioral_response: "values",
  scope_mismatch: "values",
  window_shift: "values",
  baseline_law: "values",
  baseline_vintage: "data",
};

export type Step = {
  /** Short name of the figure this step arrives at. */
  label: string;
  /** The figure, billions, deficit convention. */
  value: number;
  /** Change from the previous step, unrounded; null for the starting figure. */
  change: number | null;
  /** Where this step's difference comes from, one or more sources; empty for the starting figure. */
  sources: Source[];
  /** One plain sentence on what changed. */
  why: string;
};

export type Disagreement = {
  steps: Step[];
  /** The share apart in the check: the calculator's run on the published estimate's terms against the published figure. */
  matchedPct: number | null;
  /** The years the published figure covers and the years of that run, which are not always the same. */
  years: ComparisonYears;
  /** The CBO projection the matched run starts from when it is not the page's own, else "". */
  projection: string;
  /** The share apart a reader would compute from the page figure and the published one. */
  visiblePct: number | null;
  /** "Comparison" when both cover the same policy, "Related estimate" when the scope still differs. */
  kind: "Comparison" | "Related estimate";
};

function pctApart(a: number, b: number): number | null {
  if (b === 0) return null;
  return (Math.abs(a - b) / Math.abs(b)) * 100;
}

/** Gaps above this carry a written note once the owner approves one (COVERAGE_GAP_THRESHOLD_PCT). */
const NOTE_THRESHOLD_PCT = 15;

/**
 * A check's run within this share of the page's figure is the same figure: the
 * percentages printed for the two differ by rounding only.
 */
const SAME_FIGURE_PCT = 0.1;

/**
 * The steps from this page's figure to a published one: first the calculator on
 * the published estimate's terms (a different question, so values), then the
 * published figure (what is left, sorted by the approved causes, or by default
 * modeling and data together when the gap is too small to have an approved note).
 * Where the check ran on other years than the published figure covers, the steps
 * say so, and what is left includes a judgment about years as well. Where the
 * published figure is for a slightly different policy, the last step says how.
 * Null when there is no published row or no matched run to compare, and when the
 * source prints a range, since no steps can lead to a figure it does not give.
 */
export function explainDisagreement(args: {
  pageValue: number;
  pageWindow: string;
  pageBaseline: string;
  /** What the page's score is a change from when that is not current law (lawStatus.scoredAgainst). */
  scoredAgainst?: string | null;
  /** The CBO projection behind the page's score, "February 2026"; left out with `scoredAgainst`. */
  pageProjection?: string | null;
  cred: Credibility | null | undefined;
  producer: string;
  miss: MissExplanationRow | null | undefined;
}): Disagreement | null {
  const { cred } = args;
  if (!cred || cred.own_row_tier === "fitted" || cred.own_row_range_billions) return null;
  const published = cred.own_row_official_billions;
  const matched = cred.own_row_model_billions;
  if (typeof published !== "number" || typeof matched !== "number") return null;
  const years = comparisonYears(cred);
  const terms = termsOfRun(cred);
  const projection = args.scoredAgainst ? "" : otherProjection(cred, args.pageProjection);
  const steps: Step[] = [
    {
      label: `This page: ${args.pageWindow}, ${args.pageBaseline}`,
      value: args.pageValue,
      change: null,
      sources: [],
      why: `The calculator's conventional score against ${args.scoredAgainst || "current law"}.`,
    },
  ];
  const change = matched - args.pageValue;
  // A matched run that lands on the page's own figure adds a row of nothing; leave it out.
  if (Math.abs(change) >= Math.max(0.05, (Math.abs(args.pageValue) * SAME_FIGURE_PCT) / 100)) {
    // Only where both sets of years are on record and agree can the run claim the published ones.
    const except = terms && !years.same ? " except its years" : "";
    const set = years.same
      ? "its years, the law it starts from and, where the calculator can, the same people and provisions."
      : `the law it starts from and, where the calculator can, the same people and provisions. ${yearsSentence(years)}`.trim();
    steps.push({
      label: `Calculator on the published estimate's terms${except}${terms ? `: ${terms}` : ""}`,
      value: matched,
      change,
      sources: ["values"],
      why: `The same model, set to the published estimate's terms: ${set} ${
        projection ? `That run starts from CBO's ${projection} projection, and this page from the ${args.pageProjection} one. ` : ""
      }Which terms to use is a judgment, and neither choice is an error.`,
    });
  }
  // From the row above, so the changes add up to the published figure.
  const residual = published - steps[steps.length - 1].value;
  const causes = (args.miss?.causes ?? []).filter((c) => c.code in CAUSE_SOURCE);
  const order: Source[] = ["modeling", "values", "data"];
  // With no approved note the residual is how each model is built and what it reads.
  const found = new Set<Source>(causes.length ? causes.map((c) => CAUSE_SOURCE[c.code]) : ["modeling", "data"]);
  // An approved note on the difference in policy says it in its own words; without one the record's do.
  // Where the difference is an interaction that only the published figure counts, the note on that says it.
  const declared = scopeDiffers(cred);
  const noted = causes.some((c) => c.code === "scope_mismatch" || (declared && c.code === "interaction_omitted"));
  const scope = noted ? "" : declared;
  // Which years to compare, and which policy, is a choice, so either difference belongs under values.
  if (years.same === false || declared) found.add("values");
  const residualSources = order.filter((x) => found.has(x));
  const matchedPct = pctApart(matched, published);
  const small = `${years.same === false ? "the different years, " : ""}how each model is built and the data each reads.`;
  const unexplained =
    matchedPct !== null && matchedPct <= NOTE_THRESHOLD_PCT
      ? scope
        ? `Apart from that, the gap comes from ${small}`
        : `Gaps this small have no separate note; they come from ${small}`
      : "I have not written up the reasons for this gap yet; its row on Audit lists the known limits.";
  const matches = years.same && !scope;
  const left = `${matches ? "What is left once the question matches" : "What is left"}: ${matchedPct === null ? "a dollar gap" : `${matchedPct.toFixed(1)}%`}.`;
  // Name the two sets of years once: the row above or an approved note may already have done it.
  const told =
    steps.length > 1 ||
    causes.some((c) => c.code === "window_shift" || [years.published, years.run].every((w) => c.summary.includes(w)));
  const apart = told ? "" : yearsSentence(years);
  const why = (causes.length ? [...causes.map((c) => c.summary), scope, apart] : [left, scope, apart, unexplained]).filter(Boolean).join(" ");
  steps.push({ label: `Published: ${args.producer}`, value: published, change: residual, sources: residualSources, why });
  return {
    steps,
    matchedPct,
    years,
    projection,
    visiblePct: pctApart(args.pageValue, published),
    kind: noted || scope ? "Related estimate" : "Comparison",
  };
}

/** "+$415.3B" for a step's change, or "starting point". */
export function changeText(step: Step): string {
  return step.change === null ? "starting point" : money(step.change);
}

/**
 * The sentence that opens "Why the estimates differ": the printed gap, the gap in
 * the check, and whether the policies or the years still differ there.
 */
export function disagreementLead(d: Disagreement, producer: string): string {
  const pct = (x: number) => `${x.toFixed(1)}%`;
  const who = spokenSource(producer);
  const theirs = `${possessive(who)} figure`;
  const { published, run, same } = d.years;
  if (d.matchedPct === null) return `The two figures are ${money(Math.abs(d.steps[d.steps.length - 1].change ?? 0)).replace("+", "")} apart.`;
  if (d.kind === "Related estimate") {
    const how = same
      ? "even on its own years the two cover different policies"
      : `the two cover different policies${same === false ? " as well as different years" : ""}`;
    return `${capitalized(theirs)} is a related estimate, not a check: ${how}, and the calculator is ${pct(d.matchedPct)} from it. The last row says what the published figure includes that this one does not.`;
  }
  if (d.steps.length === 3 && d.visiblePct !== null) {
    const asked =
      same === false ? `Asked the same question for ${run} rather than ${published}` : same ? "Asked the same question" : "In its check";
    return `As printed, this page's figure is ${pct(d.visiblePct)} from ${possessive(who)}, but the two answer different questions. ${asked}, the calculator is ${pct(d.matchedPct)} from it.`;
  }
  if (same) return `On matched terms the calculator is ${pct(d.matchedPct)} from ${theirs}.`;
  return [`The calculator is ${pct(d.matchedPct)} from ${theirs}.`, yearsSentence(d.years)].filter(Boolean).join(" ");
}
