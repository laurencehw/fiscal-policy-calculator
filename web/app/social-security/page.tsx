import type { Metadata } from "next";
import { SocialSecurityMenu } from "@/components/SocialSecurity";
import { HowToRead } from "@/components/HowToRead";
import { socialSecurity } from "@/lib/data";
import { uncapitalized } from "@/lib/format";
import { READING_AIDS } from "@/lib/readingAids";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Social Security",
  description: "Pick reform options from SSA's actuaries and see how far they go toward keeping Social Security solvent for 75 years.",
  path: "/social-security",
});

const CRFB_REFORMER_URL = "https://www.crfb.org/socialsecurityreformer/";
const OCACT_INDEX_URL = "https://www.ssa.gov/oact/solvency/provisions/index.html";
const TRUSTEES_URL = "https://www.ssa.gov/oact/tr/2026/";

export default function SocialSecurity() {
  const data = socialSecurity();
  const t = data.trustees;
  return (
    <>
      <header className="wide">
        <span className="eyebrow">Social Security</span>
        <h1>Fix the trust fund</h1>
        <p className="sentence">
          Pick reform options and see how far they go toward keeping Social Security solvent for the next 75 years.
        </p>
        <p className="note">
          Each option&apos;s effect is the estimate that Social Security&apos;s Office of the Chief Actuary (OCACT)
          published on the 2026 Trustees Report baseline. The calculator only runs the trust fund ledger. Like
          CRFB&apos;s Reformer, it adds options up without interactions, so a plan&apos;s total is a rough guide and not a
          formal score.
        </p>
      </header>

      <HowToRead bullets={READING_AIDS["social-security"]} />

      {/* The parity checks are for the tests; the browser does not need them. */}
      <SocialSecurityMenu data={{ ...data, checks: [] }} />

      <p className="note">
        This page treats the retirement and disability funds as one (OASDI). The Trustees project that the combined
        funds run out in {t.oasdi_depletion_year}, with {t.oasdi_payable_pct}% of scheduled benefits payable. The
        retirement fund alone (OASI) runs out sooner, in {t.oasi_depletion}, with {t.oasi_payable_pct}% payable
        (a {100 - t.oasi_payable_pct}% cut). CRFB&apos;s headline uses the OASI date, so the two tools&apos; current-law
        dates differ by definition.
      </p>

      <section>
        <h2>How this compares with CRFB</h2>
        <p className="note">
          CRFB&apos;s <a href={CRFB_REFORMER_URL}>Social Security Reformer</a> does not publish its option figures as a
          table, so I compare this page with the numbers in CRFB&apos;s posts. I have tuned nothing to close the gaps.
          CRFB&apos;s figures for current law rest on the 2026 Trustees Report, like this page. Its figures for the
          options rest on the report of 2025, whose 75-year deficit was smaller, so the same option closes a larger
          share there.
        </p>
        <div className="tablewrap">
          <table className="sheet named">
            <thead>
              <tr>
                <th scope="col">CRFB item</th>
                <th scope="col" className="text wide">
                  Measure
                </th>
                <th scope="col">CRFB</th>
                <th scope="col">This page</th>
                <th scope="col">Source</th>
              </tr>
            </thead>
            <tbody>
              {data.crfb.map((r, i) => (
                <tr key={i} title={`${r.our_basis}. ${r.note}`}>
                  <td className="billtitle">{r.crfb_item}</td>
                  <td className="text wide">{r.measure}</td>
                  <td>{r.crfb}</td>
                  <td>{r.ours}</td>
                  <td>
                    <a href={r.source_url}>CRFB</a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details>
          <summary>Why the two may differ, row by row</summary>
          <ul className="marked">
            {data.crfb.map((r, i) => (
              <li key={i}>
                <b>{r.crfb_item}, {uncapitalized(r.measure)}:</b> {r.note} ({r.our_basis})
              </li>
            ))}
          </ul>
        </details>
      </section>

      <section>
        <h2>How the ledger works</h2>
        <ul className="marked">
          <li>
            Baseline: income and cost rates from the <a href={TRUSTEES_URL}>2026 Trustees Report</a> (Table IV.B1),
            taxable payroll and the trust fund interest factor from Table VI.G1, reserves at the end of 2025 from Table VI.G2.
          </li>
          <li>
            Options: each option&apos;s year-by-year change in cost and income rates, from{" "}
            <a href={OCACT_INDEX_URL}>OCACT&apos;s provision tables</a>.
          </li>
          <li>
            Ledger: each year, reserves grow by the Trustees&apos; interest factor and by income minus cost. The funds
            run out in the first year that ends with negative reserves.
          </li>
          <li>
            Checks: on current law the ledger gives 2034 with 83% payable (Trustees: 2034, 83%) and a 75-year balance
            of −4.44% (Trustees: −4.42%). Each option&apos;s change in the balance matches OCACT&apos;s own figure to
            0.01 points, and its depletion year matches in 32 of 33 cases (one is a year early).
          </li>
          <li>
            Not modeled: interactions between options, effects on the rest of the budget, who gains and loses, and
            Medicare&apos;s trust fund. For what payroll tax changes do to the ten-year deficit, see the payroll proposals on{" "}
            <a href="/explore">Explore</a>.
          </li>
        </ul>
      </section>
    </>
  );
}
