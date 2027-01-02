// Pure data structures and calculations for the Budget anatomy page (PR 1).
// Components render what this module computes; no numbers are typed in copy.

import { listOf, money, pct } from "./format";
import { alreadyPhrase, resolveCurrentLaw } from "./lawStatus";
import {
  ownRowEvidenceSentence,
  resolveOwnRowTier,
  type OwnRowCredibility,
} from "./scoreparts";
import type { FigureTierKey } from "./tiers";
import type { LawStatus } from "./types";

export type BudgetAnatomySourceFile = {
  file: string;
  repository: string;
  commit: string;
  source_path: string;
  url: string;
  sha256: string;
  fetched: string;
};

export type BudgetAnatomyYear = {
  year: number;
  projected: boolean;
  gdp: number;
  revenue: {
    individual_income: number;
    payroll: number;
    corporate_income: number;
    customs: number;
    other: number;
    total: number;
  };
  offsetting_receipts: number;
  mandatory: {
    social_security: number;
    medicare: number;
    medicaid: number;
    income_security: number;
    veterans_and_federal_retirement: number;
    other: number;
    total_gross: number;
  };
  discretionary: {
    defense: number;
    nondefense: number;
    total: number;
  };
  net_interest: number;
  outlays_total: number;
  deficit: number;
  debt_held_by_public_end: number;
  other_means_of_financing: number | null;
};

export type BudgetAnatomyActualCboReview = {
  title: string;
  date: string;
  url: string;
  revenue_reason: string;
};

export type BudgetAnatomyActual = {
  year: number;
  label: string;
  source: {
    publisher: string;
    record_date: string;
    files: string[];
  };
  revenue: {
    individual_income: number;
    payroll: number;
    corporate_income: number;
    customs: number;
    other: number;
    total: number;
  };
  customs_gross: number;
  customs_refunds: number;
  customs_refunds_prior_year: number;
  outlays: {
    social_security_function: number;
    net_interest_function: number;
    total: number;
  };
  deficit: number;
  cbo_review?: BudgetAnatomyActualCboReview | null;
};

export type BudgetAnatomyTrustFundItem = {
  name: string;
  receipts: number;
  outlays: number;
  surplus: number;
  end_balance: number | null;
};

export type BudgetAnatomyTrustFundsYear = {
  year: number;
  funds: BudgetAnatomyTrustFundItem[];
  all_trust: {
    receipts: number;
    outlays: number;
    surplus: number;
    end_balance: number | null;
  };
  interfund: number;
  trust_net: {
    receipts: number;
    outlays: number;
    surplus: number;
  };
  federal_net: {
    receipts: number;
    outlays: number;
    surplus: number;
  };
  federal_interfund: number;
  unified: {
    receipts: number;
    outlays: number;
    surplus: number;
  };
};

export type BudgetAnatomyTrustFunds = {
  source: {
    publisher: string;
    files: string[];
  };
  first_year: number;
  last_year: number;
  years: BudgetAnatomyTrustFundsYear[];
};

export type BudgetAnatomyTaxExpenditureProvision = {
  line: number;
  name: string;
  footnotes: string[];
  group: string | null;
  value: number;
};

export type BudgetAnatomyTaxExpenditureFunction = {
  name: string;
  te_sum: number;
  provision_count: number;
  outlays: number | null;
  outlays_note: string | null;
  provisions: BudgetAnatomyTaxExpenditureProvision[];
};

export type BudgetAnatomyTaxExpenditures = {
  source: {
    publisher: string;
    title: string;
    table: string;
    year: number;
    file: string;
  };
  outlays_source: {
    publisher: string;
    year: number;
    record_date: string;
    file: string;
  };
  functions: BudgetAnatomyTaxExpenditureFunction[];
};

export type BudgetAnatomyDebtHolderQuarter = {
  quarter: string;
  observation_date: string;
  gross: number;
  held_by_public: number;
  intragovernmental: number;
  federal_reserve: number;
  foreign: number;
  other_domestic_residual: number;
};

export type BudgetAnatomyDebtHolders = BudgetAnatomyDebtHolderQuarter & {
  history?: BudgetAnatomyDebtHolderQuarter[];
};

export type BudgetAnatomyDebtMaturity = {
  record_date: string;
  marketable_held_by_public: {
    bills: number;
    notes: number;
    bonds: number;
    tips: number;
    frns: number;
    total: number;
  };
  total_public_debt: {
    held_by_public: number;
    intragovernmental: number;
    total: number;
  };
};

export type BudgetAnatomyDebtRates = {
  record_date: string;
  bills: number;
  notes: number;
  bonds: number;
  tips: number;
  frns: number;
  total_marketable: number;
  total_interest_bearing: number;
};

export type BudgetAnatomyDebt = {
  holders: BudgetAnatomyDebtHolders;
  maturity: BudgetAnatomyDebtMaturity;
  rates: BudgetAnatomyDebtRates;
  sources: BudgetAnatomySourceFile[];
};

export type BudgetAnatomyFile = {
  schema_version: number;
  source: {
    publisher: string;
    vintage_label: string;
    repository: string;
    commit: string;
    files: BudgetAnatomySourceFile[];
    gdp_note: string;
  };
  first_year: number;
  last_year: number;
  first_projected_year: number;
  years: BudgetAnatomyYear[];
  actuals?: BudgetAnatomyActual[];
  trust_funds?: BudgetAnatomyTrustFunds;
  tax_expenditures?: BudgetAnatomyTaxExpenditures;
  debt?: BudgetAnatomyDebt;
};

export type BudgetUnit = "dollars" | "pct_gdp";

export type BudgetBasis = "baseline" | "actual";

export type BudgetFundView = "unified" | "split";

export type TargetNodeId =
  | "rev_individual_income"
  | "rev_payroll"
  | "rev_corporate_income"
  | "rev_customs"
  | "rev_other"
  | "offsetting_receipts"
  | "mand_social_security"
  | "mand_medicare"
  | "mand_medicaid"
  | "mand_income_security"
  | "mand_veterans_and_federal_retirement"
  | "mand_other"
  | "disc_defense"
  | "disc_nondefense"
  | "net_interest";

export type BudgetNodeId =
  | TargetNodeId
  | "borrowing"
  | "surplus"
  | "mand_other_repayments"
  | "all_other_outlays";

export type PresetTarget = TargetNodeId | "several";

export type BudgetGroupId = "mandatory" | "discretionary" | "net_interest" | "surplus";

export const TARGET_NODE_IDS: readonly TargetNodeId[] = [
  "rev_individual_income",
  "rev_payroll",
  "rev_corporate_income",
  "rev_customs",
  "rev_other",
  "offsetting_receipts",
  "mand_social_security",
  "mand_medicare",
  "mand_medicaid",
  "mand_income_security",
  "mand_veterans_and_federal_retirement",
  "mand_other",
  "disc_defense",
  "disc_nondefense",
  "net_interest",
] as const;

export const NODE_LABELS: Record<BudgetNodeId, string> = {
  rev_individual_income: "Individual income",
  rev_payroll: "Payroll",
  rev_corporate_income: "Corporate income",
  rev_customs: "Customs",
  rev_other: "Other revenue",
  offsetting_receipts: "Offsetting receipts",
  mand_other_repayments: "Other mandatory (net repayments)",
  borrowing: "Borrowing",
  mand_social_security: "Social Security",
  mand_medicare: "Medicare",
  mand_medicaid: "Medicaid",
  mand_income_security: "Income security",
  mand_veterans_and_federal_retirement: "Veterans and federal retirement",
  mand_other: "Other mandatory",
  disc_defense: "Defense",
  disc_nondefense: "Nondefense",
  net_interest: "Net interest",
  surplus: "Surplus (pays down debt)",
  all_other_outlays: "All other outlays",
};

const NODE_OVERLAY_PHRASES: Record<TargetNodeId, string> = {
  rev_individual_income: "individual income tax revenue",
  rev_payroll: "payroll tax revenue",
  rev_corporate_income: "corporate income tax revenue",
  rev_customs: "customs revenue",
  rev_other: "other revenue",
  offsetting_receipts: "offsetting receipts",
  mand_social_security: "Social Security spending",
  mand_medicare: "Medicare spending",
  mand_medicaid: "Medicaid spending",
  mand_income_security: "income security spending",
  mand_veterans_and_federal_retirement: "veterans and federal retirement spending",
  mand_other: "other mandatory spending",
  disc_defense: "defense spending",
  disc_nondefense: "nondefense discretionary spending",
  net_interest: "net interest spending",
};

/** Lower-case line-item phrases used in inline scale-check sentences (PR 4). */
export const NODE_SCALE_PHRASES: Record<TargetNodeId, string> = {
  rev_individual_income: "individual income tax receipts",
  rev_payroll: "payroll tax receipts",
  rev_corporate_income: "corporate income tax receipts",
  rev_customs: "customs receipts",
  rev_other: "other revenue",
  offsetting_receipts: "offsetting receipts",
  mand_social_security: "Social Security outlays",
  mand_medicare: "Medicare outlays",
  mand_medicaid: "Medicaid outlays",
  mand_income_security: "income security outlays",
  mand_veterans_and_federal_retirement: "veterans and federal retirement outlays",
  mand_other: "other mandatory outlays",
  disc_defense: "defense discretionary outlays",
  disc_nondefense: "nondefense discretionary outlays",
  net_interest: "net interest",
};

const LEFT_TARGET_NODES: ReadonlySet<TargetNodeId> = new Set([
  "rev_individual_income",
  "rev_payroll",
  "rev_corporate_income",
  "rev_customs",
  "rev_other",
  "offsetting_receipts",
]);

/**
 * Explicit map from every preset id in site_data/presets/index.json to the
 * single Sankey node it changes, or "several" when a proposal changes more than
 * one line of the budget (then the overlay shades Borrowing only).
 */
export const PRESET_NODE_MAP: Record<string, PresetTarget> = {
  // TCJA and individual income
  "tcja-full-extension": "several", // spans individual income revenue, refundable CTC outlays, and estate tax
  "tcja-extension-no-salt-cap": "several", // spans individual income revenue, refundable CTC outlays, and estate tax
  "tcja-rates-only": "rev_individual_income",
  "top-rate-39-6": "rev_individual_income",
  "millionaire-surtax-5pp": "rev_individual_income",
  "middle-class-rate-cut-2pp": "rev_individual_income",
  "across-the-board-rate-cut-5pp": "rev_individual_income",
  "ultra-millionaire-surtax-3pp": "rev_individual_income",
  "millionaires-surtax-act": "rev_individual_income",
  "working-americans-tax-cut": "rev_individual_income",
  "working-americans-surtax": "rev_individual_income",
  "keep-your-pay-act": "several", // spans individual income revenue and refundable credits
  "top-rate-45": "rev_individual_income",
  "salt-cap-repeal": "rev_individual_income",
  "salt-cap-40k-permanent": "rev_individual_income",
  "salt-deduction-eliminate": "rev_individual_income",
  "mortgage-deduction-eliminate": "rev_individual_income",
  "tips-deduction-permanent": "rev_individual_income",
  "overtime-deduction-permanent": "rev_individual_income",
  "senior-deduction-permanent": "rev_individual_income",
  "car-loan-interest-deduction-permanent": "rev_individual_income",
  "step-up-basis-eliminate": "rev_individual_income",
  "charitable-deduction-cap": "rev_individual_income",
  "amt-extend-tcja-relief": "rev_individual_income",
  "amt-repeal-individual": "rev_individual_income",
  "niit-expand": "rev_individual_income",
  "medicare-surcharge-2pp": "several", // applies to both wages (payroll) and investment income (individual income)
  "cap-employer-health-exclusion": "rev_individual_income", // the limit applies to the income tax only

  // Refundable child and earned income credits
  "ctc-expansion-2021": "several", // splits between individual income tax receipts and refundable income security outlays
  "american-family-act-child-credit": "several", // splits between individual income tax receipts and refundable income security outlays
  "ctc-extension": "several", // splits between individual income tax receipts and refundable income security outlays
  "eitc-childless-expansion": "several", // splits between individual income tax receipts and refundable income security outlays

  // Corporate and international
  "corporate-28pct": "rev_corporate_income",
  "corporate-15pct": "rev_corporate_income",
  "bonus-depreciation-repeal": "several", // corporations pay a little over half of it, and the owners of other businesses the rest
  "stock-buyback-tax-4pct": "rev_other", // an excise tax, which CBO books in Other revenue
  "amt-repeal-corporate": "rev_corporate_income",
  "gilti-reform": "rev_corporate_income",
  "fdii-repeal": "rev_corporate_income",
  "pillar-two-adoption": "rev_corporate_income",
  "international-package": "rev_corporate_income",

  // Estate tax (booked in Other revenue alongside excise and miscellaneous)
  "estate-extend-tcja": "rev_other",
  "estate-exemption-3-5m": "rev_other",
  "estate-repeal": "rev_other",

  // Social Security payroll
  "ss-cap-90pct": "rev_payroll",
  "ss-donut-250k": "rev_payroll",
  "ss-cap-eliminate": "rev_payroll",
  "ss-cover-state-local": "rev_payroll",
  "ss-payroll-rate-13-4": "rev_payroll",
  "ss-chained-cpi-cola": "mand_social_security",
  "ss-retirement-age-68": "mand_social_security",

  // ACA marketplace premium tax credits
  "aca-ptc-extend-enhanced": "several", // splits between refundable other mandatory health outlays and individual income tax
  "aca-ptc-repeal": "several", // splits between refundable other mandatory health outlays and individual income tax

  // IRS enforcement
  "irs-enforcement-ira": "several", // raises collections across multiple tax lines and adds enforcement spending
  "irs-enforcement-double": "several", // raises collections across multiple tax lines and adds enforcement spending
  "irs-enforcement-high-income": "several", // collects across individual, corporate, and estate taxes plus enforcement spending

  // Prescription drugs
  "drug-negotiation-expand": "mand_medicare",
  "drug-reference-pricing": "mand_medicare",
  "insulin-cap-universal": "several", // higher premiums lower both income and payroll tax receipts
  "drug-reform-comprehensive": "several", // Medicare outlays from the negotiation, and the tax lost to the insulin cap

  // Tariffs
  "tariffs-end-added-since-2025": "rev_customs",
  "tariffs-end-60-economies": "rev_customs",
  "tariffs-end-metals": "rev_customs",
  "tariffs-end-vehicles": "rev_customs",
  "tariff-all-imports-2pt": "rev_customs",
  "tariff-universal-10pct": "rev_customs",
  "tariff-china-60pct": "rev_customs",
  "tariff-auto-25pct": "rev_customs",
  "tariff-steel-aluminum-25pct": "rev_customs",
  "tariff-reciprocal": "rev_customs",

  // Climate and energy
  "carbon-tax-50": "rev_other",
  "carbon-tax-25": "rev_other",
  "clean-energy-credits-end": "several", // companies' tax credits, and payments to owners without tax
  "clean-energy-credits-halve": "several", // companies' tax credits, and payments to owners without tax
  "ira-clean-energy-repeal": "several", // spans corporate credits, individual credits, and direct-pay mandatory outlays
  "ev-credit-repeal": "several", // repeals both individual clean-vehicle credit (30D) and commercial credit (45W)
  "ira-clean-energy-extend": "several", // spans corporate credits, individual credits, and direct-pay mandatory outlays
};

export type BudgetNode = {
  id: BudgetNodeId;
  side: "left" | "right";
  label: string;
  /** Positive flow value in billions of dollars. */
  value: number;
  /** Percent of right-hand total flows (0 to 100). */
  share: number;
  /** Percent of fiscal-year GDP. */
  pctGdp: number;
  /** Existing CSS color token from globals.css. */
  color: string;
  hatched?: boolean;
  note?: string;
  group?: BudgetGroupId;
};

export type BudgetGroupSummary = {
  id: BudgetGroupId;
  label: string;
  total: number;
  share: number;
  pctGdp: number;
  nodeIds: BudgetNodeId[];
};

export type YearSankeyModel = {
  year: number;
  projected: boolean;
  basis?: BudgetBasis;
  basisLabel?: string;
  gdp: number;
  isSurplus: boolean;
  hasRepaymentInflow: boolean;
  left: BudgetNode[];
  right: BudgetNode[];
  groups: BudgetGroupSummary[];
  leftTotal: number;
  rightTotal: number;
  outlaysTotal: number;
  revenueTotal: number;
  offsettingReceipts: number;
  deficit: number;
};

export type OverlayBandStyle = "solid" | "dashed" | "hatched";

/**
 * Map a preset's evidence tier to its Sankey overlay band style (PR 6):
 * calibrated ("fitted") -> solid edge;
 * pre-registered or sealed ("out_of_sample", "sealed") -> dashed edge;
 * unfitted reconstruction or no benchmark ("reconstruction", "none", missing) -> hatched fill.
 */
export function overlayBandStyleForTier(
  tier: FigureTierKey | string | null | undefined,
): OverlayBandStyle {
  if (tier === "fitted") return "solid";
  if (tier === "out_of_sample" || tier === "sealed") return "dashed";
  return "hatched";
}

/** Reader-facing phrase naming an overlay band's visual style. */
export function overlayStylePhrase(style: OverlayBandStyle): string {
  if (style === "solid") return "solid edge";
  if (style === "dashed") return "dashed edge";
  return "hatched fill";
}

/** Combine band styles across presets conservatively (hatched > dashed > solid). */
function combinedBandStyle(styles: readonly OverlayBandStyle[]): OverlayBandStyle {
  if (styles.includes("hatched")) return "hatched";
  if (styles.includes("dashed")) return "dashed";
  return "solid";
}

export type PresetOverlayCredibility = OwnRowCredibility;

export type PresetOverlayInput = {
  id: string;
  name: string;
  /** Conventional deficit effect by fiscal year, billions (+ increases deficit). */
  years: { year: number; effect: number }[];
  /** Minimal benchmark credibility fields from the preset export (PR 6). */
  credibility?: PresetOverlayCredibility | null;
  /** The preset's legal status, so Budget can read a pre-2025-law preset against current law. */
  status?: LawStatus | null;
};

export type OverlayBand = {
  nodeId: BudgetNodeId;
  /** Signed change to that node's flow height (+ expands, - shrinks). */
  delta: number;
  /** Magnitude of the band in billions of dollars. */
  absValue: number;
  /** Evidence-tier visual style on the Sankey. */
  style: OverlayBandStyle;
  /** Benchmark tier key backing the visual style. */
  tierKey: FigureTierKey;
  /** Preset id when this band belongs to one preset; null for a multi-preset balance sum. */
  presetId: string | null;
  /** Human-readable label for SVG tooltips. */
  label: string;
};

export type OverlayPresetSummary = {
  id: string;
  name: string;
  target: PresetTarget;
  tierKey: FigureTierKey;
  style: OverlayBandStyle;
  /** Whether the selected year is inside this preset's scored window. */
  inWindow: boolean;
  /** Conventional deficit effect in the selected year ($ billions), or null if outside window. */
  effect: number | null;
  /** Signed effect formatted in the active unit for display, or null if outside window. */
  effectText: string | null;
  firstYear: number | null;
  lastYear: number | null;
  /** Tier label and row's own error sentence, worded via scoreparts. */
  evidenceSentence: string;
  /** Plain-language band style phrase ("solid edge", "dashed edge", or "hatched fill"). */
  stylePhrase: string;
  /** Status note when outside the selected year's window, or null when in window. */
  outsideWindowNote: string | null;
};

export type OverlayResult =
  | { status: "none" }
  | {
      status: "outside_window";
      presetId: string;
      presetName: string;
      presetIds: string[];
      firstYear: number;
      lastYear: number;
      message: string;
      evidenceLine: string | null;
      items: OverlayPresetSummary[];
    }
  | {
      status: "active";
      presetId: string;
      presetName: string;
      presetIds: string[];
      year: number;
      target: PresetTarget;
      effect: number;
      nodeBands: OverlayBand[];
      message: string;
      /** Standalone-sum note shown when combining multiple in-window presets, or null. */
      packageNote: string | null;
      /** Single-preset evidence sentence (tier label and own-row error), or null when listed per preset. */
      evidenceLine: string | null;
      /** Per-preset breakdown (evidence tier, year effect, or "not in this year's overlay"). */
      items: OverlayPresetSummary[];
    };

export function toPctGdp(billions: number, gdp: number): number {
  if (gdp <= 0) return 0;
  return (billions / gdp) * 100;
}

/** Unsigned level formatter using web/lib/format.ts helpers. */
export function formatBudgetDollars(billions: number, opts: { trillions?: boolean } = {}): string {
  return money(billions, opts).replace(/^\+/, "");
}

export function formatBudgetValue(
  billions: number,
  gdp: number,
  unit: BudgetUnit,
  opts: { trillions?: boolean; includeGdpSuffix?: boolean } = {},
): string {
  if (unit === "pct_gdp") {
    const base = pct(toPctGdp(billions, gdp), 1);
    return opts.includeGdpSuffix ? `${base} of GDP` : base;
  }
  return formatBudgetDollars(billions, { trillions: opts.trillions ?? true });
}

export function formatShare(share: number): string {
  return pct(share, 1);
}


export type SankeyLedgerTerm = { label: string; billions: number; pctGdp: number };

export type SankeyLedger = {
  /** Left-side inflows collapsed into headline terms (revenues first). */
  terms: SankeyLedgerTerm[];
  /** Sum of the terms, equal to the flows into programs on the right. */
  total: SankeyLedgerTerm;
  /** CBO's headline outlays, net of offsetting receipts, when offsetting receipts are shown. */
  netOutlays: SankeyLedgerTerm | null;
};

/**
 * Collapse the Sankey's left side into the budget identity a reader looks for:
 * revenues (CBO's headline total) plus the non-revenue inflows, summing to the
 * flows drawn into programs. Net outlays are reported beside it whenever an
 * offsetting-receipts inflow is drawn, so CBO's headline figure is visible.
 */
export function buildSankeyLedger(model: YearSankeyModel): SankeyLedger {
  const term = (label: string, billions: number): SankeyLedgerTerm => ({
    label,
    billions,
    pctGdp: toPctGdp(billions, model.gdp),
  });
  const revenueNodes = model.left.filter((node) => node.id.startsWith("rev_"));
  const revenues = revenueNodes.reduce((sum, node) => sum + node.value, 0);
  const terms: SankeyLedgerTerm[] = [];
  if (revenueNodes.length > 0) terms.push(term("Revenues", revenues));
  for (const node of model.left) {
    if (!node.id.startsWith("rev_")) terms.push(term(node.label, node.value));
  }
  const hasOffsetting = model.left.some((node) => node.id === "offsetting_receipts");
  return {
    terms,
    total: term("Total flows", model.leftTotal),
    netOutlays: hasOffsetting ? term("Outlays net of offsetting receipts", model.outlaysTotal) : null,
  };
}

/**
 * One-line note shown when a closed fiscal year is displayed on the projection
 * basis: the projection is the deliberate default (it matches the scoring
 * window), and the actual figures are one toggle away.
 */
export function closedYearProjectionNote(
  actual: BudgetAnatomyActual,
  projectionLabel: string,
): string {
  const deficit = formatBudgetDollars(actual.deficit, { trillions: true });
  const customs = formatBudgetDollars(actual.revenue.customs, { trillions: true });
  return (
    `FY${actual.year} has ended, and Treasury reports a ${deficit} deficit and ${customs} of customs receipts after refunds. ` +
    `The chart shows CBO's ${projectionLabel} for the year, to match the years that the scores cover. ` +
    `Switch Basis to see the actual figures.`
  );
}

export type PresetPickerGroup = { label: string; options: { id: string; name: string }[] };

/**
 * Group the scored presets by the part of the budget they change, for the
 * "draw a proposal on this budget" picker. Single-node presets are grouped
 * under that node's label in Sankey order; the rest go last.
 */
export function presetPickerGroups(presets: { id: string; name: string }[]): PresetPickerGroup[] {
  const order = Object.keys(NODE_LABELS) as BudgetNodeId[];
  const buckets = new Map<string, { id: string; name: string }[]>();
  for (const item of presets) {
    const target = PRESET_NODE_MAP[item.id] ?? "several";
    const key = target === "several" ? "several" : target;
    const list = buckets.get(key) ?? [];
    list.push({ id: item.id, name: item.name });
    buckets.set(key, list);
  }
  const groups: PresetPickerGroup[] = [];
  for (const nodeId of order) {
    const list = buckets.get(nodeId);
    if (list) groups.push({ label: NODE_LABELS[nodeId], options: [...list].sort((a, b) => a.name.localeCompare(b.name)) });
  }
  const several = buckets.get("several");
  if (several) {
    groups.push({
      label: "Several parts of the budget",
      options: [...several].sort((a, b) => a.name.localeCompare(b.name)),
    });
  }
  return groups;
}

const ZERO_EPSILON = 1e-6;

/**
 * Build the balanced left and right Sankey node lists for one fiscal year.
 *
 * Zero-value nodes (such as Medicare before FY1967) are dropped.
 * In surplus years (deficit < 0), Borrowing is omitted and a Surplus node
 * appears at the bottom of the right side.
 * If other mandatory outlays are negative (e.g. FY2010 TARP repayments), the
 * net repayment moves to the left side as a positive inflow so every ribbon
 * has positive thickness and both sides still balance.
 */
export function buildYearSankey(row: BudgetAnatomyYear): YearSankeyModel {
  const isSurplus = row.deficit < -ZERO_EPSILON;
  const hasRepaymentInflow = row.mandatory.other < -ZERO_EPSILON;

  const rawLeft: Omit<BudgetNode, "share" | "pctGdp">[] = [
    { id: "rev_individual_income", side: "left", label: NODE_LABELS.rev_individual_income, value: row.revenue.individual_income, color: "var(--s1)" },
    { id: "rev_payroll", side: "left", label: NODE_LABELS.rev_payroll, value: row.revenue.payroll, color: "var(--s4)" },
    { id: "rev_corporate_income", side: "left", label: NODE_LABELS.rev_corporate_income, value: row.revenue.corporate_income, color: "var(--s3)" },
    { id: "rev_customs", side: "left", label: NODE_LABELS.rev_customs, value: row.revenue.customs, color: "var(--s5)" },
    { id: "rev_other", side: "left", label: NODE_LABELS.rev_other, value: row.revenue.other, color: "var(--s6)" },
    {
      id: "offsetting_receipts",
      side: "left",
      label: NODE_LABELS.offsetting_receipts,
      value: row.offsetting_receipts,
      color: "var(--muted)",
      note: "mostly Medicare premiums, which CBO subtracts from mandatory spending",
    },
  ];

  if (hasRepaymentInflow) {
    rawLeft.push({
      id: "mand_other_repayments",
      side: "left",
      label: NODE_LABELS.mand_other_repayments,
      value: -row.mandatory.other,
      color: "var(--muted)",
      note: "repayments to the government exceeded other mandatory outlays in this year",
    });
  }

  if (row.deficit > ZERO_EPSILON) {
    rawLeft.push({
      id: "borrowing",
      side: "left",
      label: NODE_LABELS.borrowing,
      value: row.deficit,
      color: "var(--adds)",
      hatched: true,
    });
  }

  const rawRight: Omit<BudgetNode, "share" | "pctGdp">[] = [
    { id: "mand_social_security", side: "right", group: "mandatory", label: NODE_LABELS.mand_social_security, value: row.mandatory.social_security, color: "var(--s1)" },
    { id: "mand_medicare", side: "right", group: "mandatory", label: NODE_LABELS.mand_medicare, value: row.mandatory.medicare, color: "var(--s4)" },
    { id: "mand_medicaid", side: "right", group: "mandatory", label: NODE_LABELS.mand_medicaid, value: row.mandatory.medicaid, color: "var(--s3)" },
    { id: "mand_income_security", side: "right", group: "mandatory", label: NODE_LABELS.mand_income_security, value: row.mandatory.income_security, color: "var(--s5)" },
    {
      id: "mand_veterans_and_federal_retirement",
      side: "right",
      group: "mandatory",
      label: NODE_LABELS.mand_veterans_and_federal_retirement,
      value: row.mandatory.veterans_and_federal_retirement,
      color: "var(--s6)",
    },
  ];

  if (row.mandatory.other > ZERO_EPSILON) {
    rawRight.push({
      id: "mand_other",
      side: "right",
      group: "mandatory",
      label: NODE_LABELS.mand_other,
      value: row.mandatory.other,
      color: "var(--muted)",
      note: "includes health programs other than Medicare and Medicaid",
    });
  }

  rawRight.push(
    { id: "disc_defense", side: "right", group: "discretionary", label: NODE_LABELS.disc_defense, value: row.discretionary.defense, color: "var(--s1)" },
    { id: "disc_nondefense", side: "right", group: "discretionary", label: NODE_LABELS.disc_nondefense, value: row.discretionary.nondefense, color: "var(--s4)" },
    {
      id: "net_interest",
      side: "right",
      group: "net_interest",
      label: NODE_LABELS.net_interest,
      value: row.net_interest,
      color: "var(--adds)",
      note: "interest on debt held by the public, net of interest the government earns",
    },
  );

  if (isSurplus) {
    rawRight.push({
      id: "surplus",
      side: "right",
      group: "surplus",
      label: NODE_LABELS.surplus,
      value: -row.deficit,
      color: "var(--good)",
    });
  }

  const keptLeft = rawLeft.filter((node) => node.value > ZERO_EPSILON);
  const keptRight = rawRight.filter((node) => node.value > ZERO_EPSILON);

  const leftTotal = keptLeft.reduce((sum, node) => sum + node.value, 0);
  const rightTotal = keptRight.reduce((sum, node) => sum + node.value, 0);
  const denom = rightTotal > 0 ? rightTotal : 1;

  const left: BudgetNode[] = keptLeft.map((node) => ({
    ...node,
    share: (node.value / denom) * 100,
    pctGdp: toPctGdp(node.value, row.gdp),
  }));

  const right: BudgetNode[] = keptRight.map((node) => ({
    ...node,
    share: (node.value / denom) * 100,
    pctGdp: toPctGdp(node.value, row.gdp),
  }));

  const groupDefs: { id: BudgetGroupId; label: string }[] = [
    { id: "mandatory", label: "Mandatory" },
    { id: "discretionary", label: "Discretionary" },
    { id: "net_interest", label: "Net interest" },
  ];
  if (isSurplus) {
    groupDefs.push({ id: "surplus", label: "Surplus" });
  }

  const groups: BudgetGroupSummary[] = groupDefs
    .map((def) => {
      const members = right.filter((node) => node.group === def.id);
      const total = members.reduce((sum, node) => sum + node.value, 0);
      return {
        id: def.id,
        label: def.label,
        total,
        share: (total / denom) * 100,
        pctGdp: toPctGdp(total, row.gdp),
        nodeIds: members.map((node) => node.id),
      };
    })
    .filter((group) => group.nodeIds.length > 0);

  return {
    year: row.year,
    projected: row.projected,
    basis: "baseline",
    gdp: row.gdp,
    isSurplus,
    hasRepaymentInflow,
    left,
    right,
    groups,
    leftTotal,
    rightTotal,
    outlaysTotal: row.outlays_total,
    revenueTotal: row.revenue.total,
    offsettingReceipts: row.offsetting_receipts,
    deficit: row.deficit,
  };
}

/**
 * Build the projection basis label from the data file's vintage label,
 * e.g. "CBO, February 2026" -> "February 2026 projection".
 */
export function projectionBasisLabel(vintageLabel: string): string {
  const cleaned = vintageLabel.replace(/^CBO,?\s*/i, "").trim();
  return cleaned ? `${cleaned} projection` : `${vintageLabel} projection`;
}

/**
 * Build the balanced left and right Sankey node lists on the Treasury MTS
 * actual basis for a projected year.
 *
 * MTS outlays are reported net of offsetting receipts, so no offsetting
 * receipts node and no mandatory/discretionary group brackets appear. Both
 * sides sum to actual net outlays; percent-of-GDP shares use the same year's
 * projected nominal GDP from the baseline row.
 */
export function buildActualSankey(
  row: BudgetAnatomyYear,
  actual: BudgetAnatomyActual,
): YearSankeyModel {
  const isSurplus = actual.deficit < -ZERO_EPSILON;
  const allOtherOutlays =
    actual.outlays.total -
    actual.outlays.social_security_function -
    actual.outlays.net_interest_function;

  const rawLeft: Omit<BudgetNode, "share" | "pctGdp">[] = [
    {
      id: "rev_individual_income",
      side: "left",
      label: NODE_LABELS.rev_individual_income,
      value: actual.revenue.individual_income,
      color: "var(--s1)",
    },
    {
      id: "rev_payroll",
      side: "left",
      label: NODE_LABELS.rev_payroll,
      value: actual.revenue.payroll,
      color: "var(--s4)",
    },
    {
      id: "rev_corporate_income",
      side: "left",
      label: NODE_LABELS.rev_corporate_income,
      value: actual.revenue.corporate_income,
      color: "var(--s3)",
    },
    {
      id: "rev_customs",
      side: "left",
      label: NODE_LABELS.rev_customs,
      value: actual.revenue.customs,
      color: "var(--s5)",
    },
    {
      id: "rev_other",
      side: "left",
      label: NODE_LABELS.rev_other,
      value: actual.revenue.other,
      color: "var(--s6)",
    },
  ];

  if (actual.deficit > ZERO_EPSILON) {
    rawLeft.push({
      id: "borrowing",
      side: "left",
      label: NODE_LABELS.borrowing,
      value: actual.deficit,
      color: "var(--adds)",
      hatched: true,
    });
  }

  const rawRight: Omit<BudgetNode, "share" | "pctGdp">[] = [
    {
      id: "mand_social_security",
      side: "right",
      label: `${NODE_LABELS.mand_social_security} (function basis)`,
      value: actual.outlays.social_security_function,
      color: "var(--s1)",
    },
    {
      id: "net_interest",
      side: "right",
      label: `${NODE_LABELS.net_interest} (function basis)`,
      value: actual.outlays.net_interest_function,
      color: "var(--adds)",
    },
    {
      id: "all_other_outlays",
      side: "right",
      label: NODE_LABELS.all_other_outlays,
      value: allOtherOutlays,
      color: "var(--muted)",
    },
  ];

  if (isSurplus) {
    rawRight.push({
      id: "surplus",
      side: "right",
      label: NODE_LABELS.surplus,
      value: -actual.deficit,
      color: "var(--good)",
    });
  }

  const keptLeft = rawLeft.filter((node) => node.value > ZERO_EPSILON);
  const keptRight = rawRight.filter((node) => node.value > ZERO_EPSILON);

  const leftTotal = keptLeft.reduce((sum, node) => sum + node.value, 0);
  const rightTotal = keptRight.reduce((sum, node) => sum + node.value, 0);
  const denom = rightTotal > 0 ? rightTotal : 1;

  const left: BudgetNode[] = keptLeft.map((node) => ({
    ...node,
    share: (node.value / denom) * 100,
    pctGdp: toPctGdp(node.value, row.gdp),
  }));

  const right: BudgetNode[] = keptRight.map((node) => ({
    ...node,
    share: (node.value / denom) * 100,
    pctGdp: toPctGdp(node.value, row.gdp),
  }));

  return {
    year: actual.year,
    projected: false,
    basis: "actual",
    basisLabel: actual.label,
    gdp: row.gdp,
    isSurplus,
    hasRepaymentInflow: false,
    left,
    right,
    groups: [],
    leftTotal,
    rightTotal,
    outlaysTotal: actual.outlays.total,
    revenueTotal: actual.revenue.total,
    offsettingReceipts: 0,
    deficit: actual.deficit,
  };
}

export const NO_COMPARABLE_ACTUAL_TEXT = "No comparable actual yet";

export type ActualComparisonRowId =
  | "rev_individual_income"
  | "rev_payroll"
  | "rev_corporate_income"
  | "rev_customs"
  | "rev_other"
  | "rev_total"
  | "mand_social_security"
  | "net_interest"
  | "mand_medicare"
  | "mand_medicaid"
  | "mand_income_security"
  | "mand_veterans_and_federal_retirement"
  | "mand_other"
  | "disc_defense"
  | "disc_nondefense"
  | "outlays_total"
  | "deficit";

export type ActualComparisonRow = {
  id: ActualComparisonRowId;
  label: string;
  basisNote?: string;
  isTotal?: boolean;
  projected: number;
  actual: number | null;
  difference: number | null;
};

export type ActualGapCboReview = {
  title: string;
  date: string;
  url: string;
  revenueReason: string;
  text: string;
};

export type ActualGapSentences = {
  revenue: string;
  customsRefunds: string;
  cboReview: ActualGapCboReview | null;
  outlaysAndDeficit: string;
};

export type ActualComparisonModel = {
  year: number;
  gdp: number;
  projectionLabel: string;
  actualLabel: string;
  rows: ActualComparisonRow[];
  gaps: ActualGapSentences;
};

function makeComparisonRow(
  id: ActualComparisonRowId,
  label: string,
  projected: number,
  actual: number | null,
  opts: { basisNote?: string; isTotal?: boolean } = {},
): ActualComparisonRow {
  return {
    id,
    label,
    basisNote: opts.basisNote,
    isTotal: opts.isTotal,
    projected,
    actual,
    difference: actual === null ? null : actual - projected,
  };
}

/**
 * Build the ordered projected-vs-actual comparison rows for one fiscal year.
 * Projection values come from the same year row the baseline Sankey uses.
 */
export function buildActualComparisonRows(
  row: BudgetAnatomyYear,
  actual: BudgetAnatomyActual,
): ActualComparisonRow[] {
  return [
    makeComparisonRow(
      "rev_individual_income",
      NODE_LABELS.rev_individual_income,
      row.revenue.individual_income,
      actual.revenue.individual_income,
    ),
    makeComparisonRow("rev_payroll", NODE_LABELS.rev_payroll, row.revenue.payroll, actual.revenue.payroll),
    makeComparisonRow(
      "rev_corporate_income",
      NODE_LABELS.rev_corporate_income,
      row.revenue.corporate_income,
      actual.revenue.corporate_income,
    ),
    makeComparisonRow("rev_customs", NODE_LABELS.rev_customs, row.revenue.customs, actual.revenue.customs),
    makeComparisonRow("rev_other", NODE_LABELS.rev_other, row.revenue.other, actual.revenue.other),
    makeComparisonRow("rev_total", "Total revenue", row.revenue.total, actual.revenue.total, {
      isTotal: true,
    }),
    makeComparisonRow(
      "mand_social_security",
      NODE_LABELS.mand_social_security,
      row.mandatory.social_security,
      actual.outlays.social_security_function,
      { basisNote: "function basis" },
    ),
    makeComparisonRow("net_interest", NODE_LABELS.net_interest, row.net_interest, actual.outlays.net_interest_function, {
      basisNote: "function basis",
    }),
    makeComparisonRow("mand_medicare", NODE_LABELS.mand_medicare, row.mandatory.medicare, null),
    makeComparisonRow("mand_medicaid", NODE_LABELS.mand_medicaid, row.mandatory.medicaid, null),
    makeComparisonRow("mand_income_security", NODE_LABELS.mand_income_security, row.mandatory.income_security, null),
    makeComparisonRow(
      "mand_veterans_and_federal_retirement",
      NODE_LABELS.mand_veterans_and_federal_retirement,
      row.mandatory.veterans_and_federal_retirement,
      null,
    ),
    makeComparisonRow("mand_other", NODE_LABELS.mand_other, row.mandatory.other, null),
    makeComparisonRow("disc_defense", NODE_LABELS.disc_defense, row.discretionary.defense, null),
    makeComparisonRow("disc_nondefense", NODE_LABELS.disc_nondefense, row.discretionary.nondefense, null),
    makeComparisonRow("outlays_total", "Total outlays", row.outlays_total, actual.outlays.total, {
      isTotal: true,
    }),
    makeComparisonRow("deficit", "Deficit", row.deficit, actual.deficit, { isTotal: true }),
  ];
}

function formatGapDollarAmount(absBillions: number): string {
  return formatBudgetDollars(absBillions, { trillions: true });
}

function relativeGapClause(diff: number, subject: string, verb: string, target: string): string {
  const rounded = Math.round(diff * 10) / 10;
  if (rounded === 0) {
    return `${subject} matched ${target}`;
  }
  const direction = rounded < 0 ? "below" : "above";
  return `${subject} ${verb} ${formatGapDollarAmount(Math.abs(diff))} ${direction} ${target}`;
}

function trailingGapClause(diff: number, subject: string, target: string): string {
  const rounded = Math.round(diff * 10) / 10;
  if (rounded === 0) {
    return `${subject} matched ${target}`;
  }
  const direction = rounded < 0 ? "below" : "above";
  return `${subject} ${formatGapDollarAmount(Math.abs(diff))} ${direction} ${target}`;
}

/**
 * Compute the data-driven projected-vs-actual gap sentences for the actual basis.
 * All numbers and the projection vintage label are derived from the data file.
 */
export function buildActualGapSentences(
  row: BudgetAnatomyYear,
  actual: BudgetAnatomyActual,
  vintageLabel: string,
): ActualGapSentences {
  const projectionLabel = projectionBasisLabel(vintageLabel);
  const revDiff = actual.revenue.total - row.revenue.total;
  const customsDiff = actual.revenue.customs - row.revenue.customs;
  const indivDiff = actual.revenue.individual_income - row.revenue.individual_income;
  const outlaysDiff = actual.outlays.total - row.outlays_total;
  const deficitDiff = actual.deficit - row.deficit;

  const revenueLead = relativeGapClause(revDiff, "Revenue", "came in", `the ${projectionLabel}`);
  const customsClause = relativeGapClause(customsDiff, "Customs duties", "were", "it");
  const indivClause = trailingGapClause(indivDiff, "individual income taxes", "it");
  const revenue = `${revenueLead}. ${customsClause} and ${indivClause}.`;

  const customsRefunds = `Treasury's statement shows ${formatGapDollarAmount(actual.customs_refunds)} of customs refunds in FY${actual.year}, against ${formatGapDollarAmount(actual.customs_refunds_prior_year)} in FY${actual.year - 1}. It does not say which tariffs the refunds repaid.`;

  const cboReview: ActualGapCboReview | null =
    actual.revenue.total < row.revenue.total && actual.cbo_review
      ? {
          title: actual.cbo_review.title,
          date: actual.cbo_review.date,
          url: actual.cbo_review.url,
          revenueReason: actual.cbo_review.revenue_reason,
          text: `CBO's ${actual.cbo_review.title} (${actual.cbo_review.date}) attributes the revenue shortfall to ${actual.cbo_review.revenue_reason}.`,
        }
      : null;

  const outlaysClause = relativeGapClause(outlaysDiff, "Outlays", "came in", "the projection");
  const deficitClause = trailingGapClause(deficitDiff, "the deficit", "it");
  const outlaysAndDeficit = `${outlaysClause} and ${deficitClause}.`;

  return {
    revenue,
    customsRefunds,
    cboReview,
    outlaysAndDeficit,
  };
}

/** Build the complete projected-vs-actual comparison model (rows + gap sentences). */
export function buildActualComparison(
  row: BudgetAnatomyYear,
  actual: BudgetAnatomyActual,
  vintageLabel: string,
): ActualComparisonModel {
  return {
    year: actual.year,
    gdp: row.gdp,
    projectionLabel: projectionBasisLabel(vintageLabel),
    actualLabel: actual.label,
    rows: buildActualComparisonRows(row, actual),
    gaps: buildActualGapSentences(row, actual, vintageLabel),
  };
}

/** Format a comparison table level cell in the active unit ($ billions or % of GDP). */
export function formatComparisonLevel(billions: number, gdp: number, unit: BudgetUnit): string {
  if (unit === "pct_gdp") {
    return pct(toPctGdp(billions, gdp), 1);
  }
  return formatBudgetDollars(billions);
}

/** Format a signed actual-minus-projection difference cell in the active unit. */
export function formatComparisonDiff(
  diffBillions: number | null,
  gdp: number,
  unit: BudgetUnit,
): string {
  if (diffBillions === null) return "";
  if (unit === "pct_gdp") {
    const rawPts = toPctGdp(diffBillions, gdp);
    const rounded = Math.round(rawPts * 10) / 10;
    const clean = Object.is(rounded, -0) ? 0 : rounded;
    const sign = clean > 0 ? "+" : clean < 0 ? "-" : "";
    return `${sign}${Math.abs(clean).toFixed(1)} pp`;
  }
  const rounded = Math.round(diffBillions * 10) / 10;
  const clean = Object.is(rounded, -0) ? 0 : rounded;
  if (clean === 0) return "$0.0B";
  return money(clean);
}

function formatSignedOverlayEffect(effect: number, gdp: number, unit: BudgetUnit): string {
  if (Math.abs(effect) < 0.05) {
    return unit === "pct_gdp" ? "0.0% of GDP" : "$0.0B";
  }
  const sign = effect > 0 ? "+" : "-";
  if (unit === "pct_gdp") {
    return `${sign}${pct(toPctGdp(Math.abs(effect), gdp), 1)} of GDP`;
  }
  return `${sign}${formatBudgetDollars(Math.abs(effect), { trillions: true })}`;
}

/**
 * Compute the translucent policy delta bands and caption sentences for one or
 * more selected preset overlays on the active fiscal year.
 */
export function computeOverlay(
  model: YearSankeyModel,
  presetsInput: PresetOverlayInput | readonly PresetOverlayInput[] | null,
  unit: BudgetUnit,
): OverlayResult {
  const list: PresetOverlayInput[] =
    presetsInput === null
      ? []
      : "id" in presetsInput
        ? [presetsInput]
        : [...presetsInput];

  if (list.length === 0) {
    return { status: "none" };
  }
  if (list.length === 1 && list[0].years.length === 0) {
    return { status: "none" };
  }

  const summaries: OverlayPresetSummary[] = list.map((preset) => {
    const tierKey = resolveOwnRowTier(preset.credibility);
    const style = overlayBandStyleForTier(tierKey);
    const evidenceSentence = ownRowEvidenceSentence(preset.credibility);
    const target: PresetTarget = PRESET_NODE_MAP[preset.id] ?? "several";
    const sortedYears = [...preset.years].sort((a, b) => a.year - b.year);
    const firstYear = sortedYears.length > 0 ? sortedYears[0].year : null;
    const lastYear = sortedYears.length > 0 ? sortedYears[sortedYears.length - 1].year : null;
    const hit = sortedYears.find((row) => row.year === model.year);

    if (!hit) {
      const outsideWindowNote =
        firstYear !== null && lastYear !== null
          ? `not in this year's overlay (score covers FY${firstYear}-FY${lastYear})`
          : "not in this year's overlay";
      return {
        id: preset.id,
        name: preset.name,
        target,
        tierKey,
        style,
        inWindow: false,
        effect: null,
        effectText: null,
        firstYear,
        lastYear,
        evidenceSentence,
        stylePhrase: overlayStylePhrase(style),
        outsideWindowNote,
      };
    }

    return {
      id: preset.id,
      name: preset.name,
      target,
      tierKey,
      style,
      inWindow: true,
      effect: hit.effect,
      effectText: formatSignedOverlayEffect(hit.effect, model.gdp, unit),
      firstYear,
      lastYear,
      evidenceSentence,
      stylePhrase: overlayStylePhrase(style),
      outsideWindowNote: null,
    };
  });

  const presetIds = summaries.map((item) => item.id);
  const inWindowItems = summaries.filter((item) => item.inWindow);

  if (inWindowItems.length === 0) {
    const firstYears = summaries
      .map((item) => item.firstYear)
      .filter((yr): yr is number => yr !== null);
    const lastYears = summaries
      .map((item) => item.lastYear)
      .filter((yr): yr is number => yr !== null);
    if (firstYears.length === 0 || lastYears.length === 0) {
      return { status: "none" };
    }
    const firstYear = Math.min(...firstYears);
    const lastYear = Math.max(...lastYears);

    if (summaries.length === 1) {
      const only = summaries[0];
      return {
        status: "outside_window",
        presetId: only.id,
        presetName: only.name,
        presetIds,
        firstYear,
        lastYear,
        message: `This proposal's score covers FY${firstYear}-FY${lastYear}.`,
        evidenceLine: only.evidenceSentence,
        items: summaries,
      };
    }

    return {
      status: "outside_window",
      presetId: summaries[0].id,
      presetName: `${summaries.length} proposals`,
      presetIds,
      firstYear,
      lastYear,
      message: `None of these ${summaries.length} proposals have a scored effect in FY${model.year}.`,
      evidenceLine: null,
      items: summaries,
    };
  }

  const presentNodes = new Set<BudgetNodeId>([
    ...model.left.map((node) => node.id),
    ...model.right.map((node) => node.id),
  ]);
  const balanceNodeId: BudgetNodeId = model.isSurplus ? "surplus" : "borrowing";
  const shadedBalanceName = model.isSurplus ? "the surplus" : "borrowing";

  // Single-preset path (preserves exact PR 1 caption phrasing while adding tier style and evidence line).
  if (summaries.length === 1) {
    const only = inWindowItems[0];
    const effect = only.effect!;
    const absEffect = Math.abs(effect);

    if (absEffect < 0.05) {
      return {
        status: "active",
        presetId: only.id,
        presetName: only.name,
        presetIds,
        year: model.year,
        target: only.target,
        effect,
        nodeBands: [],
        message: `${only.name} has no conventional deficit effect in FY${model.year}.`,
        packageNote: null,
        evidenceLine: only.evidenceSentence,
        items: summaries,
      };
    }

    const amountText = formatBudgetValue(absEffect, model.gdp, unit, {
      trillions: true,
      includeGdpSuffix: true,
    });
    const balanceDelta = model.isSurplus ? -effect : effect;
    const balanceVerb = model.isSurplus
      ? effect > 0
        ? "lowers the surplus"
        : "raises the surplus"
      : effect > 0
        ? "raises borrowing"
        : "lowers borrowing";

    const nodeBands: OverlayBand[] = [
      {
        nodeId: balanceNodeId,
        delta: balanceDelta,
        absValue: absEffect,
        style: only.style,
        tierKey: only.tierKey,
        presetId: only.id,
        label: only.name,
      },
    ];

    if (only.target === "several") {
      return {
        status: "active",
        presetId: only.id,
        presetName: only.name,
        presetIds,
        year: model.year,
        target: only.target,
        effect,
        nodeBands,
        message: `${only.name} ${balanceVerb} by ${amountText} in FY${model.year}. Only ${shadedBalanceName} is shaded because this proposal changes more than one line of the budget.`,
        packageNote: null,
        evidenceLine: only.evidenceSentence,
        items: summaries,
      };
    }

    const isLeftTarget = LEFT_TARGET_NODES.has(only.target);
    const targetDelta = isLeftTarget ? -effect : effect;
    if (presentNodes.has(only.target)) {
      nodeBands.unshift({
        nodeId: only.target,
        delta: targetDelta,
        absValue: absEffect,
        style: only.style,
        tierKey: only.tierKey,
        presetId: only.id,
        label: only.name,
      });
    }

    const targetVerb = targetDelta > 0 ? "raising" : "lowering";
    const targetPhrase = NODE_OVERLAY_PHRASES[only.target];

    return {
      status: "active",
      presetId: only.id,
      presetName: only.name,
      presetIds,
      year: model.year,
      target: only.target,
      effect,
      nodeBands,
      message: `${only.name} ${balanceVerb} by ${amountText} in FY${model.year}, ${targetVerb} ${targetPhrase} by the same amount.`,
      packageNote: null,
      evidenceLine: only.evidenceSentence,
      items: summaries,
    };
  }

  // Multi-preset path: each in-window preset lands on its own target node (bands stack),
  // and the borrowing (or surplus) change is the sum.
  const nodeBands: OverlayBand[] = [];
  let totalEffect = 0;
  const activeStyles: OverlayBandStyle[] = [];
  let hasSeveralTarget = false;
  let allSeveralTargets = true;

  for (const item of inWindowItems) {
    const eff = item.effect!;
    totalEffect += eff;
    const absEff = Math.abs(eff);
    if (absEff < 0.05) continue;

    activeStyles.push(item.style);
    if (item.target === "several") {
      hasSeveralTarget = true;
    } else {
      allSeveralTargets = false;
      const isLeftTarget = LEFT_TARGET_NODES.has(item.target);
      const targetDelta = isLeftTarget ? -eff : eff;
      if (presentNodes.has(item.target)) {
        nodeBands.push({
          nodeId: item.target,
          delta: targetDelta,
          absValue: absEff,
          style: item.style,
          tierKey: item.tierKey,
          presetId: item.id,
          label: item.name,
        });
      }
    }
  }

  const absTotal = Math.abs(totalEffect);
  if (absTotal >= 0.05) {
    const balanceDelta = model.isSurplus ? -totalEffect : totalEffect;
    const sumStyle = combinedBandStyle(
      activeStyles.length > 0 ? activeStyles : inWindowItems.map((item) => item.style),
    );
    const sumTierKey: FigureTierKey =
      inWindowItems.length === 1
        ? inWindowItems[0].tierKey
        : sumStyle === "solid"
          ? "fitted"
          : sumStyle === "dashed"
            ? "out_of_sample"
            : "none";
    nodeBands.push({
      nodeId: balanceNodeId,
      delta: balanceDelta,
      absValue: absTotal,
      style: sumStyle,
      tierKey: sumTierKey,
      presetId: inWindowItems.length === 1 ? inWindowItems[0].id : null,
      label:
        inWindowItems.length === 1
          ? inWindowItems[0].name
          : `${inWindowItems.length} proposals combined`,
    });
  }

  const countInOverlay = inWindowItems.length;
  let message: string;
  if (countInOverlay === 1) {
    const only = inWindowItems[0];
    if (absTotal < 0.05) {
      message = `${only.name} has no conventional deficit effect in FY${model.year}.`;
    } else {
      const amountText = formatBudgetValue(absTotal, model.gdp, unit, {
        trillions: true,
        includeGdpSuffix: true,
      });
      const balanceVerb = model.isSurplus
        ? totalEffect > 0
          ? "lowers the surplus"
          : "raises the surplus"
        : totalEffect > 0
          ? "raises borrowing"
          : "lowers borrowing";
      if (only.target === "several") {
        message = `${only.name} ${balanceVerb} by ${amountText} in FY${model.year}. Only ${shadedBalanceName} is shaded because this proposal changes more than one line of the budget.`;
      } else {
        const isLeftTarget = LEFT_TARGET_NODES.has(only.target);
        const targetDelta = isLeftTarget ? -totalEffect : totalEffect;
        const targetVerb = targetDelta > 0 ? "raising" : "lowering";
        const targetPhrase = NODE_OVERLAY_PHRASES[only.target];
        message = `${only.name} ${balanceVerb} by ${amountText} in FY${model.year}, ${targetVerb} ${targetPhrase} by the same amount.`;
      }
    }
  } else if (absTotal < 0.05) {
    message = `Together, these ${countInOverlay} proposals have no net conventional deficit effect in FY${model.year}.`;
  } else {
    const amountText = formatBudgetValue(absTotal, model.gdp, unit, {
      trillions: true,
      includeGdpSuffix: true,
    });
    const balanceVerb = model.isSurplus
      ? totalEffect > 0
        ? "lower the surplus"
        : "raise the surplus"
      : totalEffect > 0
        ? "raise borrowing"
        : "lower borrowing";
    const severalClause = hasSeveralTarget
      ? allSeveralTargets
        ? ` Only ${shadedBalanceName} is shaded because these proposals span more than one line of the budget.`
        : ` Proposals that span more than one line of the budget are included in the ${shadedBalanceName} band only.`
      : "";
    message = `Together, these ${countInOverlay} proposals ${balanceVerb} by ${amountText} in FY${model.year}.${severalClause}`;
  }

  const packageNote =
    countInOverlay > 1
      ? `This is the sum of ${countInOverlay} conventional scores, each worked out on its own. It does not adjust for how the policies interact.`
      : null;

  return {
    status: "active",
    presetId: summaries[0].id,
    presetName: `${summaries.length} proposals`,
    presetIds,
    year: model.year,
    target: countInOverlay === 1 ? inWindowItems[0].target : "several",
    effect: totalEffect,
    nodeBands,
    message,
    packageNote,
    evidenceLine: null,
    items: summaries,
  };
}

/** Build an accessible SVG aria-label describing the selected fiscal year and totals. */
export function sankeyAriaLabel(model: YearSankeyModel, unit: BudgetUnit): string {
  const totalText = formatBudgetValue(model.rightTotal, model.gdp, unit, {
    trillions: true,
    includeGdpSuffix: true,
  });
  const revText = formatBudgetValue(model.revenueTotal, model.gdp, unit, {
    trillions: true,
    includeGdpSuffix: true,
  });
  const balanceText = model.isSurplus
    ? `surplus of ${formatBudgetValue(-model.deficit, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`
    : `borrowing of ${formatBudgetValue(model.deficit, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`;

  if (model.basis === "actual") {
    const label = model.basisLabel ?? "Actual, from Treasury";
    return `Federal budget flows for FY${model.year}, ${label}. Total net outlays of ${totalText}, with ${revText} in revenue and ${balanceText}.`;
  }

  const status = model.projected ? "CBO projection" : "actual";
  return `Federal budget flows for FY${model.year} (${status}). Total flows of ${totalText}, with ${revText} in revenue and ${balanceText}.`;
}


/**
 * The presets a Budget overlay draws, read against current law (review task 01).
 * A preset scored against pre-2025 law never brings its old year-by-year path into
 * the Sankey or the debt waterfall: already-law presets add $0 and are left out with
 * a sentence, a same-question preset is swapped for its current-law twin, and one
 * with no current-law answer is left out as unscored. A tariff is drawn, with a
 * sentence naming the tariffs its score starts from.
 */
export function currentLawOverlays(
  ids: readonly string[],
  overlays: Record<string, PresetOverlayInput>,
): { presets: PresetOverlayInput[]; notes: string[] } {
  const law = resolveCurrentLaw(
    ids.filter((id) => overlays[id]),
    (id) => overlays[id]?.status,
  );
  const name = (id: string) => overlays[id]?.name ?? id;
  const tariffs = law.ids.filter((id) => overlays[id]?.status?.starts_from);
  const notes = [
    ...law.zero.map((z) => `${name(z.id)} is ${alreadyPhrase(overlays[z.id]?.status)}, so it would change nothing and is not drawn.`),
    ...law.mapped.map((m) => `On current law, ${name(m.id)} is the same question as ${name(m.to)}, so only ${name(m.to)} is drawn.`),
    ...law.unscored.map((u) => `${name(u.id)} has no score on current law, so it is not drawn.`),
    ...(tariffs.length
      ? [
          `The ${tariffs.length === 1 ? "score" : "scores"} for ${listOf(tariffs.map(name))} ${tariffs.length === 1 ? "starts" : "start"} from ${overlays[tariffs[0]]?.status?.starts_from}.`,
        ]
      : []),
  ];
  return { presets: law.ids.map((id) => overlays[id]).filter((p): p is PresetOverlayInput => Boolean(p)), notes };
}
