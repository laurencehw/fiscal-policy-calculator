import type { Metadata } from "next";
import Link from "next/link";
import { parameters } from "@/lib/data";
import { pageMeta } from "@/lib/meta";
import { API_BASE } from "@/lib/research";
import type { ParameterModule, ParameterProvenance } from "@/lib/types";

export const metadata: Metadata = pageMeta({
  title: "Parameters",
  description:
    "Every elasticity, multiplier, share and rate the calculator runs on, exported from the scoring code with its source.",
  path: "/parameters",
});

const MODULES: { id: ParameterModule; title: string }[] = [
  { id: "individual_income", title: "Individual income tax" },
  { id: "receipts_timing", title: "When income-tax money arrives" },
  { id: "household_file", title: "The families in the household file" },
  { id: "capital_gains", title: "Capital gains" },
  { id: "corporate", title: "Corporate tax" },
  { id: "buyback_tax", title: "Tax on stock buybacks" },
  { id: "carbon_tax", title: "Carbon tax" },
  { id: "tariffs", title: "Tariffs" },
  { id: "demand_feedback", title: "Economic feedback: demand" },
  { id: "work_feedback", title: "Economic feedback: work" },
  { id: "rates_feedback", title: "Economic feedback: interest rates and capital" },
  { id: "budget_feedback", title: "Economic feedback: the budget" },
  { id: "supply_feedback", title: "Economic feedback: the capital of companies" },
];

const KIND_LABELS: Record<ParameterProvenance, string> = {
  literature: "Literature",
  agency: "Agency",
  calibrated: "Calibrated",
  assumption: "My assumption",
};

export default function ParametersPage() {
  const all = parameters();
  return (
    <>
      <header className="wide">
        <span className="eyebrow">Audit &amp; Data</span>
        <h1>The numbers the calculator runs on</h1>
        <p className="sentence">
          Every elasticity, multiplier and share below comes straight from the code that scores a policy, with the source
          I take it from. Where I set a number from published models, or have no single source for a choice, I say so.
        </p>
      </header>

      {MODULES.map((mod) => {
        const rows = all.filter((item) => item.module === mod.id);
        if (!rows.length) return null;
        return (
          <section key={mod.id} id={`module-${mod.id}`}>
            <h2>{mod.title}</h2>
            <div className="tablescroll">
              <table className="sheet words stack paramtable">
                <thead>
                  <tr>
                    <th scope="col">Parameter</th>
                    <th scope="col">Value</th>
                    <th scope="col">Kind</th>
                    <th scope="col">Source</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.id} id={row.id}>
                      <td>{row.name}</td>
                      <td data-label="Value">{row.display}</td>
                      <td data-label="Kind">{KIND_LABELS[row.provenance]}</td>
                      <td data-label="Source">
                        {row.source ? (
                          <>
                            {row.source}
                            {row.notes ? <span className="cite">{row.notes}</span> : null}
                          </>
                        ) : (
                          row.notes
                        )}
                        <span className="cite">
                          <code>
                            {row.source_file} ({row.source_symbol})
                          </code>
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      })}

      <p className="note">
        Machine-readable JSON: <a href={`${API_BASE}/parameters`}>{API_BASE}/parameters</a>. See{" "}
        <Link href="/methods">Methods</Link> for how these enter a score and <Link href="/audit">Audit</Link> for how
        far the scores are from published estimates.
      </p>
    </>
  );
}
