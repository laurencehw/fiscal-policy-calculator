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
import { money } from "./format";

/** Proposals with a worked comparison: the scorecard row each is checked against, and how a sentence names it. */
export const WORKED: Record<string, { row: string; subject: string }> = {
  "salt-cap-repeal": { row: "repeal_salt_cap", subject: "repealing the cap on the state and local tax (SALT) deduction" },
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
  /** The source behind the largest dollar step, which the prediction asks about. */
  answer: Source;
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

/** The worked comparison for one proposal, or null when its page shows no disagreement to explain. */
export function workedComparison(args: {
  name: string;
  /** How a sentence names the reform: "repealing the cap on …". */
  subject: string;
  d: Disagreement;
  pageWindow: string;
  pageBaseline: string;
  producer: string;
  publishedTerms: string;
  matchedTerms: string;
}): Worked | null {
  const { d } = args;
  const { published: theirs, run, same } = d.years;
  const first = d.steps[0];
  const last = d.steps[d.steps.length - 1];
  if (!first || !last || d.steps.length < 2) return null;
  const middle = d.steps.length === 3 ? d.steps[1] : null;
  // The step that moves the most dollars, and the source it is sorted under.
  const moves = d.steps.slice(1);
  const biggest = moves.reduce((a, b) => (Math.abs(b.change ?? 0) > Math.abs(a.change ?? 0) ? b : a));
  const answer = biggest.sources[0] ?? "modeling";
  const gapDollars = last.value - first.value;
  const pageTerms = `${args.pageWindow}, ${args.pageBaseline}`;
  const question = `The calculator puts ${args.name} at ${money(first.value)} (${pageTerms}). ${args.producer} puts it at ${money(last.value)}, ${pct(d.visiblePct)} apart. Before you open the answer, which do you think explains most of that ${abs(gapDollars)}: ${SOURCES.modeling.label.toLowerCase()}, ${SOURCES.values.label.toLowerCase()}, or ${SOURCES.data.label.toLowerCase()}?`;
  // The check can run on other years than the published figure covers, and the brief says so.
  const asked = same === false ? `Asked ${args.producer}'s question for ${run} rather than ${theirs}` : `Asked ${args.producer}'s own question (${args.matchedTerms})`;
  const remains = same === false ? "with the years still different" : "on matched terms";
  const once = same === false ? "once the calculator takes on the published estimate's terms, all but its years" : "once both estimates answer the same question";
  const askedToo = same === false ? `asked that question for ${run}` : "asked that question";
  // The first step moves the years as well as the law only when that run left the page's own years.
  const starting = sameYears(run || args.matchedTerms, args.pageWindow) ? "starting law" : "starting law and years";
  const reveal = middle
    ? `${SOURCES[answer].label}. ${asked}, the same calculator gives ${money(middle.value)}: that step alone is ${abs(middle.change ?? 0)} of the ${abs(gapDollars)}. What is left is ${abs(last.change ?? 0)}, ${pct(d.matchedPct)} ${remains}. So ${pct(d.visiblePct)} becomes ${pct(d.matchedPct)} ${once}.`
    : `${SOURCES[answer].label}. ${biggest.why}`;
  const reporterSentence = middle
    ? `The Fiscal Policy Calculator estimates that ${args.subject} would ${first.value >= 0 ? "add" : "cut"} ${abs(first.value)} ${first.value >= 0 ? "to" : "from"} deficits over ${args.pageWindow} under current law. ${args.producer}'s ${money(last.value)} answers a different question (${args.publishedTerms}); ${askedToo}, the calculator gives ${money(middle.value)}, ${pct(d.matchedPct)} apart, so most of the gap is the choice of ${answer === "values" ? starting : SOURCES[answer].label.toLowerCase()}, not a modeling error.`
    : `The Fiscal Policy Calculator puts ${args.subject} at ${money(first.value)} over ${args.pageWindow}; ${args.producer} estimates ${money(last.value)}, ${pct(d.visiblePct)} apart.`;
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
    ...(w.matched !== null ? [`- Calculator on ${w.producer}'s terms${d.years.same === false ? " except its years" : ""} (${w.matchedTerms}): ${money(w.matched)}`] : []),
    `- ${w.producer} (${w.publishedTerms}): ${money(w.published)}`,
    `- Apart as shown: ${pct(w.visiblePct)}; apart on ${d.years.same === false ? "those terms" : "matched terms"}: ${pct(w.matchedPct)}`,
    "",
    "Where the gap comes from",
    ...d.steps.slice(1).map((s) => `- ${s.label}: ${money(s.change ?? 0)} (${s.sources.map((x) => SOURCES[x].label).join(" and ")}). ${s.why}`),
    "",
    "One sentence to quote",
    w.reporterSentence,
    "",
    "What changed for this proposal on the calculator",
    ...opts.history.map((h) => `- ${longDate(h.date)}: ${money(h.value)} (${opts.site}/explore/${opts.presetId}?v=${h.ref})`),
    "",
    "This is the calculator's own estimate, not an official score. Each figure keeps its own producer, years and baseline.",
  ];
  return `${lines.join("\n")}\n`;
}
