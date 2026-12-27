import type { Metadata } from "next";
import Link from "next/link";
import { SyllabusMap } from "@/components/SyllabusMap";
import { LEVEL_LABELS, baselineTag } from "@/lib/classroom";
import { classroomIndex, presets } from "@/lib/data";
import { presetDisplayName } from "@/lib/format";
import { pageMeta } from "@/lib/meta";
import { NAV_ITEMS } from "@/lib/nav";
import { SYLLABUS_MAP, syllabusRows } from "@/lib/syllabus";

export const metadata: Metadata = pageMeta({
  title: "Classroom",
  description: "Problem sets in public finance that check each answer against the model, with hints, saved progress and a printable submission.",
  path: "/classroom",
});

export default function ClassroomPage() {
  const rows = classroomIndex();
  const pageLabels = new Map(NAV_ITEMS.map((item) => [item.href, item.label]));
  const presetNames = new Map(presets().map((item) => [item.id, presetDisplayName(item)]));
  const syllabus = syllabusRows(
    SYLLABUS_MAP,
    rows,
    (href) => pageLabels.get(href) ?? null,
    (id) => presetNames.get(id) ?? null,
  );
  return (
    <>
      <header>
        <span className="eyebrow">Classroom</span>
        <h1>Problem sets that check against the model</h1>
        <p className="sentence">
          Each assignment asks you to estimate something by hand, then checks your answer. Where an answer depends on
          the model, the site checks it against a fresh run at your settings, so the problem sets stay current when I
          update the baseline. Unless its entry says otherwise, an assignment asks about current law.
        </p>
      </header>

      <section className="linkpart" aria-labelledby="start-head">
        <h2 id="start-head">Start here</h2>
        <ul className="presetlist">
          <li>
            <span>
              <Link href="/classroom/lab">Guided lab: score a proposal</Link>
              <small className="linkmeta">Build a score step by step, check it against a published one and quote it.</small>
            </span>
            <span className="fig">15 min</span>
          </li>
          <li>
            <span>
              <Link href="/explore/salt-cap-repeal/worked">Worked comparison: why two estimates of ending the SALT cap differ</Link>
              <small className="linkmeta">
                Predict whether a gap comes from modeling, values or data, then see what is left of it once both cover the
                same years.
              </small>
            </span>
          </li>
        </ul>
      </section>

      <section className="linkpart" aria-labelledby="sets-head">
        <h2 id="sets-head">Problem sets</h2>
        <ul className="presetlist">
          {rows.map((row) => {
            const tag = baselineTag(row.baseline_mode);
            return (
              <li key={row.id}>
                <span>
                  <Link href={`/classroom/${row.id}`}>{row.title}</Link>
                  <small className="linkmeta">
                    {row.levels.map((l) => `${LEVEL_LABELS[l]}\u00a0(${row.exercises[l] ?? 0})`).join(" · ")}
                  </small>
                  {tag.archived ? (
                    <small className="linkmeta">
                      Asks about: <span className="tierbadge">{tag.label}</span>
                    </small>
                  ) : null}
                </span>
                <span className="fig">{row.minutes} min</span>
              </li>
            );
          })}
        </ul>
        <p className="note">
          The number after a level is how many exercises it has. Progress is saved in this browser only. When you finish,
          print the submission page or save it as a PDF to hand in. The <Link href="/glossary">glossary</Link> defines the
          public-finance terms used in these problem sets.
        </p>
      </section>

      <section className="linkpart" aria-labelledby="teach-head">
        <h2 id="teach-head">For instructors</h2>
        <p>
          Teaching with this? <Link href="/classroom/instructors">The instructor page</Link> has rubrics, links for a
          class and figures for slides.
        </p>
        <SyllabusMap rows={syllabus} />
      </section>
    </>
  );
}
