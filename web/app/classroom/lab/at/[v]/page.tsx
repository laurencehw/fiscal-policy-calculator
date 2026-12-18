import type { Metadata } from "next";
import Link from "next/link";
import { GuidedLab } from "@/components/GuidedLab";
import { manifest, presets, snapshotFile, snapshotIndex } from "@/lib/data";
import { baselinePhrase } from "@/lib/identity";
import {
  buildLabPresetFromSnapshot,
  LAB_PRESET_IDS,
  labUnavailableSentence,
  type LabPreset,
} from "@/lib/lab";
import { pageMeta } from "@/lib/meta";
import { latestEntry, resolveSnapshot } from "@/lib/research";
import { longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { LabBody } from "../../LabBody";

// "/classroom/lab?v=<ref>" lands here through a rewrite (next.config.ts), so the
// address bar keeps the original link. Nothing is pre-built at deploy time; each
// requested ref renders on first request and is cached thereafter.
export const dynamicParams = true;

export function generateStaticParams(): { v: string }[] {
  return [];
}

function isCurrentRef(entryId: string | null, latestId: string | null, currentRef: string): boolean {
  return entryId !== null && (entryId === latestId || entryId === currentRef);
}

const LAB_TITLE = "Score a proposal in 15 minutes";
const LAB_DESCRIPTION =
  "A short walkthrough of how a budget score is built, checked against published estimates, and quoted, using this calculator's current figures.";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ v: string }>;
}): Promise<Metadata> {
  const { v } = await params;
  const index = snapshotIndex();
  const latest = latestEntry(index);
  const entry = resolveSnapshot(index, v);
  const m = manifest();
  const currentRef = versionRef(m.scores_date, m.scores_fingerprint);

  if (isCurrentRef(entry?.id ?? null, latest?.id ?? null, currentRef)) {
    return pageMeta({
      title: LAB_TITLE,
      description: LAB_DESCRIPTION,
      path: "/classroom/lab",
    });
  }

  if (!entry) {
    const meta = pageMeta({
      title: LAB_TITLE,
      description: LAB_DESCRIPTION,
      path: "/classroom/lab",
    });
    return {
      ...meta,
      robots: { index: false, follow: true },
    };
  }

  const dateLabel = longDate(entry.scores_date);
  const meta = pageMeta({
    title: `${LAB_TITLE} (figures of ${dateLabel})`,
    description: `A short walkthrough of how a budget score is built, checked against published estimates, and quoted, pinned to figures dated ${dateLabel}.`,
    path: "/classroom/lab",
  });
  return {
    ...meta,
    robots: { index: false, follow: true },
  };
}

export default async function PinnedClassroomLabPage({
  params,
}: {
  params: Promise<{ v: string }>;
}) {
  const { v } = await params;
  const index = snapshotIndex();
  const latest = latestEntry(index);
  const entry = resolveSnapshot(index, v);
  const m = manifest();
  const currentRef = versionRef(m.scores_date, m.scores_fingerprint);

  if (isCurrentRef(entry?.id ?? null, latest?.id ?? null, currentRef)) {
    return <LabBody />;
  }

  if (!entry) {
    return <LabBody notice={labUnavailableSentence(index, v)} />;
  }

  const { data: snapshot } = snapshotFile(entry);
  const presetIndex = presets();
  const site = siteUrl();
  const labPresets: LabPreset[] = LAB_PRESET_IDS.map((id) =>
    buildLabPresetFromSnapshot(snapshot, id, {
      site,
      info: presetIndex.find((row) => row.id === id) ?? null,
    }),
  ).filter((item): item is LabPreset => item !== null);

  if (labPresets.length === 0) {
    return <LabBody notice={labUnavailableSentence(index, v)} />;
  }

  const baseline = baselinePhrase(snapshot.baseline_vintages?.[0]);

  return (
    <>
      <header>
        <span className="eyebrow noprint">
          <Link href="/classroom">Classroom</Link> · Guided lab
        </span>
        <h1>{LAB_TITLE}</h1>
        <p className="sentence noprint">
          A short walkthrough of how a budget score is built, checked against published estimates, and quoted.
        </p>
        <p className="note noprint">
          Progress is saved in this browser only, separately from the unpinned lab.
        </p>
        <p className="note frozenbanner noprint" role="status">
          Pinned to figures dated {longDate(snapshot.scores_date)} (snapshot {snapshot.id}). The current figures are on
          the <Link href="/classroom/lab">unpinned lab</Link>.
        </p>
      </header>
      <GuidedLab
        presets={labPresets}
        scoresDate={snapshot.scores_date}
        baseline={baseline}
        pinnedSnapshotId={snapshot.id}
      />
    </>
  );
}
