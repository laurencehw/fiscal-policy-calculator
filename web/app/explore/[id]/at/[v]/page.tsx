import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { FrozenPreset } from "@/components/FrozenPreset";
import { JsonLd } from "@/components/JsonLd";
import { manifest, preset, presets, snapshotFile, snapshotIndex, views } from "@/lib/data";
import { presetDisplayName, shortLabel } from "@/lib/format";
import { frozenEyebrow, frozenView } from "@/lib/frozenPreset";
import { proposalJsonLd } from "@/lib/jsonld";
import { againstPhrase, currentLawFigure } from "@/lib/lawStatus";
import { pageMeta } from "@/lib/meta";
import { latestEntry, resolveSnapshot } from "@/lib/research";
import { longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { effectLine, proposalTitle, searchDescription, shareTakeaway } from "@/lib/takeaway";
import { PresetBody } from "../../PresetBody";

// "/explore/<id>?v=<ref>" lands here through a rewrite (next.config.ts), so the
// address bar keeps the original share link. Nothing is pre-built at deploy time;
// each requested (id, v) pair renders on first request and is cached thereafter.
export const dynamicParams = true;

export function generateStaticParams(): { id: string; v: string }[] {
  return [];
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string; v: string }>;
}): Promise<Metadata> {
  const { id, v } = await params;
  const index = snapshotIndex();
  const latest = latestEntry(index);
  const entry = resolveSnapshot(index, v);
  const file = preset(id);
  const info = presets().find((row) => row.id === id);

  const currentRef = versionRef(manifest().scores_date, manifest().scores_fingerprint);
  if (!entry || !latest || entry.id === latest.id || entry.id === currentRef) {
    if (!file) return {};
    const c = file.conventional;
    const lawNow = currentLawFigure(info?.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
    const against = againstPhrase(info?.status);
    const name = info ? presetDisplayName(info) : shortLabel(c.policy_name);
    const meta = pageMeta({
      title: proposalTitle(name, c.ten_year_deficit_impact),
      description: searchDescription(effectLine(c.ten_year_deficit_impact, c.budget_window, against), c.policy_description),
      path: `/explore/${id}`,
    });
    const opener = shareTakeaway({
      c,
      dist: views(id)?.distribution,
      status: info?.status,
      currentLaw: lawNow,
      isPublished: info?.cbo_published !== false,
      source: info?.cbo_source,
    });
    const card = { url: `/explore/${id}/opengraph-image`, width: 1200, height: 630, alt: `${name}: ten-year deficit effect` };
    return {
      ...meta,
      openGraph: { ...meta.openGraph, description: opener, images: [card] },
      twitter: { ...meta.twitter, description: opener, images: [card.url] },
    };
  }

  const { data: snapshot } = snapshotFile(entry);
  const view = frozenView(snapshot, id);
  if (!view && !file) return {};
  const baseName = info ? presetDisplayName(info) : file ? shortLabel(file.conventional.policy_name) : view!.name;
  const dateLabel = longDate(entry.scores_date);
  const description =
    view && view.conventional !== null
      ? `${effectLine(view.conventional, view.budgetWindow)} Frozen figures from ${dateLabel}.`
      : `Frozen figures from ${dateLabel} (snapshot ${entry.id}).`;
  const meta = pageMeta({
    title: `${baseName} (figures of ${dateLabel})`,
    description,
    path: `/explore/${id}`,
  });
  return {
    ...meta,
    robots: { index: false, follow: true },
  };
}

export default async function FrozenPresetPage({
  params,
}: {
  params: Promise<{ id: string; v: string }>;
}) {
  const { id, v } = await params;
  const index = snapshotIndex();
  const latest = latestEntry(index);
  const entry = resolveSnapshot(index, v);

  // The current figures are today's page, whether the link names the newest snapshot or the
  // manifest's own reference (the two agree once the export has written its snapshot).
  const currentRef = versionRef(manifest().scores_date, manifest().scores_fingerprint);
  if (!entry || !latest || entry.id === latest.id || entry.id === currentRef) {
    const file = preset(id);
    const info = file ? presets().find((row) => row.id === id) : undefined;
    const ld = file
      ? proposalJsonLd({
          site: siteUrl(),
          id,
          name: info ? presetDisplayName(info) : shortLabel(file.conventional.policy_name),
          description: searchDescription(
            effectLine(
              file.conventional.ten_year_deficit_impact,
              file.conventional.budget_window,
              againstPhrase(info?.status),
            ),
            file.conventional.policy_description,
          ),
          dateModified: manifest().scores_date,
        })
      : null;
    return (
      <>
        {ld ? <JsonLd data={ld} /> : null}
        <PresetBody id={id} />
      </>
    );
  }

  const { data: snapshot } = snapshotFile(entry);
  const view = frozenView(snapshot, id);
  const file = preset(id);
  if (!view && !file) notFound();

  const info = presets().find((row) => row.id === id);
  const fallbackName = info ? presetDisplayName(info) : file ? shortLabel(file.conventional.policy_name) : id;
  const fallbackEyebrow = frozenEyebrow(snapshot.budget_windows[0] ?? null, snapshot.baseline_vintages[0] ?? null);
  const currentName = info ? presetDisplayName(info) : null;

  return (
    <FrozenPreset
      id={id}
      view={view}
      scoresDate={snapshot.scores_date}
      fallbackName={fallbackName}
      fallbackEyebrow={fallbackEyebrow}
      currentName={currentName}
    />
  );
}
