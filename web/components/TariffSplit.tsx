import { money } from "@/lib/format";
import type { TariffPart, TariffSplit as Split } from "@/lib/types";

/** A tariff score split by tariff, where it covers more than one, and by where the goods come from. */
export function TariffSplit({ split, id }: { split: Split; id: string }) {
  const several = split.by_tariff.length > 0;
  return (
    <section className="chart" id={id}>
      <h2>{several ? "By tariff and by country" : "By country"}</h2>
      <p className="sentence">
        {several
          ? "The ten-year score, split by the tariffs it covers and by the country the goods come from."
          : "The ten-year score, split by the country the goods come from."}{" "}
        The importer in the United States pays the duty.
      </p>
      <div className="twotables">
        {several ? <Parts heading="Tariff" parts={split.by_tariff} /> : null}
        <Parts heading="Goods from" parts={split.by_country} />
      </div>
      {several ? (
        <p className="note">The score on a good that pays two of these tariffs is divided in proportion to their rates.</p>
      ) : null}
    </section>
  );
}

function Parts({ heading, parts }: { heading: string; parts: TariffPart[] }) {
  const total = parts.reduce((sum, part) => sum + part.ten_year, 0);
  return (
    <table className="sheet">
      <thead>
        <tr>
          <th scope="col">{heading}</th>
          <th scope="col">Ten years</th>
          <th scope="col">Share</th>
        </tr>
      </thead>
      <tbody>
        {parts.map((part) => (
          <tr key={part.name}>
            <td>{part.name}</td>
            <td className="num">{money(part.ten_year)}</td>
            <td className="num">{((100 * part.ten_year) / total).toFixed(0)}%</td>
          </tr>
        ))}
      </tbody>
      <tfoot>
        <tr>
          <td>Total</td>
          <td className="num">{money(total)}</td>
          <td className="num">100%</td>
        </tr>
      </tfoot>
    </table>
  );
}
