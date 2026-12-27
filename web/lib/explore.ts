// Explore's list as plain data, so the page can filter and sort it in the browser.
import { comparisonYears, sameYears, scopeSentence, yearsSentence } from "./comparisonYears";
import { possessive, spokenSource } from "./format";
import { publishedText, type PublishedRange } from "./publishedRange";
import type { Credibility, LawStatus } from "./types";

export type ExploreTier = "out_of_sample" | "reconstruction" | "fitted";

export type ExploreRow = {
  id: string;
  name: string;
  area: string;
  conventional: number | null;
  published: number | null;
  /** Both ends where the source prints a range, and where the calculator's figure sits ("inside the range"). */
  publishedRange?: PublishedRange | null;
  rangePlace?: string;
  status?: LawStatus | null;
  /** For a pre-2025-law row: its figure on the current-law baseline (see lawStatus.currentLawFigure). */
  currentLaw?: number | null;
  tier?: ExploreTier | null;
  gapPct?: number | null;
  /** What the gap measures, in a few words after the percentage, and the tooltip that explains it (gapWords). */
  gapWords?: GapWords;
  /** True for a preset in the illustrative (unfitted reconstruction) group, shown even when sorting drops the group heading. */
  illustrative?: boolean;
};

export type GapWords = { label: "gap" | "gap, same terms" | "gap in its check"; title: string | null };

/**
 * How a row words its audited gap. The gap comes from the check behind the
 * proposal, whose run can differ from the row's own figure, so the words say
 * which of the two it measures and the tooltip names the years where they differ.
 */
export function gapWords(cred: Credibility, figure: number | null, window: string): GapWords {
  const years = comparisonYears(cred);
  const scope = scopeSentence(cred);
  if (years.same && !sameYears(years.published, window)) {
    const run = "Measured with the calculator run on the published estimate's own years and baseline, not between the two figures on this row.";
    return scope ? { label: "gap in its check", title: `${run} ${scope}` } : { label: "gap, same terms", title: run };
  }
  const published = cred.own_row_official_billions;
  const shown = figure === null || !published ? null : (Math.abs(figure - published) / Math.abs(published)) * 100;
  const otherRun = shown !== null && Math.abs(shown - (cred.own_row_abs_pct_error ?? shown)) > 0.5;
  const apart = [scope, yearsSentence(years)].filter(Boolean);
  if (!otherRun) return { label: "gap", title: apart.join(" ") || null };
  const run = scope ? "in the calculator's run for the check" : "with the calculator run on the published estimate's terms";
  return { label: "gap in its check", title: [`Measured ${run}, not between the two figures on this row.`, ...apart].join(" ") };
}

export type ExploreSort = "topic" | "size" | "gap";

/** Which way a row moves the deficit, for the "which policies reduce the deficit?" view. */
export type ExploreShow = "all" | "reduces" | "adds";

/** Which benchmark tier or published-score status to keep. */
export type ExploreBench = "all" | "published" | "preregistered" | "unfitted" | "calibrated" | "none";

export type ExploreView = {
  query: string;
  sort: ExploreSort;
  show: ExploreShow;
  bench: ExploreBench;
};

/** Rows the calculator scores as moving the deficit in the chosen direction. */
export function byDirection(rows: ExploreRow[], show: ExploreShow): ExploreRow[] {
  if (show === "all") return rows;
  return rows.filter((row) => row.conventional !== null && (show === "reduces" ? row.conventional < 0 : row.conventional > 0));
}

/** Rows matching the chosen benchmark filter. */
export function byBench(rows: ExploreRow[], bench: ExploreBench): ExploreRow[] {
  if (bench === "all") return rows;
  if (bench === "published") return rows.filter((row) => row.published !== null);
  if (bench === "none") return rows.filter((row) => row.published === null);
  if (bench === "preregistered") return rows.filter((row) => row.tier === "out_of_sample");
  if (bench === "unfitted") return rows.filter((row) => row.tier === "reconstruction");
  return rows.filter((row) => row.tier === "fitted");
}

/** The starting view from the URL: ?q=, ?show=, ?bench=, ?sort=. Unknown values fall back. */
export function viewFromQuery(search: string): ExploreView {
  const params = new URLSearchParams(search);
  const rawSort = params.get("sort");
  const sort: ExploreSort = rawSort === "size" || rawSort === "gap" ? rawSort : "topic";
  const rawShow = params.get("show");
  const show: ExploreShow = rawShow === "reduces" || rawShow === "adds" ? rawShow : "all";
  const rawBench = params.get("bench");
  const bench: ExploreBench =
    rawBench === "published" ||
    rawBench === "preregistered" ||
    rawBench === "unfitted" ||
    rawBench === "calibrated" ||
    rawBench === "none"
      ? rawBench
      : "all";
  return { query: params.get("q") ?? "", sort, show, bench };
}

/** Query string for an Explore view, with defaults omitted; "" when everything is at its default. */
export function queryFromView(view: ExploreView): string {
  const params = new URLSearchParams();
  if (view.query) params.set("q", view.query);
  if (view.show !== "all") params.set("show", view.show);
  if (view.bench !== "all") params.set("bench", view.bench);
  if (view.sort !== "topic") params.set("sort", view.sort);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

/** True when the text holds every word of the query, in any order and in capitals or not. An empty query matches. */
export function hasEveryWord(text: string, query: string): boolean {
  const within = text.toLowerCase();
  return query.toLowerCase().split(/\s+/).every((word) => within.includes(word));
}

/** Rows whose name or topic contains every word of the query, case-insensitively. */
export function filterRows(rows: ExploreRow[], query: string): ExploreRow[] {
  return rows.filter((row) => hasEveryWord(`${row.name} ${row.area}`, query));
}

/**
 * Topic order keeps the export's grouping. Size order is one list, largest
 * effect on the deficit first in either direction; rows without a score go last.
 * Gap order is one list, largest audited gap first; rows without a gap go last.
 */
export function arrange(rows: ExploreRow[], sort: ExploreSort): { area: string | null; rows: ExploreRow[] }[] {
  if (sort === "size") {
    const sorted = [...rows].sort(
      (a, b) => Math.abs(b.conventional ?? -Infinity) - Math.abs(a.conventional ?? -Infinity),
    );
    return [{ area: null, rows: sorted }];
  }
  if (sort === "gap") {
    const sorted = [...rows].sort((a, b) => {
      const ag = a.gapPct ?? null;
      const bg = b.gapPct ?? null;
      if (ag === null && bg === null) return 0;
      if (ag === null) return 1;
      if (bg === null) return -1;
      return bg - ag;
    });
    return [{ area: null, rows: sorted }];
  }
  const groups = new Map<string, ExploreRow[]>();
  for (const row of rows) groups.set(row.area, [...(groups.get(row.area) ?? []), row]);
  return [...groups].map(([area, list]) => ({ area, rows: list }));
}

/** The largest absolute figure on the page, so every bar shares one scale. */
export function scaleOf(rows: ExploreRow[]): number {
  return Math.max(1, ...rows.flatMap((row) => [row.conventional, row.published, ...(row.publishedRange ?? [])]).map((v) => Math.abs(v ?? 0)));
}

/**
 * The line an Explore page shows beside "Add to package" when Build will list
 * the policy at a different figure. Explore leads with this calculator's
 * score; Build sums list prices, so a reader who clicks through otherwise
 * meets a second number with no warning (second external review, 2026-11-17).
 * Empty when the figures agree to the tenth of a billion, when Build has no row
 * or leaves the policy out of its totals (a score against the law before July 2025),
 * or when Build lists this calculator's own score because no published one is on file.
 */
export function buildPriceNote(
  row:
    | {
        score: number;
        source: string;
        cbo_published?: boolean;
        cbo_range?: PublishedRange | null;
        status?: { pre_2025_law?: boolean } | null;
      }
    | null
    | undefined,
  calculator: number,
  money: (value: number) => string,
): string {
  if (!row || row.status?.pre_2025_law || row.cbo_published === false) return "";
  if (!Number.isFinite(row.score) || !Number.isFinite(calculator)) return "";
  if (Math.abs(row.score - calculator) < 0.05) return "";
  const theirs = possessive(spokenSource(row.source));
  const whose = row.cbo_range
    ? `the smaller end of ${theirs} published range (${publishedText(row.score, row.cbo_range)})`
    : `${theirs} published score`;
  return `Build leads with the calculator's own total. Beside it is a sum of list prices, which counts this policy at ${money(row.score)}, ${whose}, not the calculator's ${money(calculator)}.`;
}
