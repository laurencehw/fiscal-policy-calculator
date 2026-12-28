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

/** "mine -$489.0B, 6.4% larger": the calculator's figure on a model's years, and how it differs. */
export function ownFigure(option: ScoredOption, model: CrossCheckModel): string {
  const { gap_pct: gap, faces } = option.models[model];
  if (gap === null || faces === null) return "";
  const size = Math.abs(gap).toFixed(1);
  const side = size === "0.0" ? "the same" : `${size}% ${gap < 0 ? "smaller" : "larger"}`;
  const after = faces === "after_response" ? " after responses" : "";
  return `mine ${money(option.calculator[model][faces])}${after}, ${side}`;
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
  const { before_response: before, after_response: after } = option.calculator.tax_calculator;
  const theirs = MODELS.map((m) => option.models[m].ten_year_billions);
  const between = before > Math.min(...theirs) && before < Math.max(...theirs);
  const cbo = rows.find((r) => r.policy_id === "cbo_opt47_ltcg_qdiv_2pp");
  return [
    `On the lower capital gains rate the two models are ${Math.round(option.models_apart_pct)}% apart from each other. The report's likely explanation is the age of their data on gains, which each has to bring up to date.`,
    `There, on ${data.models.tax_calculator.years}, the calculator gives ${money(before)} before its response${between ? ", between the two" : ""}. The response then takes back ${Math.round((1 - after / before) * 100)}% of the cost, because people sell more when the rate falls.${
      cbo
        ? ` With that response the calculator is ${cbo.abs_percent_difference.toFixed(1)}% from CBO's figure for raising every gains rate by 2 points, one of the option checks above.`
        : ""
    }`,
  ];
}

/** Why the figures differ for ending the Social Security cap: the pay that is taxed, and what is lost again. */
export function payrollNote(data: CrossCheck): string {
  const { payroll_tax_billions: tax, lost_pct: lost } = data.social_security;
  const gaps = MODELS.map((m) => (tax[m].calculator / tax[m].model - 1) * 100).sort((a, b) => Math.abs(a) - Math.abs(b));
  const sizes = gaps.map((gap) => `${Math.round(Math.abs(gap))}%`).join(" to ");
  const share = (key: CrossCheckModel | "calculator") => `${Math.round(lost[key])}%`;
  return `On the Social Security option the calculator has ${sizes} ${gaps[1] > 0 ? "more" : "less"} new payroll tax than the two models. It takes the pay above the cap from CBO's projection, and they work it out from their own data. Each then counts a different loss as taxed pay falls: ${share("calculator")} of the new tax in the calculator, ${share("tax_simulator")} in ${data.models.tax_simulator.name} and ${share("tax_calculator")} in ${data.models.tax_calculator.name}. CBO counts such a loss too and does not print its size.`;
}

/** The plan's own count. It is a record of the first reading and does not move with the calculator. */
export const REGISTERED_OUTCOME =
  "I wrote down a range for each of the eight new gaps before I looked. Six are inside it. Both misses are on the lower capital gains rate.";
