import { TIER_NAME, TIER_NOTE, comparisonHeading, dollarGapText, missFor, notPublishedNote } from "@/lib/audit";
import { comparisonYears, scopeSentence, yearsText } from "@/lib/comparisonYears";
import type { Tier } from "@/lib/data";
import { money } from "@/lib/format";
import { publishedText, smallerFirst } from "@/lib/publishedRange";
import { monthYear } from "@/lib/share";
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
      {row.benchmark_date ? `, ${monthYear(row.benchmark_date)}` : ""}
    </span>
  );
}

/** The years the published figure covers, and the calculator's own years where its run used others. */
function Years({ row }: { row: ScorecardEntry }) {
  const years = comparisonYears({ own_row_window: row.budget_window, own_row_scored_window: row.scored_window });
  return (
    <>
      {row.budget_window ? <span className="window">{yearsText(row.budget_window)}</span> : "Not stated"}
      {years.run && !years.same ? <span className="cite">Calculator: {years.run}</span> : null}
    </>
  );
}

/** The published figure, or both ends of a range and the one amount the row's gap is measured from. */
function Published({ row }: { row: ScorecardEntry }) {
  const { published_range_low_billions: low, published_range_high_billions: high } = row;
  if (low === null || high === null) return <>{money(row.official_10yr_billions)}</>;
  return (
    <>
      {publishedText(row.official_10yr_billions, smallerFirst(low, high))}
      <span className="cite">Gap measured from {money(row.official_10yr_billions)}</span>
    </>
  );
}

/** Says so where the published figure is for a slightly different policy. A gap to one can look smaller than it is. */
function Scope({ row }: { row: ScorecardEntry }) {
  const scope = scopeSentence({ own_row_scope_differs: row.scope_differs });
  return scope ? <span className="cite">{scope}</span> : null;
}

/** A small gap can be the sum of larger ones of both signs. Where that is known, the row says so. */
function Offsetting({ row }: { row: ScorecardEntry }) {
  return row.offsetting_gaps ? <span className="cite">{row.offsetting_gaps}</span> : null;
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
    <details id={`ledger-${tier}`} open={tier === "out_of_sample" || undefined}>
      <summary>
        {TIER_NAME[tier]} ({rows.length})
      </summary>
      <p className="note">{TIER_NOTE[tier]}</p>
      <div className="tablescroll">
        <table className="sheet bench named">
          <thead>
            <tr>
              <th scope="col">Policy</th>
              <th scope="col" className="wide">
                Years
              </th>
              <th scope="col">{comparisonHeading(tier, rows)}</th>
              <th scope="col">Calculator</th>
              <th scope="col" className="narrow">
                Gap
              </th>
              <th scope="col">Gap in dollars</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((e) => (
              <tr key={e.policy_id} id={`bench-${e.policy_id}`}>
                <td>
                  {e.policy_name}
                  <Source row={e} />
                  <Scope row={e} />
                  <Offsetting row={e} />
                  <MissDisclosure miss={missFor(misses, e.policy_id)} />
                  {workedHrefForRow(e.policy_id) ? (
                    <span className="cite">
                      <a href={workedHrefForRow(e.policy_id)!}>Worked comparison</a>
                    </span>
                  ) : null}
                </td>
                <td className="wide">
                  <Years row={e} />
                </td>
                <td>
                  <Published row={e} />
                </td>
                <td>{money(e.model_10yr_billions)}</td>
                <td className="narrow">{e.abs_percent_difference.toFixed(1)}%</td>
                <td>{dollarGapText(e.model_10yr_billions, e.official_10yr_billions)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
