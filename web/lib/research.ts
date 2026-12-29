// The research layer: frozen snapshots of the site's exported figures (written
// by scripts/site_snapshots.py into site_data/snapshots/ whenever anything a
// snapshot holds changes) and the read-only JSON API under /api/v1 that serves
// them. Everything the API returns comes from a snapshot file, so "the current
// figures" are simply the newest snapshot and a researcher who saved an old
// link can always get the same numbers back.

import { presetDisplayName } from "./format";
import type { ErrataEntry, Parameter } from "./types";

export const API_VERSION = "v1";
export const API_BASE = `/api/${API_VERSION}`;

export type SnapshotIndexEntry = {
  id: string;
  schema: string | null;
  scores_date: string;
  scores_fingerprint: string;
  file: string;
  sha256: string;
  bytes: number;
  presets: number;
  build_rows: number;
  previous_snapshot_id: string | null;
  previous_sha256: string | null;
  source_commit: string | null;
};

export type SnapshotIndex = { note: string; snapshots: SnapshotIndexEntry[] };

export const INDEX_NOTE =
  "One frozen snapshot whenever anything a snapshot holds changes, oldest first. A snapshot is never rewritten. Each records the sha256 of the one before it, and each new one names the commit that produced it. Where one scores date has several snapshots, the last is what the site showed at the end of that day.";

/**
 * Oldest first: by scores date, then by each snapshot's previous_snapshot_id
 * chain within a day, then by id. scripts/site_snapshots.py orders the same way.
 */
export function orderSnapshots(entries: SnapshotIndexEntry[]): SnapshotIndexEntry[] {
  const byId = new Map(entries.map((entry) => [entry.id, entry]));
  const depth = (entry: SnapshotIndexEntry): number => {
    const seen = new Set<string>();
    let count = 0;
    let current = entry;
    for (;;) {
      const parent = byId.get(current.previous_snapshot_id ?? "");
      if (!parent || parent.scores_date !== entry.scores_date || seen.has(parent.id)) return count;
      seen.add(parent.id);
      count += 1;
      current = parent;
    }
  };
  return [...entries].sort(
    (a, b) => a.scores_date.localeCompare(b.scores_date) || depth(a) - depth(b) || a.id.localeCompare(b.id),
  );
}

type Num = number | null;

export type SnapshotPreset = {
  id: string;
  name: string;
  display_name?: string;
  law_status: string | null;
  /** What an archived tariff score is a change from (from December 2026); null on a score against CBO's baseline. */
  scored_against?: string | null;
  /** The tariffs in force that a live tariff score starts from (from 27 December 2026); null elsewhere. */
  starts_from?: string | null;
  published: {
    billions: Num;
    source: string | null;
    date: string | null;
    is_published_score: boolean | null;
    /** Both ends where the source prints a range and no single figure (since 24 Dec 2026); `billions` is then one end. */
    range_billions?: [number, number] | null;
  };
  conventional: {
    budget_window: string | null;
    baseline_vintage: string | null;
    ten_year_deficit_impact?: Num;
    static_revenue_effect?: Num;
    behavioral_offset?: Num;
    final_static_effect?: Num;
    year_by_year: Record<string, Num>[];
  };
  dynamic: {
    model: string | null;
    dynamic_adjusted_impact?: Num;
    ten_year_deficit_impact?: Num;
    revenue_feedback?: Num;
    interest_on_existing_debt?: Num;
    debt_service?: Num;
    gdp_effect?: Num;
    employment_effect?: Num;
    year_by_year: Record<string, Num>[];
  };
  error_band: Record<string, unknown>;
};

export type SnapshotValidationRow = {
  policy_id: string;
  policy_name: string;
  tier: "out_of_sample" | "fitted" | "reconstruction" | "retired";
  category: string;
  budget_window: string | null;
  /** The window the calculator was run on for this row (since 23 Dec 2026). Older snapshots lack it. */
  scored_window?: string | null;
  scored_baseline?: string | null;
  published_billions: Num;
  published_range_low_billions: Num;
  published_range_high_billions: Num;
  calculator_billions: Num;
  abs_percent_difference: Num;
  source: string | null;
  source_date: string | null;
  source_url: string | null;
  provenance: string | null;
  is_published_score: boolean;
};

export type Snapshot = {
  schema: string;
  id: string;
  scores_date: string;
  scores_fingerprint: string;
  export_schema_version: number | null;
  baseline_vintages: string[];
  budget_windows: string[];
  sign_convention: string | null;
  units: string;
  fingerprint_covers: string;
  repository: string;
  license: string;
  source_commit?: string;
  source_tree_dirty?: boolean;
  previous_snapshot_id?: string;
  previous_sha256?: string | null;
  presets: SnapshotPreset[];
  build_catalog: Record<string, unknown>[];
  validation: Record<string, unknown> | null;
  parameters?: Parameter[];
  errata?: ErrataEntry[];
  /** Build's measured interactions (since 12 Dec 2026). Older snapshots lack it. */
  package_joint?: { measurable: string[]; pairs: SnapshotJointPair[] };
};

export type SnapshotJointPair = {
  a: string;
  b: string;
  kind: "interacting" | "structurally_additive" | "no_overlap" | "unmodelled";
  share: number | null;
  reference: string | null;
  method?: "microsim" | "calculator" | null;
};

/**
 * One Build row as a snapshot records it. The package-rule and current-law fields
 * arrived on 12 Dec 2026 (outside review, task 07), ``scored_against`` on
 * 23 Dec 2026 and ``starts_from`` on 27 Dec 2026; older snapshots lack them.
 */
export type SnapshotBuildRow = {
  build_id: string;
  label: string;
  area: string;
  list_price_billions: number | null;
  source: string | null;
  source_date: string | null;
  is_published_score: boolean | null;
  /** Both ends where the source prints a range and no single figure (since 24 Dec 2026). */
  published_range_billions?: [number, number] | null;
  illustrative: boolean | null;
  law_status: string | null;
  exclusive_groups?: string[];
  subsumes?: string[];
  pre_2025_law?: boolean;
  scored_against?: string | null;
  starts_from?: string | null;
  current_law?: { kind: "already_law" | "same_as" | "not_computed"; same_as: string | null; reason: string | null } | null;
};

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const ID = /^\d{4}-\d{2}-\d{2}-[0-9a-f]{12}$/;

/** The newest snapshot in the index, or null when there are none. */
export function latestEntry(index: SnapshotIndex): SnapshotIndexEntry | null {
  return index.snapshots.length ? index.snapshots[index.snapshots.length - 1] : null;
}

/**
 * Which snapshot a reference names: "latest", a full id ("2026-11-19-c504675255ed"),
 * or a scores date, which resolves to that day's last snapshot, the figures the
 * site showed at the end of it. A `v=` stamp on a share link is such a date.
 */
export function resolveSnapshot(index: SnapshotIndex, ref: string): SnapshotIndexEntry | null {
  const text = ref.trim();
  if (text === "latest") return latestEntry(index);
  if (ID.test(text)) return index.snapshots.find((entry) => entry.id === text) ?? null;
  if (DATE.test(text)) {
    const sameDay = index.snapshots.filter((entry) => entry.scores_date === text);
    return sameDay.length ? sameDay[sameDay.length - 1] : null;
  }
  return null;
}

/** Every reference the API answers for: each id, each date that has a snapshot, and "latest". */
export function snapshotRefs(index: SnapshotIndex): string[] {
  const dates = [...new Set(index.snapshots.map((entry) => entry.scores_date))];
  return [...index.snapshots.map((entry) => entry.id), ...dates, ...(index.snapshots.length ? ["latest"] : [])];
}

/** One line per preset for /api/v1/presets: the headline figures and where the full record is. */
/** A preset's name without the emoji the app's labels open with ("🏛️ TCJA Full Extension"). */
export function plainName(name: string): string {
  return name.replace(/^[^\p{L}\p{N}(]+/u, "").trim() || name;
}

export function presetSummaries(snapshot: Snapshot, site: string) {
  return snapshot.presets.map((item) => ({
    id: item.id,
    name: plainName(item.name),
    display_name: presetDisplayName(item),
    law_status: item.law_status,
    scored_against: item.scored_against ?? null,
    starts_from: item.starts_from ?? null,
    budget_window: item.conventional.budget_window,
    baseline_vintage: item.conventional.baseline_vintage,
    conventional_billions: item.conventional.ten_year_deficit_impact ?? null,
    dynamic_billions: item.dynamic.dynamic_adjusted_impact ?? null,
    // Only a score someone published. The repository's own estimates sit in the preset
    // file for reference, but a field named published_billions must not carry one.
    published_billions: item.published.is_published_score === false ? null : item.published.billions,
    // Both ends where the source prints a range; published_billions is then the end nearer zero.
    published_range_billions: item.published.range_billions ?? null,
    published_source: item.published.is_published_score === false ? null : item.published.source,
    api_url: `${site}${API_BASE}/presets/${item.id}`,
    page_url: `${site}/explore/${item.id}?v=${snapshot.id}`,
  }));
}

/** The fields every API response opens with, so a saved file says where and when it came from. */
export function provenance(snapshot: Snapshot, site: string) {
  return {
    api_version: API_VERSION,
    snapshot_id: snapshot.id,
    scores_date: snapshot.scores_date,
    source_commit: snapshot.source_commit ?? null,
    source_tree_dirty: snapshot.source_tree_dirty ?? false,
    scores_fingerprint: snapshot.scores_fingerprint,
    snapshot_url: `${site}${API_BASE}/snapshots/${snapshot.id}`,
    documentation: `${site}/data`,
    sign_convention: snapshot.sign_convention,
    units: snapshot.units,
    license: snapshot.license,
  };
}

/** The snapshot's validation block without its row-level ledger (which has its own endpoint). */
export function validationSummary(snapshot: Snapshot): Record<string, unknown> | null {
  if (!snapshot.validation) return null;
  const rest: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(snapshot.validation)) {
    if (key !== "rows") rest[key] = value;
  }
  return rest;
}

export type ValidationRowsPayload = {
  note: string;
  tiers: Record<string, number>;
  rows: SnapshotValidationRow[];
  sealed_rows?: Record<string, unknown>[];
};

/** The benchmark rows and per-tier counts from a snapshot, plus sealed check rows when present. */
export function validationRows(snapshot: Snapshot): ValidationRowsPayload {
  const validation = snapshot.validation;
  const rawRows =
    validation && Array.isArray(validation.rows) ? (validation.rows as SnapshotValidationRow[]) : null;
  const sealed =
    validation && validation.sealed && typeof validation.sealed === "object"
      ? (validation.sealed as Record<string, unknown>)
      : null;
  const sealedRows = sealed && Array.isArray(sealed.rows) ? (sealed.rows as Record<string, unknown>[]) : null;

  if (!rawRows) {
    return {
      note: "The newest snapshot predates row-level export, so rows is empty. Once exported, report the tiers separately (fitted rows are set from existing figures for the policy, so their gaps are not a test) and filter on each row's tier field locally.",
      tiers: {},
      rows: [],
      ...(sealedRows ? { sealed_rows: sealedRows } : {}),
    };
  }

  const tiers: Record<string, number> = {};
  for (const row of rawRows) {
    tiers[row.tier] = (tiers[row.tier] ?? 0) + 1;
  }
  return {
    note: "Report the tiers separately. Fitted rows are set from existing figures for the policy, so their gaps are not a test, and sealed_rows, when present, are a separate tier that is never pooled with the others. A row whose is_published_score is false is compared with an older reference figure that no document prints. This endpoint is static, so filter on each row's tier field locally.",
    tiers,
    rows: rawRows,
    ...(sealedRows ? { sealed_rows: sealedRows } : {}),
  };
}

export const PARAMETERS_NOTE =
  "Every parameter is exported from the code path the calculator scores with, alongside its provenance and source.";

export const PARAMETERS_FALLBACK_NOTE =
  "The newest snapshot predates this export, so the list is empty until the next snapshot is written.";

/** The parameter registry from a snapshot, with an empty-list fallback for older snapshots. */
export function snapshotParameters(snapshot: Snapshot): { note: string; parameters: Parameter[] } {
  if (Array.isArray(snapshot.parameters)) {
    return { note: PARAMETERS_NOTE, parameters: snapshot.parameters };
  }
  return { note: PARAMETERS_FALLBACK_NOTE, parameters: [] };
}

export const ERRATA_NOTE =
  "Permanent record of verified corrections to the model, published targets, bill tracker or pages, newest first.";

export const ERRATA_FALLBACK_NOTE =
  "The newest snapshot predates this export, so the list is empty until the next snapshot is written.";

/** The permanent errata record from a snapshot, with an empty-list fallback for older snapshots. */
export function snapshotErrata(snapshot: Snapshot): { note: string; entries: ErrataEntry[] } {
  if (Array.isArray(snapshot.errata)) {
    return { note: ERRATA_NOTE, entries: snapshot.errata };
  }
  return { note: ERRATA_FALLBACK_NOTE, entries: [] };
}

/** The API's front door: what each endpoint returns. */
export function apiDirectory(index: SnapshotIndex, site: string) {
  const latest = latestEntry(index);
  const base = `${site}${API_BASE}`;
  return {
    name: "Fiscal Policy Calculator data API",
    api_version: API_VERSION,
    documentation: `${site}/data`,
    read_only: true,
    authentication: "none",
    latest_snapshot: latest ? { id: latest.id, scores_date: latest.scores_date, url: `${base}/snapshots/${latest.id}` } : null,
    snapshots: index.snapshots.length,
    endpoints: [
      { path: `${API_BASE}`, returns: "This list." },
      { path: `${API_BASE}/presets`, returns: "Every proposal on Explore with its ten-year figures, from the latest snapshot." },
      { path: `${API_BASE}/presets/{id}`, returns: "One proposal in full: components, year-by-year paths, published score and error range (error_band)." },
      { path: `${API_BASE}/build`, returns: "Build's list prices, from the latest snapshot." },
      { path: `${API_BASE}/validation`, returns: "The averages on the Audit page for each group of checks, the blind tests (sealed) included, and by kind of policy, from the latest snapshot." },
      { path: `${API_BASE}/validation/rows`, returns: "Every comparison with its group (tier), plus the blind tests (sealed_rows) when present, from the latest snapshot." },
      { path: `${API_BASE}/parameters`, returns: "The elasticities, multipliers, shares and rates the calculator runs on, from the latest snapshot." },
      { path: `${API_BASE}/errata`, returns: "The permanent record of corrections, from the latest snapshot." },
      { path: `${API_BASE}/snapshots`, returns: "Every frozen snapshot, oldest first, with its sha256." },
      { path: `${API_BASE}/snapshots/{ref}`, returns: "One snapshot in full. ref is a snapshot id, a scores date (that day's last snapshot) or latest." },
    ],
    sign_convention: "Billions of dollars over the budget window; positive increases the deficit, negative reduces it.",
  };
}
