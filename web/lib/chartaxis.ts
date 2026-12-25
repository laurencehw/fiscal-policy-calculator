// Vertical axes that reach zero, with labels that print each tick exactly.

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
