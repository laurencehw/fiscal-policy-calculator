import { partsIntro, partsNote, partsTotals } from "@/lib/billParts";
import { money } from "@/lib/format";
import type { BillPartsView } from "@/lib/types";

/** A whole bill's score by part, beside the organizations that print theirs. */
export function BillParts({ parts, id }: { parts: BillPartsView; id: string }) {
  const totals = partsTotals(parts);
  return (
    <section className="chart" id={id}>
      <h2>Part by part</h2>
      <p className="sentence">{partsIntro(parts)}</p>
      <div className="tablewrap">
        <table className="sheet billparts">
          <thead>
            <tr>
              <th scope="col">Part of the bill</th>
              <th scope="col">Calculator</th>
              {parts.sources.map((source) => (
                <th scope="col" key={source.url}>
                  <a href={source.url}>{source.name}</a>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {parts.rows.map((row) => (
              <tr key={row.name}>
                <td>{row.name}</td>
                <td className="num">{money(row.ten_year)}</td>
                {row.published.map((amount, i) => (
                  <td className="num" key={parts.sources[i].url}>
                    {money(amount)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td>The whole bill</td>
              <td className="num">{money(totals.mine)}</td>
              {totals.published.map((amount, i) => (
                <td className="num" key={parts.sources[i].url}>
                  {money(amount)}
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
