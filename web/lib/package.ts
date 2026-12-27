// Build's package rules, as in the app's deficit_target tab: one policy per
// exclusive group, and a policy that already contains another hides it.
import { areaTitle } from "./areas";
import { sameYears } from "./comparisonYears";
import { hasEveryWord } from "./explore";
import type { EstimateIdentity } from "./identity";
import { cleanLabel, listOf, money, shortLabel } from "./format";
import { againstPhrase, alreadyPhrase, resolveCurrentLaw, type LawResolution } from "./lawStatus";
import { rangePlace } from "./publishedRange";
import type { BuildRow, ValuesArchetype } from "./types";

/**
 * Where a row's list price comes from: a published score of the policy, this
 * calculator's own score where no published one is on file, or, on older
 * snapshots only, a reference figure that no document prints.
 */
export type ListPriceStatus = "published" | "calculator" | "unpublished";

export function listPriceStatus(row: Pick<BuildRow, "source" | "cbo_published">): ListPriceStatus {
  if (row.cbo_published !== false) return "published";
  return row.source.startsWith("This calculator") ? "calculator" : "unpublished";
}

/** The rows a search finds: every word of it is in the policy's name, its topic or the source of its list price. */
export function searchRows(rows: BuildRow[], query: string): BuildRow[] {
  return rows.filter((r) => hasEveryWord(`${cleanLabel(r.label)} ${areaTitle(r.area)} ${r.source}`, query));
}

/** Add ``id``, and name anything the exclusive-group rules dropped. */
export function addToPackage(
  rows: BuildRow[],
  selected: string[],
  id: string,
): { selected: string[]; replaced: string[] } {
  const next = choose(rows, selected, id);
  return { selected: next, replaced: replacedBy(rows, selected, next).dropped };
}

/** One tick that swapped policies out, kept so it can be undone. */
export type Replacement = { added: string; dropped: string[] };

/**
 * What a change from ``before`` to ``after`` replaced: the policy it added and
 * the ones the package rules dropped to make room. A plain untick, or a tick
 * that drops nothing, replaced nothing and returns an empty ``dropped``.
 */
export function replacedBy(rows: BuildRow[], before: string[], after: string[]): Replacement & { added: string | null } {
  const known = new Set(rows.map((r) => r.build_id));
  const added = after.filter((id) => !before.includes(id) && known.has(id));
  if (added.length !== 1) return { added: added[0] ?? null, dropped: [] };
  return { added: added[0], dropped: before.filter((id) => !after.includes(id) && known.has(id)) };
}

/**
 * Undo a replacement: take the added policy out and put back what it dropped.
 * Edits made since are kept, and the package rules are applied again, so an
 * undo never leaves two alternatives ticked together.
 */
export function undoReplacement(rows: BuildRow[], selected: string[], change: Replacement): string[] {
  let next = selected.filter((id) => id !== change.added);
  for (const id of change.dropped) {
    if (!covered(rows, next).has(id)) next = choose(rows, next, id);
  }
  return next;
}

/** The policies in the package with their published figures, in catalog order, and the scale their bars share. */
export function contributions(rows: BuildRow[], selected: string[]): { rows: BuildRow[]; scale: number } {
  const chosen = new Set(selected);
  const list = rows.filter((r) => chosen.has(r.build_id));
  return { rows: list, scale: Math.max(1, ...list.map((r) => Math.abs(r.score))) };
}

/**
 * How far a package goes toward a philosophy's target. ``gap`` is the deficit
 * reduction the target needs (positive); ``sum`` is the package in the deficit
 * convention, so a package that reduces the deficit is negative.
 */
export function towardTarget(sum: number, gap: number): { share: number; remaining: number } {
  if (gap <= 0) return { share: 0, remaining: 0 };
  return { share: -sum / gap, remaining: gap + sum };
}

/** "12 policies, 51% of the target at list prices. Off limits: tax increases." */
export function philosophyResult(a: ValuesArchetype): string {
  const n = a.picks.length;
  const share = Math.round(towardTarget(a.total_billions, a.gap_billions).share * 100);
  const limits = a.off_limits.length ? ` Off limits: ${a.off_limits.join(", ")}.` : "";
  return `${n} ${n === 1 ? "policy" : "policies"}, ${share}% of the target at list prices.${limits}`;
}

/** The package's list-price total, what the target needs, and the largest option its limits ruled out. */
export function philosophyTotal(a: ValuesArchetype): string {
  const total = `At list prices, the package adds up to ${money(a.total_billions)}. Bringing the deficit to ${a.target_pct_gdp.toFixed(1)}% of GDP takes a reduction of ${money(a.gap_billions).replace("+", "")} over ten years.`;
  return a.off_the_table ? `${total} ${a.off_the_table}` : total;
}

/** Add ``id`` to the package, dropping anything it conflicts with or contains. */
export function choose(rows: BuildRow[], selected: string[], id: string): string[] {
  const row = rows.find((r) => r.build_id === id);
  if (!row) return selected;
  const groups = new Set(row.exclusive_groups);
  const kept = selected.filter((other) => {
    if (other === id) return false;
    const o = rows.find((r) => r.build_id === other);
    if (!o) return false;
    if (o.exclusive_groups.some((g) => groups.has(g))) return false;
    if (row.subsumes.includes(other)) return false;
    return true;
  });
  return [...kept, id];
}

/** Ids the package already contains through a broader policy, with the policy that contains each. */
export function covered(rows: BuildRow[], selected: string[]): Map<string, string> {
  const out = new Map<string, string>();
  for (const id of selected) {
    const row = rows.find((r) => r.build_id === id);
    for (const sub of row?.subsumes ?? []) out.set(sub, id);
  }
  return out;
}

/** Sum of list prices, in catalog order of the ids that exist. */
export function total(rows: BuildRow[], selected: string[]): number {
  const chosen = new Set(selected);
  return rows.filter((r) => chosen.has(r.build_id)).reduce((sum, r) => sum + r.score, 0);
}

/** ``?policies=a,b`` as the app writes it; unknown ids are dropped and rules re-applied. */
export function fromQuery(rows: BuildRow[], value: string | null): string[] {
  let selected: string[] = [];
  for (const id of (value ?? "").split(",").map((s) => s.trim()).filter(Boolean)) {
    if (!covered(rows, selected).has(id)) selected = choose(rows, selected, id);
  }
  return selected;
}

/** How far the calculator's own score sits from a row's published list price, before Build calls it out. */
export const DIFFERS_AT = 0.25;

/**
 * The calculator's score beside a published one: its share apart, and whether the
 * gap is wide enough (or the sign opposite) that a reader should be told.
 */
export function calculatorGap(published: number, calculator: number): { share: number; differs: boolean } {
  if (published === 0) return { share: calculator === 0 ? 0 : Infinity, differs: calculator !== 0 };
  const share = Math.abs(calculator - published) / Math.abs(published);
  const flipped = Math.sign(calculator) !== Math.sign(published) && calculator !== 0;
  return { share, differs: flipped || share >= DIFFERS_AT };
}

/**
 * True when two estimates are known to cover the same window, under the same
 * baseline where both record one. Unknown terms stay unknown: a missing window
 * is never read as a match (outside review, 12 Dec 2026, task 04).
 */
export function sameBasis(a: Pick<EstimateIdentity, "window" | "baseline"> | null, b: Pick<EstimateIdentity, "window" | "baseline"> | null): boolean {
  if (!a || !b || !a.window || !b.window) return false;
  return sameYears(a.window, b.window) && (!a.baseline || !b.baseline || a.baseline === b.baseline);
}

/**
 * How the calculator's score compares with a published list price, in a few words. Null when the
 * two are close, or are not on the same terms: a percentage means something only when both figures
 * cover the same years under the same law, and never against one end of a published range.
 */
export function besideListPrice(
  row: Pick<BuildRow, "score" | "cbo_range">,
  score: number,
  tags: { listed: EstimateIdentity; model: EstimateIdentity | null } | null | undefined,
): { text: string; far: boolean } | null {
  if (row.cbo_range) return { text: `my score is ${rangePlace(score, row.cbo_range, "that range")}`, far: false };
  const { share, differs } = calculatorGap(row.score, score);
  if (!differs || !sameBasis(tags?.listed ?? null, tags?.model ?? null)) return null;
  if (!Number.isFinite(share) || Math.sign(score) !== Math.sign(row.score)) return { text: "my score has the opposite sign", far: true };
  return { text: `my score is ${Math.round(share * 100)}% ${Math.abs(score) > Math.abs(row.score) ? "larger" : "smaller"}`, far: true };
}

/**
 * ", for FY2025-2034" after a list price's source: the years the published score covers.
 * "" when none are on record, or when the source's own name already gives them
 * ("CBO, Options 2027-2036, Option 49").
 */
export function publishedYearsNote(source: string, listed: Pick<EstimateIdentity, "kind" | "window"> | null | undefined): string {
  if (listed?.kind !== "published" || !listed.window) return "";
  const span = /\d{4}-\d{4}/.exec(listed.window)?.[0];
  return span && source.includes(span) ? "" : `, for ${listed.window}`;
}

/**
 * The package as current law reads it: ``resolveCurrentLaw`` with this catalog's
 * law statuses and package rules. Totals, contributions, targets, exports and the
 * Budget link all use ``ids``; the checkboxes, URL and Undo keep the raw selection.
 */
export function currentLawPackage(rows: BuildRow[], selected: string[]): LawResolution {
  const byId = new Map(rows.map((r) => [r.build_id, r]));
  return resolveCurrentLaw(selected, (id) => byId.get(id)?.status, (ids, id) => choose(rows, ids, id));
}

/**
 * The ticked ids behind one line of the package: the policy itself, or the archived one
 * that it answers for on current law. Taking the line out means taking these out.
 */
export function tickedFor(selected: string[], law: LawResolution, id: string): string[] {
  const archived = law.mapped.filter((m) => m.to === id).map((m) => m.id);
  return selected.filter((x) => x === id || archived.includes(x));
}

/** The ticked policies that current law keeps out of both totals, and what stands in place of their figure. */
export function setAside(rows: BuildRow[], law: LawResolution): { id: string; label: string; figure: string }[] {
  const line = (figure: string) => ({ id }: { id: string }) => ({
    id,
    label: shortLabel(rows.find((r) => r.build_id === id)?.label ?? id),
    figure,
  });
  return [...law.zero.map(line("$0")), ...law.unscored.map(line("not scored"))];
}

/**
 * One plain sentence per archived row the resolver changed, then one on where the tariffs
 * in the package start, for the summary and every export. A live tariff starts from the
 * tariffs in force. A package cited before 27 December 2026 may hold one that counted at a
 * score measured against 2024's tariffs, and then the total says it is not new revenue.
 */
export function currentLawNotes(rows: BuildRow[], r: LawResolution): string[] {
  const name = (id: string) => shortLabel(rows.find((x) => x.build_id === id)?.label ?? id);
  const counted = rows.filter((x) => r.ids.includes(x.build_id));
  const older = counted.filter((x) => x.status?.scored_against);
  const live = counted.filter((x) => x.status?.starts_from);
  const price = (id: string) => {
    const row = rows.find((x) => x.build_id === id);
    return row ? ` (${money(row.score)}${againstPhrase(row.status) || " against pre-2025 law"})` : "";
  };
  const statusOf = (id: string) => rows.find((x) => x.build_id === id)?.status;
  return [
    ...r.zero.map((z) => `${name(z.id)}${price(z.id)} is ${alreadyPhrase(statusOf(z.id))}, so it adds $0 to this current-law total.`),
    ...r.mapped.map((m) => `${name(m.id)} is, on current law, the same question as ${name(m.to)}, so the total counts ${name(m.to)} once in its place.`),
    ...r.unscored.map((u) => `${name(u.id)} has no current-law score here, so the total leaves it out and is a subtotal.`),
    ...(older.length ? [olderTariffNote(older)] : []),
    ...(live.length ? [liveTariffNote(live)] : []),
  ];
}

function liveTariffNote(rows: BuildRow[]): string {
  const one = rows.length === 1;
  return `The ${one ? "score" : "scores"} for ${listOf(rows.map((x) => shortLabel(x.label)))} ${one ? "starts" : "start"} from ${rows[0].status?.starts_from}.`;
}

function olderTariffNote(rows: BuildRow[]): string {
  const one = rows.length === 1;
  return (
    `The ${one ? "score" : "scores"} for ${listOf(rows.map((x) => shortLabel(x.label)))} ${one ? "is a change" : "are changes"} from ` +
    `${rows[0].status?.scored_against}, so ${one ? "it is" : "they are"} not new revenue on top of today's tariffs.`
  );
}
