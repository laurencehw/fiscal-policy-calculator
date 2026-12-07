// Pure model, scale math, date formatting, and teaching sentences for the
// Who holds the debt section (PR 9). Every figure and date comes from pinned
// FRED and Treasury Fiscal Data sources in site_data/budget-anatomy.json.

import {
  formatBudgetDollars,
  type BudgetAnatomyDebt,
  type BudgetAnatomyDebtHolderQuarter,
} from "./anatomy";
import { pct } from "./format";

/** Column 1 split on the MSPD record date (PR 9 follow-up); absent in older payloads. */
export type BudgetAnatomyDebtHoldersOnDate = {
  record_date: string;
  gross: number;
  held_by_public: number;
  intragovernmental: number;
  federal_reserve: number;
  federal_reserve_date: string;
  foreign: number;
  foreign_month: string;
  other_domestic_residual: number;
  foreign_cross_check: { quarter: string; tic_month: string; tic: number; fred_fdhbfin: number }[];
};

type DebtWithHolderDate = BudgetAnatomyDebt & {
  holders_on_date?: BudgetAnatomyDebtHoldersOnDate;
  maturity: BudgetAnatomyDebt["maturity"] & { nonmarketable_held_by_public?: number };
};

export const OTHER_HOLDERS_RESIDUAL_LABEL =
  "Other holders (public debt less the Federal Reserve and foreign holdings)";

export const RESIDUAL_METHOD_NOTE =
  "Column 1 defines other holders as the residual of debt held by the public minus Federal Reserve and foreign holdings, because the separate private-investor series comes from a different compilation and does not sum to debt held by the public.";

const MONTH_NAMES = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
] as const;

export type DebtHolderSegmentId =
  | "other_domestic_residual"
  | "foreign"
  | "federal_reserve"
  | "intragovernmental";

export type DebtMaturitySegmentId = "bills" | "notes" | "bonds" | "tips" | "frns";

export type DebtHolderSegment = {
  id: DebtHolderSegmentId;
  group: "public" | "intragovernmental";
  label: string;
  /** Pre-wrapped desktop SVG lines so long residual labels stay clear of Column 2. */
  desktopLabelLines: string[];
  value: number;
  formatted: string;
  /** Share of debt held by the public (0 to 100), or null for intragovernmental holdings. */
  shareOfPublic: number | null;
  /** Share of gross federal debt (0 to 100). */
  shareOfGross: number;
  start: number;
  end: number;
  color: string;
};

export type DebtMaturitySegment = {
  id: DebtMaturitySegmentId;
  label: string;
  tableLabel: string;
  value: number;
  formatted: string;
  /** Share of marketable debt held by the public (0 to 100). */
  shareOfMarketable: number;
  /** Average interest rate in percent from Treasury's average interest rates report. */
  rate: number;
  rateFormatted: string;
  rateExact: string;
  start: number;
  end: number;
  color: string;
};

export type DebtNonmarketableSegment = {
  label: string;
  value: number;
  formatted: string;
  /** Share of debt held by the public (0 to 100). */
  shareOfPublic: number;
  start: number;
  end: number;
  color: string;
};

export type DebtHoldersModel = {
  /** True when both columns describe the same date. */
  sameDate: boolean;
  holdersQuarter: string;
  holdersDateLabel: string;
  holdersObservationDate: string;
  maturityRecordDate: string;
  maturityDateLabel: string;
  ratesRecordDate: string;
  ratesDateLabel: string;
  scaleMax: number;
  scaleTicks: number[];
  holdersColumn: {
    heading: string;
    dateLabel: string;
    gross: number;
    grossFormatted: string;
    heldByPublic: number;
    heldByPublicFormatted: string;
    heldByPublicShareOfGross: number;
    intragovernmental: number;
    intragovernmentalFormatted: string;
    intragovernmentalShareOfGross: number;
    /** Stacked from bottom ($0) to top (gross): other, foreign, Federal Reserve, intragovernmental. */
    segments: DebtHolderSegment[];
    publicSegmentsSum: number;
    totalSegmentsSum: number;
  };
  maturityColumn: {
    heading: string;
    dateLabel: string;
    totalMarketable: number;
    totalMarketableFormatted: string;
    avgRateMarketable: number;
    avgRateMarketableFormatted: string;
    avgRateMarketableExact: string;
    avgRateInterestBearing: number;
    avgRateInterestBearingFormatted: string;
    avgRateInterestBearingExact: string;
    mspdTotalPublicDebt: {
      heldByPublic: number;
      intragovernmental: number;
      total: number;
    };
    /** Stacked from bottom ($0) to top (total marketable): bills, notes, bonds, TIPS, FRNs. */
    segments: DebtMaturitySegment[];
    segmentsSum: number;
    /** Nonmarketable debt held by the public, stacked on top of the marketable types. */
    nonmarketable: DebtNonmarketableSegment | null;
    /** Column 2 total: marketable plus nonmarketable when available, otherwise marketable. */
    columnTotal: number;
    columnTotalFormatted: string;
  };
  history: BudgetAnatomyDebtHolderQuarter[];
  introSentences: [string, string];
  summarySentences: [string, string];
  residualMethodNote: string;
  /** How column 1's Federal Reserve and foreign figures are defined (null without a dated split). */
  holderDefinitionNote: string | null;
  mspdContextNote: string;
  sourceNote: string;
  ariaLabel: string;
};

function cleanZero(value: number): number {
  return Math.abs(value) < 1e-9 ? 0 : value;
}

/** Format an ISO YYYY-MM-DD date as "Month D, YYYY" without local timezone shifts. */
export function formatIsoDate(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate.trim());
  if (!match) {
    throw new Error(`Invalid ISO date string: "${isoDate}"`);
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (month < 1 || month > 12 || day < 1 || day > 31) {
    throw new Error(`Out-of-range ISO date string: "${isoDate}"`);
  }
  return `${MONTH_NAMES[month - 1]} ${day}, ${year}`;
}

/** Unsigned stock dollar formatter ($39.07T, $707.9B, or $39,065.4B when trillions=false). */
export function formatDebtStockDollars(
  billions: number,
  opts: { trillions?: boolean } = { trillions: true },
): string {
  return formatBudgetDollars(cleanZero(billions), opts);
}

/** Format an interest rate in percent (2 decimal places for labels/sentences, 3 for tables). */
export function formatDebtRate(ratePct: number, digits = 2): string {
  return pct(cleanZero(ratePct), digits);
}

/** Format a shared dollar-axis tick value ($0, $10T, $50T). */
export function formatDebtAxisTick(billions: number): string {
  if (billions === 0) return "$0";
  if (billions >= 1000) {
    const trillions = billions / 1000;
    const digits = Number.isInteger(trillions) ? 0 : 1;
    return `$${trillions.toFixed(digits)}T`;
  }
  return `$${Math.round(billions)}B`;
}

/** Compute one shared linear dollar scale starting at 0 with clean headroom above the taller stock. */
export function computeDebtStockScale(maxValue: number): { max: number; ticks: number[] } {
  const target = Math.max(maxValue * 1.06, 1000);
  const steps = [1000, 2000, 5000, 10000, 20000, 25000, 50000, 100000];
  let step = steps[steps.length - 1];
  for (const candidate of steps) {
    if (Math.ceil(target / candidate) <= 6) {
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

/** Build the complete view model for the Who holds the debt section. */
export function buildDebtHoldersModel(debt: BudgetAnatomyDebt): DebtHoldersModel {
  const { holders, maturity, rates } = debt;
  const ext = debt as DebtWithHolderDate;
  const onDate = ext.holders_on_date ?? null;
  const mkt = maturity.marketable_held_by_public;
  const tot = maturity.total_public_debt;
  const nonmarketableValue = ext.maturity.nonmarketable_held_by_public ?? null;

  // Column 1 reads the dated split when the payload has one, else the latest FRED quarter.
  const col1 = onDate ?? holders;
  const holdersDateLabel = onDate ? formatIsoDate(onDate.record_date) : `End of ${holders.quarter}`;
  const maturityDateLabel = formatIsoDate(maturity.record_date);
  const ratesDateLabel = formatIsoDate(rates.record_date);
  const sameDate = onDate !== null && onDate.record_date === maturity.record_date;

  const col2Total = nonmarketableValue !== null ? mkt.total + nonmarketableValue : mkt.total;
  const scale = computeDebtStockScale(Math.max(col1.gross, col2Total));

  const publicDenom = col1.held_by_public > 0 ? col1.held_by_public : 1;
  const grossDenom = col1.gross > 0 ? col1.gross : 1;

  // Column 1 stacked bottom ($0) to top (gross): public parts first, then intragovernmental.
  const rawHolderDefs: {
    id: DebtHolderSegmentId;
    group: "public" | "intragovernmental";
    label: string;
    desktopLabelLines: string[];
    value: number;
    color: string;
  }[] = [
    {
      id: "other_domestic_residual",
      group: "public",
      label: OTHER_HOLDERS_RESIDUAL_LABEL,
      desktopLabelLines: [
        "Other holders",
        "(public debt less the Federal Reserve",
        "and foreign holdings)",
      ],
      value: col1.other_domestic_residual,
      color: "var(--s1)",
    },
    {
      id: "foreign",
      group: "public",
      label: "Foreign and international",
      desktopLabelLines: ["Foreign and international"],
      value: col1.foreign,
      color: "var(--s4)",
    },
    {
      id: "federal_reserve",
      group: "public",
      label: "Federal Reserve",
      desktopLabelLines: ["Federal Reserve"],
      value: col1.federal_reserve,
      color: "var(--s3)",
    },
    {
      id: "intragovernmental",
      group: "intragovernmental",
      label: "Intragovernmental",
      desktopLabelLines: ["Intragovernmental"],
      value: col1.intragovernmental,
      color: "var(--s6)",
    },
  ];

  let holderCursor = 0;
  const holderSegments: DebtHolderSegment[] = rawHolderDefs.map((def) => {
    const start = holderCursor;
    const end = start + def.value;
    holderCursor = end;
    return {
      id: def.id,
      group: def.group,
      label: def.label,
      desktopLabelLines: def.desktopLabelLines,
      value: def.value,
      formatted: formatDebtStockDollars(def.value),
      shareOfPublic: def.group === "public" ? (def.value / publicDenom) * 100 : null,
      shareOfGross: (def.value / grossDenom) * 100,
      start,
      end,
      color: def.color,
    };
  });

  const publicSegmentsSum = holderSegments
    .filter((seg) => seg.group === "public")
    .reduce((sum, seg) => sum + seg.value, 0);
  const totalSegmentsSum = holderSegments.reduce((sum, seg) => sum + seg.value, 0);

  // Column 2 stacked bottom ($0) to top (total marketable): bills, notes, bonds, TIPS, FRNs.
  const mktDenom = mkt.total > 0 ? mkt.total : 1;
  const rawMaturityDefs: {
    id: DebtMaturitySegmentId;
    label: string;
    tableLabel: string;
    value: number;
    rate: number;
    color: string;
  }[] = [
    {
      id: "bills",
      label: "Bills",
      tableLabel: "Bills",
      value: mkt.bills,
      rate: rates.bills,
      color: "var(--s5)",
    },
    {
      id: "notes",
      label: "Notes",
      tableLabel: "Notes",
      value: mkt.notes,
      rate: rates.notes,
      color: "var(--s1)",
    },
    {
      id: "bonds",
      label: "Bonds",
      tableLabel: "Bonds",
      value: mkt.bonds,
      rate: rates.bonds,
      color: "var(--s4)",
    },
    {
      id: "tips",
      label: "TIPS",
      tableLabel: "Treasury Inflation-Protected Securities (TIPS)",
      value: mkt.tips,
      rate: rates.tips,
      color: "var(--s3)",
    },
    {
      id: "frns",
      label: "Floating Rate Notes (FRNs)",
      tableLabel: "Floating Rate Notes (FRNs)",
      value: mkt.frns,
      rate: rates.frns,
      color: "var(--s2)",
    },
  ];

  let maturityCursor = 0;
  const maturitySegments: DebtMaturitySegment[] = rawMaturityDefs.map((def) => {
    const start = maturityCursor;
    const end = start + def.value;
    maturityCursor = end;
    return {
      id: def.id,
      label: def.label,
      tableLabel: def.tableLabel,
      value: def.value,
      formatted: formatDebtStockDollars(def.value),
      shareOfMarketable: (def.value / mktDenom) * 100,
      rate: def.rate,
      rateFormatted: formatDebtRate(def.rate, 2),
      rateExact: formatDebtRate(def.rate, 3),
      start,
      end,
      color: def.color,
    };
  });

  const maturitySegmentsSum = maturitySegments.reduce((sum, seg) => sum + seg.value, 0);

  const nonmarketable: DebtNonmarketableSegment | null =
    nonmarketableValue !== null
      ? {
          label: "Nonmarketable",
          value: nonmarketableValue,
          formatted: formatDebtStockDollars(nonmarketableValue),
          shareOfPublic: (nonmarketableValue / (tot.held_by_public > 0 ? tot.held_by_public : 1)) * 100,
          start: maturitySegmentsSum,
          end: maturitySegmentsSum + nonmarketableValue,
          // Not --s6: that grey marks intragovernmental debt, which is not held by the public.
          color: "var(--muted)",
        }
      : null;

  const fedShareOfPublic = (col1.federal_reserve / publicDenom) * 100;
  const foreignShareOfPublic = (col1.foreign / publicDenom) * 100;
  const billsShareOfMarketable = (mkt.bills / mktDenom) * 100;

  const introSentences: [string, string] = [
    "Federal debt is a stock measured on a single date, split first between intragovernmental holdings (mostly trust fund balances) and debt held by the public.",
    sameDate && nonmarketable
      ? `Both columns show ${maturityDateLabel} on one dollar scale. The left column splits gross debt by who holds it; the right column splits the same ${formatDebtStockDollars(tot.held_by_public)} of debt held by the public by type of security, marketable plus nonmarketable.`
      : `These two columns use one dollar scale so their heights compare directly, though they come from different sources and dates: quarterly holder series at the end of ${holders.quarter} on the left, and Treasury's monthly marketable debt report on ${maturityDateLabel} on the right.`,
  ];

  const holderDatePhrase = onDate ? `On ${holdersDateLabel}` : `At the end of ${holders.quarter}`;
  const summarySentences: [string, string] = [
    `${holderDatePhrase}, the Federal Reserve held ${pct(fedShareOfPublic, 1)} of debt held by the public and foreign investors held ${pct(foreignShareOfPublic, 1)}.`,
    `On ${maturityDateLabel}, bills were ${pct(billsShareOfMarketable, 1)} of marketable debt held by the public. The average interest rate on marketable debt was ${formatDebtRate(rates.total_marketable, 2)}.`,
  ];

  const mspdContextNote = nonmarketable
    ? `Column 2 splits debt held by the public on ${maturityDateLabel} into marketable securities (${formatDebtStockDollars(mkt.total)}, by type) and nonmarketable securities such as savings bonds (${formatDebtStockDollars(nonmarketable.value)}); together they are the ${formatDebtStockDollars(tot.held_by_public)} held by the public in Treasury's Monthly Statement of the Public Debt, which put total public debt outstanding at ${formatDebtStockDollars(tot.total)} (${formatDebtStockDollars(tot.intragovernmental)} intragovernmental).`
    : `Column 2 covers marketable Treasury securities held by the public; on ${maturityDateLabel}, total public debt outstanding in Treasury's Monthly Statement of the Public Debt was ${formatDebtStockDollars(tot.total)} (${formatDebtStockDollars(tot.held_by_public)} held by the public, including nonmarketable securities, and ${formatDebtStockDollars(tot.intragovernmental)} intragovernmental).`;

  let holderDefinitionNote: string | null = null;
  if (onDate) {
    const checks = onDate.foreign_cross_check;
    const maxGap = checks.reduce((m, c) => Math.max(m, Math.abs(c.tic - c.fred_fdhbfin)), 0);
    const quarterList =
      checks.length > 1
        ? `${checks.slice(0, -1).map((c) => c.quarter).join(", ")} and ${checks[checks.length - 1].quarter}`
        : checks[0]?.quarter ?? "";
    holderDefinitionNote = `Column 1 is dated ${holdersDateLabel}. Gross, public and intragovernmental debt come from Treasury's Monthly Statement of the Public Debt. The Federal Reserve figure is the face value of Treasury securities it held outright that Wednesday (weekly H.4.1 release, FRED series TREAST). Foreign holdings are Treasury International Capital (TIC) estimates for the end of ${formatIsoDate(onDate.record_date).replace(/ \d+,/, "")}, covering marketable and nonmarketable securities and compiled mainly from U.S. custodians, so they may not attribute holdings to their actual owners. For ${quarterList}, TIC's quarter-end totals are within ${formatDebtStockDollars(Math.round(maxGap * 10) / 10, { trillions: false })} of FRED's quarterly foreign series (FDHBFIN). The quarterly table under Show the numbers uses FRED's quarterly series, whose Federal Reserve figure is compiled differently and runs higher than the H.4.1 face value, so its rows are not directly comparable with column 1.`;
  }

  const treasuryDateClause =
    maturityDateLabel === ratesDateLabel
      ? `Monthly Statement of the Public Debt Table 1 and Average Interest Rates on U.S. Treasury Securities, ${maturityDateLabel}`
      : `Monthly Statement of the Public Debt Table 1, ${maturityDateLabel}, and Average Interest Rates on U.S. Treasury Securities, ${ratesDateLabel}`;

  const sourceNote = onDate
    ? `Sources: U.S. Treasury Fiscal Data API (${treasuryDateClause}); Federal Reserve Bank of St. Louis (FRED series TREAST, ${formatIsoDate(onDate.federal_reserve_date)}; quarterly series GFDEBTN, FYGFDPUN, FDHBFRBN, and FDHBFIN through the end of ${holders.quarter}); U.S. Treasury, Treasury International Capital, Table 5: Major Foreign Holders of Treasury Securities (${formatIsoDate(onDate.record_date).replace(/ \d+,/, "")}).`
    : `Sources: Federal Reserve Bank of St. Louis (FRED series GFDEBTN, FYGFDPUN, FDHBFRBN, and FDHBFIN; end of ${holders.quarter}); U.S. Treasury Fiscal Data API (${treasuryDateClause}).`;

  const mktDetails = maturitySegments
    .map(
      (seg) =>
        `${seg.label} ${seg.formatted} (${pct(seg.shareOfMarketable, 1)}, average interest rate ${seg.rateFormatted})`,
    )
    .join(", ");

  const col1DateText = onDate ? `on ${holdersDateLabel}` : `at the end of ${holders.quarter}`;
  const col2Text = nonmarketable
    ? `Right column, debt held by the public by type of security on ${maturityDateLabel}: ${formatDebtStockDollars(col2Total)} total, of which marketable securities ${formatDebtStockDollars(mkt.total)} at an average interest rate of ${formatDebtRate(rates.total_marketable, 2)} (${mktDetails}) and nonmarketable securities ${nonmarketable.formatted}.`
    : `Right column, marketable debt held by the public by security type on ${maturityDateLabel}: ${formatDebtStockDollars(mkt.total)} total at an average interest rate of ${formatDebtRate(rates.total_marketable, 2)}, consisting of ${mktDetails}.`;
  const ariaLabel = `Two grounded stock columns on one dollar scale. Left column, gross federal debt by holder ${col1DateText}: ${formatDebtStockDollars(col1.gross)} total, consisting of ${formatDebtStockDollars(col1.intragovernmental)} intragovernmental and ${formatDebtStockDollars(col1.held_by_public)} held by the public (Federal Reserve ${formatDebtStockDollars(col1.federal_reserve)}, foreign and international ${formatDebtStockDollars(col1.foreign)}, and ${OTHER_HOLDERS_RESIDUAL_LABEL.toLowerCase()} ${formatDebtStockDollars(col1.other_domestic_residual)}). ${col2Text}`;

  return {
    sameDate,
    holdersQuarter: holders.quarter,
    holdersDateLabel,
    holdersObservationDate: holders.observation_date,
    maturityRecordDate: maturity.record_date,
    maturityDateLabel,
    ratesRecordDate: rates.record_date,
    ratesDateLabel,
    scaleMax: scale.max,
    scaleTicks: scale.ticks,
    holdersColumn: {
      heading: "Gross debt by holder",
      dateLabel: holdersDateLabel,
      gross: col1.gross,
      grossFormatted: formatDebtStockDollars(col1.gross),
      heldByPublic: col1.held_by_public,
      heldByPublicFormatted: formatDebtStockDollars(col1.held_by_public),
      heldByPublicShareOfGross: (col1.held_by_public / grossDenom) * 100,
      intragovernmental: col1.intragovernmental,
      intragovernmentalFormatted: formatDebtStockDollars(col1.intragovernmental),
      intragovernmentalShareOfGross: (col1.intragovernmental / grossDenom) * 100,
      segments: holderSegments,
      publicSegmentsSum,
      totalSegmentsSum,
    },
    maturityColumn: {
      heading: nonmarketable ? "Debt held by the public by type" : "Marketable debt by type",
      dateLabel: maturityDateLabel,
      totalMarketable: mkt.total,
      totalMarketableFormatted: formatDebtStockDollars(mkt.total),
      avgRateMarketable: rates.total_marketable,
      avgRateMarketableFormatted: formatDebtRate(rates.total_marketable, 2),
      avgRateMarketableExact: formatDebtRate(rates.total_marketable, 3),
      avgRateInterestBearing: rates.total_interest_bearing,
      avgRateInterestBearingFormatted: formatDebtRate(rates.total_interest_bearing, 2),
      avgRateInterestBearingExact: formatDebtRate(rates.total_interest_bearing, 3),
      mspdTotalPublicDebt: {
        heldByPublic: tot.held_by_public,
        intragovernmental: tot.intragovernmental,
        total: tot.total,
      },
      segments: maturitySegments,
      segmentsSum: maturitySegmentsSum,
      nonmarketable,
      columnTotal: col2Total,
      columnTotalFormatted: formatDebtStockDollars(col2Total),
    },
    history: holders.history ? [...holders.history] : [],
    introSentences,
    summarySentences,
    residualMethodNote: RESIDUAL_METHOD_NOTE,
    holderDefinitionNote,
    mspdContextNote,
    sourceNote,
    ariaLabel,
  };
}
