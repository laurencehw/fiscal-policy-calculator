// The Bill tracker's words: a bill's number and status, and CBO's amounts as printed on the page.
import type { TrackerRow } from "./types";

/** Every status the export can give (bill_tracker/ingestor.py, BILL_STATUSES), in the order a bill moves. */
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
