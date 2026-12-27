// Exact package replay (outside review, 12 Dec 2026, task 07). A Build link
// carries `v=<snapshot id>`; this rebuilds the package from that snapshot with
// the same functions Build uses today (package rules, the current-law resolver,
// the selected estimate), so an old citation reopens the figures it was made on.
// Where a snapshot predates a field the replay needs, the field is named and the
// recorded subtotal stays visible rather than being silently filled from today.
// No React or Node imports, so node:test can exercise it directly.
import { money, shortLabel } from "./format";
import { currentLawNotes, currentLawPackage, fromQuery } from "./package";
import { estimateNotes, packageEstimate, parseBasis, type PackageEstimate } from "./packageEstimate";
import type { PackageJoint } from "./packageJoint";
import { rangeOrNull } from "./publishedRange";
import type { Snapshot, SnapshotBuildRow, SnapshotIndex } from "./research";
import { longDate } from "./share";
import type { BuildRow, LawStatus } from "./types";

export type ReplayData = {
  rows: BuildRow[];
  /** The calculator's conventional ten-year score for each Build row it scored that day. */
  calculator: Record<string, number>;
  tiers: Record<string, string>;
  joint: PackageJoint | null;
  budgetWindow: string;
  baselineVintage: string;
  /** Fields this snapshot lacks that an exact replay would use. */
  missing: ("package_joint" | "current_law")[];
};

function lawStatusOf(row: SnapshotBuildRow, asOf: string): LawStatus | null {
  if (!row.law_status && row.pre_2025_law === undefined) return null;
  const answer = row.current_law ?? null;
  return {
    status: (row.law_status ?? "proposed") as LawStatus["status"],
    label: "",
    note: "",
    pre_2025_law: Boolean(row.pre_2025_law),
    scored_against: row.scored_against ?? null,
    starts_from: row.starts_from ?? null,
    as_of: asOf,
    current_law: answer
      ? {
          kind: answer.kind,
          billions: null,
          same_as: answer.same_as,
          already_ended_billions: null,
          reason: answer.reason ?? "",
          source: "",
          url: "",
        }
      : null,
  };
}

/** Build's inputs as they stood in one snapshot. */
export function snapshotPackageData(snapshot: Snapshot): ReplayData {
  const catalog = snapshot.build_catalog as unknown as SnapshotBuildRow[];
  const rows: BuildRow[] = catalog.map((r) => ({
    build_id: r.build_id,
    label: r.label,
    score: typeof r.list_price_billions === "number" ? r.list_price_billions : 0,
    area: r.area ?? "",
    source: r.source ?? "",
    source_date: r.source_date ?? "",
    exclusive_groups: r.exclusive_groups ?? [],
    subsumes: r.subsumes ?? [],
    illustrative: Boolean(r.illustrative),
    cbo_published: r.is_published_score === null ? undefined : r.is_published_score,
    cbo_range: rangeOrNull(r.published_range_billions),
    status: lawStatusOf(r, snapshot.scores_date),
  }));
  const ids = new Set(rows.map((r) => r.build_id));
  const calculator: Record<string, number> = {};
  const tiers: Record<string, string> = {};
  for (const p of snapshot.presets) {
    const value = p.conventional?.ten_year_deficit_impact;
    if (!ids.has(p.id) || typeof value !== "number" || !Number.isFinite(value)) continue;
    calculator[p.id] = value;
    const tier = p.error_band?.own_row_tier;
    tiers[p.id] = typeof tier === "string" ? tier : "none";
  }
  const missing: ReplayData["missing"] = [];
  if (!snapshot.package_joint) missing.push("package_joint");
  if (catalog.length && catalog.every((r) => r.pre_2025_law === undefined)) missing.push("current_law");
  return {
    rows,
    calculator,
    tiers,
    joint: snapshot.package_joint
      ? { channels: {}, channel_labels: {}, measurable: snapshot.package_joint.measurable, pairs: snapshot.package_joint.pairs }
      : null,
    budgetWindow: snapshot.budget_windows[0] ?? "",
    baselineVintage: snapshot.baseline_vintages[0] ?? "",
    missing,
  };
}

export type Replay = {
  selected: string[];
  /** Ids the link names that were not in Build's catalog that day. */
  unknown: string[];
  estimate: PackageEstimate;
  /** Every sentence that travels with this total, the replay's own caveats first. */
  notes: string[];
  /** The replay's own caveats (missing fields, unknown ids), also inside `notes`. */
  caveats: string[];
  names: Record<string, string>;
};

/** The ids a `policies=` value names, deduplicated, in order. */
export function requestedIds(value: string | null | undefined): string[] {
  return [...new Set((value ?? "").split(",").map((s) => s.trim()).filter(Boolean))];
}

/** Replays `?policies=&basis=` on one set of Build inputs. */
export function replayPackage(data: ReplayData, policies: string | null | undefined, basis: string | null | undefined, snapshot: string): Replay {
  const { rows, calculator } = data;
  const known = new Set(rows.map((r) => r.build_id));
  const unknown = requestedIds(policies).filter((id) => !known.has(id));
  const selected = fromQuery(rows, policies ?? "");
  const law = currentLawPackage(rows, selected);
  const lawNotes = currentLawNotes(rows, law);
  const estimate = packageEstimate({
    rows,
    selected,
    law,
    lawNotes,
    calculator,
    joint: data.joint,
    tiers: data.tiers,
    basis: parseBasis(basis ?? null),
    budgetWindow: data.budgetWindow,
    baseline: data.baselineVintage ? `CBO ${data.baselineVintage} baseline` : "",
    snapshot,
  });
  const caveats: string[] = [];
  if (unknown.length) {
    caveats.push(
      `${unknown.join(", ")} ${unknown.length === 1 ? "was" : "were"} not in Build's list on that date, so the total leaves ${unknown.length === 1 ? "it" : "them"} out.`,
    );
  }
  const scored = estimate.counted.filter((id) => typeof calculator[id] === "number").length;
  if (data.missing.includes("package_joint") && estimate.basis === "calculator" && scored >= 2) {
    caveats.push(
      "This snapshot predates the package_joint field, so it does not record the overlaps Build measured between policies. The calculator total here is the plain sum of the standalone scores recorded that day; any overlap applied then cannot be reapplied.",
    );
  }
  if (data.missing.includes("current_law") && selected.length) {
    caveats.push(
      "This snapshot predates the current_law and pre_2025_law fields, so the replay cannot tell which policies current law would set aside. Every ticked policy counts at its recorded figure.",
    );
  }
  const names: Record<string, string> = {};
  for (const r of rows) names[r.build_id] = shortLabel(r.label);
  return { selected, unknown, estimate, notes: [...caveats, ...estimateNotes(estimate)], caveats, names };
}

/**
 * One sentence comparing the cited total with the same package on the latest
 * figures, in dollars only. Different bases are never subtracted.
 */
export function replayComparison(cited: PackageEstimate, latest: PackageEstimate, latestDate: string): string {
  const when = longDate(latestDate);
  if (cited.basis !== latest.basis) {
    return `On the figures of ${when} the package leads with a different total (${latest.basis === "calculator" ? "the calculator's own" : "the sum of list prices"}), so the two are not subtracted.`;
  }
  const difference = latest.value - cited.value;
  if (Math.abs(difference) < 0.05) return `On the figures of ${when} the same package totals ${money(latest.value)}, unchanged.`;
  const way = difference > 0 ? "higher" : "lower";
  return `On the figures of ${when} the same package totals ${money(latest.value)}, which leaves deficits ${money(Math.abs(difference)).replace("+", "")} ${way} than the cited figures did.`;
}

/** Why a well-formed `v` cannot be reopened, naming what the site does hold. */
export function unavailableSentence(index: SnapshotIndex, v: string): string {
  const date = v.slice(0, 10);
  const sameDay = index.snapshots.filter((s) => s.scores_date === date).map((s) => s.id);
  if (v.length === 10) {
    return `This link names figures dated ${longDate(date)}, and this site holds no snapshot from that date, so the package cannot be reopened as cited. Below is the same package on the latest figures.`;
  }
  const others = sameDay.length ? ` Snapshots from that date: ${sameDay.join(", ")}.` : "";
  return `This link names snapshot ${v}, which this site has no record of, so the package cannot be reopened as cited.${others} Below is the same package on the latest figures.`;
}
