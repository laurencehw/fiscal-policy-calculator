// Which ten years a published figure covers, and which ten the check behind it
// ran the calculator on. Many published estimates are older than the ten years
// the calculator scores, so a page says that the two were compared on the same
// years only where the export shows that they were. A check also keeps the CBO
// projection it was made on when the site moves to a newer one. And a few
// published figures cover a policy that is not quite the one scored, which a
// page has to say before it calls the two a match. No React or Node imports, so
// node:test can exercise it directly.

type WithYears = {
  /** The years the published figure covers, sometimes with a note on its baseline after a comma. */
  own_row_window?: string | null;
  /** The years the check ran the calculator on; absent in exports before 23 Dec 2026. */
  own_row_scored_window?: string | null;
  /** The CBO projection that run starts from, "February 2026"; absent in exports before 27 Dec 2026. */
  own_row_scored_baseline?: string | null;
};

type WithScope = {
  /** How the policy behind the published figure differs from the one scored; absent in exports before 27 Dec 2026. */
  own_row_scope_differs?: string | null;
};

export type ComparisonYears = {
  /** The published figure's years, without the note on its baseline; "" when not recorded. */
  published: string;
  /** The years the check ran the calculator on; "" when not recorded. */
  run: string;
  /** Whether both cover the same years; null when either is not recorded. */
  same: boolean | null;
};

/**
 * Years as a reader sees them: "CY2027-2036" in the data reads "calendar 2027-2036".
 * Fiscal years keep the "FY" that every page uses for the calculator's own years.
 */
export function yearsText(window: string | null | undefined): string {
  return (window ?? "").replace(/\bCY(?=\d{4})/g, "calendar ");
}

/**
 * The window of the published figure, from the scorecard's transcription, so a
 * Treasury FY2025-2034 figure is not read as being on the page's FY2026-2035.
 * Empty when nothing usable is recorded ("unstated" says nothing a reader can use).
 */
export function publishedWindow(cred: WithYears | null | undefined): string {
  const text = cred?.own_row_window?.trim() ?? "";
  if (!text || /^unstated$/i.test(text)) return "";
  return yearsText(text);
}

/** "FY2027–2036" and "CY2027-2036" both read "2027-2036": fiscal and calendar years of one span count as the same. */
function span(window: string): string {
  return window
    .split(",")[0]
    .replace(/\s+/g, "")
    .replace(/[–—]/g, "-")
    .toUpperCase()
    .replace(/^(FY|CY|CALENDAR)/, "");
}

/** Whether two windows cover the same years, whatever each says about its baseline. */
export function sameYears(a: string, b: string): boolean {
  return span(a) === span(b);
}

export function comparisonYears(cred: WithYears | null | undefined): ComparisonYears {
  const published = publishedWindow(cred).split(",")[0].trim();
  const run = yearsText(cred?.own_row_scored_window?.trim());
  return { published, run, same: published && run ? sameYears(published, run) : null };
}

/** The sentence that names both sets of years, or "" when they match or are not both recorded. */
export function yearsSentence(years: ComparisonYears): string {
  return years.same === false
    ? `The published figure covers ${years.published}, and the calculator was run on ${years.run}.`
    : "";
}

/** How the two policies differ, in the record's own words, or "" when it names no difference. */
export function scopeDiffers(cred: WithScope | null | undefined): string {
  return cred?.own_row_scope_differs?.trim() ?? "";
}

/** The same in one short sentence, for a line with no room for the record's words. */
export function scopeSentence(cred: WithScope | null | undefined): string {
  return scopeDiffers(cred) ? "The two do not cover exactly the same policy." : "";
}

/**
 * The terms the check ran the calculator on: the published estimate's own, with
 * the run's years ("FY2026-2035, against an extended-TCJA baseline"). Some documents
 * print "2026-2035" and do not say whether the years are fiscal or calendar ones, and the
 * run's years do. Empty when not recorded.
 */
export function termsOfRun(cred: WithYears | null | undefined): string {
  const { published, run } = comparisonYears(cred);
  return run ? `${run}${publishedWindow(cred).slice(published.length)}` : "";
}

/**
 * The CBO projection the check ran on when it is another one than the page's
 * ("February 2024"); "" when both are the same or either is not recorded. Pass
 * null for a page whose score is not measured against CBO's baseline.
 */
export function otherProjection(cred: WithYears | null | undefined, pageBaseline: string | null | undefined): string {
  const run = cred?.own_row_scored_baseline?.trim() ?? "";
  const page = pageBaseline?.trim() ?? "";
  return run && page && run !== page ? run : "";
}
