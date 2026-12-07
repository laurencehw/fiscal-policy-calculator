// Pure URL query parsing and serialization for /budget (fy, unit, view, basis, preset).

import type { BudgetAnatomyFile, BudgetBasis, BudgetUnit } from "./anatomy";

export type BudgetView = "sankey" | "debt" | "over-time";

export const BUDGET_VIEWS: readonly BudgetView[] = ["sankey", "debt", "over-time"] as const;

export const BUDGET_BASES: readonly BudgetBasis[] = ["baseline", "actual"] as const;

export type BudgetUrlState = {
  fy: number | null;
  unit: BudgetUnit | null;
  view: BudgetView | null;
  basis: BudgetBasis | null;
  preset: string | null;
};

export type SearchParamsLike =
  | Pick<URLSearchParams, "get">
  | string
  | Record<string, string | string[] | undefined>;

function readParam(searchParams: SearchParamsLike, key: string): string | null {
  if (typeof searchParams === "string") {
    const query = searchParams.startsWith("?") ? searchParams.slice(1) : searchParams;
    return new URLSearchParams(query).get(key);
  }
  if (typeof (searchParams as Pick<URLSearchParams, "get">).get === "function") {
    return (searchParams as Pick<URLSearchParams, "get">).get(key);
  }
  const raw = (searchParams as Record<string, string | string[] | undefined>)[key];
  if (Array.isArray(raw)) return raw[0] ?? null;
  return raw ?? null;
}

function isBudgetView(value: string): value is BudgetView {
  return value === "sankey" || value === "debt" || value === "over-time";
}

function isBudgetBasis(value: string): value is BudgetBasis {
  return value === "baseline" || value === "actual";
}

/**
 * Parse /budget URL query parameters against the data file's fiscal-year range.
 * Invalid fy, unit, view, or basis values are ignored (returned as null).
 */
export function parseBudgetParams(
  searchParams: SearchParamsLike,
  file: Pick<BudgetAnatomyFile, "first_year" | "last_year">,
): BudgetUrlState {
  const rawFy = readParam(searchParams, "fy")?.trim() ?? "";
  let fy: number | null = null;
  if (/^\d+$/.test(rawFy)) {
    const parsed = Number(rawFy);
    if (
      Number.isInteger(parsed) &&
      parsed >= file.first_year &&
      parsed <= file.last_year
    ) {
      fy = parsed;
    }
  }

  const rawUnit = readParam(searchParams, "unit")?.trim() ?? "";
  const unit: BudgetUnit | null =
    rawUnit === "dollars" ? "dollars" : rawUnit === "gdp" ? "pct_gdp" : null;

  const rawView = readParam(searchParams, "view")?.trim() ?? "";
  const view: BudgetView | null = isBudgetView(rawView) ? rawView : null;

  const rawBasis = readParam(searchParams, "basis")?.trim() ?? "";
  const basis: BudgetBasis | null = isBudgetBasis(rawBasis) ? rawBasis : null;

  const rawPreset = readParam(searchParams, "preset")?.trim() ?? "";
  const preset = rawPreset.length > 0 ? rawPreset : null;

  return { fy, unit, view, basis, preset };
}

/**
 * Serialize /budget URL state in a stable parameter order (fy, unit, view, basis, preset).
 * Returns "" when no parameters are active, otherwise a leading "?" query string.
 */
export function buildBudgetQuery(state: Partial<BudgetUrlState>): string {
  const params = new URLSearchParams();

  if (typeof state.fy === "number" && Number.isInteger(state.fy)) {
    params.set("fy", String(state.fy));
  }
  if (state.unit === "dollars") {
    params.set("unit", "dollars");
  } else if (state.unit === "pct_gdp") {
    params.set("unit", "gdp");
  }
  if (state.view && isBudgetView(state.view)) {
    params.set("view", state.view);
  }
  if (state.basis && isBudgetBasis(state.basis)) {
    params.set("basis", state.basis);
  }
  const preset = state.preset?.trim() ?? "";
  if (preset.length > 0) {
    params.set("preset", preset);
  }

  const qs = params.toString();
  return qs ? `?${qs}` : "";
}
