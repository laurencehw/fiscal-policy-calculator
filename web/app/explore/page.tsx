import type { Metadata } from "next";
import { ExploreList } from "@/components/ExploreList";
import { ILLUSTRATIVE_AREA } from "@/lib/areas";
import { manifest, preset, presetsByArea } from "@/lib/data";
import { gapWords, type ExploreRow, type ExploreTier } from "@/lib/explore";
import { presetDisplayName } from "@/lib/format";
import { estimateIdentity } from "@/lib/identity";
import { currentLawFigure } from "@/lib/lawStatus";
import { pageMeta } from "@/lib/meta";
import { rangePlace } from "@/lib/publishedRange";

export const metadata: Metadata = pageMeta({
  title: "Explore",
  description: "Every proposal with its ten-year effect on the federal deficit, beside the published score where one exists.",
  path: "/explore",
});

function rowTier(raw: string | null | undefined): ExploreTier | null {
  return raw === "out_of_sample" || raw === "reconstruction" || raw === "fitted" ? raw : null;
}

export default function Explore() {
  const m = manifest();
  const frame = { budget_window: m.budget_windows[0] ?? "", baseline_vintage: m.baseline_vintages[0] ?? "", credibility: null };
  const rows: ExploreRow[] = presetsByArea().flatMap((group) =>
    group.presets.map((info) => {
      const scored = preset(info.id);
      const published = info.cbo_score !== null && info.cbo_published ? info.cbo_score : null;
      const cred = published !== null ? scored?.conventional.credibility : null;
      const tier = cred ? rowTier(cred.own_row_tier) : null;
      const figure = scored?.conventional.ten_year_deficit_impact ?? null;
      const range = published !== null ? (info.cbo_range ?? null) : null;
      // A distance from one end of a range is not a gap, so the row says where the figure sits instead.
      const run = cred?.own_row_model_billions ?? figure;
      const gapPct =
        cred && !range && tier !== null && tier !== "fitted" && typeof cred.own_row_abs_pct_error === "number" && Number.isFinite(cred.own_row_abs_pct_error)
          ? cred.own_row_abs_pct_error
          : null;
      return {
        id: info.id,
        name: presetDisplayName(info),
        area: group.area,
        conventional: figure,
        published,
        publishedRange: range,
        rangePlace: range && run !== null ? rangePlace(run, range, "the range") : undefined,
        status: info.status ?? null,
        currentLaw: currentLawFigure(info.status, (id) => preset(id)?.conventional.ten_year_deficit_impact ?? null),
        tier,
        gapPct,
        gapWords: cred && gapPct !== null ? gapWords(cred, figure, m.budget_windows[0] ?? "") : undefined,
        illustrative: group.area === ILLUSTRATIVE_AREA,
      };
    }),
  );
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Explore</span>
        <h1>Proposals</h1>
        <p className="sentence">
          What each proposal would do to the federal deficit over {m.budget_windows.join(", ")}: this calculator&apos;s
          conventional score, beside the published one where it exists. Positive figures add to the deficit, and
          negative ones reduce it.
        </p>
      </header>
      <ExploreList
        rows={rows}
        calculator={estimateIdentity(frame, "model")}
        published={estimateIdentity({ cbo_source: "Published", credibility: null }, "published")}
      />
    </div>
  );
}
