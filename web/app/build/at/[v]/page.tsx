import type { Metadata } from "next";
import Build from "../../page";
import { FrozenPackage } from "@/components/FrozenPackage";
import { manifest, snapshotFile, snapshotIndex } from "@/lib/data";
import { replayPackage, snapshotPackageData, unavailableSentence } from "@/lib/frozenPackage";
import { pageMeta } from "@/lib/meta";
import { latestEntry, resolveSnapshot, type SnapshotIndex } from "@/lib/research";
import { longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";

// "/build?policies=…&basis=…&v=<ref>" lands here through a rewrite (next.config.ts), so the
// address bar keeps the original share link. A link on the current figures renders today's
// Build unchanged; an older one reopens the package as cited beside the latest figures
// (outside review, 12 Dec 2026, task 07).
export const dynamic = "force-dynamic";

type Props = {
  params: Promise<{ v: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

function one(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value ?? "").trim();
}

function isCurrent(index: SnapshotIndex, entryId: string | null): boolean {
  const latest = latestEntry(index);
  const m = manifest();
  return entryId !== null && (entryId === latest?.id || entryId === versionRef(m.scores_date, m.scores_fingerprint));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { v } = await params;
  const entry = resolveSnapshot(snapshotIndex(), v);
  const meta = pageMeta({
    title: entry ? `Build: a package as cited on ${longDate(entry.scores_date)}` : "Build: a package from a link",
    description: "A Build package reopened on the figures its link was made on, beside the same package on the latest figures.",
    path: "/build",
  });
  return { ...meta, robots: { index: false, follow: true } };
}

export default async function FrozenPackagePage({ params, searchParams }: Props) {
  const { v } = await params;
  const query = await searchParams;
  const policies = one(query.policies);
  const basis = one(query.basis) || null;
  const index = snapshotIndex();
  const entry = resolveSnapshot(index, v);
  if (!policies || (entry && isCurrent(index, entry.id))) return <Build />;

  const latest = latestEntry(index);
  if (!latest) return <Build />;
  const latestSnapshot = snapshotFile(latest).data;
  const latestReplay = replayPackage(snapshotPackageData(latestSnapshot), policies, basis, latest.id);
  const cited = entry ? snapshotFile(entry).data : null;
  return (
    <FrozenPackage
      cited={cited ? replayPackage(snapshotPackageData(cited), policies, basis, cited.id) : null}
      citedRef={cited?.id ?? v}
      citedDate={cited?.scores_date ?? v.slice(0, 10)}
      unavailable={cited ? null : unavailableSentence(index, v)}
      latest={latestReplay}
      latestDate={latestSnapshot.scores_date}
      policies={policies}
      site={siteUrl()}
    />
  );
}
