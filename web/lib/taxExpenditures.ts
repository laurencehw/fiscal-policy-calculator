// Pure model, preset map, scale math, and teaching sentences for the
// Spending through the tax code section (PR 8). Every figure comes from
// Treasury's Tax Expenditures Table 1 and Treasury MTS Table 9.

import {
  formatBudgetDollars,
  type BudgetAnatomyTaxExpenditureFunction,
  type BudgetAnatomyTaxExpenditures,
} from "./anatomy";

/** Number of largest provisions shown inside each function's disclosure row. */
export const TOP_PROVISIONS_LIMIT = 5;

export const NO_MATCHING_OUTLAY_LABEL = "No matching outlay function";

export const TAX_EXPENDITURE_CAVEAT =
  "Treasury estimates each provision on its own and says that the estimates would differ if several were changed at once, because provisions interact. The totals here are thus plain sums, shown for scale. The refundable part of a credit (marked 1/ in Treasury's table) is a budget outlay that Treasury lists in a separate table, so it is not in these sums. I never add tax expenditures and outlays together.";

export type TaxExpenditurePresetTarget = {
  /** Budget function heading in Treasury Table 1 (exact match). */
  functionName: string;
  /** Provision line number in Treasury Table 1. */
  line: number;
};

/**
 * Explicit map from scored preset ids in site_data/presets/index.json to the
 * Treasury Table 1 budget function and provision line number they change.
 */
export const TAX_EXPENDITURE_PRESET_MAP: Record<string, TaxExpenditurePresetTarget> = {
  // Health
  "cap-employer-health-exclusion": { functionName: "Health", line: 130 },
  "aca-ptc-extend-enhanced": { functionName: "Health", line: 135 },
  "aca-ptc-repeal": { functionName: "Health", line: 135 },

  // Income security
  "ctc-expansion-2021": { functionName: "Income security", line: 141 },
  "american-family-act-child-credit": { functionName: "Income security", line: 141 },
  "ctc-extension": { functionName: "Income security", line: 141 },
  "eitc-childless-expansion": { functionName: "Income security", line: 164 },

  // Education, training, employment, and social services
  // Charitable contributions also appear on lines 109 (education) and 137 (health);
  // line 123 is the primary non-education, non-health charitable deduction.
  "charitable-deduction-cap": {
    functionName: "Education, training, employment, and social services",
    line: 123,
  },

  // Commerce and housing
  "mortgage-deduction-eliminate": { functionName: "Commerce and housing", line: 61 },
  "step-up-basis-eliminate": { functionName: "Commerce and housing", line: 75 },

  // General purpose fiscal assistance
  // State and local property taxes on owner-occupied homes appear on line 62 under
  // Commerce and housing (footnote 5/); line 174 is the larger nonbusiness SALT line.
  "salt-cap-repeal": { functionName: "General purpose fiscal assistance", line: 174 },
  "salt-cap-40k-permanent": { functionName: "General purpose fiscal assistance", line: 174 },
  "salt-deduction-eliminate": { functionName: "General purpose fiscal assistance", line: 174 },
};

export type TaxExpenditurePresetLink = {
  id: string;
  name: string;
  href: string;
};

export type TaxExpenditureProvisionView = {
  line: number;
  name: string;
  footnotes: string[];
  group: string | null;
  value: number;
  formattedValue: string;
  presets: TaxExpenditurePresetLink[];
};

export type TaxExpenditureBarGeometry = {
  value: number;
  formatted: string;
  /** Left edge of the bar in percent of the shared track (0..100). */
  leftPct: number;
  /** Width of the bar in percent of the shared track (0..100). */
  widthPct: number;
  /** Right edge of a positive bar in percent of the shared track. */
  endPct: number;
  isNegative: boolean;
  /** True when a long positive bar places its inline label inside the bar. */
  labelInside: boolean;
};

export type TaxExpenditureFunctionView = {
  name: string;
  teSum: number;
  teSumFormatted: string;
  provisionCount: number;
  outlays: number | null;
  outlaysFormatted: string | null;
  outlaysNote: string | null;
  outlaysBar: TaxExpenditureBarGeometry | null;
  teBar: TaxExpenditureBarGeometry;
  hasGroups: boolean;
  provisions: TaxExpenditureProvisionView[];
  topProvisions: TaxExpenditureProvisionView[];
  /** Provisions with scored preset links that fall outside topProvisions. */
  otherLinkedProvisions: TaxExpenditureProvisionView[];
  linkedPresetCount: number;
  detailsSummary: string;
};

export type TaxExpendituresModel = {
  year: number;
  outlaysYear: number;
  source: BudgetAnatomyTaxExpenditures["source"];
  outlaysSource: BudgetAnatomyTaxExpenditures["outlays_source"];
  scaleMin: number;
  scaleMax: number;
  scaleTicks: number[];
  zeroPct: number;
  functions: TaxExpenditureFunctionView[];
  summarySentences: string[];
  caveat: string;
  ariaLabel: string;
};

/** Format bar and sentence dollar amounts ($359.7B, $2.10T, -$15.5B, $0.0B). */
export function formatTaxExpBarDollars(
  billions: number,
  opts: { trillions?: boolean } = { trillions: true },
): string {
  const rounded = Math.round(billions * 10) / 10;
  const clean = Object.is(rounded, -0) ? 0 : rounded;
  return formatBudgetDollars(clean, opts);
}

/**
 * Format an individual Table 1 provision estimate to two decimal places ($B),
 * reproducing Treasury's $10 million reporting precision without rounding loss.
 */
export function formatTaxExpProvisionDollars(billions: number): string {
  const rounded = Math.round(billions * 100) / 100;
  const clean = Object.is(rounded, -0) ? 0 : rounded;
  const sign = clean < 0 ? "-" : "";
  return `${sign}$${Math.abs(clean).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}B`;
}

/** Format a shared dollar-axis tick value (-$500B, $0, $500B, $1T, $2.5T). */
export function formatTaxExpAxisTick(billions: number): string {
  if (billions === 0) return "$0";
  const sign = billions < 0 ? "-" : "";
  const abs = Math.abs(billions);
  if (abs >= 1000) {
    const trillions = abs / 1000;
    const digits = Number.isInteger(trillions) ? 0 : 1;
    return `${sign}$${trillions.toFixed(digits)}T`;
  }
  return `${sign}$${Math.round(abs)}B`;
}

/**
 * Compute one shared linear dollar scale covering all positive and negative bars.
 * When any value is negative, extends left of zero by whole step increments so
 * negative bars and their inline labels have clean linear space.
 */
export function computeSharedDollarScale(values: readonly number[]): {
  min: number;
  max: number;
  ticks: number[];
  zeroPct: number;
} {
  const finite = values.filter((v) => Number.isFinite(v));
  const maxPos = Math.max(0, ...finite, 100);
  const minNeg = Math.min(0, ...finite);

  const targetMax = maxPos * 1.08;
  const steps = [50, 100, 200, 250, 500, 1000, 2000];
  let step = steps[steps.length - 1];
  for (const candidate of steps) {
    if (Math.ceil(targetMax / candidate) <= 5) {
      step = candidate;
      break;
    }
  }

  const max = Math.ceil(targetMax / step) * step;
  const min = minNeg < 0 ? -Math.ceil(Math.abs(minNeg) / step) * step : 0;

  const ticks: number[] = [];
  for (let tick = min; tick <= max + 1e-6; tick += step) {
    ticks.push(tick === 0 ? 0 : tick);
  }

  const span = max - min;
  const zeroPct = span > 0 ? ((0 - min) / span) * 100 : 0;
  return { min, max, ticks, zeroPct };
}

function barGeometry(
  value: number,
  scaleMin: number,
  scaleMax: number,
  zeroPct: number,
): TaxExpenditureBarGeometry {
  const span = scaleMax - scaleMin;
  const isNegative = value < 0;
  const widthPct = span > 0 ? (Math.abs(value) / span) * 100 : 0;
  const leftPct = isNegative ? Math.max(0, zeroPct - widthPct) : zeroPct;
  const endPct = isNegative ? zeroPct : Math.min(100, zeroPct + widthPct);
  return {
    value,
    formatted: formatTaxExpBarDollars(value),
    leftPct,
    widthPct,
    endPct,
    isNegative,
    labelInside: !isNegative && endPct > 78,
  };
}

function buildPresetLookup(
  presetNames: Record<string, string>,
): Map<string, TaxExpenditurePresetLink[]> {
  const byKey = new Map<string, TaxExpenditurePresetLink[]>();
  for (const [id, target] of Object.entries(TAX_EXPENDITURE_PRESET_MAP)) {
    const key = `${target.functionName}::${target.line}`;
    const list = byKey.get(key) ?? [];
    list.push({
      id,
      name: presetNames[id] ?? id,
      href: `/explore/${id}`,
    });
    byKey.set(key, list);
  }
  return byKey;
}

function buildSummarySentences(
  data: BudgetAnatomyTaxExpenditures,
): string[] {
  const sentences: string[] = [];
  const year = data.source.year;

  const health = data.functions.find((fn) => fn.name === "Health");
  if (health && health.outlays !== null) {
    sentences.push(
      `In FY${year}, Treasury estimates the health provisions at ${formatTaxExpBarDollars(health.te_sum)} as a plain sum, against ${formatTaxExpBarDollars(health.outlays)} of direct Health and Medicare outlays.`,
    );
  }

  if (data.functions.length > 0) {
    let largest: BudgetAnatomyTaxExpenditureFunction = data.functions[0];
    for (const fn of data.functions) {
      if (fn.te_sum > largest.te_sum) {
        largest = fn;
      }
    }
    if (largest.name !== "Health") {
      if (largest.outlays !== null && largest.outlays < 0) {
        sentences.push(
          `The largest plain sum among these functions is ${largest.name} at ${formatTaxExpBarDollars(largest.te_sum)}, where direct net outlays were ${formatTaxExpBarDollars(largest.outlays)}.`,
        );
      } else if (largest.outlays !== null) {
        sentences.push(
          `The largest plain sum among these functions is ${largest.name} at ${formatTaxExpBarDollars(largest.te_sum)}, against ${formatTaxExpBarDollars(largest.outlays)} in direct outlays.`,
        );
      } else {
        sentences.push(
          `The largest plain sum among these functions is ${largest.name} at ${formatTaxExpBarDollars(largest.te_sum)}, which has no matching function in Treasury's table of outlays.`,
        );
      }
    }
  }

  return sentences;
}

/** Build the view model for the Spending through the tax code section. */
export function buildTaxExpendituresModel(
  data: BudgetAnatomyTaxExpenditures,
  presetNames: Record<string, string> = {},
): TaxExpendituresModel {
  const allValues: number[] = [];
  for (const fn of data.functions) {
    allValues.push(fn.te_sum);
    if (fn.outlays !== null) {
      allValues.push(fn.outlays);
    }
  }
  const scale = computeSharedDollarScale(allValues);
  const presetLookup = buildPresetLookup(presetNames);

  const functions: TaxExpenditureFunctionView[] = data.functions.map((fn) => {
    const provisions: TaxExpenditureProvisionView[] = fn.provisions.map((item) => {
      const presets = presetLookup.get(`${fn.name}::${item.line}`) ?? [];
      return {
        line: item.line,
        name: item.name,
        footnotes: [...item.footnotes],
        group: item.group,
        value: item.value,
        formattedValue: formatTaxExpProvisionDollars(item.value),
        presets,
      };
    });

    const topProvisions = [...provisions]
      .sort((a, b) => b.value - a.value || a.line - b.line)
      .slice(0, TOP_PROVISIONS_LIMIT);
    const topLines = new Set(topProvisions.map((item) => item.line));
    const otherLinkedProvisions = provisions.filter(
      (item) => item.presets.length > 0 && !topLines.has(item.line),
    );

    const linkedPresetIds = new Set<string>();
    for (const item of provisions) {
      for (const link of item.presets) {
        linkedPresetIds.add(link.id);
      }
    }
    const linkedPresetCount = linkedPresetIds.size;

    const baseSummary =
      fn.provision_count > topProvisions.length
        ? `Largest ${topProvisions.length} of ${fn.provision_count} provisions`
        : `All ${fn.provision_count} provisions`;
    const presetSuffix =
      linkedPresetCount > 0
        ? `, ${linkedPresetCount} scored ${linkedPresetCount === 1 ? "proposal" : "proposals"}`
        : "";

    return {
      name: fn.name,
      teSum: fn.te_sum,
      teSumFormatted: formatTaxExpBarDollars(fn.te_sum),
      provisionCount: fn.provision_count,
      outlays: fn.outlays,
      outlaysFormatted: fn.outlays !== null ? formatTaxExpBarDollars(fn.outlays) : null,
      outlaysNote: fn.outlays_note,
      outlaysBar:
        fn.outlays !== null ? barGeometry(fn.outlays, scale.min, scale.max, scale.zeroPct) : null,
      teBar: barGeometry(fn.te_sum, scale.min, scale.max, scale.zeroPct),
      hasGroups: provisions.some((item) => item.group !== null),
      provisions,
      topProvisions,
      otherLinkedProvisions,
      linkedPresetCount,
      detailsSummary: `${baseSummary}${presetSuffix}`,
    };
  });

  const summarySentences = buildSummarySentences(data);

  const fnDescriptions = functions.map((fn) => {
    const outlayPart =
      fn.outlaysFormatted !== null
        ? `${fn.outlaysFormatted} in direct outlays`
        : NO_MATCHING_OUTLAY_LABEL.toLowerCase();
    return `${fn.name}: ${outlayPart}, ${fn.teSumFormatted} plain sum of tax expenditure estimates`;
  });
  const ariaLabel = `Paired horizontal bars comparing FY${data.outlays_source.year} direct outlays (Treasury actuals, per year) and FY${data.source.year} income tax expenditure estimates (Treasury plain sum of provisions, per year) across ${functions.length} budget functions on one dollar scale. ${fnDescriptions.join(". ")}.`;

  return {
    year: data.source.year,
    outlaysYear: data.outlays_source.year,
    source: data.source,
    outlaysSource: data.outlays_source,
    scaleMin: scale.min,
    scaleMax: scale.max,
    scaleTicks: scale.ticks,
    zeroPct: scale.zeroPct,
    functions,
    summarySentences,
    caveat: TAX_EXPENDITURE_CAVEAT,
    ariaLabel,
  };
}
