// "Why the estimates differ" on a proposal page (outside review, 12 Dec 2026,
// task 04): the page's figure, the calculator on the published estimate's
// terms, and the published figure, with each step's change and where it comes
// from (modeling, values and judgment, or data).
import type { ReactNode } from "react";
import { money } from "@/lib/format";
import { SOURCES, changeText, disagreementLead, type Disagreement } from "@/lib/disagreement";

export function WhyDiffer({
  id,
  d,
  producer,
  children,
}: {
  id?: string;
  d: Disagreement;
  producer: string;
  /** What else the page says about the check, under the table. */
  children?: ReactNode;
}) {
  const used = new Set(d.steps.flatMap((s) => s.sources));
  return (
    <section className="whydiffer" id={id ?? "why-differ"} aria-labelledby="why-differ-head">
      <h2 id="why-differ-head">Why the estimates differ</h2>
      <p className="sentence">{disagreementLead(d, producer)}</p>
      <table className="whytable">
        <thead>
          <tr>
            <th scope="col">Estimate</th>
            <th scope="col">Ten-year effect</th>
            <th scope="col">Change</th>
            <th scope="col">Where the change comes from</th>
          </tr>
        </thead>
        <tbody>
          {d.steps.map((s) => (
            <tr key={s.label}>
              <th scope="row">
                {s.label}
                <small>{s.why}</small>
              </th>
              <td className={`fig ${s.value > 0 ? "adds" : s.value < 0 ? "reduces" : ""}`}>{money(s.value)}</td>
              <td className="fig" data-label={s.change === null ? undefined : "Change"}>
                {changeText(s)}
              </td>
              <td>
                <span className="sourcetags">
                  {s.sources.map((x) => (
                    <span key={x} className="sourcetag" data-source={x}>
                      {SOURCES[x].label}
                    </span>
                  ))}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <dl className="sourcekey">
        {(Object.keys(SOURCES) as (keyof typeof SOURCES)[]).filter((k) => used.has(k)).map((k) => (
          <div key={k}>
            <dt>{SOURCES[k].label}</dt>
            <dd>{SOURCES[k].definition}</dd>
          </div>
        ))}
      </dl>
      {children}
    </section>
  );
}
