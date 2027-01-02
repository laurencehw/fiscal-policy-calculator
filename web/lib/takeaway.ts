// The one plain-language sentence that opens an Explore page (site review quick
// win 6). Every number in it is already on the page: the ten-year headline,
// the "Who pays" table and the "Checked against" box. Nothing here is scored.
import { comparisonYears, otherProjection, sameYears, scopeSentence } from "./comparisonYears";
import { capitalized, money, plainDescription, possessive, spokenSource, wholeSentences, withArticle } from "./format";
import { againstTariffs, alreadyPhrase, scoredAgainst } from "./lawStatus";
import { publishedText, rangePlace } from "./publishedRange";
import type { Credibility, DistGrouping, Distribution, LawStatus, ScoreResult } from "./types";
import { publishers, tableYear } from "./whoPays";

/** "$104B", "$9.5B", "$1.2T": a rounded size with no sign, for prose. */
export function roughMoney(billions: number): string {
  const abs = Math.abs(billions);
  if (abs >= 1000) return `$${(abs / 1000).toFixed(1)}T`;
  if (abs >= 10) return `$${Math.round(abs).toLocaleString("en-US")}B`;
  return `$${abs.toFixed(1)}B`;
}

/** "$1M", "$500K", "$100K": an income floor as people say it. */
export function incomeFloor(dollars: number): string {
  if (dollars >= 1_000_000) return `$${+(dollars / 1_000_000).toFixed(1)}M`;
  return `$${Math.round(dollars / 1000)}K`;
}

/** "Cuts the deficit by about $104B a year": the headline as a yearly average. */
export function sizeClause(c: Pick<ScoreResult, "ten_year_deficit_impact" | "year_by_year">): string {
  const total = c.ten_year_deficit_impact;
  const years = c.year_by_year.length || 10;
  if (!Number.isFinite(total) || Math.abs(total) < 0.05) return "Leaves the deficit about where it is";
  const each = roughMoney(total / years);
  return total < 0 ? `Cuts the deficit by about ${each} a year` : `Adds about ${each} a year to the deficit`;
}

/** "Reduces the deficit by $899.6B over FY2026-2035.": how a page's search description opens. `against` is lawStatus.againstPhrase. */
export function effectLine(billions: number, window: string | null, against = ""): string {
  const size = money(billions).replace(/^[+-]/, "");
  const when = `${window ? ` over ${window}` : ""}${against}`;
  if (Math.abs(billions) < 0.05) return `Leaves the deficit about where it is${when}.`;
  return `${billions < 0 ? `Reduces the deficit by ${size}` : `Adds ${size} to the deficit`}${when}.`;
}

/** "Keep No Tax on Tips After 2028: adds $42.2B over ten years". */
export function proposalTitle(name: string, billions: number): string {
  if (!Number.isFinite(billions) || Math.abs(billions) < 0.05) {
    return `${name}: leaves the deficit unchanged over ten years`;
  }
  const size = money(billions).replace(/^[+-]/, "");
  const verb = billions > 0 ? "adds" : "cuts";
  return `${name}: ${verb} ${size} over ten years`;
}

/** A proposal page's search description: the effect, then as much of the policy's description as fits in 199 characters. */
export function searchDescription(effect: string, description: string): string {
  return `${effect} ${wholeSentences(plainDescription(description), 198 - effect.length)}`;
}

/** "tax filers", "families" or "households": who the "Who pays" table groups. */
export function unitWord(unit: string | undefined): string {
  if (unit === "family") return "families";
  return unit === "household" ? "households" : "tax filers";
}

/** What that table ranks by, in words. A published table's own definition is in its reading note. */
export function rankingWord(table: Pick<DistGrouping, "unit" | "engine">): string {
  if (table.engine === "published") return "income";
  return table.unit === "household" ? "household income" : "adjusted gross income";
}

/**
 * Who carries the tax change, from the income-band table: the fewest top bands
 * that hold at least three quarters of it. Null when the table is missing or
 * could not be put on the score, when bands pull in opposite directions, or when
 * the change is spread from low incomes up, since a floor near zero says nothing.
 */
export function topShare(table: DistGrouping | undefined): { share: number; floor: number } | null {
  if (!table || !table.groups.length || table.scaled_to_score === false) return null;
  if (!Number.isFinite(table.total_tax_change_billions) || Math.abs(table.total_tax_change_billions) < 0.5) return null;
  if (table.groups.some((g) => g.share_of_total < -0.02)) return null;
  const top = [...table.groups].sort((a, b) => b.floor - a.floor);
  let share = 0;
  let floor = 0;
  for (const group of top) {
    share += group.share_of_total;
    floor = group.floor;
    if (share >= 0.75) break;
  }
  if (share < 0.75 || floor < 100_000) return null;
  return { share, floor };
}

/**
 * The incidence sentence. The table is the score's own estimate for one
 * year, so the sentence names that year and speaks of "the added tax", and the
 * share can never be read as a share of the ten-year figure (outside review,
 * 12 Dec 2026, task 05). Income floors are in the dollars of the year behind the
 * split. An approximate method says so, and a published split says whose it is.
 */
export function whoClause(dist: Pick<Distribution, "groupings" | "sources"> | undefined): string {
  const table = dist?.groupings.jct_dollar;
  const top = topShare(table);
  if (!table || !top) return "";
  const amount = top.share >= 0.95 ? "nearly all" : `about ${Math.round(top.share * 100)}%`;
  const outcome = table.total_tax_change_billions > 0 ? `pay ${amount} of the added tax` : `get ${amount} of the tax cut`;
  const when =
    table.year_basis === "first_full_year"
      ? ", its first full year,"
      : table.year_basis === "phasing_in"
        ? ", when the phase-in has gone furthest,"
        : ",";
  // Incomes of the table's own year need no word on their dollars.
  const dollars = table.income_year && table.income_year !== table.year ? ` (in ${table.income_year} dollars)` : "";
  const split = {
    microsim: "",
    score: "",
    synthetic: " The split is approximate.",
    published: ` The split is from ${publishers(dist?.sources)}.`,
  }[table.engine];
  return (
    `In ${tableYear(table)}${when} ${unitWord(table.unit)} with ${rankingWord(table)} of at least ` +
    `${incomeFloor(top.floor)}${dollars} would ${outcome}.${split}`
  );
}

/**
 * "The calculator estimates an $899.6B reduction in federal deficits over FY2026-2035."
 * A tariff score ends with what it is measured against, since that is not the CBO baseline.
 */
export function leadClause(
  c: Pick<ScoreResult, "ten_year_deficit_impact" | "budget_window">,
  measured: string | null = null,
): string {
  const total = c.ten_year_deficit_impact;
  const window = c.budget_window.trim().replace(/[\u2013\u2014]/g, "-");
  const against = measured ? `, measured against ${measured}` : "";
  if (!Number.isFinite(total) || Math.abs(total) < 0.05) {
    return `The calculator estimates that this would leave federal deficits about where they are over ${window}${against}.`;
  }
  const size = money(total).replace(/^[+-]/, "");
  return total < 0
    ? `The calculator estimates ${withArticle(size)} reduction in federal deficits over ${window}${against}.`
    : `The calculator estimates that this would add ${size} to federal deficits over ${window}${against}.`;
}

/** How well this calculator does on policies like this one, in words. */
export function checkClause(
  cred: Credibility | null,
  isPublished = true,
  /** `baseline` is the CBO projection behind the page's figure, null when it is measured against something else. */
  page?: { point: number; window: string; baseline?: string | null },
  /** Who published the score, as the index names them. */
  source?: string | null,
  /** When true, avoids positional words like "below" so the text stands alone in link previews. */
  standalone = false,
): string {
  if (!cred) return "There is no published score on file to check it against.";
  const whose = source ? possessive(spokenSource(source)) : "the";
  const err = cred.own_row_abs_pct_error;
  // A gap against a figure nobody published says nothing, so an unpublished one counts as no score.
  const published = isPublished ? cred.own_row_official_billions : null;
  if (cred.own_row_tier === "fitted" && published !== null) {
    return `The calculator's amount here was set from an existing figure, so how close it comes to ${whose} published score of ${money(published)} says nothing about accuracy.`;
  }
  if (published !== null && cred.own_row_range_billions) {
    const range = cred.own_row_range_billions;
    const run = cred.own_row_model_billions ?? page?.point ?? published;
    const apart = page !== undefined && Math.abs(page.point - run) > 0.005 * Math.abs(run);
    const place = rangePlace(run, range, `${whose} published range of ${publishedText(published, range)}`);
    return apart ? `In its check, the calculator gives ${money(run)}, which is ${place}.` : `This calculator's figure is ${place}.`;
  }
  if (err !== null && published !== null && cred.own_row_tier) {
    const off = Math.round(err);
    // A published figure for a slightly different policy is not on the same terms, whatever its years.
    const scope = scopeSentence(cred);
    const apart = scope ? ` ${scope}` : "";
    // The check's run and the headline can differ in their years or terms, and then the two figures
    // a reader can divide disagree with the checked gap. Say both (6 Dec 2026 review, finding 1.2),
    // and name the run's years where the published estimate covers others.
    if (page && published !== 0) {
      const years = comparisonYears(cred);
      const pageOff = Math.round((Math.abs(page.point - published) / Math.abs(published)) * 100);
      const elsewhere = [years.published, years.run].some((w) => w !== "" && !sameYears(w, page.window));
      const older = otherProjection(cred, page.baseline);
      if (pageOff !== off) {
        const lead = `${capitalized(whose)} published score is ${money(published)}.`;
        const own = off < 1 ? "within 1% of it" : `about ${off}% from it`;
        const below = pageOff < 1 ? "within 1% of it" : `${pageOff}% from it`;
        const subject = standalone ? "the calculator's figure" : "the figure below";
        // The same ten years, so what differs is the projection each figure starts from.
        if (!elsewhere && older) {
          return `${lead} Run on CBO's ${older} projection, the calculator is ${own}; ${subject}, on the ${page.baseline} one, is ${below}.`;
        }
        const ownTerms = !elsewhere || (years.same === false && sameYears(years.run, page.window));
        const here = ownTerms ? "on this page's own terms" : `on ${page.window}`;
        const terms = scope
          ? `Run for ${years.same ? `its years (${years.published})` : `${years.run} rather than its ${years.published}`}`
          : `Run on its terms${years.same ? ` (${years.published})` : `, but for ${years.run} rather than ${years.published}`}`;
        const check = `${years.same === null ? "In its check" : terms}, the calculator is ${own}`;
        return `${lead} ${check}; ${subject}, ${here}, is ${below}.${apart}`;
      }
    }
    if (off < 1) return `This calculator's figure is within 1% of ${whose} published score of ${money(published)}.${apart}`;
    const tail = off > 50 ? ", a large miss, so read it as illustrative" : "";
    return `This calculator's figure is about ${off}% off ${whose} published score of ${money(published)}${tail}.${apart}`;
  }
  if (cred.mean_abs_pct_error !== null && cred.n_tier1_rows > 0 && cred.class_label) {
    return (
      `On policies like this (${pluralClass(cred.class_label)}), this calculator has missed published scores ` +
      `by about ${Math.round(cred.mean_abs_pct_error)}% on average.`
    );
  }
  return "There is no published score on file to check it against.";
}

/**
 * The words a reader sees for each kind of policy among the option checks, by its
 * exported label. The calculator's own sentences use the same words
 * (POLICY_CLASS_WORDS in fiscal_model/validation/policy_classes.py), and
 * tests/test_empirical_bands.py compares the two lists.
 */
const CLASS_WORDS: Record<string, string> = {
  "ordinary rate change": "income tax rate changes",
  "AGI-inclusive surtax": "income surtaxes",
  "capital gains": "capital gains changes",
  corporate: "corporate rate changes",
  payroll: "payroll tax changes",
  "tax expenditure": "changes to deductions and exclusions",
  "enacted-law spending": "spending laws",
  "discretionary spending": "discretionary spending changes",
  "carbon tax": "carbon taxes",
};

export function pluralClass(label: string): string {
  return CLASS_WORDS[label] ?? label;
}

/**
 * For a preset built on pre-2025 law, the takeaway leads with today's answer,
 * which the box below the title shows in full.
 */
export function currentLawClause(status: LawStatus | null | undefined, figure: number | null): string {
  const answer = status?.current_law;
  if (!status?.pre_2025_law || !answer) return "";
  if (answer.kind === "already_law") return `This is ${alreadyPhrase(status)}, so against today's baseline it changes nothing.`;
  if (figure === null) {
    if (againstTariffs(status)) return "The calculator does not score this against today's tariffs.";
    return answer.already_ended_billions === null
      ? "The calculator does not score this against today's law."
      : "Part of this is already law under P.L. 119-21, and the rest is not scored against today's baseline.";
  }
  const size = `about ${roughMoney(figure)}`;
  return `Against today's baseline, which includes P.L. 119-21, it ${figure < 0 ? `cuts the deficit by ${size}` : `adds ${size} to the deficit`} over ten years.`;
}

/** The sentence an Explore page opens with, or its standalone variant for social cards. */
export function takeaway({
  c,
  dist,
  status,
  currentLaw,
  isPublished = true,
  source,
  standalone = false,
}: {
  c: ScoreResult;
  /** False when no document prints the preset's comparison figure (index cbo_published). */
  isPublished?: boolean;
  /** Who published that figure (index cbo_source). */
  source?: string | null;
  dist?: Distribution;
  status?: LawStatus | null;
  currentLaw?: number | null;
  /** When true, says "the calculator's figure" instead of "the figure below" so previews stand alone. */
  standalone?: boolean;
}): string {
  const law = currentLawClause(status, currentLaw ?? null);
  if (law) {
    const figures = standalone ? "The calculator's figures" : "The figures below";
    return `${law} ${figures} measure it against ${scoredAgainst(status)}.`;
  }
  // The ten-year figure first, in the words and precision the copyable sentence uses;
  // the incidence illustration second, on its own denominator; the check last.
  const who = whoClause(dist);
  const page = {
    point: c.ten_year_deficit_impact,
    window: c.budget_window,
    baseline: scoredAgainst(status) ? null : c.baseline_vintage,
  };
  const parts = [leadClause(c, status?.scored_against), who, checkClause(c.credibility, isPublished, page, source, standalone)];
  return parts.filter(Boolean).join(" ");
}

/** Standalone share description for Open Graph and Twitter previews, with no positional "below" or "above". */
export function shareTakeaway(args: Omit<Parameters<typeof takeaway>[0], "standalone">): string {
  return takeaway({ ...args, standalone: true });
}
