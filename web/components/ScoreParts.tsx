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

/**
 * What a check says besides its gap: the published estimate in its own words, whether the calculator was tuned
 * to it, the nearest figures where the policy has no score of its own, and the error range or why there is none.
 */
export function CheckNotes({
  cred,
  published = "",
  build = "",
  id,
}: {
  cred: Credibility;
  published?: string;
  /** Which of the two figures Build's sum of list prices uses, where they differ. */
  build?: string;
  id?: string;
}) {
  const lead = [published, checkedExtraNote(cred)].filter(Boolean).join(" ");
  return (
    <div className="checknotes" id={id}>
      {lead ? <p>{lead}</p> : null}
      <CheckRange cred={cred} />
      {build ? <p>{build}</p> : null}
    </div>
  );
}

function CheckRange({ cred }: { cred: Credibility }) {
  const band = bandLine(cred);
  if (band?.kind === "range") return <p>{band.text}</p>;
  if (band?.kind === "withheld") {
    return (
      <p>
        {band.text} <Link href={band.href}>{band.linkText}</Link>.
      </p>
    );
  }
  // Either sentence above already says what the caption would.
  return cred.caption ? <p>{cred.caption}</p> : null;
}

export function Checked({
  cred,
  point,
  window,
  measured,
  baseline,
  published,
  estimate = "",
  heading,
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
  /** The proposal's own sentence on its published estimate, where the page has one. */
  estimate?: string;
  /** Set where the check is a section of its page. Without it, it is a box beside a result. */
  heading?: string;
  id?: string;
}) {
  if (!cred) return null;
  const extra = checkedExtraNote(cred);
  const closest = closestFigures(cred);
  return (
    <section className={heading ? "checked sectioned" : "checked"} id={id} aria-label={heading ?? "Checked against"}>
      {heading ? <h2>{heading}</h2> : <span className="tag">Checked against</span>}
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
      {estimate ? <p>{estimate}</p> : null}
      <CheckRange cred={cred} />
    </section>
  );
}

/**
 * One row per fiscal year from prepared rows.
 * Every column after Revenue is in the deficit convention, so the last one is the sum of those from Conventional on.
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
  const lines = rows[0]?.lines ?? [];
  const deficitCols = (spending ? 3 : 2) + lines.length;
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
                <th scope="col">Static</th>
                <th scope="col">Behavioral response</th>
              </>
            )}
            {spending ? (
              <th scope="col" className="groupstart">
                Spending
              </th>
            ) : null}
            <th scope="col" className={single || spending ? undefined : "groupstart"}>
              Conventional
            </th>
            {lines.map((line) => (
              <th scope="col" key={line.key}>
                {line.label}
              </th>
            ))}
            <th scope="col">With economic feedback</th>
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
              {lines.map(({ key }) => {
                const line = row.lines.find((item) => item.key === key);
                return <td key={key}>{line ? money(line.value) : ""}</td>;
              })}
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
      The last column adds revenue feedback and interest to the conventional deficit.
    </p>
  );
}

/** One row per fiscal year: the conventional path from ``c``, the columns with economic feedback from ``d``. */
export function YearTable({ c, d }: { c: ScoreResult; d: ScoreResult }) {
  return <YearRowsTable rows={yearRows(c, d)} />;
}
