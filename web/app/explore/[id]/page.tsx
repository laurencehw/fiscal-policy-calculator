import type { Metadata } from "next";
import { preset, presets, views } from "@/lib/data";
import { direction, money, plainDescription, presetDisplayName, shortLabel } from "@/lib/format";
import { currentLawFigure } from "@/lib/lawStatus";
import { pageMeta } from "@/lib/meta";
import { takeaway } from "@/lib/takeaway";
import { PresetBody } from "./PresetBody";

export const dynamicParams = false;

export function generateStaticParams() {
  return presets().map((info) => ({ id: info.id }));
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const file = preset(id);
  if (!file) return {};
  const c = file.conventional;
  const info = presets().find((row) => row.id === id);
  const lawNow = currentLawFigure(info?.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
  const against = info?.status?.pre_2025_law ? " against pre-2025 law" : "";
  const name = info ? presetDisplayName(info) : shortLabel(c.policy_name);
  const meta = pageMeta({
    title: name,
    description: `${money(c.ten_year_deficit_impact)} over ${c.budget_window}${against}: ${direction(c.ten_year_deficit_impact)}. ${plainDescription(c.policy_description)}`.slice(0, 199),
    path: `/explore/${id}`,
  });
  // The share card's text is the page's own opening sentence, so a link preview
  // says what the page says first.
  const opener = takeaway({
    c,
    table: views(id)?.distribution.groupings.jct_dollar,
    status: info?.status,
    currentLaw: lawNow,
    isPublished: info?.cbo_published !== false,
  });
  // This page's own card (./opengraph-image.tsx). Named here because a page's
  // explicit images would otherwise replace the file-based one.
  const card = { url: `/explore/${id}/opengraph-image`, width: 1200, height: 630, alt: `${name}: ten-year deficit effect` };
  return {
    ...meta,
    openGraph: { ...meta.openGraph, description: opener, images: [card] },
    twitter: { ...meta.twitter, description: opener, images: [card.url] },
  };
}

export default async function PresetPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <PresetBody id={id} />;
}
