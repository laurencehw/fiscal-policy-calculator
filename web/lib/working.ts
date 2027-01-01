// Pure helpers for the "Show the working" panel on preset pages (no React, no fs).
import { feedbackLines } from "./economy";
import { direction, money, pct } from "./format";
import type { Derivation, DerivationModule, Parameter, RateBase } from "./types";

export type WorkingTerm = {
  label: string;
  /** Signed contribution to the step's result, in billions. */
  value: number;
  /** Operator shown before this term ("", "+", or "-"). */
  sign: "" | "+" | "-";
};

export type WorkingStepId = "static" | "behavior" | "conventional" | "dynamic";

export type WorkingStep = {
  id: WorkingStepId;
  title: string;
  note: string;
  formula: string | null;
  terms: WorkingTerm[];
  result: number | null;
  resultDirection: string | null;
  equation: string | null;
  parameterIds: string[];
  parameters: Parameter[];
  broken_down: boolean;
};

const INTRO =
  "These steps trace the arithmetic from the static revenue change to the ten-year score. The first two count revenue, where a plus sign means more of it. The ones after them count the deficit, where a plus sign adds to it.";

const INTRO_ONE_FIGURE = "These steps start from the ten-year score. A plus sign adds to the deficit.";

/** The sentence above the steps: what they trace, and which way each one counts. */
export function workingIntro(steps: readonly WorkingStep[]): string {
  return steps.some((step) => step.id === "static") ? INTRO : INTRO_ONE_FIGURE;
}

const STATIC_NOTE =
  "The direct change in revenue, with behavior held fixed. This page does not yet show how it is built up from its inputs; Methods covers that for most kinds of proposal.";

/** The income a change of the income tax rates falls on in its first year, and what it is worth. */
export function rateBaseNote(base: RateBase): string {
  const kind = "taxable income besides long-term gains and most dividends";
  const income = unsignedMoney(base.income_billions);
  let reached = `have ${kind}, ${income} in all.`;
  if (base.threshold === null) {
    reached = `have ${kind} above the threshold for their filing status, and ${income} of it lies above.`;
  } else if (base.threshold > 0) {
    const threshold = (Math.round(base.threshold / 1000) * 1000).toLocaleString("en-US");
    reached = `have more than $${threshold} of ${kind}, and ${income} of it lies above. That is the threshold after incomes have grown since 2023.`;
  }
  const size = Math.abs(base.points);
  const points = size === 1 ? "One point" : `${Number(size.toFixed(2))} points`;
  return (
    `In ${base.year}, ${base.returns_millions.toFixed(1)} million tax returns ${reached} ` +
    `${points} of the income is ${unsignedMoney(base.amount_billions)}. ` +
    "CBO projects how much income each tax bracket holds, and tax returns say how it is spread inside a bracket."
  );
}

/** What a change comes to by tax year, and why the ten fiscal years hold less of it. */
function taxYearNote(lastYear: number, minimumTax: boolean, base: RateBase | null): string {
  return (
    `The direct change in what people owe, with behavior held fixed. What is paid or refunded for ${lastYear} after that September falls outside the ten fiscal years. ` +
    (minimumTax
      ? "People who owe the alternative minimum tax (AMT) pay the higher of two taxes, so they feel only part of a change in the ordinary rates. "
      : "") +
    (base
      ? rateBaseNote(base)
      : "This page does not yet show how the amount for the tax years is built up from its inputs; Methods covers that for most kinds of proposal.")
  );
}

/** The same for a payroll tax, which employers send in as they pay wages. */
function payrollYearNote(lastYear: number): string {
  return (
    "The new tax for each calendar year, with pay held fixed. Employers send it in as they pay wages, so the tax on pay from October to December counts in the next fiscal year. " +
    `For ${lastYear} that part falls outside the ten fiscal years. ` +
    "This page does not yet show how the amount for the calendar years is built up from its inputs; Methods covers that."
  );
}

const TARIFF_STATIC_NOTE =
  "The duty at the tariff's rates if nobody changed what they buy, worked out for each kind of good from each country.";

const BUYBACK_STATIC_NOTE =
  "CBO projects what today's 1% tax brings in. Divided by 1%, that is how much companies spend on the buybacks it reaches. This is the added rate on the same amount.";

const CARBON_STATIC_NOTE =
  "The tax on each ton times the carbon dioxide from energy that there would be without it. That is a projection of the Energy Information Administration under today's rules.";

/** The first step, for the kinds of proposal whose inputs a sentence can name. */
const STATIC_NOTES: Partial<Record<DerivationModule, string>> = {
  tariffs: TARIFF_STATIC_NOTE,
  buyback_tax: BUYBACK_STATIC_NOTE,
  carbon_tax: CARBON_STATIC_NOTE,
};

/** What a tax on stock buybacks loses and gains when companies react to it, in dollars. */
function buybackBehaviorNote(fewer: number, otherTaxes: number, dividends: number): string {
  return `Companies buy back less, which loses ${unsignedMoney(fewer)}. Lower income and payroll taxes take ${unsignedMoney(otherTaxes)}. Higher dividends bring ${unsignedMoney(dividends)} back in income tax.`;
}

/** What a carbon tax loses to lower emissions and to other taxes, in dollars. */
function carbonBehaviorNote(lessCo2: number, otherTaxes: number): string {
  return `Energy costs more, so less of it is burned, which loses ${unsignedMoney(lessCo2)}. Lower income and payroll taxes take ${unsignedMoney(otherTaxes)}.`;
}

/** The two things that make a tariff bring in less than its rate, in dollars. */
function tariffBehaviorNote(ends: boolean, switching: number, otherTaxes: number): string {
  const lead = ends
    ? "These tariffs bring in less than their rates suggest, so ending them costs less too."
    : "A tariff brings in less than its rate suggests.";
  return `${lead} Buyers who switch away from the taxed goods account for ${unsignedMoney(switching)} of the difference, and lower income and payroll taxes for ${unsignedMoney(otherTaxes)}.`;
}

/** What gains and other income each lose to a surtax, and what sales in the year before give back. */
function surtaxBehaviorNote(
  cuts: boolean,
  onGains: number,
  onOtherIncome: number,
  earlySales: number,
): string {
  const gains = unsignedMoney(onGains);
  const other = unsignedMoney(onOtherIncome);
  const early = unsignedMoney(earlySales);
  return cuts
    ? `People sell more when a sale is taxed less, which brings back ${gains}. They also report more of other income, which brings back ${other}. Some wait for the lower rate, and the tax they don't pay in the year before costs ${early}.`
    : `People sell less when a sale is taxed more, which loses ${gains}. They also report less of other income, which loses ${other}. Some sell in the year before the surtax starts, and the tax they pay then brings ${early} back.`;
}

const PAYROLL_BEHAVIOR_NOTE =
  "Employers cover their half of the new tax with lower pay, and some pay moves into benefits that are not taxed. Income tax and other payroll taxes then bring in less.";

const NO_BEHAVIOR_NOTE = "No separate behavioral term is applied to this policy.";

const UNBROKEN_BEHAVIOR_NOTE =
  "This kind of proposal has its own behavioral response, and this page does not yet show how it is worked out.";

const SPENDING_NOTE = "This policy changes spending, so there is no revenue or behavioral step.";

export const DIRECT_NOTE =
  "The calculator reports this proposal's effect on the deficit as one figure. It is not split into a static and a behavioral part.";

const ZERO_TOL = 1e-9;

const STATIC_PARAM_IDS = new Set([
  "share_without_ssn",
  "corporate_base_per_receipt_dollar",
  "corporate_credit_factor",
  "corp_estimated_payment_same_fy",
  "tariff_same_fiscal_year",
  "carbon_same_fiscal_year",
  "arrival_rates",
  "arrival_itemized",
  "arrival_child_credit",
  "arrival_refunded_credit",
  "arrival_paid_monthly",
  "arrival_minimum_tax",
  "arrival_gains",
  "arrival_gains_at_death",
  "arrival_wages",
]);

const BEHAVIOR_PARAM_IDS = new Set([
  "eti",
  "eti_below_top",
  "eti_weight",
  "eti_weight_other",
  "cg_elasticity_persistent",
  "cg_elasticity_transitory",
  "cg_reference_rate",
  "corp_profit_shifting_semi_elasticity",
  "buyback_fewer_per_point",
  "buyback_more_dividends_per_point",
  "buyback_dividends_per_dollar",
  "buyback_dividend_tax_gap",
  "carbon_response",
  "mortgage_paid_down",
  "tariff_absorbed_abroad",
  "tariff_elasticity_between_countries",
  "tariff_between_goods",
  "tariff_between_imports_and_home",
  "tariff_response_2026",
  "tariff_response_first_year",
  "tariff_offset_2025",
  "tariff_offset_2035",
]);

const FEEDBACK_PARAM_IDS = new Set([
  "output_quarter_1",
  "output_in_two_years",
  "spent_purchases",
  "spent_lowest_third",
  "spent_middle_third",
  "spent_top_third",
  "spent_broad",
  "spent_benefits",
  "spent_premium_help",
  "spent_providers",
  "work_tenth_1",
  "work_tenth_10",
  "work_second_earner",
  "work_income",
  "work_years",
  "output_from_hours",
  "jobs_from_hours",
  "normal_rate_from_debt",
  "long_rate_from_debt",
  "rate_from_hours",
  "funds_rate_step",
  "unemployment_from_output",
  "investment_from_long_rate",
  "output_from_capital",
  "revenue_per_dollar_output",
  "refinanced_since",
  "interest_on_added_debt",
  "tariff_economy",
  "labor_share",
  "capital_share",
  "corp_depreciation",
  "corp_capital_output_ratio",
  "c_corp_capital_share",
]);

/** The response in dollars, for a kind of proposal whose parts are known. */
function partsNote({ behavior, totals }: Derivation): string | null {
  const cuts = totals.static_revenue < 0;
  if (behavior?.kind === "tariff") {
    return tariffBehaviorNote(cuts, behavior.lost_to_response, behavior.lost_in_other_taxes);
  }
  if (behavior?.kind === "buybacks") {
    return buybackBehaviorNote(
      behavior.lost_to_fewer_buybacks,
      behavior.lost_in_other_taxes,
      behavior.from_dividends,
    );
  }
  if (behavior?.kind === "carbon") {
    return carbonBehaviorNote(behavior.lost_to_less_co2, behavior.lost_in_other_taxes);
  }
  if (behavior?.kind === "surtax") {
    return surtaxBehaviorNote(
      cuts,
      behavior.lost_on_gains,
      behavior.lost_on_other_income,
      behavior.from_early_sales,
    );
  }
  if (behavior?.kind === "mortgage_paid_down") {
    return `Some homeowners would use savings to pay down their loans, and those savings then earn no taxable income. That takes ${pct(behavior.share * 100)} off the static amount.`;
  }
  return null;
}

/** Which step of the panel a registry parameter is listed under, or null if none. */
export function stepOfParameter(id: string): WorkingStepId | null {
  if (STATIC_PARAM_IDS.has(id)) return "static";
  if (BEHAVIOR_PARAM_IDS.has(id)) return "behavior";
  if (FEEDBACK_PARAM_IDS.has(id)) return "dynamic";
  return null;
}

export function indexParameters(list: readonly Parameter[]): Record<string, Parameter> {
  const byId: Record<string, Parameter> = {};
  for (const param of list) byId[param.id] = param;
  return byId;
}

function makeTerm(label: string, value: number, isFirst: boolean): WorkingTerm {
  return {
    label,
    value,
    sign: isFirst ? "" : value < 0 ? "-" : "+",
  };
}

function unsignedMoney(billions: number): string {
  return money(billions).replace(/^[+-]/, "");
}

function formatEquation(terms: readonly WorkingTerm[], result: number | null, showEquals: boolean): string | null {
  if (!terms.length) return null;
  const lhs = terms
    .map((term, index) => {
      if (index === 0 || term.sign === "") return `${term.label} ${money(term.value)}`;
      return `${term.sign} ${term.label} ${unsignedMoney(term.value)}`;
    })
    .join(" ");
  if (!showEquals || result === null) return lhs;
  return `${lhs} = ${money(result)}`;
}

function formatRatio(value: number, paramId: string | null, parametersById: Record<string, Parameter>): string {
  if (paramId) {
    const param = parametersById[paramId];
    if (param && param.value !== null && Math.abs(param.value - value) <= 1e-9) {
      return param.display;
    }
  }
  return value.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
}

function resolveParams(ids: readonly string[], parametersById: Record<string, Parameter>): Parameter[] {
  const out: Parameter[] = [];
  for (const id of ids) {
    const param = parametersById[id];
    if (param) out.push(param);
  }
  return out;
}

function filterStepIds(allIds: readonly string[], allowed: ReadonlySet<string>): string[] {
  return allIds.filter((id) => allowed.has(id));
}

function dynamicStep(derivation: Derivation, parametersById: Record<string, Parameter>): WorkingStep | null {
  const { totals, checks, parameters: allIds } = derivation;
  if (
    !checks.dynamic_identity ||
    totals.dynamic_deficit === null ||
    totals.revenue_feedback === null ||
    totals.debt_service === null
  ) {
    return null;
  }
  const feedbackIds = filterStepIds(allIds, FEEDBACK_PARAM_IDS);
  const terms = [
    makeTerm("Conventional deficit", totals.conventional_deficit, true),
    ...feedbackLines({
      revenue_feedback: totals.revenue_feedback,
      interest_on_existing_debt: totals.interest_on_existing_debt,
      debt_service: totals.debt_service,
    }).map(({ label, value }) => makeTerm(label, value, false)),
  ];
  return {
    id: "dynamic",
    title: "With economic feedback",
    note: "",
    formula: null,
    terms,
    result: totals.dynamic_deficit,
    resultDirection: direction(totals.dynamic_deficit),
    equation: formatEquation(terms, totals.dynamic_deficit, true),
    parameterIds: feedbackIds,
    parameters: resolveParams(feedbackIds, parametersById),
    broken_down: true,
  };
}

/** The static total: one figure, or the tax years behind it and what falls outside the ten years. */
function staticTermsOf({ module, tax_years: taxYears, totals, years }: Derivation): WorkingTerm[] {
  if (!taxYears) return [makeTerm("Static revenue", totals.static_revenue, true)];
  const first = years[0].year;
  const last = years[years.length - 1].year;
  const kind = module === "payroll" ? "Calendar years" : "Tax years";
  const terms = [makeTerm(`${kind} ${first} to ${last}`, taxYears.total, true)];
  if (shows(taxYears.minimum_tax)) terms.push(makeTerm("Offset by the minimum tax", -taxYears.minimum_tax, false));
  if (shows(taxYears.after_window)) terms.push(makeTerm(`Arrives after September ${last}`, -taxYears.after_window, false));
  return terms;
}

/** Whether an amount is more than zero once it is rounded to a tenth of a billion. */
function shows(billions: number): boolean {
  return Math.abs(billions) >= 0.05;
}

export function workingSteps(
  derivation: Derivation | null | undefined,
  parametersById: Record<string, Parameter>,
): WorkingStep[] {
  if (!derivation) return [];

  const { totals, checks, behavior, parameters: allIds } = derivation;
  const steps: WorkingStep[] = [];

  // A policy with no revenue side: spending, or a module that reports one deficit figure.
  // Showing "Static revenue $0.0B" for it would read as "this policy raises nothing".
  const noRevenueSide =
    Math.abs(totals.static_revenue) <= ZERO_TOL && Math.abs(totals.behavioral_offset) <= ZERO_TOL;
  if (noRevenueSide) {
    const isSpending = totals.outlays !== null && checks.conventional_identity;
    const terms = [
      makeTerm(isSpending ? "Outlays" : "Conventional deficit", totals.conventional_deficit, true),
    ];
    steps.push({
      id: "conventional",
      title: isSpending ? "Spending" : "Conventional",
      note: isSpending ? SPENDING_NOTE : DIRECT_NOTE,
      formula: null,
      terms,
      result: totals.conventional_deficit,
      resultDirection: direction(totals.conventional_deficit),
      equation: formatEquation(terms, totals.conventional_deficit, false),
      parameterIds: [],
      parameters: [],
      broken_down: isSpending,
    });
    const dynamic = dynamicStep(derivation, parametersById);
    if (dynamic) steps.push(dynamic);
    return steps;
  }

  // 1. Static revenue change
  const staticIds = filterStepIds(allIds, STATIC_PARAM_IDS);
  const staticTerms = staticTermsOf(derivation);
  const taxYears = derivation.tax_years;
  const lastYear = derivation.years[derivation.years.length - 1]?.year;
  const staticNote = !taxYears
    ? STATIC_NOTE
    : derivation.module === "payroll"
      ? payrollYearNote(lastYear)
      : taxYearNote(lastYear, shows(taxYears.minimum_tax), derivation.base ?? null);
  steps.push({
    id: "static",
    title: "Static",
    note: STATIC_NOTES[derivation.module] ?? staticNote,
    formula: null,
    terms: staticTerms,
    result: totals.static_revenue,
    resultDirection: direction(-totals.static_revenue),
    equation: formatEquation(staticTerms, totals.static_revenue, staticTerms.length > 1),
    parameterIds: staticIds,
    parameters: resolveParams(staticIds, parametersById),
    broken_down: false,
  });

  // 2. Behavior
  const behaviorIds = filterStepIds(allIds, BEHAVIOR_PARAM_IDS);
  if (behavior && behavior.kind === "eti_rate_change") {
    const elasticityText = formatRatio(behavior.elasticity, behavior.elasticity_param, parametersById);
    const weightText = formatRatio(behavior.weight, behavior.weight_param, parametersById);
    const formula = `${elasticityText} × ${weightText} = ${pct(behavior.share * 100)} of the static change given back`;
    const netRevenue = totals.static_revenue - totals.behavioral_offset;
    const behaviorTerms = [
      makeTerm("Static revenue", totals.static_revenue, true),
      makeTerm("Behavioral response", -totals.behavioral_offset, false),
    ];
    steps.push({
      id: "behavior",
      title: "Behavior",
      note: "",
      formula,
      terms: behaviorTerms,
      result: netRevenue,
      resultDirection: direction(-netRevenue),
      equation: formatEquation(behaviorTerms, netRevenue, true),
      parameterIds: behaviorIds,
      parameters: resolveParams(behaviorIds, parametersById),
      broken_down: true,
    });
  } else if (Math.abs(totals.behavioral_offset) <= ZERO_TOL) {
    steps.push({
      id: "behavior",
      title: "Behavior",
      note: NO_BEHAVIOR_NOTE,
      formula: null,
      terms: [],
      result: null,
      resultDirection: null,
      equation: null,
      parameterIds: [],
      parameters: [],
      broken_down: false,
    });
  } else {
    const inParts = partsNote(derivation);
    const revResponse = -totals.behavioral_offset;
    const behaviorTerms = [makeTerm("Behavioral response", revResponse, true)];
    steps.push({
      id: "behavior",
      title: "Behavior",
      note: inParts ?? (derivation.module === "payroll" ? PAYROLL_BEHAVIOR_NOTE : UNBROKEN_BEHAVIOR_NOTE),
      formula: null,
      terms: behaviorTerms,
      result: revResponse,
      resultDirection: direction(totals.behavioral_offset),
      equation: formatEquation(behaviorTerms, revResponse, false),
      parameterIds: behaviorIds,
      parameters: resolveParams(behaviorIds, parametersById),
      broken_down: inParts !== null,
    });
  }

  // 3. Conventional (only when the identity holds for every year)
  if (checks.conventional_identity) {
    const convTerms: WorkingTerm[] = [];
    const hasRevenueSide =
      Math.abs(totals.static_revenue) > ZERO_TOL ||
      Math.abs(totals.behavioral_offset) > ZERO_TOL ||
      totals.outlays === null;
    if (hasRevenueSide) {
      convTerms.push(makeTerm("Static revenue (deficit effect)", -totals.static_revenue, true));
      if (Math.abs(totals.behavioral_offset) > ZERO_TOL) {
        convTerms.push(makeTerm("Behavioral response", totals.behavioral_offset, false));
      }
    }
    if (totals.outlays !== null) {
      convTerms.push(makeTerm("Outlays", totals.outlays, convTerms.length === 0));
    }
    steps.push({
      id: "conventional",
      title: "Conventional",
      note: "",
      formula: null,
      terms: convTerms,
      result: totals.conventional_deficit,
      resultDirection: direction(totals.conventional_deficit),
      equation: formatEquation(convTerms, totals.conventional_deficit, true),
      parameterIds: [],
      parameters: [],
      broken_down: true,
    });
  }

  // 4. With economic feedback (only when dynamic exists and identity holds)
  const dynamic = dynamicStep(derivation, parametersById);
  if (dynamic) steps.push(dynamic);

  return steps;
}
