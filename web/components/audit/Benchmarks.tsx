import { TIER_NAME, TIER_NOTE, comparisonHeading, dollarGapText, missFor, notPublishedNote } from "@/lib/audit";
import { comparisonYears } from "@/lib/comparisonYears";
import type { Tier } from "@/lib/data";
import { money } from "@/lib/format";
import type { MissExplanations, ScorecardEntry } from "@/lib/types";
import { MissDisclosure } from "./MissDisclosure";
import { workedHrefForRow } from "@/lib/workedComparison";

export { TIER_NAME, TIER_NOTE };

/** Where a row's comparison figure was published, or that it was not. */
function Source({ row }: { row: ScorecardEntry }) {
  const unpublished = notPublishedNote(row);
  if (unpublished) return <span className="cite">{unpublished}</span>;
  return (
    <span className="cite">
      {row.benchmark_url ? <a href={row.benchmark_url}>{row.official_source}</a> : row.official_source}
      {row.benchmark_date ? `, ${row.benchmark_date}` : ""}
    </span>
  );
}

/** The years the published figure covers, and the calculator's own years where its run used others. */
function Years({ row }: { row: ScorecardEntry }) {
  const years = comparisonYears({ own_row_window: row.budget_window, own_row_scored_window: row.scored_window });
  return (
    <>
      {row.budget_window ?? "Not stated"}
      {years.run && !years.same ? <span className="cite">Calculator: {years.run}</span> : null}
    </>
  );
}

export function Benchmarks({
  tier,
  rows,
  misses = null,
}: {
  tier: Tier;
  rows: ScorecardEntry[];
  misses?: MissExplanations | null;
}) {
  const sorted = [...rows].sort((a, b) => a.abs_percent_difference - b.abs_percent_difference);
  return (
    <details open={tier === "out_of_sample" || undefined}>
      <summary>
        {TIER_NAME[tier]} ({rows.length})
      </summary>
      <p className="note">{TIER_NOTE[tier]}</p>
      <div className="tablescroll">
        <table className="sheet bench">
          <thead>
            <tr>
              <th scope="col">Policy</th>
              <th scope="col">Window</th>
              <th scope="col">{comparisonHeading(tier, rows)}</th>
              <th scope="col">Calculator</th>
              <th scope="col">Gap</th>
              <th scope="col">Gap in dollars</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((e) => (
              <tr key={e.policy_id} id={`bench-${e.policy_id}`}>
                <td>
                  {e.policy_name}
                  <Source row={e} />
                  <MissDisclosure miss={missFor(misses, e.policy_id)} />
                  {workedHrefForRow(e.policy_id) ? (
                    <span className="cite">
                      <a href={workedHrefForRow(e.policy_id)!}>Worked comparison</a>
                    </span>
                  ) : null}
                </td>
                <td>
                  <Years row={e} />
                </td>
                <td>
                  {e.published_range_low_billions !== null && e.published_range_high_billions !== null
                    ? `${money(e.published_range_low_billions)} to ${money(e.published_range_high_billions)}`
                    : money(e.official_10yr_billions)}
                </td>
                <td>{money(e.model_10yr_billions)}</td>
                <td>{e.abs_percent_difference.toFixed(1)}%</td>
                <td>{dollarGapText(e.model_10yr_billions, e.official_10yr_billions)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
