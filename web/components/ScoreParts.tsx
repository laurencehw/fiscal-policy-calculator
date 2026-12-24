// Pieces of a score page shared by Explore (static) and Tailor (live).
import Link from "next/link";
import { EstimateTag } from "@/components/EstimateTag";
import { money } from "@/lib/format";
import type { EstimateIdentity } from "@/lib/identity";
import {
  bandLine,
  checkedExtraNote,
  checkedSentence,
  closestFigures,
  closestLabel,
  hasOther,
  yearRows,
  type YearRow,
} from "@/lib/scoreparts";
import type { Credibility, ScoreResult } from "@/lib/types";

export function Checked({
  cred,
  point,
  window,
  published,
  id,
}: {
  cred: Credibility | null;
  point: number;
  window: string;
  published?: EstimateIdentity | null;
  id?: string;
}) {
  if (!cred) return null;
  const extra = checkedExtraNote(cred);
  const band = bandLine(cred);
  const closest = closestFigures(cred);
  return (
    <section className="checked" id={id} aria-label="Checked against">
      <span className="tag">Checked against</span>
      {published ? <EstimateTag identity={published} /> : null}
      <p>
        {checkedSentence(cred, point, window)}
        {extra ? ` ${extra}` : ""}
      </p>
      {closest.length ? (
        <div className="closest">
          <p>{closestLabel(closest)}:</p>
          <ul>
            {closest.map((figure) => (
              <li key={figure.url}>
                <a href={figure.url}>{figure.source}</a>. {figure.text}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {band?.kind === "range" ? <p>{band.text}</p> : null}
      {band?.kind === "withheld" ? (
        <p>
          {band.text} <Link href={band.href}>{band.linkText}</Link>.
        </p>
      ) : null}
      {/* The withheld sentence above already carries the caption's reason. */}
      {band?.kind === "withheld" ? null : <p className="note">{cred.caption}</p>}
    </section>
  );
}

/**
 * One row per fiscal year from prepared rows.
 * Every column after Revenue is in the deficit convention, so conventional + macro + debt service = dynamic.
 */
export function YearRowsTable({ rows }: { rows: YearRow[] }) {
  const other = hasOther(rows);
  const deficitCols = other ? 5 : 4;
  return (
    <div className="tablewrap">
      <table className="sheet">
        <colgroup>
          <col />
        </colgroup>
        <colgroup span={2} />
        <colgroup span={deficitCols} />
        <thead>
          <tr>
            <td />
            <th scope="colgroup" colSpan={2} className="grouphead">
              Revenue (+ is more revenue)
            </th>
            <th scope="colgroup" colSpan={deficitCols} className="grouphead groupstart">
              Deficit (+ adds to the deficit)
            </th>
          </tr>
          <tr>
            <th scope="col">Fiscal year</th>
            <th scope="col">Revenue, static</th>
            <th scope="col">Behavioral response</th>
            {other ? (
              <th scope="col" className="groupstart">
                Outlays and other
              </th>
            ) : null}
            <th scope="col" className={other ? undefined : "groupstart"}>
              Deficit, conventional
            </th>
            <th scope="col">Macro feedback, deficit</th>
            <th scope="col">Debt service</th>
            <th scope="col">Deficit, dynamic</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.year}>
              <td>{row.year}</td>
              <td>{money(row.revenue)}</td>
              <td>{money(row.behavioral)}</td>
              {other ? <td className="groupstart">{money(row.other)}</td> : null}
              <td className={other ? undefined : "groupstart"}>{money(row.conventional)}</td>
              <td>{money(row.macro)}</td>
              <td>{row.debtService === null ? "" : money(row.debtService)}</td>
              <td>{row.dynamic === null ? "" : money(row.dynamic)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">
        The conventional deficit equals minus the two revenue columns{other ? ", plus outlays and other" : ""}. The
        dynamic deficit adds macro feedback and debt service.
      </p>
    </div>
  );
}

/**
 * One row per fiscal year: the conventional path from ``c``, the dynamic columns from ``d``.
 * Every column after Revenue is in the deficit convention, so conventional + macro + debt service = dynamic.
 */
export function YearTable({ c, d }: { c: ScoreResult; d: ScoreResult }) {
  return <YearRowsTable rows={yearRows(c, d)} />;
}
