import type { Metadata } from "next";
import { workedHref } from "@/lib/workedComparison";
import Link from "next/link";
import { CATEGORY_LABEL, CHANGES_DAYS, byDate, changeReason, collapseSameDay, changeSentence, isNegligibleEstimate, recentChanges } from "@/lib/changes";
import { changes, errata, manifest, presets } from "@/lib/data";
import { referenceLink, severityLabel, snapshotHref, sortErrata, surfaceLabel } from "@/lib/errata";
import { presetDisplayName, shortLabel } from "@/lib/format";
import { longDate } from "@/lib/share";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "What changed",
  description: "Scores that moved and new CBO estimates, from the last thirty days of nightly exports.",
  path: "/changes",
});

// Re-read hourly so "the last 30 days" is counted from today, not from the build.
export const revalidate = 3600;

export default function ChangesPage() {
  const file = changes();
  const corrections = sortErrata(errata());
  const today = new Date().toISOString().slice(0, 10);
  const recent = recentChanges(file.items, today);
  const negligible = recent.filter(isNegligibleEstimate).length;
  const groups = byDate(collapseSameDay(recent.filter((item) => !isNegligibleEstimate(item))));
  // A preset renamed since the change is listed under its current name, with the old one beside it.
  const currentName = new Map(presets().map((info) => [info.id, presetDisplayName(info)]));
  const scoresDate = manifest().scores_date;
  const threshold = `${(file.threshold * 100).toFixed(1)}%`;
  return (
    <div className="work">
      <header>
        <span className="eyebrow">What changed</span>
        <h1>Scores and data that moved</h1>
        <p className="sentence">
          Each night I score every proposal again and pull new bills. This page lists what moved in the last{" "}
          {CHANGES_DAYS} days, newest first. It includes any proposal whose score (conventional or with macroeconomic
          feedback) moved by more than {threshold}, any new CBO estimate in the tracker, and any new baseline.
        </p>
        <p className="note">
          A score change means the calculator&apos;s own figure moved. A data refresh means something it reads moved,
          such as a CBO estimate or the baseline.
          {scoresDate ? ` The scores were last recomputed on ${longDate(scoresDate)}.` : ""}
        </p>
      </header>

      <section id="corrections" className="changes" aria-labelledby="corrections-head">
        <h2 id="corrections-head">Corrections and errata</h2>
        <p className="note">
          I do not rewrite a frozen snapshot. When I find a bug in the model, a transcription error in a published
          score, or a wrong caveat on a page, I fix it in a new commit. The export writes a new snapshot, and I log the
          error here with the snapshots before and after where recorded. Routine baseline and parameter updates appear
          in the 30-day list below. Mistakes stay on this record.
        </p>
        {corrections.length ? (
          <ul className="marked changelist">
            {corrections.map((entry) => {
              const ref = referenceLink(entry.reference);
              return (
                <li key={entry.id} id={entry.id}>
                  <span className="tag">{severityLabel(entry.severity)}</span>{" "}
                  <strong>{longDate(entry.date_logged)}</strong> ({entry.id}). {entry.summary}{" "}
                  Affected pages:{" "}
                  {entry.affected_surfaces.map((surface, index) => (
                    <span key={surface}>
                      {index > 0 ? ", " : ""}
                      <Link href={surface}>{surfaceLabel(surface)}</Link>
                    </span>
                  ))}
                  .
                  {entry.snapshot_before || entry.snapshot_after ? (
                    <>
                      {" "}
                      Snapshots:{" "}
                      {entry.snapshot_before ? (
                        <a href={snapshotHref(entry.snapshot_before)}>
                          <code>{entry.snapshot_before}</code>
                        </a>
                      ) : (
                        "none recorded before"
                      )}
                      {" to "}
                      {entry.snapshot_after ? (
                        <a href={snapshotHref(entry.snapshot_after)}>
                          <code>{entry.snapshot_after}</code>
                        </a>
                      ) : (
                        "none recorded after"
                      )}
                      .
                    </>
                  ) : null}
                  {ref ? (
                    <>
                      {" "}
                      Record: <a href={ref.href}>{ref.label}</a>.
                    </>
                  ) : null}
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="note">No corrections have been logged yet.</p>
        )}
      </section>

      {negligible ? (
        <p className="note">
          Not listed: {negligible} new CBO estimate{negligible === 1 ? "" : "s"} of under $0.1B either way, which the
          bill tracker shows.
        </p>
      ) : null}
      {groups.length ? (
        groups.map((group) => (
          <section className="changes" key={group.date} aria-labelledby={`day-${group.date}`}>
            <h2 id={`day-${group.date}`}>{longDate(group.date)}</h2>
            <ul className="marked changelist">
              {group.items.map((item) => (
                <li key={`${item.kind}-${item.id}`} className={`change ${item.category}`}>
                  <span className="tag">{CATEGORY_LABEL[item.category]}</span>{" "}
                  {item.href.startsWith("/") ? (
                    <Link href={item.href}>
                      {item.kind === "preset" ? (currentName.get(item.id) ?? shortLabel(item.title)) : item.title}
                    </Link>
                  ) : (
                    <a href={item.href}>{item.title}</a>
                  )}
                  {item.kind === "preset" &&
                  currentName.has(item.id) &&
                  currentName.get(item.id) !== shortLabel(item.title)
                    ? ` (then called ${shortLabel(item.title)})`
                    : ""}
                  . {changeSentence(item)}
                  {item.kind === "preset" && workedHref(item.id) ? (
                    <>
                      {" "}
                      <Link href={workedHref(item.id)!}>Why it differs from the published estimate</Link>.
                    </>
                  ) : null}
                  {changeReason(item) ? (
                    <>
                      {" "}
                      Why: {changeReason(item)!.text} (<a href={changeReason(item)!.href}>the change</a>).
                    </>
                  ) : null}
                </li>
              ))}
            </ul>
          </section>
        ))
      ) : (
        <p className="note">
          Nothing has moved in the last {CHANGES_DAYS} days. A night with no change writes nothing here.
        </p>
      )}
    </div>
  );
}
