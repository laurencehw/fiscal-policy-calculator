// Pure model, coverage gating, and teaching sentences for the trust funds vs
// federal funds split panel (PR 7). Every figure comes from Treasury MTS Table 8.

import {
  formatBudgetDollars,
  projectionBasisLabel,
  type BudgetAnatomyActual,
  type BudgetAnatomyTrustFundItem,
  type BudgetAnatomyTrustFunds,
  type BudgetAnatomyTrustFundsYear,
  type BudgetAnatomyYear,
  type BudgetBasis,
} from "./anatomy";
import { money } from "./format";

/** Threshold ($ billions) above which MTS unified totals trigger the CBO basis note. */
export const TREASURY_BASIS_DIFF_THRESHOLD = 0.5;

export const TREASURY_BASIS_DIFF_NOTE =
  "These are Treasury's figures, and their totals can differ from CBO's by a few billion dollars.";

export const NOT_REPORTED_TEXT = "Not reported";

const NEAR_ZERO_BILLIONS = 0.05;

export type TrustFundsCoverage = {
  available: boolean;
  firstYear: number | null;
  lastYear: number | null;
  yearRecord: BudgetAnatomyTrustFundsYear | null;
  disabledMessage: string | null;
};

export type TrustFundColumnModel = {
  label: string;
  receipts: number;
  outlays: number;
  surplus: number;
  balanceLabel: string;
};

export type TrustFundsSplitModel = {
  year: number;
  isProjectedBaselineYear: boolean;
  heading: string;
  headingBadge: string;
  flowTag: string;
  sourcePublisher: string;
  firstYear: number;
  lastYear: number;
  federal: TrustFundColumnModel;
  trust: TrustFundColumnModel;
  allTrust: {
    receipts: number;
    outlays: number;
    surplus: number;
    endBalance: number | null;
  };
  interfund: number;
  federalInterfund: number;
  unified: {
    receipts: number;
    outlays: number;
    surplus: number;
    balanceHeading: string;
    balanceAbsText: string;
  };
  funds: BudgetAnatomyTrustFundItem[];
  scaleMax: number;
  scaleTicks: number[];
  summarySentence: string;
  oasiSentence: string | null;
  showTreasuryBasisNote: boolean;
  treasuryBasisNote: string | null;
  projectionContextNote: string | null;
  ariaLabel: string;
};

/**
 * Determine whether Treasury MTS Table 8 covers the active fiscal year.
 * Outside coverage, returns the single explanation sentence using first/last years from data.
 */
export function resolveTrustFundsCoverage(
  trustFunds: BudgetAnatomyTrustFunds | null | undefined,
  year: number,
): TrustFundsCoverage {
  if (!trustFunds || trustFunds.years.length === 0) {
    return {
      available: false,
      firstYear: null,
      lastYear: null,
      yearRecord: null,
      disabledMessage: null,
    };
  }
  const hit = trustFunds.years.find((row) => row.year === year) ?? null;
  if (hit) {
    return {
      available: true,
      firstYear: trustFunds.first_year,
      lastYear: trustFunds.last_year,
      yearRecord: hit,
      disabledMessage: null,
    };
  }
  return {
    available: false,
    firstYear: trustFunds.first_year,
    lastYear: trustFunds.last_year,
    yearRecord: null,
    disabledMessage: `Treasury's trust fund table on this site covers FY${trustFunds.first_year} to FY${trustFunds.last_year}.`,
  };
}

/** Signed $ billions formatter for surplus/deficit table cells (+$45.3B, -$220.6B, $0.0B). */
export function formatSignedTrustDollars(billions: number): string {
  const rounded = Math.round(billions * 10) / 10;
  const clean = Object.is(rounded, -0) ? 0 : rounded;
  if (clean === 0) return "$0.0B";
  return money(clean);
}

/** Format an end-of-year stock balance ($ billions), or "Not reported" when MTS reports null. */
export function formatTrustBalanceStock(billions: number | null): string {
  if (billions === null || !Number.isFinite(billions)) {
    return NOT_REPORTED_TEXT;
  }
  return formatBudgetDollars(billions);
}

/** Format a shared-axis tick value in clean trillions or billions ($0, $2T, $500B). */
export function formatTrustAxisTick(billions: number): string {
  if (billions === 0) return "$0";
  if (billions >= 1000) {
    const trillions = billions / 1000;
    const digits = Number.isInteger(trillions) ? 0 : 1;
    return `$${trillions.toFixed(digits)}T`;
  }
  return `$${Math.round(billions)}B`;
}

function niceDollarScale(maxValue: number): { max: number; ticks: number[] } {
  const target = Math.max(maxValue * 1.05, 100);
  const steps = [100, 200, 250, 500, 1000, 2000, 2500, 5000];
  let step = steps[steps.length - 1];
  for (const candidate of steps) {
    if (Math.ceil(target / candidate) <= 5) {
      step = candidate;
      break;
    }
  }
  const max = Math.ceil(target / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= max + 1e-6; v += step) {
    ticks.push(v);
  }
  return { max, ticks };
}

function columnBalanceLabel(surplus: number): string {
  if (surplus < -NEAR_ZERO_BILLIONS) {
    return `Deficit: ${formatBudgetDollars(-surplus, { trillions: true })}`;
  }
  if (surplus > NEAR_ZERO_BILLIONS) {
    return `Surplus: ${formatBudgetDollars(surplus, { trillions: true })}`;
  }
  return "Near balance";
}

function balanceNounClause(surplus: number): string {
  if (surplus < -NEAR_ZERO_BILLIONS) {
    return `a deficit of ${formatBudgetDollars(-surplus, { trillions: true })}`;
  }
  if (surplus > NEAR_ZERO_BILLIONS) {
    return `a surplus of ${formatBudgetDollars(surplus, { trillions: true })}`;
  }
  return "near balance";
}

function unifiedClause(surplus: number): string {
  if (surplus < -NEAR_ZERO_BILLIONS) {
    return `the unified deficit of ${formatBudgetDollars(-surplus, { trillions: true })}`;
  }
  if (surplus > NEAR_ZERO_BILLIONS) {
    return `the unified surplus of ${formatBudgetDollars(surplus, { trillions: true })}`;
  }
  return "a balanced unified budget";
}

/** Build the primary summary sentence comparing federal funds, trust funds, and the unified result. */
export function buildTrustFundsSummarySentence(yearRecord: BudgetAnatomyTrustFundsYear): string {
  const fedSurplus = yearRecord.federal_net.surplus;
  const trustSurplus = yearRecord.trust_net.surplus;
  const unifiedSurplus = yearRecord.unified.surplus;

  const fedNearZero = Math.abs(fedSurplus) <= NEAR_ZERO_BILLIONS;
  const trustNearZero = Math.abs(trustSurplus) <= NEAR_ZERO_BILLIONS;

  const fedPart = fedNearZero
    ? "federal funds were near balance"
    : `federal funds ran ${balanceNounClause(fedSurplus)}`;
  const trustPart = trustNearZero
    ? "trust funds were near balance"
    : fedNearZero
      ? `trust funds ran ${balanceNounClause(trustSurplus)}`
      : `trust funds ${balanceNounClause(trustSurplus)}`;

  return `In FY${yearRecord.year}, ${fedPart} and ${trustPart}; together they make ${unifiedClause(unifiedSurplus)}.`;
}

/**
 * Build the OASI sentence only when OASI paid out more than it took in.
 * Uses the fund name directly from MTS classification_desc.
 */
export function buildOasiOutflowSentence(yearRecord: BudgetAnatomyTrustFundsYear): string | null {
  const oasi = yearRecord.funds.find((fund) => /old-age and survivors insurance/i.test(fund.name));
  if (!oasi || oasi.surplus >= -NEAR_ZERO_BILLIONS) {
    return null;
  }
  const gap = formatBudgetDollars(-oasi.surplus, { trillions: true });
  return `${oasi.name} paid out ${gap} more than it took in.`;
}

/** Build the complete view model for the Trust funds and federal funds panel. */
export function buildTrustFundsSplitModel(opts: {
  trustFunds: BudgetAnatomyTrustFunds;
  yearRecord: BudgetAnatomyTrustFundsYear;
  sankeyRow: BudgetAnatomyYear;
  sankeyBasis: BudgetBasis;
  sankeyActual?: BudgetAnatomyActual | null;
  vintageLabel: string;
}): TrustFundsSplitModel {
  const { trustFunds, yearRecord, sankeyRow, sankeyBasis, sankeyActual, vintageLabel } = opts;
  const isProjectedBaselineYear = sankeyRow.projected;

  const federal: TrustFundColumnModel = {
    label: "Federal funds",
    receipts: yearRecord.federal_net.receipts,
    outlays: yearRecord.federal_net.outlays,
    surplus: yearRecord.federal_net.surplus,
    balanceLabel: columnBalanceLabel(yearRecord.federal_net.surplus),
  };

  const trust: TrustFundColumnModel = {
    label: "Trust funds",
    receipts: yearRecord.trust_net.receipts,
    outlays: yearRecord.trust_net.outlays,
    surplus: yearRecord.trust_net.surplus,
    balanceLabel: columnBalanceLabel(yearRecord.trust_net.surplus),
  };

  const maxBar = Math.max(
    federal.receipts,
    federal.outlays,
    trust.receipts,
    trust.outlays,
    1,
  );
  const { max: scaleMax, ticks: scaleTicks } = niceDollarScale(maxBar);

  const unifiedSurplus = yearRecord.unified.surplus;
  const balanceHeading =
    unifiedSurplus < -NEAR_ZERO_BILLIONS
      ? "Unified deficit"
      : unifiedSurplus > NEAR_ZERO_BILLIONS
        ? "Unified surplus"
        : "Unified balance";
  const balanceAbsText = formatBudgetDollars(Math.abs(unifiedSurplus), { trillions: true });

  // Compare MTS Table 8 unified totals against the Sankey's actual/CBO historical totals.
  let showTreasuryBasisNote = false;
  if (!isProjectedBaselineYear) {
    const revDiff = Math.abs(yearRecord.unified.receipts - sankeyRow.revenue.total);
    const outDiff = Math.abs(yearRecord.unified.outlays - sankeyRow.outlays_total);
    showTreasuryBasisNote =
      revDiff > TREASURY_BASIS_DIFF_THRESHOLD || outDiff > TREASURY_BASIS_DIFF_THRESHOLD;
  } else if (sankeyBasis === "actual" && sankeyActual) {
    const revDiff = Math.abs(yearRecord.unified.receipts - sankeyActual.revenue.total);
    const outDiff = Math.abs(yearRecord.unified.outlays - sankeyActual.outlays.total);
    showTreasuryBasisNote =
      revDiff > TREASURY_BASIS_DIFF_THRESHOLD || outDiff > TREASURY_BASIS_DIFF_THRESHOLD;
  }

  const projectionContextNote =
    isProjectedBaselineYear && sankeyBasis === "baseline"
      ? `This split uses Treasury's actual figures, while the chart above shows the ${projectionBasisLabel(vintageLabel)}.`
      : null;

  const summarySentence = buildTrustFundsSummarySentence(yearRecord);
  const oasiSentence = buildOasiOutflowSentence(yearRecord);

  const heading = `Trust funds and federal funds, FY${yearRecord.year}`;
  const headingBadge = isProjectedBaselineYear
    ? "Actual, from Treasury"
    : `Per year, FY${yearRecord.year}`;
  const flowTag = isProjectedBaselineYear
    ? `Per year, FY${yearRecord.year}, actual, from Treasury`
    : `Per year, FY${yearRecord.year}`;

  const fedRcpt = formatBudgetDollars(federal.receipts, { trillions: true });
  const fedOut = formatBudgetDollars(federal.outlays, { trillions: true });
  const trustRcpt = formatBudgetDollars(trust.receipts, { trillions: true });
  const trustOut = formatBudgetDollars(trust.outlays, { trillions: true });
  const interfundText = formatBudgetDollars(yearRecord.interfund, { trillions: true });
  const uniRcpt = formatBudgetDollars(yearRecord.unified.receipts, { trillions: true });
  const uniOut = formatBudgetDollars(yearRecord.unified.outlays, { trillions: true });

  const ariaLabel = `Trust funds and federal funds for FY${yearRecord.year} (actual, from Treasury). Federal funds had ${fedRcpt} in receipts and ${fedOut} in outlays (${federal.balanceLabel.toLowerCase()}). Trust funds had ${trustRcpt} in receipts and ${trustOut} in outlays (${trust.balanceLabel.toLowerCase()}), with ${interfundText} in interfund transactions. Unified totals were ${uniRcpt} in receipts and ${uniOut} in outlays, making ${unifiedClause(unifiedSurplus)}.`;

  return {
    year: yearRecord.year,
    isProjectedBaselineYear,
    heading,
    headingBadge,
    flowTag,
    sourcePublisher: trustFunds.source.publisher,
    firstYear: trustFunds.first_year,
    lastYear: trustFunds.last_year,
    federal,
    trust,
    allTrust: {
      receipts: yearRecord.all_trust.receipts,
      outlays: yearRecord.all_trust.outlays,
      surplus: yearRecord.all_trust.surplus,
      endBalance: yearRecord.all_trust.end_balance,
    },
    interfund: yearRecord.interfund,
    federalInterfund: yearRecord.federal_interfund,
    unified: {
      receipts: yearRecord.unified.receipts,
      outlays: yearRecord.unified.outlays,
      surplus: yearRecord.unified.surplus,
      balanceHeading,
      balanceAbsText,
    },
    funds: [...yearRecord.funds],
    scaleMax,
    scaleTicks,
    summarySentence,
    oasiSentence,
    showTreasuryBasisNote,
    treasuryBasisNote: showTreasuryBasisNote ? TREASURY_BASIS_DIFF_NOTE : null,
    projectionContextNote,
    ariaLabel,
  };
}
