import { KeepYears } from "@/components/KeepYears";
import { yearsText } from "@/lib/comparisonYears";
import {
  LAW_LABELS,
  REASONS,
  basisText,
  figureText,
  reasonsFor,
  recordLabel,
  recordTag,
  tableRows,
  type CalculatorLawVintage,
} from "@/lib/houses";
import { REPO_URL } from "@/lib/site";
import type { FigureTierKey } from "@/lib/tiers";
import type { DivergenceReasonCode, PresetEstimates } from "@/lib/types";

const REASON_ORDER = Object.keys(REASONS) as DivergenceReasonCode[];

/** The published estimates of one proposal that the owner has checked. Shared by HouseStrip and /estimates. */
export function EstimatesTable({
  estimates,
  budgetWindow,
  tierKey,
  lawVintage = "current_law_pl119_21",
  caption = "Published figures for this proposal that have had a second check",
}: {
  estimates: PresetEstimates;
  budgetWindow: string;
  tierKey: FigureTierKey;
  lawVintage?: CalculatorLawVintage | null;
  caption?: string;
}) {
  const calibratedIds = estimates.calibration?.estimate_ids ?? [];
  const calc = { window: budgetWindow, lawVintage };
  const rows = tableRows(estimates.estimates).map((entry) => ({
    ...entry,
    reasons: reasonsFor(entry.record, calc),
  }));

  return (
    <table className="sheet words stack esttable">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Organization</th>
          <th scope="col" className="num">
            Published score
          </th>
          <th scope="col">Years and law</th>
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
              <td className="num" data-label="Score">
                {figureText(record)}
              </td>
              <td data-label="Years and law">
                <span>{yearsText(record.window.label)}</span>
                <span className="estsub">{LAW_LABELS[record.law_vintage]}</span>
              </td>
              <td data-label="Basis">{basisText(record)}</td>
              <td data-label="Why it differs">
                {reasons.length > 0 ? (
                  <ul className="reasons">
                    {reasons.map((reason, index) => (
                      <li key={`${reason.code}-${index}`} data-reason={reason.code}>
                        <strong>{reason.label}.</strong> <KeepYears text={reason.summary} />
                      </li>
                    ))}
                  </ul>
                ) : (
                  "No reason recorded yet."
                )}
              </td>
              <td className="estsource" data-label="Source">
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
  );
}

/** Collapsible definitions of the divergence reasons shown on a preset page or the index. */
export function ReasonKey({ codes }: { codes: readonly DivergenceReasonCode[] }) {
  const ordered = REASON_ORDER.filter((code) => codes.includes(code));
  if (ordered.length === 0) return null;
  return (
    <details className="reasonkey">
      <summary>What the reasons mean</summary>
      <dl>
        {ordered.map((code) => (
          <div key={code}>
            <dt>{REASONS[code].label}</dt>
            <dd>{REASONS[code].definition}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

/** Issue-template link for reporting a newer or missing published score. */
export function SuggestEstimateNote() {
  const suggestHref = `${REPO_URL}/issues/new?template=published-estimate.yml`;
  return (
    <p className="note estsuggest">
      Know of a newer or missing published score?{" "}
      <a href={suggestHref} rel="noopener">
        Tell me
      </a>
      .
    </p>
  );
}
