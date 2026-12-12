import type { Metadata } from "next";
import { ExploreList } from "@/components/ExploreList";
import { manifest, preset, presetsByArea } from "@/lib/data";
import type { ExploreRow, ExploreTier } from "@/lib/explore";
import { presetDisplayName } from "@/lib/format";
import { estimateIdentity } from "@/lib/identity";
import { currentLawFigure } from "@/lib/lawStatus";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Explore",
  description: "Every preset proposal, with its ten-year deficit effect.",
  path: "/explore",
});

const norm = (w: string) => w.replace(/\s+/g, "").replace(/[–—]/g, "-").toUpperCase().replace(/^FY/, "");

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
      const gapPct =
        cred && tier !== null && tier !== "fitted" && typeof cred.own_row_abs_pct_error === "number" && Number.isFinite(cred.own_row_abs_pct_error)
          ? cred.own_row_abs_pct_error
          : null;
      return {
        id: info.id,
        name: presetDisplayName(info),
        area: group.area,
        conventional: scored?.conventional.ten_year_deficit_impact ?? null,
        published,
        status: info.status ?? null,
        currentLaw: currentLawFigure(info.status, (id) => preset(id)?.conventional.ten_year_deficit_impact ?? null),
        tier,
        gapPct,
        // The audited gap is measured on the published estimate's own terms; say so when those differ from this row's.
        gapMatched: gapPct !== null && Boolean(cred?.own_row_window) && norm(cred!.own_row_window!.split(",")[0]) !== norm(m.budget_windows[0] ?? ""),
        illustrative: group.area.startsWith("Illustrative"),
      };
    }),
  );
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Explore</span>
        <h1>Proposals</h1>
        <p className="sentence">
          Ten-year conventional deficit effects, {m.budget_windows.join(", ")}, with this calculator&apos;s score
          beside the published score where one exists.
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
