import type { Metadata } from "next";
import { workedHref } from "@/lib/workedComparison";
import Link from "next/link";
import { SectionNav } from "@/components/SectionNav";
import {
  CHANGES_DAYS,
  byDate,
  byReason,
  changeSentence,
  collapseSameDay,
  recentChanges,
  scoreMove,
  type ChangeItem,
} from "@/lib/changes";
import { changes, errata, manifest, presets } from "@/lib/data";
import { entryParts, referenceLink, severityLabel, snapshotHref, sortErrata, surfaceLabel } from "@/lib/errata";
import { presetDisplayName, shortLabel } from "@/lib/format";
import { longDate } from "@/lib/share";
import { pageMeta } from "@/lib/meta";
import type { ErrataEntry } from "@/lib/types";

export const metadata: Metadata = pageMeta({
  title: "What changed",
  description: "Every correction to the site, and the scores that moved in the last thirty days.",
  path: "/changes",
});

// Re-read hourly so "the last 30 days" is counted from today, not from the build.
export const revalidate = 3600;

/** One correction: what was wrong on a line that opens to the whole entry. */
function Correction({ entry }: { entry: ErrataEntry }) {
  const { headline, rest } = entryParts(entry.summary);
  const ref = referenceLink(entry.reference);
  return (
    <li className="entry" id={entry.id}>
      <p className="entrymeta">
        <b>{longDate(entry.date_logged)}</b>{" "}
        <span>
          {severityLabel(entry.severity).replace(/ correction$/, "")} · {entry.id}
        </span>
      </p>
      <details>
        <summary>{headline}</summary>
        {rest ? <p>{rest}</p> : null}
        <p className="note">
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
        </p>
      </details>
    </li>
  );
}

/** The two cells of a score before and after its move. */
function Move({ pair }: { pair: ReturnType<typeof scoreMove> }) {
  const still = pair && !pair.moved ? "still" : undefined;
  return (
    <>
      <td className={still}>{pair?.before}</td>
      <td className={still}>{pair?.after}</td>
    </>
  );
}

export default function ChangesPage() {
  const file = changes();
  const corrections = sortErrata(errata());
  const today = new Date().toISOString().slice(0, 10);
  const recent = recentChanges(file.items, today);
  const days = byDate(collapseSameDay(recent)).map(({ date, items }) => ({
    date,
    scores: byReason(items.filter((item) => item.kind === "preset"), recent),
    others: items.filter((item) => item.kind !== "preset"),
  }));
  // A preset renamed since the change is listed under its current name, with the old one beside it.
  const currentName = new Map(presets().map((info) => [info.id, presetDisplayName(info)]));
  const nameOf = (item: ChangeItem) => currentName.get(item.id) ?? shortLabel(item.title);
  const scoresDate = manifest().scores_date;
  const threshold = `${(file.threshold * 100).toFixed(1)}%`;
  return (
    <>
      <header>
        <span className="eyebrow">What changed</span>
        <h1>Corrections, and scores that moved</h1>
        <p className="sentence">
          The calculator scores every proposal again each night. This page lists every correction to the site, and
          then what moved in the last {CHANGES_DAYS} days, newest first: any proposal whose score (conventional or with
          economic feedback) moved by more than {threshold}, any bill added to the Bill tracker, and any new baseline.
        </p>
        {scoresDate ? <p className="note">The scores were last recomputed on {longDate(scoresDate)}.</p> : null}
      </header>

      <SectionNav
        side
        links={[
          { label: "Corrections", href: "#corrections" },
          ...days.map(({ date }) => ({ label: longDate(date).replace(/ \d{4}$/, ""), href: `#day-${date}` })),
        ]}
      />

      <section id="corrections" className="reading" aria-labelledby="corrections-head">
        <h2 id="corrections-head">Corrections</h2>
        <p>
          When I find a bug in the model, a published score that I copied wrongly, or a wrong caveat on a page, I fix it
          and log it here, and it stays on this record. Each line below says what was wrong, and opens to the whole
          entry.
        </p>
        <p className="note">
          I never rewrite a <Link href="/data">snapshot</Link>, which is a dated copy of the site&apos;s figures. The fix
          goes into a new one, and the entry names the snapshots before and after it where they were recorded. Routine
          updates to the baseline and to parameters appear in the 30-day list below.
        </p>
        {corrections.length ? (
          <ul className="entries">
            {corrections.map((entry) => (
              <Correction key={entry.id} entry={entry} />
            ))}
          </ul>
        ) : (
          <p className="note">No corrections have been logged yet.</p>
        )}
      </section>

      {days.length ? (
        days.map(({ date, scores, others }) => (
          <section className="reading" key={date} aria-labelledby={`day-${date}`}>
            <h2 id={`day-${date}`}>{longDate(date)}</h2>
            {scores.length ? (
              <div className="tablescroll">
                <table className="sheet named moves">
                  <thead>
                    <tr>
                      <th scope="col">Proposal</th>
                      <th scope="col">Score before</th>
                      <th scope="col">Score after</th>
                      <th scope="col">With economic feedback, before</th>
                      <th scope="col">With economic feedback, after</th>
                    </tr>
                  </thead>
                  {scores.map(({ reason, scores: moved }) => (
                    <tbody key={moved[0].id}>
                      {moved.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <Link href={item.href}>{nameOf(item)}</Link>
                            {nameOf(item) !== shortLabel(item.title) ? ` (then called ${shortLabel(item.title)})` : ""}
                            {workedHref(item.id) ? (
                              <span className="cite">
                                <Link href={workedHref(item.id)!}>Why it differs from the published estimate</Link>
                              </span>
                            ) : null}
                          </td>
                          <Move pair={scoreMove(item.old, item.new)} />
                          <Move pair={scoreMove(item.old_dynamic, item.new_dynamic)} />
                        </tr>
                      ))}
                      {reason ? (
                        <tr className="why">
                          <td colSpan={5}>
                            <p>
                              {reason.text}. <a href={reason.href}>{referenceLink(reason.href)?.label ?? "The change"}</a>
                            </p>
                          </td>
                        </tr>
                      ) : null}
                    </tbody>
                  ))}
                </table>
              </div>
            ) : null}
            {others.length ? (
              <ul>
                {others.map((item) => (
                  <li key={`${item.kind}-${item.id}`}>
                    {item.href.startsWith("/") ? (
                      <Link href={item.href}>{item.title}</Link>
                    ) : (
                      <a href={item.href}>{item.title}</a>
                    )}
                    . {changeSentence(item)}
                  </li>
                ))}
              </ul>
            ) : null}
          </section>
        ))
      ) : (
        <p className="note">
          Nothing has moved in the last {CHANGES_DAYS} days. A night with no change writes nothing here.
        </p>
      )}
    </>
  );
}
