import {
  MODELS,
  REGISTERED_OUTCOME,
  calculatorFigures,
  closeSentence,
  gainsNotes,
  gapNote,
  inWords,
  optionsLeftOut,
  payrollNote,
  scoredOptions,
} from "@/lib/crossCheck";
import { referenceLink } from "@/lib/errata";
import { money } from "@/lib/format";
import { longDate } from "@/lib/share";
import type { CrossCheck, ScorecardEntry } from "@/lib/types";

/** The calculator beside two open-source models, on options CRS chose. No kind of check, in no average. */
export function CrossCheckSection({ data, rows }: { data: CrossCheck; rows: ScorecardEntry[] }) {
  const scored = scoredOptions(data);
  const leftOut = optionsLeftOut(data);
  const { tax_simulator: simulator, tax_calculator: calculator } = data.models;
  return (
    <>
      <h2 id="two-models">Beside two open-source models</h2>
      <p>
        On {longDate(data.report.date)} the {data.report.publisher} published{" "}
        <a href={data.report.url}>a report that runs {inWords(data.options.length)} options through two tax models</a>{" "}
        whose code is public: {simulator.name}, from the {simulator.owner}, and {calculator.name}, from the{" "}
        {calculator.owner}. My calculator can express {inWords(scored.length)} of the {inWords(data.options.length)}. I
        fixed how it would score them and recorded its answers before I read the report&apos;s results. Only those for the
        first option in the table I had read earlier.
      </p>
      <p>
        This is a comparison between models. Neither gives an official score, so these rows are in none of the averages
        on this page, and I set nothing in the calculator from them.
      </p>
      <p>
        The table has the change in the deficit over ten years from 2026, and plus adds to the deficit. The
        calculator&apos;s figure is given before and after its responses. Under each model&apos;s figure is how much
        smaller or larger the calculator&apos;s is.
      </p>
      <div className="tablescroll">
        <table className="sheet bench">
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col">My calculator</th>
              {MODELS.map((m) => (
                <th scope="col" key={m}>
                  {data.models[m].name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {scored.map((o) => (
              <tr key={o.number}>
                <td>{o.label}</td>
                <td>
                  {calculatorFigures(o).map((line) => (
                    <div key={line}>{line}</div>
                  ))}
                </td>
                {MODELS.map((m) => (
                  <td key={m}>
                    {money(o.models[m].ten_year_billions)}
                    <span className="cite">
                      <span>{gapNote(o, m)}</span>
                    </span>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="note">
        The comparison takes the figure before responses, except in the two cells marked &quot;after&quot;, where{" "}
        {simulator.name} has a response of its own: more sales of assets when the rate on gains falls, and lower wages
        when employers pay more payroll tax. {simulator.name} counts fiscal years and {calculator.name} calendar years.
        A proposal&apos;s page shows the figure after responses.
      </p>
      <ul>
        <li>{closeSentence(data)}</li>
        {gainsNotes(data, rows).map((note) => (
          <li key={note}>{note}</li>
        ))}
        <li>{payrollNote(data)}</li>
        <li>
          {REGISTERED_OUTCOME}{" "}
          <a href={referenceLink("planning/lanes/REVIEW_crs_cross_check.md")!.href}>Read the plan and the outcome</a>.
        </li>
      </ul>
      <details>
        <summary>The {inWords(leftOut.length)} options the calculator can&apos;t score, and why</summary>
        <ul>
          {leftOut.map((o) => (
            <li key={o.label}>
              {o.label}: {o.why}
            </li>
          ))}
        </ul>
      </details>
    </>
  );
}
