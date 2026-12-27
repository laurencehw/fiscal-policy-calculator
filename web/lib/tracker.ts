// The Bill tracker's words: a bill's number and status, and CBO's amounts as printed on the page.
import { longDate } from "./share";
import type { TrackerCongress, TrackerRow } from "./types";

/** Every status the export can give (bill_tracker/ingestor.py, BILL_STATUSES, and "lapsed"), in the order a bill moves. */
export const STATUS: Record<string, string> = {
  introduced: "Introduced",
  committee: "In committee",
  reported: "Approved in committee",
  calendar: "On the Senate calendar",
  passed_house: "Passed House",
  passed_senate: "Passed Senate",
  passed_both: "Passed both chambers",
  president: "With the President",
  enacted: "Enacted",
  vetoed: "Vetoed",
  lapsed: "Lapsed",
};

const BILL_TYPE: Record<string, string> = { hr: "H.R.", s: "S.", hjres: "H.J.Res.", sjres: "S.J.Res." };

export function billNumber(row: Pick<TrackerRow, "type" | "number">): string {
  return `${BILL_TYPE[row.type] ?? row.type.toUpperCase()} ${row.number}`;
}

/** CBO's millions in the unit a reader would use: "$3,394B", "$12.8B", "$66B", "$117M". */
export function dollars(millions: number): string {
  const size = Math.abs(millions);
  if (size < 1000) return `$${size.toLocaleString("en-US")}M`;
  const billions = (size / 1000).toLocaleString("en-US", { maximumFractionDigits: size < 100_000 ? 1 : 0 });
  return `$${billions}B`;
}

/** The effect on the deficit with its sign. CBO prints a zero where spending and revenue cancel or neither moves. */
export function deficitEffect(millions: number): string {
  if (millions === 0) return "No net change";
  return `${millions > 0 ? "+" : "-"}${dollars(millions)}`;
}

/** What stands under a bill's status: its law number or how far it came, its last step's day, and the day of an older reading. */
export function statusNote(row: TrackerRow, lastRead: string | null): string | null {
  if (!row.latest_action_date || !row.read_on) return null;
  const step = longDate(row.latest_action_date);
  // A law stays one, so an old reading of it is as good as a new one.
  if (row.law) return `P.L. ${row.law}, ${step}`;
  const note = row.reached ? `${STATUS[row.reached]}, last step ${step}` : `Last step ${step}`;
  return row.read_on === lastRead ? note : `${note}, as of ${longDate(row.read_on)}`;
}

const ENDING: Record<string, string> = { one: "st", two: "nd", few: "rd", other: "th" };
const ORDER = new Intl.PluralRules("en-US", { type: "ordinal" });

function ordinal(n: number): string {
  return `${n}${ENDING[ORDER.select(n)]}`;
}

/** "119th Congress", or "119th and 120th Congresses" once the list holds bills of both. */
export function congressNames(congresses: TrackerCongress[]): string {
  const names = congresses.map((congress) => ordinal(congress.number));
  return names.length === 1 ? `${names[0]} Congress` : `${new Intl.ListFormat("en-US").format(names)} Congresses`;
}

/** "The 119th Congress ends on 3 January 2027." */
export function congressEnd({ number, ends, over }: TrackerCongress): string {
  return `The ${ordinal(number)} Congress ${over ? "ended" : "ends"} on ${longDate(ends)}.`;
}
