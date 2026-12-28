import { partsColumns, partsIntro, partsNote } from "@/lib/billParts";
import { money } from "@/lib/format";
import type { BillPartsView } from "@/lib/types";

/** A whole bill's or law's score by part, beside the organizations that print theirs. */
export function BillParts({ parts, id }: { parts: BillPartsView; id: string }) {
  const columns = partsColumns(parts);
  return (
    <section className="chart" id={id}>
      <h2>Part by part</h2>
      <p className="sentence">{partsIntro(parts)}</p>
      <div className="tablewrap">
        <table className="sheet named billparts">
          <thead>
            <tr>
              <th scope="col">Part of the {parts.whole}</th>
              {columns.map(({ name, years, href }) => (
                <th scope="col" key={`${name} ${years}`}>
                  {href ? <a href={href}>{name}</a> : name}
                  {years ? <>, <span className="yearspan">{years}</span></> : null}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {parts.rows.map((row, i) => (
              <tr key={row.name}>
                <td>{row.name}</td>
                {columns.map(({ name, years, amounts }) => (
                  <td className="num" key={`${name} ${years}`}>
                    {money(amounts[i])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td>The whole {parts.whole}</td>
              {columns.map(({ name, years, total }) => (
                <td className="num" key={`${name} ${years}`}>
                  {money(total)}
                </td>
              ))}
            </tr>
          </tfoot>
        </table>
      </div>
      <p className="note">{partsNote(parts)}</p>
    </section>
  );
}
