// The first layer of /audit: plain cards, the "how to read a gap" counts, the
// short history and the experts' spread. Pure helpers over the export, so
// node:test can check every sentence against the data it reads. No figure is
// typed here: every number comes from evidence, sealed, miss notes or the
// published estimates ledger, and no two groups are ever averaged together.
import { farOffNote, gapPct, publishedOnlyNote } from "./audit";
import { sameYears, termsOfRun, yearsText } from "./comparisonYears";
import { listOf, money, possessive, spokenSource, uncapitalized } from "./format";
import { plottedRecords } from "./houses";
import { publishedText } from "./publishedRange";
import type { PublishedScore } from "./scoreparts";
import { longDate } from "./share";
import { FIGURE_TIERS, TUNING_STRESS_TEST } from "./tiers";
import type {
  Credibility,
  Evidence,
  MissExplanations,
  PresetEstimates,
  PublishedEstimate,
  SealedBattery,
} from "./types";

/** Plain gap-kind labels; a test pins them to the export's gap_kind_labels. */
export const GAP_KIND_LABELS: Record<string, string> = {
  calculator_limit: "Calculator limit",
  scoring_rules: "Different scoring rules",
  economics: "Different economics",
  data: "Different data",
  withdrawn: "Comparison withdrawn",
};

/** "Calculator limit and different scoring rules" for a row's summary line. */
export function gapKindsLabel(kinds: readonly string[] | undefined): string {
  const labels = (kinds ?? []).map((k) => GAP_KIND_LABELS[k] ?? k);
  return listOf(labels.map((label, i) => (i ? uncapitalized(label) : label)));
}

export type PlainCard = {
  id: "option" | "real-policy" | "blind";
  name: string;
  /** The headline figure for the card, or null for blind tests (shown row by row). */
  headline: string | null;
  lines: string[];
  href: string;
};

/** "Tax Foundation Option 4: Raise the Top ..." -> "Raise the top ..." for a card line. */
export function blindTestLabel(name: string): string {
  const stripped = name.replace(/^[^:]*Option\s+\d+:\s*/i, "").trim();
  const text = stripped || name;
  return text.replace(/\bPercent\b/g, "%").replace(/\s+%/g, "%");
}

/** The three first-screen cards: option checks, real-policy checks, blind tests. Never pooled. */
export function plainCards(ev: Evidence, sealed: SealedBattery | null): PlainCard[] {
  const oos = ev.out_of_sample;
  const rec = ev.calibrated.reconstruction;
  const recPublished = publishedOnlyNote(rec, ev.calibrated.reconstruction_published_targets);
  const recFarOff = farOffNote(ev);
  const designs = oos.distinct_designs;
  const cards: PlainCard[] = [
    {
      id: "option",
      name: FIGURE_TIERS.out_of_sample.name,
      headline: gapPct(oos.mean_abs_error),
      lines: [
        `This covers ${oos.n} published options${designs ? ` (${designs} distinct reforms)` : ""}, and I never tuned a number to their answers.`,
        oos.tax_cuts === 0 ? "None of them is a tax cut." : `${oos.tax_cuts} of them are tax cuts.`,
        "I studied these misses to improve the model, so this is a practice set, not a blind test.",
      ],
      href: FIGURE_TIERS.out_of_sample.href,
    },
    {
      id: "real-policy",
      name: FIGURE_TIERS.reconstruction.name,
      headline: gapPct(rec.mean_abs_error),
      lines: [
        `This covers ${rec.n} real proposals, tariffs and enacted laws, and I never tuned a number to their answers.`,
        `${realPolicyTaxCutSentence(ev)}The set is more varied than the options, so its gaps are wider.`,
        ...(recFarOff ? [recFarOff] : []),
        ...(recPublished ? [recPublished] : []),
      ],
      href: FIGURE_TIERS.reconstruction.href,
    },
  ];
  if (sealed && sealed.rows.length) {
    const scored = sealed.rows.filter((r) => typeof r.abs_percent_error === "number");
    cards.push({
      id: "blind",
      name: FIGURE_TIERS.sealed.name,
      headline: null,
      lines: [
        ...scored.map((r) => `${blindTestLabel(r.name)}: ${gapPct(r.abs_percent_error as number)}`),
        sealed.summary.mean_abs_error !== null
          ? `The average of the ${scored.length} is ${gapPct(sealed.summary.mean_abs_error)}. That is too few cases for an error rate, so read each one.`
          : "Not yet scored.",
      ],
      href: FIGURE_TIERS.sealed.href,
    },
    );
  }
  return cards;
}

/** "Including N tax cuts. " when the slice report counts them; empty otherwise. */
function realPolicyTaxCutSentence(ev: Evidence): string {
  const cell = ev.slices?.tiers.reconstruction.by_direction.find((c) => c.key === "adds_to_deficit");
  if (!cell || !cell.n) return "";
  return `It includes ${cell.n} rows that add to the deficit, most of them tax cuts. `;
}

/** How many tuned rows repeat a published estimate, when the export counts them. */
function carriedSentence(ev: Evidence): string {
  const n = ev.calibrated.carried_from_published;
  if (!n) return "";
  return ` ${n === 1 ? "One of them repeats" : `${n} of them repeat`} published amounts, with no calculation of mine.`;
}

/**
 * What the stress test finds, over the rows that still have a tuned number to take away.
 * An export that does not count them gets the average over every row in the test.
 */
function stressTestSentence(ev: Evidence): string {
  const loo = ev.leave_one_out;
  const [rows, gap] =
    loo.held_out_n !== undefined && loo.held_out_mean_abs_error !== undefined
      ? [`${loo.held_out_n} of these rows`, loo.held_out_mean_abs_error]
      : [`${loo.n} rows`, loo.mean_abs_error];
  return `The ${TUNING_STRESS_TEST.name.toLowerCase()} works a tuned number out from data instead. It covers ${rows}, which then miss their targets by ${gapPct(gap)} on average.`;
}

/** The one line under "Tuned to match" on the first screen. */
export function tunedLine(ev: Evidence): string {
  return `${FIGURE_TIERS.fitted.name} (${ev.calibrated.fitted.n} rows) is not a test: I set each number from an existing figure for the policy.${carriedSentence(ev)} ${stressTestSentence(ev)}`;
}

/** The note under the blind-test card about who published those scores. */
export function blindPublisherNote(sealed: SealedBattery | null): string | null {
  if (!sealed || !sealed.rows.length) return null;
  const sources = [...new Set(sealed.rows.map((r) => r.source.split("(")[0].trim()))];
  const windows = [...new Set(sealed.rows.map((r) => r.window).filter(Boolean))];
  if (sources.length !== 1) return null;
  const who = sources[0];
  const terms = windows.length === 1 ? `its own model and baseline, for ${yearsText(windows[0])}` : "its own model, baseline and years";
  return `All ${sealed.rows.length} blind tests come from ${who}, an independent group with ${terms}. CBO and JCT are Congress's official scorekeepers. A gap here can come from my calculator or from a difference between the two models, and each row's note says which.`;
}

/** The kinds a reader is shown, in order; a withdrawn comparison is counted apart. */
export const EXPLAINED_GAP_KINDS = ["calculator_limit", "scoring_rules", "economics", "data"] as const;

export type GapKindCounts = {
  /** Rows with an explained gap, excluding withdrawn comparisons. */
  explained: number;
  calculator_limit: number;
  scoring_rules: number;
  economics: number;
  data: number;
  /** Rows carrying more than one of the four kinds. */
  mixed: number;
  withdrawn: number;
};

/** Count rows (never cause codes) by plain gap kind. */
export function gapKindCounts(misses: MissExplanations | null): GapKindCounts {
  const out: GapKindCounts = { explained: 0, calculator_limit: 0, scoring_rules: 0, economics: 0, data: 0, mixed: 0, withdrawn: 0 };
  if (!misses) return out;
  for (const row of Object.values(misses.rows)) {
    const kinds = new Set(row.gap_kinds ?? row.causes.map((c) => c.gap_kind));
    const four = EXPLAINED_GAP_KINDS.filter((k) => kinds.has(k));
    if (!four.length) {
      if (kinds.has("withdrawn")) out.withdrawn += 1;
      continue;
    }
    out.explained += 1;
    for (const k of four) out[k] += 1;
    if (four.length > 1) out.mixed += 1;
  }
  return out;
}

/** The aggregate line in the "How to read a gap" box. */
export function gapKindSentence(counts: GapKindCounts): string {
  if (!counts.explained) return "";
  return `Of the ${counts.explained} gaps with a note, ${counts.calculator_limit} involve a calculator limit, ${counts.scoring_rules} a difference in scoring rules, ${counts.economics} a disputed economic response and ${counts.data} different data (${counts.mixed} involve more than one).`;
}

/** The short history of how the checks shaped the tool, read from the export. */
export function historyItems(ev: Evidence, sealed: SealedBattery | null): { lead: string; body: string }[] {
  const fit = ev.calibrated.fitted;
  const oos = ev.out_of_sample;
  const rec = ev.calibrated.reconstruction;
  const items = [
    {
      lead: "Tuning first.",
      body: `I built the early modules to reproduce existing figures, most of them from CBO and JCT, so how close those rows come says nothing about accuracy. ${fit.n} rows are marked that way today.`,
    },
    {
      lead: "A practice set.",
      body: `I then wrote down ${oos.n} standard options before scoring them and never tuned a number to their answers. When they missed, I studied why and fixed the model, and I wrote down the change I expected before each fix. So the ${gapPct(oos.mean_abs_error)} is what the model does on cases it has learned from.`,
    },
    {
      lead: "Real-policy checks.",
      body: `I also score ${rec.n} real proposals and laws without tuning. They are more varied and miss by more, ${gapPct(rec.mean_abs_error)} on average.`,
    },
  ];
  if (sealed && sealed.rows.length) {
    items.push({
      lead: "Blind tests.",
      body: `On ${longDate(sealed.summary.lock_date)} I locked ${sealed.rows.length} published scores and promised never to use them to fix the model. Their gaps stay visible on purpose.`,
    });
  }
  return items;
}

/** Why the option-check average and the blind-test average can both be true. */
export function bothTrueSentence(ev: Evidence, sealed: SealedBattery | null): string | null {
  const mean = sealed?.summary.mean_abs_error;
  if (!sealed || mean === null || mean === undefined) return null;
  const cut = sealed.summary.tax_cuts_entered > 0 ? ", and one of them is a tax cut" : "";
  return `The ${gapPct(ev.out_of_sample.mean_abs_error)} and the ${gapPct(mean)} answer different questions. The first is how close the model comes on official options it has already learned from. The second is the average of ${sealed.rows.length} new cases from another publisher, with its own model and years${cut}.`;
}

export type SpreadRecord = {
  who: string;
  figure: number;
  window: string;
  offWindow: boolean;
  /** What the figure covers that the calculator's does not, as a predicate: "Counts $605B of interest ...". */
  scope: string | null;
};

export type ExpertSpread = {
  presetId: string;
  low: SpreadRecord;
  high: SpreadRecord;
  records: SpreadRecord[];
  /** The calculator's figure in its benchmark row, when exported. */
  calculator: number | null;
  /** The years and terms that figure was scored on, when recorded. */
  rowWindow: string | null;
  /** True when the calculator's figure sits inside the outside scores' own range. */
  inside: boolean | null;
  /** The figure the preset's own page is compared with, when the ledger does not list it yet. */
  leftOut: PublishedScore | null;
  tierBadge: string | null;
};

/**
 * Outside scores for one preset, from the published estimates ledger: the
 * latest conventional or static figure per scorer, with any figure on a
 * different window than the calculator's own benchmark row flagged so window
 * drift is not read as economic disagreement. `comparison` is the figure the
 * preset's page is compared with, so the sentence can say when the range leaves
 * it out. Null with fewer than two figures.
 */
export function expertSpread(
  presetId: string,
  estimates: PresetEstimates | null,
  cred: Credibility | null | undefined,
  comparison: PublishedScore | null = null,
): ExpertSpread | null {
  if (!estimates) return null;
  const rowWindow = termsOfRun(cred) || null;
  const records: SpreadRecord[] = plottedRecords(estimates.estimates)
    .filter((rec: PublishedEstimate) => typeof rec.deficit_effect_billions === "number")
    .map((rec) => ({
      who: rec.estimator_label,
      figure: rec.deficit_effect_billions as number,
      window: yearsText(rec.window.label),
      offWindow: rowWindow !== null && !sameYears(rec.window.label, rowWindow),
      scope: rec.divergence_reasons?.find((r) => r.code === "scope_bundling")?.summary ?? null,
    }));
  // One scorer's own scenarios are not a disagreement between scorers.
  if (new Set(records.map((r) => r.who)).size < 2) return null;
  const sorted = [...records].sort((a, b) => a.figure - b.figure);
  const low = sorted[0];
  const high = sorted[sorted.length - 1];
  const calculator = typeof cred?.own_row_model_billions === "number" ? cred.own_row_model_billions : null;
  const inside = calculator === null ? null : calculator >= low.figure && calculator <= high.figure;
  const leftOut = estimates.estimates.some((rec) => rec.is_scorecard_target) ? null : comparison;
  const tier = cred?.own_row_tier;
  const tierBadge =
    tier && tier in FIGURE_TIERS ? FIGURE_TIERS[tier as keyof typeof FIGURE_TIERS].badge : null;
  return { presetId, low, high, records: sorted, calculator, rowWindow, inside, leftOut, tierBadge };
}

/** "Outside scores range from -$1,800.0B (CRFB) to -$1,400.0B (Yale). ..." */
export function spreadSentence(spread: ExpertSpread): string {
  const { low, high } = spread;
  // Two ends on the same span share one note. Otherwise an end names its years only when they are not my run's.
  const together = low.offWindow && high.offWindow && sameYears(low.window, high.window);
  const end = (r: SpreadRecord) =>
    `${money(r.figure)} (${r.who}${r.offWindow && !together ? `, for ${r.window}` : ""})`;
  const range = `Outside scores range from ${end(low)} to ${end(high)}${together ? `, both for ${low.window}` : ""}.`;
  const scope = [low, high]
    .filter((r) => r.scope)
    .map((r) => ` ${possessive(spokenSource(r.who))} figure ${r.scope![0].toLowerCase()}${r.scope!.slice(1)}`)
    .join("");
  const base = `${range}${scope}`;
  const off = spread.records.filter((r) => r.offWindow && r !== low && r !== high).length;
  const offNote = off ? ` ${off} more ${off === 1 ? "score covers" : "scores cover"} different years.` : "";
  const missing = spread.leftOut;
  const leftOut = missing
    ? ` The range leaves out ${possessive(spokenSource(missing.source))} ${publishedText(missing.billions, missing.range)}${missing.window ? ` for ${missing.window}` : ""}, the figure this proposal is compared with, because a figure joins the range only after a second check against its source.`
    : "";
  if (spread.calculator === null || spread.inside === null) return `${base}${offNote}${leftOut}`;
  const where = spread.inside ? "inside" : "outside";
  return `${base}${offNote} My estimate ${spread.rowWindow ? `for ${spread.rowWindow}` : "in its check"} is ${money(spread.calculator)}, ${where} that range.${leftOut}`;
}
