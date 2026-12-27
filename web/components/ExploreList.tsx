"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { EstimateTag } from "@/components/EstimateTag";
import { ILLUSTRATIVE_CHIP_NOTE, areaNote, areaTitle } from "@/lib/areas";
import { MAX_COMPARE, compareHref, toggleId } from "@/lib/compare";
import {
  arrange,
  byBench,
  byDirection,
  filterRows,
  queryFromView,
  scaleOf,
  viewFromQuery,
  type ExploreBench,
  type ExploreRow,
  type ExploreShow,
  type ExploreSort,
} from "@/lib/explore";
import { money } from "@/lib/format";
import type { EstimateIdentity } from "@/lib/identity";
import { chipWorthy, currentLawLine } from "@/lib/lawStatus";
import { publishedText } from "@/lib/publishedRange";
import { FIGURE_TIERS } from "@/lib/tiers";
import { LawChip } from "@/components/LawStatus";

const GAP_NOTE =
  "This is the audited gap from the benchmark record, where the calculator is run on the published score's terms where it can be. Some checks cover other years than the published score, or a slightly different policy, and each proposal's page says which. The gap can differ from the distance between the two figures on a row. A row I tuned to match shows no gap, because its number is set from an existing figure.";

const BENCH_CLAUSE: Record<Exclude<ExploreBench, "all">, string> = {
  published: "Only those with a published score.",
  preregistered: `Only ${FIGURE_TIERS.out_of_sample.name.toLowerCase()}.`,
  unfitted: `Only ${FIGURE_TIERS.reconstruction.name.toLowerCase()}.`,
  calibrated: `Only rows ${FIGURE_TIERS.fitted.name.toLowerCase()}.`,
  none: "Only those with no published score.",
};

/** One bar on the shared scale. `to` is the far end of a published range, drawn fainter beyond the near one. */
function Bar({ value, to, scale, published }: { value: number; to?: number; scale: number; published?: boolean }) {
  const width = `${Math.max(1, (Math.abs(value) / scale) * 100)}%`;
  const tone = published ? "published" : value > 0 ? "adds" : "reduces";
  return (
    <span className="bartrack" aria-hidden="true">
      {to === undefined ? null : (
        <span className={`bar ${tone} beyond`} style={{ width: `${((Math.abs(to) - Math.abs(value)) / scale) * 100}%` }} />
      )}
      <span className={`bar ${tone}`} style={{ width }} />
    </span>
  );
}

/** Explore's list: a filter box, a benchmark filter, a sort toggle, and one bar per figure on a shared scale. */
export function ExploreList({
  rows,
  calculator,
  published,
}: {
  rows: ExploreRow[];
  calculator: EstimateIdentity;
  published: EstimateIdentity;
}) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<ExploreSort>("topic");
  const [picked, setPicked] = useState<string[]>([]);
  const [show, setShow] = useState<ExploreShow>("all");
  const [bench, setBench] = useState<ExploreBench>("all");
  const [ready, setReady] = useState(false);
  // A link such as /explore?show=reduces&sort=size opens on that view.
  useEffect(() => {
    const view = viewFromQuery(window.location.search);
    setQuery(view.query);
    setSort(view.sort);
    setShow(view.show);
    setBench(view.bench);
    setReady(true);
  }, []);
  useEffect(() => {
    if (!ready) return;
    const next = window.location.pathname + queryFromView({ query, sort, show, bench });
    if (next !== window.location.pathname + window.location.search) {
      window.history.replaceState(null, "", next);
    }
  }, [ready, query, sort, show, bench]);
  const scale = useMemo(() => scaleOf(rows), [rows]);
  const shown = filterRows(byBench(byDirection(rows, show), bench), query);
  const groups = arrange(shown, sort);
  const filtered = show !== "all" || bench !== "all";
  return (
    <div className="explore">
      <div className="exploretools">
        <label className="search">
          <span className="sr-only">Filter proposals</span>
          <input
            type="search"
            placeholder="Filter, e.g. corporate, tariff, SALT"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <label className="benchfilter">
          <span>Benchmark</span>
          <select value={bench} onChange={(event) => setBench(event.target.value as ExploreBench)}>
            <option value="all">All</option>
            <option value="published">Has a published score</option>
            <option value="preregistered">{FIGURE_TIERS.out_of_sample.badge}</option>
            <option value="unfitted">{FIGURE_TIERS.reconstruction.badge}</option>
            <option value="calibrated">{FIGURE_TIERS.fitted.badge}</option>
            <option value="none">No published score</option>
          </select>
        </label>
        <div className="seg" role="group" aria-label="Order">
          <button type="button" aria-pressed={sort === "topic"} onClick={() => setSort("topic")}>
            By topic
          </button>
          <button type="button" aria-pressed={sort === "size"} onClick={() => setSort("size")}>
            Largest first
          </button>
          <button type="button" aria-pressed={sort === "gap"} title={GAP_NOTE} onClick={() => setSort("gap")}>
            Largest gap
          </button>
        </div>
        <p className="note" aria-live="polite">
          {shown.length === rows.length ? `${rows.length} proposals.` : `${shown.length} of ${rows.length} proposals.`}
          {show !== "all" ? ` Only those that ${show === "reduces" ? "reduce" : "add to"} the deficit.` : null}
          {bench !== "all" ? ` ${BENCH_CLAUSE[bench]}` : null}
          {filtered ? (
            <>
              {" "}
              <button
                type="button"
                className="linkish"
                onClick={() => {
                  setShow("all");
                  setBench("all");
                }}
              >
                Show all
              </button>
            </>
          ) : null}
          {shown.length === 0 ? " Nothing matches. Try a shorter word." : null}
        </p>
        {picked.length ? (
          <p className="comparepick" aria-live="polite">
            <Link href={compareHref(picked)}>
              Compare {picked.length} {picked.length === 1 ? "proposal" : "proposals"}
            </Link>
            {picked.length >= MAX_COMPARE ? <span className="note"> (the most the page shows)</span> : null}
            <button type="button" onClick={() => setPicked([])}>
              Clear
            </button>
          </p>
        ) : null}
      </div>
      <p className="note identitynote">
        <EstimateTag identity={calculator} />
        <EstimateTag identity={published} />
      </p>
      {sort === "gap" ? <p className="note">{GAP_NOTE}</p> : null}
      <ul className="presetlist explorelist">
        <li className="explorehead" aria-hidden="true">
          <span />
          <span className="figlabel">
            <EstimateTag identity={calculator} short />
          </span>
          <span className="figlabel">
            <EstimateTag identity={published} short />
          </span>
        </li>
        {groups.flatMap((group) => [
          group.area ? (
            <li key={group.area} className="exploresection">
              <h2>{areaTitle(group.area)}</h2>
              {areaNote(group.area) ? <p className="note">{areaNote(group.area)}</p> : null}
            </li>
          ) : null,
          ...group.rows.map((row) => (
            <li key={row.id}>
              <span className="rowname">
                <label className="comparebox">
                  <input
                    type="checkbox"
                    aria-label={`Compare ${row.name}`}
                    checked={picked.includes(row.id)}
                    disabled={!picked.includes(row.id) && picked.length >= MAX_COMPARE}
                    onChange={() => setPicked((ids) => toggleId(ids, row.id))}
                  />
                  <span aria-hidden="true">Compare</span>
                </label>
                <span className="rowtext">
                  <Link href={`/explore/${row.id}`}>{row.name}</Link>
                  {row.illustrative && sort !== "topic" ? (
                    <>
                      {" "}
                      <span className="tierbadge illustrativechip" title={ILLUSTRATIVE_CHIP_NOTE}>
                        Illustrative
                      </span>
                    </>
                  ) : null}
                  {chipWorthy(row.status) ? (
                    <>
                      {" "}
                      <LawChip status={row.status} />
                      {currentLawLine(row.status, row.currentLaw ?? null) ? (
                        <span className="currentlaw"> {currentLawLine(row.status, row.currentLaw ?? null)}</span>
                      ) : null}
                    </>
                  ) : null}
                </span>
              </span>
              <span className="figcell">
                {row.conventional === null ? null : (
                  <>
                    <span className={`fig ${row.conventional > 0 ? "adds" : "reduces"}`}>
                      <span className="sr-only">Calculator: </span>
                      {money(row.conventional)}
                    </span>
                    <Bar value={row.conventional} scale={scale} />
                  </>
                )}
              </span>
              <span className="figcell">
                {row.published === null ? (
                  <span className="fig published none">none</span>
                ) : (
                  <>
                    <span className={row.publishedRange ? "figline ranged" : "figline"}>
                      {row.tier ? (
                        <span className="rowbench">
                          <span className="tierbadge" data-tier={row.tier} title={FIGURE_TIERS[row.tier].description}>
                            {FIGURE_TIERS[row.tier].badge}
                          </span>
                          {row.rangePlace ? (
                            <span className="rowgap" title="The source gives a range and no single figure.">
                              {row.rangePlace}
                            </span>
                          ) : row.gapPct != null ? (
                            <span className="rowgap" title={row.gapWords?.title ?? undefined}>
                              {row.gapPct.toFixed(1)}% {row.gapWords?.label ?? "gap"}
                            </span>
                          ) : null}
                        </span>
                      ) : null}
                      <span className={row.publishedRange ? "fig published range" : "fig published"}>
                        <span className="sr-only">Published: </span>
                        {publishedText(row.published, row.publishedRange)}
                      </span>
                    </span>
                    <Bar value={row.published} to={row.publishedRange?.[1]} scale={scale} published />
                  </>
                )}
              </span>
            </li>
          )),
        ])}
      </ul>
    </div>
  );
}
