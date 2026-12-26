// Draw a proposal on CBO's baseline. Deficit in the file keeps CBO's sign
// (negative is a deficit); every figure this module returns uses the site's
// convention, positive adds to the deficit or to the debt.

export type BaselineYear = {
  fiscal_year: number;
  deficit_billions: number;
  debt_held_by_public_billions: number;
  nominal_gdp_billions: number;
};

export type BaselineFile = {
  vintage: string;
  vintage_label: string;
  window: string;
  years: BaselineYear[];
};

export type Effect = { year: number; value: number };

export type PathPoint = {
  year: number;
  baselineDeficit: number;
  policyDeficit: number;
  baselineDebt: number;
  policyDebt: number;
  gdp: number;
};

/** Current law and the proposal, on the years the score and the baseline share. */
export function deficitPaths(years: BaselineYear[], effects: Effect[]): PathPoint[] {
  const byYear = new Map(effects.map((row) => [row.year, row.value]));
  let cumulative = 0;
  const points: PathPoint[] = [];
  for (const year of years) {
    const effect = byYear.get(year.fiscal_year);
    if (effect === undefined) continue;
    cumulative += effect;
    const baselineDeficit = -year.deficit_billions;
    points.push({
      year: year.fiscal_year,
      baselineDeficit,
      policyDeficit: baselineDeficit + effect,
      baselineDebt: year.debt_held_by_public_billions,
      policyDebt: year.debt_held_by_public_billions + cumulative,
      gdp: year.nominal_gdp_billions,
    });
  }
  return points;
}

export function sum(values: number[]): number {
  return values.reduce((total, value) => total + value, 0);
}

/** The proposal's ten-year effect is the gap between the two deficit paths. */
export function pathGap(points: PathPoint[]): number {
  return sum(points.map((row) => row.policyDeficit)) - sum(points.map((row) => row.baselineDeficit));
}

export function trillions(billions: number): string {
  const sign = billions < 0 ? "-" : "";
  return `${sign}$${(Math.abs(billions) / 1000).toFixed(1)}T`;
}

/** Short labels for the round ticks of an axis in billions. A $32,000B tick does not fit a phone. */
export function axisMoney(billions: number): string {
  if (!billions) return "$0";
  const sign = billions < 0 ? "-" : "";
  const abs = Math.abs(billions);
  return abs >= 1000 ? `${sign}$${abs / 1000}T` : `${sign}$${abs}B`;
}

/**
 * A ten-year figure as a share of GDP over the same years: the sum of the
 * annual effects over the sum of CBO's nominal GDP, which is how CBO states a
 * multi-year total against the economy. Null unless every year of the effect
 * is a year of the baseline, so a score on another window never borrows GDP
 * from the wrong decade.
 */
export function shareOfGdp(years: BaselineYear[], effects: Effect[]): number | null {
  if (!effects.length) return null;
  const gdp = new Map(years.map((row) => [row.fiscal_year, row.nominal_gdp_billions]));
  let effect = 0;
  let total = 0;
  for (const row of effects) {
    const g = gdp.get(row.year);
    if (g === undefined || g <= 0) return null;
    effect += row.value;
    total += g;
  }
  return (effect / total) * 100;
}

/**
 * "0.26% of GDP over FY2026-2035", with enough decimals that a small policy does not read
 * as zero. A share too small for three decimals reads "less than 0.001%".
 */
export function gdpShareLine(share: number, window: string): string {
  const abs = Math.abs(share);
  if (abs > 0 && abs < 0.0005) return `less than 0.001% of GDP over ${window}`;
  const digits = abs >= 1 ? 1 : abs >= 0.01 ? 2 : 3;
  return `${abs.toFixed(digits)}% of GDP over ${window}`;
}
