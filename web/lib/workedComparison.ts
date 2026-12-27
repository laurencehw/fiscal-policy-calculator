// One worked comparison, published and testable (outside review, 12 Dec 2026,
// task 08). It walks a reader from the figure on a proposal page to a published
// estimate of what looks like the same reform, asks them to predict where the gap
// comes from before showing it, and gives a reporter one sentence and a file to
// take away. Every number comes from the same exported data as the proposal page
// (lib/disagreement.ts), so the brief cannot drift from the page it explains.
// No React or Node imports, so node:test can exercise it directly.
import { sameYears } from "./comparisonYears";
import { SOURCES, type Disagreement, type Source } from "./disagreement";
import { longDate } from "./share";
import { capitalized, listOf, money, possessive, spokenSource } from "./format";

export type WorkedSpec = {
  /** The scorecard row the page is checked against. */
  row: string;
  /** How a sentence names the reform: "repealing the cap on …". */
  subject: string;
  /** Why a gap is left once both answer the same question, from the page's own limitations, for a reporter to quote. */
  remainder: string;
  /** A second question for a class, and the paper its figures come from. */
  forClass: string;
  forClassSource: { label: string; href: string };
};

/** Proposals with a worked comparison. */
export const WORKED: Record<string, WorkedSpec> = {
  "salt-cap-repeal": {
    row: "salt_cap_repeal_current_law",
    subject: "repealing the cap on the state and local tax (SALT) deduction",
    remainder:
      "Most of that difference is unexplained. The published estimates of this cap are far apart: for what it raises over 2025 to 2034, compared with letting it expire, the Joint Committee on Taxation has $946B, Tax Foundation $817B and the calculator $957B.",
    forClass:
      "A second question to discuss: in 2024 Penn Wharton put the cost of this same repeal at $1,169B and at $197B. Why are the two so far apart? The first starts from a $10,000 cap made permanent and the second from a cap that expires after 2025, so almost all of the difference is the starting law.",
    forClassSource: {
      label: "Penn Wharton Budget Model, Tables 1 and 3",
      href: "https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect",
    },
  },
};

/** The worked comparison's address for a preset, or null when it has none. */
export function workedHref(presetId: string): string | null {
  return presetId in WORKED ? `/explore/${presetId}/worked` : null;
}

/** The worked comparison's address for a scorecard row, or null when it has none. */
export function workedHrefForRow(policyId: string): string | null {
  const id = Object.keys(WORKED).find((k) => WORKED[k].row === policyId);
  return id ? workedHref(id) : null;
}

export type HistoryPoint = { date: string; ref: string; value: number };

/**
 * The proposal's own figure across the snapshots, oldest first, keeping only the
 * snapshots where it moved (to the $0.1B a page prints). A snapshot without the
 * proposal is skipped.
 */
export function presetHistory(points: { date: string; ref: string; value: number | null }[]): HistoryPoint[] {
  const out: HistoryPoint[] = [];
  for (const p of points) {
    if (typeof p.value !== "number" || !Number.isFinite(p.value)) continue;
    const last = out[out.length - 1];
    if (last && Math.round(last.value * 10) === Math.round(p.value * 10)) continue;
    out.push({ date: p.date, ref: p.ref, value: p.value });
  }
  return out;
}

export type Worked = {
  name: string;
  pageValue: number;
  pageTerms: string;
  published: number;
  producer: string;
  /** The years and baseline the published figure covers. */
  publishedTerms: string;
  matched: number | null;
  /** The years and baseline the calculator was run on to answer the published question. */
  matchedTerms: string;
  visiblePct: number | null;
  matchedPct: number | null;
  /** The sources behind the largest dollar step, which the prediction asks about. */
  answer: Source[];
  /** Dollars the answer's step accounts for, and the whole gap. */
  answerDollars: number;
  gapDollars: number;
  question: string;
  reveal: string;
  reporterSentence: string;
};

function pct(value: number | null): string {
  return value === null ? "an undefined share" : `${value.toFixed(1)}%`;
}

function abs(billions: number): string {
  return money(Math.abs(billions)).replace("+", "");
}

/** "Modeling and data": the sources in one phrase, with a capital on the first. */
function named(sources: Source[]): string {
  return capitalized(listOf(sources.map((s) => SOURCES[s].label.toLowerCase())));
}

/** The worked comparison for one proposal, or null when its page shows no disagreement to explain. */
export function workedComparison(args: {
  name: string;
  spec: Pick<WorkedSpec, "subject" | "remainder">;
  d: Disagreement;
  pageWindow: string;
  pageBaseline: string;
  producer: string;
  publishedTerms: string;
  matchedTerms: string;
}): Worked | null {
  const { d, spec } = args;
  const { published: covered, run, same } = d.years;
  const first = d.steps[0];
  const last = d.steps[d.steps.length - 1];
  if (!first || !last || d.steps.length < 2) return null;
  const middle = d.steps.length === 3 ? d.steps[1] : null;
  // The step that moves the most dollars, and the sources it is sorted under.
  const moves = d.steps.slice(1);
  const biggest = moves.reduce((a, b) => (Math.abs(b.change ?? 0) > Math.abs(a.change ?? 0) ? b : a));
  const answer = biggest.sources;
  const gapDollars = last.value - first.value;
  const who = spokenSource(args.producer);
  const theirs = possessive(who);
  const pageTerms = `${args.pageWindow}, ${args.pageBaseline}`;
  const question = `The calculator puts ${args.name} at ${money(first.value)} (${pageTerms}). ${capitalized(who)} puts it at ${money(last.value)}, ${pct(d.visiblePct)} apart. Before you open the answer, which do you think explains most of that ${abs(gapDollars)}: ${SOURCES.modeling.label.toLowerCase()}, ${SOURCES.values.label.toLowerCase()}, ${SOURCES.data.label.toLowerCase()}, or more than one of them?`;
  // The check can run on other years than the published figure covers, and the brief says so.
  const basis = d.projection ? `, on CBO's ${d.projection} projection` : "";
  const asked =
    same === false
      ? `Asked ${theirs} question for ${run} rather than ${covered}${basis}`
      : `Asked ${theirs} own question (${args.matchedTerms}${basis})`;
  const remains = same === false ? "with the years still different" : "on matched terms";
  const once = same === false ? "once the calculator takes on the published estimate's terms, all but its years" : "once both estimates answer the same question";
  const askedToo = same === false ? `asked that question for ${run}` : "asked that question";
  // What that question changes: the law after the years in the published terms, the years, the projection.
  const changes = [
    ...(args.matchedTerms.includes(",") ? ["starting law"] : []),
    ...(sameYears(run || args.matchedTerms, args.pageWindow) ? [] : ["years"]),
    ...(d.projection ? ["CBO projection"] : []),
  ];
  const changed = changes.length ? listOf(changes) : "terms";
  const lead = `The Fiscal Policy Calculator estimates that ${spec.subject} would ${first.value >= 0 ? "add" : "cut"} ${abs(first.value)} ${first.value >= 0 ? "to" : "from"} deficits over ${args.pageWindow} under current law.`;
  let reveal = `${named(answer)}. ${biggest.why}`;
  let reporterSentence = `${lead} ${capitalized(who)} estimates ${money(last.value)}, ${pct(d.visiblePct)} apart. ${spec.remainder}`;
  if (middle) {
    const theirQuestion = `${lead} ${capitalized(theirs)} ${money(last.value)} answers a different question (${args.publishedTerms}); ${askedToo}, the calculator gives ${money(middle.value)}, ${pct(d.matchedPct)} apart`;
    if (biggest === middle) {
      reveal = `${named(answer)}. ${asked}, the same calculator gives ${money(middle.value)}: that step alone is ${abs(middle.change ?? 0)} of the ${abs(gapDollars)}. What is left is ${abs(last.change ?? 0)}, ${pct(d.matchedPct)} ${remains}. So ${pct(d.visiblePct)} becomes ${pct(d.matchedPct)} ${once}.`;
      reporterSentence = `${theirQuestion}, so most of the gap is the choice of ${changed}, not a modeling error.`;
    } else if (Math.sign(middle.change ?? 0) !== Math.sign(gapDollars)) {
      // On the published terms the calculator's figure is further away, so those terms explain nothing.
      reveal = `${named(answer)}. ${asked}, the same calculator gives ${money(middle.value)}, which is further from ${theirs} figure. So the choice of ${changed} explains none of the ${abs(gapDollars)}. ${capitalized(remains)} the two are ${abs(last.change ?? 0)} apart, and ${pct(d.visiblePct)} becomes ${pct(d.matchedPct)}. ${spec.remainder}`;
      reporterSentence = `${theirQuestion}. ${spec.remainder}`;
    } else {
      reveal = `${named(answer)}. ${asked}, the same calculator gives ${money(middle.value)}, so the choice of ${changed} explains ${abs(middle.change ?? 0)} of the ${abs(gapDollars)}. The other ${abs(last.change ?? 0)} is still there ${remains}, and ${pct(d.visiblePct)} becomes ${pct(d.matchedPct)}. ${spec.remainder}`;
      reporterSentence = `${theirQuestion}. ${spec.remainder}`;
    }
  }
  return {
    name: args.name,
    pageValue: first.value,
    pageTerms,
    published: last.value,
    producer: args.producer,
    publishedTerms: args.publishedTerms,
    matched: middle ? middle.value : null,
    matchedTerms: args.matchedTerms,
    visiblePct: d.visiblePct,
    matchedPct: d.matchedPct,
    answer,
    answerDollars: biggest.change ?? 0,
    gapDollars,
    question,
    reveal,
    reporterSentence,
  };
}

/** The reporter export: a plain-text brief with every figure, the steps, the history and the links. */
export function workedExport(w: Worked, d: Disagreement, opts: { link: string; snapshot: string; history: HistoryPoint[]; site: string; presetId: string }): string {
  const lines = [
    `Worked comparison: ${w.name}`,
    `Fiscal Policy Calculator, figures as of ${longDate(opts.snapshot)} (snapshot ${opts.snapshot})`,
    `Link: ${opts.link}`,
    "",
    "Figures (billions of dollars over ten years; a positive figure adds to the deficit)",
    `- Calculator, ${w.pageTerms}: ${money(w.pageValue)}`,
    ...(w.matched !== null ? [`- Calculator on ${possessive(spokenSource(w.producer))} terms${d.years.same === false ? " except its years" : ""} (${w.matchedTerms}${d.projection ? `, on CBO's ${d.projection} projection` : ""}): ${money(w.matched)}`] : []),
    `- ${w.producer}, ${w.publishedTerms}: ${money(w.published)}`,
    `- Apart as shown: ${pct(w.visiblePct)}; apart on ${d.years.same === false ? "those terms" : "matched terms"}: ${pct(w.matchedPct)}`,
    "",
    "Where the gap comes from",
    ...d.steps.slice(1).map((s) => `- ${s.label}: ${money(s.change ?? 0)} (${s.sources.map((x) => SOURCES[x].label).join(" and ")}). ${s.why}`),
    "",
    "To quote",
    w.reporterSentence,
    "",
    "What changed for this proposal on the calculator",
    ...opts.history.map((h) => `- ${longDate(h.date)}: ${money(h.value)} (${opts.site}/explore/${opts.presetId}?v=${h.ref})`),
    "",
    "This is the calculator's own estimate, not an official score. Each figure keeps its own producer, years and baseline.",
  ];
  return `${lines.join("\n")}\n`;
}
