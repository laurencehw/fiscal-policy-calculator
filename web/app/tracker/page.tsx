import type { Metadata } from "next";
import Link from "next/link";
import { TrackerList } from "@/components/TrackerLists";
import { trackerIndex } from "@/lib/data";
import { pageMeta } from "@/lib/meta";
import { longDate } from "@/lib/share";
import { congressEnd, congressNames } from "@/lib/tracker";

export const metadata: Metadata = pageMeta({
  title: "Bill tracker",
  description: "What the Congressional Budget Office says bills in Congress would do to the deficit, from its own documents.",
  path: "/tracker",
});

export default function Tracker() {
  const { rows, congresses, last_read: lastRead } = trackerIndex();
  return (
    <>
      <header className="wide">
        <span className="eyebrow">Bill tracker</span>
        <h1>What CBO says bills would do to the deficit</h1>
        <p className="sentence">
          These are {rows.length} cost estimates by the Congressional Budget Office (CBO) for bills of the{" "}
          {congressNames(congresses)}, largest first. I read each amount in CBO&apos;s own document. A positive figure
          adds to the deficit and a negative one reduces it. The list is not complete, and{" "}
          <a href="https://www.cbo.gov/cost-estimates">CBO&apos;s own list</a> has the rest.
        </p>
        <p className="note">
          Until 26 December 2026, this page credited CBO with amounts for 147 bills, and most of them belonged to
          other bills. Please don&apos;t use a figure you copied from it before then.{" "}
          <Link href="/changes#corrections">What was wrong</Link>
        </p>
      </header>

      <TrackerList rows={rows} lastRead={lastRead} />

      <section>
        <h2>How to read the list</h2>
        <p>
          Each estimate covers the fiscal years shown and the version of the bill named beside it. Where CBO has
          estimated a bill more than once, I list its newest estimate. A bill can change after CBO writes, so check that
          the version is the one you mean.
        </p>
        <p>
          Some bills only authorize spending, and Congress would still have to approve the money in a later
          appropriation. CBO leaves that spending out of the effect on the deficit. Where it gives an amount, I print it
          beside the effect.
        </p>
        <p>
          The status is a bill&apos;s last step in its record on congress.gov, which this site reads every night.
          {lastRead ? ` The last reading was on ${longDate(lastRead)}, and a row with an older one gives its date.` : ""}{" "}
          A bill&apos;s number links to the record itself. What a bill would do can also pass inside another bill, and a
          note says so where I know of it.
        </p>
        <p>
          A bill lapses when its Congress ends, unless it is law by then or both chambers have passed it and the
          President still signs it. A lapsed bill has to be introduced again. {congresses.map(congressEnd).join(" ")}
        </p>
        <p>
          I do not publish automated readings of the bills CBO has not scored, because a bill summary rarely holds the
          detail a score needs.
        </p>
      </section>
    </>
  );
}
