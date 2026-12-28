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

/**
 * What one point of the top rate comes to in the calculator over the ten years before
 * anybody responds, in billions. `tests/test_sealed_battery.py` works it out.
 */
export const POINT_BEFORE_RESPONSES = 204.6;

export type Lesson = { title: string; text: string };

const published = (battery: SealedBattery, id: string): number | null =>
  battery.rows.find((row) => row.case_id === id)?.published_10yr_billions ?? null;

/** The published amount and the calculator's for one point of a rate change, without their signs. */
function perPoint(battery: SealedBattery, option: { id: string; points: number }) {
  const row = battery.rows.find((r) => r.case_id === option.id);
  if (!row || row.model_10yr_billions === undefined) return null;
  const theirs = Math.abs(row.published_10yr_billions) / option.points;
  const mine = Math.abs(row.model_10yr_billions) / option.points;
  return { theirs, mine, gap: `${Math.round(Math.abs(mine / theirs - 1) * 100)}% ${mine < theirs ? "under" : "over"}` };
}

/** Money without its sign. */
const size = (billions: number): string => money(Math.abs(billions)).replace(/^[+-]/, "");

/** The calculator has one amount for a point of the top rate, up or down, and Tax Foundation has two. */
export function cutLesson(battery: SealedBattery): Lesson | null {
  const cut = perPoint(battery, CUT);
  const rise = perPoint(battery, RISE);
  if (cut === null || rise === null) return null;
  return {
    title: "The cut in the top rate comes out too small, and the rise too large.",
    text:
      `Once people respond, the calculator has ${size(cut.mine)} for each point of the top rate, up or down. Tax Foundation has ` +
      `${size(cut.theirs)} a point for the cut to 35% and ${size(rise.theirs)} a point for the rise to 50%, and its pages do not say why ` +
      `the two are so far apart. So the calculator is ${cut.gap} on the cut and ${rise.gap} on the rise. The response is not the main ` +
      `reason for the gap on the cut. Before anybody responds the calculator has ${size(POINT_BEFORE_RESPONSES)} a point, from the income ` +
      "that CBO projects for the top bracket, and that is about two-thirds of Tax Foundation's amount. Read the calculator's rate cuts " +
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
