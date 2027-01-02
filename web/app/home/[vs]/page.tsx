import type { Metadata } from "next";
import { HomeView } from "@/components/HomeView";
import { JsonLd } from "@/components/JsonLd";
import { manifest, presets } from "@/lib/data";
import { homeCandidates, homePair } from "@/lib/home";
import { homeJsonLd } from "@/lib/jsonld";
import { homeMeta } from "@/lib/meta";
import { siteUrl } from "@/lib/site";

// "/?vs=<id>" lands here through a rewrite (next.config.ts), so the address bar
// keeps the old URL. Every candidate is built ahead; anything else falls back to
// the default pair, as homePair always did, and is cached on first request.
export function generateMetadata(): Metadata {
  return homeMeta({
    count: presets().length,
    window: manifest().budget_windows[0] ?? "ten years",
  });
}

export function generateStaticParams() {
  return homeCandidates().map((c) => ({ vs: c.id }));
}

export default async function HomePair({ params }: { params: Promise<{ vs: string }> }) {
  const { vs } = await params;
  const ld = homeJsonLd({
    site: siteUrl(),
    count: presets().length,
    window: manifest().budget_windows[0] ?? "ten years",
  });
  return (
    <>
      <JsonLd data={ld} />
      <HomeView pair={homePair(decodeURIComponent(vs))} />
    </>
  );
}
