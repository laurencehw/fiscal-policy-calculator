// Where a disagreement between two estimates comes from (outside review,
// 12 Dec 2026, task 04). A reader should leave a proposal page knowing why two
// careful estimates of apparently the same reform differ, and which part of the
// difference is a question of modeling, of values (assumptions and judgment),
// or of data.
//
// This builds on the owner-approved miss explanations rather than a parallel
// scheme: each of their cause codes maps to one of the three sources, and
// the existing gap-kind tags (Calculator limit, Different scoring rules,
// Different economics, Different data) are kept as the finer label. Baseline
// law (a choice of question) and baseline vintage (data) are separate codes
// since 12 Dec 2026, at the owner's request.
import { money } from "./format";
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
  /** The share apart on matched terms, from the two matched figures only. */
  matchedPct: number | null;
  /** The share apart a reader would compute from the page figure and the published one. */
  visiblePct: number | null;
  /** "Comparison" when the terms are matched, "Related estimate" when the scope still differs. */
  kind: "Comparison" | "Related estimate";
};

function pctApart(a: number, b: number): number | null {
  if (b === 0) return null;
  return (Math.abs(a - b) / Math.abs(b)) * 100;
}

/** Gaps above this carry a written note once the owner approves one (COVERAGE_GAP_THRESHOLD_PCT). */
const NOTE_THRESHOLD_PCT = 15;

/**
 * The steps from this page's figure to a published one: first the calculator on
 * the published estimate's own terms (a different question, so values), then the
 * published figure (what is left, sorted by the approved causes, or by default
 * modeling and data together when the gap is too small to have an approved note).
 * Null when there is no published row or no matched run to compare.
 */
export function explainDisagreement(args: {
  pageValue: number;
  pageWindow: string;
  pageBaseline: string;
  /** What the page's score is a change from when that is not current law (lawStatus.scoredAgainst). */
  scoredAgainst?: string | null;
  cred: Credibility | null | undefined;
  producer: string;
  miss: MissExplanationRow | null | undefined;
}): Disagreement | null {
  const { cred } = args;
  if (!cred || cred.own_row_tier === "fitted") return null;
  const published = cred.own_row_official_billions;
  const matched = cred.own_row_model_billions;
  if (typeof published !== "number" || typeof matched !== "number") return null;
  const ownWindow = cred.own_row_window?.trim() ?? "";
  const steps: Step[] = [
    {
      label: `This page: ${args.pageWindow}, ${args.pageBaseline}`,
      value: args.pageValue,
      change: null,
      sources: [],
      why: `The calculator's conventional score against ${args.scoredAgainst || "current law"}.`,
    },
  ];
  // A matched run that lands on the page's own figure adds a row of nothing; leave it out.
  if (Math.abs(matched - args.pageValue) >= 0.05) {
    const change = matched - args.pageValue;
    steps.push({
      label: `Calculator on the published estimate's terms${ownWindow ? `: ${ownWindow}` : ""}`,
      value: matched,
      change,
      sources: ["values"],
      why: "Same model, set to the published estimate's terms: its years, the law it starts from and, where the calculator can, the same people and provisions. Choosing those terms is a judgment, not an error.",
    });
  }
  const residual = published - matched;
  const causes = (args.miss?.causes ?? []).filter((c) => c.code in CAUSE_SOURCE);
  const order: Source[] = ["modeling", "values", "data"];
  const found = new Set(causes.map((c) => CAUSE_SOURCE[c.code]));
  // With no approved note the residual is how each model is built and what it reads.
  const residualSources: Source[] = causes.length ? order.filter((x) => found.has(x)) : ["modeling", "data"];
  const matchedPct = pctApart(matched, published);
  const unexplained =
    matchedPct !== null && matchedPct <= NOTE_THRESHOLD_PCT
      ? "Gaps this small have no separate note; they come from how each model is built and the data each reads."
      : "No approved note explains this gap yet; the benchmark row lists the known limits.";
  const why = causes.length
    ? causes.map((c) => c.summary).join(" ")
    : `What is left once the question matches: ${matchedPct === null ? "a dollar gap" : `${matchedPct.toFixed(1)}%`}. ${unexplained}`;
  steps.push({ label: `Published: ${args.producer}`, value: published, change: residual, sources: residualSources, why });
  const scope = causes.some((c) => c.code === "scope_mismatch");
  return {
    steps,
    matchedPct,
    visiblePct: pctApart(args.pageValue, published),
    kind: scope ? "Related estimate" : "Comparison",
  };
}

/** "+$415.3B" for a step's change, or "starting point". */
export function changeText(step: Step): string {
  return step.change === null ? "starting point" : money(step.change);
}
