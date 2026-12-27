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
  singleFigure,
  yearRows,
  type YearRow,
} from "@/lib/scoreparts";
import type { Credibility, ScoreResult } from "@/lib/types";

export function Checked({
  cred,
  point,
  window,
  measured,
  baseline,
  published,
  id,
}: {
  cred: Credibility | null;
  point: number;
  window: string;
  /** The older law or tariffs the score is measured against, when it is not the CBO baseline. */
  measured?: string | null;
  /** The CBO projection the score is made on, "February 2026". */
  baseline?: string | null;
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
        {checkedSentence(cred, point, window, measured, baseline)}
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
      {/* Either sentence above already says what the caption would. */}
      {band === null && cred.caption ? <p>{cred.caption}</p> : null}
    </section>
  );
}

/**
 * One row per fiscal year from prepared rows.
 * Every column after Revenue is in the deficit convention, so conventional + macro + debt service = dynamic.
 * A proposal scored with one figure a year has no revenue columns, which would all read $0.0B.
 */
export function YearRowsTable({ rows }: { rows: YearRow[] }) {
  return (
    <>
      <YearRowsGrid rows={rows} />
      <YearRowsNote rows={rows} />
    </>
  );
}

function YearRowsGrid({ rows }: { rows: YearRow[] }) {
  const single = singleFigure(rows);
  const spending = !single && hasOther(rows);
  const deficitCols = spending ? 5 : 4;
  return (
    <div className="tablewrap">
      <table className="sheet">
        <colgroup>
          <col />
        </colgroup>
        {single ? null : <colgroup span={2} />}
        <colgroup span={deficitCols} />
        <thead>
          <tr>
            <td />
            {single ? null : (
              <th scope="colgroup" colSpan={2} className="grouphead">
                Revenue (+ is more revenue)
              </th>
            )}
            <th scope="colgroup" colSpan={deficitCols} className={single ? "grouphead" : "grouphead groupstart"}>
              Deficit (+ adds to the deficit)
            </th>
          </tr>
          <tr>
            <th scope="col">Fiscal year</th>
            {single ? null : (
              <>
                <th scope="col">Revenue, static</th>
                <th scope="col">Behavioral response</th>
              </>
            )}
            {spending ? (
              <th scope="col" className="groupstart">
                Spending
              </th>
            ) : null}
            <th scope="col" className={single || spending ? undefined : "groupstart"}>
              Deficit, conventional
            </th>
            <th scope="col">Revenue feedback, deficit</th>
            <th scope="col">Debt service</th>
            <th scope="col">Deficit, dynamic</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.year}>
              <td>{row.year}</td>
              {single ? null : (
                <>
                  <td>{money(row.revenue)}</td>
                  <td>{money(row.behavioral)}</td>
                </>
              )}
              {spending ? <td className="groupstart">{money(row.other)}</td> : null}
              <td className={single || spending ? undefined : "groupstart"}>{money(row.conventional)}</td>
              <td>{money(row.macro)}</td>
              <td>{row.debtService === null ? "" : money(row.debtService)}</td>
              <td>{row.dynamic === null ? "" : money(row.dynamic)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** How the columns add up. Outside the box the table slides in, so it stays put on a phone. */
function YearRowsNote({ rows }: { rows: YearRow[] }) {
  const single = singleFigure(rows);
  const spending = !single && hasOther(rows);
  return (
    <p className="note">
      {single
        ? "The calculator reports this effect on the deficit as one figure a year, so there are no revenue columns."
        : `The conventional deficit is minus the sum of the two revenue columns${spending ? ", plus spending" : ""}.`}{" "}
      The dynamic deficit adds revenue feedback and debt service.
    </p>
  );
}

/**
 * One row per fiscal year: the conventional path from ``c``, the dynamic columns from ``d``.
 * Every column after Revenue is in the deficit convention, so conventional + macro + debt service = dynamic.
 */
export function YearTable({ c, d }: { c: ScoreResult; d: ScoreResult }) {
  return <YearRowsTable rows={yearRows(c, d)} />;
}
