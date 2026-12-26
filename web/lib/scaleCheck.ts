// Pure calculations and copy helpers for the inline scale check (PR 4).
// Every number comes from site_data/budget-anatomy.json and the headline score on the page.

import {
  formatBudgetDollars,
  NODE_LABELS,
  NODE_SCALE_PHRASES,
  TARGET_NODE_IDS,
  type BudgetAnatomyFile,
  type BudgetAnatomyYear,
  type PresetTarget,
  type TargetNodeId,
} from "./anatomy";
import { pct } from "./format";
import type { TailorKind } from "./tailor";
import { WINDOW_YEARS } from "./waterfall";

/** Number of fiscal years in the headline score window. */
export const SCALE_CHECK_YEARS = WINDOW_YEARS;

/**
 * Minimum primary deficit ($ billions) used as a percentage denominator.
 * A primary surplus (<= 0) or a tiny primary deficit (< $10B) is omitted
 * rather than producing misleading or unbounded percentages.
 */
export const MIN_PRIMARY_DEFICIT_BILLIONS = 10;

/** Minimum positive benchmark size ($ billions) for net interest and line items. */
export const MIN_BENCHMARK_BILLIONS = 1;

/** Average annual magnitudes below $50M round to $0.0B and are treated as neutral. */
const NEUTRAL_AVERAGE_EPSILON = 0.05;

/**
 * Small serializable plain object passed from server pages to client components
 * so the full budget-anatomy.json file is never bundled into client code.
 */
export type ScaleCheckReference = {
  year: number;
  /** Net interest outlays in the reference fiscal year ($ billions). */
  netInterest: number;
  /** Primary deficit in the reference fiscal year: deficit minus net interest ($ billions). */
  primaryDeficit: number;
  /** Flow values ($ billions) for the TargetNodeId line items needed on this page. */
  lineItems: Partial<Record<TargetNodeId, number>>;
};

export type ScaleCheckComparisonKind = "net_interest" | "primary_deficit" | "line_item";

export type ScaleCheckComparison = {
  kind: ScaleCheckComparisonKind;
  /** Short label for bar ticks (from NODE_LABELS or "Primary deficit"). */
  label: string;
  /** Lower-case phrase for the teaching sentence. */
  phrase: string;
  /** Reference-year flow value ($ billions, strictly positive). */
  benchmarkBillions: number;
  /** |averageYear| / benchmarkBillions * 100. */
  percent: number;
  /** The same percentage as the sentence prints it: "10.0%", or "less than 0.1%". */
  percentText: string;
};

export type ScaleCheckBarTick = {
  kind: ScaleCheckComparisonKind;
  label: string;
  benchmarkBillions: number;
  /** Position along the 0..100 horizontal bar axis (%). */
  positionPct: number;
};

export type ScaleCheckBarModel = {
  /** Upper bound of the bar axis in $ billions (largest comparison, or |averageYear| if larger). */
  scaleMaxBillions: number;
  /** Filled bar width for |averageYear| along the 0..100 axis (%). */
  proposalWidthPct: number;
  /** True when |averageYear| exceeds every included comparison benchmark. */
  exceedsAllBenchmarks: boolean;
  /** Included comparison benchmarks sorted ascending left-to-right along the axis. */
  ticks: ScaleCheckBarTick[];
};

export type ScaleCheckTone = "adds" | "reduces" | "neutral";

export type ScaleCheckModel = {
  year: number;
  tenYearBillions: number;
  /** Signed average per year = tenYearBillions / 10 ($ billions, deficit convention). */
  averageYearBillions: number;
  /** Unsigned average per year ($ billions). */
  absAverageYearBillions: number;
  /** Formatted unsigned average-year amount (e.g. "$96.9B"). */
  averageYearText: string;
  /** Deficit convention direction: positive adds to deficits, negative reduces deficits. */
  tone: ScaleCheckTone;
  /** Ordered comparisons: net interest, primary deficit (if valid), target line item (if single and valid). */
  comparisons: ScaleCheckComparison[];
  /** Reader-visible one-line scale sentence. */
  sentence: string;
  /** Accessible description for the scale bar visual. */
  ariaLabel: string;
  /** Geometry for the thin horizontal bar, or null when no comparison is available. */
  bar: ScaleCheckBarModel | null;
};

/**
 * Explicit map from every Tailor policy type (TailorKind in web/lib/tailor.ts)
 * to the single Sankey line item it changes, or "several" when it spans lines.
 */
export const TAILOR_NODE_MAP: Record<TailorKind, PresetTarget> = {
  income: "rev_individual_income",
  capital_gains: "rev_individual_income",
  corporate: "rev_corporate_income",
};

/** Distinct TargetNodeIds referenced by TAILOR_NODE_MAP, for minimal client props. */
export const TAILOR_TARGET_NODE_IDS: readonly TargetNodeId[] = Array.from(
  new Set(
    Object.values(TAILOR_NODE_MAP).filter((target): target is TargetNodeId => target !== "several"),
  ),
);

/** Read the flow value ($ billions) for a TargetNodeId from one budget-anatomy year row. */
export function targetNodeValue(row: BudgetAnatomyYear, id: TargetNodeId): number {
  switch (id) {
    case "rev_individual_income":
      return row.revenue.individual_income;
    case "rev_payroll":
      return row.revenue.payroll;
    case "rev_corporate_income":
      return row.revenue.corporate_income;
    case "rev_customs":
      return row.revenue.customs;
    case "rev_other":
      return row.revenue.other;
    case "offsetting_receipts":
      return row.offsetting_receipts;
    case "mand_social_security":
      return row.mandatory.social_security;
    case "mand_medicare":
      return row.mandatory.medicare;
    case "mand_medicaid":
      return row.mandatory.medicaid;
    case "mand_income_security":
      return row.mandatory.income_security;
    case "mand_veterans_and_federal_retirement":
      return row.mandatory.veterans_and_federal_retirement;
    case "mand_other":
      return row.mandatory.other;
    case "disc_defense":
      return row.discretionary.defense;
    case "disc_nondefense":
      return row.discretionary.nondefense;
    case "net_interest":
      return row.net_interest;
  }
}

/** Build a small plain reference object from one BudgetAnatomyYear row. */
export function scaleCheckReferenceFromRow(
  row: BudgetAnatomyYear,
  targets: readonly TargetNodeId[] = TARGET_NODE_IDS,
): ScaleCheckReference {
  const lineItems: Partial<Record<TargetNodeId, number>> = {};
  for (const id of targets) {
    lineItems[id] = targetNodeValue(row, id);
  }
  return {
    year: row.year,
    netInterest: row.net_interest,
    primaryDeficit: row.deficit - row.net_interest,
    lineItems,
  };
}

/**
 * Extract the reference-year row (file.first_projected_year) from budget-anatomy.json
 * into a small plain object suitable for passing across the server/client boundary.
 */
export function extractScaleCheckReference(
  file: BudgetAnatomyFile | null,
  targets: readonly TargetNodeId[] = TARGET_NODE_IDS,
): ScaleCheckReference | null {
  if (!file || file.years.length === 0) return null;
  const row = file.years.find((entry) => entry.year === file.first_projected_year);
  if (!row) return null;
  return scaleCheckReferenceFromRow(row, targets);
}

/** A share of a benchmark. One that is too small for a decimal reads "less than 0.1%". */
function shareText(percent: number): string {
  return percent > 0 && percent < 0.05 ? "less than 0.1%" : pct(percent, 1);
}

function formatComparisonList(clauses: string[]): string {
  if (clauses.length === 0) return "";
  if (clauses.length === 1) return clauses[0];
  if (clauses.length === 2) return `${clauses[0]} and ${clauses[1]}`;
  return `${clauses.slice(0, -1).join(", ")}, and ${clauses[clauses.length - 1]}`;
}

/**
 * Build the inline scale check for a ten-year headline deficit score ($ billions).
 * Sign follows the site's deficit convention: positive adds to deficits, negative reduces deficits.
 * `quiet` names the years the proposal leaves alone (quietYears in yearPath.ts), so that an
 * average over all ten does not read as the amount of a year in which it applies.
 */
export function buildScaleCheck(
  tenYearBillions: number,
  reference: ScaleCheckReference,
  target: PresetTarget | null = null,
  quiet = "",
): ScaleCheckModel | null {
  if (!Number.isFinite(tenYearBillions)) return null;

  const averageYearBillions = tenYearBillions / SCALE_CHECK_YEARS;
  const absAverageYearBillions = Math.abs(averageYearBillions);
  const averageYearText = formatBudgetDollars(absAverageYearBillions, { trillions: true });

  const tone: ScaleCheckTone =
    absAverageYearBillions < NEUTRAL_AVERAGE_EPSILON
      ? "neutral"
      : averageYearBillions > 0
        ? "adds"
        : "reduces";

  const comparisons: ScaleCheckComparison[] = [];

  if (Number.isFinite(reference.netInterest) && reference.netInterest >= MIN_BENCHMARK_BILLIONS) {
    const percent = (absAverageYearBillions / reference.netInterest) * 100;
    comparisons.push({
      kind: "net_interest",
      label: NODE_LABELS.net_interest,
      phrase: NODE_SCALE_PHRASES.net_interest,
      benchmarkBillions: reference.netInterest,
      percent,
      percentText: shareText(percent),
    });
  }

  if (
    Number.isFinite(reference.primaryDeficit) &&
    reference.primaryDeficit >= MIN_PRIMARY_DEFICIT_BILLIONS
  ) {
    const percent = (absAverageYearBillions / reference.primaryDeficit) * 100;
    comparisons.push({
      kind: "primary_deficit",
      label: "Primary deficit",
      phrase: "the primary deficit",
      benchmarkBillions: reference.primaryDeficit,
      percent,
      percentText: shareText(percent),
    });
  }

  if (target && target !== "several" && target !== "net_interest") {
    const lineItemValue = reference.lineItems[target];
    if (
      typeof lineItemValue === "number" &&
      Number.isFinite(lineItemValue) &&
      lineItemValue >= MIN_BENCHMARK_BILLIONS
    ) {
      const percent = (absAverageYearBillions / lineItemValue) * 100;
      comparisons.push({
        kind: "line_item",
        label: NODE_LABELS[target],
        phrase: NODE_SCALE_PHRASES[target],
        benchmarkBillions: lineItemValue,
        percent,
        percentText: shareText(percent),
      });
    }
  }

  const size =
    tone === "adds"
      ? `About ${averageYearText} a year in added deficits`
      : tone === "reduces"
        ? `About ${averageYearText} a year in deficit reduction`
        : `About ${averageYearText} a year in net deficit change`;
  const prefix = quiet ? `${size}, averaged over all ten years although ${quiet}` : size;

  const clauses = comparisons.map((item, index) =>
    index === 0
      ? `${item.percentText} of ${item.phrase} in FY${reference.year}`
      : `${item.percentText} of ${item.phrase}`,
  );

  const sentence =
    clauses.length > 0 ? `${prefix}: ${formatComparisonList(clauses)}.` : `${prefix}.`;

  let bar: ScaleCheckBarModel | null = null;
  if (comparisons.length > 0) {
    const maxBenchmark = Math.max(...comparisons.map((item) => item.benchmarkBillions));
    const scaleMaxBillions = Math.max(maxBenchmark, absAverageYearBillions);
    const exceedsAllBenchmarks = absAverageYearBillions > maxBenchmark;
    const proposalWidthPct =
      absAverageYearBillions > 0 && scaleMaxBillions > 0
        ? (absAverageYearBillions / scaleMaxBillions) * 100
        : 0;
    const ticks: ScaleCheckBarTick[] = [...comparisons]
      .sort((a, b) => a.benchmarkBillions - b.benchmarkBillions)
      .map((item) => ({
        kind: item.kind,
        label: item.label,
        benchmarkBillions: item.benchmarkBillions,
        positionPct: scaleMaxBillions > 0 ? (item.benchmarkBillions / scaleMaxBillions) * 100 : 0,
      }));
    bar = {
      scaleMaxBillions,
      proposalWidthPct,
      exceedsAllBenchmarks,
      ticks,
    };
  }

  return {
    year: reference.year,
    tenYearBillions,
    averageYearBillions,
    absAverageYearBillions,
    averageYearText,
    tone,
    comparisons,
    sentence,
    ariaLabel: `Scale check: ${sentence}`,
    bar,
  };
}
