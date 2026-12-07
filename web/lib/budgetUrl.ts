// Pure URL query parsing and serialization for /budget (fy, unit, view, basis, fund, preset).

import {
  PRESET_NODE_MAP,
  type BudgetAnatomyFile,
  type BudgetBasis,
  type BudgetFundView,
  type BudgetUnit,
} from "./anatomy";

export type BudgetView = "sankey" | "debt" | "holders" | "over-time" | "tax-expenditures";

export const BUDGET_VIEWS: readonly BudgetView[] = [
  "sankey",
  "debt",
  "holders",
  "over-time",
  "tax-expenditures",
] as const;

export const BUDGET_BASES: readonly BudgetBasis[] = ["baseline", "actual"] as const;

export const BUDGET_FUND_VIEWS: readonly BudgetFundView[] = ["unified", "split"] as const;

/** Maximum number of presets carried in a /budget?preset=a,b URL. */
export const MAX_BUDGET_PRESETS = 12;

const KNOWN_BUDGET_PRESET_IDS: ReadonlySet<string> = new Set(Object.keys(PRESET_NODE_MAP));

export type BudgetUrlState = {
  fy: number | null;
  unit: BudgetUnit | null;
  view: BudgetView | null;
  basis: BudgetBasis | null;
  fund: BudgetFundView | null;
  presets: string[];
};

export type SearchParamsLike =
  | Pick<URLSearchParams, "get">
  | string
  | Record<string, string | string[] | undefined>;

export type ParseBudgetParamsOptions = {
  /** Allowed preset ids; defaults to the keys of PRESET_NODE_MAP. */
  knownPresets?: ReadonlySet<string> | readonly string[];
  /** Maximum number of presets to keep; defaults to MAX_BUDGET_PRESETS (12). */
  maxPresets?: number;
};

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
  return (
    value === "sankey" ||
    value === "debt" ||
    value === "holders" ||
    value === "over-time" ||
    value === "tax-expenditures"
  );
}

function isBudgetBasis(value: string): value is BudgetBasis {
  return value === "baseline" || value === "actual";
}

function isBudgetFundView(value: string): value is BudgetFundView {
  return value === "unified" || value === "split";
}

/**
 * Parse a comma-separated preset query value, preserving order, dropping unknown
 * or duplicate ids, and capping at maxPresets (default 12).
 */
export function parsePresetList(
  raw: string | null | undefined,
  opts: ParseBudgetParamsOptions = {},
): string[] {
  if (!raw) return [];
  const known: ReadonlySet<string> =
    opts.knownPresets === undefined
      ? KNOWN_BUDGET_PRESET_IDS
      : "has" in opts.knownPresets
        ? opts.knownPresets
        : new Set(opts.knownPresets);
  const cap = Math.max(0, opts.maxPresets ?? MAX_BUDGET_PRESETS);
  if (cap === 0) return [];

  const seen = new Set<string>();
  const out: string[] = [];
  for (const piece of raw.split(",")) {
    const id = piece.trim();
    if (!id || seen.has(id) || !known.has(id)) continue;
    seen.add(id);
    out.push(id);
    if (out.length >= cap) break;
  }
  return out;
}

/**
 * Parse /budget URL query parameters against the data file's fiscal-year range.
 * Invalid fy, unit, view, basis, or fund values are ignored (returned as null).
 * Unknown or duplicate preset ids are dropped while preserving order.
 */
export function parseBudgetParams(
  searchParams: SearchParamsLike,
  file: Pick<BudgetAnatomyFile, "first_year" | "last_year">,
  opts: ParseBudgetParamsOptions = {},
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

  const rawFund = readParam(searchParams, "fund")?.trim() ?? "";
  const fund: BudgetFundView | null = isBudgetFundView(rawFund) ? rawFund : null;

  const presets = parsePresetList(readParam(searchParams, "preset"), opts);

  return { fy, unit, view, basis, fund, presets };
}

/**
 * Serialize /budget URL state in a stable parameter order (fy, unit, view, basis, fund, preset).
 * Multiple preset ids are comma-joined in order; single-id URLs stay ?preset=<id>.
 * Returns "" when no parameters are active, otherwise a leading "?" query string.
 */
export function buildBudgetQuery(
  state: Partial<BudgetUrlState>,
  opts: { maxPresets?: number } = {},
): string {
  const parts: string[] = [];

  if (typeof state.fy === "number" && Number.isInteger(state.fy)) {
    parts.push(`fy=${encodeURIComponent(String(state.fy))}`);
  }
  if (state.unit === "dollars") {
    parts.push("unit=dollars");
  } else if (state.unit === "pct_gdp") {
    parts.push("unit=gdp");
  }
  if (state.view && isBudgetView(state.view)) {
    parts.push(`view=${encodeURIComponent(state.view)}`);
  }
  if (state.basis && isBudgetBasis(state.basis)) {
    parts.push(`basis=${encodeURIComponent(state.basis)}`);
  }
  if (state.fund && isBudgetFundView(state.fund)) {
    parts.push(`fund=${encodeURIComponent(state.fund)}`);
  }

  const cap = Math.max(0, opts.maxPresets ?? MAX_BUDGET_PRESETS);
  const seen = new Set<string>();
  const cleanPresets: string[] = [];
  if (cap > 0) {
    for (const rawId of state.presets ?? []) {
      const id = rawId.trim();
      if (!id || seen.has(id)) continue;
      seen.add(id);
      cleanPresets.push(encodeURIComponent(id));
      if (cleanPresets.length >= cap) break;
    }
  }
  if (cleanPresets.length > 0) {
    parts.push(`preset=${cleanPresets.join(",")}`);
  }

  return parts.length > 0 ? `?${parts.join("&")}` : "";
}
