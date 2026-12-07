// Text and numbers for the shared score-page pieces (ScoreParts.tsx), kept out
// of the component so the sign conventions and the gap sentence can be tested.
import { money, pct } from "./format";
import { publishedWindow } from "./identity";
import { CLASS_BAND_HREF, tierSingular } from "./tiers";
import type { Credibility, ScoreResult } from "./types";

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
   * take off (or add to) the static revenue. ``-(revenue + behavioural)`` is the
   * conventional deficit for a tax policy.
   */
  behavioural: number;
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

export function yearRows(c: ScoreResult, d: ScoreResult): YearRow[] {
  return c.year_by_year.map((row, i) => {
    const dyn = d.year_by_year[i];
    // The engine books the offset with the sign of the static effect it erodes,
    // so in revenue terms the response is its negative.
    const behavioural = -row.behavioral_offset;
    const other = row.final_effect + row.revenue_effect + behavioural;
    return {
      year: row.year,
      revenue: row.revenue_effect,
      behavioural,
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
  const after = row.revenue + row.behavioural;
  return (
    `The headline score comes from the revenue engine: for FY${row.year} its revenue effect is ${money(row.revenue)} before ` +
    `the behavioral response and ${money(after)} after it (revenue terms; positive is more revenue). This table ` +
    `comes from a separate household-level calculation for ${tableYear}, with no behavioral response, and totals ` +
    `${money(tableTotal)}. Read it for who pays, not for how much.` +
    (Math.abs(after) > 0 && Math.abs(tableTotal) > 1.25 * Math.abs(after)
      ? " The table prices a full year of liability on its own base, while the fiscal year's revenue counts only the payments that arrive in it, which is most of why the two differ."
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
    const source = cred.class_label ? `, from ${cred.n_tier1_rows} pre-registered ${cred.class_label} cases` : "";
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

