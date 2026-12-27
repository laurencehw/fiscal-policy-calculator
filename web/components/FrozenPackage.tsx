// Build's package replay (outside review, 12 Dec 2026, task 07): the package a link
// names, as cited on its snapshot, beside the same package on the latest figures.
import Link from "next/link";
import { CopyButton } from "@/components/CopyBrief";
import { money } from "@/lib/format";
import { replayComparison, type Replay } from "@/lib/frozenPackage";
import { packageBrief } from "@/lib/packageBrief";
import { basisName, basisWords, coverageWords, directionSentence } from "@/lib/packageEstimate";
import { longDate } from "@/lib/share";

function Column({ title, replay, dated, children }: { title: string; replay: Replay; dated: string; children?: React.ReactNode }) {
  const e = replay.estimate;
  return (
    <section className="replaycol" aria-labelledby={`${title.replace(/\W+/g, "-").toLowerCase()}-head`}>
      <h2 id={`${title.replace(/\W+/g, "-").toLowerCase()}-head`}>{title}</h2>
      <span className="eyebrow">
        {basisWords(e)} · {coverageWords(e)}
      </span>
      <p className="q">{basisName(e)}, figures of {dated}</p>
      {e.components.length ? (
        <>
          <span className={`v ${e.value > 0 ? "adds" : "reduces"}`}>{money(e.value)}</span>
          <p className="q">{directionSentence(e.value)}</p>
        </>
      ) : (
        <p className="q">None of the linked policies has a figure here.</p>
      )}
      <ul className="replayrows">
        {e.components.map((c) => (
          <li key={c.id}>
            {c.label} <span className={`fig ${c.amount > 0 ? "adds" : "reduces"}`}>{money(c.amount)}</span>
          </li>
        ))}
        {e.interactions.map((o) => (
          <li key={`${o.a}-${o.b}`}>
            Measured overlap, {replay.names[o.a] ?? o.a} with {replay.names[o.b] ?? o.b}{" "}
            <span className={`fig ${o.billions > 0 ? "adds" : "reduces"}`}>{money(o.billions)}</span>
          </li>
        ))}
      </ul>
      <ul className="replaynotes">
        {replay.notes.map((n) => (
          <li key={n} className={replay.caveats.includes(n) ? "replaycaveat" : undefined}>
            {n}
          </li>
        ))}
      </ul>
      {children}
    </section>
  );
}

export function FrozenPackage({
  cited,
  citedRef,
  citedDate,
  unavailable,
  latest,
  latestDate,
  policies,
  site,
}: {
  /** The replay on the link's snapshot, or null when it cannot be reopened. */
  cited: Replay | null;
  citedRef: string;
  citedDate: string;
  /** The sentence that says why the cited figures cannot be reopened. */
  unavailable: string | null;
  latest: Replay;
  latestDate: string;
  policies: string;
  site: string;
}) {
  const basis = cited?.estimate.basis ?? latest.estimate.basis;
  const query = `policies=${policies}&basis=${basis}`;
  const citedLink = `${site}/build?${query}&v=${citedRef}`;
  const latestHref = `/build?${query}`;
  const brief = cited
    ? packageBrief(cited.estimate, { link: citedLink, dated: longDate(citedDate), caveats: cited.caveats })
    : null;
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Tools · Build · as cited</span>
        <h1>{cited ? `A package as cited on ${longDate(citedDate)}` : "A package from a link"}</h1>
        {cited ? (
          <p className="note frozenbanner" role="status">
            This link was made on {citedDate === latestDate ? "an earlier set of figures from" : "the figures of"}{" "}
            {longDate(citedDate)} (snapshot {citedRef}). &ldquo;As cited&rdquo; is the package on those figures, with the
            package rules, current-law answers and measured overlaps recorded that day. &ldquo;On the latest
            figures&rdquo; is the same package recomputed.
            <span className="stagelinks">
              <Link href={latestHref}>Open on the latest figures in Build</Link>
              <Link href="/changes">What changed</Link>
            </span>
          </p>
        ) : (
          <p className="note stalelink" role="status">
            {unavailable}
            <span className="stagelinks">
              <Link href={latestHref}>Open on the latest figures in Build</Link>
            </span>
          </p>
        )}
      </header>
      <div className="replay">
        {cited ? (
          <Column title="As cited" replay={cited} dated={longDate(citedDate)}>
            <p className="foot">
              {brief ? <CopyButton text={brief} label="Copy brief" /> : null}
              <CopyButton text={citedLink} label="Copy link" />
            </p>
          </Column>
        ) : null}
        <Column title="On the latest figures" replay={latest} dated={longDate(latestDate)}>
          <p className="foot">
            <Link href={latestHref}>Edit this package in Build</Link>
          </p>
        </Column>
      </div>
      {cited ? <p className="note">{replayComparison(cited.estimate, latest.estimate, latestDate)}</p> : null}
      {brief ? (
        <details className="replaybrief">
          <summary>The brief, as it copies</summary>
          <p>{brief}</p>
        </details>
      ) : null}
    </div>
  );
}
