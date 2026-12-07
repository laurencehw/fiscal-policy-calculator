// Pure data structures and calculations for the composition ribbons (PR 3).
// Components only render what this module computes; no numbers are typed in copy.

import {
  formatBudgetDollars,
  formatBudgetValue,
  toPctGdp,
  type BudgetAnatomyFile,
  type BudgetUnit,
} from "./anatomy";
import { pct } from "./format";
import { scoringWindow } from "./waterfall";

export type RevenueBandId =
  | "individual_income"
  | "payroll"
  | "corporate_income"
  | "customs"
  | "other";

export type OutlayBandId =
  | "social_security"
  | "medicare"
  | "medicaid"
  | "other_mandatory_net"
  | "defense"
  | "nondefense"
  | "net_interest";

export type RibbonBandId = RevenueBandId | OutlayBandId;

export type RibbonBandMeta<TId extends RibbonBandId = RibbonBandId> = {
  id: TId;
  label: string;
  /** Existing CSS color token from globals.css. */
  color: string;
};

export const REVENUE_BANDS: readonly RibbonBandMeta<RevenueBandId>[] = [
  { id: "individual_income", label: "Individual income", color: "var(--s1)" },
  { id: "payroll", label: "Payroll", color: "var(--s4)" },
  { id: "corporate_income", label: "Corporate income", color: "var(--s3)" },
  { id: "customs", label: "Customs", color: "var(--s5)" },
  { id: "other", label: "Other revenue", color: "var(--s6)" },
] as const;

export const OUTLAY_BANDS: readonly RibbonBandMeta<OutlayBandId>[] = [
  { id: "social_security", label: "Social Security", color: "var(--s1)" },
  { id: "medicare", label: "Medicare", color: "var(--s4)" },
  { id: "medicaid", label: "Medicaid", color: "var(--s3)" },
  { id: "other_mandatory_net", label: "Other mandatory, net", color: "var(--muted)" },
  { id: "defense", label: "Defense", color: "var(--s5)" },
  { id: "nondefense", label: "Nondefense", color: "var(--s6)" },
  { id: "net_interest", label: "Net interest", color: "var(--adds)" },
] as const;

export type RibbonBandPoint = {
  year: number;
  /** Raw value in the active unit. */
  value: number;
  /** Raw value in billions of dollars. */
  dollars: number;
  /** Raw value in percent of GDP. */
  pctGdp: number;
  /** Stacked lower bound in the active unit. */
  y0: number;
  /** Stacked upper bound in the active unit. */
  y1: number;
};

export type RibbonBandSeries<TId extends RibbonBandId = RibbonBandId> = RibbonBandMeta<TId> & {
  points: RibbonBandPoint[];
  /** Endpoint value in the active unit (last_year). */
  lastValue: number;
  /** Endpoint stacked midpoint in the active unit (last_year). */
  lastMidY: number;
};

export type RibbonTotalPoint = {
  year: number;
  projected: boolean;
  gdp: number;
  /** Total value in the active unit. */
  value: number;
  /** Total value in billions of dollars. */
  dollars: number;
  /** Total value in percent of GDP. */
  pctGdp: number;
};

export type RibbonYearRow<TId extends RibbonBandId = RibbonBandId> = {
  year: number;
  projected: boolean;
  gdp: number;
  values: Record<TId, number>;
  dollars: Record<TId, number>;
  pctGdp: Record<TId, number>;
  total: number;
  totalDollars: number;
  totalPctGdp: number;
};

export type RibbonAxis = {
  max: number;
  ticks: number[];
};

export type RibbonPanelModel<TId extends RibbonBandId = RibbonBandId> = {
  id: "revenues" | "outlays";
  title: string;
  totalLabel: string;
  unit: BudgetUnit;
  bands: RibbonBandSeries<TId>[];
  totals: RibbonTotalPoint[];
  rows: RibbonYearRow<TId>[];
  axis: RibbonAxis;
  ariaLabel: string;
};

export type RibbonCaptionValues = {
  historyFirstYear: number;
  historyLastYear: number;
  revenueMinPctGdp: number;
  revenueMinYear: number;
  revenueMaxPctGdp: number;
  revenueMaxYear: number;
  defenseFirstYear: number;
  defenseFirstSharePct: number;
  defenseLastActualYear: number;
  defenseLastActualSharePct: number;
  netInterestActualYear: number;
  netInterestActualPctGdp: number;
  netInterestProjectedYear: number;
  netInterestProjectedPctGdp: number;
  negativeOtherMandatoryYears: number[];
};

export type CompositionRibbonsModel = {
  unit: BudgetUnit;
  firstYear: number;
  lastYear: number;
  firstProjectedYear: number;
  vintageLabel: string;
  revenues: RibbonPanelModel<RevenueBandId>;
  outlays: RibbonPanelModel<OutlayBandId>;
  captionValues: RibbonCaptionValues;
  captions: {
    revenueBand: string;
    defenseShare: string;
    netInterest: string;
    nettingNote: string;
    negativeOtherMandatoryNote: string | null;
  };
  hasNegativeOtherMandatory: boolean;
};

/** Compute clean axis bounds and ticks starting at 0 with headroom above the peak. */
export function computeRibbonAxis(maxValue: number, unit: BudgetUnit): RibbonAxis {
  const safeMax = Math.max(maxValue, 1);
  const target = safeMax * 1.04;
  const candidates =
    unit === "pct_gdp"
      ? [2, 5, 10, 20, 25, 50]
      : [100, 200, 500, 1000, 2000, 2500, 5000, 10000, 20000];
  const maxIntervals = unit === "pct_gdp" ? 7 : 6;

  let step = candidates[candidates.length - 1];
  for (const candidate of candidates) {
    if (Math.ceil(target / candidate) <= maxIntervals) {
      step = candidate;
      break;
    }
  }

  const max = Math.ceil(target / step) * step;
  const ticks: number[] = [];
  for (let tick = 0; tick <= max + 1e-6; tick += step) {
    ticks.push(Math.round(tick));
  }
  return { max, ticks };
}

/** Build clean x-axis fiscal-year ticks anchored at firstYear and lastYear. */
export function computeYearTicks(
  firstYear: number,
  lastYear: number,
  step: number,
  minEdgeGap: number,
): number[] {
  if (lastYear <= firstYear) return [firstYear];
  const ticks: number[] = [firstYear];
  const firstMultiple = Math.ceil((firstYear + 1) / step) * step;
  for (let yr = firstMultiple; yr < lastYear; yr += step) {
    if (yr - firstYear >= minEdgeGap && lastYear - yr >= minEdgeGap) {
      ticks.push(yr);
    }
  }
  ticks.push(lastYear);
  return ticks;
}

/** Format a ribbon value for right-edge labels and compact phone lists. */
export function formatRibbonValue(value: number, unit: BudgetUnit): string {
  if (unit === "pct_gdp") {
    return pct(value, 1);
  }
  return formatBudgetDollars(value, { trillions: true });
}

/** Format a ribbon table cell in the active unit ($ billions or % of GDP). */
export function formatRibbonTableValue(value: number, unit: BudgetUnit): string {
  if (unit === "pct_gdp") {
    return pct(value, 1);
  }
  return formatBudgetDollars(value, { trillions: false });
}

function formatYearList(years: number[]): string {
  if (years.length === 0) return "";
  if (years.length === 1) return `FY${years[0]}`;
  if (years.length === 2) return `FY${years[0]} and FY${years[1]}`;
  const head = years.slice(0, -1).map((yr) => `FY${yr}`).join(", ");
  return `${head}, and FY${years[years.length - 1]}`;
}

function buildPanelSeries<TId extends RibbonBandId>(
  bandDefs: readonly RibbonBandMeta<TId>[],
  rows: RibbonYearRow<TId>[],
  unit: BudgetUnit,
): { bands: RibbonBandSeries<TId>[]; totals: RibbonTotalPoint[]; peak: number } {
  const pointsByBand = new Map<TId, RibbonBandPoint[]>(
    bandDefs.map((def) => [def.id, []]),
  );
  const totals: RibbonTotalPoint[] = [];
  let peak = 0;

  for (const row of rows) {
    let cursor = 0;
    for (const def of bandDefs) {
      const val = row.values[def.id];
      const dollarsVal = row.dollars[def.id];
      const pctGdpVal = row.pctGdp[def.id];
      // Clamp negative band contributions at zero so an inverted ribbon is never drawn silently.
      const thickness = Math.max(0, val);
      const y0 = cursor;
      const y1 = cursor + thickness;
      cursor = y1;
      pointsByBand.get(def.id)!.push({
        year: row.year,
        value: val,
        dollars: dollarsVal,
        pctGdp: pctGdpVal,
        y0,
        y1,
      });
    }

    const totalVal = row.total;
    totals.push({
      year: row.year,
      projected: row.projected,
      gdp: row.gdp,
      value: totalVal,
      dollars: row.totalDollars,
      pctGdp: row.totalPctGdp,
    });
    peak = Math.max(peak, cursor, totalVal);
  }

  const bands: RibbonBandSeries<TId>[] = bandDefs.map((def) => {
    const points = pointsByBand.get(def.id)!;
    const last = points[points.length - 1];
    return {
      ...def,
      points,
      lastValue: last ? last.value : 0,
      lastMidY: last ? (last.y0 + last.y1) / 2 : 0,
    };
  });

  // Reference unit to keep signature aligned with callers.
  void unit;
  return { bands, totals, peak };
}

/** Build an accessible aria-label for a single ribbon panel from its endpoint totals. */
export function ribbonPanelAriaLabel(
  kind: "revenues" | "outlays",
  first: RibbonTotalPoint,
  last: RibbonTotalPoint,
  firstProjectedYear: number,
  unit: BudgetUnit,
): string {
  const unitName = unit === "pct_gdp" ? "percent of GDP" : "dollars";
  const firstText = formatBudgetValue(first.dollars, first.gdp, unit, {
    trillions: true,
    includeGdpSuffix: true,
  });
  const lastText = formatBudgetValue(last.dollars, last.gdp, unit, {
    trillions: true,
    includeGdpSuffix: true,
  });

  if (kind === "revenues") {
    return `Federal revenues per year from FY${first.year} to FY${last.year} in ${unitName}. Total revenue is ${firstText} in FY${first.year} and ${lastText} in FY${last.year}, with CBO projections starting in FY${firstProjectedYear}.`;
  }
  return `Federal outlays per year from FY${first.year} to FY${last.year} in ${unitName}. Total outlays are ${firstText} in FY${first.year} and ${lastText} in FY${last.year}, with CBO projections starting in FY${firstProjectedYear}.`;
}

/**
 * Build both composition ribbon panels, stacked series, shared or independent
 * y-axes, accessible labels, and data-driven caption sentences.
 */
export function buildCompositionRibbons(
  file: BudgetAnatomyFile,
  unit: BudgetUnit,
): CompositionRibbonsModel {
  const sorted = [...file.years].sort((a, b) => a.year - b.year);
  if (sorted.length === 0) {
    throw new Error("Budget anatomy file has no fiscal-year rows");
  }

  const firstYear = file.first_year;
  const lastYear = file.last_year;
  const firstProjectedYear = file.first_projected_year;
  const { startStockYear, windowEndYear } = scoringWindow(file);
  const historyLastYear = startStockYear;

  const negativeOtherMandatoryYears: number[] = [];

  const revRows: RibbonYearRow<RevenueBandId>[] = [];
  const outRows: RibbonYearRow<OutlayBandId>[] = [];

  for (const row of sorted) {
    const revDollars: Record<RevenueBandId, number> = {
      individual_income: row.revenue.individual_income,
      payroll: row.revenue.payroll,
      corporate_income: row.revenue.corporate_income,
      customs: row.revenue.customs,
      other: row.revenue.other,
    };
    const revPctGdp: Record<RevenueBandId, number> = {
      individual_income: toPctGdp(revDollars.individual_income, row.gdp),
      payroll: toPctGdp(revDollars.payroll, row.gdp),
      corporate_income: toPctGdp(revDollars.corporate_income, row.gdp),
      customs: toPctGdp(revDollars.customs, row.gdp),
      other: toPctGdp(revDollars.other, row.gdp),
    };
    const revTotalPctGdp = toPctGdp(row.revenue.total, row.gdp);
    revRows.push({
      year: row.year,
      projected: row.projected,
      gdp: row.gdp,
      values: unit === "pct_gdp" ? revPctGdp : revDollars,
      dollars: revDollars,
      pctGdp: revPctGdp,
      total: unit === "pct_gdp" ? revTotalPctGdp : row.revenue.total,
      totalDollars: row.revenue.total,
      totalPctGdp: revTotalPctGdp,
    });

    const otherMandatoryNet =
      row.mandatory.income_security +
      row.mandatory.veterans_and_federal_retirement +
      row.mandatory.other -
      row.offsetting_receipts;
    if (otherMandatoryNet < 0) {
      negativeOtherMandatoryYears.push(row.year);
    }

    const outDollars: Record<OutlayBandId, number> = {
      social_security: row.mandatory.social_security,
      medicare: row.mandatory.medicare,
      medicaid: row.mandatory.medicaid,
      other_mandatory_net: otherMandatoryNet,
      defense: row.discretionary.defense,
      nondefense: row.discretionary.nondefense,
      net_interest: row.net_interest,
    };
    const outPctGdp: Record<OutlayBandId, number> = {
      social_security: toPctGdp(outDollars.social_security, row.gdp),
      medicare: toPctGdp(outDollars.medicare, row.gdp),
      medicaid: toPctGdp(outDollars.medicaid, row.gdp),
      other_mandatory_net: toPctGdp(outDollars.other_mandatory_net, row.gdp),
      defense: toPctGdp(outDollars.defense, row.gdp),
      nondefense: toPctGdp(outDollars.nondefense, row.gdp),
      net_interest: toPctGdp(outDollars.net_interest, row.gdp),
    };
    const outTotalPctGdp = toPctGdp(row.outlays_total, row.gdp);
    outRows.push({
      year: row.year,
      projected: row.projected,
      gdp: row.gdp,
      values: unit === "pct_gdp" ? outPctGdp : outDollars,
      dollars: outDollars,
      pctGdp: outPctGdp,
      total: unit === "pct_gdp" ? outTotalPctGdp : row.outlays_total,
      totalDollars: row.outlays_total,
      totalPctGdp: outTotalPctGdp,
    });
  }

  const revBuilt = buildPanelSeries(REVENUE_BANDS, revRows, unit);
  const outBuilt = buildPanelSeries(OUTLAY_BANDS, outRows, unit);

  // Share the y scale in % of GDP so revenues and outlays compare directly by eye.
  let revAxis: RibbonAxis;
  let outAxis: RibbonAxis;
  if (unit === "pct_gdp") {
    const shared = computeRibbonAxis(Math.max(revBuilt.peak, outBuilt.peak), "pct_gdp");
    revAxis = shared;
    outAxis = shared;
  } else {
    revAxis = computeRibbonAxis(revBuilt.peak, "dollars");
    outAxis = computeRibbonAxis(outBuilt.peak, "dollars");
  }

  const revenues: RibbonPanelModel<RevenueBandId> = {
    id: "revenues",
    title: "Revenues",
    totalLabel: "Total revenue",
    unit,
    bands: revBuilt.bands,
    totals: revBuilt.totals,
    rows: revRows,
    axis: revAxis,
    ariaLabel: ribbonPanelAriaLabel(
      "revenues",
      revBuilt.totals[0],
      revBuilt.totals[revBuilt.totals.length - 1],
      firstProjectedYear,
      unit,
    ),
  };

  const outlays: RibbonPanelModel<OutlayBandId> = {
    id: "outlays",
    title: "Outlays",
    totalLabel: "Total outlays",
    unit,
    bands: outBuilt.bands,
    totals: outBuilt.totals,
    rows: outRows,
    axis: outAxis,
    ariaLabel: ribbonPanelAriaLabel(
      "outlays",
      outBuilt.totals[0],
      outBuilt.totals[outBuilt.totals.length - 1],
      firstProjectedYear,
      unit,
    ),
  };

  // Compute caption numbers from data.
  const byYear = new Map(sorted.map((row) => [row.year, row]));
  const historyRows = sorted.filter(
    (row) => row.year >= firstYear && row.year <= historyLastYear,
  );
  const actualRows = historyRows.length > 0 ? historyRows : sorted;

  let revenueMinPctGdp = Infinity;
  let revenueMinYear = actualRows[0].year;
  let revenueMaxPctGdp = -Infinity;
  let revenueMaxYear = actualRows[0].year;

  for (const row of actualRows) {
    const share = toPctGdp(row.revenue.total, row.gdp);
    if (share < revenueMinPctGdp) {
      revenueMinPctGdp = share;
      revenueMinYear = row.year;
    }
    if (share > revenueMaxPctGdp) {
      revenueMaxPctGdp = share;
      revenueMaxYear = row.year;
    }
  }

  const firstRow = byYear.get(firstYear) ?? sorted[0];
  const lastActualRow = byYear.get(historyLastYear) ?? actualRows[actualRows.length - 1];
  const windowEndRow = byYear.get(windowEndYear) ?? sorted[sorted.length - 1];

  const defenseFirstSharePct =
    firstRow.outlays_total > 0
      ? (firstRow.discretionary.defense / firstRow.outlays_total) * 100
      : 0;
  const defenseLastActualSharePct =
    lastActualRow.outlays_total > 0
      ? (lastActualRow.discretionary.defense / lastActualRow.outlays_total) * 100
      : 0;

  const netInterestActualPctGdp = toPctGdp(lastActualRow.net_interest, lastActualRow.gdp);
  const netInterestProjectedPctGdp = toPctGdp(windowEndRow.net_interest, windowEndRow.gdp);

  const captionValues: RibbonCaptionValues = {
    historyFirstYear: firstRow.year,
    historyLastYear: lastActualRow.year,
    revenueMinPctGdp,
    revenueMinYear,
    revenueMaxPctGdp,
    revenueMaxYear,
    defenseFirstYear: firstRow.year,
    defenseFirstSharePct,
    defenseLastActualYear: lastActualRow.year,
    defenseLastActualSharePct,
    netInterestActualYear: lastActualRow.year,
    netInterestActualPctGdp,
    netInterestProjectedYear: windowEndRow.year,
    netInterestProjectedPctGdp,
    negativeOtherMandatoryYears,
  };

  const revenueBand = `Between FY${captionValues.historyFirstYear} and FY${captionValues.historyLastYear}, federal revenue ranged from ${pct(captionValues.revenueMinPctGdp, 1)} of GDP in FY${captionValues.revenueMinYear} to ${pct(captionValues.revenueMaxPctGdp, 1)} in FY${captionValues.revenueMaxYear}.`;
  const defenseShare = `Defense was ${pct(captionValues.defenseFirstSharePct, 1)} of outlays in FY${captionValues.defenseFirstYear} and ${pct(captionValues.defenseLastActualSharePct, 1)} in FY${captionValues.defenseLastActualYear}.`;
  const netInterest = `Net interest was ${pct(captionValues.netInterestActualPctGdp, 1)} of GDP in FY${captionValues.netInterestActualYear}; CBO projects ${pct(captionValues.netInterestProjectedPctGdp, 1)} in FY${captionValues.netInterestProjectedYear}.`;
  const nettingNote =
    "Other mandatory outlays are shown net of offsetting receipts so the spending bands add up to total outlays.";
  const negativeOtherMandatoryNote =
    negativeOtherMandatoryYears.length > 0
      ? `In ${formatYearList(negativeOtherMandatoryYears)}, offsetting receipts exceeded other mandatory outlays, so that band is shown at zero while the total line reflects net outlays.`
      : null;

  return {
    unit,
    firstYear,
    lastYear,
    firstProjectedYear,
    vintageLabel: file.source.vintage_label,
    revenues,
    outlays,
    captionValues,
    captions: {
      revenueBand,
      defenseShare,
      netInterest,
      nettingNote,
      negativeOtherMandatoryNote,
    },
    hasNegativeOtherMandatory: negativeOtherMandatoryYears.length > 0,
  };
}
