import { longDate } from "@/lib/share";
import { STATUS, billNumber, deficitEffect, dollars, statusNote } from "@/lib/tracker";
import type { TrackerRow } from "@/lib/types";

function Row({ row, lastRead }: { row: TrackerRow; lastRead: string | null }) {
  const { estimate, newer_estimate: newer } = row;
  const effect = estimate.deficit_millions;
  const later = estimate.later_appropriations_millions;
  const underStatus = statusNote(row, lastRead);
  return (
    <tr>
      <td className="billtitle">
        <a href={row.url}>{billNumber(row)}</a> <span>{row.name}</span>
        {row.note && row.note_url ? (
          <span className="note">
            {row.note} <a href={row.note_url}>Source</a>
          </span>
        ) : null}
      </td>
      <td data-label="Status">
        <div>
          {row.status ? STATUS[row.status] : "Not checked yet"}
          {underStatus ? <span className="note">{underStatus}</span> : null}
        </div>
      </td>
      <td data-label="CBO&apos;s estimate">
        <div>
          <a href={estimate.url}>{longDate(estimate.published)}</a>
          <span className="note">{estimate.version}</span>
          {newer ? (
            <span className="note">
              CBO published <a href={newer.url}>a newer estimate</a> on {longDate(newer.published)}, and I have not read
              it yet.
            </span>
          ) : null}
        </div>
      </td>
      <td data-label="Effect on the deficit" className={effect > 0 ? "adds" : effect < 0 ? "reduces" : undefined}>
        <div>
          {deficitEffect(effect)}
          <span className="note">
            {estimate.first_year}–{estimate.last_year}
            {later ? `, and ${dollars(later)} that needs later appropriations` : ""}
          </span>
        </div>
      </td>
    </tr>
  );
}

/** The bills on the checked list, in the export's order: largest effect first. */
export function TrackerList({ rows, lastRead }: { rows: TrackerRow[]; lastRead: string | null }) {
  return (
    <div className="tablescroll">
      <table className="sheet bills stack">
        <thead>
          <tr>
            <th scope="col">Bill</th>
            <th scope="col">Status</th>
            <th scope="col">CBO&apos;s estimate</th>
            <th scope="col">Effect on the deficit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <Row key={row.id} row={row} lastRead={lastRead} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
