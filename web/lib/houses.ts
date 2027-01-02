// Pure display and layout helpers for the published-estimates ledger
// (site_data/estimates.json). Nothing here rescales or converts a published figure.
import { yearsText } from "./comparisonYears";
import { money, possessive, spokenSource } from "./format";
import { againstTariffs, startsFrom } from "./lawStatus";
import { publishedText } from "./publishedRange";
import type { PublishedScore } from "./scoreparts";
import type { DivergenceReasonCode, LawStatus, PublishedEstimate } from "./types";

export const REASONS: Record<DivergenceReasonCode, { label: string; definition: string }> = {
  window: {
    label: "Budget window",
    definition:
      "The two scores cover different years, so growth in the tax base or a different first year shifts the total.",
  },
  baseline_vintage: {
    label: "Baseline vintage",
    definition: "The scores use different economic or revenue baselines, even under the same law.",
  },
  law_vintage: {
    label: "Law in the baseline",
    definition:
      "The law in the baseline changed between the estimates, most often with the July 2025 tax law (P.L. 119-21).",
  },
  scope_bundling: {
    label: "Policy scope",
    definition: "One estimate includes an extra provision, or prices a narrower design.",
  },
  behavioral_parameter: {
    label: "Behavioral response",
    definition:
      "The organizations assume different behavioral responses, such as how far taxable income or realizations move.",
  },
  dynamic_channel: {
    label: "Macro channel",
    definition: "Dynamic scores differ in how investment, labor supply, demand or interest rates respond.",
  },
  unit_convention: {
    label: "Accounting basis",
    definition: "Calendar years against fiscal years, or a different unit of account.",
  },
};

export const BASIS_LABELS: Record<PublishedEstimate["scoring_basis"], string> = {
  static: "Static",
  conventional: "Conventional",
  dynamic: "Dynamic",
  dynamic_with_interest: "Dynamic, with debt service",
};

export const LAW_LABELS: Record<PublishedEstimate["law_vintage"], string> = {
  pre_pl119_21: "Before the July 2025 tax law",
  current_law_pl119_21: "After the July 2025 tax law",
  extended_tcja_pre_2025: "Assumes the 2017 tax law is extended",
  earlier_law: "Before the 2017 tax law",
};

export type CalculatorLawVintage = "current_law_pl119_21" | "pre_pl119_21";

export type ResolvedReason = {
  code: DivergenceReasonCode;
  label: string;
  summary: string;
  derived: boolean;
};

export type StripRow = {
  record: PublishedEstimate;
  left: number;
  rangeLeft?: number;
  rangeWidth?: number;
};

/**
 * Law baseline the calculator uses for a preset, from its curated legal status. Null
 * for a tariff, whose score is a change from other tariffs, so the July 2025 tax law
 * is not what sets it apart from a published estimate.
 */
export function calculatorLawVintage(
  status: Pick<LawStatus, "pre_2025_law" | "scored_against" | "starts_from"> | null | undefined,
): CalculatorLawVintage | null {
  if (againstTariffs(status) || startsFrom(status)) return null;
  if (status?.pre_2025_law) return "pre_pl119_21";
  return status?.scored_against ? null : "current_law_pl119_21";
}

/** Parse "FY2026-2035", "2026-2035", and the en-dash form into start and end years. */
export function windowYears(label: string): { start: number; end: number } | null {
  const match = label.trim().match(/^(?:FY)?\s*(\d{4})\s*[-\u2013]\s*(?:FY)?(\d{4})$/i);
  if (!match) return null;
  const start = Number(match[1]);
  const end = Number(match[2]);
  if (!Number.isInteger(start) || !Number.isInteger(end) || start > end) return null;
  return { start, end };
}

function derivedLawSummary(
  recordLaw: PublishedEstimate["law_vintage"],
  calcLaw: CalculatorLawVintage,
): string | null {
  if (recordLaw === calcLaw) return null;
  if (recordLaw === "pre_pl119_21" && calcLaw === "current_law_pl119_21") {
    return "Scored before the July 2025 tax law (P.L. 119-21), which this calculator's baseline includes.";
  }
  if (recordLaw === "current_law_pl119_21" && calcLaw === "pre_pl119_21") {
    return "Scored after the July 2025 tax law (P.L. 119-21). This calculator's figure for this proposal is measured against the law before it.";
  }
  if (recordLaw === "extended_tcja_pre_2025") {
    return "Scored against a baseline that assumes the 2017 tax law is extended.";
  }
  return "Scored against the law before the 2017 tax act.";
}

/** Curated reasons on the record, followed by derived window and law reasons when absent. */
export function reasonsFor(
  record: Pick<PublishedEstimate, "window" | "law_vintage" | "divergence_reasons">,
  calc: { window: string; lawVintage: CalculatorLawVintage | null },
): ResolvedReason[] {
  const out: ResolvedReason[] = record.divergence_reasons.map((reason) => ({
    code: reason.code,
    label: REASONS[reason.code].label,
    summary: reason.summary,
    derived: false,
  }));
  const seen = new Set<DivergenceReasonCode>(out.map((r) => r.code));

  if (!seen.has("window")) {
    const calcYears = windowYears(calc.window);
    if (
      calcYears !== null &&
      (record.window.start_year !== calcYears.start || record.window.end_year !== calcYears.end)
    ) {
      out.push({
        code: "window",
        label: REASONS.window.label,
        summary: `Covers ${yearsText(record.window.label)}. This calculator covers ${calc.window}.`,
        derived: true,
      });
    }
  }

  if (calc.lawVintage !== null && !seen.has("law_vintage")) {
    const summary = derivedLawSummary(record.law_vintage, calc.lawVintage);
    if (summary !== null) {
      out.push({
        code: "law_vintage",
        label: REASONS.law_vintage.label,
        summary,
        derived: true,
      });
    }
  }

  return out;
}

function compareAscii(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function sortFigure(record: Pick<PublishedEstimate, "deficit_effect_billions" | "deficit_range_billions">): number {
  return record.deficit_effect_billions ?? record.deficit_range_billions?.low ?? 0;
}

/**
 * One organization's most recent document for the strip: prefer conventional or
 * static scores, pick the greatest published_date (nulls last), and keep every
 * record from that document (e.g. both JCT Pillar Two scenarios).
 */
export function plottedRecords(records: readonly PublishedEstimate[]): PublishedEstimate[] {
  const byEstimator = new Map<string, PublishedEstimate[]>();
  for (const rec of records) {
    const list = byEstimator.get(rec.estimator);
    if (list) list.push(rec);
    else byEstimator.set(rec.estimator, [rec]);
  }

  const plotted: PublishedEstimate[] = [];
  for (const group of byEstimator.values()) {
    const preferred = group.filter(
      (rec) => rec.scoring_basis === "conventional" || rec.scoring_basis === "static",
    );
    const pool = preferred.length > 0 ? preferred : group;
    let maxDate: string | null = null;
    for (const rec of pool) {
      if (rec.published_date !== null && (maxDate === null || rec.published_date > maxDate)) {
        maxDate = rec.published_date;
      }
    }
    const latest = pool
      .filter((rec) => rec.published_date === maxDate)
      .sort((a, b) => compareAscii(a.estimate_id, b.estimate_id));
    if (latest.length === 0) continue;
    const docTitle = latest[0].document_title;
    for (const rec of latest) {
      if (rec.document_title === docTitle) plotted.push(rec);
    }
  }

  plotted.sort((a, b) => sortFigure(a) - sortFigure(b) || compareAscii(a.estimate_id, b.estimate_id));
  return plotted;
}

/** Shared horizontal axis for the plotted records and this calculator, inset 6% to 94%. */
export function stripLayout(
  plotted: readonly PublishedEstimate[],
  modelBillions: number,
): { rows: StripRow[]; modelLeft: number; zeroLeft: number | null } {
  const values: number[] = [modelBillions];
  for (const rec of plotted) {
    if (rec.deficit_effect_billions !== null) {
      values.push(rec.deficit_effect_billions);
    } else if (rec.deficit_range_billions !== null) {
      values.push(rec.deficit_range_billions.low, rec.deficit_range_billions.high);
    }
  }
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = high - low || 1;
  const place = (value: number) => 6 + ((value - low) / span) * 88;
  const zeroLeft = low < 0 && high > 0 ? place(0) : null;
  const modelLeft = place(modelBillions);

  const rows: StripRow[] = plotted.map((record) => {
    if (record.deficit_range_billions !== null) {
      const rangeLeft = place(record.deficit_range_billions.low);
      const rangeRight = place(record.deficit_range_billions.high);
      return {
        record,
        left: rangeLeft,
        rangeLeft,
        rangeWidth: rangeRight - rangeLeft,
      };
    }
    return {
      record,
      left: place(record.deficit_effect_billions ?? 0),
    };
  });

  return { rows, modelLeft, zeroLeft };
}

/** Every record for the table, sorted by organization, date descending (nulls last), then id. */
export function tableRows(
  records: readonly PublishedEstimate[],
): { record: PublishedEstimate; plotted: boolean }[] {
  const plottedIds = new Set(plottedRecords(records).map((rec) => rec.estimate_id));
  const ordered = [...records].sort((a, b) => {
    const org = a.estimator_label.localeCompare(b.estimator_label, "en");
    if (org !== 0) return org;
    if (a.published_date !== b.published_date) {
      if (a.published_date === null) return 1;
      if (b.published_date === null) return -1;
      return b.published_date < a.published_date ? -1 : 1;
    }
    return compareAscii(a.estimate_id, b.estimate_id);
  });
  return ordered.map((record) => ({ record, plotted: plottedIds.has(record.estimate_id) }));
}

export function recordLabel(
  record: Pick<PublishedEstimate, "estimator_label" | "variant_label">,
): string {
  const variant = record.variant_label?.trim();
  return variant ? `${record.estimator_label}, ${variant}` : record.estimator_label;
}

export function recordTag(
  record: Pick<PublishedEstimate, "estimate_id" | "is_scorecard_target">,
  opts: { tierKey: string; calibratedIds: readonly string[] },
): string {
  if (record.is_scorecard_target) {
    return opts.tierKey === "fitted" ? "compared here, not a test" : "this calculator's benchmark";
  }
  // Particular published scores were used, so the tag goes on those
  // records only, never on every figure from the same organization.
  if (opts.calibratedIds.includes(record.estimate_id)) {
    return "used to set the calculator";
  }
  return "";
}

export function figureText(
  record: Pick<PublishedEstimate, "deficit_effect_billions" | "deficit_range_billions">,
): string {
  if (record.deficit_effect_billions !== null) {
    return money(record.deficit_effect_billions);
  }
  if (record.deficit_range_billions !== null) {
    return `${money(record.deficit_range_billions.low)} to ${money(record.deficit_range_billions.high)}`;
  }
  return "";
}

export function basisText(
  record: Pick<PublishedEstimate, "scoring_basis" | "includes_debt_service">,
): string {
  const base = BASIS_LABELS[record.scoring_basis];
  if (record.includes_debt_service === true && record.scoring_basis !== "dynamic_with_interest") {
    return `${base}, with debt service`;
  }
  return base;
}

export function estimatesSummary(records: readonly Pick<PublishedEstimate, "estimator">[]): string {
  const n = records.length;
  const k = new Set(records.map((rec) => rec.estimator)).size;
  return `${n} published figure${n === 1 ? "" : "s"} from ${k} organization${k === 1 ? "" : "s"}, shown as published. Nothing is rescaled to this calculator's years.`;
}

/**
 * A new figure waits for my check before it joins the table (docs/PROVENANCE_POLICY.md),
 * so a page can be compared with an estimate that its own table does not list.
 * One sentence that says so, or "" when the table has the figure.
 */
export function missingComparisonNote(
  records: readonly Pick<PublishedEstimate, "is_scorecard_target">[],
  comparison: (Pick<PublishedScore, "source" | "billions" | "window"> & Partial<Pick<PublishedScore, "range">>) | null | undefined,
): string {
  if (!comparison || records.some((rec) => rec.is_scorecard_target)) return "";
  const span = comparison.window ? ` for ${comparison.window}` : "";
  const theirs = `${possessive(spokenSource(comparison.source))}${comparison.range ? " range of" : ""}`;
  return `This page is compared with ${theirs} ${publishedText(comparison.billions, comparison.range)}${span}. That ${comparison.range ? "range" : "figure"} is not in this table yet, because a figure joins it only after a second check against its source.`;
}

export function statusNote(records: readonly Pick<PublishedEstimate, "provenance">[]): string {
  const total = records.length;
  if (total === 0) return "";
  const carried = records.filter((rec) => rec.provenance.verification_status === "carried_over").length;
  if (carried === 0) return "";
  if (carried === total) {
    return "These figures come from this site's earlier records, which they still match. I have not yet re-read them against the source tables.";
  }
  return `I have not yet re-read ${carried} of these ${total} figures from earlier site records against the source tables. The rest carry the date I read them.`;
}
