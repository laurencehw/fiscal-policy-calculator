import type { Metadata } from "next";
import Link from "next/link";
import { MethodsHashRedirect } from "@/components/audit/MethodsHashRedirect";
import { gapPct, tierCards } from "@/lib/audit";
import { evidence, preset, sealedBattery } from "@/lib/data";
import { money } from "@/lib/format";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Methods",
  description: "How the calculator scores a policy, the parameters it uses, and how far its numbers sit from published scores.",
  path: "/methods",
});

/** The behavioral offset as a share of the static effect, from the preset's own export. */
function offsetShare(id: string): number | null {
  const c = preset(id)?.conventional;
  if (!c || !c.static_revenue_effect) return null;
  return Math.abs(c.behavioral_offset / c.static_revenue_effect);
}

function pct(share: number | null): string {
  return share === null ? "a share" : `${Math.round(share * 100)}%`;
}

/** A preset's conventional and dynamic ten-year figures and the revenue lost to feedback. */
function feedbackOf(id: string): { conventional: number; dynamic: number; feedback: number } | null {
  const file = preset(id);
  const dyn = file?.dynamic.dynamic_adjusted_impact;
  const fb = file?.dynamic.revenue_feedback;
  if (!file || dyn === null || dyn === undefined || fb === null || fb === undefined) return null;
  return { conventional: file.conventional.ten_year_deficit_impact, dynamic: dyn, feedback: Math.abs(fb) };
}

export default function Methods() {
  const ev = evidence();
  const v = ev.data_vintages;
  const sealed = sealedBattery();
  const cards = tierCards(ev, sealed);
  const corp = feedbackOf("corporate-28pct");
  const topOffset = offsetShare("top-rate-39-6");
  const cutOffset = offsetShare("across-the-board-rate-cut-5pp");
  return (
    <>
      <MethodsHashRedirect />
      <header>
        <span className="eyebrow">Methods</span>
        <h1>How the calculator works</h1>
        <p className="sentence">
          I build a score in three steps, following the conventions CBO and JCT use for their own. Below I set out
          each step and the parameters it rests on, and then turn to how far the results sit from published scores.
        </p>
      </header>

      <section>
        <h2>Three steps to a score</h2>
        <div className="cycle three">
          <div className="stage">
            <span className="q">1. Static</span>
            <p>
              The first step is the direct change in revenue, holding behaviour fixed. For a rate change, this is the
              change in rate times the income above the threshold times the number of filers it reaches; only income
              above the threshold counts.
            </p>
          </div>
          <div className="stage">
            <span className="q">2. Behaviour</span>
            <p>
              People respond to a tax change by earning, reporting or timing income differently. For an income tax rate
              change the offset is the elasticity of taxable income (0.25) times a weight that depends on where the
              change bites: the old marginal rate over one minus that rate, times how thick the income tail is above
              the threshold (the Pareto parameter, read from IRS data). That is equation 3 of Saez, Slemrod and Giertz
              (2012). The offset is therefore larger for a change at the top, where rates are high and incomes are
              spread out, and smaller for one across all brackets. On{" "}
              <Link href="/explore/top-rate-39-6">Top Rate to 39.6%</Link> it takes back {pct(topOffset)} of the static
              gain; on the <Link href="/explore/across-the-board-rate-cut-5pp">5-point cut across the board</Link>,{" "}
              {pct(cutOffset)} of the static loss. It shrinks a rise and a cut alike. Other income tax changes use half
              the elasticity, and the capital gains, corporate, trade and other modules each carry their own response.
            </p>
          </div>
          <div className="stage">
            <span className="q">3. Economy (optional)</span>
            <p>
              The &ldquo;with economic feedback&rdquo; view runs the change through multipliers calibrated to the
              Federal Reserve&apos;s FRB/US model, books the revenue that follows from higher or lower output, and nets
              out the interest on the extra or saved debt. For most policies that is all it does: a short-run demand
              effect.
            </p>
            <p>
              A corporate rate change also moves the capital stock. A higher rate raises the cost of capital, using
              CBO&apos;s own effective marginal tax rates on corporate investment, and capital and output adjust toward
              a lower level at the Solow rate.
              {corp ? (
                <>
                  {" "}So the 28% corporate rate raises less once the economy responds:{" "}
                  {money(corp.conventional)} conventional, {money(corp.dynamic)} with feedback, after{" "}
                  {money(corp.feedback).replace("+", "")} of revenue lost to lower output. Tax Foundation finds the
                  same sign, losing about 29% of its conventional score to feedback against{" "}
                  {Math.round((corp.feedback / Math.abs(corp.conventional)) * 100)}% here.
                </>
              ) : null}{" "}
              Penn Wharton
              finds the opposite: in its model the extra revenue pays down debt, which draws private capital back in
              and raises output. This calculator nets out interest but has no channel from lower debt to more
              capital, so it cannot reproduce that sign. There is no labour-supply channel for any policy.
            </p>
          </div>
        </div>
      </section>

      <section>
        <h2>Key parameters</h2>
        <div className="tablescroll">
          <table className="sheet words">
            <thead>
              <tr>
                <th scope="col">Parameter</th>
                <th scope="col">Value</th>
                <th scope="col">Source</th>
              </tr>
            </thead>
            <tbody>
              <tr><td>Elasticity of taxable income</td><td>0.25</td><td>Saez, Slemrod and Giertz (2012)</td></tr>
              <tr><td>Weight on the elasticity, rate changes</td><td>old rate / (1 &minus; old rate) &times; Pareto parameter above the threshold</td><td>Saez, Slemrod and Giertz (2012), eq. 3; CBO publication 53724; IRS SOI Table 1.1</td></tr>
              <tr><td>Capital gains response to the tax rate</td><td>0.72 lasting, 1.20 in the first year, at a 22% reference rate, so revenue peaks at a combined top rate near 31%</td><td>Dowd, McClelland and Muthitacharoen (2015); CRS R48562</td></tr>
              <tr><td>Spending multiplier, year 1</td><td>1.4, fading 25% a year</td><td>FRB/US calibration</td></tr>
              <tr><td>Tax multiplier, year 1</td><td>0.7</td><td>FRB/US calibration</td></tr>
              <tr><td>Demand effect kept each year</td><td>65%</td><td>FRB/US calibration (monetary offset)</td></tr>
              <tr><td>Crowding out</td><td>15% of the cumulative deficit</td><td>Literature estimate</td></tr>
              <tr><td>Revenue from extra output</td><td>25 cents per dollar</td><td>CBO</td></tr>
              <tr><td>Labour and capital shares</td><td>0.65 and 0.35</td><td>BLS</td></tr>
              <tr><td>Tariff income and payroll offset</td><td>0.244 in 2025 falling to 0.241 in 2035</td><td>JCT, via CBO&apos;s tariff model</td></tr>
              <tr><td>Corporate capital, with feedback</td><td>Capital share 0.35, depreciation 5%, capital/output 3.0; C-corporation share of capital read back from CBO&apos;s marginal tax rates</td><td>CBO publication 53724; BEA</td></tr>
              <tr><td>Corporate base</td><td>CBO&apos;s corporate receipts path, scaled to the tax base</td><td>CBO publication 59710; IRS SOI</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2>How close are the numbers?</h2>
        <p>
          I check the model in separate tiers. The checks answer different questions, so I never pool them into a
          single accuracy figure.
        </p>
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
          Read each tier with its caveats. The calibrated rows agree with their targets by construction, and the
          pre-registered rows have since been studied for fixes, so they are closer to a development set than to a
          sealed test. <Link href="/audit">The full audit</Link> says what each tier does and does not show, and lists
          every benchmark row.
        </p>
      </section>

      <section>
        <h2>Data</h2>
        <ul>
          <li>
            <b>CBO baseline, {v.cbo_baseline_vintage}.</b> Ten-year revenue, spending, deficits and the economic path,
            read from CBO&apos;s own published tables (<a href="https://github.com/US-CBO/cbo-data">US-CBO/cbo-data</a>).
            Every score is a change against this current-law baseline.
          </li>
          <li>
            <b>IRS Statistics of Income, tax years {v.irs_soi_tax_years.join(", ")}.</b> Filer counts, income and tax by
            income class and filing status. The latest year, {v.irs_soi_latest_tax_year}, sets the income-tax bases.
          </li>
          <li>
            <b>Census CPS household survey.</b> Tax units for the who-pays tables and the credits, reweighted to IRS
            totals for {v.microdata_calibration_year} ({v.microdata_returns_coverage_pct}% of returns,{" "}
            {v.microdata_agi_coverage_pct}% of income).
          </li>
          <li>
            <b>FRED.</b> Macroeconomic series from the St. Louis Fed.
          </li>
        </ul>
      </section>

      <section>
        <h2>How much to trust each part</h2>
        <ul>
          <li>
            <b>Core, checked against published scores:</b> revenue scoring with behaviour, and the who-pays tables. The
            who-pays check is narrow: seven published CBO and JCT tables, of which only two run on the household
            microsimulation. The other five use a simpler bracket method, two of those read back the source&apos;s own
            shares (so they agree by construction), and three CBO tables rank tax filing units where CBO ranks
            households.
          </li>
          <li>
            <b>Not checked against published dynamic scores:</b> the view with economic feedback. It is a short-run
            demand calculation with interest costs, plus a capital-stock channel for corporate rate changes only,
            described above. For the 28% corporate rate its in-window feedback is close to Tax Foundation&apos;s;
            that is one comparison, not a benchmark.
          </li>
          <li>
            <b>Specialised, narrower:</b> the policy-area modules (corporate, trade, estate, payroll, credits and the
            rest). Most are tuned to reproduce published scores, so agreement there reflects reconstruction
            rather than independent confirmation.
          </li>
          <li>
            <b>Exploratory:</b> the bill tracker&apos;s reading of bill text. I would treat it as a first pass.
          </li>
        </ul>
        <p>
          The full methods, every figure the model is checked against and its source, and the code are in the{" "}
          <a href="https://github.com/laurencehw/fiscal-policy-calculator/blob/main/docs/METHODOLOGY.md">repository</a>.
          See also <Link href="/about">About</Link>.
        </p>
      </section>
    </>
  );
}
