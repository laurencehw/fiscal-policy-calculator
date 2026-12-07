import { money } from "@/lib/format";
import {
  LAW_LABELS,
  REASONS,
  basisText,
  estimatesSummary,
  figureText,
  plottedRecords,
  reasonsFor,
  recordLabel,
  recordTag,
  statusNote,
  stripLayout,
  tableRows,
  type CalculatorLawVintage,
} from "@/lib/houses";
import { REPO_URL } from "@/lib/site";
import { FIGURE_TIERS, type FigureTierKey } from "@/lib/tiers";
import type { DivergenceReasonCode, PresetEstimates } from "@/lib/types";

const REASON_ORDER = Object.keys(REASONS) as DivergenceReasonCode[];

/** Where this calculator's score sits among published estimates from outside organizations. */
export function HouseStrip({
  estimates,
  modelBillions,
  budgetWindow,
  tierKey,
  lawVintage = "current_law_pl119_21",
  id,
}: {
  estimates: PresetEstimates;
  modelBillions: number;
  budgetWindow: string;
  tierKey: FigureTierKey;
  lawVintage?: CalculatorLawVintage;
  id?: string;
}) {
  const records = estimates.estimates;
  if (records.length < 2) return null;

  const plotted = plottedRecords(records);
  const layout = stripLayout(plotted, modelBillions);
  const calibratedIds = estimates.calibration?.estimate_ids ?? [];
  const calc = { window: budgetWindow, lawVintage };
  const rows = tableRows(records).map((entry) => ({
    ...entry,
    reasons: reasonsFor(entry.record, calc),
  }));

  const presentReasons = new Set<DivergenceReasonCode>();
  for (const row of rows) {
    for (const reason of row.reasons) presentReasons.add(reason.code);
  }
  const usedReasons = REASON_ORDER.filter((code) => presentReasons.has(code));
  const note = statusNote(records);
  const suggestHref = `${REPO_URL}/issues/new?template=published-estimate.yml`;

  return (
    <section className="chart" id={id}>
      <div className="head">
        <h2>Among other estimates</h2>
      </div>
      <p className="units">{estimatesSummary(records)}</p>
      <div
        className="estrows"
        role="img"
        aria-label="This calculator among the published estimates. The table below gives every figure."
      >
        {layout.rows.map((row) => {
          const tag = recordTag(row.record, { tierKey, calibratedIds });
          return (
            <div className="estrow" key={row.record.estimate_id}>
              <span className="estname">
                {recordLabel(row.record)}
                <span className="estsub">
                  {row.record.window.label}
                  {tag ? `, ${tag}` : ""}
                </span>
              </span>
              <span className="esttrack" aria-hidden="true">
                {layout.zeroLeft !== null ? (
                  <span className="estzero" style={{ left: `${layout.zeroLeft}%` }} />
                ) : null}
                {row.rangeLeft !== undefined && row.rangeWidth !== undefined ? (
                  <span
                    className="estspan"
                    style={{ left: `${row.rangeLeft}%`, width: `${row.rangeWidth}%` }}
                  />
                ) : (
                  <span className="estdot" style={{ left: `${row.left}%` }} />
                )}
              </span>
              <span className="estvalue">{figureText(row.record)}</span>
            </div>
          );
        })}
        <div className="estrow estcalc">
          <span className="estname">
            This calculator
            {tierKey !== "none" ? (
              <>
                {" "}
                <span className="tag esttier">{FIGURE_TIERS[tierKey].badge}</span>
              </>
            ) : null}
            <span className="estsub">{budgetWindow}</span>
          </span>
          <span className="esttrack" aria-hidden="true">
            {layout.zeroLeft !== null ? (
              <span className="estzero" style={{ left: `${layout.zeroLeft}%` }}>
                <span className="estzerolabel">$0</span>
              </span>
            ) : null}
            <span className="estmodel" style={{ left: `${layout.modelLeft}%` }} />
          </span>
          <span className="estvalue">{money(modelBillions)}</span>
        </div>
      </div>
      <p className="note">
        Each row comes from that organization&apos;s most recent publication on file, with the window it covers.
        Negative reduces the deficit; positive adds to it. Earlier editions are in the table.
      </p>
      {estimates.calibration ? <p className="note">{estimates.calibration.note}</p> : null}
      <div className="tablewrap">
        <table className="sheet words esttable">
          <caption className="units">Every published figure on file for this proposal</caption>
          <thead>
            <tr>
              <th scope="col">Organization</th>
              <th scope="col" className="num">
                Published score
              </th>
              <th scope="col">Window and law</th>
              <th scope="col">Basis</th>
              <th scope="col">Why it differs from this calculator&apos;s figure</th>
              <th scope="col">Source</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ record, plotted: isPlotted, reasons }) => {
              const tag = recordTag(record, { tierKey, calibratedIds });
              return (
              <tr key={record.estimate_id}>
                <td>
                  <span>{recordLabel(record)}</span>
                  {tag ? <span className="estsub">{tag}</span> : null}
                  {record.publisher_label ? (
                    <span className="estsub">as tabulated by {record.publisher_label}</span>
                  ) : null}
                  {!isPlotted ? <span className="estsub">earlier edition</span> : null}
                </td>
                <td className="num">{figureText(record)}</td>
                <td>
                  <span>{record.window.label}</span>
                  <span className="estsub">{LAW_LABELS[record.law_vintage]}</span>
                </td>
                <td>{basisText(record)}</td>
                <td>
                  {reasons.length > 0 ? (
                    <ul className="reasons">
                      {reasons.map((reason, index) => (
                        <li key={`${reason.code}-${index}`} data-reason={reason.code}>
                          <strong>{reason.label}.</strong> {reason.summary}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    "No difference on file."
                  )}
                </td>
                <td className="estsource">
                  {record.provenance.url ? (
                    <a href={record.provenance.url} rel="noopener">
                      {record.document_title}
                    </a>
                  ) : (
                    <span>{record.document_title}</span>
                  )}
                  {record.provenance.page_or_table ? (
                    <span className="estsub">{record.provenance.page_or_table}</span>
                  ) : null}
                </td>
              </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {usedReasons.length > 0 ? (
        <details className="reasonkey">
          <summary>What the reasons mean</summary>
          <dl>
            {usedReasons.map((code) => (
              <div key={code}>
                <dt>{REASONS[code].label}</dt>
                <dd>{REASONS[code].definition}</dd>
              </div>
            ))}
          </dl>
        </details>
      ) : null}
      {note ? <p className="note">{note}</p> : null}
      <p className="note estsuggest">
        Know of a newer or missing published score?{" "}
        <a href={suggestHref} rel="noopener">
          Tell me
        </a>
        .
      </p>
    </section>
  );
}
