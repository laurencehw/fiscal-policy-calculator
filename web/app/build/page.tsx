import type { Metadata } from "next";
import { versionRef } from "@/lib/share";
import { PackageBuilder } from "@/components/PackageBuilder";
import { budgetAnatomy, buildCatalog, manifest, packageJoint, preset, socialSecurity, valuesArchetypes } from "@/lib/data";
import { extractScaleCheckReference } from "@/lib/scaleCheck";
import { ARCHIVED_AREA } from "@/lib/lawStatus";
import { estimateIdentity, onItsBaseline, type EstimateIdentity } from "@/lib/identity";
import { listPriceStatus } from "@/lib/package";
import { solvencySlice } from "@/lib/socialSecurity";
import { siteUrl } from "@/lib/site";
import { StaleLink } from "@/components/StaleLink";
import { HowToRead } from "@/components/HowToRead";
import { READING_AIDS } from "@/lib/readingAids";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Build",
  description: "Put policies together and see what the package does to the ten-year deficit.",
  path: "/build",
});

export default function Build() {
  const rows = buildCatalog();
  // Illustrative reconstructions come after the live areas, as in the app, and presets
  // scored against pre-2025 law come last, in their own archived group.
  const archived = rows.filter((r) => r.area === ARCHIVED_AREA);
  const live = rows.filter((r) => r.area !== ARCHIVED_AREA);
  const ordered = [...live.filter((r) => !r.illustrative), ...live.filter((r) => r.illustrative), ...archived];
  // The calculator's own ten-year conventional score, for rows that are also Explore presets.
  const calculator: Record<string, number> = {};
  // Build ids that have a calculator conventional year-by-year path for /budget overlays.
  const budgetOverlayIds: string[] = [];
  // Each scored row's validation tier, so the calculator total can say which tiers it mixes.
  const tiers: Record<string, string> = {};
  const identities: Record<string, { listed: EstimateIdentity; model: EstimateIdentity | null }> = {};
  const frame = manifest();
  const scaleCheckRef = extractScaleCheckReference(budgetAnatomy(), []);
  const site = {
    budget_window: frame.budget_windows[0] ?? "",
    baseline_vintage: frame.baseline_vintages[0] ?? "",
  };
  for (const row of ordered) {
    const scored = preset(row.build_id)?.conventional ?? null;
    if (scored && typeof scored.ten_year_deficit_impact === "number") {
      calculator[row.build_id] = scored.ten_year_deficit_impact;
      tiers[row.build_id] = scored.credibility?.own_row_tier ?? "none";
      if (Array.isArray(scored.year_by_year) && scored.year_by_year.length > 0) {
        budgetOverlayIds.push(row.build_id);
      }
    }
    const model = scored ? onItsBaseline(estimateIdentity(scored, "model"), row.status) : null;
    // "Published" only when a document prints the figure. A row listed at the calculator's own
    // score carries the calculator's tag.
    const priced = listPriceStatus(row);
    const source = scored ? { ...scored, cbo_source: row.source } : { ...site, credibility: null, cbo_source: row.source };
    const listed =
      priced === "calculator" && model ? model : estimateIdentity(source, priced === "published" ? "published" : "unpublished");
    identities[row.build_id] = { listed, model };
  }
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Tools</span>
        <h1>Build a package</h1>
        <p className="sentence">
          Each row shows a ten-year list price: a published estimate, or my own score where I found no published
          one. Where I score a policy that also has a published estimate, I show my figure under its name. Your
          package leads with the calculator&apos;s own total whenever it scores a policy you tick, and says how many
          it scored. A starting philosophy&apos;s package leads with the list prices, because it was chosen on them.
          The other total sits beside it, and you can lead with that instead. Every download, link and citation
          carries the total you lead with.
        </p>
        <p className="note">
          If you tick a policy that conflicts with one already chosen, the new one replaces it. A positive figure adds
          to the deficit and a negative one reduces it. Most published estimates cover other years than my scores do. I
          show how far apart the two are only when the years match. Each proposal&apos;s page compares them in full.
        </p>
        <StaleLink scoresDate={versionRef(frame.scores_date, frame.scores_fingerprint)} />
      </header>
      <HowToRead bullets={READING_AIDS.build} />
      <PackageBuilder
        rows={ordered}
        calculator={calculator}
        tiers={tiers}
        joint={packageJoint()}
        socialSecurity={solvencySlice(socialSecurity())}
        budgetWindow={site.budget_window}
        identities={identities}
        packageIdentity={estimateIdentity(site, "package-sum")}
        calculatorIdentity={estimateIdentity({ ...site, credibility: null }, "model")}
        baselineVintage={site.baseline_vintage}
        archetypes={valuesArchetypes()}
        scoresDate={versionRef(frame.scores_date, frame.scores_fingerprint)}
        site={siteUrl()}
        scaleCheckRef={scaleCheckRef}
        budgetOverlayIds={budgetOverlayIds}
      />
    </div>
  );
}
