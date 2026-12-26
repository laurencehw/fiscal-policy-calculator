import { longDate } from "@/lib/share";
import { STATUS, billNumber, deficitEffect, dollars } from "@/lib/tracker";
import type { TrackerRow } from "@/lib/types";

function Row({ row }: { row: TrackerRow }) {
  const { estimate } = row;
  const effect = estimate.deficit_millions;
  const later = estimate.later_appropriations_millions;
  return (
    <tr>
      <td className="billtitle">
        {row.url ? <a href={row.url}>{billNumber(row)}</a> : billNumber(row)} <span>{row.name}</span>
        {row.note && row.note_url ? (
          <span className="note">
            {row.note} <a href={row.note_url}>Source</a>
          </span>
        ) : null}
      </td>
      <td data-label="Status">
        <div>
          {STATUS[row.status] ?? row.status}
          {row.latest_action_date ? (
            <span className="note">
              {row.law ? `P.L. ${row.law}, ` : "Last step "}
              {longDate(row.latest_action_date)}
            </span>
          ) : null}
        </div>
      </td>
      <td data-label="CBO&apos;s estimate">
        <div>
          <a href={estimate.url}>{longDate(estimate.published)}</a>
          <span className="note">{estimate.version}</span>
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
export function TrackerList({ rows }: { rows: TrackerRow[] }) {
  return (
    <div className="tablescroll">
      <table className="sheet bills">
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
            <Row key={row.id} row={row} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
