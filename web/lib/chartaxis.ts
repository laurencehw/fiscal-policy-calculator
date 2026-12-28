// Vertical axes that reach zero, with labels that print each tick exactly, and the look of every axis's text.

/** The text on a chart's axes: the site's label font, at one size on every chart. */
export const AXIS_TEXT = { fill: "var(--muted)", fontSize: 13, fontFamily: "var(--label)" };

/** The room to the right of a line that ends in a labeled year. Half of that label stands beyond the last point. */
export const LAST_YEAR = 18;

/** The average width of a character of AXIS_TEXT, in pixels. */
const CHARACTER = 7.4;

const longest = (texts: string[]) => Math.max(0, ...texts.map((text) => text.length)) * CHARACTER;

/**
 * The width of a vertical axis with these labels. Eight characters fit in the usual 64 pixels. The start of a longer
 * label would be cut off, and with it the sign that says whether people pay more or less.
 */
export function labelRoom(labels: string[]): number {
  return Math.max(64, Math.ceil(longest(labels)) + 4);
}

/**
 * How the names under a chart's bars are set. They stay level while each fits in the space of its own bar, on more
 * than one line if the name has spaces. Where a word is too wide for that, on a phone or with many groups, all of
 * them are turned, and the axis is as tall as the longest needs.
 */
export function nameAxis(names: string[], barSpace: number): { turned: boolean; height: number } {
  if (longest(names.flatMap((name) => name.split(" "))) + 6 <= barSpace) {
    return { turned: false, height: longest(names) + 6 > barSpace ? 40 : 26 };
  }
  return { turned: true, height: Math.ceil(longest(names) * Math.SQRT1_2) + 16 };
}

/** Round tick marks for an axis that runs from zero (or below it) to the data's far end. */
export function zeroAxis(values: number[], target = 4): { ticks: number[] } {
  const lo = Math.min(0, ...values);
  const hi = Math.max(0, ...values);
  const span = hi - lo || 1;
  const raw = span / target;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 2.5, 5, 10].find((m) => m * mag >= raw) ?? 10) * mag;
  const start = Math.floor(lo / step) * step;
  const ticks: number[] = [];
  for (let t = start; t <= hi + step * 1e-9; t += step) ticks.push(Math.round(t / step) * step);
  if (ticks[ticks.length - 1] < hi) ticks.push(ticks[ticks.length - 1] + step);
  return { ticks };
}

/** The fewest decimals that print every tick exactly, so that even steps read as even. */
export function tickDigits(ticks: number[]): number {
  let digits = 0;
  while (digits < 8 && ticks.some((t) => Math.abs(t * 10 ** digits - Math.round(t * 10 ** digits)) > 1e-6)) digits++;
  return digits;
}

/** Range, ticks and labels for a chart's vertical axis, in percent unless `label` says otherwise. */
export function verticalAxis(
  values: number[],
  label: (tick: number, digits: number) => string = (tick, digits) => `${tick.toFixed(digits)}%`,
) {
  const { ticks } = zeroAxis(values);
  const digits = tickDigits(ticks);
  return {
    domain: [ticks[0], ticks[ticks.length - 1]] as [number, number],
    ticks,
    tickFormatter: (tick: number) => label(tick, digits),
  };
}
