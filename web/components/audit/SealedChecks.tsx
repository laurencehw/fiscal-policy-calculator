import Link from "next/link";
import { dollarGapText, missFor } from "@/lib/audit";
import { yearsText } from "@/lib/comparisonYears";
import { money } from "@/lib/format";
import { longDate } from "@/lib/share";
import { TAX_FOUNDATION_METHODS, cutLesson, gainsLesson } from "@/lib/sealedLessons";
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
  const cut = cutLesson(battery);
  const gains = gainsLesson(battery);
  return (
    <>
      <h2 id="sealed">{FIGURE_TIERS.sealed.name}, including a tax cut</h2>
      <p>
        I studied the option checks above while fixing the model, so they are a practice set and not a blind test, and
        none of them is a tax cut. On {longDate(s.lock_date)} I therefore locked a second, smaller set of published
        scores that the model had never been run against. They are rate options from Tax Foundation&apos;s{" "}
        <em>Options 3.0</em>, which counts calendar years 2027 to 2036. I count the tax years of the same numbers. I
        entered them before scoring and never use them to fix the model, and a row that I do use for a fix leaves the
        set. I never average them with the rows above.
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
      {cut && gains ? (
        <>
          <p>
            These rows teach two lessons. I have not acted on either one, because I never use a blind test to fix the
            model.
          </p>
          <ul>
            <li>
              <b>{cut.title}</b> {cut.text}
            </li>
            <li>
              <b>{gains.title}</b> {gains.text} Tax Foundation&apos;s elasticity is in its{" "}
              <a href={TAX_FOUNDATION_METHODS}>description of the model</a>. On{" "}
              <Link href="/tailor?type=capital_gains&rate=10&who=top500k&cge=0.3&run=1">Tailor</Link> you can choose the
              elasticity yourself and see how far the answer moves.
            </li>
          </ul>
        </>
      ) : null}
      {battery.retired.length ? (
        <p className="note">
          {battery.retired.length === 1 ? "One row has" : `${battery.retired.length} rows have`} left the set because
          I used {battery.retired.length === 1 ? "it" : "them"} in a later fix. {battery.retired.length === 1 ? "It is" : "They are"}{" "}
          {battery.retired
            .map(
              (r) =>
                `${r.name.replace(/^Tax Foundation /, "")} (published ${money(r.published_10yr_billions)}${r.model_10yr_billions !== undefined ? `, calculator ${money(r.model_10yr_billions)}` : ""})`,
            )
            .join("; ")}
          , shown here for the record.
        </p>
      ) : null}
    </>
  );
}
