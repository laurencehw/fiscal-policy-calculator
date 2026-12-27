// The Generations page's inputs, shared by the sliders and the /api/olg route, and the
// sentences it builds from a result. Rates are percent on the page and fractions on the engine.
import type { OlgResult } from "@/lib/types";

export type OlgInput = { capital_tax_rate: number; payroll_tax_rate: number; replacement_rate: number };

export const OLG_SLIDERS = [
  { key: "capital_tax_rate", param: "capital", label: "Capital tax rate", min: 5, max: 60, step: 1, base: 30, help: "Effective tax on capital income, corporate and individual together." },
  { key: "replacement_rate", param: "replacement", label: "Social Security replacement rate", min: 0, max: 80, step: 5, base: 40, help: "Benefit as a share of the average wage." },
] as const;

export type OlgKey = (typeof OLG_SLIDERS)[number]["key"];

/**
 * The payroll tax has no slider, because it changes no result: hours of work are fixed, and the
 * general tax on wages that balances the budget moves the other way by as much. The route still
 * accepts a rate, and links made while there was a slider still carry one.
 */
export const OLG_PAYROLL = { key: "payroll_tax_rate", param: "payroll", min: 0, max: 20, base: 12.4 } as const;

/** Check a request body; return fractions for the engine, or a reason it was refused. */
export function validateOlg(body: unknown): OlgInput | string {
  if (!body || typeof body !== "object") return "Expected a JSON object.";
  const b: Record<string, unknown> = { [OLG_PAYROLL.key]: OLG_PAYROLL.base, ...body };
  const out: Partial<OlgInput> = {};
  for (const s of [...OLG_SLIDERS, OLG_PAYROLL]) {
    const v = b[s.key];
    if (typeof v !== "number" || !Number.isFinite(v)) return `${s.key} must be a number.`;
    if (v < s.min || v > s.max) return `${s.key} must be between ${s.min} and ${s.max} percent.`;
    out[s.key] = Math.round(v * 1e4) / 1e6;
  }
  return out as OlgInput;
}

/** Percent inputs from a /generations query; a bad or missing value keeps the baseline. */
export function olgFromQuery(params: URLSearchParams): Record<OlgKey, number> {
  const out = {} as Record<OlgKey, number>;
  for (const s of OLG_SLIDERS) {
    const n = numberIn(params, s.param);
    out[s.key] = n === null ? s.base : Math.max(s.min, Math.min(s.max, n));
  }
  return out;
}

/** The payroll rate an older link asks for, or null when it asks for none or for the starting one. */
export function payrollFromQuery(params: URLSearchParams): number | null {
  const n = numberIn(params, OLG_PAYROLL.param);
  return n === null || Math.abs(n - OLG_PAYROLL.base) < 0.05 ? null : n;
}

export function olgToQuery(values: Record<OlgKey, number>): string {
  return OLG_SLIDERS.map((s) => `${s.param}=${values[s.key]}`).join("&");
}

/** Whether two sets of rates are the same to the slider's own step. */
export function sameRates(a: Record<OlgKey, number>, b: Record<OlgKey, number>): boolean {
  return OLG_SLIDERS.every((s) => Math.abs(a[s.key] - b[s.key]) < 0.05);
}

/** "a capital tax rate of 20% instead of 30%", for each rate that is not at its starting value. */
export function changedRates(values: Record<OlgKey, number>): string {
  const pct = (n: number) => `${Number(n.toFixed(1))}%`;
  return OLG_SLIDERS.filter((s) => Math.abs(values[s.key] - s.base) >= 0.05)
    .map((s) => `a ${s.label.replace(/^Capital/, "capital")} of ${pct(values[s.key])} instead of ${pct(s.base)}`)
    .join(" and ");
}

function numberIn(params: URLSearchParams, name: string): number | null {
  const raw = params.get(name);
  const n = raw === null || raw.trim() === "" ? NaN : Number(raw);
  return Number.isFinite(n) ? n : null;
}

/** The tax on wages before and after, in percent with the payroll tax counted, or null if not sent. */
export function wageTax(longRun: NonNullable<OlgResult["long_run"]>): { from: number; to: number } | null {
  const { wage_tax_rate_baseline: from, wage_tax_rate_reform: to } = longRun;
  return typeof from === "number" && typeof to === "number" ? { from: from * 100, to: to * 100 } : null;
}

/**
 * Why the economy and the people born later can move in opposite directions, or null when they
 * move together. For every setting of the two sliders the tax on wages is then what decides it,
 * and tests/test_olg.py checks that on the engine.
 */
export function againstTheEconomy(r: OlgResult): string | null {
  const last = r.welfare_by_birth_year?.at(-1);
  if (!r.long_run || !last || !wageTax(r.long_run)) return null;
  const gdp = r.long_run.gdp_pct;
  if (Math.abs(gdp) < 0.05 || Math.abs(last.pct) < 0.05 || gdp > 0 === last.pct > 0) return null;
  return gdp > 0
    ? "The economy is larger, but generations to come are worse off. They pay a higher tax on wages for their whole working lives, and it costs them more than the other changes bring."
    : "The economy is smaller, but generations to come are better off. They pay a lower tax on wages for their whole working lives, and it saves them more than the other changes cost.";
}
