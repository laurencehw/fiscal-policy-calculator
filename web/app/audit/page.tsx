import type { Metadata } from "next";
import Link from "next/link";
import { CiteBlock } from "@/components/CiteBlock";
import OutOfSampleScatter from "@/components/OutOfSampleScatter";
import { Benchmarks } from "@/components/audit/Benchmarks";
import { Cbo2027Card, Cbo2027Section } from "@/components/audit/Cbo2027Blind";
import { CrossCheckSection } from "@/components/audit/CrossCheck";
import { SealedChecks } from "@/components/audit/SealedChecks";
import {
  benchSources,
  byClassTable,
  gapPct,
  joinList,
  ledgerDivision,
  missFor,
  notPublishedNote,
  publishedOnlyNote,
  putBackNote,
  stressTestNotes,
  tierCards,
} from "@/lib/audit";
import {
  blindPublisherNote,
  bothTrueSentence,
  expertSpread,
  gapKindCounts,
  EXPLAINED_GAP_KINDS,
  gapKindSentence,
  historyItems,
  plainCards,
  spreadSentence,
  tunedLine,
} from "@/lib/auditPlain";
import { figureGuideParagraphs, homeRowLine, workedRows } from "@/lib/home";
import {
  cbo2027Blind,
  crossCheck,
  evidence,
  manifest,
  missExplanations,
  preset,
  presets,
  publishedEstimates,
  scorecardEntries,
  sealedBattery,
  tierOf,
  type Tier,
} from "@/lib/data";
import { presetDisplayName, spokenNames } from "@/lib/format";
import { estimateIdentity } from "@/lib/identity";
import { pageMeta } from "@/lib/meta";
import { API_BASE } from "@/lib/research";
import { publishedScore } from "@/lib/scoreparts";
import { citation, longDate, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { pluralClass } from "@/lib/takeaway";
import { directionNote, sealedCellText, sliceCellText, sliceTables } from "@/lib/slices";
import { FIGURE_TIERS, TIER_GLOSSARY, TUNING_STRESS_TEST } from "@/lib/tiers";

export const metadata: Metadata = pageMeta({
  title: "Benchmark audit",
  description: "How close the calculator sits to published scores, in three kinds of check kept apart, with every benchmark row.",
  path: "/audit",
});

export default function AuditPage() {
  const ev = evidence();
  const sealed = sealedBattery();
  const cbo2027 = cbo2027Blind();
  const twoModels = crossCheck();
  const entries = scorecardEntries();
  const misses = missExplanations();
  const m = manifest();
  const hasMissNote =
    entries.some((e) => missFor(misses, e.policy_id) !== null) ||
    (sealed?.rows ?? []).some((r) => missFor(misses, r.case_id) !== null);
  const cards = tierCards(ev, sealed);
  const sources = benchSources(entries, sealed);
  const unpublished = entries.filter((e) => notPublishedNote(e) !== null).length;
  const classes = Object.values(ev.out_of_sample_classes).sort((a, b) => a.mean_abs_error - b.mean_abs_error);
  const byClass = byClassTable(ev.out_of_sample_classes);
  const slices = sliceTables(ev, sealed);
  const bestClass = classes[0];
  const worstClass = classes[classes.length - 1];
  const oos = ev.out_of_sample;
  const cal = ev.calibrated;
  const [putBack] = putBackNote(ev);
  const tunedPublished = publishedOnlyNote(cal.fitted, cal.fitted_published_targets);
  const realPublished = publishedOnlyNote(cal.reconstruction, cal.reconstruction_published_targets);
  const loo = ev.leave_one_out;
  const sealedGaps = (sealed?.rows ?? []).flatMap((r) => (r.abs_percent_error === undefined ? [] : [r.abs_percent_error]));
  const tiers: Tier[] = ["out_of_sample", "fitted", "reconstruction", "retired"];
  const plain = plainCards(ev, sealed);
  const blindNote = blindPublisherNote(sealed);
  const bothTrue = bothTrueSentence(ev, sealed);
  const kindCounts = gapKindCounts(misses);
  const history = historyItems(ev, sealed);
  const worked = workedRows();
  const spreads = presets().flatMap((info) => {
    const cred = preset(info.id)?.conventional.credibility;
    const comparison = info.status?.pre_2025_law ? null : publishedScore(info, cred);
    const spread = expertSpread(info.id, publishedEstimates(info.id), cred, comparison);
    return spread ? [{ info, spread }] : [];
  });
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
          I compare my estimates with scores that{" "}
          {sources.length ? joinList(sources.flatMap(spokenNames)) : "agencies and research groups"}{" "}
          published. I keep three kinds of check apart, because each answers a different question.
          {unpublished ? (
            <>
              {" "}
              For {unpublished} of the <a href="#ledger">{entries.length} rows listed below</a> I found no published
              score, and each of them says so.
            </>
          ) : null}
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


      <section id="first-look">
        <h2>Three kinds of check, never averaged together</h2>
        <div className="tiercards">
          {plain.map((card) => (
            <article key={card.id} id={`check-${card.id}`} className="tiercard">
              <div className="stage">
                <h3>
                  <Link href={card.href}>{card.name}</Link>
                </h3>
                {card.headline ? (
                  <span className="v">
                    {card.headline}
                    <small> average gap</small>
                  </span>
                ) : null}
              </div>
              <div className="tierbody">
                <ul>
                  {card.lines.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
                {card.id === "blind" && blindNote ? <p className="note">{blindNote}</p> : null}
              </div>
            </article>
          ))}
        </div>
        <p className="note">
          {tunedLine(ev)} <Link href={FIGURE_TIERS.fitted.href}>The tuned rows</Link> ·{" "}
          <Link href={TUNING_STRESS_TEST.href}>the stress test</Link>
        </p>
        {bothTrue ? <p className="note">{bothTrue}</p> : null}
        {cbo2027 ? (
          <div className="tiercards">
            <Cbo2027Card blind={cbo2027} />
          </div>
        ) : null}
      </section>

      <section id="read-a-figure" className="reading">
        <h2>How to read a figure</h2>
        {figureGuideParagraphs().map((text) => (
          <p key={text}>{text}</p>
        ))}
        <ul>
          {worked.map((row) => (
            <li key={row.id}>
              <Link href={row.href}>{row.name}</Link>
              {homeRowLine(row).slice(row.name.length)}
            </li>
          ))}
        </ul>
      </section>

      {misses ? (
        <section id="read-a-gap" className="reading">
          <h2>How to read a gap</h2>
          <p>
            Each note that explains a gap carries one or more of four plain tags, so you can tell a weak calculator from
            a different ruler, a real disagreement among economists or different numbers going in. Calculator limits are always listed first.
          </p>
          <dl className="gapkinds">
            {EXPLAINED_GAP_KINDS.map((kind) =>
              misses.gap_kind_labels?.[kind] ? (
                <div key={kind}>
                  <dt>{misses.gap_kind_labels[kind]}</dt>
                  <dd>{misses.gap_kind_definitions?.[kind]}</dd>
                </div>
              ) : null,
            )}
          </dl>
          {gapKindSentence(kindCounts) ? <p>{gapKindSentence(kindCounts)}</p> : null}
          <p className="note">
            Which rows get a note is fixed by rule: every row whose gap is 15% or more,
            every blind test, and every withdrawn target.
            {kindCounts.withdrawn
              ? ` The ${kindCounts.withdrawn} withdrawn ${kindCounts.withdrawn === 1 ? "target is" : "targets are"} counted apart, since a bad benchmark is not a calculator gap.`
              : ""}
          </p>
        </section>
      ) : null}

      <section id="history" className="reading">
        <h2>How the checks shaped the tool</h2>
        <ol>
          {history.map((item) => (
            <li key={item.lead}>
              <b>{item.lead}</b> {item.body}
            </li>
          ))}
        </ol>
      </section>

      {spreads.length ? (
        <section id="experts" className="reading">
          <h2>Where outside scorers disagree</h2>
          <p>
            Where two or more scorers priced the same policy, their own spread is a yardstick for my gap. A score on a
            different ten-year window is flagged, so window drift is not read as economic disagreement.
          </p>
          <ul>
            {spreads.map(({ info, spread }) => (
              <li key={info.id}>
                <Link href={`/explore/${info.id}`}>{presetDisplayName(info)}</Link>
                {spread.tierBadge ? <span className="note"> ({spread.tierBadge})</span> : null}: {spreadSentence(spread)}
              </li>
            ))}
          </ul>
          <p className="note">
            <Link href="/estimates">Every published estimate</Link> lists each score with its source.
          </p>
        </section>
      ) : null}

      <section id="glossary" className="reading">
        <h2>Plain names and technical names</h2>
        <div className="tablescroll">
          <table className="sheet words stack">
            <thead>
              <tr>
                <th scope="col">On this site</th>
                <th scope="col">Technical name</th>
                <th scope="col">What it means</th>
              </tr>
            </thead>
            <tbody>
              {TIER_GLOSSARY.map((row) => (
                <tr key={row.plain}>
                  <td>{row.plain}</td>
                  <td data-label="Technical name">{row.technical}</td>
                  <td data-label="What it means">{row.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          <a href="#detail">Every row, the tuned rows, the stress test and the notes behind each gap</a>.
        </p>
      </section>

      <section id="detail">
        <h2>Full detail</h2>
        <p className="lede">
          Everything below is the full record: every group with its own figures, the split by kind of policy, every
          benchmark row with its note, and the tuned rows with the stress test.
        </p>
      </section>

      <section id="summary">
        <h2>Every group in detail</h2>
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
          The option-check average hides large differences by kind of policy.
          {byClass.ruleSentence ? ` ${byClass.ruleSentence}` : ""}
        </p>
        <div className="tablescroll">
          <table className="sheet named">
            <thead>
              <tr>
                <th scope="col">Kind of policy</th>
                <th scope="col">Cases</th>
                {byClass.showDesignColumns ? <th scope="col">Designs</th> : null}
                <th scope="col">Average gap</th>
                <th scope="col">Within 15%</th>
                {byClass.showDesignColumns ? (
                  <th scope="col" className="wide">
                    Range shown
                  </th>
                ) : null}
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
                  {byClass.showDesignColumns ? (
                    <td className="wide" data-label="Range shown">
                      {c.range_shown}
                    </td>
                  ) : null}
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
            One average over {oos.n} option checks does not say how the calculator does on a tax cut or on a
            trillion-dollar package. Below, I split each group&apos;s rows three ways so you can see where coverage is
            thin. A cell with few rows says little, which is why every cell gives its count. The groups stay in separate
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
            editions counts as one design. The mean by design gives each design one vote. Size is the ten-year
            comparison figure in absolute terms. Blind tests are listed one by one and never averaged.
          </p>
        </section>
      ) : null}

      <section id="scatter">
        <h2>Each prediction beside its published score</h2>
        <p>
          The chart plots each option check beside its published score. A point on the dashed line is
          exact, and the further a point sits from the line, the larger the gap.
        </p>
        <OutOfSampleScatter ev={ev} names={Object.fromEntries(entries.map((e) => [e.policy_id, e.policy_name]))} />
      </section>

      {sealed ? (
        <section aria-labelledby="sealed">
          <SealedChecks battery={sealed} misses={misses} />
        </section>
      ) : null}

      {cbo2027 ? (
        <section aria-labelledby="cbo-2027">
          <Cbo2027Section blind={cbo2027} />
        </section>
      ) : null}

      {twoModels ? (
        <section aria-labelledby="two-models">
          <CrossCheckSection data={twoModels} rows={entries} />
        </section>
      ) : null}

      <section id="ledger">
        <h2>Every benchmark</h2>
        <p className="note">
          {ledgerDivision(entries.map(tierOf), sealed?.rows.length ?? 0)} Each row shows its gap as a percentage of the
          figure it is compared with, and in dollars. A percentage runs large where that figure is small, so read the
          two together.
          {unpublished
            ? " A row marked as not a published score is compared with an older reference figure that I could find in no document."
            : ""}
          {hasMissNote
            ? ' Where I have written down why a row misses, the row has a "Why the gap?" note. Each note tags the gap as a calculator limit, different scoring rules, different economics or different data, names causes from a fixed list of nine, and uses only what the benchmark record already says.'
            : ""}
        </p>
        {tiers.map((tier) => (
          <Benchmarks key={tier} tier={tier} rows={entries.filter((e) => tierOf(e) === tier)} misses={misses} />
        ))}
      </section>

      <section id="other-checks" className="reading">
        <h2>The tuned rows and the stress test</h2>
        <p>
          For {cal.fitted.n} policies, I set the calculator&apos;s number from an existing figure.{" "}
          {cal.carried_from_published
            ? `For ${cal.fitted.n - cal.carried_from_published} of them I chose an amount in the module to reach the figure, and some of those figures have since been replaced by better ones. For the other ${cal.carried_from_published}, most of them on extending the 2017 tax law, I use published amounts, nearly all of them from CBO and JCT.`
            : "I chose an amount in each module to reach the figure."}{" "}
          Their average gap of {cal.fitted.mean_abs_error}% is therefore not a test.
          {tunedPublished ? ` ${tunedPublished}` : ""}
        </p>
        <p>
          Another {cal.reconstruction.n} policies are compared with a figure that no constant is fitted to. Their
          average gap is {cal.reconstruction.mean_abs_error}% ({cal.reconstruction.median_abs_error}% for the median
          case).{realPublished ? ` ${realPublished}` : ""} With the {cal.retired_targets.n} withdrawn targets held in place at the error they carried, it is{" "}
          {cal.reconstruction_retired_held_in_place.mean_abs_error}% over{" "}
          {cal.reconstruction_retired_held_in_place.n}.{putBack ? ` ${putBack}` : ""}
        </p>
        <p>
          The {TUNING_STRESS_TEST.name.toLowerCase()} ({TUNING_STRESS_TEST.technical.toLowerCase()}) takes a tuned
          amount away and lets the module work it out from shared base data, using none of the targets. Across{" "}
          {loo.n} rows, the average gap is {loo.mean_abs_error}%. {stressTestNotes(loo).join(" ")}
        </p>
      </section>

      <section id="limits" className="reading">
        <h2>What these checks cannot tell you</h2>
        <ul>
          <li>
            <b>Not an official score.</b> Every estimate here is my own, and most are checked against scores that
            agencies and research groups published. I would treat each one as an estimate with a stated source rather
            than as an official score.
          </li>
          <li>
            <b>Conventional ten-year scores only.</b> Every check here is of the conventional ten-year estimate. The
            view with economic feedback is not checked against published dynamic scores.
          </li>
          <li>
            <b>A small gap on one kind of policy does not carry over to another kind, to cuts, or to much larger
            changes.</b>{" "}
            {bestClass && worstClass
              ? `Among the option checks the average gap runs from ${gapPct(bestClass.mean_abs_error)} (${pluralClass(bestClass.label)}) to ${gapPct(worstClass.mean_abs_error)} (${pluralClass(worstClass.label)})${oos.tax_cuts === 0 ? ", and none of those rows is a tax cut" : ""}. `
              : ""}
            {sealedGaps.length
              ? `On the ${sealedGaps.length} blind tests the gaps run from ${gapPct(Math.min(...sealedGaps))} to ${gapPct(Math.max(...sealedGaps))}. `
              : ""}
            I show no error range for a change larger than the ones checked, or for a rate cut where the checks of its
            kind are all increases.
          </li>
          <li>
            <b>The who-pays check is narrow.</b> I compare my own split of a tax change with a few published tables (see{" "}
            <Link href="/methods">Methods</Link>). The tables for payroll taxes, investment income and single deductions
            share out the total by IRS income class, and no published table checks those.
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
