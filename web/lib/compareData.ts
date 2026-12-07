// Server-only: the Compare cards for a list of ids, read from the nightly export.
// The Compare page and the home page's live compare both build from this.
import type { CompareCard } from "@/components/Compare";
import { baseline, preset, presets } from "./data";
import { shareOfGdp } from "./baseline";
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
