import { TIER_NAME, TIER_NOTE, dollarGapText, missFor } from "@/lib/audit";
import type { Tier } from "@/lib/data";
import { money } from "@/lib/format";
import type { MissExplanations, ScorecardEntry } from "@/lib/types";
import { MissDisclosure } from "./MissDisclosure";
import { workedHrefForRow } from "@/lib/workedComparison";

export { TIER_NAME, TIER_NOTE };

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
              <th scope="col">{tier === "fitted" ? "Target" : "Published"}</th>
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
                  <span className="cite">
                    {e.provenance === "model_estimate"
                      ? "Not a published score: this repository's own estimate"
                      : e.benchmark_url
                        ? <a href={e.benchmark_url}>{e.official_source}</a>
                        : e.official_source}
                    {e.benchmark_date && e.provenance !== "model_estimate" ? `, ${e.benchmark_date}` : ""}
                  </span>
                  <MissDisclosure miss={missFor(misses, e.policy_id)} />
                  {workedHrefForRow(e.policy_id) ? (
                    <span className="cite">
                      <a href={workedHrefForRow(e.policy_id)!}>Worked comparison</a>
                    </span>
                  ) : null}
                </td>
                <td>{e.budget_window ?? "Not stated"}</td>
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
