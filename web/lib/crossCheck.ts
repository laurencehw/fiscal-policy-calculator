/**
 * The calculator beside two open-source tax models (planning/lanes/REVIEW_crs_cross_check.md).
 *
 * This is a comparison between models. It is none of the three kinds of check and enters no
 * average. Every number comes from site_data/validation/cross_check.json, except the one row of
 * the scorecard that gainsNote reads.
 */
import { money } from "./format";
import type { CrossCheck, CrossCheckModel, CrossCheckOption, ScorecardEntry } from "./types";

export const MODELS: CrossCheckModel[] = ["tax_simulator", "tax_calculator"];

export type ScoredOption = CrossCheckOption & { calculator: NonNullable<CrossCheckOption["calculator"]> };

/** The gap under which the rest of the page calls an estimate close. */
const CLOSE = 15;
const GAINS_OPTION = 4;

const NUMBER_WORDS = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven"];

export function inWords(count: number): string {
  return NUMBER_WORDS[count] ?? String(count);
}

export function scoredOptions(data: CrossCheck): ScoredOption[] {
  return data.options.filter((o): o is ScoredOption => o.calculator !== null);
}

export function optionsLeftOut(data: CrossCheck): { label: string; why: string }[] {
  return data.options.flatMap((o) => (o.left_out ? [{ label: o.label, why: o.left_out }] : []));
}

/** "5.2% smaller": the calculator's figure against a model's. It says so when that is the one after responses. */
export function gapNote(option: ScoredOption, model: CrossCheckModel): string {
  const { gap_pct: gap, faces } = option.models[model];
  if (gap === null) return "";
  const size = Math.abs(gap).toFixed(1);
  const side = size === "0.0" ? "the same" : `${size}% ${gap < 0 ? "smaller" : "larger"}`;
  return faces === "after_response" ? `${side}, after` : side;
}

/** The calculator's own cell: one figure when it has no response to the option. */
export function calculatorFigures(option: ScoredOption): string[] {
  const { before_response: before, after_response: after } = option.calculator;
  return money(before) === money(after)
    ? [money(before), "no response"]
    : [`${money(before)} before`, `${money(after)} after`];
}

/** On how many options the calculator is close to both models. */
export function closeSentence(data: CrossCheck): string {
  const scored = scoredOptions(data);
  const close = scored.filter((o) => MODELS.every((m) => Math.abs(o.models[m].gap_pct ?? Infinity) <= CLOSE));
  const sides = close.flatMap((o) => MODELS.map((m) => o.models[m]));
  const largest = Math.max(...sides.map((s) => Math.abs(s.gap_pct ?? 0)));
  const before = sides.every((s) => s.faces === "before_response") ? ", before its responses," : "";
  return `On ${inWords(close.length)} of the ${inWords(scored.length)} options the calculator${before} is within ${Math.ceil(largest)}% of both models.`;
}

/** On the gains rate: how far apart the models are, and what the calculator's response does. */
export function gainsNotes(data: CrossCheck, rows: ScorecardEntry[]): string[] {
  const option = scoredOptions(data).find((o) => o.number === GAINS_OPTION);
  if (!option) return [];
  const { before_response: before, after_response: after } = option.calculator;
  const theirs = MODELS.map((m) => option.models[m].ten_year_billions);
  const between = before > Math.min(...theirs) && before < Math.max(...theirs);
  const cbo = rows.find((r) => r.policy_id === "cbo_opt47_ltcg_qdiv_2pp");
  return [
    `On the lower capital gains rate the two models are ${Math.round(option.models_apart_pct)}% apart from each other. The report's likely explanation is the age of their data on gains, which each has to bring up to date.`,
    `There the calculator gives ${money(before)} before its response${between ? ", between the two" : ""}. The response then takes back ${Math.round((1 - after / before) * 100)}% of the cost, because people sell more when the rate falls.${
      cbo
        ? ` With that response the calculator is ${cbo.abs_percent_difference.toFixed(1)}% from CBO's figure for raising every gains rate by 2 points, one of the option checks above.`
        : ""
    }`,
  ];
}

/** Why the totals differ for ending the Social Security cap. */
export function payrollNote(data: CrossCheck): string {
  const { payroll_tax_billions: tax, lost_pct: lost } = data.social_security;
  const apart = Math.max(...MODELS.map((m) => Math.abs(tax.calculator / tax[m] - 1) * 100));
  const share = (key: CrossCheckModel | "calculator") => `${Math.round(lost[key])}%`;
  return `On the Social Security option the payroll tax alone is within ${Math.ceil(apart)}% of both models. The totals differ because each counts a different loss as taxed pay falls: ${share("calculator")} of the new tax in the calculator, ${share("tax_simulator")} in ${data.models.tax_simulator.name} and ${share("tax_calculator")} in ${data.models.tax_calculator.name}. CBO counts such a loss too and does not print its size.`;
}

/** The plan's own count. It is a record of the first reading and does not move with the calculator. */
export const REGISTERED_OUTCOME =
  "I wrote down a range for each of the eight new gaps before I looked. Six are inside it. Both misses are on the lower capital gains rate.";
