import type { Metadata } from "next";
import Link from "next/link";
import { evidence, preset, scorecardEntries, sealedBattery, tierOf, type Tier } from "@/lib/data";
import { money } from "@/lib/format";
import OutOfSampleScatter from "@/components/OutOfSampleScatter";
import type { EvidenceSummary, ScorecardEntry, SealedBattery } from "@/lib/types";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Methods",
  description: "How the calculator scores a policy, the parameters it uses, and how far its numbers sit from published scores.",
  path: "/methods",
});

function share(s: EvidenceSummary, key: "within_15pct" | "within_25pct"): string {
  return `${s[key]} of ${s.n}`;
}

const TIER_NAME: Record<Tier, string> = {
  out_of_sample: "Out-of-sample predictions",
  fitted: "Fitted to a target score",
  reconstruction: "Reconstructions, not fitted",
  retired: "Withdrawn targets",
};

const TIER_NOTE: Record<Tier, string> = {
  out_of_sample:
    "These are built bottom-up from IRS filer counts, the CBO baseline and each module's revenue arithmetic. No constant is fitted to these targets, and I registered each one before it was first scored. One exception to read with them: the four corporate rows use a credit factor calibrated to Tax Foundation and Penn Wharton estimates of other corporate rate changes (see above).",
  fitted:
    "I chose a constant in the module so that the model reproduces this score. Small errors here follow by construction and say little about accuracy. Two of these targets are not published scores at all (marked below), so they test only that the module reproduces its own calibration.",
  reconstruction:
    "These are scored against a published figure that no constant is fitted to, so a miss here tells us something about the model.",
  retired:
    "On closer reading, the target turned out not to be a published score of this policy. I keep the row on the record, with the error it carried when I withdrew it.",
};

function Benchmarks({ tier, rows }: { tier: Tier; rows: ScorecardEntry[] }) {
  const sorted = [...rows].sort((a, b) => a.abs_percent_difference - b.abs_percent_difference);
  return (
    <details open={tier === "out_of_sample" || undefined}>
      <summary>
        {TIER_NAME[tier]} ({rows.length})
      </summary>
      <p className="note">{TIER_NOTE[tier]}</p>
      <div className="tablescroll">
        <table className="sheet bench">
          <thead>
            <tr>
              <th scope="col">Policy</th>
              <th scope="col">Window</th>
              <th scope="col">{tier === "fitted" ? "Target" : "Published"}</th>
              <th scope="col">Calculator</th>
              <th scope="col">Gap</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((e) => (
              <tr key={e.policy_id} id={`bench-${e.policy_id}`}>
                <td>
                  {e.policy_name}
                  <span className="cite">
                    {e.provenance === "model_estimate"
                      ? "Not a published score: this repository's own estimate"
                      : e.benchmark_url
                        ? <a href={e.benchmark_url}>{e.official_source}</a>
                        : e.official_source}
                    {e.benchmark_date && e.provenance !== "model_estimate" ? `, ${e.benchmark_date}` : ""}
                  </span>
                </td>
                <td>{e.budget_window ?? "Not stated"}</td>
                <td>
                  {e.published_range_low_billions !== null && e.published_range_high_billions !== null
                    ? `${money(e.published_range_low_billions)} to ${money(e.published_range_high_billions)}`
                    : money(e.official_10yr_billions)}
                </td>
                <td>{money(e.model_10yr_billions)}</td>
                <td>{e.abs_percent_difference.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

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

function Sealed({ battery }: { battery: SealedBattery }) {
  const s = battery.summary;
  return (
    <>
      <h3 id="sealed">Sealed checks, including a tax cut</h3>
      <p>
        The rows above have been studied while the model was being fixed, so they are closer to a development set
        than to a sealed test, and none of them is a tax cut. On {s.lock_date} I locked a second, smaller set:
        published scores the model had never been run against, entered before they were scored and never used to
        fix anything. A row that is read for a fix leaves the set. They are Tax Foundation&apos;s{" "}
        <em>Options 3.0</em> rate options, scored on fiscal 2027-2036 against Tax Foundation&apos;s calendar
        2027-2036, and they are never pooled with the rows above.
        {s.mean_abs_error !== null ? ` The average gap over the ${s.scored} rows is ${s.mean_abs_error}%.` : ""}
      </p>
      <div className="tablescroll">
        <table className="sheet bench">
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col">Direction</th>
              <th scope="col">Published</th>
              <th scope="col">Calculator</th>
              <th scope="col">Gap</th>
            </tr>
          </thead>
          <tbody>
            {battery.rows.map((r) => (
              <tr key={r.case_id}>
                <td>
                  {r.name.replace(/^Tax Foundation /, "")}
                  <span className="cite">
                    {r.source_url ? <a href={r.source_url}>{r.source}</a> : r.source}, {r.window}
                  </span>
                </td>
                <td>{r.direction === "cut" ? "Tax cut" : "Tax rise"}</td>
                <td>{money(r.published_10yr_billions)}</td>
                <td>{r.model_10yr_billions === undefined ? "Not yet scored" : money(r.model_10yr_billions)}</td>
                <td>{r.abs_percent_error === undefined ? "" : `${r.abs_percent_error.toFixed(1)}%`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>Two lessons from these rows, neither of them fixed, because a sealed row is never debugged against:</p>
      <ul>
        <li>
          <b>The top-rate cut is understated by more than half.</b> Even with no behavioral response, the
          calculator&apos;s base of ordinary income above the top bracket yields about half what Tax Foundation finds
          for each point of rate. The gap is the base, not the behavioral offset: Tax Foundation&apos;s
          microsimulation folds the 37% bracket into the 35% one and captures interactions with the pass-through
          deduction and the AMT that this calculator does not. The rise to 50% on the same bracket lands within 7%.
          Read the calculator&apos;s rate cuts with more caution than its rate rises.
        </li>
        <li>
          <b>A large capital gains rise is close to zero here.</b> The calculator&apos;s realization response (Dowd,
          McClelland and Muthitacharoen&apos;s 0.72) puts the revenue-maximizing combined rate near 31%, so taking the
          top rate from 23.8% to 33.8% raises almost nothing once people defer sales. Tax Foundation, closer to
          Agersnap and Zidar&apos;s lower estimates, finds {money(-362.5)}. That is a disagreement about one parameter
          in the literature, not a coding error. On{" "}
          <Link href="/tailor?type=capital_gains&rate=10&who=top500k&cge=0.3&run=1">Tailor</Link> you can choose the
          elasticity yourself and see how far the answer moves.
        </li>
      </ul>
      {battery.retired.length ? (
        <p className="note">
          {battery.retired.length === 1 ? "One row has" : `${battery.retired.length} rows have`} left the set because
          a later fix read it:{" "}
          {battery.retired
            .map(
              (r) =>
                `${r.name.replace(/^Tax Foundation /, "")} (published ${money(r.published_10yr_billions)}${r.model_10yr_billions !== undefined ? `, calculator ${money(r.model_10yr_billions)}` : ""})`,
            )
            .join("; ")}
          . {battery.retired.length === 1 ? "Its result is" : "Their results are"} still shown for the record.
        </p>
      ) : null}
    </>
  );
}

export default function Methods() {
  const ev = evidence();
  const oos = ev.out_of_sample;
  const cal = ev.calibrated;
  const loo = ev.leave_one_out;
  const v = ev.data_vintages;
  const classes = Object.values(ev.out_of_sample_classes).sort((a, b) => a.mean_abs_error - b.mean_abs_error);
  const entries = scorecardEntries();
  const tiers: Tier[] = ["out_of_sample", "fitted", "reconstruction", "retired"];
  const sealed = sealedBattery();
  const corp = feedbackOf("corporate-28pct");
  const topOffset = offsetShare("top-rate-39-6");
  const cutOffset = offsetShare("across-the-board-rate-cut-5pp");
  return (
    <>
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
          I check the model in two main ways. The checks answer different questions, so I never pool them into a
          single accuracy figure.
        </p>
        <h3>Predictions nobody tuned</h3>
        <p>
          This is the more demanding test. Across {oos.n} published scores, mostly from CBO&apos;s <em>Options for Reducing the
          Deficit</em>, the calculator is off by {oos.mean_abs_error}% on average ({oos.median_abs_error}% for the
          median case). {share(oos, "within_15pct")} land within 15% and {share(oos, "within_25pct")} within 25%. The
          error depends a great deal on the kind of policy:
        </p>
        <p>Four things to read with that figure.</p>
        <ul>
          {oos.without_corporate_credit_factor ? (
            <li>
              <b>The corporate rows are not fully independent.</b> Their credit factor (
              {oos.corporate_credit_factor?.toFixed(3)}) is calibrated to Tax Foundation and Penn Wharton estimates of
              corporate rate changes. Neither house&apos;s figure is one of these rows, but it is the same kind of
              change, so the four corporate rows test how well a calibration carries across estimators. Without the
              factor, the pooled average is {oos.without_corporate_credit_factor.mean_abs_error}% (
              {share(oos.without_corporate_credit_factor, "within_25pct")} within 25%).
            </li>
          ) : null}
          {oos.distinct_designs ? (
            <li>
              <b>{oos.n} rows are {oos.distinct_designs} distinct reforms.</b> CBO prices several of the same options in
              each edition of <em>Options</em>, and many options come in a 1-point and a 2-point version, which miss by
              about the same share. Rows of one design are not independent tests.
              {oos.by_design ? (
                <>
                  {" "}
                  Counting each reform once, the average miss is {oos.by_design.mean_abs_error}% (
                  {share(oos.by_design, "within_25pct")} within 25%).
                </>
              ) : null}
            </li>
          ) : null}
          {oos.tax_cuts === 0 ? (
            <li>
              <b>None of these rows is a tax cut.</b> CBO&apos;s <em>Options</em> volumes list ways to reduce the
              deficit, so every tax row raises revenue. The <a href="#sealed">sealed checks</a> below include a cut, and
              the calculator misses it badly.
            </li>
          ) : null}
          <li>
            <b>The rows have been looked at.</b> Each was registered before it was first scored, but several later
            fixes to the model were found by studying where these rows missed. That makes them closer to a
            development set than to a sealed test. Unfitted reconstructions of other published scores, below, miss by
            much more ({cal.reconstruction.mean_abs_error}% on average), and that is the fairer guide for policies
            unlike these.
          </li>
        </ul>
        <div className="tablescroll">
          <table className="sheet">
            <thead>
              <tr>
                <th scope="col">Kind of policy</th>
                <th scope="col">Cases</th>
                <th scope="col">Average gap</th>
                <th scope="col">Within 15%</th>
              </tr>
            </thead>
            <tbody>
              {classes.map((c) => (
                <tr key={c.label}>
                  <td>{c.label[0].toUpperCase() + c.label.slice(1)}</td>
                  <td>{c.n}</td>
                  <td>{c.mean_abs_error}%</td>
                  <td>{c.within_15pct}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          The chart puts each of those predictions beside its published score. A point on the dashed line is exact,
          and the further a point sits from the line, the larger the gap.
        </p>
        <OutOfSampleScatter ev={ev} />
        {sealed ? <Sealed battery={sealed} /> : null}
        <h3>Reconstructions of published scores</h3>
        <p>
          For {cal.fitted.n} policies I fitted a constant in the relevant module so that the model reproduces the
          published score. Their average gap of {cal.fitted.mean_abs_error}% is therefore low by construction. If I
          hold in place the rows whose published target was later corrected, the same group reads {cal.fitted_held_in_place.mean_abs_error}% over{" "}
          {cal.fitted_held_in_place.n}.
        </p>
        <p>
          Another {cal.reconstruction.n} policies are scored against a published figure that nothing is fitted to. Their
          average gap is {cal.reconstruction.mean_abs_error}% ({cal.reconstruction.median_abs_error}% for the median
          case).
          <br />
          With the {cal.retired_targets.n} withdrawn targets held in place at the error they carried, it is{" "}
          {cal.reconstruction_retired_held_in_place.mean_abs_error}% over {cal.reconstruction_retired_held_in_place.n}.
        </p>
        <p>
          A third check removes each fitted constant in turn and asks whether the module can put its target back
          without it. For payroll the module is refitted on its remaining targets; for the other modules the
          constant is rebuilt from the module&apos;s shared base data, using none of the targets. Across {loo.n} such
          cases the gap is {loo.mean_abs_error}% on average; a further {loo.not_cross_validatable} cannot be tested this
          way.
        </p>
        <h3>Every benchmark</h3>
        {tiers.map((tier) => (
          <Benchmarks key={tier} tier={tier} rows={entries.filter((e) => tierOf(e) === tier)} />
        ))}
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
