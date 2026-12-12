// A preset's curated legal status (fiscal_model/policy_status.py), as the site shows it.
import { money } from "./format";
import type { LawStatus } from "./types";

/** The last group on Explore and Build: presets scored against law before P.L. 119-21. */
export const ARCHIVED_AREA = "Archived: scored against pre-2025 law";

/** One line under that group's heading. */
export const ARCHIVED_NOTE =
  "These were 2024-25 proposals to extend or repeal parts of the 2017 and 2022 laws. The July 2025 law (P.L. 119-21) has since enacted or ended them, so these scores measure them against pre-2025 law. Each page also shows what the policy scores on current law.";

/** True for a preset scored against pre-2025 law, which Explore and Build archive. */
export function isArchived(status: LawStatus | null | undefined): boolean {
  return Boolean(status?.pre_2025_law);
}

/** Statuses worth a chip in a list. "Proposed" is the default reading, so lists leave it out. */
export function chipWorthy(status: LawStatus | null | undefined): status is LawStatus {
  return Boolean(status && status.status !== "proposed");
}

/** The short chip text. A pre-2025-law score says so, since that is what changes how to read it. */
export function chipText(status: LawStatus): string {
  if (status.status === "superseded") return "Superseded by P.L. 119-21";
  if (status.status === "partially") return status.pre_2025_law ? "Scored against pre-2025 law" : "Partly overtaken since proposed";
  if (status.status === "enacted") return "Already law";
  return "Proposed, not enacted";
}

/** The eyebrow over a proposal: its window and the law it is measured against. */
export function baselineEyebrow(window: string, vintage: string, status: LawStatus | null | undefined): string {
  if (status?.pre_2025_law) return `${window} · scored against pre-2025 law, not the CBO ${vintage} baseline`;
  return `${window} · CBO ${vintage} baseline`;
}

/**
 * The figure a pre-2025-law preset scores on the current-law baseline, or null when
 * it has none: $0 when already law, another preset's stored score when it is the same
 * question, and null when the remainder is not computed. `storedScore` looks up a
 * preset's stored conventional score by id.
 */
export function currentLawFigure(
  status: LawStatus | null | undefined,
  storedScore: (id: string) => number | null,
): number | null {
  const answer = status?.pre_2025_law ? status.current_law : null;
  if (!answer) return null;
  if (answer.kind === "already_law") return 0;
  if (answer.kind === "same_as" && answer.same_as) return storedScore(answer.same_as);
  return null;
}

/** A short line for a list: what the preset scores on current law. */
export function currentLawLine(status: LawStatus | null | undefined, figure: number | null): string | null {
  const answer = status?.pre_2025_law ? status.current_law : null;
  if (!answer) return null;
  if (answer.kind === "already_law") return "$0 on current law: already law";
  if (figure !== null) return `${money(figure)} on current law`;
  return "Not scored on current law";
}

/**
 * How a package of presets reads against current law. Every total, contribution,
 * target, export, Budget flow and debt bar is computed from `ids`, never from the
 * raw selection, so a preset scored against pre-2025 law cannot carry its old
 * figure into a current-law sum (outside review, 12 Dec 2026, task 01).
 *
 * - already law: adds $0 and is kept as an explanatory row in `zero`;
 * - same question as another preset: swapped for that preset, with the package
 *   rules applied again and duplicates removed (`mapped`);
 * - no current-law answer: left unscored (`unscored`), so the rest is a subtotal.
 *
 * A row's law status alone decides this; a common fiscal window is not enough,
 * since an archived row's calculator figure sits on the same FY2026-2035 window.
 */
export type LawResolution = {
  /** Ids that count toward a current-law total, in selection order, deduplicated. */
  ids: string[];
  /** Archived rows that are already law: $0 against current law. */
  zero: { id: string; reason: string }[];
  /** Archived rows answered by another preset's current-law score. */
  mapped: { id: string; to: string; reason: string; dropped: string[] }[];
  /** Archived rows with no current-law figure; the total leaves them out. */
  unscored: { id: string; reason: string }[];
};

/** True when nothing in the selection needed resolving. */
export function resolutionIsTrivial(r: LawResolution): boolean {
  return !r.zero.length && !r.mapped.length && !r.unscored.length;
}

/** True when part of the package has no current-law figure, so its total is a subtotal. */
export function isSubtotal(r: LawResolution): boolean {
  return r.unscored.length > 0;
}

/**
 * Resolve `selected` against current law. `statusOf` gives each id's law status.
 * `add` adds an id to a list under the package rules (exclusive groups, subsumes);
 * it defaults to a plain deduplicating append, which is what Budget needs.
 */
export function resolveCurrentLaw(
  selected: readonly string[],
  statusOf: (id: string) => LawStatus | null | undefined,
  add: (ids: string[], id: string) => string[] = (ids, id) => (ids.includes(id) ? ids : [...ids, id]),
): LawResolution {
  const out: LawResolution = { ids: [], zero: [], mapped: [], unscored: [] };
  const swaps: { id: string; to: string; reason: string }[] = [];
  for (const id of selected) {
    const status = statusOf(id);
    const answer = status?.pre_2025_law ? status.current_law : null;
    if (!status?.pre_2025_law) {
      if (!out.ids.includes(id)) out.ids.push(id);
      continue;
    }
    const reason = answer?.reason ?? "";
    if (answer?.kind === "already_law") out.zero.push({ id, reason });
    else if (answer?.kind === "same_as" && answer.same_as) swaps.push({ id, to: answer.same_as, reason });
    else out.unscored.push({ id, reason });
  }
  // Live rows first, then the swaps, so a reader's explicit choice is never dropped for an archived one.
  for (const s of swaps) {
    const before = out.ids;
    const after = before.includes(s.to) ? before : add(before, s.to);
    const dropped = before.filter((x) => !after.includes(x));
    if (dropped.length) {
      // The canonical preset conflicts with a live row the reader ticked: keep theirs.
      out.unscored.push({ id: s.id, reason: `${s.reason} It conflicts with a policy already in the package, so it is left out.`.trim() });
      continue;
    }
    out.ids = after;
    out.mapped.push({ ...s, dropped });
  }
  return out;
}
