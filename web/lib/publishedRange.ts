// A published figure that is a range. A source can print two ends and no single
// figure ("$100 billion to $200 billion"). The record then compares the
// calculator with one end, and a page that printed that end alone would show it
// as if it were somebody's score. A distance from one end of a rough range is
// also no measure of accuracy, so these pages say whether the figure is inside.
import { money, pct } from "./format";

/** Both ends of a published range, smaller effect first, as the export orders them. */
export type PublishedRange = readonly [number, number];

/** A range read from a snapshot, or null for a single figure and for snapshots that predate the field. */
export function rangeOrNull(value: unknown): [number, number] | null {
  if (!Array.isArray(value) || value.length !== 2) return null;
  const [near, far] = value;
  return Number.isFinite(near) && Number.isFinite(far) ? [near, far] : null;
}

/** A low and a high end, as the accuracy records keep them, in the order the pages print. */
export function smallerFirst(low: number, high: number): PublishedRange {
  return Math.abs(low) <= Math.abs(high) ? [low, high] : [high, low];
}

/** "-$100.0B to -$200.0B" for a range, "-$100.0B" for a single figure. */
export function publishedText(billions: number, range?: PublishedRange | null): string {
  return range ? `${money(range[0])} to ${money(range[1])}` : money(billions);
}

/** What the figure is, for the heading over it. */
export function publishedHeading(range?: PublishedRange | null): string {
  return range ? "Published range" : "Published score";
}

/** How far a figure lies outside a range, as a percentage of the nearer end; 0 inside it. */
export function outsideRangePct(figure: number, range: PublishedRange): number {
  const low = Math.min(...range);
  const high = Math.max(...range);
  if (figure >= low && figure <= high) return 0;
  const end = figure < low ? low : high;
  return (Math.abs(figure - end) / Math.abs(end)) * 100;
}

/** "inside the published range", or "12.3% outside the published range". */
export function rangePlace(figure: number, range: PublishedRange, of = "the published range"): string {
  const off = outsideRangePct(figure, range);
  return off === 0 ? `inside ${of}` : `${pct(off)} outside ${of}`;
}
