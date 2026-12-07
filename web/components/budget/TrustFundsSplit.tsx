"use client";

import { formatBudgetDollars } from "@/lib/anatomy";
import {
  formatSignedTrustDollars,
  formatTrustAxisTick,
  formatTrustBalanceStock,
  type TrustFundsSplitModel,
} from "@/lib/trustFunds";

const SVG_W = 960;
const SVG_H = 344;
const PLOT_LEFT = 78;
const PLOT_RIGHT = 924;
const PLOT_TOP = 88;
const PLOT_BOTTOM = 278;
const PLOT_H = PLOT_BOTTOM - PLOT_TOP;

const BAR_W = 86;
const FED_RCPT_X = 150;
const FED_OUT_X = 264;
const FED_CENTER_X = 250;

const TRUST_RCPT_X = 640;
const TRUST_OUT_X = 754;
const TRUST_CENTER_X = 740;

const ARROW_X0 = 382;
const ARROW_X1 = 608;
const ARROW_Y = 186;
const ARROW_MID_X = (ARROW_X0 + ARROW_X1) / 2;

function barY(value: number, scaleMax: number): number {
  const ratio = Math.max(0, Math.min(1, value / (scaleMax > 0 ? scaleMax : 1)));
  return PLOT_BOTTOM - ratio * PLOT_H;
}

function barHeight(value: number, scaleMax: number): number {
  const ratio = Math.max(0, Math.min(1, value / (scaleMax > 0 ? scaleMax : 1)));
  return Math.max(ratio * PLOT_H, value > 0 ? 2 : 0);
}

function MobileFlowRow({
  label,
  value,
  scaleMax,
  color,
}: {
  label: string;
  value: number;
  scaleMax: number;
  color: string;
}) {
  const widthPct = Math.max(0, Math.min(100, (value / (scaleMax > 0 ? scaleMax : 1)) * 100));
  return (
    <div className="trust-mobile-row">
      <div className="trust-mobile-rowhead">
        <span>{label}</span>
        <span className="fig">{formatBudgetDollars(value, { trillions: true })}</span>
      </div>
      <div className="trust-mobile-track" aria-hidden="true">
        <span className="trust-mobile-fill" style={{ width: `${widthPct}%`, background: color }} />
      </div>
    </div>
  );
}

export function TrustFundsSplit({ model }: { model: TrustFundsSplitModel }) {
  const fedRcptH = barHeight(model.federal.receipts, model.scaleMax);
  const fedRcptY = barY(model.federal.receipts, model.scaleMax);
  const fedOutH = barHeight(model.federal.outlays, model.scaleMax);
  const fedOutY = barY(model.federal.outlays, model.scaleMax);

  const trustRcptH = barHeight(model.trust.receipts, model.scaleMax);
  const trustRcptY = barY(model.trust.receipts, model.scaleMax);
  const trustOutH = barHeight(model.trust.outlays, model.scaleMax);
  const trustOutY = barY(model.trust.outlays, model.scaleMax);

  const fedRcptText = formatBudgetDollars(model.federal.receipts, { trillions: true });
  const fedOutText = formatBudgetDollars(model.federal.outlays, { trillions: true });
  const trustRcptText = formatBudgetDollars(model.trust.receipts, { trillions: true });
  const trustOutText = formatBudgetDollars(model.trust.outlays, { trillions: true });
  const interfundText = formatBudgetDollars(model.interfund, { trillions: true });
  const unifiedRcptText = formatBudgetDollars(model.unified.receipts, { trillions: true });
  const unifiedOutText = formatBudgetDollars(model.unified.outlays, { trillions: true });

  return (
    <div className="trust-split" aria-labelledby="trust-funds-heading">
      <div className="trust-split-head">
        <div className="budget-title">
          <h3 id="trust-funds-heading">{model.heading}</h3>
          <span className="budget-status">{model.headingBadge}</span>
        </div>
      </div>

      <div className="trust-split-sentences">
        <p className="sentence">{model.summarySentence}</p>
        {model.oasiSentence ? <p className="sentence">{model.oasiSentence}</p> : null}
      </div>

      {/* Desktop SVG: two columns on one shared dollar scale, with the interfund transactions arrow */}
      <div className="trust-split-desktop">
        <svg
          className="trust-split-svg"
          viewBox={`0 0 ${SVG_W} ${SVG_H}`}
          role="img"
          aria-label={model.ariaLabel}
        >
          {/* Column headings */}
          <text x={FED_CENTER_X} y={24} textAnchor="middle" className="trust-svg-colhead">
            {model.federal.label}
          </text>
          <text x={FED_CENTER_X} y={42} textAnchor="middle" className="trust-svg-subhead">
            {model.flowTag}
          </text>

          <text x={TRUST_CENTER_X} y={24} textAnchor="middle" className="trust-svg-colhead">
            {model.trust.label}
          </text>
          <text x={TRUST_CENTER_X} y={42} textAnchor="middle" className="trust-svg-subhead">
            {model.flowTag}
          </text>

          {/* Shared horizontal gridlines and dollar scale */}
          {model.scaleTicks.map((tick) => {
            const y = barY(tick, model.scaleMax);
            const isBaseline = tick === 0;
            return (
              <g key={`tick-${tick}`}>
                <line
                  x1={PLOT_LEFT}
                  y1={y}
                  x2={PLOT_RIGHT}
                  y2={y}
                  stroke={isBaseline ? "var(--ink)" : "var(--grid)"}
                  strokeWidth={isBaseline ? 1.25 : 1}
                />
                <text x={PLOT_LEFT - 10} y={y + 4} textAnchor="end" className="trust-svg-axis">
                  {formatTrustAxisTick(tick)}
                </text>
              </g>
            );
          })}

          {/* Federal funds bars */}
          <g>
            <rect
              x={FED_RCPT_X}
              y={fedRcptY}
              width={BAR_W}
              height={fedRcptH}
              fill="var(--s1)"
              fillOpacity="0.85"
            >
              <title>{`Federal funds receipts in, FY${model.year}: ${fedRcptText}`}</title>
            </rect>
            <text
              x={FED_RCPT_X + BAR_W / 2}
              y={fedRcptY - 8}
              textAnchor="middle"
              className="trust-svg-val"
            >
              {fedRcptText}
            </text>
            <text
              x={FED_RCPT_X + BAR_W / 2}
              y={PLOT_BOTTOM + 18}
              textAnchor="middle"
              className="trust-svg-barlabel"
            >
              Receipts in
            </text>

            <rect
              x={FED_OUT_X}
              y={fedOutY}
              width={BAR_W}
              height={fedOutH}
              fill="var(--s2)"
              fillOpacity="0.85"
            >
              <title>{`Federal funds outlays out, FY${model.year}: ${fedOutText}`}</title>
            </rect>
            <text
              x={FED_OUT_X + BAR_W / 2}
              y={fedOutY - 8}
              textAnchor="middle"
              className="trust-svg-val"
            >
              {fedOutText}
            </text>
            <text
              x={FED_OUT_X + BAR_W / 2}
              y={PLOT_BOTTOM + 18}
              textAnchor="middle"
              className="trust-svg-barlabel"
            >
              Outlays out
            </text>

            <text
              x={FED_CENTER_X}
              y={PLOT_BOTTOM + 44}
              textAnchor="middle"
              className={model.federal.surplus < 0 ? "trust-svg-balance adds" : "trust-svg-balance reduces"}
            >
              {model.federal.balanceLabel}
            </text>
          </g>

          {/* Arrow from federal funds to trust funds labeled with interfund transactions */}
          <g>
            <text x={ARROW_MID_X} y={ARROW_Y - 26} textAnchor="middle" className="trust-svg-arrowlabel">
              Interfund transactions
            </text>
            <text x={ARROW_MID_X} y={ARROW_Y - 9} textAnchor="middle" className="trust-svg-arrowval">
              {interfundText}
            </text>
            <line
              x1={ARROW_X0}
              y1={ARROW_Y}
              x2={ARROW_X1 - 9}
              y2={ARROW_Y}
              stroke="var(--ink)"
              strokeWidth="1.75"
            />
            <polygon
              points={`${ARROW_X1},${ARROW_Y} ${ARROW_X1 - 10},${ARROW_Y - 5} ${ARROW_X1 - 10},${ARROW_Y + 5}`}
              fill="var(--ink)"
            />
          </g>

          {/* Trust funds bars */}
          <g>
            <rect
              x={TRUST_RCPT_X}
              y={trustRcptY}
              width={BAR_W}
              height={trustRcptH}
              fill="var(--s4)"
              fillOpacity="0.85"
            >
              <title>{`Trust funds receipts in, FY${model.year}: ${trustRcptText}`}</title>
            </rect>
            <text
              x={TRUST_RCPT_X + BAR_W / 2}
              y={trustRcptY - 8}
              textAnchor="middle"
              className="trust-svg-val"
            >
              {trustRcptText}
            </text>
            <text
              x={TRUST_RCPT_X + BAR_W / 2}
              y={PLOT_BOTTOM + 18}
              textAnchor="middle"
              className="trust-svg-barlabel"
            >
              Receipts in
            </text>

            <rect
              x={TRUST_OUT_X}
              y={trustOutY}
              width={BAR_W}
              height={trustOutH}
              fill="var(--s3)"
              fillOpacity="0.85"
            >
              <title>{`Trust funds outlays out, FY${model.year}: ${trustOutText}`}</title>
            </rect>
            <text
              x={TRUST_OUT_X + BAR_W / 2}
              y={trustOutY - 8}
              textAnchor="middle"
              className="trust-svg-val"
            >
              {trustOutText}
            </text>
            <text
              x={TRUST_OUT_X + BAR_W / 2}
              y={PLOT_BOTTOM + 18}
              textAnchor="middle"
              className="trust-svg-barlabel"
            >
              Outlays out
            </text>

            <text
              x={TRUST_CENTER_X}
              y={PLOT_BOTTOM + 44}
              textAnchor="middle"
              className={model.trust.surplus < 0 ? "trust-svg-balance adds" : "trust-svg-balance reduces"}
            >
              {model.trust.balanceLabel}
            </text>
          </g>
        </svg>
      </div>

      {/* Phone (<640px): stacked bars on one shared dollar scale, no horizontal scroll */}
      <div className="trust-split-mobile" role="group" aria-label={model.ariaLabel}>
        <p className="sankey-mobile-flowtag">{model.flowTag}</p>

        <div className="trust-mobile-panel">
          <div className="trust-mobile-head">
            <h4>{model.federal.label}</h4>
            <span className={model.federal.surplus < 0 ? "fig adds" : "fig reduces"}>
              {model.federal.balanceLabel}
            </span>
          </div>
          <MobileFlowRow
            label="Receipts in"
            value={model.federal.receipts}
            scaleMax={model.scaleMax}
            color="var(--s1)"
          />
          <MobileFlowRow
            label="Outlays out"
            value={model.federal.outlays}
            scaleMax={model.scaleMax}
            color="var(--s2)"
          />
        </div>

        <div className="trust-mobile-interfund">
          <span className="trust-mobile-interfund-label">
            <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="trust-mobile-arrow">
              <line x1="6" y1="1" x2="6" y2="9" stroke="currentColor" strokeWidth="1.5" />
              <polygon points="6,11 2.5,7 9.5,7" fill="currentColor" />
            </svg>
            <span>Interfund transactions</span>
          </span>
          <span className="fig">{interfundText}</span>
        </div>

        <div className="trust-mobile-panel">
          <div className="trust-mobile-head">
            <h4>{model.trust.label}</h4>
            <span className={model.trust.surplus < 0 ? "fig adds" : "fig reduces"}>
              {model.trust.balanceLabel}
            </span>
          </div>
          <MobileFlowRow
            label="Receipts in"
            value={model.trust.receipts}
            scaleMax={model.scaleMax}
            color="var(--s4)"
          />
          <MobileFlowRow
            label="Outlays out"
            value={model.trust.outlays}
            scaleMax={model.scaleMax}
            color="var(--s3)"
          />
        </div>
      </div>

      {/* Unified totals underneath */}
      <div className="trust-unified">
        <div className="trust-unified-grid">
          <div className="trust-unified-item">
            <span className="trust-unified-label">Unified receipts (per year)</span>
            <span className="trust-unified-val">{unifiedRcptText}</span>
            <span className="trust-unified-sub">
              Federal {fedRcptText} + Trust {trustRcptText}
            </span>
          </div>
          <div className="trust-unified-item">
            <span className="trust-unified-label">Unified outlays (per year)</span>
            <span className="trust-unified-val">{unifiedOutText}</span>
            <span className="trust-unified-sub">
              Federal {fedOutText} + Trust {trustOutText}
            </span>
          </div>
          <div className="trust-unified-item">
            <span className="trust-unified-label">{model.unified.balanceHeading} (per year)</span>
            <span className="trust-unified-val">{model.unified.balanceAbsText}</span>
            <span className="trust-unified-sub">
              Federal {formatSignedTrustDollars(model.federal.surplus)} and Trust{" "}
              {formatSignedTrustDollars(model.trust.surplus)}
            </span>
          </div>
        </div>
        {model.treasuryBasisNote ? <p className="note">{model.treasuryBasisNote}</p> : null}
        {model.projectionContextNote ? <p className="note">{model.projectionContextNote}</p> : null}
      </div>

      {/* Compact table of the five named trust funds */}
      <div className="trust-funds-tableblock">
        <p className="scrollhint">Swipe horizontally to see all columns.</p>
        <div className="tablewrap">
          <table className="sheet trust-funds-table">
            <caption className="trust-table-caption">
              Major trust funds, FY{model.year} ($ billions; flows are per year, balances are stocks at the end of FY
              {model.year})
            </caption>
            <thead>
              <tr>
                <th scope="col">Trust fund</th>
                <th scope="col">Receipts (per year)</th>
                <th scope="col">Outlays (per year)</th>
                <th scope="col">Surplus or deficit (per year)</th>
                <th scope="col">End of FY{model.year} balance</th>
              </tr>
            </thead>
            <tbody>
              {model.funds.map((fund) => (
                <tr key={fund.name}>
                  <td>{fund.name}</td>
                  <td>{formatBudgetDollars(fund.receipts)}</td>
                  <td>{formatBudgetDollars(fund.outlays)}</td>
                  <td>{formatSignedTrustDollars(fund.surplus)}</td>
                  <td className={fund.end_balance === null ? "budget-comp-na" : undefined}>
                    {formatTrustBalanceStock(fund.end_balance)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Show the numbers table (full Table 8 summary reconciliation) */}
      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="tablewrap">
          <table className="sheet trust-funds-table">
            <caption className="sr-only">
              Treasury Monthly Treasury Statement Table 8 summary for FY{model.year} in billions of dollars
            </caption>
            <thead>
              <tr>
                <th scope="col">Table 8 line</th>
                <th scope="col">Receipts (per year)</th>
                <th scope="col">Outlays (per year)</th>
                <th scope="col">Surplus or deficit (per year)</th>
                <th scope="col">End of FY{model.year} balance</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Total trust funds (gross, Table 6-D)</td>
                <td>{formatBudgetDollars(model.allTrust.receipts)}</td>
                <td>{formatBudgetDollars(model.allTrust.outlays)}</td>
                <td>{formatSignedTrustDollars(model.allTrust.surplus)}</td>
                <td className={model.allTrust.endBalance === null ? "budget-comp-na" : undefined}>
                  {formatTrustBalanceStock(model.allTrust.endBalance)}
                </td>
              </tr>
              <tr>
                <td>Less: Interfund transactions (trust funds)</td>
                <td>{formatBudgetDollars(model.interfund)}</td>
                <td>{formatBudgetDollars(model.interfund)}</td>
                <td className="budget-comp-na">Not applicable</td>
                <td className="budget-comp-na">Not applicable</td>
              </tr>
              <tr>
                <td>Trust funds (Tables 4 and 5 basis)</td>
                <td>{formatBudgetDollars(model.trust.receipts)}</td>
                <td>{formatBudgetDollars(model.trust.outlays)}</td>
                <td>{formatSignedTrustDollars(model.trust.surplus)}</td>
                <td className="budget-comp-na">Not applicable</td>
              </tr>
              <tr>
                <td>Less: Interfund transactions (federal funds)</td>
                <td>{formatBudgetDollars(model.federalInterfund)}</td>
                <td>{formatBudgetDollars(model.federalInterfund)}</td>
                <td className="budget-comp-na">Not applicable</td>
                <td className="budget-comp-na">Not applicable</td>
              </tr>
              <tr>
                <td>Federal funds (Tables 4 and 5 basis)</td>
                <td>{formatBudgetDollars(model.federal.receipts)}</td>
                <td>{formatBudgetDollars(model.federal.outlays)}</td>
                <td>{formatSignedTrustDollars(model.federal.surplus)}</td>
                <td className="budget-comp-na">Not applicable</td>
              </tr>
              <tr className="sankey-table-total">
                <th scope="row" className="budget-comp-rowhead">
                  Net budget receipts and outlays (unified)
                </th>
                <td>{formatBudgetDollars(model.unified.receipts)}</td>
                <td>{formatBudgetDollars(model.unified.outlays)}</td>
                <td>{formatSignedTrustDollars(model.unified.surplus)}</td>
                <td className="budget-comp-na">Not applicable</td>
              </tr>
            </tbody>
          </table>
        </div>
      </details>

      <p className="note">
        Source: {model.sourcePublisher} (September 30, {model.year}). Treasury&apos;s trust fund table on this site
        covers FY{model.firstYear} to FY{model.lastYear}.
      </p>
    </div>
  );
}
