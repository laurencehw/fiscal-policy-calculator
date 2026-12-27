import type { Metadata } from "next";
import Link from "next/link";
import {
  ABOUT_AUTHOR_BIO,
  ABOUT_CITATION_TITLE,
  ABOUT_LEDE,
  ABOUT_LICENSE,
  ABOUT_WEIGHT_INTRO,
  ABOUT_WHAT_IT_IS,
  ABOUT_WHAT_IT_IS_NOT,
  TEXTBOOK_URL,
} from "@/lib/about";
import { uncapitalized } from "@/lib/format";
import { pageMeta } from "@/lib/meta";
import { PEER_SCORERS, SCORERS_INTRO, scorersVerifiedOn } from "@/lib/scorers";
import { longDate } from "@/lib/share";
import { AUTHOR_URL, CONTACT_EMAIL, REPO_URL, siteUrl } from "@/lib/site";

export const metadata: Metadata = pageMeta({
  title: "About",
  description: "What the Fiscal Policy Calculator is, who built it, and how much weight its numbers can carry.",
  path: "/about",
});

export default function About() {
  return (
    <>
      <header>
        <span className="eyebrow">Audit &amp; Data</span>
        <h1>About this calculator</h1>
        <p className="sentence">{ABOUT_LEDE}</p>
      </header>

      <section className="reading" aria-labelledby="what-it-is">
        <h2 id="what-it-is">What this site is</h2>
        <p>
          {ABOUT_WHAT_IT_IS} The site is a companion to the{" "}
          <a href={TEXTBOOK_URL}>Public Economics textbook</a>. On <Link href="/build">Build</Link>, you can start from
          your values instead of a list of policies.
        </p>
      </section>

      <section className="reading" aria-labelledby="what-it-is-not">
        <h2 id="what-it-is-not">What this site is not</h2>
        <ul>
          {ABOUT_WHAT_IT_IS_NOT.map((item) => (
            <li key={item.lead}>
              <b>{item.lead}</b> {item.body}
            </li>
          ))}
        </ul>
      </section>

      <section className="reading" aria-labelledby="who">
        <h2 id="who">Who built it</h2>
        <p>
          I am <a href={AUTHOR_URL}>Laurence Wilse-Samson</a>, {ABOUT_AUTHOR_BIO}
        </p>
      </section>

      <section className="reading" aria-labelledby="weight">
        <h2 id="weight">How much weight a number can carry</h2>
        <p>{ABOUT_WEIGHT_INTRO}</p>
        <p>
          <Link href="/methods">Methods</Link> explains how scoring works. The{" "}
          <Link href="/audit">benchmark audit</Link> gives the figures for each group and kind of policy, with their
          caveats, and lists every comparison. If you are reporting on a figure,{" "}
          <Link href="/for/journalists">For journalists</Link> covers what to check before quoting it.
        </p>
      </section>

      <section className="reading" aria-labelledby="other-scorers">
        <h2 id="other-scorers">How this site relates to other scorers</h2>
        <p>{SCORERS_INTRO}</p>
        <dl className="scorers">
          {PEER_SCORERS.map((scorer) => (
            <div key={scorer.id}>
              <dt>
                <a href={scorer.url} rel="noopener">
                  {scorer.name}
                </a>
              </dt>
              <dd>
                <p>{scorer.role}</p>
                <p>{scorer.relation}</p>
                <p>Go there {uncapitalized(scorer.goThere)}</p>
              </dd>
            </div>
          ))}
        </dl>
        <p className="note">
          I checked each description against the organization&apos;s own pages on {longDate(scorersVerifiedOn())}. If
          one is out of date or unfair, please <Link href="/contact">tell me</Link>.
        </p>
      </section>

      <section className="reading" aria-labelledby="corrections">
        <h2 id="corrections">Corrections, license and contact</h2>
        <p>
          I log every verified bug, copying error and wrong caveat in a permanent{" "}
          <Link href="/changes#corrections">list of corrections</Link>, and I never rewrite a{" "}
          <Link href="/data">snapshot</Link> of past figures.
        </p>
        <p>
          {ABOUT_LICENSE} Please cite as <em>{ABOUT_CITATION_TITLE}</em> {siteUrl()}
        </p>
        <p>
          Source code is on <a href={REPO_URL}>GitHub</a>. Email{" "}
          <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or see <Link href="/contact">Contact</Link> to
          report an error.
        </p>
      </section>
    </>
  );
}
