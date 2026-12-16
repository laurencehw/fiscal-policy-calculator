import type { Metadata } from "next";
import Link from "next/link";
import { GuidedLab } from "@/components/GuidedLab";
import { manifest, preset, presets, views } from "@/lib/data";
import { baselinePhrase } from "@/lib/identity";
import { buildLabPreset, LAB_PRESET_IDS, type LabPreset } from "@/lib/lab";
import { pageMeta } from "@/lib/meta";
import { longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";

export const metadata: Metadata = pageMeta({
  title: "Score a proposal in 15 minutes",
  description:
    "A short walkthrough of how a budget score is built, checked against published estimates, and quoted, using this calculator's current figures.",
  path: "/classroom/lab",
});

export default function ClassroomLabPage() {
  const m = manifest();
  const scoresRef = versionRef(m.scores_date, m.scores_fingerprint);
  const scoresDate = m.scores_date ?? "";
  const baseline = baselinePhrase(m.baseline_vintages?.[0]);
  const index = presets();
  const site = siteUrl();

  const labPresets: LabPreset[] = LAB_PRESET_IDS.map((id) =>
    buildLabPreset({
      id,
      file: preset(id),
      info: index.find((row) => row.id === id) ?? null,
      views: views(id),
      scoresDate: scoresRef,
      site,
    }),
  ).filter((item): item is LabPreset => item !== null);

  return (
    <>
      <header>
        <span className="eyebrow noprint">
          <Link href="/classroom">Classroom</Link> · Guided lab
        </span>
        <h1>Score a proposal in 15 minutes</h1>
        <p className="sentence noprint">
          A short walkthrough of how a budget score is built, checked against published estimates, and quoted, using this
          calculator&apos;s current figures.
        </p>
        <p className="note noprint">
          {scoresDate ? `Figures dated ${longDate(scoresDate)}${baseline ? `, ${baseline}` : ""}. ` : ""}Progress is saved
          in this browser only.
        </p>
      </header>
      <GuidedLab presets={labPresets} scoresDate={scoresDate} baseline={baseline} />
    </>
  );
}
