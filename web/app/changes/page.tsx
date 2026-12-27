import type { Metadata } from "next";
import { workedHref } from "@/lib/workedComparison";
import Link from "next/link";
import { CATEGORY_LABEL, CHANGES_DAYS, byDate, changeReason, collapseSameDay, changeSentence, recentChanges } from "@/lib/changes";
import { changes, errata, manifest, presets } from "@/lib/data";
import { referenceLink, severityLabel, snapshotHref, sortErrata, surfaceLabel } from "@/lib/errata";
import { presetDisplayName, shortLabel } from "@/lib/format";
import { longDate } from "@/lib/share";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "What changed",
  description: "Every correction to the site, and the scores that moved in the last thirty days.",
  path: "/changes",
});

// Re-read hourly so "the last 30 days" is counted from today, not from the build.
export const revalidate = 3600;

export default function ChangesPage() {
  const file = changes();
  const corrections = sortErrata(errata());
  const today = new Date().toISOString().slice(0, 10);
  const recent = recentChanges(file.items, today);
  const groups = byDate(collapseSameDay(recent));
  // A preset renamed since the change is listed under its current name, with the old one beside it.
  const currentName = new Map(presets().map((info) => [info.id, presetDisplayName(info)]));
  const scoresDate = manifest().scores_date;
  const threshold = `${(file.threshold * 100).toFixed(1)}%`;
  return (
    <div className="work">
      <header>
        <span className="eyebrow">What changed</span>
        <h1>Corrections, and scores that moved</h1>
        <p className="sentence">
          The calculator scores every proposal again each night. This page lists every correction to the site, and
          then what moved in the last {CHANGES_DAYS} days, newest first: any proposal whose score (conventional or with
          economic feedback) moved by more than {threshold}, any bill added to the Bill tracker, and any new baseline.
        </p>
        <p className="note">
          &ldquo;{CATEGORY_LABEL.score}&rdquo; means that the calculator&apos;s own figure moved.{" "}
          &ldquo;{CATEGORY_LABEL.data}&rdquo; means a new baseline, or a bill added to the tracker.
          {scoresDate ? ` The scores were last recomputed on ${longDate(scoresDate)}.` : ""}
        </p>
      </header>

      <section id="corrections" className="changes" aria-labelledby="corrections-head">
        <h2 id="corrections-head">Corrections</h2>
        <p className="note">
          When I find a bug in the model, a published score that I copied wrongly, or a wrong caveat on a page, I fix it
          and log it here, and it stays on this record. I never rewrite a{" "}
          <Link href="/data">snapshot</Link>, which is a dated copy of the site&apos;s figures. The fix goes into a new
          one, and the entry names the snapshots before and after it where they were recorded. Routine updates to the
          baseline and to parameters appear in the 30-day list below.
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
                  {changeReason(item, recent) ? (
                    <>
                      {" "}
                      Why: {changeReason(item, recent)!.text} (<a href={changeReason(item, recent)!.href}>the change</a>).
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
