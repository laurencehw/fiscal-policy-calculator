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
