import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CopyButton, DownloadText } from "@/components/CopyBrief";
import { EstimateTag } from "@/components/EstimateTag";
import { WhyDiffer } from "@/components/WhyDiffer";
import { publishedWindow, termsOfRun } from "@/lib/comparisonYears";
import { manifest, missExplanations, preset, presets, snapshotFile, snapshotIndex } from "@/lib/data";
import { SOURCES, explainDisagreement, type Source } from "@/lib/disagreement";
import { capitalized, money, pct, possessive, presetDisplayName, shortLabel, spokenSource } from "@/lib/format";
import { estimateIdentity } from "@/lib/identity";
import { pageMeta } from "@/lib/meta";
import { publishedScore } from "@/lib/scoreparts";
import { longDate, versionRef, withVersion } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { WORKED, presetHistory, workedComparison, workedExport } from "@/lib/workedComparison";

// One worked comparison (outside review, 12 Dec 2026, task 08): from the figure on a
// proposal page to a published estimate, with a prediction before the answer, a
// sentence to quote, a file for reporters and the proposal's own history.
export const dynamicParams = false;

export function generateStaticParams(): { id: string }[] {
  return Object.keys(WORKED).map((id) => ({ id }));
}

function load(id: string) {
  const file = preset(id);
  const spec = WORKED[id];
  if (!file || !spec) return null;
  const c = file.conventional;
  const info = presets().find((row) => row.id === id);
  const name = info ? presetDisplayName(info) : shortLabel(c.policy_name);
  const pub = publishedScore(info, c.credibility);
  if (!pub || c.credibility?.own_row_policy_id !== spec.row) return null;
  const pageBaseline = `CBO ${c.baseline_vintage} baseline`;
  const d = explainDisagreement({
    pageValue: c.ten_year_deficit_impact,
    pageWindow: c.budget_window,
    pageBaseline,
    pageProjection: c.baseline_vintage,
    cred: c.credibility,
    producer: pub.source,
    miss: missExplanations()?.rows[spec.row] ?? null,
  });
  if (!d) return null;
  const w = workedComparison({
    name,
    spec,
    d,
    pageWindow: c.budget_window,
    pageBaseline,
    producer: pub.source,
    publishedTerms: publishedWindow(c.credibility) || "its own years and baseline",
    matchedTerms: termsOfRun(c.credibility) || "its own terms",
  });
  if (!w) return null;
  const history = presetHistory(
    snapshotIndex().snapshots.map((entry) => ({
      date: entry.scores_date,
      ref: entry.id,
      value: snapshotFile(entry).data.presets.find((p) => p.id === id)?.conventional.ten_year_deficit_impact ?? null,
    })),
  );
  return { c, d, w, name, pub, who: spokenSource(pub.source), spec, history, limitations: c.credibility?.limitations ?? [] };
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const data = load(id);
  if (!data) return {};
  return pageMeta({
    title: `${data.name}: a worked comparison`,
    description: `Why the calculator's ${money(data.w.pageValue)} and ${possessive(data.who)} ${money(data.w.published)} differ, step by step.`,
    path: `/explore/${id}/worked`,
  });
}

export default async function WorkedComparisonPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const data = load(id);
  if (!data) notFound();
  const { c, d, w, name, pub, who, spec, history, limitations } = data;
  const m = manifest();
  const ref = versionRef(m.scores_date, m.scores_fingerprint);
  const site = siteUrl();
  const link = `${site}/explore/${id}/worked`;
  const text = workedExport(w, d, { link, snapshot: ref, history, site, presetId: id });
  const quote = `${w.reporterSentence} Source: ${withVersion(`${site}/explore/${id}`, ref)}`;
  const order: Source[] = ["modeling", "values", "data"];
  return (
    <>
      <header>
        <span className="eyebrow">Worked comparison · figures of {longDate(m.scores_date ?? "")}</span>
        <h1>{name}: why two estimates differ</h1>
        <p className="lede">
          The calculator and {who} have both estimated this reform, and their figures are{" "}
          {w.visiblePct === null ? "" : `${pct(w.visiblePct)} `}apart. This page takes the gap apart one step at a time,
          from the same figures the <Link href={`/explore/${id}`}>proposal page</Link>{" "}
          shows. Positive figures add to the deficit.
        </p>
      </header>

      <section className="reading worked" aria-labelledby="worked-two">
        <h2 id="worked-two">1. Two figures</h2>
        <div className="headline">
          <div className="stage">
            <span className="q">The calculator</span>
            <span className={`v ${w.pageValue > 0 ? "adds" : "reduces"}`}>{money(w.pageValue)}</span>
            <EstimateTag identity={estimateIdentity(c, "model")} />
          </div>
          <div className="stage">
            <span className="q">{capitalized(who)}</span>
            <span className={`v ${w.published > 0 ? "adds" : "reduces"}`}>{money(w.published)}</span>
            <EstimateTag identity={estimateIdentity({ ...c, cbo_source: pub.source }, "published")} />
          </div>
        </div>
      </section>

      <section className="reading worked" aria-labelledby="worked-predict">
        <h2 id="worked-predict">2. Predict the gap</h2>
        <p>{w.question}</p>
        <ul>
          {order.map((s) => (
            <li key={s}>
              <b>{SOURCES[s].label}.</b> {SOURCES[s].definition}
            </li>
          ))}
        </ul>
        <details className="workedreveal">
          <summary>Show the answer</summary>
          <p>{w.reveal}</p>
          <WhyDiffer id="worked-steps" d={d} producer={pub.source} />
          {limitations.length ? (
            <>
              <h3>What to know about the calculator&apos;s figure</h3>
              <ul>
                {limitations.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            </>
          ) : null}
        </details>
      </section>

      <section className="reading worked" aria-labelledby="worked-quote">
        <h2 id="worked-quote">3. Quote it</h2>
        <p className="quotetext">{quote}</p>
        <p className="foot">
          <CopyButton text={quote} label="Copy text" />
          <DownloadText text={text} file={`${id}-worked-comparison.txt`} label="Download the brief for reporters" />
        </p>
        <p className="note">
          The file carries every figure with its producer, years and baseline, the steps above, this text, the
          proposal&apos;s history and a link to each dated version.
        </p>
      </section>

      <section className="reading worked" aria-labelledby="worked-changed">
        <h2 id="worked-changed">4. What changed for this proposal</h2>
        {history.length === 1 ? (
          <p>
            Unchanged since the first snapshot, {longDate(history[0].date)}:{" "}
            <Link href={`/explore/${id}?v=${history[0].ref}`}>{money(history[0].value)}</Link>.
          </p>
        ) : history.length ? (
          <ol>
            {history.map((h) => (
              <li key={h.ref}>
                {longDate(h.date)}: <Link href={`/explore/${id}?v=${h.ref}`}>{money(h.value)}</Link>
              </li>
            ))}
          </ol>
        ) : null}
        <p className="note">
          Each date opens the proposal page as it stood. <Link href="/changes">Everything that changed</Link> lists the
          reasons, and the <Link href={`/audit#bench-${spec.row}`}>audit row</Link> holds the published source.
        </p>
        <p className="note">
          For a class: <Link href="/classroom">Classroom</Link> lists this comparison with the problem sets. Ask students
          to commit to a prediction in step 2 before anyone opens the answer. {spec.forClass} Source:{" "}
          <a href={spec.forClassSource.href}>{spec.forClassSource.label}</a>.
        </p>
      </section>
    </>
  );
}
