// The sentences around a "Who pays" table: what its total is, how the split was
// made, and how to read the columns. The engine sends the figures and the notes
// (fiscal_model/distribution_table.py). Nothing here is scored.
import { money, pct } from "./format";
import type { DistGrouping, Distribution, DistributionTest, DistSource } from "./types";

export type GroupingKey = "quintile" | "decile" | "jct_dollar";

const REASONS: Record<string, string> = {
  not_a_tax_policy:
    "I cannot yet split this kind of proposal by income, so there is no table here. Social Security benefits, drug prices and clean-energy credits are examples.",
  not_representable:
    "I cannot yet split this kind of proposal by income. Estate tax, tariffs, carbon taxes, international taxes and enforcement are examples. A table of zeros would look as if nobody pays, so I do not show one.",
};

/** Whether there is a table by income group to show. */
export function hasTable(dist: Pick<Distribution, "available" | "groupings">): boolean {
  return dist.available && Object.values(dist.groupings).some(Boolean);
}

/** Why a page has no table. The engine's own notes, where it sends any, are the better answer. */
export function noTableReason(dist?: Pick<Distribution, "reason" | "notes"> | null): string {
  if (dist?.notes?.length) return dist.notes.join(" ");
  return REASONS[dist?.reason ?? ""] ?? "There is no table by income group for this policy.";
}

/** What a table counts: tax returns, or families where its source counts those. */
export function unitWords(g: Pick<DistGrouping, "unit">): { one: string; many: string } {
  return g.unit === "family" ? { one: "family", many: "Families" } : { one: "return", many: "Tax returns" };
}

/** Who published a split, for the middle of a sentence: "the Joint Committee on Taxation". An office is left out. */
export function publishers(sources: readonly DistSource[] = []): string {
  return [...new Set(sources.map((source) => `the ${source.publisher.split(",")[0]}`))].join(" and ");
}

/** Whether the table can say how many returns pay more or less. */
export function countsShown(g: DistGrouping): boolean {
  return g.counts_measured !== false && g.pct_with_increase !== null;
}

const YEAR_WORDS = {
  first_year: "the first year the proposal applies",
  first_full_year: "the proposal's first full year",
  phasing_in: "when the phase-in has gone furthest",
} as const;

/** A first cutoff below this many dollars gets a sentence that says why it is so low. */
const LOW_CUTOFF = 5000;

/** Groups moving against the total by less than this share of it are rounding. */
const OPPOSITE_WAYS_SHARE = 0.005;

/** The year of the survey behind the file of families. A table's incomes are raised from there. */
const SURVEY_YEAR = 2023;

/** The year of the incomes behind the split. Older payloads do not carry it. */
function incomeYear(g: DistGrouping): number {
  return g.income_year ?? (g.engine === "microsim" ? SURVEY_YEAR : 2022);
}

/**
 * What the total is. The table is the score's own estimate for one year,
 * so the sentence says which year, and that its shares are not of the ten-year
 * figure (outside review, 12 Dec 2026, task 05).
 */
export function totalCaption(g: DistGrouping): string {
  if (g.scaled_to_score && g.year_basis) {
    return (
      `This total is the score's estimate for ${tableYear(g)}, ${YEAR_WORDS[g.year_basis]}, before any change in behavior. ` +
      (g.tax_year ? "Part of that money reaches the Treasury in the next fiscal year. " : "") +
      "Shares are of that one year, not of the ten-year figure."
    );
  }
  if (g.scaled_to_score === false) {
    const against = g.groups.reduce((sum, row) => sum + Math.min(0, row.share_of_total), 0);
    const why =
      against < -OPPOSITE_WAYS_SHARE
        ? "some groups pay more while others pay less"
        : "the score does not move the same way";
    return (
      `This table is not scaled to the score, because ${why}. Its dollars are at ${incomeYear(g)} incomes, ` +
      "and its shares are of one year, not of the ten-year figure."
    );
  }
  return "Shares are of this table's own one-year total, not of the ten-year figure.";
}

/** The year of a table: "tax year 2026", or "FY2026" where the score is worked out by fiscal year. */
export function tableYear(g: Pick<DistGrouping, "year" | "tax_year">): string {
  return g.tax_year ? `tax year ${g.year}` : `FY${g.year}`;
}

/** How the split was made, ending with the engine's notes for this proposal. */
export function methodText(g: DistGrouping, notes: readonly string[] = []): string {
  // The notes on a published table say whose it is and what was done to it.
  if (g.engine === "published") return notes.join(" ");
  if (g.engine === "score") {
    return ["The score adds up families one by one, so this table is the score itself, split by income.", ...notes].join(" ");
  }
  const microsim = g.engine === "microsim";
  const year = incomeYear(g);
  const parts = [
    microsim
      ? `The split comes from a separate calculation on a file of families, built from Census survey data for ${SURVEY_YEAR} and adjusted to match IRS totals. It includes families who file no tax return.`
      : `This table is approximate. It splits the total across IRS income classes for ${year} instead of calculating each return, so read it for the pattern.`,
  ];
  if (microsim && year > SURVEY_YEAR) {
    parts.push(`I raise their incomes to ${year} with the Congressional Budget Office's projection and use the tax law of ${year}.`);
  }
  if (g.scaled_to_score && typeof g.own_total_billions === "number") {
    parts.push(
      `On its own, ${microsim ? "that calculation" : `at ${year} incomes, this method`} gives ${money(g.own_total_billions)}. ` +
        "I scale every group by the same factor so the table adds up to the score.",
    );
  }
  parts.push(...notes);
  if (!countsShown(g) && !microsim) {
    parts.push("This method does not count how many returns pay more, so I do not show that column.");
  }
  return parts.join(" ");
}

/** The income boundaries between groups, as "$18K, $39K, $70K and $120K". */
export function cutoffs(g: Pick<DistGrouping, "groups">): string {
  const cuts = g.groups.slice(1).map(({ floor }) => {
    if (floor >= 1_000_000) return `$${(floor / 1_000_000).toFixed(1)}M`;
    return floor >= 1000 ? `$${Math.round(floor / 1000)}K` : `$${Math.round(floor)}`;
  });
  return cuts.length < 2 ? cuts.join("") : `${cuts.slice(0, -1).join(", ")} and ${cuts[cuts.length - 1]}`;
}

/** What a published table and my own split put on some of its groups together, in percent of the tax. */
export function groupsTogether(
  test: Pick<DistributionTest, "groups"> | undefined,
  names: readonly string[],
): { published: number; calculated: number } | null {
  const rows = (test?.groups ?? []).filter((row) => names.includes(row.group));
  if (rows.length !== names.length) return null;
  return {
    published: rows.reduce((sum, row) => sum + row.published_pct, 0),
    calculated: rows.reduce((sum, row) => sum + row.calculated_pct, 0),
  };
}

/** A percentage, or "n/a" for a group that has none because its combined income is below zero. */
export function shareOrNone(value: number | null, digits = 1): string {
  return value === null ? "n/a" : pct(value, digits);
}

/** How to read the columns: who is in a group, and what each figure divides by. */
export function readingText(g: DistGrouping, key: GroupingKey): string {
  if (g.reading) return `${g.reading} A plus sign means the group pays more tax.`;
  const dollars = `in ${incomeYear(g)} dollars`;
  const { one, many } = unitWords(g);
  const groups =
    key !== "jct_dollar" && g.equal_count
      ? `Each group holds ${key === "decile" ? "a tenth" : "a fifth"} of ${many.toLowerCase()}, ranked by adjusted gross income, with cutoffs at ${cutoffs(g)} ${dollars}.`
      : `Groups are fixed ranges of adjusted gross income ${dollars}, so they hold different numbers of ${many.toLowerCase()}.`;
  // The notes of a table made from the score's own families already say this.
  const lowCut = key !== "jct_dollar" && g.equal_count && g.engine !== "score" && g.groups[1].floor < LOW_CUTOFF;
  const why = lowCut
    ? " The first cutoff is that low because many families have little or no income that counts for tax. About half of them get Social Security."
    : "";
  const rates = g.groups.some((row) => row.baseline_etr !== null && row.new_etr !== null);
  const below = rates && g.groups.some((row) => row.baseline_etr === null);
  return (
    `${groups}${why} The average counts every ${one} in the group, including those whose tax does not change. ` +
    "A plus sign means the group pays more tax." +
    (rates
      ? " Tax rates are income tax as a share of adjusted gross income, with this change added in the last column."
      : "") +
    (below ? " Business losses take the lowest group's combined income below zero, so it has no rate." : "")
  );
}
