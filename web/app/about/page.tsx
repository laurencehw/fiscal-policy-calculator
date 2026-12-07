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
  aboutTierRows,
} from "@/lib/about";
import { evidence, sealedBattery } from "@/lib/data";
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
  const rows = aboutTierRows(evidence(), sealedBattery());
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
          <a href={TEXTBOOK_URL}>Public Economics textbook</a>, and <Link href="/build">Build</Link> lets you start
          from your values rather than from a list of policies.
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
          <a href={AUTHOR_URL}>Laurence Wilse-Samson</a>, {ABOUT_AUTHOR_BIO}
        </p>
      </section>

      <section className="reading" aria-labelledby="weight">
        <h2 id="weight">How much weight a number can carry</h2>
        <p>{ABOUT_WEIGHT_INTRO}</p>
        <div className="tablescroll">
          <table className="sheet">
            <thead>
              <tr>
                <th scope="col">Tier</th>
                <th scope="col">Cases</th>
                <th scope="col">Average gap</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>
                    <Link href={row.href}>{row.label}</Link>
                  </td>
                  <td>{row.count}</td>
                  <td>{row.averageGap}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          <Link href="/methods">Methods</Link> explains how scoring works, and the{" "}
          <Link href="/audit">benchmark audit</Link> gives the figures for each kind, the caveats on each tier, and
          every benchmark.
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
                <p>{scorer.goThere}</p>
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
          Verified bugs, transcription errors and wrong caveats stay on the permanent{" "}
          <Link href="/changes#corrections">corrections and errata record</Link> rather than rewriting frozen
          snapshots.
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
