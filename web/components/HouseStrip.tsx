import Link from "next/link";
import { EstimatesTable, ReasonKey, SuggestEstimateNote } from "@/components/EstimatesTable";
import { yearsText } from "@/lib/comparisonYears";
import { money } from "@/lib/format";
import {
  estimatesSummary,
  figureText,
  missingComparisonNote,
  plottedRecords,
  reasonsFor,
  recordLabel,
  recordTag,
  statusNote,
  stripLayout,
  type CalculatorLawVintage,
} from "@/lib/houses";
import type { PublishedScore } from "@/lib/scoreparts";
import { FIGURE_TIERS, type FigureTierKey } from "@/lib/tiers";
import type { DivergenceReasonCode, PresetEstimates } from "@/lib/types";

/** Where this calculator's score sits among published estimates from outside organizations. */
export function HouseStrip({
  estimates,
  modelBillions,
  budgetWindow,
  tierKey,
  lawVintage = "current_law_pl119_21",
  comparison = null,
  id,
}: {
  estimates: PresetEstimates;
  modelBillions: number;
  budgetWindow: string;
  tierKey: FigureTierKey;
  lawVintage?: CalculatorLawVintage | null;
  /** The published figure this page is compared with, when it has one. */
  comparison?: PublishedScore | null;
  id?: string;
}) {
  const records = estimates.estimates;
  if (records.length < 2) return null;

  const plotted = plottedRecords(records);
  const layout = stripLayout(plotted, modelBillions);
  const calibratedIds = estimates.calibration?.estimate_ids ?? [];
  const calc = { window: budgetWindow, lawVintage };

  const presentReasons = new Set<DivergenceReasonCode>();
  for (const record of records) {
    for (const reason of reasonsFor(record, calc)) presentReasons.add(reason.code);
  }
  const usedReasons = [...presentReasons];
  const note = statusNote(records);
  const missing = missingComparisonNote(records, comparison);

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
                  {yearsText(row.record.window.label)}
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
        Each row is from that organization&apos;s most recent publication on file, with the years it covers. Positive
        figures add to the deficit, and negative ones reduce it. Earlier editions are in the table.
      </p>
      {missing ? <p className="note">{missing}</p> : null}
      {estimates.calibration ? <p className="note">{estimates.calibration.note}</p> : null}
      <div className="tablewrap">
        <EstimatesTable
          estimates={estimates}
          budgetWindow={budgetWindow}
          tierKey={tierKey}
          lawVintage={lawVintage}
        />
      </div>
      <ReasonKey codes={usedReasons} />
      {note ? <p className="note">{note}</p> : null}
      <p className="note estall">
        <Link href="/estimates">All published estimates</Link>
      </p>
      <SuggestEstimateNote />
    </section>
  );
}
