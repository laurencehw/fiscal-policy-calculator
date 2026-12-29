// Text and numbers for the shared score-page pieces (ScoreParts.tsx), kept out
// of the component so the sign conventions and the gap sentence can be tested.
import { comparisonYears, otherProjection, publishedWindow, sameYears, scopeSentence, yearsSentence } from "./comparisonYears";
import { feedbackLines, interestIsJoined, type FeedbackLine } from "./economy";
import { money, organization, pct } from "./format";
import { publishedHeading, publishedText, rangePlace, type PublishedRange } from "./publishedRange";
import type { JumpLink } from "./sectionNav";
import { monthYear } from "./share";
import { pluralClass } from "./takeaway";
import { CLASS_BAND_HREF, FIGURE_TIERS, benchHref, isFigureTierKey, tierSingular, type FigureTierKey } from "./tiers";
import type { ClosestFigure, Credibility, PresetInfo, ScoreResult, YearlyEffect } from "./types";

/**
 * One row of the year table, every column in the deficit convention
 * (positive adds to the deficit), so that the conventional deficit, the lines of
 * the economic view and the deficit with economic feedback read straight across.
 */
export type YearRow = {
  year: number;
  /** Static revenue effect, revenue convention (positive is more revenue). */
  revenue: number;
  /**
   * The behavioral response, revenue convention: what taxpayers' responses
   * take off (or add to) the static revenue. ``-(revenue + behavioral)`` is the
   * conventional deficit for a tax policy.
   */
  behavioral: number;
  /**
   * Whatever the conventional deficit holds beyond the revenue columns, deficit
   * convention: spending beside the revenue it brings in (money for the IRS), or
   * the whole effect where the calculator reports one figure. Zero for a tax policy.
   */
  other: number;
  conventional: number;
  /** Revenue feedback and interest (lib/economy.ts), or none where the view did not run. */
  lines: FeedbackLine[];
  dynamic: number | null;
};

/** A yearly amount below this is rounding (a snapshot keeps four decimals) and would print as $0.0B. */
const ROUNDING = 0.005;

export function yearRows(c: Pick<ScoreResult, "year_by_year">, d: Pick<ScoreResult, "year_by_year">): YearRow[] {
  const total = (pick: (row: YearlyEffect) => number | null) => d.year_by_year.reduce((sum, row) => sum + (pick(row) ?? 0), 0);
  const counted = d.year_by_year.some((row) => row.interest_on_existing_debt !== null);
  const joined =
    counted &&
    interestIsJoined({
      revenue_feedback: total((row) => row.dynamic_feedback),
      interest_on_existing_debt: total((row) => row.interest_on_existing_debt),
    });
  return c.year_by_year.map((row, i) => {
    const dyn = d.year_by_year[i];
    // The engine books the offset with the sign of the static effect it erodes,
    // so in revenue terms the response is its negative.
    const behavioral = -row.behavioral_offset;
    const other = row.final_effect + row.revenue_effect + behavioral;
    return {
      year: row.year,
      revenue: row.revenue_effect,
      behavioral,
      other: Math.abs(other) < ROUNDING ? 0 : other,
      conventional: row.final_effect,
      lines:
        !dyn || dyn.debt_service === null
          ? []
          : feedbackLines(
              {
                revenue_feedback: dyn.dynamic_feedback,
                interest_on_existing_debt: dyn.interest_on_existing_debt,
                debt_service: dyn.debt_service,
              },
              joined,
            ),
      dynamic: dyn?.dynamic_effect ?? null,
    };
  });
}

/** Whether any year has a conventional deficit beyond the revenue columns. */
export function hasOther(rows: YearRow[]): boolean {
  return rows.some((row) => row.other !== 0);
}

/**
 * Whether the revenue columns are empty although the deficit changes. The
 * calculator scores Social Security benefits, what Medicare spends on drugs, a
 * carbon tax and the clean-energy credits this way, with one figure a year.
 */
export function singleFigure(rows: YearRow[]): boolean {
  return hasOther(rows) && rows.every((row) => row.revenue === 0 && row.behavioral === 0);
}

/** Gap that a reader would compute from the two figures on the page. */
export function displayedGapPct(point: number, published: number): number {
  return (Math.abs(point - published) / Math.abs(published)) * 100;
}

/** "tuned to match (not a test)" as "tuned to match, not a test", to go inside parentheses. */
function withoutInnerParens(text: string): string {
  return text.replace(/\s*\(([^()]*)\)/g, ", $1");
}

/** The reason nobody's score checks a policy, ready to take the rest of a sentence, or "" when there is none. */
function noScoreReason(cred: Pick<Credibility, "no_score_reason"> | null | undefined): string {
  return cred?.no_score_reason?.trim().replace(/\.$/, "") ?? "";
}

/** The published figures nearest a policy that has no score of its own, in the order the export gives them. */
export function closestFigures(cred: Pick<Credibility, "closest_published"> | null | undefined): ClosestFigure[] {
  return cred?.closest_published ?? [];
}

/** "Closest published figure", or the plural, for the heading and the link above it. */
export function closestLabel(figures: readonly ClosestFigure[]): string {
  return `Closest published ${figures.length === 1 ? "figure" : "figures"}`;
}

/**
 * The "Checked against" sentence. The scorecard's error belongs to the check's
 * own run, which can differ from the page's figure (the 28% corporate row is
 * scored on FY2027-2036, the page on FY2026-2035). When the two gaps disagree by
 * more than half a point, say which figure the error belongs to rather than
 * attach it to "this estimate". Not every check runs on the published
 * estimate's years, so the sentence names both windows where they differ, and
 * both CBO projections where the check keeps an older one than the page
 * (`baseline`, the page's own, is left out for a score measured against
 * something else). Where the published figure is for a slightly different
 * policy, it says that too and does not claim the published terms.
 */
export function checkedSentence(
  cred: Credibility,
  point: number,
  window: string,
  measured: string | null = null,
  baseline: string | null = null,
): string {
  const published = cred.own_row_official_billions;
  if (published === null) {
    const reason = noScoreReason(cred);
    return reason ? `${reason}, so this page shows no gap.` : "No published score for this exact policy is on file.";
  }
  const tierText = tierSingular(cred.own_row_tier) || cred.own_row_tier_label;
  const tier = tierText ? ` (${withoutInnerParens(tierText.toLowerCase())})` : "";
  const range = cred.own_row_range_billions;
  if (range) {
    const run = cred.own_row_model_billions ?? point;
    const which = displayedGapPct(point, run) <= 0.5 ? "this estimate is" : `in its check, the calculator gives ${money(run)}, which is`;
    return `Published range ${publishedText(published, range)}; ${which} ${rangePlace(run, range, "it")}${tier}. A range is a weaker test than a single figure.`;
  }
  const err = cred.own_row_abs_pct_error;
  if (err === null) return `Published score ${money(published)}${tier}.`;
  const shown = displayedGapPct(point, published);
  const scope = scopeSentence(cred);
  const apart = scope ? ` ${scope}` : "";
  if (Math.abs(shown - err) <= 0.5) {
    return `Published score ${money(published)}; this estimate is ${pct(err)} away${tier}.${apart}`;
  }
  const run = cred.own_row_model_billions;
  const found = `the calculator ${run == null ? "is" : `gives ${money(run)},`} ${pct(err)} away from it.`;
  const years = comparisonYears(cred);
  let check = `In its check, ${found}`;
  if (years.same) {
    check = `Run on the published estimate's own years (${publishedWindow(cred)})${scope ? "" : " and terms"}, ${found}`;
  } else if (years.same === false) {
    check = `It covers ${publishedWindow(cred)}. Run ${scope ? "" : "on its other terms but "}for ${years.run}, ${found}`;
  }
  check += apart;
  const older = measured ? "" : otherProjection(cred, baseline);
  if (older) check += ` That run starts from CBO's ${older} projection.`;
  const against = measured ?? `this site's baseline${older ? `, CBO's ${baseline} projection` : ""}`;
  return (
    `Published score ${money(published)}${tier}. ${check} ` +
    `The figure above is scored on ${window} against ${against}, ` +
    `so it sits ${pct(shown)} from the published number.`
  );
}

/**
 * Non-redundant explanation from ``own_row_caption``.
 *
 * ``checkedSentence`` already prints the published score, percentage gap, and
 * tier label, while ``EstimateTag`` prints the publisher. Appending the full
 * ``own_row_caption`` repeated all three back-to-back. Keep only the
 * methodological qualifier after the em-dash (plus any provenance or published
 * range sentences that follow it).
 */
export function checkedExtraNote(cred: Credibility): string {
  if (cred.own_row_official_billions === null || !cred.own_row_caption) return "";
  const raw = cred.own_row_caption.trim();
  const dash = raw.indexOf("—");
  const after = dash >= 0 ? raw.slice(dash + 1).trim() : "";
  // Where the source prints only a range, checkedSentence has already given it.
  const tail = cred.own_row_range_billions ? after.split("Published range")[0].trim() : after;
  if (!tail) return "";
  return tail[0].toUpperCase() + tail.slice(1);
}

export type BandLine =
  | { kind: "range"; text: string }
  | { kind: "withheld"; text: string; linkText: string; href: string }
  | null;

/**
 * The error-range line in the Checked box: the range and the misses it comes
 * from, or why there is none, with a link to the option checks by kind of
 * policy. Returns null when no range is shown and no class was withheld
 * (including exports predating withheld_class); the caption then says why.
 */
export function bandLine(cred: Credibility): BandLine {
  if (cred.uncertainty_low !== null && cred.uncertainty_high !== null) {
    return { kind: "range", text: rangeText(cred, cred.uncertainty_low, cred.uncertainty_high) };
  }
  if (cred.withheld_class && cred.no_band_reason) {
    return {
      kind: "withheld",
      text: `No error range: ${cred.no_band_reason.trim().replace(/\.+$/, "")}.`,
      linkText: "See the option checks by kind of policy",
      href: CLASS_BAND_HREF,
    };
  }
  return null;
}

/** The range, the average miss it applies, and the same for the worst check. */
function rangeText(cred: Credibility, low: number, high: number): string {
  const checks = `${cred.n_tier1_rows} option checks${cred.class_label ? ` on ${pluralClass(cred.class_label)}` : ""}`;
  const mean = cred.mean_abs_pct_error;
  const average =
    mean === null
      ? `It comes from how far the ${checks} missed their published scores.`
      : `The ${checks} missed their published scores by ${pct(mean)} on average, and the range applies that miss to the figure above.`;
  const worst =
    cred.max_abs_pct_error === null || cred.outer_low === null || cred.outer_high === null
      ? ""
      : ` The worst check missed by ${pct(cred.max_abs_pct_error)}, which would mean ${money(cred.outer_low)} to ${money(cred.outer_high)}.`;
  return `Error range: ${money(low)} to ${money(high)}. ${average}${worst} This is not a statistical interval.`;
}

export type PublishedScore = {
  source: string;
  billions: number;
  /** Both ends where the source prints a range; `billions` is then the end the check compares with. */
  range: PublishedRange | null;
  window: string | null;
  /** The window its check was run on, which says how unmarked years were read. */
  scoredWindow: string | null;
  date: string | null;
};

/** The index fields a published figure is read from. */
export type PublishedInfo = Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_range" | "cbo_source" | "cbo_date">;

export type PublishedStage =
  | { kind: "published"; heading: string; figure: string; date: string | null; windowLine: string | null }
  | { kind: "unpublished"; line: string }
  | { kind: "none"; line: string };

export function normalizeWindow(window: string): string {
  return window.trim().replace(/\s+/g, "").replace(/[\u2013\u2014]/g, "-").toUpperCase();
}

/**
 * Whether a published figure covers another ten-year window than the page. A document may print
 * "2026-2035" without saying whether they are fiscal years; they are then read as its check was run.
 */
export function windowsDiffer(published: Pick<PublishedScore, "window"> & { scoredWindow?: string | null }, page: string): boolean {
  if (!published.window) return false;
  const [printed, own] = [published.window, page].map(normalizeWindow);
  if (printed === own) return false;
  const unmarked = /^\d/.test(printed) && sameYears(printed, own);
  return !(unmarked && normalizeWindow(published.scoredWindow ?? "") === own);
}

/** Named published score on file for a preset, or null when absent or unpublished. */
export function publishedScore(
  info: PublishedInfo | null | undefined,
  cred: Credibility | null | undefined,
): PublishedScore | null {
  if (!info || !info.cbo_published || typeof info.cbo_score !== "number") return null;
  const source = info.cbo_source?.trim() ?? "";
  if (!source) return null;
  const pubWin = publishedWindow(cred);
  return {
    source,
    billions: info.cbo_score,
    range: info.cbo_range ?? null,
    window: pubWin || null,
    scoredWindow: cred?.own_row_scored_window ?? null,
    date: monthYear(info.cbo_date) || null,
  };
}

/** Pages their publisher keeps updating, so a reader who follows the link may find a newer figure. */
const UPDATED_PAGES: readonly string[] = [
  "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/",
];

/** The line beside a link to a source that changes; null for a document that stays as it was. */
export function updatedPageNote(url: string, source: string, date: string | null): string | null {
  if (!UPDATED_PAGES.includes(url)) return null;
  const when = date ? ` from ${date}` : "";
  return `${organization(source)} keeps updating that page, so it may now show a newer figure than this one${when}.`;
}

/** Content for the "Published score" stage on a preset page. */
export function publishedStage(
  info: PublishedInfo | null | undefined,
  cred: Credibility | null | undefined,
  budgetWindow: string,
): PublishedStage {
  const pub = publishedScore(info, cred);
  if (pub) {
    const windowLine = windowsDiffer(pub, budgetWindow)
      ? `Published for ${pub.window}. The calculator's figure is for ${budgetWindow}.`
      : null;
    return {
      kind: "published",
      heading: publishedHeading(pub.range),
      figure: publishedText(pub.billions, pub.range),
      date: pub.date,
      windowLine,
    };
  }
  const reason = noScoreReason(cred);
  if (info && typeof info.cbo_score === "number" && !info.cbo_published) {
    return {
      kind: "unpublished",
      line: reason ? `${reason}.` : "None. The comparison figure on file is not a published estimate.",
    };
  }
  return {
    kind: "none",
    line: reason ? `${reason}.` : "None for this exact policy.",
  };
}

export type OwnRowCredibility = {
  own_row_tier: string | null;
  own_row_tier_label?: string | null;
  own_row_abs_pct_error: number | null;
  own_row_model_billions?: number | null;
  own_row_range_billions?: PublishedRange | null;
  own_row_window?: string | null;
  own_row_scored_window?: string | null;
  own_row_scope_differs?: string | null;
  evidence_type?: string | null;
};

/** Resolve a preset's own-row benchmark tier key from its credibility record. */
export function resolveOwnRowTier(
  cred: Pick<OwnRowCredibility, "own_row_tier"> | null | undefined,
): FigureTierKey {
  const own = cred?.own_row_tier?.trim();
  return own && isFigureTierKey(own) ? own : "none";
}

/**
 * The row's own error line, worded as on the preset page's "How it was checked" stage.
 * It says "on that score's own terms" only where the check ran on the published
 * figure's years and both cover the same policy. Where they do not it says so,
 * and names both sets of years. Against a published range it says whether the
 * figure is inside, with no percentage.
 * Returns null when the row has no own benchmark error to state.
 */
export function ownRowErrorLine(cred: OwnRowCredibility | null | undefined): string | null {
  if (!cred) return null;
  const tierKey = resolveOwnRowTier(cred);
  if (
    (tierKey === "out_of_sample" || tierKey === "reconstruction") &&
    typeof cred.own_row_abs_pct_error === "number"
  ) {
    const range = cred.own_row_range_billions;
    const years = comparisonYears(cred);
    const scope = scopeSentence(cred);
    const apart = [scope, yearsSentence(years)].filter(Boolean);
    if (range && typeof cred.own_row_model_billions === "number") {
      const place = rangePlace(cred.own_row_model_billions, range);
      return [`${place[0].toUpperCase()}${place.slice(1)}.`, ...apart].join(" ");
    }
    const off = `${pct(cred.own_row_abs_pct_error)} from the published score`;
    return years.same && !scope ? `${off}, on that score's own terms.` : [`${off}.`, ...apart].join(" ");
  }
  if (tierKey === "fitted") {
    return "Its number is set from an existing figure.";
  }
  return null;
}

/**
 * One-sentence tier and own-row error summary for a preset overlay caption,
 * reusing the same tier vocabulary and error wording as checkStage.
 */
export function ownRowEvidenceSentence(
  cred: OwnRowCredibility | null | undefined,
): string {
  const tierKey = resolveOwnRowTier(cred);
  if (tierKey === "none") {
    if (cred?.evidence_type?.trim() === "out_of_sample_class_distribution") {
      return "No published benchmark for this exact policy; its kind of policy has option checks.";
    }
    return "No published benchmark for this exact policy.";
  }
  const tierLabel = tierSingular(tierKey) || FIGURE_TIERS[tierKey].singular;
  const errorLine = ownRowErrorLine(cred);
  if (!errorLine) {
    return `${tierLabel}.`;
  }
  const detail = /^[A-Z]/.test(errorLine)
    ? `${errorLine[0].toLowerCase()}${errorLine.slice(1)}`
    : errorLine;
  return `${tierLabel}: ${detail}`;
}

export type CheckStage = {
  tierKey: FigureTierKey;
  badge: string | null;
  line: string | null;
  benchHref: string | null;
};

/** Content for the "How it was checked" stage on a preset page. */
export function checkStage(cred: Credibility | null | undefined): CheckStage {
  if (!cred) {
    return {
      tierKey: "none",
      badge: null,
      line: "No benchmark record.",
      benchHref: null,
    };
  }
  const tierKey = resolveOwnRowTier(cred);
  const info = FIGURE_TIERS[tierKey];
  const line = ownRowErrorLine(cred);
  const policyId = cred.own_row_policy_id?.trim() || "";
  return {
    tierKey,
    badge: info.badge,
    line,
    benchHref: policyId ? benchHref(policyId) : null,
  };
}

/** In-page links for a preset page, omitting sections not rendered on that preset. */
export function jumpLinks({
  check = null,
  countries = false,
  parts = false,
  working,
  otherEstimates,
  views,
  limitations,
}: {
  /** Which of the two sections on the published estimate the page has. */
  check?: "differ" | "checked" | null;
  countries?: boolean;
  parts?: boolean;
  working: boolean;
  otherEstimates: boolean;
  views: boolean;
  limitations: boolean;
}): JumpLink[] {
  const links: JumpLink[] = [];
  if (check === "differ") links.push({ label: "Why they differ", href: "#why-differ" });
  if (check === "checked") links.push({ label: "The check", href: "#checked" });
  links.push({ label: "Year by year", href: "#year-by-year" });
  if (countries) links.push({ label: "By country", href: "#by-country" });
  if (parts) links.push({ label: "Part by part", href: "#parts" });
  if (working) links.push({ label: "Working", href: "#working" });
  if (otherEstimates) links.push({ label: "Other estimates", href: "#other-estimates" });
  links.push({ label: "Baseline", href: "#baseline" });
  if (views) {
    links.push(
      { label: "Who pays", href: "#who-pays" },
      { label: "Economy", href: "#economy" },
      { label: "Other models", href: "#models" },
    );
  }
  if (limitations) links.push({ label: "Limitations", href: "#limitations" });
  links.push({ label: "Cite", href: "#cite" });
  return links;
}

