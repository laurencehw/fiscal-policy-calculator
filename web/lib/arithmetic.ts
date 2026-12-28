// Pure helpers for the collapsed "show the arithmetic" drawers in
// EconomicEffects.tsx and SocialSecurity.tsx (no React, no fs).
import { feedbackLines, interestIsJoined, type FeedbackLine } from "./economy";
import { money, pct } from "./format";
import { project, yearEndFactors, type SSData } from "./socialSecurity";
import type { Derivation, DerivationYear } from "./types";

/** Matches IDENTITY_TOLERANCE in fiscal_model/derivation.py. */
export const MACRO_IDENTITY_TOLERANCE = 0.005;

/**
 * One year of the view with economic feedback. Every amount is an effect on the deficit in
 * billions (positive adds to it), and each year satisfies, within MACRO_IDENTITY_TOLERANCE:
 *   conventionalDeficit + the lines = dynamicDeficit
 * The derivation gives revenue feedback as revenue, so feedbackLines() turns its sign.
 */
export type MacroStepRow = {
  year: number;
  conventionalDeficit: number;
  /** Revenue feedback, interest on existing debt and interest on added debt (lib/economy.ts). */
  lines: FeedbackLine[];
  dynamicDeficit: number;
  /** The sum of conventionalDeficit and the lines. */
  computedDynamicDeficit: number;
  /** True when |computedDynamicDeficit - dynamicDeficit| <= MACRO_IDENTITY_TOLERANCE. */
  identityHolds: boolean;
};

export type MacroSteps = {
  first: MacroStepRow;
  last: MacroStepRow;
  /** Distinct rows to show: [first, last], or [first] when derivation has one year. */
  rows: MacroStepRow[];
  /** True when the identity holds for both the first and last year. */
  identityHolds: boolean;
  /** What the capital channel adds, on the pages of proposals that have it. */
  capitalNote: string | null;
};

/** One sentence on the capital channel. Its inputs are among the page's parameters when it ran. */
function capitalNote(parameters: string[] | undefined): string | null {
  if (!parameters?.includes("corp_capital_output_ratio")) return null;
  return parameters.includes("c_corp_capital_share")
    ? "A change in the corporate rate also changes what capital costs companies, and that moves output on its own."
    : "Slower deductions make equipment cost more to use, so the stock of it shrinks, and that moves output on its own.";
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function buildMacroRow(row: DerivationYear, joined: boolean): MacroStepRow | null {
  if (
    !isFiniteNumber(row.year) ||
    !isFiniteNumber(row.conventional_deficit) ||
    !isFiniteNumber(row.revenue_feedback) ||
    !isFiniteNumber(row.debt_service) ||
    !isFiniteNumber(row.dynamic_deficit)
  ) {
    return null;
  }
  const { revenue_feedback, interest_on_existing_debt, debt_service } = row;
  const lines = feedbackLines({ revenue_feedback, interest_on_existing_debt, debt_service }, joined);
  const computedDynamicDeficit = lines.reduce((sum, line) => sum + line.value, row.conventional_deficit);
  return {
    year: row.year,
    conventionalDeficit: row.conventional_deficit,
    lines,
    dynamicDeficit: row.dynamic_deficit,
    computedDynamicDeficit,
    identityHolds: Math.abs(computedDynamicDeficit - row.dynamic_deficit) <= MACRO_IDENTITY_TOLERANCE,
  };
}

/** Whether a derivation's ten-year totals give revenue feedback and interest on existing debt as one amount. */
function joinedInTotals({ revenue_feedback, interest_on_existing_debt }: Derivation["totals"]): boolean {
  return revenue_feedback !== null && interestIsJoined({ revenue_feedback, interest_on_existing_debt });
}

/**
 * First and last year of derivation.years for the feedback and interest drawer,
 * or null when derivation or dynamic fields are missing.
 */
export function macroSteps(derivation: Derivation | null | undefined): MacroSteps | null {
  if (!derivation || !Array.isArray(derivation.years) || derivation.years.length === 0) {
    return null;
  }
  const joined = joinedInTotals(derivation.totals);
  const first = buildMacroRow(derivation.years[0], joined);
  const last = buildMacroRow(derivation.years[derivation.years.length - 1], joined);
  if (!first || !last) return null;
  const rows = first.year === last.year ? [first] : [first, last];
  return {
    first,
    last,
    rows,
    identityHolds: first.identityHolds && last.identityHolds,
    capitalNote: capitalNote(derivation.parameters),
  };
}

/** Format a signed term with a space after the operator. */
export function formatSignedTerm(billions: number): string {
  const formatted = money(billions);
  if (formatted.startsWith("+") || formatted.startsWith("-")) {
    return `${formatted[0]} ${formatted.slice(1)}`;
  }
  return `+ ${formatted}`;
}

/** The conventional score, each line with its sign, and the total, as one sum in dollars. */
export function formatSum(conventional: number, lines: readonly Pick<FeedbackLine, "value">[], total: number): string {
  return [money(conventional), ...lines.map((line) => formatSignedTerm(line.value)), "=", money(total)].join(" ");
}

/** Format one year's deficit identity with plugged-in values. */
export function formatMacroIdentity(row: MacroStepRow): string {
  return `FY${row.year}: ${formatSum(row.conventionalDeficit, row.lines, row.dynamicDeficit)}`;
}

export type LedgerStep = {
  year: number;
  /** Reserves at the start of the year (R_{t-1}), billions. */
  reserveStart: number;
  /** Income rate after selected provisions (inc_t), percent of taxable payroll. */
  incomeRate: number;
  /** Cost rate after selected provisions (cost_t), percent of taxable payroll. */
  costRate: number;
  /** Taxable payroll (P_t), billions. */
  taxablePayroll: number;
  /** Mid-year compound interest factor from Trustees Table VI.G1 (F_t). */
  interestFactor: number;
  /** Year-end interest factor for this year, E_t = sqrt(F_t * F_{t+1}). */
  yearEndFactor: number;
  /** Year-end interest factor for the prior year, E_{t-1}. */
  prevYearEndFactor: number;
  /** Carry-forward ratio applied to starting reserves, E_t / E_{t-1}. */
  reserveCarryFactor: number;
  /** Mid-year to year-end ratio applied to the year's cash balance, E_t / F_t. */
  cashCarryFactor: number;
  /** Mid-year cash balance before interest: ((incomeRate - costRate) / 100) * taxablePayroll, billions. */
  cashBalance: number;
  /** Starting reserves carried to year end: reserveStart * E_t / E_{t-1}, billions. */
  reserveCarried: number;
  /** Cash balance carried from mid-year to year end: cashBalance * E_t / F_t, billions. */
  cashBalanceCarried: number;
  /** Total interest term for the year: reserveEnd - reserveStart - cashBalance, billions. */
  interestTerm: number;
  /** Reserves at year end from project() (R_t), billions. */
  reserveEnd: number;
  /** Reserves at year end from the one-year recurrence, matching project() to rounding. */
  computedReserveEnd: number;
  /** True when |computedReserveEnd - reserveEnd| < 1e-6. */
  matchesProjection: boolean;
};

/**
 * One-year Social Security trust fund ledger trace for the selected provisions,
 * built directly on project() and yearEndFactors() so it cannot drift from the ledger.
 */
export function ledgerStep(data: SSData, selectedIds: string[], year: number): LedgerStep | null {
  const proj = project(data, selectedIds);
  const index = proj.years.indexOf(year);
  if (index < 0) return null;

  const rows = data.baseline.filter((r) => r.year >= data.first_year - 1 && r.year <= data.last_year);
  const yearEnd = yearEndFactors(rows.map((r) => r.interest_factor));
  const k = index + 1;
  const row = rows[k];
  if (!row || row.year !== year) return null;

  const reserveStart = index === 0 ? data.reserves_end_2025 : proj.reservesEnd[index - 1];
  const incomeRate = proj.incomeRate[index];
  const costRate = proj.costRate[index];
  const taxablePayroll = row.taxable_payroll;
  const interestFactor = row.interest_factor;
  const yearEndFactor = yearEnd[k];
  const prevYearEndFactor = yearEnd[k - 1];
  const reserveCarryFactor = yearEndFactor / prevYearEndFactor;
  const cashCarryFactor = yearEndFactor / interestFactor;

  const cashBalance = ((incomeRate - costRate) / 100) * taxablePayroll;
  // Exact expression from web/lib/socialSecurity.ts run().
  const reserveCarried = (reserveStart * yearEndFactor) / prevYearEndFactor;
  const cashBalanceCarried = (((incomeRate - costRate) / 100) * taxablePayroll * yearEndFactor) / interestFactor;
  const computedReserveEnd = reserveCarried + cashBalanceCarried;
  const reserveEnd = proj.reservesEnd[index];
  const interestTerm = computedReserveEnd - reserveStart - cashBalance;

  return {
    year,
    reserveStart,
    incomeRate,
    costRate,
    taxablePayroll,
    interestFactor,
    yearEndFactor,
    prevYearEndFactor,
    reserveCarryFactor,
    cashCarryFactor,
    cashBalance,
    reserveCarried,
    cashBalanceCarried,
    interestTerm,
    reserveEnd,
    computedReserveEnd,
    matchesProjection: Math.abs(computedReserveEnd - reserveEnd) < 1e-6,
  };
}

/** Format a stock/level in billions without a leading plus sign. */
export function formatLevelBillions(billions: number): string {
  return billions > 0 ? money(billions).replace(/^\+/, "") : money(billions);
}

/** Format a signed rate in percentage points with fixed decimals. */
export function formatSignedRate(value: number, digits = 2): string {
  const sign = value > 0 ? "+" : value < 0 ? "-" : "";
  return `${sign}${Math.abs(value).toFixed(digits)}`;
}

/** Plugged-in recurrence line for one year of the Social Security ledger. */
export function formatLedgerEquation(step: LedgerStep): string {
  const netRate = step.incomeRate - step.costRate;
  return (
    `${formatLevelBillions(step.reserveStart)} * ${step.reserveCarryFactor.toFixed(4)} + ` +
    `(${formatSignedRate(netRate, 2)}% * ${formatLevelBillions(step.taxablePayroll)}) * ${step.cashCarryFactor.toFixed(4)} = ` +
    `${formatLevelBillions(step.reserveCarried)} ${formatSignedTerm(step.cashBalanceCarried)} = ` +
    `${formatLevelBillions(step.reserveEnd)}`
  );
}

/** Format a percent rate (re-exported helper for clean formatting). */
export function formatRatePct(rate: number): string {
  return pct(rate, 2);
}
