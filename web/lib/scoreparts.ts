// Text and numbers for the shared score-page pieces (ScoreParts.tsx), kept out
// of the component so the sign conventions and the gap sentence can be tested.
import { money, pct } from "./format";
import { publishedWindow } from "./identity";
import { pluralClass } from "./takeaway";
import { CLASS_BAND_HREF, FIGURE_TIERS, benchHref, isFigureTierKey, tierSingular, type FigureTierKey } from "./tiers";
import type { Credibility, PresetInfo, ScoreResult } from "./types";

/**
 * One row of the year table, every column in the deficit convention
 * (positive adds to the deficit), so that
 * ``conventional + macro + debt service = dynamic`` reads straight across.
 *
 * ``dynamic_feedback`` arrives in the revenue convention (positive is more
 * revenue), which is why it is negated here: a recession that costs revenue
 * shows as a positive, deficit-increasing number beside the conventional score.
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
   * convention: outlays for a spending policy, or a module that reports only its
   * total. Zero for a tax policy.
   */
  other: number;
  conventional: number;
  macro: number;
  debtService: number | null;
  dynamic: number | null;
};

export function yearRows(c: Pick<ScoreResult, "year_by_year">, d: Pick<ScoreResult, "year_by_year">): YearRow[] {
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
      other: Math.abs(other) < 1e-6 ? 0 : other,
      conventional: row.final_effect,
      macro: -(dyn?.dynamic_feedback ?? 0),
      debtService: dyn?.debt_service ?? null,
      dynamic: dyn?.dynamic_effect ?? null,
    };
  });
}

/** Whether any year has a conventional deficit beyond the revenue columns. */
export function hasOther(rows: YearRow[]): boolean {
  return rows.some((row) => row.other !== 0);
}

/**
 * Why the first-year Who pays total differs from the headline's first year.
 * The two come from different engines: the headline from the revenue engine
 * (fiscal year, with a behavioral response), Who pays from the return-level
 * microsimulation or bracket method (calendar year, static).
 */
export function whoPaysReconciliation(row: YearRow | undefined, tableYear: number, tableTotal: number): string {
  if (!row) return "";
  const after = row.revenue + row.behavioral;
  return (
    `The headline score comes from the revenue engine. For FY${row.year}, its revenue effect is ${money(row.revenue)} before ` +
    `the behavioral response and ${money(after)} after it (in revenue terms, positive means more revenue). This table ` +
    `comes from a separate household-level calculation for ${tableYear}, with no behavioral response, and totals ` +
    `${money(tableTotal)}. Read it for who pays, not for how much.` +
    (Math.abs(after) > 0 && Math.abs(tableTotal) > 1.25 * Math.abs(after)
      ? " The table prices a full year of liability on its own base, while fiscal-year revenue counts only the payments that arrive during the year. That accounts for most of the gap."
      : "")
  );
}

/** Gap that a reader would compute from the two figures on the page. */
export function displayedGapPct(point: number, published: number): number {
  return (Math.abs(point - published) / Math.abs(published)) * 100;
}

/**
 * The "Checked against" sentence. The scorecard's error is measured on the
 * published estimate's own window and terms, which can differ from the page's
 * figure (the corporate-28% row is scored on FY2025-2034, the page on
 * FY2026-2035). When the two gaps disagree by more than half a point, say which
 * figure the error belongs to rather than attach it to "this estimate".
 */
export function checkedSentence(cred: Credibility, point: number, window: string): string {
  const published = cred.own_row_official_billions;
  if (published === null) return "No published score for this exact policy is on file.";
  const tierText = tierSingular(cred.own_row_tier) || cred.own_row_tier_label;
  const tier = tierText ? ` (${tierText.toLowerCase()})` : "";
  const err = cred.own_row_abs_pct_error;
  if (err === null) return `Published score ${money(published)}${tier}.`;
  const shown = displayedGapPct(point, published);
  if (Math.abs(shown - err) <= 0.5) {
    return `Published score ${money(published)}; this estimate is ${pct(err)} away${tier}.`;
  }
  const model = cred.own_row_model_billions;
  const ownWindow = publishedWindow(cred);
  const terms = ownWindow ? `own window (${ownWindow}) and terms` : "own window and terms";
  const run = model == null ? `The model run on the published estimate's ${terms}` : `The model run on the published estimate's ${terms}, ${money(model)},`;
  return (
    `Published score ${money(published)}${tier}. ${run} is ${pct(err)} away from it. ` +
    `The figure above is scored on ${window} against this site's baseline, so it sits ${pct(shown)} from the published number.`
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
  const tail = dash >= 0 ? raw.slice(dash + 1).trim() : "";
  if (!tail) return "";
  return tail[0].toUpperCase() + tail.slice(1);
}

export type BandLine =
  | { kind: "range"; text: string }
  | { kind: "withheld"; text: string; linkText: string; href: string }
  | null;

/**
 * The error-range line in the Checked box: either the class error range when
 * shown, or the withheld reason with a link to that class's rows on /audit.
 * Returns null when no range is shown and no class was withheld (including
 * exports predating withheld_class).
 */
export function bandLine(cred: Credibility): BandLine {
  if (cred.uncertainty_low !== null && cred.uncertainty_high !== null) {
    const source = cred.class_label ? `, from ${cred.n_tier1_rows} option checks on ${pluralClass(cred.class_label)}` : "";
    return {
      kind: "range",
      text: `Typical error for this kind of policy: ${money(cred.uncertainty_low)} to ${money(cred.uncertainty_high)}${source}. This is how far the calculator has missed on similar policies, not a statistical interval.`,
    };
  }
  if (cred.withheld_class && cred.no_band_reason) {
    const raw = cred.no_band_reason.trim().replace(/\.+$/, "");
    const rows = cred.withheld_class_rows ?? 0;
    const label = cred.withheld_class_label ?? cred.withheld_class;
    const rowWord = rows === 1 ? "row" : "rows";
    return {
      kind: "withheld",
      text: `No error range: ${raw}.`,
      linkText: `See the ${rows} ${label} ${rowWord}`,
      href: CLASS_BAND_HREF,
    };
  }
  return null;
}

export type PublishedScore = {
  source: string;
  billions: number;
  window: string | null;
  date: string | null;
};

export type PublishedStage =
  | { kind: "published"; figure: string; date: string | null; windowLine: string | null }
  | { kind: "unpublished"; line: string }
  | { kind: "none"; line: string };

export function normalizeWindow(window: string): string {
  return window.trim().replace(/\s+/g, "").replace(/[\u2013\u2014]/g, "-").toUpperCase();
}

/** Named published score on file for a preset, or null when absent or unpublished. */
export function publishedScore(
  info: Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_source" | "cbo_date"> | null | undefined,
  cred: Credibility | null | undefined,
): PublishedScore | null {
  if (!info || !info.cbo_published || typeof info.cbo_score !== "number") return null;
  const source = info.cbo_source?.trim() ?? "";
  if (!source) return null;
  const pubWin = publishedWindow(cred);
  return {
    source,
    billions: info.cbo_score,
    window: pubWin || null,
    date: info.cbo_date?.trim() || null,
  };
}

/** Content for the "Published score" stage on a preset page. */
export function publishedStage(
  info: Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_source" | "cbo_date"> | null | undefined,
  cred: Credibility | null | undefined,
  budgetWindow: string,
): PublishedStage {
  const pub = publishedScore(info, cred);
  if (pub) {
    const windowLine =
      pub.window && normalizeWindow(pub.window) !== normalizeWindow(budgetWindow)
        ? `Published for ${pub.window}. The calculator's figure is for ${budgetWindow}.`
        : null;
    return {
      kind: "published",
      figure: money(pub.billions),
      date: pub.date,
      windowLine,
    };
  }
  if (info && typeof info.cbo_score === "number" && !info.cbo_published) {
    return {
      kind: "unpublished",
      line: "None. The comparison figure on file is not a published estimate.",
    };
  }
  return {
    kind: "none",
    line: "None for this exact policy.",
  };
}

export type OwnRowCredibility = {
  own_row_tier: string | null;
  own_row_tier_label?: string | null;
  own_row_abs_pct_error: number | null;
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
 * Returns null when the row has no own benchmark error to state.
 */
export function ownRowErrorLine(
  cred: Pick<OwnRowCredibility, "own_row_tier" | "own_row_abs_pct_error"> | null | undefined,
): string | null {
  if (!cred) return null;
  const tierKey = resolveOwnRowTier(cred);
  if (
    (tierKey === "out_of_sample" || tierKey === "reconstruction") &&
    typeof cred.own_row_abs_pct_error === "number"
  ) {
    return `${pct(cred.own_row_abs_pct_error)} from the published score, on that score's own terms.`;
  }
  if (tierKey === "fitted") {
    return "Agrees with its target by construction.";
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
  singular: string | null;
  line: string | null;
  benchHref: string | null;
};

/** Content for the "How it was checked" stage on a preset page. */
export function checkStage(cred: Credibility | null | undefined): CheckStage {
  if (!cred) {
    return {
      tierKey: "none",
      badge: null,
      singular: null,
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
    singular: info.singular,
    line,
    benchHref: policyId ? benchHref(policyId) : null,
  };
}

export type JumpLink = { label: string; href: string };

/** In-page links for a preset page, omitting sections not rendered on that preset. */
export function jumpLinks({
  working,
  otherEstimates,
  views,
  limitations,
}: {
  working: boolean;
  otherEstimates: boolean;
  views: boolean;
  limitations: boolean;
}): JumpLink[] {
  const links: JumpLink[] = [{ label: "Year by year", href: "#year-by-year" }];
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

