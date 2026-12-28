import type { Metadata } from "next";
import Link from "next/link";
import { BaselineTariffNote } from "@/components/BaselineTariffNote";
import { MethodsHashRedirect } from "@/components/audit/MethodsHashRedirect";
import { ModuleReference } from "@/components/ModuleReference";
import { SectionNav } from "@/components/SectionNav";
import { gapPct, tierCards } from "@/lib/audit";
import { evidence, manifest, methodsModules, parameters, preset, sealedBattery } from "@/lib/data";
import { money } from "@/lib/format";
import { SUPPLY_SIDE_FOR } from "@/lib/identity";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Methods",
  description: "How the calculator scores a policy, the parameters it uses, and how close its scores come to published ones.",
  path: "/methods",
});

/** The behavioral offset as a share of the static effect, from the preset's own export. */
function offsetShare(id: string): number | null {
  const c = preset(id)?.conventional;
  if (!c || !c.static_revenue_effect) return null;
  return Math.abs(c.behavioral_offset / c.static_revenue_effect);
}

/** "+7.8" or "−23.4": a gap in points, with a typographic minus. */
function signed(points: number): string {
  return `${points < 0 ? "\u2212" : "+"}${Math.abs(points).toFixed(1)}`;
}

function pct(share: number | null): string {
  return share === null ? "a share" : `${Math.round(share * 100)}%`;
}

/** A preset's conventional and dynamic ten-year figures, the revenue lost to feedback and the interest saved on debt. */
function feedbackOf(id: string): { conventional: number; dynamic: number; feedback: number; interest: number } | null {
  const file = preset(id);
  const dyn = file?.dynamic.dynamic_adjusted_impact;
  const fb = file?.dynamic.revenue_feedback;
  const interest = file?.dynamic.debt_service;
  if (!file || typeof dyn !== "number" || typeof fb !== "number" || typeof interest !== "number") return null;
  return {
    conventional: file.conventional.ten_year_deficit_impact,
    dynamic: dyn,
    feedback: Math.abs(fb),
    interest: Math.abs(interest),
  };
}

const METHODS_PARAMETER_ORDER = [
  "eti",
  "eti_below_top",
  "eti_weight",
  "cg_elasticity_persistent",
  "cg_elasticity_transitory",
  "cg_reference_rate",
  "spending_multiplier_y1",
  "multiplier_decay",
  "tax_multiplier_y1",
  "demand_retention",
  "crowding_out",
  "revenue_per_dollar_output",
  "labor_share",
  "capital_share",
  "tariff_offset_2025",
  "tariff_offset_2035",
  "corp_depreciation",
  "corp_capital_output_ratio",
  "c_corp_capital_share",
  "corporate_base_per_receipt_dollar",
];

export default function Methods() {
  const ev = evidence();
  const v = ev.data_vintages;
  const sealed = sealedBattery();
  const moduleRef = methodsModules();
  const refCommit = manifest().source_commit;
  // Three kinds of check plus the tuned rows; the stress test stays on /audit.
  const cards = tierCards(ev, sealed).filter((card) => card.id !== "leave-one-out");
  const splits = ev.distribution_tests ?? [];
  // The highest-income group of the SALT table, where the calculation misses by the most.
  const saltTop = splits.find((test) => test.policy_id === "jct_salt_cap_2019")?.groups.at(-1);
  const corp = feedbackOf("corporate-28pct");
  const topOffset = offsetShare("top-rate-39-6");
  const cutOffset = offsetShare("across-the-board-rate-cut-5pp");
  const orderIndex = new Map(METHODS_PARAMETER_ORDER.map((id, index) => [id, index]));
  const keyParameters = parameters()
    .filter((entry) => entry.in_methods_table)
    .sort((a, b) => (orderIndex.get(a.id) ?? 999) - (orderIndex.get(b.id) ?? 999));
  return (
    <>
      <MethodsHashRedirect />
      <header>
        <span className="eyebrow">Methods</span>
        <h1>How the calculator works</h1>
        <p className="sentence">
          I build a score in three steps, following the conventions CBO and JCT use for their own. This page covers
          each step, the parameters behind it, and how close the scores come to published estimates.
        </p>
        <p className="note">
          <Link href="/about#other-scorers">About</Link> says how this calculator relates to CBO, JCT and other scorers,
          and the <Link href="/glossary">glossary</Link> defines the scoring terms used here.
        </p>
      </header>

      <SectionNav
        side
        links={[
          { label: "Three steps to a score", href: "#steps" },
          { label: "Key parameters", href: "#key-parameters" },
          { label: "Module reference", href: "#module-reference" },
          ...moduleRef.modules.map((mod) => ({ label: mod.title, href: `#ref-${mod.id}`, sub: true })),
          { label: "How close are the numbers?", href: "#how-close" },
          ...(splits.length > 0 ? [{ label: "Who-pays tables", href: "#who-pays-checks" }] : []),
          { label: "Data", href: "#data" },
          { label: "How much to trust each part", href: "#trust" },
        ]}
      />

      <section id="steps">
        <h2>Three steps to a score</h2>
        <div className="tiercards steps">
          <article className="tiercard">
            <h3>1. Static</h3>
            <div className="tierbody">
              <p>
                The first step is the direct change in revenue, with behavior held fixed. For a change in the income tax
                rates, it is the change in the rate times all the income above the threshold. CBO projects how much
                income each tax bracket holds, and IRS returns say how it is spread inside a bracket. I read a threshold
                in {v.irs_soi_latest_tax_year} dollars and let it rise with incomes, so the change reaches about the same
                share of people every year.
              </p>
              <p>
                A return pays the higher of two taxes, the regular one and the alternative minimum tax. After a large cut
                in the rates more people pay the second one, and they keep only part of the cut. I take that part off
                here.
              </p>
            </div>
          </article>
          <article className="tiercard">
            <h3>2. Behavior</h3>
            <div className="tierbody">
              <p>
                People respond to a tax change by earning, reporting or timing income differently. For a change in an
                income tax rate, this response takes back a share of the static amount, whether the rate rises or falls.
                The share is the elasticity of taxable income times a weight. The elasticity is 0.25 for people whose
                income reaches the top bracket and 0.03 for everybody else. The weight is the old marginal rate over one
                minus that rate, times how much income people have for each dollar above the threshold, which I read from
                IRS data. This is equation 3 of Saez, Slemrod and Giertz (2012).
              </p>
              <p>
                The response is therefore larger for a change at the top, and smaller for one across all brackets. It takes back {pct(topOffset)} of the static gain on{" "}
                <Link href="/explore/top-rate-39-6">Top Rate to 39.6%</Link> and {pct(cutOffset)} of the static loss on
                the <Link href="/explore/across-the-board-rate-cut-5pp">5-point cut across the board</Link>. Other
                income tax changes use half the elasticity, and the capital gains, corporate, trade and other modules
                each have their own response.
              </p>
            </div>
          </article>
          <article className="tiercard">
            <h3>3. Economy (optional)</h3>
            <div className="tierbody">
              <p>
                The view &ldquo;with economic feedback&rdquo; runs the change through multipliers calibrated to the
                Federal Reserve&apos;s FRB/US model. It then counts the revenue from higher or lower output and the
                interest on the extra or saved debt. For most policies, it models only a short-run demand effect. Added
                borrowing makes a gain in output smaller, and less borrowing makes a loss smaller. The size of that
                effect is my assumption.
              </p>
              <p>
                A corporate rate change also moves the capital stock. A higher rate raises the cost of capital, measured
                with CBO&apos;s effective marginal tax rates on corporate investment. Capital and output then move toward
                a lower level at the speed of convergence in the Solow growth model.
              </p>
              {corp ? (
                <p>
                  The 28% corporate rate therefore raises less once the economy responds. Lower output costs{" "}
                  {money(corp.feedback).replace("+", "")} of revenue and a smaller debt saves{" "}
                  {money(corp.interest).replace("+", "")} of interest, so its score moves from{" "}
                  {money(corp.conventional)} conventional to {money(corp.dynamic)} with feedback. Tax Foundation finds the
                  same sign, losing about 29% of its conventional score to feedback against{" "}
                  {Math.round((corp.feedback / Math.abs(corp.conventional)) * 100)}% here.
                </p>
              ) : null}
              <p>
                Penn Wharton finds the opposite. In its model, the extra revenue pays down debt, which draws private
                capital back in and raises output. I don&apos;t model what lower debt does to private capital, so here
                less borrowing only makes the loss of output a little smaller. There is no labor-supply channel for any
                policy.
              </p>
            </div>
          </article>
        </div>
        <p>
          People owe income tax for a calendar year, and part of it is settled in the spring after that. So before the
          third step I count the money in the fiscal years it arrives in. A proposal that starts with the ten years then
          counts a little less than ten years of its tax.{" "}
          <Link href="#ref-receipts_timing">When the money arrives</Link> has the shares and where they come from.
        </p>
      </section>

      <section id="key-parameters">
        <h2>Key parameters</h2>
        <div className="tablescroll">
          <table className="sheet words stack">
            <thead>
              <tr>
                <th scope="col">Parameter</th>
                <th scope="col">Value</th>
                <th scope="col">Source</th>
              </tr>
            </thead>
            <tbody>
              {keyParameters.map((entry) => (
                <tr key={entry.id}>
                  <td>
                    <Link href={`/parameters#${entry.id}`}>{entry.name}</Link>
                  </td>
                  <td data-label="Value">{entry.display}</td>
                  <td data-label="Source">{entry.source || entry.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          <Link href="/parameters">Every parameter and where the code reads it</Link>.
        </p>
      </section>

      <ModuleReference modules={moduleRef.modules} sourceCommit={refCommit} />

      <section id="how-close">
        <h2>How close are the numbers?</h2>
        <p>
          I compare the model with published scores in separate groups. Each group answers a different question, so I
          never pool them into a single accuracy figure.
        </p>
        <div className="tablescroll">
          <table className="sheet">
            <thead>
              <tr>
                <th scope="col">Group</th>
                <th scope="col">Cases</th>
                <th scope="col">Average gap</th>
              </tr>
            </thead>
            <tbody>
              {cards.map((card) => (
                <tr key={card.id} id={card.id === "sealed" ? "sealed" : undefined}>
                  <td>
                    <Link href={`/audit#tier-${card.id}`}>{card.name}</Link>
                  </td>
                  <td>{card.n}</td>
                  <td>{card.mean_abs_error === null ? "Not yet scored" : gapPct(card.mean_abs_error)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          I set the rows tuned to match from existing figures, so they are not a test. I studied misses in the option
          checks to fix the model, so they are a practice set rather than a blind test.{" "}
          <Link href="/audit">The full audit</Link> says what each group does and does not show, and lists every
          comparison.
        </p>
      </section>

      {splits.length > 0 ? (
        <section id="who-pays-checks">
          <h2>How close are the who-pays tables?</h2>
          <p>
            I compare my split of a tax change by income with {splits.length} published tables. For each row I run the
            two laws that the published table compares through my household file. A gap is in points of the whole change,
            and a minus sign means that my split gives the group too little of it.
          </p>
          <div className="tablescroll">
            <table className="sheet words named">
              <thead>
                <tr>
                  <th scope="col">Tax change</th>
                  <th scope="col" className="wide">
                    Published by
                  </th>
                  <th scope="col">Average gap</th>
                  <th scope="col">Largest gap</th>
                  <th scope="col">In which group</th>
                </tr>
              </thead>
              <tbody>
                {splits.map((test) => (
                  <tr key={test.policy_id}>
                    <td>{test.policy_name}</td>
                    <td className="wide">
                      <a href={test.source_url}>{test.source}</a>
                    </td>
                    <td>{test.average_gap_pp.toFixed(1)}</td>
                    <td>{signed(test.largest_gap_pp)}</td>
                    <td>{test.largest_gap_group}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {saltTop ? (
            <p>
              The SALT cap is the weak spot. The Joint Committee on Taxation gives returns with the highest incomes (
              {saltTop.group}) {Math.round(saltTop.published_pct)}% of the tax cut from ending the cap, and my
              calculation gives them {Math.round(saltTop.calculated_pct)}%. Part of that may be the years. The table is
              for 2019 and my household file for 2023. In between, most states began to let owners of a business pay
              their state tax{" "}
              <a href="https://taxfoundation.org/blog/199a-deduction-pass-through-business-big-beautiful-bill/">
                through the business
              </a>
              , where the cap does not apply.
            </p>
          ) : null}
          <p>
            Two kinds of proposal show a published split and not mine, so there is nothing in them to compare.
            Extending the whole 2017 tax law uses the Treasury&apos;s, and a corporate rate change uses the Joint
            Committee&apos;s. The tables for payroll taxes, the tax on investment income and single deductions share
            out the total by IRS income class, and I have not compared those with published tables.
          </p>
        </section>
      ) : null}

      <section id="data">
        <h2>Data</h2>
        <ul>
          <li>
            <b>CBO baseline, {v.cbo_baseline_vintage}.</b> Ten-year revenue, spending, deficits and the economic path,
            read from CBO&apos;s own published tables (<a href="https://github.com/US-CBO/cbo-data">US-CBO/cbo-data</a>).
            Scores are changes against this current-law baseline, with two exceptions. I score the archived proposals
            against pre-2025 law, or against the tariffs of 2024 where they are tariffs. The other tariff proposals
            start from the tariffs in force in December 2026.
            <br />
            <BaselineTariffNote vintage={v.cbo_baseline_vintage} />
          </li>
          <li>
            <b>IRS Statistics of Income, tax years {v.irs_soi_tax_years.join(", ")}.</b> Filer counts, income and tax by
            income class and filing status. The latest year, {v.irs_soi_latest_tax_year}, says how income is spread
            inside a tax bracket and sets the base of a surtax.
          </li>
          <li>
            <b>Census CPS household survey.</b> Families for the who-pays tables and the credits. I sort the people in
            the survey into tax returns by CBO&apos;s{" "}
            <a href="https://github.com/US-CBO/CPS-tax-filing-units">published rules</a> and match the returns
            that are filed to IRS totals for {v.microdata_calibration_year} ({v.microdata_returns_coverage_pct}% of
            returns, {v.microdata_agi_coverage_pct}% of income). Families that file no return stay in.
          </li>
          <li>
            <b>FRED.</b> Series from the St. Louis Fed on who holds the federal debt, used beside Treasury&apos;s own
            data <Link href="/budget#holders">on Budget</Link>. No score uses them.
          </li>
        </ul>
      </section>

      <section id="trust">
        <h2>How much to trust each part</h2>
        <ul>
          <li>
            <b>Core, checked against published scores:</b> revenue scoring with behavior.
          </li>
          <li>
            <b>Core, checked against a few published tables:</b> how the who-pays tables split a tax change by income.
            The dollars in each table are the score&apos;s own for one year.{" "}
            <Link href="#who-pays-checks">The comparison</Link> shows where the split is weak.
          </li>
          <li>
            <b>Not checked against published dynamic scores:</b> the view with economic feedback. It is a short-run
            demand calculation with interest costs, plus the capital-stock channel for {SUPPLY_SIDE_FOR}. For
            the 28% corporate rate, its feedback within the ten years is close to Tax Foundation&apos;s, but that is a
            single comparison and not a benchmark.
          </li>
          <li>
            <b>Specialized, narrower:</b> the policy-area modules (corporate, trade, estate, payroll, credits and the
            rest). Each has only a few published scores to be checked against. Where I set a number from an existing
            score, the page says so, and agreement there is not a test.
          </li>
        </ul>
        <p>
          The{" "}
          <a href="https://github.com/laurencehw/fiscal-policy-calculator/blob/main/docs/METHODOLOGY.md">repository</a>{" "}
          holds the full methods, the code, and every benchmark figure with its source. See also{" "}
          <Link href="/about">About</Link>.
        </p>
      </section>
    </>
  );
}
