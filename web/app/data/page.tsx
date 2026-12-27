import type { Metadata } from "next";
import Link from "next/link";
import { snapshotIndex } from "@/lib/data";
import { API_BASE, latestEntry, type SnapshotIndexEntry } from "@/lib/research";
import { longDate } from "@/lib/share";
import { pageMeta } from "@/lib/meta";
import { REPO_URL, siteUrl } from "@/lib/site";

export const metadata: Metadata = pageMeta({
  title: "Data and citation",
  description: "Frozen snapshots of every scored figure, a read-only JSON API, and how to cite the calculator.",
  path: "/data",
});

const ENDPOINTS: { path: string; returns: string }[] = [
  { path: "", returns: "A list of the endpoints below, and the latest snapshot." },
  {
    path: "/presets",
    returns:
      "Every Explore preset with its ten-year conventional and dynamic figures and, where there is one, the published score it is checked against.",
  },
  {
    path: "/presets/{id}",
    returns:
      "One preset in full: the static and behavioral components, year-by-year paths, published score, law status and error range (error_band).",
  },
  { path: "/build", returns: "Build's list prices." },
  { path: "/validation", returns: "The averages on the Audit page for each group of checks, the blind tests (sealed) included, and by kind of policy." },
  { path: "/validation/rows", returns: "Every comparison with its group (tier), plus the blind tests (sealed_rows)." },
  { path: "/parameters", returns: "The elasticities, multipliers, shares and rates the calculator runs on." },
  { path: "/errata", returns: "Permanent record of verified corrections and errata, newest first." },
  { path: "/snapshots", returns: "Every frozen snapshot, oldest first, with its sha256." },
  { path: "/snapshots/{ref}", returns: "One snapshot in full. ref is a snapshot id, a scores date, or latest." },
];

/** How many snapshots the page lists before folding the rest. A new one is added most nights. */
const NEWEST = 5;

function SnapshotTable({ entries, caption }: { entries: SnapshotIndexEntry[]; caption: string }) {
  return (
    <div className="tablewrap">
      <table className="sheet words stack snaptable">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Scores date</th>
            <th scope="col">Snapshot</th>
            <th scope="col">Presets</th>
            <th scope="col">Commit</th>
            <th scope="col">sha256</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.id}>
              <td>{longDate(entry.scores_date)}</td>
              <td data-label="Snapshot">
                <a href={`${API_BASE}/snapshots/${entry.id}`}>{entry.id}</a>
              </td>
              <td data-label="Presets">{entry.presets}</td>
              <td data-label="Commit">
                {entry.source_commit ? (
                  <a href={`${REPO_URL}/commit/${entry.source_commit}`}>
                    <code title={entry.source_commit}>{entry.source_commit.slice(0, 7)}</code>
                  </a>
                ) : (
                  <span style={{ color: "var(--muted)" }}>not recorded</span>
                )}
              </td>
              <td data-label="sha256">
                <code title={entry.sha256}>{entry.sha256.slice(0, 12)}…</code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function DataPage() {
  const index = snapshotIndex();
  const latest = latestEntry(index);
  const api = `${siteUrl()}${API_BASE}`;
  const rows = [...index.snapshots].reverse();
  const example = latest?.id ?? "2026-11-19-c504675255ed";
  return (
    <>
      <header>
        <span className="eyebrow">Audit &amp; Data</span>
        <h1>Data and citation</h1>
        <p className="lede">
          Every scored figure on the site can be downloaded as JSON, cited, and fetched again later exactly as it was on
          the day you used it.
        </p>
      </header>

      <section className="reading" aria-labelledby="snapshots-head">
        <h2 id="snapshots-head">Frozen snapshots</h2>
        <p>
          I re-run every preset each night. The export writes a new snapshot whenever anything it tracks changes. That
          includes a scored figure, a year-by-year path, the published score a preset is checked against, an error
          range, Build&apos;s list prices or a validation average. I never rewrite a snapshot. Each one records the sha256
          of the one before it, and each new one names the code commit that produced it. Anyone can later check a
          number you quote from it.
        </p>
        <p>
          A snapshot is named by its scores date and a fingerprint of its content, for example <code>{example}</code>.
          Every share link and citation on the site carries that scores date in its <code>v=</code> value, so you can
          match any link to its snapshot. When the snapshot content changed more than once in a day, the date alone
          gives the last snapshot of that day. The snapshots before 19 November 2026 were rebuilt from the exports in
          the repository&apos;s history, and each names the commit it came from.
        </p>
        {rows.length ? (
          <>
            <SnapshotTable entries={rows.slice(0, NEWEST)} caption="Newest frozen snapshots" />
            {rows.length > NEWEST ? (
              <details>
                <summary>{rows.length - NEWEST} older snapshots</summary>
                <SnapshotTable entries={rows.slice(NEWEST)} caption="Older frozen snapshots, newest first" />
              </details>
            ) : null}
          </>
        ) : (
          <p className="note">No snapshot has been exported yet.</p>
        )}
      </section>

      <section className="reading" aria-labelledby="api-head">
        <h2 id="api-head">The JSON API</h2>
        <p>
          The API is read-only and needs no key. It serves only the snapshots, so the current figures are the newest
          snapshot. Every response opens with the snapshot id, the scores date, the sign convention and
          a link back to this page. Figures are billions of nominal dollars over the budget window, and a positive figure
          adds to the deficit. <code>display_name</code> is the clean label, and <code>name</code> is kept for
          compatibility and will be removed in a later API version.
        </p>
        <div className="tablewrap">
          <table className="sheet words">
            <caption className="sr-only">Endpoints</caption>
            <thead>
              <tr>
                <th scope="col">GET</th>
                <th scope="col">Returns</th>
              </tr>
            </thead>
            <tbody>
              {ENDPOINTS.map((row) => (
                <tr key={row.path}>
                  <td>
                    <code>
                      {API_BASE}
                      {row.path}
                    </code>
                  </td>
                  <td>{row.returns}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>From the command line:</p>
        <pre className="codeblock">
          <code>{`curl ${api}/presets/top-rate-45`}</code>
        </pre>
        <p>In Python, with pandas:</p>
        <pre className="codeblock">
          <code>{`import pandas as pd, requests

presets = requests.get("${api}/presets").json()["presets"]
df = pd.DataFrame(presets)

# The figures as they stood on a day, from the v= date on a link:
old = requests.get("${api}/snapshots/2026-11-17").json()`}</code>
        </pre>
        <p>In R, with jsonlite:</p>
        <pre className="codeblock">
          <code>{`library(jsonlite)

presets <- fromJSON("${api}/presets")$presets
one <- fromJSON("${api}/presets/top-rate-45")$preset
years <- one$conventional$year_by_year`}</code>
        </pre>
        <p>
          The scoring engine behind <Link href="/tailor">Tailor</Link> is not part of this API. It computes new policies
          on request, so its answers are not frozen. To score your own policy reproducibly, run the Python model from the{" "}
          <a href={REPO_URL}>repository</a> at the commit you cite.
        </p>
      </section>

      <section className="reading" aria-labelledby="read-head">
        <h2 id="read-head">Reading the figures</h2>
        <p>
          A snapshot carries the same caveats as the pages. Report each group of checks separately. The files keep
          older names for them: <code>out_of_sample</code> is the option checks, <code>reconstruction</code> the
          real-policy checks, <code>fitted</code> the scores tuned to match and <code>sealed</code> the blind tests. I
          registered the option checks before scoring them, though I later studied their misses to fix the model. I
          never used the blind tests to fix it. I set the tuned scores from existing figures, so how close they come is
          not a test. Since 25 December 2026 that group holds every row whose amount was ever set that way, also where
          the figure has since been replaced, and the field <code>fitted_held_in_place</code> is gone.{" "}
          <Link href="/audit">Audit</Link> explains each group. Snapshots written from December 2026 also
          carry the blind tests and every comparison with its group. Presets scored against law from before July
          2025 say so in their <code>law_status</code> field. Since December 2026 a field named{" "}
          <code>scored_against</code> gives what a score starts from when that is something else again: the tariffs
          in place in 2024 for the five archived tariff presets, and the law before the 2022 act for the IRS funding
          preset. Since 27 December 2026 <code>starts_from</code> names the tariffs in force that the five newer
          tariff presets start from, because CBO&apos;s baseline still counts older ones. Where a preset&apos;s{" "}
          <code>is_published_score</code> is false, no published score of that exact policy is on file. Since 24
          December 2026 some of those records also say why, and name the closest published figures. Build&apos;s list
          prices are standalone scores that the site adds up, the calculator&apos;s own where no published one is on
          file. Build&apos;s calculator total, shown beside that sum, is built from the presets&apos; own figures.
        </p>
        <p>
          The fingerprint covers everything in the snapshot apart from its id, dates, notes, commit and chain fields.
          Numbers are compared at six significant figures, so floating-point noise does not write a new file, but a
          $0.1 billion move in any figure does. Snapshots written before 7 December 2026 used a narrower fingerprint
          covering only the ten-year figures, Build&apos;s list prices and the baseline vintage. Their other fields
          were recorded as they stood when that fingerprint was first exported.
        </p>
      </section>

      <section className="reading" aria-labelledby="cite-head">
        <h2 id="cite-head">How to cite</h2>
        <p>
          For one figure, use the &ldquo;Cite as&rdquo; block on its <Link href="/explore">Explore</Link>,{" "}
          <Link href="/compare">Compare</Link> or <Link href="/build">Build</Link> page. It gives a one-line citation
          with the scores date in the link. If you use the API, please also give the snapshot id, which pins the exact
          figures. I release the data under CC BY 4.0, like the site&apos;s written content, and the code under MIT (see{" "}
          <Link href="/about">About</Link>).
        </p>
      </section>
    </>
  );
}
