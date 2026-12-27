// A preset's curated legal status (fiscal_model/policy_status.py), as the site shows it.
import { money } from "./format";
import type { LawStatus } from "./types";

/** The last group on Explore and Build: presets scored against law before P.L. 119-21. */
export const ARCHIVED_AREA = "Archived: scored against pre-2025 law";

/** One line under that group's heading. */
export const ARCHIVED_NOTE =
  "Most of these were 2024-25 proposals to extend or repeal parts of the 2017 and 2022 laws, which the July 2025 law (P.L. 119-21) has since enacted or ended. Five are tariffs as they were first announced. Their scores start from an older law, or from the tariffs of 2024. Each page also says what the proposal scores on current law, or that it is not scored there.";

/** True for a preset scored against pre-2025 law, which Explore and Build archive. */
export function isArchived(status: LawStatus | null | undefined): boolean {
  return Boolean(status?.pre_2025_law);
}

/**
 * Statuses worth a chip in a list. "Proposed" is the default reading, so lists leave it
 * out, except on an archived proposal, whose score starts from an older law.
 */
export function chipWorthy(status: LawStatus | null | undefined): status is LawStatus {
  return Boolean(status && (status.status !== "proposed" || status.pre_2025_law));
}

/**
 * The short chip text. A score that starts from an older law says so, since that is what
 * changes how to read it. One that starts from a law before the pre-2025 one says only
 * "an older law" here; the page names it.
 */
export function chipText(status: LawStatus): string {
  if (status.status === "superseded") return "Superseded by P.L. 119-21";
  if (status.status === "partially") {
    if (!status.pre_2025_law) return "Partly overtaken since proposed";
    if (againstTariffs(status)) return "Scored against 2024's tariffs";
    return status.scored_against ? "Scored against an older law" : "Scored against pre-2025 law";
  }
  if (status.status === "enacted") return "Already law";
  if (status.status === "in_effect") return "A version is already in effect";
  if (status.status === "struck_down") return "Struck down by the Supreme Court";
  if (status.status === "hypothetical") return "Hypothetical";
  return "Proposed, not enacted";
}

/**
 * The chip in a list, where nothing else on the row says what the score starts from. On an
 * archived proposal nobody enacted, that matters more than where the proposal stands; its
 * own page says both.
 */
export function listChipText(status: LawStatus): string {
  if (status.status === "proposed" && status.pre_2025_law) return `Scored${againstPhrase(status)}`;
  return chipText(status);
}

type Basis = Pick<LawStatus, "pre_2025_law" | "scored_against">;

/** True for a tariff score that is a change from the tariffs of 2024, not from a law. */
export function againstTariffs(status: Pick<LawStatus, "scored_against"> | null | undefined): boolean {
  return /\btariffs\b/.test(status?.scored_against ?? "");
}

/** What happened to an archived proposal that adds nothing today: a law enacted it, or a tariff order put it in force. */
export function alreadyPhrase(status: Pick<LawStatus, "scored_against"> | null | undefined): string {
  return againstTariffs(status) ? "already in force" : "already law under P.L. 119-21";
}

/**
 * What a score is a change from when that is not the CBO baseline the site names, else null.
 * An archived score that starts from an even older law names it in `scored_against`.
 */
export function scoredAgainst(status: Basis | null | undefined): string | null {
  return status?.scored_against || (status?.pre_2025_law ? "pre-2025 law" : null);
}

/**
 * What today's law is for a score where the CBO baseline still counts something older, else
 * null: the tariffs in force. Such a score is a current-law one.
 */
export function startsFrom(status: Pick<LawStatus, "starts_from"> | null | undefined): string | null {
  return status?.starts_from || null;
}

/** "CBO February 2026 baseline", with the tariffs in force where a score starts from those. */
export function baselineName(vintage: string, status: Pick<LawStatus, "starts_from"> | null | undefined): string {
  const starts = startsFrom(status);
  return `CBO ${vintage} baseline${starts ? `, with ${starts}` : ""}`;
}

/** " against pre-2025 law" or " against the tariffs in place in 2024", to end a phrase; empty on the CBO baseline. */
export function againstPhrase(status: Basis | null | undefined): string {
  const measured = scoredAgainst(status);
  return measured ? ` against ${measured}` : "";
}

/** The eyebrow over a proposal: whether it is archived, its window and what it is measured against. */
export function baselineEyebrow(window: string, vintage: string, status: LawStatus | null | undefined): string {
  const measured = scoredAgainst(status);
  if (!measured) return `${window} · ${baselineName(vintage, status)}`;
  const archived = isArchived(status) ? "Archived proposal · " : "";
  return `${archived}${window} · scored against ${measured}, not the CBO ${vintage} baseline`;
}

/**
 * What the February 2026 baseline assumes about tariffs, and what has happened to
 * them since. Null on any other vintage, because a new baseline needs its own check.
 * Source: CBO publication 62704 (August 20, 2026).
 */
export function baselineTariffNote(vintage: string): string | null {
  if (!vintage.includes("February 2026")) return null;
  return "CBO's February 2026 baseline assumes that the tariffs in place in November 2025 stay. On February 20, 2026 the Supreme Court struck down the ones that rested on emergency powers, and other tariffs have since replaced part of that revenue. In August 2026 CBO estimated that these changes make deficits $0.9 trillion larger over FY2027-2036 than in this baseline.";
}

/**
 * The warning a chart needs when it lays a score on the CBO baseline although the
 * score starts from something else; null when the two match. An older tariff score
 * counts duties that the baseline already holds, and a live one starts from tariffs
 * that the baseline doesn't know.
 */
export function baselineGapNote(
  status: (Basis & Pick<LawStatus, "starts_from">) | null | undefined,
  vintage: string,
): string | null {
  const against = status?.scored_against;
  if (againstTariffs(status)) {
    return `This score is measured against ${against}. The baseline already counts the tariffs in place in November 2025, so the gap between the lines counts some of that revenue twice.`;
  }
  if (against) {
    return `This score is measured against ${against}. The baseline already includes the laws passed since then, so the gap between the lines is not what this proposal would change today.`;
  }
  if (status?.pre_2025_law) {
    return "This score is measured against pre-2025 law. The baseline already includes the July 2025 law (P.L. 119-21), so the gap between the lines is not what this proposal would change today.";
  }
  const starts = startsFrom(status);
  if (!starts) return null;
  return [`This score starts from ${starts}.`, baselineTariffNote(vintage)].filter(Boolean).join(" ");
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
  if (answer.kind === "already_law") return `$0 on current law: already ${againstTariffs(status) ? "in force" : "law"}`;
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
