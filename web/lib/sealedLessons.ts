import { money } from "./format";
import type { SealedBattery } from "./types";

/**
 * What the blind tests teach, for Audit. Each lesson describes a gap and changes
 * nothing, because a blind test is never used to fix the model.
 */

export const TAX_FOUNDATION_METHODS = "https://taxfoundation.org/wp-content/uploads/2026/07/ModelMeth26.pdf";

/** Points of rate in Tax Foundation's cut of the top rate to 35% and its rise to 50%. */
const CUT = { id: "tf3_opt1_top_rate_35", points: 2 };
const RISE = { id: "tf3_opt4_top_rate_50", points: 13 };
const GAINS = "tf3_opt8_cg_top_rate_30";

/**
 * What the calculator gives for the gains row when its elasticity stays the same at every
 * rate, in billions. `tests/test_sealed_battery.py` works it out.
 */
export const GAINS_WITH_ONE_ELASTICITY = -236.5;

export type Lesson = { title: string; text: string };

const published = (battery: SealedBattery, id: string): number | null =>
  battery.rows.find((row) => row.case_id === id)?.published_10yr_billions ?? null;

/** Money without its sign. */
const size = (billions: number): string => money(Math.abs(billions)).replace(/^[+-]/, "");

/** The top-rate cut is the largest miss, and Tax Foundation's own two figures don't fit one base. */
export function cutLesson(battery: SealedBattery): Lesson | null {
  const cut = published(battery, CUT.id);
  const rise = published(battery, RISE.id);
  if (cut === null || rise === null) return null;
  return {
    title: "The top-rate cut is understated by more than half.",
    text:
      "Even with no behavioral response, the calculator's base of ordinary income above the top bracket yields a little over half of " +
      "what Tax Foundation finds for each point of rate, so the gap comes from the base and not from the response. The rise to 50% on " +
      `the same bracket lands within 7%. For each point of rate Tax Foundation has ${size(cut / CUT.points)} for the cut and ` +
      `${size(rise / RISE.points)} for the rise, and its pages do not say why the two are so far apart. Read the calculator's rate cuts ` +
      "with more caution than its rate rises.",
  };
}

/** A large rise in the gains rate brings in almost nothing, because the elasticity grows with the rate. */
export function gainsLesson(battery: SealedBattery): Lesson | null {
  const theirs = published(battery, GAINS);
  if (theirs === null) return null;
  return {
    title: "A large rise in the capital gains rate brings in close to nothing here.",
    text:
      "The calculator's lasting elasticity is 0.72 at a 22% rate, from Dowd, McClelland and Muthitacharoen, and it grows with the rate. " +
      "The combined rate that brings in the most is then near 31%, so taking the top rate from 23.8% to 33.8% raises almost nothing once " +
      `people sell less. Tax Foundation finds ${money(theirs)}. Its description of its model gives 0.79 as the lasting elasticity, so the ` +
      "size is not the reason. It does not say whether the elasticity grows with the rate. With the same one at every rate, the " +
      `calculator would give ${money(GAINS_WITH_ONE_ELASTICITY)}.`,
  };
}
