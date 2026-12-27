import { versionRef } from "@/lib/share";
import type { Metadata } from "next";
import { Suspense } from "react";
import { Tailor } from "@/components/Tailor";
import { StaleLink } from "@/components/StaleLink";
import { HowToRead } from "@/components/HowToRead";
import { READING_AIDS } from "@/lib/readingAids";
import { budgetAnatomy, evidence, manifest, preset, presets } from "@/lib/data";
import { extractScaleCheckReference, TAILOR_TARGET_NODE_IDS } from "@/lib/scaleCheck";
import { TAILOR_SHAPES } from "@/lib/adjust";
import { estimateIdentity } from "@/lib/identity";
import { presetDisplayName } from "@/lib/format";
import type { PresetMatch } from "@/components/Tailor";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Tailor",
  description: "Score your own change in the income, capital gains or corporate tax rate over ten years.",
  path: "/tailor",
});

export default function TailorPage() {
  const scoresDate = versionRef(manifest().scores_date, manifest().scores_fingerprint);
  const scaleCheckRef = extractScaleCheckReference(budgetAnatomy(), TAILOR_TARGET_NODE_IDS);
  // The presets Tailor can reproduce, with what their pages say about the published score.
  const index = presets();
  const matches: Record<string, PresetMatch> = {};
  for (const id of Object.keys(TAILOR_SHAPES)) {
    const file = preset(id);
    const info = index.find((row) => row.id === id);
    if (!file || !info) continue;
    const c = file.conventional;
    matches[id] = {
      id,
      name: presetDisplayName(info),
      tenYear: c.ten_year_deficit_impact,
      credibility: c.credibility,
      published:
        info.cbo_published && info.cbo_source ? estimateIdentity({ ...c, cbo_source: info.cbo_source }, "published") : null,
    };
  }
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Tailor</span>
        <h1>Score your own rate change</h1>
        <p className="sentence">
          Raise or cut the tax rate on income, on capital gains and dividends, or on corporate profits, and the
          calculator scores what that does to the deficit over ten years.
        </p>
        <p className="note">
          For spending changes, see <a href="/build">Build</a>, which lists the spending options with their published
          scores.
        </p>
        <StaleLink scoresDate={scoresDate} />
      </header>
      <HowToRead bullets={READING_AIDS.tailor} />
      <Suspense>
        <Tailor
          scoresDate={scoresDate}
          presetMatches={matches}
          scaleCheckRef={scaleCheckRef}
          irsYear={evidence().data_vintages.irs_soi_latest_tax_year}
        />
      </Suspense>
    </div>
  );
}
