import Link from "next/link";
import { CopyButton } from "@/components/CopyBrief";
import { GuidedLab } from "@/components/GuidedLab";
import { manifest, preset, presets, snapshotIndex, views } from "@/lib/data";
import { baselinePhrase } from "@/lib/identity";
import { buildLabPreset, LAB_PRESET_IDS, labPinRef, type LabPreset } from "@/lib/lab";
import { longDate, versionRef, withVersion } from "@/lib/share";
import { siteUrl } from "@/lib/site";

export function LabBody({ notice }: { notice?: string | null }) {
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

  const pinRef = labPinRef(snapshotIndex(), scoresRef);
  const pinUrl = pinRef ? withVersion(`${site}/classroom/lab`, pinRef) : "";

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
        {notice ? (
          <p className="note stalelink noprint" role="status">
            {notice}
          </p>
        ) : null}
      </header>
      <GuidedLab presets={labPresets} scoresDate={scoresDate} baseline={baseline} />
      {pinUrl ? (
        <div className="noprint">
          <p className="note">
            <b>Pin this lab.</b> A link with <code>?v=</code> and the name of a snapshot keeps the figures as they are in
            that snapshot.
          </p>
          <div className="buttons">
            <CopyButton text={pinUrl} label="Copy pinned link" className="quiet" />
          </div>
        </div>
      ) : null}
    </>
  );
}
