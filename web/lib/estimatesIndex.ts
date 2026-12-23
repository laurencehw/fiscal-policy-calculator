// Pure helpers for the /estimates index page. No file reads, and nothing is
// computed across organizations beyond counting records, organizations and proposals.
import { REASONS, plottedRecords, reasonsFor, type CalculatorLawVintage } from "./houses";
import type { FigureTierKey } from "./tiers";
import type { DivergenceReasonCode, EstimatesFile, PresetEstimates } from "./types";

const REASON_ORDER = Object.keys(REASONS) as DivergenceReasonCode[];

export type IndexEntry = {
  presetId: string;
  name: string;
  modelBillions: number;
  budgetWindow: string;
  tierKey: FigureTierKey;
  lawVintage: CalculatorLawVintage | null;
  estimates: PresetEstimates;
  organizations: string[];
};

export type FilterOption = {
  code: string;
  label: string;
  proposals: number;
};

export type EstimatesFilterState = {
  org: string | null;
  reason: string | null;
};

function compareAscii(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/** Distinct estimator codes for one preset, in the order plottedRecords returns them. */
export function entryOrganizations(estimates: PresetEstimates): string[] {
  const seen = new Set<string>();
  const orgs: string[] = [];
  for (const rec of plottedRecords(estimates.estimates)) {
    if (!seen.has(rec.estimator)) {
      seen.add(rec.estimator);
      orgs.push(rec.estimator);
    }
  }
  return orgs;
}

/** Distinct reason codes carried by at least one record in an entry, in canonical order. */
export function entryReasonCodes(entry: IndexEntry): DivergenceReasonCode[] {
  const seen = new Set<DivergenceReasonCode>();
  const calc = { window: entry.budgetWindow, lawVintage: entry.lawVintage };
  for (const rec of entry.estimates.estimates) {
    for (const reason of reasonsFor(rec, calc)) {
      seen.add(reason.code);
    }
  }
  return REASON_ORDER.filter((code) => seen.has(code));
}

/** Order proposals by number of organizations descending, then alphabetically by name. */
export function orderEntries(entries: readonly IndexEntry[]): IndexEntry[] {
  return [...entries].sort(
    (a, b) =>
      b.organizations.length - a.organizations.length ||
      a.name.localeCompare(b.name, "en") ||
      compareAscii(a.presetId, b.presetId),
  );
}

/** Assemble ordered index entries from an exported EstimatesFile and a preset lookup. */
export function buildIndexEntries(
  file: EstimatesFile | null,
  lookupPreset: (presetId: string) => {
    name: string;
    modelBillions: number;
    budgetWindow: string;
    tierKey: FigureTierKey;
    lawVintage: CalculatorLawVintage | null;
  } | null,
): IndexEntry[] {
  if (!file) return [];
  const entries: IndexEntry[] = [];
  for (const [presetId, estimates] of Object.entries(file.presets)) {
    if (estimates.estimates.length === 0) continue;
    const meta = lookupPreset(presetId);
    if (!meta) continue;
    entries.push({
      presetId,
      ...meta,
      estimates,
      organizations: entryOrganizations(estimates),
    });
  }
  return orderEntries(entries);
}

/** Counts of records, distinct organizations, and proposals across the index. */
export function indexCounts(entries: readonly IndexEntry[]): {
  records: number;
  organizations: number;
  proposals: number;
} {
  let records = 0;
  const orgs = new Set<string>();
  for (const entry of entries) {
    records += entry.estimates.estimates.length;
    for (const rec of entry.estimates.estimates) {
      orgs.add(rec.estimator);
    }
  }
  return { records, organizations: orgs.size, proposals: entries.length };
}

/** Plain counts sentence for the /estimates header. */
export function indexCountsSentence(counts: {
  records: number;
  organizations: number;
  proposals: number;
}): string {
  const { records, organizations, proposals } = counts;
  return (
    `${records} published ${records === 1 ? "figure" : "figures"} ` +
    `from ${organizations} ${organizations === 1 ? "organization" : "organizations"} ` +
    `across ${proposals} ${proposals === 1 ? "proposal" : "proposals"}.`
  );
}

/** Distinct organizations across entries, ordered by label, with proposal counts. */
export function organizationOptions(entries: readonly IndexEntry[]): FilterOption[] {
  const byCode = new Map<string, { label: string; proposals: number }>();
  for (const entry of entries) {
    const seenInEntry = new Set<string>();
    for (const rec of entry.estimates.estimates) {
      const existing = byCode.get(rec.estimator);
      if (!existing) {
        byCode.set(rec.estimator, { label: rec.estimator_label, proposals: 1 });
        seenInEntry.add(rec.estimator);
      } else if (!seenInEntry.has(rec.estimator)) {
        existing.proposals += 1;
        seenInEntry.add(rec.estimator);
      }
    }
  }
  return [...byCode.entries()]
    .map(([code, { label, proposals }]) => ({ code, label, proposals }))
    .sort((a, b) => a.label.localeCompare(b.label, "en") || compareAscii(a.code, b.code));
}

/** Divergence reasons carried by at least one record in at least one entry, with proposal counts. */
export function reasonOptions(
  entries: readonly IndexEntry[],
): { code: DivergenceReasonCode; label: string; proposals: number }[] {
  const counts = new Map<DivergenceReasonCode, number>();
  for (const entry of entries) {
    for (const code of entryReasonCodes(entry)) {
      counts.set(code, (counts.get(code) ?? 0) + 1);
    }
  }
  return REASON_ORDER.filter((code) => (counts.get(code) ?? 0) > 0).map((code) => ({
    code,
    label: REASONS[code].label,
    proposals: counts.get(code) ?? 0,
  }));
}

/** Parse ?org= and ?reason= from a query string. */
export function parseEstimatesQuery(search: string): EstimatesFilterState {
  const params = new URLSearchParams(search);
  const org = params.get("org")?.trim() || null;
  const reason = params.get("reason")?.trim() || null;
  return { org, reason };
}

/** Serialize a filter state to a query string, or "" when no filter is set. */
export function estimatesQueryString(filter: EstimatesFilterState): string {
  const params = new URLSearchParams();
  if (filter.org) params.set("org", filter.org);
  if (filter.reason) params.set("reason", filter.reason);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

/** Drop any org or reason code that is not present in the entries. */
export function sanitizeFilter(
  filter: EstimatesFilterState,
  entries: readonly IndexEntry[],
): EstimatesFilterState {
  const validOrgs = new Set<string>();
  const validReasons = new Set<string>();
  for (const entry of entries) {
    for (const rec of entry.estimates.estimates) {
      validOrgs.add(rec.estimator);
    }
    for (const code of entryReasonCodes(entry)) {
      validReasons.add(code);
    }
  }
  return {
    org: filter.org && validOrgs.has(filter.org) ? filter.org : null,
    reason: filter.reason && validReasons.has(filter.reason) ? filter.reason : null,
  };
}

/** True when the entry satisfies the active org filter, reason filter, or both. */
export function entryMatches(entry: IndexEntry, filter: EstimatesFilterState): boolean {
  if (filter.org !== null) {
    const hasOrg = entry.estimates.estimates.some((rec) => rec.estimator === filter.org);
    if (!hasOrg) return false;
  }
  if (filter.reason !== null) {
    const reasons = entryReasonCodes(entry);
    if (!reasons.includes(filter.reason as DivergenceReasonCode)) return false;
  }
  return true;
}
