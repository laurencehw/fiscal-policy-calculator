import type { Metadata } from "next";
import Link from "next/link";
import { BaselineTariffNote } from "@/components/BaselineTariffNote";
import { MethodsHashRedirect } from "@/components/audit/MethodsHashRedirect";
import { ModuleReference } from "@/components/ModuleReference";
import { SectionNav } from "@/components/SectionNav";
import { gapPct, tierCards } from "@/lib/audit";
import {
  evidence,
  feedbackChecks,
  householdChecks,
  manifest,
  methodsModules,
  parameters,
  preset,
  sealedBattery,
} from "@/lib/data";
import { familySentences, paid } from "@/lib/familyChecks";
import { money } from "@/lib/format";
import {
  checkFigure,
  checkSize,
  checksSentence,
  feedbackLines,
  lostToFeedback,
  OTHERS_ON_THE_28_PERCENT_RATE as others,
} from "@/lib/economy";
import { pageMeta } from "@/lib/meta";
import { groupsTogether } from "@/lib/whoPays";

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

/** A preset's two ten-year figures and the lines between them, as effects on the deficit. */
function feedbackOf(id: string) {
  const file = preset(id);
  const dyn = file?.dynamic;
  if (!dyn || dyn.dynamic_adjusted_impact === null || dyn.revenue_feedback === null || dyn.debt_service === null) return null;
  const { revenue_feedback, interest_on_existing_debt, debt_service } = dyn;
  const lines = feedbackLines({ revenue_feedback, interest_on_existing_debt, debt_service });
  const value = (key: string) => lines.find((line) => line.key === key)?.value ?? 0;
  return {
    conventional: file.conventional.ten_year_deficit_impact,
    dynamic: dyn.dynamic_adjusted_impact,
    feedback: value("feedback"),
    existing: value("existing"),
    added: value("added"),
  };
}

/** An amount without its sign, where the sentence gives the direction. */
function amount(billions: number): string {
  return money(Math.abs(billions)).replace("+", "");
}

const METHODS_PARAMETER_ORDER = [
  "eti",
  "eti_below_top",
  "eti_weight",
  "cg_elasticity_persistent",
  "cg_elasticity_transitory",
  "cg_reference_rate",
  "output_in_two_years",
  "spent_lowest_third",
  "spent_middle_third",
  "spent_top_third",
  "work_tenth_1",
  "work_tenth_10",
  "output_from_hours",
  "normal_rate_from_debt",
  "investment_from_long_rate",
  "output_from_capital",
  "revenue_per_dollar_output",
  "refinanced_since",
  "interest_on_added_debt",
  "tariff_offset_2025",
  "tariff_offset_2035",
  "labor_share",
  "capital_share",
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
  // The groups just above the maximum, where the calculation has too little of a higher one.
  const maximum = groupsTogether(
    splits.find((test) => test.policy_id === "pwbm_social_security_maximum_2021"),
    ["80th to 90th percentile", "90th to 95th percentile"],
  );
  const corp = feedbackOf("corporate-28pct");
  const checks = feedbackChecks();
  const families = householdChecks();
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
          ...(families ? [{ label: "Credits beside the IRS", href: "#family-checks" }] : []),
          ...(checks ? [{ label: "Economic feedback beside CBO", href: "#economy-checks" }] : []),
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
                The view &ldquo;with economic feedback&rdquo; asks what a proposal does to the economy, and what that
                does to the budget. People spend part of the money they gain or lose. They work more or less when they
                keep more or less of another dollar of pay. Interest rates move with the federal debt and with the
                number of people at work, and higher rates lower investment.
              </p>
              <p>
                The change in output then brings in money or costs it. The debt that is there anyway costs more or less
                interest at the new rates. The debt that a proposal adds costs interest as well, and the debt that it
                avoids saves some. The size of each of these responses is one that CBO has published. A change in the
                corporate rate or in the write-off of equipment also changes what capital costs companies. I work out
                what that does myself and count it on top.
              </p>
              {corp ? (
                <p>
                  With the 28% corporate rate, for example, lower output costs {amount(corp.feedback)}, lower interest
                  rates save {amount(corp.existing)}, and a smaller debt saves another {amount(corp.added)} of interest.
                  The score moves from {money(corp.conventional)} to {money(corp.dynamic)}. Lower output takes{" "}
                  {pct(lostToFeedback(corp.conventional, corp.conventional + corp.feedback))} off the score here and{" "}
                  {pct(lostToFeedback(others.taxFoundation.conventional, others.taxFoundation.withFeedback))} in{" "}
                  <a href={others.taxFoundation.url}>Tax Foundation&apos;s estimate</a>.{" "}
                  <a href={others.pennWharton.url}>Penn Wharton&apos;s estimate of 2021</a> has the opposite sign:
                  federal debt is lower after ten years, and output is higher. Less debt raises investment here too, but
                  by much less than the higher tax rate lowers it.
                </p>
              ) : null}
              <p>
                On many pages I can&apos;t work out how much more or less people would work, so I count no change there.
                Tariff pages use CBO&apos;s own estimate of what the tariffs of 2025 do to the economy. Under
                &ldquo;Economic effects&rdquo;, every page says what it assumes.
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
            two laws that the published table compares through my household file. Its families and incomes are for 2023,
            and for a later table I give it CBO&apos;s people, returns and incomes of that year. A gap is in points of
            the whole change, and a minus sign means that my
            split gives the group too little of it. For the rows on payroll taxes the file is weighted as it is on the
            pages about those taxes.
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
          {maximum ? (
            <p>
              A higher Social Security maximum is the other weak spot. The Penn Wharton Budget Model puts{" "}
              {Math.round(maximum.published)}% of the tax on two of its groups, the families between the 80th and the
              95th percentile of income. My calculation puts {Math.round(maximum.calculated)}% there and more on the
              families above them, where the largest gap of a single group is. Penn
              Wharton does not say how it ranks families, so I cannot tell why.
            </p>
          ) : null}
          <p>
            Two kinds of proposal show a published split and not mine, so there is nothing in them to compare.
            Extending the whole 2017 tax law uses the Treasury&apos;s, and a corporate rate change uses the Joint
            Committee&apos;s. For a limit on the deduction for gifts I found a table of the whole deduction, the one
            above, and none of the limit. The table for taxing the investment income of active owners goes by the
            business profits that the IRS counts, and I have not compared it with a published one. For the deductions
            for tips and overtime I know one figure of the Tax Policy Center each, the share of the fifth of families
            with the highest incomes. It is close to mine for tips, and a third larger than mine for overtime.
          </p>
        </section>
      ) : null}

      {families ? (
        <section id="family-checks">
          <h2>How close are the credits for families?</h2>
          <p>
            I work out credits for families with my household file, which holds the families of a Census Bureau survey.
            The IRS has published what two such credits paid in 2021 and 2023. I worked them out under the law of those
            years, and the table sets the result beside the IRS&apos;s amounts.
          </p>
          <div className="tablescroll">
            <table className="sheet named">
              <thead>
                <tr>
                  <th scope="col">Families</th>
                  <th scope="col">IRS</th>
                  <th scope="col">This calculator</th>
                </tr>
              </thead>
              {families.checks.map((check) => (
                <tbody key={check.id}>
                  <tr className="sankey-table-section">
                    <th scope="rowgroup" colSpan={3}>
                      <a href={check.url}>{check.credit}</a>, {check.groups}
                    </th>
                  </tr>
                  {check.rows.map((row) => (
                    <tr key={row.group}>
                      <td>{row.group}</td>
                      <td>{paid(row.irs)}</td>
                      <td>{paid(row.here)}</td>
                    </tr>
                  ))}
                  <tr>
                    <td>In all</td>
                    <td>{paid(check.irs)}</td>
                    <td>{paid(check.here)}</td>
                  </tr>
                </tbody>
              ))}
            </table>
          </div>
          <p>{familySentences(families).join(" ")}</p>
          <p>
            I count every family that qualifies, whether or not it would claim. In each group of incomes the file is
            matched to the number of returns with a child credit, and to the number of workers without children who got
            the earned income credit, both for 2023. The dollars play no part in that. I had read the IRS&apos;s amounts
            before I settled on the method, so this is not a blind test, and the gaps enter none of my averages.
          </p>
          <p>
            The proposals that rest on these steps most are the{" "}
            <Link href="/explore/american-family-act-child-credit">American Family Act&apos;s child credit</Link>, the{" "}
            <Link href="/explore/ctc-expansion-2021">2021 child credit made permanent</Link> and the{" "}
            <Link href="/explore/eitc-childless-expansion">larger credit for workers without children</Link>.
          </p>
        </section>
      ) : null}

      {checks ? (
        <section id="economy-checks">
          <h2>How close is the view with economic feedback?</h2>
          <p>
            CBO has published what three laws do to the economy, and what that does to the budget. I put CBO&apos;s own
            score of each law through my steps, and for the two tax laws CBO&apos;s change in hours worked as well. So
            the table is about the steps that come after those, and it says nothing about my scores.
          </p>
          <p>
            In the first line of each law, a plus is money that comes back to the budget. In the two lines after it, a
            plus adds to the deficit.
          </p>
          <div className="tablescroll">
            <table className="sheet named">
              <thead>
                <tr>
                  <th scope="col">What changes</th>
                  <th scope="col">CBO</th>
                  <th scope="col">This calculator</th>
                </tr>
              </thead>
              {checks.laws.map((check) => (
                <tbody key={check.id}>
                  <tr className="sankey-table-section">
                    <th scope="rowgroup" colSpan={3}>
                      <a href={check.url}>{check.law}</a>, {check.years}
                    </th>
                  </tr>
                  {check.lines.map((line) => (
                    <tr key={line.what}>
                      <td>{line.what}</td>
                      <td>{checkFigure(line.cbo, line.unit)}</td>
                      <td>{checkFigure(line.here, line.unit)}</td>
                    </tr>
                  ))}
                </tbody>
              ))}
            </table>
          </div>
          <p>
            {checksSentence(checks)} For the two older laws it makes interest about twice as large as CBO did. I found no
            error behind these gaps, and I changed no step because of them. I had read all three estimates before I fixed
            the method, so this is not a blind test, and the gaps enter none of my averages.
          </p>
          <p>
            The step on work has a check of its own. I put CBO&apos;s change in tax rates under the 2025 law through it
            and get {checkFigure(checks.work.lines[0].here, "%").replace("+", "")} more hours on average from{" "}
            {checks.work.years}. <a href={checks.work.url}>CBO</a> has{" "}
            {checkFigure(checks.work.lines[0].cbo, "%").replace("+", "")}.
          </p>
          <p>
            That change in tax rates is something I can work out too, on the tax returns behind my scores. In{" "}
            {checks.rates.years} the law takes {checkSize(checks.rates.lines[0].here)} points off the income tax on one
            more dollar of pay, where CBO has {checkSize(checks.rates.lines[0].cbo)}, and{" "}
            {checkSize(checks.rates.lines[1].here)} points off the tax over all income, where CBO has{" "}
            {checkSize(checks.rates.lines[1].cbo)}. With my figures people would work{" "}
            {checkSize(checks.rates.lines[2].here, 2)}% more hours. I leave out that state income tax on added pay can be
            deducted, which may explain part of the first gap.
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
            inside a tax bracket. It also says how much of each kind of income people had above the threshold of a
            surtax, and I let each kind grow as CBO projects it.
          </li>
          <li>
            <b>Census CPS household survey.</b> Families for the who-pays tables and the credits. I sort the people in
            the survey into tax returns by CBO&apos;s{" "}
            <a href="https://github.com/US-CBO/CPS-tax-filing-units">published rules</a> and match the returns
            that are filed to IRS totals for {v.microdata_calibration_year} ({v.microdata_returns_coverage_pct}% of
            returns, {v.microdata_agi_coverage_pct}% of income). In each class of income I also match the IRS&apos;s
            amount of every kind of income, such as wages, pensions and gains, and its number of returns with a child
            credit, of workers without children who get the earned income credit, and of returns filed without a Social
            Security number. Families that file no return stay in. For later years I give the file CBO&apos;s numbers
            of children, adults and returns, its amount of each kind of income, and its shares of the highest incomes.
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
            <b>A scenario, and not one to quote as a score:</b> the view with economic feedback. Its responses are
            CBO&apos;s, but{" "}
            <Link href="#economy-checks">beside CBO&apos;s own estimates</Link> for three laws the amounts are far off,
            and on many pages it leaves work unchanged because I can&apos;t work it out.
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
