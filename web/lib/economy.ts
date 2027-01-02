// The view with economic feedback: the lines between its total and the conventional score, what a
// page assumes about spending and work, and CBO's own estimates beside the calculation.
// No figure is typed here. They all come from the export (fiscal_model/economic_feedback.py).
import { listOf, pct, signed, money } from "./format";
import type { DynamicAssumptions, Economic, FeedbackCheck, FeedbackChecks } from "./types";

/** Where the Methods page explains the steps and sets them beside CBO's estimates. */
export const ECONOMY_METHODS_HREF = "/methods#economy-checks";

export const FEEDBACK_LINE = "Revenue feedback";
export const JOINED_LINE = "Revenue feedback and interest on existing debt";
export const EXISTING_LINE = "Interest on existing debt";
export const ADDED_LINE = "Interest on added debt";

export type FeedbackLine = {
  key: "feedback" | "existing" | "added";
  label: string;
  /** Effect on the deficit in billions: positive adds to it. */
  value: number;
  note: string;
};

type Parts = {
  /** Positive is more revenue. */
  revenue_feedback: number;
  /** Null or missing in a saved version from before 28 December 2026, which did not count it. */
  interest_on_existing_debt?: number | null;
  debt_service: number;
};

/**
 * Whether the first line holds the interest on existing debt as well. The tariff pages use CBO's
 * own estimate, which gives one amount for both, so their second line is zero.
 */
export function interestIsJoined(parts: Pick<Parts, "revenue_feedback" | "interest_on_existing_debt">): boolean {
  return parts.interest_on_existing_debt === 0 && parts.revenue_feedback !== 0;
}

/**
 * What the changed economy does to the budget, line by line. The conventional score and these add
 * up to the total. A table of years passes `joined` from the ten-year totals, so that every year
 * has the same lines.
 */
export function feedbackLines(parts: Parts, joined: boolean = interestIsJoined(parts)): FeedbackLine[] {
  const feedback = parts.revenue_feedback === 0 ? 0 : -parts.revenue_feedback;
  const existing = parts.interest_on_existing_debt ?? null;
  const lines: FeedbackLine[] = [
    {
      key: "feedback",
      label: joined ? JOINED_LINE : FEEDBACK_LINE,
      value: feedback,
      note:
        (feedback > 0 ? "A smaller economy brings in less." : feedback < 0 ? "A larger economy brings in more." : "") +
        (joined ? " CBO gives one amount for both." : ""),
    },
  ];
  if (existing !== null && !joined) {
    lines.push({
      key: "existing",
      label: EXISTING_LINE,
      value: existing,
      note:
        existing > 0
          ? "Higher interest rates make the debt that is there anyway cost more."
          : existing < 0
            ? "Lower interest rates make the debt that is there anyway cost less."
            : "",
    });
  }
  lines.push({
    key: "added",
    label: ADDED_LINE,
    value: parts.debt_service,
    note: parts.debt_service < 0 ? "Less borrowing saves interest." : parts.debt_service > 0 ? "More borrowing adds interest." : "",
  });
  return lines;
}

/** A change in jobs, "+1.1 million" or "-216,000". */
export function jobs(millions: number): string {
  if (Math.abs(millions) >= 0.9995) return `${signed(millions, 1)} million`;
  const thousands = Math.round(1000 * Math.abs(millions));
  return thousands === 0 ? "0" : `${millions < 0 ? "-" : "+"}${thousands},000`;
}

/** The value furthest from zero in a series, or null when the series has no numbers. */
export function largest(series: readonly (number | null)[]): number | null {
  const values = series.filter((value): value is number => value !== null);
  return values.length ? values.reduce((a, b) => (Math.abs(b) > Math.abs(a) ? b : a)) : null;
}

export type GdpPart = { label: string; values: number[] };

const COMPANIES = "From the cost of capital for companies";

/** True where CBO's own estimate gives the change in GDP as one total, as for a tariff. */
export function totalAlone(econ: Extract<Economic, { available: true }>): boolean {
  return econ.gdp_from_demand_pct.every((value) => value === null);
}

/** The parts of a change in GDP, in percent, without those too small to print. */
export function gdpParts(econ: Extract<Economic, { available: true }>): GdpPart[] {
  const numbers = (series: (number | null)[]) => series.map((value) => value ?? 0);
  if (totalAlone(econ)) return [];
  const demand = numbers(econ.gdp_from_demand_pct);
  const work = numbers(econ.gdp_from_work_pct);
  const rates = numbers(econ.gdp_from_capital_pct);
  // The rest is the capital of companies, on the pages that change what capital costs them.
  const companies = econ.gdp_level_pct.map((total, i) => total - demand[i] - work[i] - rates[i]);
  const parts = [
    { label: "From demand", values: demand },
    { label: "From work", values: work },
    { label: "From interest rates and investment", values: rates },
    { label: COMPANIES, values: companies },
  ];
  return parts.filter((part) => part.values.some((value) => Math.abs(value) >= 0.0005));
}

/**
 * Whose responses the page uses. A tariff page has said so already, and the capital of companies
 * is worked out here (fiscal_model/supply_channel.py).
 */
export function responsesText(econ: Extract<Economic, { available: true }>): string {
  if (totalAlone(econ)) return "";
  const text = "The responses of the economy are ones that CBO has published";
  return gdpParts(econ).some((part) => part.label === COMPANIES)
    ? `${text}, except for what a different cost of capital does to companies. That part is my own calculation.`
    : `${text}.`;
}

/** "29 cents of each dollar" */
function cents(share: number): string {
  return `${Math.round(100 * share)} cents of each dollar`;
}

const SPENT: Record<DynamicAssumptions["whose_money"], (share: number | null) => string> = {
  households: (share) =>
    `I count ${cents(share ?? 0)} as money that people would spend, worked out from the incomes of those whose taxes change.`,
  top_third: (share) =>
    `I count ${cents(share ?? 0)} as money that people would spend, CBO's figure for the third of households with the highest incomes.`,
  middle_third: (share) =>
    `I count ${cents(share ?? 0)} as money that people would spend, CBO's figure for the middle third of households.`,
  broad: (share) =>
    `I count ${cents(share ?? 0)} as money that people would spend, the middle of CBO's range for the tax changes and benefits in the 2025 law.`,
  benefits: (share) => `I count ${cents(share ?? 0)} as money that would be spent, CBO's figure for benefits and subsidies.`,
  premiums: (share) =>
    `I count ${cents(share ?? 0)} as money that people would spend on something else, CBO's figure for help with health premiums.`,
  providers: (share) =>
    `I count ${cents(share ?? 0)} as money that would be spent, CBO's figure for payments to health care providers.`,
  purchases: () => "I count all of the money as spent, because the government buys goods and services with it.",
  staff_and_top_third: () =>
    "I count the money for the IRS as spent in full. The taxes that it brings in come mostly from high incomes, so I count a small part of them as money that people would have spent.",
  tariffs: () =>
    "For tariffs I use CBO's own estimate of June 2025 for the tariffs in force at the time, in proportion to the money that a tariff raises. It holds the interest on existing debt, and it gives no number for jobs or interest rates.",
};

/** Two sentences on what a page takes for spending and for work. `lastYear` is the last fiscal year of the score. */
export function assumptionText(a: DynamicAssumptions | null | undefined, lastYear: number): string[] {
  if (!a) return [];
  const spent = SPENT[a.whose_money](a.share_spent);
  const work = workText(a, lastYear);
  return work ? [spent, work] : [spent];
}

function workText(a: DynamicAssumptions, lastYear: number): string | null {
  const hours = a.hours_pct ?? 0;
  const size = Math.abs(hours).toFixed(2);
  const moved = Number(size) === 0 ? null : `${size}% ${hours > 0 ? "more" : "fewer"} hours`;
  switch (a.work_from) {
    case "households":
      return moved
        ? `From what each worker keeps of another dollar of pay, and from the change in income, I get ${moved} of work in ${lastYear}.`
        : `From what each worker keeps of another dollar of pay, and from the change in income, I get almost no change in work by ${lastYear}.`;
    case "law_of_2017":
      return `For work I use what CBO found for this law, ${moved ?? "almost no change"} with it than without it.`;
    case "not_counted":
      return "I can't work out how much more or less people would work under this proposal, so I count no change in work.";
    case "tariffs":
      return null;
  }
}

/**
 * What two other groups print for a 28% corporate rate, opened at the source on 28 December 2026.
 * Billions of effect on the deficit for Tax Foundation (2027 to 2036), percent of output after ten
 * years for Penn Wharton.
 */
export const OTHERS_ON_THE_28_PERCENT_RATE = {
  taxFoundation: {
    url: "https://taxfoundation.org/tax-reform-guide/option/raise-the-corporate-income-tax-rate-to-28/",
    conventional: -1410.0,
    withFeedback: -1006.3,
  },
  pennWharton: {
    url: "https://budgetmodel.wharton.upenn.edu/estimates/2021-04-01-options-for-raising-corporate-income-tax-rates/charts.html",
    output: 1.2,
  },
};

/** The part of a conventional score that is lost to a smaller economy, before any interest: 0.29. */
export function lostToFeedback(conventional: number, withFeedback: number): number {
  return (conventional - withFeedback) / conventional;
}

/** A value of one of CBO's checks in its own unit: "+$441.0B", "-0.50%", "+0.14 points". */
export function checkFigure(value: number, unit: FeedbackCheck["lines"][number]["unit"]): string {
  if (unit === "$B") return money(value);
  return `${signed(value, 2)}${unit === "%" ? "%" : " points"}`;
}

/** A change without its sign, for a sentence that says which way it goes: "3.3". CBO prints one decimal for tax rates. */
export function checkSize(value: number, decimals = 1): string {
  return Math.abs(value).toFixed(decimals);
}

/** The line that goes into a score: the changed economy and higher or lower interest rates together. */
export const CHECKED_LINE = "Added to the deficit by both";

/** How far the calculation is from CBO on that line, for each law: [39, 69, 74]. */
export function checkGaps(checks: FeedbackChecks): number[] {
  return checks.laws.map((law) => {
    const line = law.lines.find((row) => row.what === CHECKED_LINE);
    if (!line) throw new Error(`${law.id} has no line "${CHECKED_LINE}"`);
    return 100 * Math.abs(line.here / line.cbo - 1);
  });
}

/** One sentence on how the calculation does beside CBO's estimates, worked out from them. */
export function checksSentence(checks: FeedbackChecks): string {
  const gaps = checkGaps(checks);
  const sameSign = checks.laws.every((law) => law.lines.every((row) => Math.sign(row.here) === Math.sign(row.cbo)));
  const apart = `${listOf(gaps.map((gap) => pct(gap, 0)))} away from CBO on what the economy adds to the deficit or takes off it`;
  return sameSign ? `Every line has the same sign as CBO's, but the calculation is ${apart}.` : `The calculation is ${apart}.`;
}
