import Link from "next/link";
import { gapPhrase, headlinePair, surtaxTable, blindLog } from "@/lib/cbo2027";
import { referenceLink } from "@/lib/errata";
import { money } from "@/lib/format";
import { longDate } from "@/lib/share";
import type { Cbo2027Blind } from "@/lib/types";

/** The first-look card: the question, the two approved paragraphs, a link to the rows. */
export function Cbo2027Card({ blind }: { blind: Cbo2027Blind }) {
  const pair = headlinePair(blind);
  return (
    <article id="check-cbo-2027" className="tiercard twofigures">
      <div className="stage">
        <h3>
          <Link href="#cbo-2027">{blind.card.question}</Link>
        </h3>
        <span className="v">
          {pair.entered}
          <small> average gap, against a prediction of 15% or less</small>
        </span>
        <span className="v">
          {pair.corrected}
          <small> after correcting the income column</small>
        </span>
      </div>
      <div className="tierbody">
        {blind.card.paragraphs.map((p) => (
          <p key={p}>{p}</p>
        ))}
        <p className="note">
          <Link href="#cbo-2027">All {blind.rows.length} rows</Link>. This test stands apart from the three kinds of
          check above and is never averaged with them.
        </p>
      </div>
    </article>
  );
}

/** The section: surtax table, every row, the approved notes and caveats. */
export function Cbo2027Section({ blind }: { blind: Cbo2027Blind }) {
  const surtaxes = surtaxTable(blind);
  const notes = blind.rows.filter((r) => r.gap_note);
  const before = blind.repeat_designs;
  const after = blind.repeat_designs_corrected;
  const log = blindLog(blind);
  return (
    <>
      <h2 id="cbo-2027">CBO&apos;s December 2026 release, scored blind</h2>
      <p>
        I locked the rules for this test before CBO published <em>Options for Reducing the Deficit: 2027 to 2036</em>,
        entered every row the calculator could express before scoring any of them, and froze the result on{" "}
        {longDate(blind.scored_on)}. The figures below are that frozen result, and later changes to the calculator do
        not alter them.
      </p>
      <div className="tablescroll">
        <table className="sheet bench named">
          <caption>The 14 repeat designs, as entered and after correcting the income column</caption>
          <thead>
            <tr>
              <th scope="col">Reading</th>
              <th scope="col">Average gap</th>
              <th scope="col">Median gap</th>
              <th scope="col">Within 15%</th>
              <th scope="col">Within 25%</th>
              <th scope="col">Outside their usual range</th>
            </tr>
          </thead>
          <tbody>
            {(
              [
                ["As entered (the blind result)", before],
                ["After correcting the entry", after],
              ] as const
            ).map(([name, s]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>{s.mean_abs_error.toFixed(1)}%</td>
                <td>{s.median_abs_error.toFixed(1)}%</td>
                <td>
                  {s.within_15} of {s.scored}
                </td>
                <td>
                  {s.within_25} of {s.scored}
                </td>
                <td>{s.outside_class_band}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 id="cbo-2027-surtaxes">The three surtaxes, both readings</h3>
      <div className="tablescroll">
        <table className="sheet bench stack">
          <thead>
            <tr>
              <th scope="col">Threshold (single / joint)</th>
              <th scope="col">Published</th>
              <th scope="col">As entered</th>
              <th scope="col">Gap</th>
              <th scope="col">Corrected</th>
              <th scope="col">Gap</th>
            </tr>
          </thead>
          <tbody>
            {surtaxes.map(({ row, threshold }) => (
              <tr key={row.case_id}>
                <th scope="row">{threshold}</th>
                <td data-label="Published">{money(row.published_10yr_billions)}</td>
                <td data-label="As entered">{money(row.model_10yr_billions)}</td>
                <td data-label="Gap">{gapPhrase(row.percent_difference)}</td>
                <td data-label="Corrected">{money(row.corrected_model_10yr_billions as number)}</td>
                <td data-label="Gap">{gapPhrase(row.corrected_percent_difference as number)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="note">{blind.surtax_note}</p>

      <h3 id="cbo-2027-rows">All {blind.rows.length} rows</h3>
      <div className="tablescroll">
        <table className="sheet bench named">
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col" className="wide">
                Kind
              </th>
              <th scope="col">Published</th>
              <th scope="col">Calculator, as entered</th>
              <th scope="col">Gap</th>
              <th scope="col">After correcting the entry</th>
            </tr>
          </thead>
          <tbody>
            {blind.rows.map((r) => (
              <tr key={r.case_id}>
                <td>
                  {r.label}
                  <span className="cite">
                    <span>{r.source_url ? <a href={r.source_url}>{r.source}</a> : r.source}, fiscal 2027-2036</span>
                  </span>
                </td>
                <td className="wide">{r.group === "new" ? "New design" : "Repeat design"}</td>
                <td>{money(r.published_10yr_billions)}</td>
                <td>{money(r.model_10yr_billions)}</td>
                <td>{gapPhrase(r.percent_difference)}</td>
                <td>
                  {r.corrected_model_10yr_billions !== null && r.corrected_percent_difference !== null
                    ? `${money(r.corrected_model_10yr_billions)}, ${gapPhrase(r.corrected_percent_difference)}`
                    : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {notes.length ? (
        <>
          <h3 id="cbo-2027-gaps">Why the gap?</h3>
          <dl className="gapkinds">
            {notes.map((r) => (
              <div key={r.case_id}>
                <dt>{r.label}</dt>
                <dd>{r.gap_note}</dd>
              </div>
            ))}
          </dl>
        </>
      ) : null}

      <h3 id="cbo-2027-caveats">How to read this test</h3>
      <ul>
        {blind.caveats.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ul>

      <h3 id="cbo-2027-log">Log since the test</h3>
      <p>
        Nothing here changes the frozen result. For the {blind.repeat_designs.scored} repeat designs, the headline stays{" "}
        {blind.repeat_designs.mean_abs_error.toFixed(1)}% as entered, with{" "}
        {blind.repeat_designs_corrected.mean_abs_error.toFixed(1)}% after correcting the entry beside it. The{" "}
        {blind.rows.length} rows include one new design. A row stops counting as blind on the day I study its gap for a
        fix, even when no code changes, and its reading stays published above.
      </p>
      <h4>Studied, and so no longer blind ({log.studied.reduce((n, g) => n + g.labels.length, 0)} rows)</h4>
      <ul>
        {log.studied.map((g) => (
          <li key={`${g.date}-${g.why}`}>
            {longDate(g.date)}: {g.labels.join("; ")}.{" "}
            {g.labels.length > 1 ? g.why.replace(/^Its gap was/, "Their gaps were") : g.why}
            {g.record ? (
              <>
                {" "}
                <a href={referenceLink(g.record)!.href}>Read the record</a>.
              </>
            ) : null}
          </li>
        ))}
      </ul>
      <h4>Still blind ({log.stillBlind.length} rows)</h4>
      <p>{log.stillBlind.join("; ")}.</p>
      <h4>Open questions</h4>
      <ul>
        {log.open.map((q) => (
          <li key={q.question}>
            {q.question} <span className="note">Waiting for: {q.waitsOn}</span>
          </li>
        ))}
      </ul>
    </>
  );
}
