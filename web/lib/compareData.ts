// Server-only: the Compare cards for a list of ids, read from the nightly export.
// The Compare page and the home page's live compare both build from this.
import type { CompareCard } from "@/components/Compare";
import { baseline, buildCatalog, preset, presets } from "./data";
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
        item: {
          id,
          name: info ? presetDisplayName(info) : shortLabel(c.policy_name),
          window: c.budget_window,
          baseline: c.baseline_vintage,
          tenYear: c.ten_year_deficit_impact,
          years,
        },
        status: info?.status ?? null,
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
