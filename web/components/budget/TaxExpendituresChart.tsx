"use client";

import Link from "next/link";
import { formatIsoDate } from "@/lib/debtHolders";
import {
  formatTaxExpAxisTick,
  formatTaxExpBarDollars,
  formatTaxExpProvisionDollars,
  NO_MATCHING_OUTLAY_LABEL,
  type TaxExpenditureBarGeometry,
  type TaxExpenditureProvisionView,
  type TaxExpendituresModel,
} from "@/lib/taxExpenditures";

function ProvisionPresetLinks({ item }: { item: TaxExpenditureProvisionView }) {
  if (item.presets.length === 0) return null;
  const label = item.presets.length === 1 ? "Scored proposal:" : "Scored proposals:";
  return (
    <span className="te-preset-links">
      <span className="te-preset-label">{label}</span>{" "}
      {item.presets.map((link, idx) => (
        <span key={link.id}>
          {idx > 0 ? ", " : null}
          <Link href={link.href}>{link.name}</Link>
        </span>
      ))}
    </span>
  );
}

function BarTrack({
  bar,
  kind,
  zeroPct,
  scaleMin,
  scaleMax,
  ticks,
  missingLabel,
}: {
  bar: TaxExpenditureBarGeometry | null;
  kind: "outlays" | "te";
  zeroPct: number;
  scaleMin: number;
  scaleMax: number;
  ticks: number[];
  missingLabel?: string;
}) {
  const span = scaleMax - scaleMin;
  const zeroRightPct = 100 - zeroPct;
  const widthCss =
    bar && Math.abs(bar.value) > 0 ? `max(3px, ${bar.widthPct.toFixed(4)}%)` : "0px";

  return (
    <div className="te-track">
      {ticks.map((tick) => {
        const pct = span > 0 ? ((tick - scaleMin) / span) * 100 : 0;
        const isZero = tick === 0;
        return (
          <span
            key={`grid-${tick}`}
            aria-hidden="true"
            className={isZero ? "te-gridline te-gridline-zero" : "te-gridline"}
            style={{ left: `${pct.toFixed(4)}%` }}
          />
        );
      })}

      {bar ? (
        <>
          <span
            aria-hidden="true"
            className={`te-bar ${kind === "outlays" ? "te-bar-outlays" : "te-bar-te"}${bar.isNegative ? " is-negative" : ""}`}
            style={
              bar.isNegative
                ? { right: `${zeroRightPct.toFixed(4)}%`, width: widthCss }
                : { left: `${zeroPct.toFixed(4)}%`, width: widthCss }
            }
          />
          {bar.labelInside ? (
            <span
              className="te-bar-desktop-val is-inside"
              style={{ right: `calc(${(100 - bar.endPct).toFixed(4)}% + 8px)` }}
            >
              {bar.formatted}
            </span>
          ) : bar.isNegative ? (
            <span
              className="te-bar-desktop-val is-negative"
              style={{ right: `calc(${zeroRightPct.toFixed(4)}% + ${widthCss} + 6px)` }}
            >
              {bar.formatted}
            </span>
          ) : (
            <span
              className="te-bar-desktop-val"
              style={{ left: `calc(${zeroPct.toFixed(4)}% + ${widthCss} + 6px)` }}
            >
              {bar.formatted}
            </span>
          )}
        </>
      ) : missingLabel ? (
        <span
          className="te-bar-desktop-val is-missing"
          style={{ left: `calc(${zeroPct.toFixed(4)}% + 8px)` }}
        >
          {missingLabel}
        </span>
      ) : null}
    </div>
  );
}

export function TaxExpendituresChart({ model }: { model: TaxExpendituresModel }) {
  const span = model.scaleMax - model.scaleMin;

  return (
    <div className="te-wrap">
      {model.summarySentences.length > 0 ? (
        <div className="te-sentences">
          {model.summarySentences.map((sentence) => (
            <p key={sentence} className="sentence">
              {sentence}
            </p>
          ))}
        </div>
      ) : null}

      <div className="te-layout">
        <div className="te-chart" role="group" aria-label={model.ariaLabel}>
          <div className="te-scale-header">
            <div className="te-series-strip">
              <span className="te-series-item">
                <span className="te-swatch te-swatch-outlays" aria-hidden="true" />
                <span>Direct outlays (FY{model.outlaysYear} actual, Treasury MTS)</span>
              </span>
              <span className="te-series-item">
                <span className="te-swatch te-swatch-te" aria-hidden="true" />
                <span>Tax expenditures (FY{model.year} Treasury estimate, plain sum)</span>
              </span>
            </div>

            <div className="te-axis-row" aria-hidden="true">
              <span className="te-axis-spacer" />
              <div className="te-axis-track">
                {model.scaleTicks.map((tick, idx) => {
                  const pct = span > 0 ? ((tick - model.scaleMin) / span) * 100 : 0;
                  const isFirst = idx === 0;
                  const isLast = idx === model.scaleTicks.length - 1;
                  const isZero = tick === 0;
                  const isMinor =
                    !isFirst && !isLast && !isZero && Math.abs(tick) % 1000 !== 0;
                  const alignClass = isFirst
                    ? "is-start"
                    : isLast
                      ? "is-end"
                      : "is-mid";
                  return (
                    <span
                      key={`tick-${tick}`}
                      className={`te-tick ${alignClass}${isZero ? " is-zero" : ""}${isMinor ? " is-minor" : ""}`}
                      style={{ left: `${pct.toFixed(4)}%` }}
                    >
                      {formatTaxExpAxisTick(tick)}
                    </span>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="te-fn-list">
            {model.functions.map((fn) => (
              <div key={fn.name} className="te-fn-row">
                <div className="te-fn-head">
                  <h3>{fn.name}</h3>
                  {fn.outlaysNote ? <span className="te-fn-note">{fn.outlaysNote}</span> : null}
                </div>

                <div className="te-bars">
                  <div className="te-bar-line">
                    <div className="te-bar-rowhead">
                      <span className="te-bar-label">Direct outlays (actual)</span>
                      <span
                        className={`te-bar-mobile-val${fn.outlaysFormatted === null ? " is-missing" : ""}`}
                      >
                        {fn.outlaysFormatted ?? NO_MATCHING_OUTLAY_LABEL}
                      </span>
                    </div>
                    <BarTrack
                      bar={fn.outlaysBar}
                      kind="outlays"
                      zeroPct={model.zeroPct}
                      scaleMin={model.scaleMin}
                      scaleMax={model.scaleMax}
                      ticks={model.scaleTicks}
                      missingLabel={NO_MATCHING_OUTLAY_LABEL}
                    />
                  </div>

                  <div className="te-bar-line">
                    <div className="te-bar-rowhead">
                      <span className="te-bar-label">Tax expenditures (estimate, sum)</span>
                      <span className="te-bar-mobile-val">{fn.teSumFormatted}</span>
                    </div>
                    <BarTrack
                      bar={fn.teBar}
                      kind="te"
                      zeroPct={model.zeroPct}
                      scaleMin={model.scaleMin}
                      scaleMax={model.scaleMax}
                      ticks={model.scaleTicks}
                    />
                  </div>
                </div>

                <details className="te-details">
                  <summary>{fn.detailsSummary}</summary>
                  <div className="te-details-body">
                    <ul className="te-top-list">
                      {fn.topProvisions.map((item) => (
                        <li key={item.line}>
                          <div className="te-top-main">
                            <span className="te-top-name">
                              {item.name}
                              {item.footnotes.length > 0 ? (
                                <span className="te-fn-mark"> ({item.footnotes.join(", ")})</span>
                              ) : null}
                            </span>
                            <span className="te-top-val">{item.formattedValue}</span>
                          </div>
                          <ProvisionPresetLinks item={item} />
                        </li>
                      ))}
                    </ul>

                    {fn.otherLinkedProvisions.length > 0 ? (
                      <div className="te-other-links">
                        <p className="te-other-links-head">Other provisions with scored proposals</p>
                        <ul className="te-top-list">
                          {fn.otherLinkedProvisions.map((item) => (
                            <li key={`linked-${item.line}`}>
                              <div className="te-top-main">
                                <span className="te-top-name">
                                  {item.name}
                                  {item.footnotes.length > 0 ? (
                                    <span className="te-fn-mark">
                                      {" "}
                                      ({item.footnotes.join(", ")})
                                    </span>
                                  ) : null}
                                </span>
                                <span className="te-top-val">{item.formattedValue}</span>
                              </div>
                              <ProvisionPresetLinks item={item} />
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                </details>
              </div>
            ))}
          </div>
        </div>

        <aside className="te-caveat" aria-label="Tax expenditure accounting caveat">
          <h3 className="te-caveat-head">How to read these totals</h3>
          <p className="note">{model.caveat}</p>
        </aside>
      </div>

      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="te-numbers-tables">
          <p className="scrollhint">Swipe horizontally to see all columns.</p>
          {model.functions.map((fn) => (
            <div key={`table-${fn.name}`} className="te-fn-tableblock">
              <div className="tablewrap">
                <table className="sheet te-table">
                  <caption className="te-table-caption">
                    {fn.name}: FY{model.year} income tax expenditure estimates ($ billions, per
                    year)
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Line</th>
                      <th scope="col" className="text">
                        Provision
                      </th>
                      {fn.hasGroups ? (
                        <th scope="col" className="text">
                          Group
                        </th>
                      ) : null}
                      <th scope="col">FY{model.year} estimate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fn.provisions.map((item) => (
                      <tr key={`row-${fn.name}-${item.line}`}>
                        <td>{item.line}</td>
                        <td className="text te-prov-cell">
                          <span>
                            {item.name}
                            {item.footnotes.length > 0 ? (
                              <span className="te-fn-mark"> ({item.footnotes.join(", ")})</span>
                            ) : null}
                          </span>
                          {item.presets.length > 0 ? (
                            <span className="te-table-links">
                              <ProvisionPresetLinks item={item} />
                            </span>
                          ) : null}
                        </td>
                        {fn.hasGroups ? (
                          <td className="text te-group-cell">{item.group ?? ""}</td>
                        ) : null}
                        <td>{item.formattedValue}</td>
                      </tr>
                    ))}
                    <tr className="sankey-table-total">
                      <th
                        scope="row"
                        colSpan={fn.hasGroups ? 3 : 2}
                        className="budget-comp-rowhead"
                      >
                        Plain sum of {fn.provisionCount} provisions (not additive)
                      </th>
                      <td>{formatTaxExpProvisionDollars(fn.teSum)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <p className="note">
                Direct outlays (FY{model.outlaysYear} actual, Treasury MTS Table 9):{" "}
                {fn.outlays !== null
                  ? `${formatTaxExpBarDollars(fn.outlays, { trillions: false })}.${fn.outlaysNote ? ` ${fn.outlaysNote}` : ""}`
                  : (fn.outlaysNote ?? `${NO_MATCHING_OUTLAY_LABEL}.`)}
              </p>
            </div>
          ))}
        </div>
      </details>

      <div className="budget-notes">
        <p className="note">
          Tax expenditures: {model.source.publisher}, {model.source.title}, {model.source.table}{" "}
          (FY{model.year} estimates, per year). Direct outlays: {model.outlaysSource.publisher}{" "}
          (FY{model.outlaysYear} actuals, record date {formatIsoDate(model.outlaysSource.record_date)}, per year).
        </p>
        <p className="note">
          Footnote markers in parentheses match Treasury&apos;s Table 1 notes.
        </p>
      </div>
    </div>
  );
}
