// "Why the estimates differ" on a proposal page (outside review, 12 Dec 2026,
// task 04): the page's figure, the calculator on the published estimate's own
// terms, and the published figure, with each step's change and where it comes
// from (modeling, values and judgment, or data).
import { money } from "@/lib/format";
import { SOURCES, changeText, type Disagreement } from "@/lib/disagreement";

/** The opening sentence: the printed gap, the matched gap, and whether the scope still differs. */
export function lead(d: Disagreement, producer: string): string {
  const pct = (x: number) => `${x.toFixed(1)}%`;
  const matched = d.steps.length === 3;
  if (d.matchedPct === null) return `The two figures are ${money(Math.abs(d.steps[d.steps.length - 1].change ?? 0)).replace("+", "")} apart.`;
  if (d.kind === "Related estimate") {
    return `${producer} is a related estimate, not a check: even on its own years the two cover different policies, and the calculator is ${pct(d.matchedPct)} from it. The last row says what the published figure includes that this one does not.`;
  }
  if (matched && d.visiblePct !== null) {
    return `This page and ${producer} are ${pct(d.visiblePct)} apart as printed, but they answer different questions. Asked the same question, the calculator is ${pct(d.matchedPct)} from ${producer}.`;
  }
  return `On matched terms the calculator is ${pct(d.matchedPct)} from ${producer}.`;
}

export function WhyDiffer({ id, d, producer }: { id?: string; d: Disagreement; producer: string }) {
  return (
    <section className="whydiffer" id={id ?? "why-differ"} aria-labelledby="why-differ-head">
      <h2 id="why-differ-head">Why the estimates differ</h2>
      <p className="sentence">{lead(d, producer)}</p>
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
              <td className="fig">{changeText(s)}</td>
              <td>
                {s.sources.map((x) => (
                  <span key={x} className="sourcetag" data-source={x}>
                    {SOURCES[x].label}
                  </span>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <dl className="sourcekey">
        {(Object.keys(SOURCES) as (keyof typeof SOURCES)[]).map((k) => (
          <div key={k}>
            <dt>{SOURCES[k].label}</dt>
            <dd>{SOURCES[k].definition}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
