// Pure data structures and calculations for the ten-year debt waterfall (PR 2).
// Components only render what this module computes; no numbers are typed in copy.

import {
  formatBudgetDollars,
  toPctGdp,
  type BudgetAnatomyFile,
  type BudgetUnit,
  type PresetOverlayInput,
} from "./anatomy";
import { money, pct } from "./format";

/** The site's ten-year budget scoring window. */
export const WINDOW_YEARS = 10;

export type ScoringWindow = {
  startStockYear: number;
  windowStartYear: number;
  windowEndYear: number;
  windowLabel: string;
};

/** Compute the ten-year scoring window anchored at file.first_projected_year. */
export function scoringWindow(file: Pick<BudgetAnatomyFile, "first_projected_year">): ScoringWindow {
  const windowStartYear = file.first_projected_year;
  const windowEndYear = windowStartYear + WINDOW_YEARS - 1;
  const startStockYear = windowStartYear - 1;
  return {
    startStockYear,
    windowStartYear,
    windowEndYear,
    windowLabel: `FY${windowStartYear}-FY${windowEndYear}`,
  };
}

export const PROPOSAL_STEP_LABEL =
  "This proposal (conventional score, without the change in interest costs)";

/** What the step for one proposal counts, as a sentence. */
const SCORE_BASIS = "This is the conventional score, without the change in interest costs.";

/** Step label for a multi-preset conventional sum on the debt waterfall (PR 6). */
export function packageProposalStepLabel(count: number): string {
  return `Sum of ${count} conventional scores (without interactions or the change in interest costs)`;
}

export type WaterfallStepId =
  | "start"
  | "primary_deficits"
  | "net_interest"
  | "other_financing"
  | "growth_dilution"
  | "proposal"
  | "end"
  | "end_with_proposal";

export type WaterfallStep = {
  id: WaterfallStepId;
  kind: "stock" | "flow";
  label: string;
  /** Pre-wrapped lines for desktop x-axis labels. */
  desktopLabelLines: string[];
  /** Pre-wrapped lines for phone vertical-waterfall labels. */
  mobileLabelLines: string[];
  /** Stock or cumulative window period label shown inline with the bar. */
  periodLabel: string;
  /** Starting level on the active unit scale (0 for grounded stock columns). */
  start: number;
  /** Ending level on the active unit scale. */
  end: number;
  /** Signed change for flows; ending level for stocks, in the active unit. */
  delta: number;
  /** Value in billions of dollars (null for GDP growth dilution, which exists only in % of GDP). */
  dollars: number | null;
  /** Value in % of GDP (level for stocks; percentage-point change for flows). */
  pctGdp: number;
  /** Visual tone: grounded stock vs debt-adding flow vs debt-reducing flow. */
  tone: "stock" | "adds" | "reduces";
  isOverlay?: boolean;
};

export type WaterfallSummaryRow = {
  id: WaterfallStepId;
  label: string;
  kind: "stock" | "flow";
  dollars: number | null;
  pctGdp: number;
};

export type WaterfallYearRow = {
  year: number;
  primaryDeficit: number;
  netInterest: number;
  otherFinancing: number;
  deficit: number;
  gdp: number;
  debtEnd: number;
  debtPctGdp: number;
  primaryDeficitPctGdp: number;
  netInterestPctGdp: number;
  otherFinancingPctGdp: number;
  /** Signed contribution of GDP growth to debt/GDP change (negative when GDP grows). */
  growthDilutionPctGdp: number;
};

export type WaterfallOutsidePreset = {
  id: string;
  name: string;
  firstYear: number | null;
  lastYear: number | null;
  note: string;
};

export type WaterfallOverlayResult =
  | { status: "none" }
  | {
      status: "outside_window";
      presetId: string;
      presetName: string;
      presetIds: string[];
      firstYear: number | null;
      lastYear: number | null;
      outsideWindowPresets: WaterfallOutsidePreset[];
      message: string;
    }
  | {
      status: "active";
      presetId: string;
      presetName: string;
      presetIds: string[];
      includedCount: number;
      coveredYears: number[];
      totalDollars: number;
      totalPctGdp: number;
      endWithProposalDollars: number;
      endWithProposalPctGdp: number;
      outsideWindowPresets: WaterfallOutsidePreset[];
      message: string;
    };

export type DebtWaterfallModel = {
  unit: BudgetUnit;
  startStockYear: number;
  windowStartYear: number;
  windowEndYear: number;
  windowLabel: string;
  startLabel: string;
  endLabel: string;
  startDebtDollars: number;
  startGdpDollars: number;
  startDebtPctGdp: number;
  endDebtDollars: number;
  endDebtPctGdp: number;
  /** Ordered bars in the waterfall: start stock, cumulative flow steps, optional proposal step, baseline end stock. */
  steps: WaterfallStep[];
  /** Second, outlined end column when an in-window preset overlay is active. */
  endWithProposalStep: WaterfallStep | null;
  /** Always computed in % of GDP for the teaching sentence under the chart. */
  sentenceValues: {
    netInterestPctGdp: number;
    growthDilutionPctGdp: number;
  };
  sentence: string;
  /** Complete step breakdown in both $ billions and % of GDP for "Show the numbers". */
  summaryRows: WaterfallSummaryRow[];
  /** Per-year table rows across the ten-year window. */
  years: WaterfallYearRow[];
  overlay: WaterfallOverlayResult;
};

export type WaterfallAxis = {
  max: number;
  ticks: number[];
};

function cleanZero(value: number): number {
  return Math.abs(value) < 1e-9 ? 0 : value;
}

/** Format a percentage-point step change, avoiding "-0.0 pp". */
export function formatPctPoints(points: number, opts: { signed?: boolean } = {}): string {
  const rounded = Math.round(points * 10) / 10;
  const clean = Object.is(rounded, -0) ? 0 : rounded;
  if (opts.signed === false) {
    return `${Math.abs(clean).toFixed(1)} pp`;
  }
  const sign = clean > 0 ? "+" : clean < 0 ? "-" : "";
  return `${sign}${Math.abs(clean).toFixed(1)} pp`;
}

/** Format a bar label on the chart in the active unit. */
export function formatWaterfallValue(
  value: number,
  unit: BudgetUnit,
  kind: "stock" | "flow",
): string {
  const clean = cleanZero(value);
  if (unit === "pct_gdp") {
    if (kind === "stock") return pct(clean, 1);
    return formatPctPoints(clean, { signed: true });
  }
  if (kind === "stock") {
    return formatBudgetDollars(clean, { trillions: true });
  }
  return money(clean, { trillions: true });
}

/** Format a summary table cell in $ billions. */
export function formatWaterfallTableDollars(
  value: number | null,
  kind: "stock" | "flow",
): string {
  if (value === null) return "Not applicable";
  const clean = cleanZero(value);
  if (kind === "stock") return formatBudgetDollars(clean);
  return money(clean);
}

/** Format a summary table cell in % of GDP (levels) or percentage points (flows). */
export function formatWaterfallTablePctGdp(
  value: number,
  kind: "stock" | "flow",
): string {
  const clean = cleanZero(value);
  if (kind === "stock") return pct(clean, 1);
  return formatPctPoints(clean, { signed: true });
}

/** Format an axis tick mark for either unit. */
export function formatWaterfallAxisTick(tick: number, unit: BudgetUnit): string {
  if (unit === "pct_gdp") {
    return `${tick}%`;
  }
  if (tick === 0) return "$0";
  if (Math.abs(tick) >= 1000) {
    const trillions = tick / 1000;
    const text = Number.isInteger(trillions) ? String(trillions) : trillions.toFixed(1);
    return `$${text}T`;
  }
  return `$${tick}B`;
}

/** Compute axis bounds hugging the peak, with clean ticks starting at 0. */
export function computeNiceAxis(maxValue: number, unit: BudgetUnit): WaterfallAxis {
  const safeMax = Math.max(maxValue, 1);
  const target = safeMax * 1.06;
  const candidates =
    unit === "pct_gdp"
      ? [10, 20, 25, 50, 100, 200, 500]
      : [1000, 2000, 5000, 10000, 20000, 25000, 50000, 100000, 200000];
  const maxIntervals = unit === "pct_gdp" ? 5 : 6;

  let step = candidates[candidates.length - 1];
  for (const candidate of candidates) {
    if (Math.ceil(target / candidate) <= maxIntervals) {
      step = candidate;
      break;
    }
  }

  // The ceiling hugs the peak (rounded to a fifth of a tick step) instead of
  // jumping to the next full tick, so the plot does not waste its top fifth.
  const round = step / 5;
  const max = Math.ceil(target / round) * round;
  const ticks: number[] = [];
  for (let tick = 0; tick <= max + 1e-6; tick += step) {
    ticks.push(Math.round(tick));
  }
  return { max, ticks };
}

function formatCoveredRange(years: number[]): string {
  if (years.length === 0) return "";
  if (years.length === 1) return `FY${years[0]}`;
  return `FY${years[0]}-FY${years[years.length - 1]}`;
}

/**
 * Build the ten-year debt waterfall from budget-anatomy.json for the scoring window
 * starting at file.first_projected_year.
 *
 * In % of GDP view, each year satisfies the exact identity:
 *   d_t - d_{t-1} = (primary_deficit_t + net_interest_t + other_financing_t) / Y_t
 *                   - d_{t-1} * (1 - Y_{t-1} / Y_t)
 * Summing across the window telescopes exactly to d(end) - d(start) whenever
 * D_t - D_{t-1} = deficit_t + other_means_of_financing_t holds each year.
 */
export function buildDebtWaterfall(
  file: BudgetAnatomyFile,
  unit: BudgetUnit,
  presetsInput: PresetOverlayInput | readonly PresetOverlayInput[] | null = null,
): DebtWaterfallModel {
  const { startStockYear, windowStartYear, windowEndYear, windowLabel } = scoringWindow(file);
  const startLabel = `End of FY${startStockYear}`;
  const endLabel = `End of FY${windowEndYear}`;

  const byYear = new Map(file.years.map((row) => [row.year, row]));
  const startRow = byYear.get(startStockYear);
  if (!startRow) {
    throw new Error(`Missing starting stock year FY${startStockYear} in budget anatomy data`);
  }

  const startDebtDollars = startRow.debt_held_by_public_end;
  const startGdpDollars = startRow.gdp;
  const startDebtPctGdp = toPctGdp(startDebtDollars, startGdpDollars);

  let cumPrimaryDollars = 0;
  let cumInterestDollars = 0;
  let cumOtherDollars = 0;

  let cumPrimaryPctGdp = 0;
  let cumInterestPctGdp = 0;
  let cumOtherPctGdp = 0;
  let cumGrowthDilutionPctGdp = 0;

  const years: WaterfallYearRow[] = [];
  let prevDebt = startDebtDollars;
  let prevGdp = startGdpDollars;

  for (let yr = windowStartYear; yr <= windowEndYear; yr += 1) {
    const row = byYear.get(yr);
    if (!row) {
      throw new Error(`Missing window year FY${yr} in budget anatomy data`);
    }

    const primaryDeficit = row.deficit - row.net_interest;
    const netInterest = row.net_interest;
    const otherFinancing = row.other_means_of_financing ?? 0;
    const gdp = row.gdp;
    const debtEnd = row.debt_held_by_public_end;
    const debtPctGdp = toPctGdp(debtEnd, gdp);

    const primaryDeficitPctGdp = toPctGdp(primaryDeficit, gdp);
    const netInterestPctGdp = toPctGdp(netInterest, gdp);
    const otherFinancingPctGdp = toPctGdp(otherFinancing, gdp);
    const prevDebtPctGdp = toPctGdp(prevDebt, prevGdp);
    // Negative when nominal GDP grows (Y_t > Y_{t-1}), shrinking the debt-to-GDP ratio.
    const growthDilutionPctGdp = -prevDebtPctGdp * (1 - prevGdp / gdp);

    cumPrimaryDollars += primaryDeficit;
    cumInterestDollars += netInterest;
    cumOtherDollars += otherFinancing;

    cumPrimaryPctGdp += primaryDeficitPctGdp;
    cumInterestPctGdp += netInterestPctGdp;
    cumOtherPctGdp += otherFinancingPctGdp;
    cumGrowthDilutionPctGdp += growthDilutionPctGdp;

    years.push({
      year: yr,
      primaryDeficit,
      netInterest,
      otherFinancing,
      deficit: row.deficit,
      gdp,
      debtEnd,
      debtPctGdp,
      primaryDeficitPctGdp,
      netInterestPctGdp,
      otherFinancingPctGdp,
      growthDilutionPctGdp,
    });

    prevDebt = debtEnd;
    prevGdp = gdp;
  }

  const lastRow = years[years.length - 1];
  const endDebtDollars = lastRow.debtEnd;
  const endDebtPctGdp = lastRow.debtPctGdp;

  // Evaluate optional preset overlay across the window years covered by one or more presets.
  const presetList: PresetOverlayInput[] =
    presetsInput === null
      ? []
      : "id" in presetsInput
        ? [presetsInput]
        : [...presetsInput];

  let overlay: WaterfallOverlayResult = { status: "none" };
  if (presetList.length === 1) {
    const preset = presetList[0];
    const sortedPresetYears = [...preset.years].sort((a, b) => a.year - b.year);
    const firstYear = sortedPresetYears.length > 0 ? sortedPresetYears[0].year : null;
    const lastYear =
      sortedPresetYears.length > 0 ? sortedPresetYears[sortedPresetYears.length - 1].year : null;

    const yearRowMap = new Map(years.map((row) => [row.year, row]));
    const matched = sortedPresetYears.filter((entry) => yearRowMap.has(entry.year));

    if (matched.length === 0) {
      const rangeSuffix =
        firstYear !== null && lastYear !== null
          ? ` (its score covers FY${firstYear}-FY${lastYear})`
          : "";
      overlay = {
        status: "outside_window",
        presetId: preset.id,
        presetName: preset.name,
        presetIds: [preset.id],
        firstYear,
        lastYear,
        outsideWindowPresets: [
          {
            id: preset.id,
            name: preset.name,
            firstYear,
            lastYear,
            note:
              firstYear !== null && lastYear !== null
                ? `not in this chart, because its score covers FY${firstYear}-FY${lastYear}`
                : "not in this chart",
          },
        ],
        message: `${preset.name} has no scored years inside ${windowLabel}${rangeSuffix}, so the chart has no step for it.`,
      };
    } else {
      let totalDollars = 0;
      let totalPctGdp = 0;
      for (const entry of matched) {
        const windowRow = yearRowMap.get(entry.year)!;
        totalDollars += entry.effect;
        totalPctGdp += toPctGdp(entry.effect, windowRow.gdp);
      }
      const coveredYears = matched.map((entry) => entry.year);
      const endWithProposalDollars = endDebtDollars + totalDollars;
      const endWithProposalPctGdp = endDebtPctGdp + totalPctGdp;
      const coveredRange = formatCoveredRange(coveredYears);

      const effectText =
        unit === "pct_gdp"
          ? formatPctPoints(Math.abs(totalPctGdp), { signed: false })
          : formatBudgetDollars(Math.abs(totalDollars), { trillions: true });
      const endText =
        unit === "pct_gdp"
          ? `${pct(endWithProposalPctGdp, 1)} of GDP`
          : formatBudgetDollars(endWithProposalDollars, { trillions: true });
      const unitQualifier = unit === "pct_gdp" ? " to the debt ratio" : " to debt";
      const reduceQualifier = unit === "pct_gdp" ? " from the debt ratio" : " from debt";

      const actionText =
        Math.abs(totalDollars) < 0.05
          ? `leaves cumulative debt unchanged over ${coveredRange}`
          : totalDollars > 0
            ? `adds ${effectText}${unitQualifier} over ${coveredRange}`
            : `subtracts ${effectText}${reduceQualifier} over ${coveredRange}`;

      overlay = {
        status: "active",
        presetId: preset.id,
        presetName: preset.name,
        presetIds: [preset.id],
        includedCount: 1,
        coveredYears,
        totalDollars,
        totalPctGdp,
        endWithProposalDollars,
        endWithProposalPctGdp,
        outsideWindowPresets: [],
        message: `${preset.name} ${actionText}, which brings debt at the ${endLabel.replace(/^End/, "end")} to ${endText}. ${SCORE_BASIS}`,
      };
    }
  } else if (presetList.length > 1) {
    const yearRowMap = new Map(years.map((row) => [row.year, row]));
    const presetIds = presetList.map((item) => item.id);
    const coveredSet = new Set<number>();
    const includedPresets: PresetOverlayInput[] = [];
    const outsideWindowPresets: WaterfallOutsidePreset[] = [];
    let totalDollars = 0;
    let totalPctGdp = 0;

    for (const preset of presetList) {
      const sortedPresetYears = [...preset.years].sort((a, b) => a.year - b.year);
      const firstYear = sortedPresetYears.length > 0 ? sortedPresetYears[0].year : null;
      const lastYear =
        sortedPresetYears.length > 0 ? sortedPresetYears[sortedPresetYears.length - 1].year : null;
      const matched = sortedPresetYears.filter((entry) => yearRowMap.has(entry.year));

      if (matched.length === 0) {
        outsideWindowPresets.push({
          id: preset.id,
          name: preset.name,
          firstYear,
          lastYear,
          note:
            firstYear !== null && lastYear !== null
              ? `not in this chart, because its score covers FY${firstYear}-FY${lastYear}`
              : "not in this chart",
        });
        continue;
      }

      includedPresets.push(preset);
      for (const entry of matched) {
        const windowRow = yearRowMap.get(entry.year)!;
        totalDollars += entry.effect;
        totalPctGdp += toPctGdp(entry.effect, windowRow.gdp);
        coveredSet.add(entry.year);
      }
    }

    if (includedPresets.length === 0) {
      const firstYears = outsideWindowPresets
        .map((item) => item.firstYear)
        .filter((yr): yr is number => yr !== null);
      const lastYears = outsideWindowPresets
        .map((item) => item.lastYear)
        .filter((yr): yr is number => yr !== null);
      overlay = {
        status: "outside_window",
        presetId: presetList[0].id,
        presetName: `${presetList.length} proposals`,
        presetIds,
        firstYear: firstYears.length > 0 ? Math.min(...firstYears) : null,
        lastYear: lastYears.length > 0 ? Math.max(...lastYears) : null,
        outsideWindowPresets,
        message: `None of these ${presetList.length} proposals have scored years inside ${windowLabel}, so the chart has no step for them.`,
      };
    } else {
      const coveredYears = [...coveredSet].sort((a, b) => a - b);
      const endWithProposalDollars = endDebtDollars + totalDollars;
      const endWithProposalPctGdp = endDebtPctGdp + totalPctGdp;
      const coveredRange = formatCoveredRange(coveredYears);
      const includedCount = includedPresets.length;

      const effectText =
        unit === "pct_gdp"
          ? formatPctPoints(Math.abs(totalPctGdp), { signed: false })
          : formatBudgetDollars(Math.abs(totalDollars), { trillions: true });
      const endText =
        unit === "pct_gdp"
          ? `${pct(endWithProposalPctGdp, 1)} of GDP`
          : formatBudgetDollars(endWithProposalDollars, { trillions: true });
      const unitQualifier = unit === "pct_gdp" ? " to the debt ratio" : " to debt";
      const reduceQualifier = unit === "pct_gdp" ? " from the debt ratio" : " from debt";

      // Plural subjects take plural verbs ("these 2 proposals subtract", outside review task 06).
      const plural = includedCount > 1;
      const actionText =
        Math.abs(totalDollars) < 0.05
          ? `${plural ? "leave" : "leaves"} cumulative debt unchanged over ${coveredRange}`
          : totalDollars > 0
            ? `${plural ? "add" : "adds"} ${effectText}${unitQualifier} over ${coveredRange}`
            : `${plural ? "subtract" : "subtracts"} ${effectText}${reduceQualifier} over ${coveredRange}`;

      const message =
        includedCount === 1
          ? `${includedPresets[0].name} ${actionText}, which brings debt at the ${endLabel.replace(/^End/, "end")} to ${endText}. ${SCORE_BASIS}`
          : `Together, these ${includedCount} proposals ${actionText}, which brings debt at the ${endLabel.replace(/^End/, "end")} to ${endText}. This is a sum of conventional scores, without interactions or the change in interest costs.`;

      overlay = {
        status: "active",
        presetId: includedPresets[0].id,
        presetName:
          includedCount === 1 ? includedPresets[0].name : `${includedCount} proposals`,
        presetIds,
        includedCount,
        coveredYears,
        totalDollars,
        totalPctGdp,
        endWithProposalDollars,
        endWithProposalPctGdp,
        outsideWindowPresets,
        message,
      };
    }
  }

  // Build ordered waterfall steps in the active unit.
  const startVal = unit === "pct_gdp" ? startDebtPctGdp : startDebtDollars;
  const endVal = unit === "pct_gdp" ? endDebtPctGdp : endDebtDollars;
  const primaryDelta = unit === "pct_gdp" ? cumPrimaryPctGdp : cumPrimaryDollars;
  const interestDelta = unit === "pct_gdp" ? cumInterestPctGdp : cumInterestDollars;
  const otherDelta = unit === "pct_gdp" ? cumOtherPctGdp : cumOtherDollars;

  let cursor = startVal;
  const steps: WaterfallStep[] = [
    {
      id: "start",
      kind: "stock",
      label: startLabel,
      desktopLabelLines: [startLabel],
      mobileLabelLines: [startLabel],
      periodLabel: "Debt",
      start: 0,
      end: startVal,
      delta: startVal,
      dollars: startDebtDollars,
      pctGdp: startDebtPctGdp,
      tone: "stock",
    },
  ];

  steps.push({
    id: "primary_deficits",
    kind: "flow",
    label: "Primary deficits",
    desktopLabelLines: ["Primary", "deficits"],
    mobileLabelLines: ["Primary deficits"],
    periodLabel: windowLabel,
    start: cursor,
    end: cursor + primaryDelta,
    delta: primaryDelta,
    dollars: cumPrimaryDollars,
    pctGdp: cumPrimaryPctGdp,
    tone: primaryDelta >= 0 ? "adds" : "reduces",
  });
  cursor += primaryDelta;

  steps.push({
    id: "net_interest",
    kind: "flow",
    label: "Net interest",
    desktopLabelLines: ["Net", "interest"],
    mobileLabelLines: ["Net interest"],
    periodLabel: windowLabel,
    start: cursor,
    end: cursor + interestDelta,
    delta: interestDelta,
    dollars: cumInterestDollars,
    pctGdp: cumInterestPctGdp,
    tone: interestDelta >= 0 ? "adds" : "reduces",
  });
  cursor += interestDelta;

  steps.push({
    id: "other_financing",
    kind: "flow",
    label: "Other means of financing",
    desktopLabelLines: ["Other means", "of financing"],
    mobileLabelLines: ["Other means of financing"],
    periodLabel: windowLabel,
    start: cursor,
    end: cursor + otherDelta,
    delta: otherDelta,
    dollars: cumOtherDollars,
    pctGdp: cumOtherPctGdp,
    tone: otherDelta >= 0 ? "adds" : "reduces",
  });
  cursor += otherDelta;

  if (unit === "pct_gdp") {
    steps.push({
      id: "growth_dilution",
      kind: "flow",
      label: "Growth in GDP",
      desktopLabelLines: ["Growth", "in GDP"],
      mobileLabelLines: ["Growth in GDP"],
      periodLabel: windowLabel,
      start: cursor,
      end: cursor + cumGrowthDilutionPctGdp,
      delta: cumGrowthDilutionPctGdp,
      dollars: null,
      pctGdp: cumGrowthDilutionPctGdp,
      tone: cumGrowthDilutionPctGdp >= 0 ? "adds" : "reduces",
    });
    cursor += cumGrowthDilutionPctGdp;
  }

  let endWithProposalStep: WaterfallStep | null = null;
  if (overlay.status === "active") {
    const proposalDelta = unit === "pct_gdp" ? overlay.totalPctGdp : overlay.totalDollars;
    const endWithProposalVal =
      unit === "pct_gdp" ? overlay.endWithProposalPctGdp : overlay.endWithProposalDollars;
    const coveredRange = formatCoveredRange(overlay.coveredYears);
    const isMulti = overlay.includedCount > 1;
    const stepLabel = isMulti
      ? packageProposalStepLabel(overlay.includedCount)
      : PROPOSAL_STEP_LABEL;
    const endOverlayLabel = isMulti
      ? `${endLabel} (with ${overlay.includedCount} proposals)`
      : `${endLabel} (with proposal)`;

    steps.push({
      id: "proposal",
      kind: "flow",
      label: stepLabel,
      desktopLabelLines: isMulti
        ? [
            `Sum of ${overlay.includedCount}`,
            "conventional scores",
            "(without interactions",
            "or interest effects)",
          ]
        : [
            "This proposal",
            "(conventional score,",
            "without the change",
            "in interest costs)",
          ],
      mobileLabelLines: isMulti
        ? [
            `Sum of ${overlay.includedCount} conventional scores`,
            "(without interactions or the change in interest costs)",
          ]
        : [
            "This proposal",
            "(conventional score, without the",
            "change in interest costs)",
          ],
      periodLabel: coveredRange,
      start: endVal,
      end: endWithProposalVal,
      delta: proposalDelta,
      dollars: overlay.totalDollars,
      pctGdp: overlay.totalPctGdp,
      tone: proposalDelta >= 0 ? "adds" : "reduces",
      isOverlay: true,
    });

    endWithProposalStep = {
      id: "end_with_proposal",
      kind: "stock",
      label: endOverlayLabel,
      desktopLabelLines: [isMulti ? `With ${overlay.includedCount} proposals` : "With proposal"],
      mobileLabelLines: [endOverlayLabel],
      periodLabel: "Debt",
      start: 0,
      end: endWithProposalVal,
      delta: endWithProposalVal,
      dollars: overlay.endWithProposalDollars,
      pctGdp: overlay.endWithProposalPctGdp,
      tone: "stock",
      isOverlay: true,
    };
  }

  steps.push({
    id: "end",
    kind: "stock",
    label: overlay.status === "active" ? `${endLabel} (baseline)` : endLabel,
    desktopLabelLines: overlay.status === "active" ? ["Baseline"] : [endLabel],
    mobileLabelLines: [overlay.status === "active" ? `${endLabel} (baseline)` : endLabel],
    periodLabel: "Debt",
    start: 0,
    end: endVal,
    delta: endVal,
    dollars: endDebtDollars,
    pctGdp: endDebtPctGdp,
    tone: "stock",
  });

  // Always build summary rows with both units for "Show the numbers".
  const summaryRows: WaterfallSummaryRow[] = [
    {
      id: "start",
      label: startLabel,
      kind: "stock",
      dollars: startDebtDollars,
      pctGdp: startDebtPctGdp,
    },
    {
      id: "primary_deficits",
      label: `Primary deficits (${windowLabel})`,
      kind: "flow",
      dollars: cumPrimaryDollars,
      pctGdp: cumPrimaryPctGdp,
    },
    {
      id: "net_interest",
      label: `Net interest (${windowLabel})`,
      kind: "flow",
      dollars: cumInterestDollars,
      pctGdp: cumInterestPctGdp,
    },
    {
      id: "other_financing",
      label: `Other means of financing (${windowLabel})`,
      kind: "flow",
      dollars: cumOtherDollars,
      pctGdp: cumOtherPctGdp,
    },
    {
      id: "growth_dilution",
      label: `Growth in GDP (${windowLabel})`,
      kind: "flow",
      dollars: null,
      pctGdp: cumGrowthDilutionPctGdp,
    },
    {
      id: "end",
      label: overlay.status === "active" ? `${endLabel} (baseline)` : endLabel,
      kind: "stock",
      dollars: endDebtDollars,
      pctGdp: endDebtPctGdp,
    },
  ];

  if (overlay.status === "active") {
    const isMulti = overlay.includedCount > 1;
    summaryRows.push(
      {
        id: "proposal",
        label: isMulti
          ? packageProposalStepLabel(overlay.includedCount)
          : PROPOSAL_STEP_LABEL,
        kind: "flow",
        dollars: overlay.totalDollars,
        pctGdp: overlay.totalPctGdp,
      },
      {
        id: "end_with_proposal",
        label: isMulti
          ? `${endLabel} (with ${overlay.includedCount} proposals)`
          : `${endLabel} (with proposal)`,
        kind: "stock",
        dollars: overlay.endWithProposalDollars,
        pctGdp: overlay.endWithProposalPctGdp,
      },
    );
  }

  // Positive magnitude taken away by GDP growth for the teaching sentence.
  const growthDilutionMagnitude = -cumGrowthDilutionPctGdp;
  const sentenceValues = {
    netInterestPctGdp: cumInterestPctGdp,
    growthDilutionPctGdp: growthDilutionMagnitude,
  };
  const sentence =
    growthDilutionMagnitude >= 0
      ? `Net interest adds ${cumInterestPctGdp.toFixed(1)} points of GDP to the debt ratio over the decade; growth in GDP takes away ${growthDilutionMagnitude.toFixed(1)}.`
      : `Net interest adds ${cumInterestPctGdp.toFixed(1)} points of GDP to the debt ratio over the decade; shrinking GDP adds ${Math.abs(growthDilutionMagnitude).toFixed(1)}.`;

  return {
    unit,
    startStockYear,
    windowStartYear,
    windowEndYear,
    windowLabel,
    startLabel,
    endLabel,
    startDebtDollars,
    startGdpDollars,
    startDebtPctGdp,
    endDebtDollars,
    endDebtPctGdp,
    steps,
    endWithProposalStep,
    sentenceValues,
    sentence,
    summaryRows,
    years,
    overlay,
  };
}

/** Build an accessible SVG aria-label describing start, every step, and end from data. */
export function waterfallAriaLabel(model: DebtWaterfallModel): string {
  const unitName = model.unit === "pct_gdp" ? "percent of GDP" : "dollars";
  const formatLevel = (val: number) =>
    model.unit === "pct_gdp"
      ? `${pct(cleanZero(val), 1)} of GDP`
      : formatBudgetDollars(cleanZero(val), { trillions: true });
  const formatStepChange = (step: WaterfallStep) => {
    const absVal = Math.abs(cleanZero(step.delta));
    const amount =
      model.unit === "pct_gdp"
        ? `${absVal.toFixed(1)} points of GDP`
        : formatBudgetDollars(absVal, { trillions: true });
    const adds = absVal < 1e-6 || step.delta >= 0;
    // "Primary deficits" and "Other means of financing" are plural.
    const plural = step.id === "primary_deficits" || step.id === "other_financing";
    return `${step.label} ${adds ? "add" : "subtract"}${plural ? "" : "s"} ${amount}`;
  };

  const startStep = model.steps[0];
  const baselineFlows = model.steps.filter((step) => step.kind === "flow" && !step.isOverlay);
  const endStep = model.steps.find((step) => step.id === "end");
  const proposalStep = model.steps.find((step) => step.id === "proposal");

  const flowList = baselineFlows.map(formatStepChange).join(", ");
  const baselineEndText = endStep ? formatLevel(endStep.end) : formatLevel(model.endDebtDollars);

  let text = `Ten-year federal debt waterfall for ${model.windowLabel} in ${unitName}. Debt held by the public starts at ${formatLevel(startStep.end)} at the end of FY${model.startStockYear}. Over ${model.windowLabel}, ${flowList}, reaching ${baselineEndText} at the end of FY${model.windowEndYear}.`;

  if (proposalStep && model.endWithProposalStep) {
    text += ` ${formatStepChange(proposalStep)}, and debt at the end of FY${model.windowEndYear} reaches ${formatLevel(model.endWithProposalStep.end)}.`;
  }

  return text;
}
