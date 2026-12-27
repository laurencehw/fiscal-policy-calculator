import type { Metadata } from "next";
import { CompareView } from "@/components/CompareView";
import { STARTING_SETS, compareHref, parseIds } from "@/lib/compare";
import { presets } from "@/lib/data";
import { presetDisplayName } from "@/lib/format";
import { pageMeta } from "@/lib/meta";

// "/compare?ids=<a,b,c>" lands here through a rewrite (next.config.ts), so the
// address bar keeps the query-string URL every link and share uses. The lists a
// visitor is most likely to open are built ahead: each proposal on its own (the
// Explore page's Compare link) and the sets that an empty page offers. Any other
// list is rendered on first request and then cached until the next deploy.

type Props = { params: Promise<{ ids: string }> };

/** A browser tab, a bookmark and a shared link name the proposals. */
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const index = presets();
  const { ids } = parseIds(decodeURIComponent((await params).ids), new Set(index.map((info) => info.id)));
  const names = index.filter((info) => ids.includes(info.id)).sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id)).map(presetDisplayName);
  const meta = pageMeta({
    title: names.length ? `Compare: ${names.join("; ")}` : "Compare",
    description: "Ten-year deficit effects side by side, the year-by-year path on one axis, and the published scores.",
    path: "/compare",
  });
  // The main address of every comparison is the empty page, but a link preview has to open this one.
  return { ...meta, openGraph: { ...meta.openGraph, url: compareHref(ids) } };
}

export function generateStaticParams() {
  return [...presets().map((info) => ({ ids: info.id })), ...STARTING_SETS.map(({ ids }) => ({ ids: ids.join(",") }))];
}

export default async function CompareList({ params }: Props) {
  const { ids } = await params;
  return <CompareView ids={decodeURIComponent(ids)} />;
}
