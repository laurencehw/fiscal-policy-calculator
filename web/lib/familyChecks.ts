// What the IRS paid to families beside the same credits on the household file, for the Methods page.
// No figure is typed here. They all come from the export (fiscal_model/validation/household_checks.py).

import { money, pct } from "./format";
import type { HouseholdCheck, HouseholdChecks } from "./types";

/** An amount paid to families: "$26.1B". */
export function paid(billions: number): string {
  return money(billions).replace("+", "");
}

type Pair = { irs: number; here: number };

/** How far the calculation is from what the IRS paid, in percent of it. */
export function familyGap({ irs, here }: Pair): number {
  return 100 * (here / irs - 1);
}

/** "3% above", "6% below" or "level with". A sentence goes on with the IRS or its figure. */
export function apart(pair: Pair): string {
  const gap = familyGap(pair);
  if (Math.round(Math.abs(gap)) === 0) return "level with";
  return `${pct(Math.abs(gap), 0)} ${gap > 0 ? "above" : "below"}`;
}

function checkOf(checks: HouseholdChecks, id: string): HouseholdCheck {
  const check = checks.checks.find((one) => one.id === id);
  if (!check) throw new Error(`no family check "${id}"`);
  return check;
}

function rowOf(check: HouseholdCheck, group: string): Pair {
  const row = check.rows.find((one) => one.group === group);
  if (!row) throw new Error(`${check.id} has no row "${group}"`);
  return row;
}

/** How the calculation does beside the IRS, one sentence or two for each credit. */
export function familySentences(checks: HouseholdChecks): string[] {
  const then = checkOf(checks, "child_credit_of_2021");
  const child = checkOf(checks, "child_credit_of_2023");
  const earned = checkOf(checks, "earned_income_credit_of_2023");
  const alone = checkOf(checks, "workers_without_children_of_2021");
  const furthest = Math.max(...then.rows.map((row) => Math.abs(familyGap(row))));
  return [
    `The child credit of 2021 comes out ${apart(then)} the IRS, and every group of incomes is within ${pct(furthest, 0)} of the IRS's figure.`,
    `The child credit of 2023 comes out ${apart(child)} the IRS. The part that is paid out, to families whose tax is too small for all of it, is ${apart(rowOf(child, "Paid out"))} the IRS's figure.`,
    `The earned income credit of 2023 comes out ${apart(earned)} the IRS. For workers without children, whose number I match, it is ${apart(rowOf(earned, "None"))} the IRS's figure, and for families with three or more ${apart(rowOf(earned, "Three or more"))} it.`,
    `The larger credit that workers without children had in 2021 comes out ${apart(alone)} the IRS. One reason is unemployment pay. It counts as income and not as earnings, so it lowers this credit, and many more people had it in 2021 than in 2023, the year of the incomes in my file.`,
  ];
}
