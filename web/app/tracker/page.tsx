import type { Metadata } from "next";
import { trackerGroups, trackerIndex } from "@/lib/data";
import { TrackerLists } from "@/components/TrackerLists";
import type { TrackerRow } from "@/lib/types";
import { pageMeta } from "@/lib/meta";
import { longDate } from "@/lib/share";

export const metadata: Metadata = pageMeta({
  title: "Bill tracker",
  description: "Bills in Congress with a CBO ten-year cost estimate.",
  path: "/tracker",
});

/** Only the fields the list shows, so the page does not ship every bill's sponsor and latest action. */
function slim(row: TrackerRow): TrackerRow {
  return {
    id: row.id,
    congress: row.congress,
    chamber: row.chamber,
    type: row.type,
    number: row.number,
    title: row.title,
    sponsor: "",
    introduced: null,
    latest_action: null,
    latest_action_date: null,
    status: row.status,
    url: row.url,
    cbo_ten_year_billions: row.cbo_ten_year_billions,
  };
}

function day(iso: string | null): string {
  return iso ? longDate(iso.slice(0, 10)) : "";
}

export default function Tracker() {
  const index = trackerIndex();
  const { cbo } = trackerGroups(index);
  return (
    <>
      <header>
        <span className="eyebrow">Bill tracker</span>
        <h1>Bills with a CBO cost estimate</h1>
        <p className="sentence">
          Of {index.bills.toLocaleString("en-US")} bills in the 119th Congress followed nightly,{" "}
          {cbo.length.toLocaleString("en-US")} have a ten-year cost estimate from the Congressional Budget Office. A
          positive figure adds to the deficit and a negative one reduces it. Updated {day(index.last_update)}.
        </p>
        <p className="note">
          I do not publish automated readings of the bills CBO has not scored, because a bill summary rarely holds the
          detail a score needs.
        </p>
      </header>

      <TrackerLists cbo={cbo.map(slim)} />
    </>
  );
}
