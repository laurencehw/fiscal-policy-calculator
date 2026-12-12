// Server-only: the Compare cards for a list of ids, read from the nightly export.
// The Compare page and the home page's live compare both build from this.
import type { CompareCard } from "@/components/Compare";
import { baseline, buildCatalog, isIllustrative, missExplanations, preset, presets } from "./data";
import { benchHref } from "./tiers";
import { gapKindsLabel } from "./auditPlain";
import type { CardGap } from "@/components/Compare";
import { shareOfGdp } from "./baseline";
import { fromQuery } from "./package";
import { presetDisplayName, shortLabel } from "./format";
import { againstPre2025Law, estimateIdentity } from "./identity";

export function compareCards(ids: string[]): CompareCard[] {
  const index = presets();
  return ids.flatMap((id) => {
    const file = preset(id);
    if (!file) return [];
    const c = file.conventional;
    const info = index.find((row) => row.id === id);
    const published =
      info && info.cbo_published && info.cbo_score !== null && info.cbo_source
        ? {
            value: info.cbo_score,
            identity: estimateIdentity({ ...c, cbo_source: info.cbo_source }, "published"),
            date: info.cbo_date,
          }
        : null;
    const years = c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect }));
    return [
      {
        gdpShare: shareOfGdp(baseline().years, years),
        gap: cardGap(c.credibility, c.budget_window),
        item: {
          id,
          name: info ? presetDisplayName(info) : shortLabel(c.policy_name),
          window: c.budget_window,
          baseline: c.baseline_vintage,
          tenYear: c.ten_year_deficit_impact,
          years,
        },
        status: info?.status ?? null,
        illustrative: isIllustrative(id),
        calculator: info?.status?.pre_2025_law ? againstPre2025Law(estimateIdentity(c, "model")) : estimateIdentity(c, "model"),
        published,
      },
    ];
  });
}

/**
 * Build's address for the same proposals as one package, or null when any of
 * them has no Build row (Build lists published list prices, so a proposal
 * with none cannot be added there).
 */
export function buildPackageHref(ids: readonly string[]): string | null {
  if (ids.length < 2) return null;
  // Build keeps one of two alternatives (say, corporate 28% and 15%), so the
  // link is offered only when every proposal survives into the package.
  const chosen = fromQuery(buildCatalog(), ids.join(","));
  return ids.every((id) => chosen.includes(id)) ? `/build?policies=${ids.join(",")}` : null;
}

/**
 * The approved explanation of why a card's own benchmark row misses, or null.
 * Only owner-approved explanations (site_data/validation/miss_explanations.json)
 * are used; nothing here writes a cause of its own. When the row is scored on a
 * different window from the card, the row's own figure and gap come with it,
 * because the card's two headline figures are then on different decades.
 */
export function cardGap(
  cred: { own_row_policy_id?: string | null; own_row_model_billions?: number | null; own_row_window?: string | null; own_row_abs_pct_error: number | null } | null | undefined,
  cardWindow: string,
): CardGap | null {
  const id = cred?.own_row_policy_id;
  if (!id) return null;
  const miss = missExplanations()?.rows[id];
  if (!miss || miss.causes.length === 0) return null;
  const rowWindow = cred.own_row_window ?? null;
  const sameWindow = !rowWindow || rowWindow.replace("\u2013", "-") === cardWindow.replace("\u2013", "-");
  return {
    drivers: [...new Set(miss.causes.map((cause) => cause.label))],
    kinds: gapKindsLabel(miss.gap_kinds),
    miss,
    href: benchHref(id),
    ownWindow:
      sameWindow || cred.own_row_model_billions == null || cred.own_row_abs_pct_error == null
        ? null
        : { window: rowWindow, model: cred.own_row_model_billions, pct: cred.own_row_abs_pct_error },
  };
}
