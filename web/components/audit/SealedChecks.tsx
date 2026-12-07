import Link from "next/link";
import { dollarGapText } from "@/lib/audit";
import { money } from "@/lib/format";
import type { SealedBattery } from "@/lib/types";

export function SealedChecks({ battery }: { battery: SealedBattery }) {
  const s = battery.summary;
  return (
    <>
      <h2 id="sealed">Sealed checks, including a tax cut</h2>
      <p>
        The rows above have been studied while the model was being fixed, so they are closer to a development set
        than to a sealed test, and none of them is a tax cut. On {s.lock_date} I locked a second, smaller set:
        published scores the model had never been run against, entered before they were scored and never used to
        fix anything. A row that is read for a fix leaves the set. They are Tax Foundation&apos;s{" "}
        <em>Options 3.0</em> rate options, scored on fiscal 2027-2036 against Tax Foundation&apos;s calendar
        2027-2036, and they are never pooled with the rows above.
        {s.mean_abs_error !== null ? ` The average gap over the ${s.scored} rows is ${s.mean_abs_error}%.` : ""}
      </p>
      <div className="tablescroll">
        <table className="sheet bench">
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col">Direction</th>
              <th scope="col">Published</th>
              <th scope="col">Calculator</th>
              <th scope="col">Gap</th>
              <th scope="col">Gap in dollars</th>
            </tr>
          </thead>
          <tbody>
            {battery.rows.map((r) => (
              <tr key={r.case_id}>
                <td>
                  {r.name.replace(/^Tax Foundation /, "")}
                  <span className="cite">
                    {r.source_url ? <a href={r.source_url}>{r.source}</a> : r.source}, {r.window}
                  </span>
                </td>
                <td>{r.direction === "cut" ? "Tax cut" : "Tax rise"}</td>
                <td>{money(r.published_10yr_billions)}</td>
                <td>{r.model_10yr_billions === undefined ? "Not yet scored" : money(r.model_10yr_billions)}</td>
                <td>{r.abs_percent_error === undefined ? "" : `${r.abs_percent_error.toFixed(1)}%`}</td>
                <td>{dollarGapText(r.model_10yr_billions, r.published_10yr_billions)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>Two lessons from these rows, neither of them fixed, because a sealed row is never debugged against:</p>
      <ul>
        <li>
          <b>The top-rate cut is understated by more than half.</b> Even with no behavioral response, the
          calculator&apos;s base of ordinary income above the top bracket yields about half what Tax Foundation finds
          for each point of rate. The gap is the base, not the behavioral offset: Tax Foundation&apos;s
          microsimulation folds the 37% bracket into the 35% one and captures interactions with the pass-through
          deduction and the AMT that this calculator does not. The rise to 50% on the same bracket lands within 7%.
          Read the calculator&apos;s rate cuts with more caution than its rate rises.
        </li>
        <li>
          <b>A large capital gains rise is close to zero here.</b> The calculator&apos;s realization response (Dowd,
          McClelland and Muthitacharoen&apos;s 0.72) puts the revenue-maximizing combined rate near 31%, so taking the
          top rate from 23.8% to 33.8% raises almost nothing once people defer sales. Tax Foundation, closer to
          Agersnap and Zidar&apos;s lower estimates, finds {money(-362.5)}. That is a disagreement about one parameter
          in the literature, not a coding error. On{" "}
          <Link href="/tailor?type=capital_gains&rate=10&who=top500k&cge=0.3&run=1">Tailor</Link> you can choose the
          elasticity yourself and see how far the answer moves.
        </li>
      </ul>
      {battery.retired.length ? (
        <p className="note">
          {battery.retired.length === 1 ? "One row has" : `${battery.retired.length} rows have`} left the set because
          a later fix read it:{" "}
          {battery.retired
            .map(
              (r) =>
                `${r.name.replace(/^Tax Foundation /, "")} (published ${money(r.published_10yr_billions)}${r.model_10yr_billions !== undefined ? `, calculator ${money(r.model_10yr_billions)}` : ""})`,
            )
            .join("; ")}
          . {battery.retired.length === 1 ? "Its result is" : "Their results are"} still shown for the record.
        </p>
      ) : null}
    </>
  );
}
