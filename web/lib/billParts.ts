/**
 * Bills with several parts.
 *
 * Some have a page for each part. One such page shows a single side of a bill, so it points to the
 * other side, says what the two come to together, and links to both in Build. Others have one page
 * for all of it, which shows what each part comes to.
 */
import { inWords } from "./crossCheck";
import { capitalized, listOf, money, possessive, spokenSource } from "./format";
import { longDate } from "./share";
import type { BillPartsView, BuildRow } from "./types";

export interface BillPart {
  id: string;
  /** The part in a word or two, as in "The surtax has a page of its own". */
  name: string;
}

export interface SplitBill {
  name: string;
  parts: readonly [BillPart, BillPart];
}

export const SPLIT_BILLS: readonly SplitBill[] = [
  {
    name: "Working Americans' Tax Cut Act",
    parts: [
      { id: "working-americans-tax-cut", name: "tax cut" },
      { id: "working-americans-surtax", name: "surtax" },
    ],
  },
];

export interface OtherPart {
  name: string;
  href: string;
  /** What the parts come to, by the calculator and by the published scores beside them. */
  total: string | null;
  /** Build with both parts chosen. */
  togetherHref: string;
}

/**
 * The other part of the bill that a page belongs to, or null for a page that stands alone.
 *
 * ``rows`` is Build's list, which has the published scores. ``score`` gives the calculator's own
 * ten-year figure of a page.
 */
export function otherPart(
  id: string,
  rows: readonly Pick<BuildRow, "build_id" | "score" | "source">[],
  score: (id: string) => number | null,
): OtherPart | null {
  const bill = SPLIT_BILLS.find(({ parts }) => parts.some((part) => part.id === id));
  if (!bill) return null;
  const other = bill.parts[0].id === id ? bill.parts[1] : bill.parts[0];
  return {
    name: other.name,
    href: `/explore/${other.id}`,
    total: together(bill, rows, score),
    togetherHref: `/build?policies=${bill.parts.map((part) => part.id).join(",")}`,
  };
}

/** One sentence, or null unless one organization has published a score of each part. */
function together(
  { parts }: SplitBill,
  rows: Parameters<typeof otherPart>[1],
  score: Parameters<typeof otherPart>[2],
): string | null {
  const mine = parts.map((part) => score(part.id));
  const published = parts.map((part) => rows.find((row) => row.build_id === part.id));
  const [first, second] = published;
  if (!first || !second || first.source !== second.source) return null;
  if (mine[0] === null || mine[1] === null) return null;
  return (
    `Together the two parts come to ${money(mine[0] + mine[1])} by my scores and ` +
    `${money(first.score + second.score)} by ${first.source}'s.`
  );
}

/** What the table of parts shows, in a sentence. */
export function partsIntro({ sources }: BillPartsView): string {
  if (!sources.length) return "The ten-year score, part by part.";
  const names = listOf(sources.map((source) => spokenSource(source.name)));
  return `The ten-year score, part by part, beside what ${names} ${sources.length === 1 ? "has" : "have"} for the same parts.`;
}

/** One column of amounts: its heading, the page it links to, one amount a row, and their sum. */
export interface PartsColumn {
  name: string;
  /** The years it covers, or null where every column covers the page's own. */
  years: string | null;
  href: string | null;
  amounts: number[];
  total: number;
}

/**
 * The columns of the table. A source that covers other years than the page has the calculator's
 * amounts for its own years in front of it.
 */
export function partsColumns({ rows, sources, years }: BillPartsView): PartsColumn[] {
  const others = sources.some((source) => source.years !== years);
  const column = (name: string, over: string, href: string | null, amounts: number[]): PartsColumn => ({
    name,
    years: others ? over.replace("-", "–") : null,
    href,
    amounts,
    total: amounts.reduce((sum, amount) => sum + amount, 0),
  });
  return [
    column("Calculator", years, null, rows.map((row) => row.ten_year)),
    ...sources.flatMap((source, i) => {
      const mine = rows.map((row) => row.same_years[i]).filter((amount) => amount !== null);
      const theirs = column(source.name, source.years, source.url, rows.map((row) => row.published[i]));
      return mine.length ? [column("Calculator", source.years, null, mine), theirs] : [theirs];
    }),
  ];
}

/** The day of each source, its years if they are not the page's, and the calculator's own note. */
export function partsNote({ sources, years, whole, note }: BillPartsView): string {
  const dated = sources.map((source) => {
    const said = `${capitalized(possessive(spokenSource(source.name)))} figures are from ${longDate(source.date)}`;
    if (source.years === years) return `${said}.`;
    const [from, to] = source.years.split("-").map(Number);
    const covers = `${said} and cover ${from} to ${to}.`;
    if (source.starts === null) return covers;
    return (
      `${covers} There the ${whole} starts in ${source.starts}, so those years hold ` +
      `${inWords(to - source.starts + 1)} years of costs. The column in front of them has ` +
      "my amounts for the same years, on the CBO projection they were measured against."
    );
  });
  return [...dated, "Plus adds to the deficit.", note].join(" ");
}
