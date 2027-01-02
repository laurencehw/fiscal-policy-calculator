import type { Metadata } from "next";
import { HomeView } from "@/components/HomeView";
import { JsonLd } from "@/components/JsonLd";
import { manifest, presets } from "@/lib/data";
import { homePair } from "@/lib/home";
import { homeJsonLd } from "@/lib/jsonld";
import { homeMeta } from "@/lib/meta";
import { siteUrl } from "@/lib/site";

// The home page names itself as canonical, as /home/<id> already does.
export function generateMetadata(): Metadata {
  return homeMeta({
    count: presets().length,
    window: manifest().budget_windows[0] ?? "ten years",
  });
}

// Pre-rendered at build time. A swapped pair (/?vs=<id>) is rewritten to
// /home/<id> in next.config.ts, which is cached per pair.
export default function Home() {
  const ld = homeJsonLd({
    site: siteUrl(),
    count: presets().length,
    window: manifest().budget_windows[0] ?? "ten years",
  });
  return (
    <>
      <JsonLd data={ld} />
      <HomeView pair={homePair(undefined)} />
    </>
  );
}
