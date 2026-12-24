import Link from "next/link";
import { EstimateTag } from "@/components/EstimateTag";
import { YearRowsTable } from "@/components/ScoreParts";
import { direction, money } from "@/lib/format";
import { frozenBanner, type FrozenView } from "@/lib/frozenPreset";
import { longDate } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { FIGURE_TIERS } from "@/lib/tiers";

/** Replays a preset's frozen figures from a historical snapshot file. */
export function FrozenPreset({
  id,
  view,
  scoresDate,
  fallbackName,
  fallbackEyebrow = "",
  currentName,
}: {
  id: string;
  view: FrozenView | null;
  scoresDate: string;
  fallbackName: string;
  fallbackEyebrow?: string;
  currentName?: string | null;
}) {
  if (!view) {
    return (
      <div className="work">
        <header>
          {fallbackEyebrow ? <span className="eyebrow">{fallbackEyebrow}</span> : null}
          <h1>{fallbackName}</h1>
        </header>
        <p className="note frozenbanner" role="status">
          This proposal was not in the snapshot of {longDate(scoresDate)}.
          <span className="stagelinks">
            <Link href={`/explore/${id}`}>See the current figures</Link>
          </span>
        </p>
      </div>
    );
  }

  const origin = siteUrl();
  const snapshotUrl = `${origin}/api/v1/snapshots/${view.snapshotId}`;
  const pageUrl = `${origin}/explore/${id}?v=${view.snapshotId}`;

  return (
    <div className="work">
      <header>
        {view.eyebrow ? <span className="eyebrow">{view.eyebrow}</span> : null}
        <h1>{currentName?.trim() || view.name}</h1>
      </header>

      <p className="note frozenbanner" role="status">
        {frozenBanner(view, currentName)}
        <span className="stagelinks">
          <Link href={`/explore/${id}`}>See the current figures</Link>
          <Link href="/changes">What changed</Link>
        </span>
      </p>

      <div className="headline three">
        <div className="stage">
          <span className="q">Ten-year deficit effect, conventional</span>
          {view.conventional === null ? (
            <span className="q">Not available</span>
          ) : (
            <span className={`v ${view.conventional > 0 ? "adds" : "reduces"}`}>{money(view.conventional)}</span>
          )}
          <EstimateTag identity={view.modelIdentity} link={false} />
          {view.conventional === null ? null : <span className="q">{direction(view.conventional)}</span>}
          <div className="stagedyn">
            <span className="q">
              With demand feedback and debt service (supply side for corporate rates only):{" "}
              <strong className="dynv">{view.dynamic === null ? "Not available" : money(view.dynamic)}</strong>
              {view.dynamicModel ? ` · ${view.dynamicModel}` : ""}
            </span>
            <EstimateTag identity={view.dynamicIdentity} link={false} />
          </div>
        </div>

        <div className="stage">
          <span className="q">{view.published.kind === "published" ? view.published.heading : "Published score"}</span>
          {view.published.kind === "published" ? (
            <>
              <span className="pv">{view.published.figure}</span>
              {view.publishedIdentity ? (
                <EstimateTag identity={view.publishedIdentity} link={false} />
              ) : (
                <span className="q">{view.published.source}</span>
              )}
              {view.published.date ? <span className="q">{view.published.date}</span> : null}
              {view.published.windowLine ? <span className="q">{view.published.windowLine}</span> : null}
            </>
          ) : (
            <span className="q">{view.published.line}</span>
          )}
        </div>

        <div className="stage">
          <span className="q">How it was checked</span>
          {view.check.recorded ? (
            <>
              <span className="checktier">
                <span
                  className="tierbadge"
                  data-tier={view.check.tierKey}
                  title={FIGURE_TIERS[view.check.tierKey].description}
                >
                  {view.check.badge}
                </span>
                <span>{view.check.singular}</span>
              </span>
              {view.check.line ? <span className="q">{view.check.line}</span> : null}
            </>
          ) : (
            <span className="q">Not recorded in this snapshot.</span>
          )}
        </div>
      </div>

      <section className="chart" id="year-by-year">
        <h2>Year by year</h2>
        <YearRowsTable rows={view.years} />
      </section>

      <p className="note">
        A snapshot keeps the ten-year figures, the year-by-year paths, the published score and the benchmark record.
        Who pays, the economic effects, the working and other organizations&apos; estimates are not frozen. The current
        page has them.
      </p>

      <section className="chart reading" id="cite">
        <h2>Cite these figures</h2>
        <p>
          The frozen record will not change:{" "}
          <a href={snapshotUrl}>{snapshotUrl}</a>
        </p>
        <p>
          This page:{" "}
          <a href={pageUrl}>{pageUrl}</a>
        </p>
      </section>
    </div>
  );
}
