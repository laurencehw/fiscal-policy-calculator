// What a ten-year path shows that its total does not: the years in which a
// proposal changes the deficit at all, and whether the calculator worked out one
// yearly amount and repeated it.

export type PathYear = { year: number; final_effect: number };

/** A smaller yearly amount prints as $0.0B. */
const PRINTS_AS_ZERO = 0.05;

/** The first and last fiscal years in which a proposal changes the deficit, or null when none does. */
export function activeYears(rows: readonly PathYear[]): { first: number; last: number } | null {
  const active = rows.filter((row) => Math.abs(row.final_effect) >= PRINTS_AS_ZERO);
  return active.length ? { first: active[0].year, last: active[active.length - 1].year } : null;
}

/**
 * "the deficit does not change before FY2030", for a yearly average taken over a
 * window that starts before the proposal does or runs on after it ends. Empty
 * when the proposal changes the deficit from the window's first year to its last.
 */
export function quietYears(rows: readonly PathYear[]): string {
  const active = activeYears(rows);
  if (!active) return "";
  const when = [
    active.first > rows[0].year ? `before FY${active.first}` : "",
    active.last < rows[rows.length - 1].year ? `after FY${active.last}` : "",
  ].filter(Boolean);
  return when.length ? `the deficit does not change ${when.join(" or ")}` : "";
}

/** Whether every year of the path carries the same amount. */
export function sameEveryYear(rows: readonly PathYear[]): boolean {
  const amounts = rows.map((row) => row.final_effect);
  const largest = Math.max(...amounts.map(Math.abs));
  return rows.length > 1 && largest > 0 && Math.max(...amounts) - Math.min(...amounts) <= largest / 1000;
}

/** The line under a chart whose ten bars are one amount. */
export const SAME_EVERY_YEAR_NOTE =
  "The calculator works out one yearly amount for this proposal and repeats it in all ten years, so this chart says nothing about timing.";
