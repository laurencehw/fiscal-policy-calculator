// The same policy through every pilot scoring backend. Exploratory tier: shown for robustness, not as a validated range.
import { money } from "@/lib/format";
import { HEADLINE_MODEL, pilotComparison } from "@/lib/pilot";
import type { ModelsView } from "@/lib/types";

/**
 * Display names for the pilot backends. The engine calls the second one "TPC-Microsim Pilot", but it is a
 * single-year static microsimulation multiplied across the window, with no behavioral response; borrowing the
 * Tax Policy Center's name overstated it (6 Dec 2026 review, finding 2.2).
 */
const DISPLAY: Record<string, string> = {
  "TPC-Microsim Pilot": "Static microsimulation (pilot)",
  "CBO-Style": "This calculator (CBO-style)",
};

export function modelName(name: string): string {
  return DISPLAY[name] ?? name;
}

export function ScoringModels({
  view,
  collapseWhenUncovered = false,
}: {
  view: ModelsView;
  collapseWhenUncovered?: boolean;
}) {
  const uncovered = !view.results.some((r) => r.model !== HEADLINE_MODEL);
  const comparison = pilotComparison(view.results);
  const body = (
    <>
      <div className="tablewrap">
        <table className="sheet words">
          <thead>
            <tr>
              <th>Model</th>
              <th>Ten-year deficit effect</th>
              <th>Method</th>
            </tr>
          </thead>
          <tbody>
            {view.results.map((r) => (
              <tr key={r.model}>
                <td>{modelName(r.model)}</td>
                <td className="num">{money(r.ten_year_billions)}</td>
                <td>
                  {r.methodology}
                  {r.notes.length ? <span className="cite"> {r.notes.join(" ")}</span> : null}
                </td>
              </tr>
            ))}
            {view.skipped.map((s) => (
              <tr key={s.model}>
                <td>{modelName(s.model)}</td>
                <td className="num">{s.kind === "not_representable" ? "Cannot score this" : "Did not run"}</td>
                <td>{s.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {[...view.blockers, ...view.warnings].map((line) => (
        <p className="note" key={line}>
          {line}
        </p>
      ))}
      <p className="note">
        The CBO-style model produces the headline above. The static microsimulation is a pilot. It scores one year on
        household survey data with no behavioral response and multiplies that result across the window. It is not the
        Tax Policy Center&apos;s model.{comparison ? ` ${comparison}` : ""} Where the two disagree, the gap gives a
        sense of how much the answer depends on method, though it is not an official range.
      </p>
    </>
  );
  if (collapseWhenUncovered && uncovered) {
    return (
      <details className="modelsdetail">
        <summary>The static microsimulation pilot does not cover this policy</summary>
        {body}
      </details>
    );
  }
  return body;
}
