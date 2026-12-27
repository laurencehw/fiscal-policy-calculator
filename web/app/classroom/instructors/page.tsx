import type { Metadata } from "next";
import Link from "next/link";
import { classroomIndex, classroomRubrics, snapshotFile, snapshotIndex } from "@/lib/data";
import { pageMeta } from "@/lib/meta";
import { NAV_ITEMS } from "@/lib/nav";
import { latestEntry } from "@/lib/research";

export const metadata: Metadata = pageMeta({
  title: "For instructors",
  description:
    "Rubrics, discussion questions, links for a class, and figures for slides, for courses that use the Fiscal Policy Calculator.",
  path: "/classroom/instructors",
});

type QuickLink = { href: string; label: string; blurb: string };

const EXTRA_QUICK_LINKS: Record<string, QuickLink> = {
  "/classroom/lab": {
    href: "/classroom/lab",
    label: "Guided lab",
    blurb:
      "A short walkthrough of how a budget score is built, checked against published estimates, and quoted, using this calculator's current figures.",
  },
  "/for/journalists": {
    href: "/for/journalists",
    label: "For journalists",
    blurb: "What a figure on the Fiscal Policy Calculator is, how to check it, and how to quote it.",
  },
};

const QUICK_LINK_HREFS = [
  "/classroom",
  "/classroom/lab",
  "/glossary",
  "/methods",
  "/for/journalists",
] as const;

export default function InstructorsPage() {
  const assignments = classroomIndex();
  const titleById = new Map(assignments.map((row) => [row.id, row.title]));
  const rubrics = classroomRubrics().entries;

  const latest = latestEntry(snapshotIndex());
  const license = latest ? snapshotFile(latest).data.license : null;

  const navByHref = new Map(NAV_ITEMS.map((item) => [item.href, item]));
  const quickLinks: QuickLink[] = QUICK_LINK_HREFS.flatMap((href) => {
    const navItem = navByHref.get(href);
    if (navItem) return [{ href: navItem.href, label: navItem.label, blurb: navItem.blurb }];
    const extra = EXTRA_QUICK_LINKS[href];
    return extra ? [extra] : [];
  });

  return (
    <>
      <header>
        <span className="eyebrow">
          <Link href="/classroom">Classroom</Link>
        </span>
        <h1>For instructors</h1>
        <p className="sentence">
          This page has a rubric and discussion questions for each problem set, and says how to make links for a class,
          request the worked answers and download figures for slides. No one needs an account, and a student&apos;s
          progress is saved only in the browser they use.
        </p>
      </header>

      <section className="reading" aria-labelledby="rubrics-head">
        <h2 id="rubrics-head">Rubrics and discussion questions</h2>
        <div className="rubrics">
          {rubrics.map((entry) => {
            const isLab = entry.id === "lab";
            const title = isLab ? "Guided lab" : (titleById.get(entry.id) ?? entry.id);
            const href = isLab ? "/classroom/lab" : `/classroom/${entry.id}`;
            return (
              <details key={entry.id} className="rubric">
                <summary>{title}</summary>
                <div className="rubric-body">
                  <p className="note">
                    <Link href={href}>{title}</Link>
                  </p>
                  <h3>What a full-credit answer explains</h3>
                  <ul>
                    {entry.full_credit.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                  <h3>Common misconceptions</h3>
                  <ul>
                    {entry.misconceptions.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                  <h3>Discussion questions</h3>
                  <ul>
                    {entry.debrief.map((question) => (
                      <li key={question}>{question}</li>
                    ))}
                  </ul>
                </div>
              </details>
            );
          })}
        </div>
      </section>

      <section className="reading" aria-labelledby="class-links-head">
        <h2 id="class-links-head">Links for a class</h2>
        <p>
          At the end of each problem set, &ldquo;For instructors&rdquo; makes a link that opens it at one level. It also
          copies a text for your course page and prints a blank worksheet. You can add the level to an address yourself,
          for example <code style={{ whiteSpace: "nowrap" }}>?level=graduate</code>.
        </p>
        <p>
          Tailor can make a frozen link, which gives a whole class the same policy and baseline. The control shows when
          you <Link href="/tailor?classroom=1">open Tailor for a class</Link>.
        </p>
      </section>

      <section className="reading" aria-labelledby="notes-head">
        <h2 id="notes-head">Worked answers</h2>
        <p>
          I keep the worked answers off the public site, so that students cannot copy them. To request them, email{" "}
          <a href="mailto:laurence@lwilsesamson.com">laurence@lwilsesamson.com</a>.
        </p>
      </section>

      <section className="reading" aria-labelledby="figures-head">
        <h2 id="figures-head">Figures for slides</h2>
        <p>
          On a proposal page, &ldquo;Slide PNG&rdquo; downloads the chart at the size of a slide, with its title, its
          estimate tag and the site&apos;s address.
        </p>
        {license ? <p className="note">License: {license}.</p> : null}
      </section>

      <section className="reading" aria-labelledby="links-head">
        <h2 id="links-head">Quick links</h2>
        <dl className="scorers">
          {quickLinks.map((item) => (
            <div key={item.href}>
              <dt>
                <Link href={item.href}>{item.label}</Link>
              </dt>
              <dd>
                <p>{item.blurb}</p>
              </dd>
            </div>
          ))}
        </dl>
      </section>
    </>
  );
}
