import type { Metadata } from "next";
import Link from "next/link";
import { CiteBlock } from "@/components/CiteBlock";
import OutOfSampleScatter from "@/components/OutOfSampleScatter";
import { Benchmarks } from "@/components/audit/Benchmarks";
import { SealedChecks } from "@/components/audit/SealedChecks";
import { benchSources, byClassTable, gapPct, joinList, missFor, tierCards } from "@/lib/audit";
import { evidence, manifest, missExplanations, scorecardEntries, sealedBattery, tierOf, type Tier } from "@/lib/data";
import { estimateIdentity } from "@/lib/identity";
import { pageMeta } from "@/lib/meta";
import { API_BASE } from "@/lib/research";
import { citation, longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { directionNote, sealedCellText, sliceCellText, sliceTables } from "@/lib/slices";
import { FIGURE_TIERS } from "@/lib/tiers";

export const metadata: Metadata = pageMeta({
  title: "Benchmark audit",
  description: "How close the calculator sits to published scores, kept in separate tiers, with every benchmark row.",
  path: "/audit",
});

export default function AuditPage() {
  const ev = evidence();
  const sealed = sealedBattery();
  const entries = scorecardEntries();
  const misses = missExplanations();
  const m = manifest();
  const hasMissNote =
    entries.some((e) => missFor(misses, e.policy_id) !== null) ||
    (sealed?.rows ?? []).some((r) => missFor(misses, r.case_id) !== null);
  const cards = tierCards(ev, sealed);
  const sources = benchSources(entries, sealed);
  const classes = Object.values(ev.out_of_sample_classes).sort((a, b) => a.mean_abs_error - b.mean_abs_error);
  const byClass = byClassTable(ev.out_of_sample_classes);
  const slices = sliceTables(ev, sealed);
  const bestClass = classes[0];
  const worstClass = classes[classes.length - 1];
  const oos = ev.out_of_sample;
  const cal = ev.calibrated;
  const loo = ev.leave_one_out;
  const sealedGaps = (sealed?.rows ?? []).flatMap((r) => (r.abs_percent_error === undefined ? [] : [r.abs_percent_error]));
  const tiers: Tier[] = ["out_of_sample", "fitted", "reconstruction", "retired"];
  const scoresDate = versionRef(m.scores_date, m.scores_fingerprint);
  const auditIdentity = estimateIdentity({ baseline_vintage: m.baseline_vintages[0] ?? "" }, "audit");
  const cite = citation({
    title: "Benchmark audit",
    identity: auditIdentity,
    path: "/audit",
    scoresDate,
    site: siteUrl(),
  });

  return (
    <>
      <header>
        <span className="eyebrow">Audit</span>
        <h1>How close the calculator sits to published scores</h1>
        <p className="sentence">
          I check the calculator against published scores{sources.length ? ` from ${joinList(sources)}` : ""}. I keep
          the checks in separate tiers because they answer different questions, and I never pool them into one accuracy
          figure. The <Link href="/estimates">published estimates page</Link> lists what other organizations published
          for the same proposals.
        </p>
        <p className="note">
          {m.scores_date ? `Figures dated ${longDate(m.scores_date)}, ` : ""}
          CBO {m.baseline_vintages.join(" and ")} baseline
          {scoresDate ? (
            <>
              , snapshot <a href={`${API_BASE}/snapshots/${scoresDate}`}>{scoresDate}</a>
            </>
          ) : null}
          .
        </p>
      </header>

      <section id="summary">
        <h2>The tiers, kept apart</h2>
        <div className="tiercards">
          {cards.map((card) => (
            <article key={card.id} id={`tier-${card.id}`} className="tiercard">
              <div className="stage">
                <h3>{card.name}</h3>
                <span className="v">
                  {card.mean_abs_error === null ? "Not yet scored" : gapPct(card.mean_abs_error)}
                  {card.mean_abs_error !== null ? <small> average gap</small> : null}
                </span>
                <span className="q">
                  {card.entered !== undefined
                    ? `${card.scored} of ${card.entered} scored`
                    : `${card.n} ${card.n === 1 ? "case" : "cases"}`}
                  {card.median_abs_error !== null ? ` · median ${gapPct(card.median_abs_error)}` : ""}
                </span>
                {card.within_15pct !== null || card.within_25pct !== null ? (
                  <span className="q">
                    {card.within_15pct !== null ? `${card.within_15pct} of ${card.n} within 15%` : ""}
                    {card.within_15pct !== null && card.within_25pct !== null ? " · " : ""}
                    {card.within_25pct !== null ? `${card.within_25pct} of ${card.n} within 25%` : ""}
                  </span>
                ) : null}
              </div>
              <div className="tierbody">
                <p>{card.reading}</p>
                {card.notes.length ? (
                  <ul>
                    {card.notes.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      </section>

      <section id="by-class">
        <h2>By kind of policy</h2>
        <p>
          The pre-registered average hides large differences by kind of policy.
          {byClass.ruleSentence ? ` ${byClass.ruleSentence}` : ""}
        </p>
        <div className="tablescroll">
          <table className="sheet">
            <thead>
              <tr>
                <th scope="col">Kind of policy</th>
                <th scope="col">Cases</th>
                {byClass.showDesignColumns ? <th scope="col">Designs</th> : null}
                <th scope="col">Average gap</th>
                <th scope="col">Within 15%</th>
                {byClass.showDesignColumns ? <th scope="col">Range shown</th> : null}
              </tr>
            </thead>
            <tbody>
              {byClass.rows.map((c) => (
                <tr key={c.label}>
                  <td>{c.label}</td>
                  <td>{c.n}</td>
                  {byClass.showDesignColumns ? <td>{c.distinct_designs}</td> : null}
                  <td>{gapPct(c.mean_abs_error)}</td>
                  <td>{c.within_15pct}</td>
                  {byClass.showDesignColumns ? <td>{c.range_shown}</td> : null}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {slices ? (
        <section id="by-sign-size">
          <h2>By direction, size and publisher</h2>
          <p className="lede">
            One average over {oos.n} pre-registered rows does not say how the calculator does on a tax cut or on a
            trillion-dollar package. Below, I split each tier&apos;s rows three ways so you can see where coverage is
            thin. A cell with few rows says little, which is why every cell gives its count. The tiers stay in separate
            columns and are never averaged together.
          </p>
          {slices.map((table) => (
            <div key={table.id}>
              <h3>{table.title}</h3>
              <div className="tablewrap">
                <table className="sheet words">
                  <thead>
                    <tr>
                      <th scope="col">{table.columnLabel}</th>
                      <th scope="col">{FIGURE_TIERS.out_of_sample.badge}</th>
                      <th scope="col">{FIGURE_TIERS.reconstruction.badge}</th>
                      <th scope="col">{FIGURE_TIERS.sealed.badge}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {table.rows.map((row) => (
                      <tr key={row.key}>
                        <td>{row.label}</td>
                        <td>{sliceCellText(row.out_of_sample)}</td>
                        <td>{sliceCellText(row.reconstruction)}</td>
                        <td>{sealedCellText(row.sealed)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
          <p className="note">
            {directionNote(ev)} A design is one reform, however many times it was priced. The same CBO option in three
            editions counts as one design. The mean by design gives each design one vote. Size is the published
            ten-year figure in absolute terms. Sealed rows are listed one by one and never averaged.
          </p>
        </section>
      ) : null}

      <section id="scatter">
        <h2>Each prediction beside its published score</h2>
        <p>
          The chart plots each pre-registered prediction beside its published score. A point on the dashed line is
          exact, and the further a point sits from the line, the larger the gap.
        </p>
        <OutOfSampleScatter ev={ev} />
      </section>

      {sealed ? (
        <section aria-labelledby="sealed">
          <SealedChecks battery={sealed} misses={misses} />
        </section>
      ) : null}

      <section id="ledger">
        <h2>Every benchmark</h2>
        <p className="note">
          Each row shows its gap as a percentage of the published figure and in dollars. A percentage runs large where
          the published figure is small, so read the two together.
          {hasMissNote
            ? ' Where I have written down why a row misses, the row has a "Why the gap?" note. Each note names causes from a fixed list of seven and uses only what the benchmark record already says.'
            : ""}
        </p>
        {tiers.map((tier) => (
          <Benchmarks key={tier} tier={tier} rows={entries.filter((e) => tierOf(e) === tier)} misses={misses} />
        ))}
      </section>

      <section id="other-checks" className="reading">
        <h2>Calibrated references, unfitted reconstructions and leave-one-out</h2>
        <p>
          For {cal.fitted.n} policies, I fitted a constant in the relevant module so the model reproduces the published
          score. Their average gap of {cal.fitted.mean_abs_error}% is therefore low by construction. If I hold in place
          the rows whose published target was later corrected, the same group reads{" "}
          {cal.fitted_held_in_place.mean_abs_error}% over {cal.fitted_held_in_place.n}.
        </p>
        <p>
          Another {cal.reconstruction.n} policies are scored against a published figure with no fitted constant. Their
          average gap is {cal.reconstruction.mean_abs_error}% ({cal.reconstruction.median_abs_error}% for the median
          case). With the {cal.retired_targets.n} withdrawn targets held in place at the error they carried, it is{" "}
          {cal.reconstruction_retired_held_in_place.mean_abs_error}% over{" "}
          {cal.reconstruction_retired_held_in_place.n}.
        </p>
        <p>
          A third check drops each fitted constant in turn and tests whether the module can recover its target without
          it. For payroll, I refit the module on its remaining targets. For the other modules, I rebuild the constant
          from shared base data, using none of the targets. Across {loo.n} cases, the average gap is{" "}
          {loo.mean_abs_error}%. Another {loo.not_cross_validatable} cannot be tested this way.
        </p>
      </section>

      <section id="limits" className="reading">
        <h2>What audited does not mean</h2>
        <ul>
          <li>
            <b>Not an official score.</b> Every figure here is my own estimate, checked against scores that agencies
            and research groups published. I would treat each one as an estimate with a stated source rather than as
            an official score.
          </li>
          <li>
            <b>Conventional ten-year scores only.</b> Every tier checks the conventional ten-year estimate. The view
            with economic feedback is not checked against published dynamic scores.
          </li>
          <li>
            <b>Not a check on Build package totals.</b> Build adds up standalone published scores without adjusting
            for interactions. Its calculator total sums my own scores for the same policies, applying an overlap only
            where the household microsimulation has measured one. A package you put together there is not checked
            against a published score of that package.
          </li>
          <li>
            <b>The pre-registered tier is not a sealed test.</b> I registered each row before it was first scored, but
            I later studied where those rows missed to fix the model. That makes the tier closer to a development set
            than to a sealed out-of-sample test like the checks above.
          </li>
          <li>
            <b>A small gap on one kind of policy does not carry over to another kind, to cuts, or to much larger
            changes.</b>{" "}
            {bestClass && worstClass
              ? `Within the pre-registered tier the average gap runs from ${gapPct(bestClass.mean_abs_error)} (${bestClass.label}) to ${gapPct(worstClass.mean_abs_error)} (${worstClass.label})${oos.tax_cuts === 0 ? ", and none of those rows is a tax cut" : ""}. `
              : ""}
            {sealedGaps.length
              ? `On the ${sealedGaps.length} sealed checks the gaps run from ${gapPct(Math.min(...sealedGaps))} to ${gapPct(Math.max(...sealedGaps))}. `
              : ""}
            I draw no error band for a change larger than the rows of its kind tested, or for a rate cut where those
            rows tested only increases.
          </li>
          <li>
            <b>The who-pays check is narrow.</b> I check the who-pays tables against a small set of published CBO and
            JCT tables. Most of those comparisons use a simpler bracket method instead of the household microsimulation
            (see <Link href="/methods">Methods</Link>).
          </li>
        </ul>
      </section>

      <section id="cite" className="reading">
        <h2>Cite and download</h2>
        <CiteBlock cite={cite} />
        <p className="note">
          Machine-readable validation summary: <a href={`${API_BASE}/validation`}>{API_BASE}/validation</a>. See{" "}
          <Link href="/data">Data and citation</Link> for frozen snapshots and <Link href="/methods">Methods</Link> for
          how the calculator scores a policy.
        </p>
      </section>
    </>
  );
}
