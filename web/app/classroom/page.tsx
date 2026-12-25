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
          the model, the site checks it against a fresh run at your settings. That keeps the problem sets current when
          I update the baseline.
        </p>
        <p className="note">
          New here? <Link href="/classroom/lab">Try the 15-minute lab</Link>.
        </p>
        <p className="note">
          Teaching with this? <Link href="/classroom/instructors">See the instructor page</Link>.
        </p>
        <p className="note">
          Progress is saved in this browser only. When you finish, print the submission page or save it as a PDF to hand
          in. For plain definitions of the public-finance terms used in these problem sets, see the{" "}
          <Link href="/glossary">glossary</Link>.
        </p>
        <details className="whytip">
          <summary>For instructors</summary>
          <p>
            The link to an assignment opens at the level in its address, for example <code>?level=graduate</code>. Tailor can
            also make a frozen link that pins a policy and the baseline for a whole class. Open Tailor with <code>?classroom=1</code>.
          </p>
        </details>
      </header>
      <section className="workedcard" aria-labelledby="worked-head">
        <h2 id="worked-head">A worked comparison</h2>
        <p>
          <Link href="/explore/salt-cap-repeal/worked">Repeal the SALT cap: why two estimates differ</Link>. Students
          predict whether the gap between the calculator and Tax Foundation comes from modeling, values or data, then
          see how much of it is left once both cover the same years. A second question asks why Penn Wharton&apos;s own two
          figures for the same repeal are so far apart.
        </p>
      </section>
      <SyllabusMap rows={syllabus} />
      <ul className="presetlist">
        {rows.map((row) => {
          const tag = baselineTag(row.baseline_mode);
          return (
            <li key={row.id}>
              <span>
                <Link href={`/classroom/${row.id}`}>{row.title}</Link>
                <small className="classmeta">
                  {row.levels.map((l) => `${LEVEL_LABELS[l]} (${row.exercises[l] ?? 0})`).join(" · ")}
                </small>
                <small className="classmeta">
                  Asked against:{" "}
                  {tag.archived ? <span className="tierbadge">{tag.label}</span> : tag.label.toLowerCase()}
                </small>
              </span>
              <span className="fig">{row.minutes} min</span>
            </li>
          );
        })}
      </ul>
    </>
  );
}
