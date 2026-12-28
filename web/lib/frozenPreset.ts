// Pure view builder for replaying a preset from a frozen snapshot file.
// No React or Node imports so node:test can import and exercise it directly.
import { estimateIdentity, type EstimateIdentity, type IdentityResult } from "./identity";
import { shortLabel } from "./format";
import { rangeOrNull } from "./publishedRange";
import type { Snapshot, SnapshotPreset } from "./research";
import { checkStage, publishedStage, yearRows, type PublishedInfo, type YearRow } from "./scoreparts";
import { longDate } from "./share";
import type { FigureTierKey } from "./tiers";
import type { Credibility, YearlyEffect } from "./types";

export type FrozenPublished =
  | { kind: "published"; heading: string; figure: string; source: string; date: string | null; windowLine: string | null }
  | { kind: "unpublished"; line: string }
  | { kind: "none"; line: string };

export type FrozenCheck =
  | {
      recorded: true;
      tierKey: FigureTierKey;
      badge: string;
      line: string | null;
    }
  | { recorded: false };

export type FrozenView = {
  name: string;
  eyebrow: string;
  scoresDate: string;
  snapshotId: string;
  budgetWindow: string | null;
  baselineVintage: string | null;
  conventional: number | null;
  dynamic: number | null;
  dynamicModel: string | null;
  published: FrozenPublished;
  check: FrozenCheck;
  years: YearRow[];
  modelIdentity: EstimateIdentity;
  dynamicIdentity: EstimateIdentity;
  publishedIdentity: EstimateIdentity | null;
};

function strOrNull(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function strOrEmpty(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function numOrNull(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function numOrZero(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

/** Eyebrow from a snapshot's budget window and baseline vintage, omitting null parts. */
export function frozenEyebrow(budgetWindow: string | null, baselineVintage: string | null): string {
  const parts: string[] = [];
  if (budgetWindow) parts.push(budgetWindow);
  if (baselineVintage) parts.push(`CBO ${baselineVintage} baseline`);
  return parts.join(" · ");
}

/** Appends the snapshot's frozen date to an estimate identity's baseline phrase. */
export function frozenIdentity(identity: EstimateIdentity, scoresDate: string): EstimateIdentity {
  const suffix = `frozen ${longDate(scoresDate)}`;
  const baseline = identity.baseline ? `${identity.baseline}, ${suffix}` : suffix;
  return { ...identity, baseline };
}

export function credibilityFromBand(band: Record<string, unknown> | null | undefined): Credibility | null {
  if (!band || typeof band !== "object") return null;
  if (!("own_row_tier" in band)) return null;
  const tierRaw = band.own_row_tier;
  const errRaw = "own_row_abs_pct_error" in band ? band.own_row_abs_pct_error : null;
  const policyIdRaw = "own_row_policy_id" in band ? band.own_row_policy_id : null;
  if (tierRaw !== null && typeof tierRaw !== "string") return null;
  if (errRaw !== null && (typeof errRaw !== "number" || !Number.isFinite(errRaw))) return null;
  if (policyIdRaw !== null && typeof policyIdRaw !== "string") return null;
  return {
    category: "",
    evidence_type: strOrEmpty(band.evidence_type),
    class_label: strOrNull(band.class_label),
    n_tier1_rows: numOrZero(band.n_tier1_rows),
    mean_abs_pct_error: numOrNull(band.mean_abs_pct_error),
    max_abs_pct_error: numOrNull(band.max_abs_pct_error),
    uncertainty_low: numOrNull(band.uncertainty_low),
    uncertainty_high: numOrNull(band.uncertainty_high),
    outer_low: numOrNull(band.outer_low),
    outer_high: numOrNull(band.outer_high),
    no_band_reason: strOrEmpty(band.no_band_reason),
    own_row_policy_id: policyIdRaw,
    own_row_tier: tierRaw,
    own_row_tier_label: strOrNull(band.own_row_tier_label),
    own_row_abs_pct_error: errRaw,
    own_row_official_billions: numOrNull(band.own_row_official_billions),
    own_row_caption: "",
    own_row_model_billions: numOrNull(band.own_row_model_billions),
    own_row_window: strOrNull(band.own_row_window),
    own_row_scored_window: strOrNull(band.own_row_scored_window),
    own_row_scored_baseline: strOrNull(band.own_row_scored_baseline),
    own_row_scope_differs: strOrNull(band.own_row_scope_differs),
    no_score_reason: strOrNull(band.no_score_reason),
    own_row_range_billions: rangeOrNull(band.own_row_range_billions),
    limitations: [],
    caption: "",
    withheld_class: strOrNull(band.withheld_class),
    withheld_class_label: strOrNull(band.withheld_class_label),
  };
}

function toYearlyEffect(row: Record<string, number | null>): YearlyEffect | null {
  const year = numOrNull(row.year);
  if (year === null) return null;
  return {
    year,
    revenue_effect: numOrZero(row.revenue_effect),
    behavioral_offset: numOrZero(row.behavioral_offset),
    dynamic_feedback: numOrZero(row.dynamic_feedback),
    final_effect: numOrZero(row.final_effect),
    // Missing in the versions from before 28 December 2026, which did not count it.
    interest_on_existing_debt: numOrNull(row.interest_on_existing_debt),
    debt_service: numOrNull(row.debt_service),
    dynamic_effect: numOrNull(row.dynamic_effect),
  };
}

function buildYears(record: SnapshotPreset): YearRow[] {
  const cRows = (record.conventional.year_by_year ?? [])
    .map(toYearlyEffect)
    .filter((row): row is YearlyEffect => row !== null);
  const dRows = (record.dynamic.year_by_year ?? [])
    .map(toYearlyEffect)
    .filter((row): row is YearlyEffect => row !== null);
  return yearRows({ year_by_year: cRows }, { year_by_year: dRows });
}

/** Build the display model for a frozen preset replay, or null if absent from the snapshot. */
export function frozenView(snapshot: Snapshot, presetId: string): FrozenView | null {
  const record = snapshot.presets.find((item) => item.id === presetId);
  if (!record) return null;

  const name = record.display_name?.trim() || shortLabel(record.name);
  const budgetWindow = record.conventional.budget_window?.trim() || null;
  const baselineVintage = record.conventional.baseline_vintage?.trim() || null;
  const conventional = numOrNull(record.conventional.ten_year_deficit_impact);
  const dynamic = numOrNull(record.dynamic.dynamic_adjusted_impact);
  const dynamicModel = record.dynamic.model?.trim() || null;

  const cred = credibilityFromBand(record.error_band);

  const pubInfo: PublishedInfo = {
    cbo_published: record.published?.is_published_score === true,
    cbo_score: numOrNull(record.published?.billions),
    cbo_range: rangeOrNull(record.published?.range_billions),
    cbo_source: strOrNull(record.published?.source),
    cbo_date: strOrNull(record.published?.date),
  };
  const pubStage = publishedStage(pubInfo, budgetWindow ? cred : null, budgetWindow ?? "");
  const published: FrozenPublished =
    pubStage.kind === "published"
      ? {
          kind: "published",
          heading: pubStage.heading,
          figure: pubStage.figure,
          source: pubInfo.cbo_source?.trim() || "",
          date: pubStage.date,
          windowLine: pubStage.windowLine,
        }
      : pubStage;

  let check: FrozenCheck = { recorded: false };
  if (cred !== null) {
    const stage = checkStage(cred);
    if (stage.badge !== null) {
      check = {
        recorded: true,
        tierKey: stage.tierKey,
        badge: stage.badge,
        line: stage.line,
      };
    }
  }

  const identityAdapter: IdentityResult = {
    ...(budgetWindow ? { budget_window: budgetWindow } : {}),
    ...(baselineVintage ? { baseline_vintage: baselineVintage } : {}),
    credibility: cred,
  };
  const modelIdentity = frozenIdentity(estimateIdentity(identityAdapter, "model"), snapshot.scores_date);
  const dynamicIdentity = frozenIdentity(estimateIdentity(identityAdapter, "model-dynamic"), snapshot.scores_date);
  const publishedIdentity =
    published.kind === "published"
      ? estimateIdentity({ ...identityAdapter, cbo_source: published.source }, "published")
      : null;

  return {
    name,
    eyebrow: frozenEyebrow(budgetWindow, baselineVintage),
    scoresDate: snapshot.scores_date,
    snapshotId: snapshot.id,
    budgetWindow,
    baselineVintage,
    conventional,
    dynamic,
    dynamicModel,
    published,
    check,
    years: buildYears(record),
    modelIdentity,
    dynamicIdentity,
    publishedIdentity,
  };
}

/**
 * Status banner sentence shown at the top of a frozen preset replay page. The page is headed with
 * the proposal's name today, so when the snapshot called it something else the banner says so.
 */
export function frozenBanner(
  view: Pick<FrozenView, "scoresDate" | "snapshotId" | "name">,
  currentName?: string | null,
): string {
  const base = `These are the figures this page showed on ${longDate(view.scoresDate)}, from snapshot ${view.snapshotId}. I have recomputed the numbers since.`;
  const now = currentName?.trim();
  return now && now !== view.name ? `${base} The proposal was then listed as "${view.name}".` : base;
}
