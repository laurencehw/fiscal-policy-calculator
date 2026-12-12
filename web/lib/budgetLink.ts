// Pure builder for the Build page's "See it in the budget" link (PR 6).
import { buildBudgetQuery, MAX_BUDGET_PRESETS } from "./budgetUrl";

export type PackageBudgetLink = {
  /** Target /budget URL, carrying calculator-scored preset ids as ?preset=a,b. */
  href: string;
  /** Policy ids included in the /budget overlay link, in selection order. */
  includedIds: string[];
  /** Selected policy ids that have only a published list price (no year-by-year path). */
  leftOutIds: string[];
  /** Number of selected policies omitted because they lack a calculator year-by-year path. */
  leftOutCount: number;
  /** Number of additional eligible policies omitted due to the overlay cap. */
  cappedCount: number;
  /** Plain-language note shown under the link when any selected policies are left out, or null. */
  note: string | null;
};

/**
 * Build the /budget overlay link for a Build package.
 * Only selected ids that have a calculator conventional year-by-year path are
 * carried in ?preset=a,b; list-price-only selections are counted and explained.
 */
export function buildPackageBudgetLink(
  selectedIds: readonly string[],
  overlayEligibleIds: ReadonlySet<string> | readonly string[],
  maxPresets: number = MAX_BUDGET_PRESETS,
): PackageBudgetLink {
  const eligibleSet: ReadonlySet<string> =
    "has" in overlayEligibleIds ? overlayEligibleIds : new Set(overlayEligibleIds);
  const cap = Math.max(0, maxPresets);

  const seen = new Set<string>();
  const eligible: string[] = [];
  const leftOutIds: string[] = [];

  for (const rawId of selectedIds) {
    const id = rawId.trim();
    if (!id || seen.has(id)) continue;
    seen.add(id);
    if (eligibleSet.has(id)) {
      eligible.push(id);
    } else {
      leftOutIds.push(id);
    }
  }

  const includedIds = eligible.slice(0, cap);
  const cappedCount = Math.max(0, eligible.length - includedIds.length);
  const leftOutCount = leftOutIds.length;
  const query = buildBudgetQuery({ presets: includedIds }, { maxPresets: cap });
  const href = `/budget${query}`;

  let note: string | null = null;
  if (includedIds.length === 0 && leftOutCount > 0) {
    note =
      leftOutCount === 1
        ? "This selected policy has only a published list price (no calculator year-by-year path), so the budget page opens without an overlay."
        : `All ${leftOutCount} selected policies have only a published list price (no calculator year-by-year path), so the budget page opens without an overlay.`;
  } else if (leftOutCount > 0 && cappedCount > 0) {
    note = `${leftOutCount} selected ${leftOutCount === 1 ? "policy has" : "policies have"} only a published list price (no calculator year-by-year path), and ${cappedCount} more ${cappedCount === 1 ? "exceeds" : "exceed"} the ${cap}-policy overlay limit, so they are left out.`;
  } else if (leftOutCount > 0) {
    note =
      leftOutCount === 1
        ? "1 selected policy has only a published list price (no calculator year-by-year path), so it is left out of the budget overlay."
        : `${leftOutCount} selected policies have only a published list price (no calculator year-by-year path), so they are left out of the budget overlay.`;
  } else if (cappedCount > 0) {
    note = `The budget overlay shows up to ${cap} policies at a time, so ${cappedCount} more ${cappedCount === 1 ? "is" : "are"} left out.`;
  }

  return {
    href,
    includedIds,
    leftOutIds,
    leftOutCount,
    cappedCount,
    note,
  };
}

/** A measured pair overlap, as package-joint.json records it (share of the reference member's yield). */
export type BudgetPairOverlap = { a: string; b: string; reference: string; share: number };

/**
 * The sentence Budget shows when its overlay adds standalone paths for a pair the
 * calculator measures as interacting (outside review, task 06): top rate plus
 * SALT repeal is +$508.9B standalone and +$546.7B with the measured +$37.8B.
 * The overlap is a ten-year total only, so it is named, never spread over years.
 * Empty when no pair among `ids` interacts.
 */
export function budgetOverlapNote(
  ids: readonly string[],
  pairs: readonly BudgetPairOverlap[],
  tenYear: Readonly<Record<string, number>>,
  names: Readonly<Record<string, string>>,
  fmt: (billions: number) => string,
): string {
  const chosen = new Set(ids);
  let standalone = 0;
  for (const id of chosen) standalone += tenYear[id] ?? 0;
  const found: { a: string; b: string; billions: number }[] = [];
  for (const p of pairs) {
    if (!chosen.has(p.a) || !chosen.has(p.b) || typeof tenYear[p.reference] !== "number") continue;
    // Same rule as Build's calculator total: a negative share is less revenue than the two alone.
    found.push({ a: p.a, b: p.b, billions: -p.share * Math.abs(tenYear[p.reference]) });
  }
  if (!found.length) return "";
  const overlap = found.reduce((s, x) => s + x.billions, 0);
  const which = found.map((x) => `${names[x.a] ?? x.a} and ${names[x.b] ?? x.b}`).join("; ");
  return (
    `These paths are added as standalone scores. Scored together, the calculator measures a ${fmt(overlap)} ten-year overlap ` +
    `between ${which}, so the combined conventional effect is ${fmt(standalone + overlap)}, not ${fmt(standalone)}. ` +
    "The overlap is measured for the decade as a whole, so it is not spread across the years shown here."
  );
}
