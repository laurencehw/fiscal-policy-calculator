import Link from "next/link";
import { dollarGapText, missFor } from "@/lib/audit";
import { yearsText } from "@/lib/comparisonYears";
import { money } from "@/lib/format";
import { longDate } from "@/lib/share";
import { FIGURE_TIERS } from "@/lib/tiers";
import type { MissExplanations, SealedBattery } from "@/lib/types";
import { MissDisclosure } from "./MissDisclosure";

export function SealedChecks({
  battery,
  misses = null,
}: {
  battery: SealedBattery;
  misses?: MissExplanations | null;
}) {
  const s = battery.summary;
  return (
    <>
      <h2 id="sealed">{FIGURE_TIERS.sealed.name}, including a tax cut</h2>
      <p>
        I studied the option checks above while fixing the model, so they are a practice set, not a blind test.
        None of them is a tax cut. On {longDate(s.lock_date)} I locked a second, smaller set of published scores that
        the model had never been run against. I entered them before scoring and never used them to fix the model. Any
        row I use for a fix leaves the set. They are Tax Foundation&apos;s <em>Options 3.0</em> rate options, scored on
        fiscal 2027-2036 against Tax Foundation&apos;s calendar 2027-2036. I never pool them with the rows above.
        {s.mean_abs_error !== null ? ` The average gap over the ${s.scored} rows is ${s.mean_abs_error}%.` : ""}
      </p>
      <div className="tablescroll">
        <table className="sheet bench named">
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col" className="wide">
                Direction
              </th>
              <th scope="col">Published</th>
              <th scope="col">Calculator</th>
              <th scope="col" className="narrow">
                Gap
              </th>
              <th scope="col">Gap in dollars</th>
            </tr>
          </thead>
          <tbody>
            {battery.rows.map((r) => (
              <tr key={r.case_id}>
                <td>
                  {r.name.replace(/^Tax Foundation /, "")}
                  <span className="cite">
                    {r.source_url ? <a href={r.source_url}>{r.source}</a> : r.source}
                    {r.window ? `, ${yearsText(r.window)}` : ""}
                  </span>
                  <MissDisclosure miss={missFor(misses, r.case_id)} />
                </td>
                <td className="wide">{r.direction === "cut" ? "Tax cut" : "Tax rise"}</td>
                <td>{money(r.published_10yr_billions)}</td>
                <td>{r.model_10yr_billions === undefined ? "Not yet scored" : money(r.model_10yr_billions)}</td>
                <td className="narrow">{r.abs_percent_error === undefined ? "" : `${r.abs_percent_error.toFixed(1)}%`}</td>
                <td>{dollarGapText(r.model_10yr_billions, r.published_10yr_billions)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        These rows show two lessons. I have not fixed either one, because I never use a blind test to fix the model.
      </p>
      <ul>
        <li>
          <b>The top-rate cut is understated by more than half.</b> Even with no behavioral response, the
          calculator&apos;s base of ordinary income above the top bracket yields a little over half what Tax Foundation
          finds for each point of rate. The gap comes from the base, not the behavioral offset. Tax Foundation&apos;s
          microsimulation folds the 37% bracket into the 35% bracket and captures interactions with the pass-through
          deduction and the AMT that this calculator omits. The rise to 50% on the same bracket lands within 7%.
          Read the calculator&apos;s rate cuts with more caution than its rate rises.
        </li>
        <li>
          <b>A large capital gains rise is close to zero here.</b> The calculator uses Dowd, McClelland and
          Muthitacharoen&apos;s realization elasticity of 0.72, which puts the revenue-maximizing combined rate near
          31%. Taking the top rate from 23.8% to 33.8% therefore raises almost nothing once people defer sales. Tax
          Foundation, closer to Agersnap and Zidar&apos;s lower estimates, finds {money(-362.5)}. That is a
          disagreement about one parameter in the literature, not a coding error. On{" "}
          <Link href="/tailor?type=capital_gains&rate=10&who=top500k&cge=0.3&run=1">Tailor</Link> you can choose the
          elasticity yourself and see how far the answer moves.
        </li>
      </ul>
      {battery.retired.length ? (
        <p className="note">
          {battery.retired.length === 1 ? "One row has" : `${battery.retired.length} rows have`} left the set because
          I used {battery.retired.length === 1 ? "it" : "them"} in a later fix:{" "}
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
