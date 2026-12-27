"use client";

import { formatBudgetDollars } from "@/lib/anatomy";
import { pct, uncapitalized } from "@/lib/format";
import {
  computeNiceAxis,
  formatWaterfallAxisTick,
  formatWaterfallTableDollars,
  formatWaterfallTablePctGdp,
  formatWaterfallValue,
  waterfallAriaLabel,
  type DebtWaterfallModel,
  type WaterfallStep,
} from "@/lib/waterfall";

const SVG_W = 1160;
const PLOT_LEFT = 76;
const PLOT_RIGHT = 1136;
const PLOT_W = PLOT_RIGHT - PLOT_LEFT;
const PLOT_TOP = 56;
const PLOT_BOTTOM = 336;
const PLOT_H = PLOT_BOTTOM - PLOT_TOP;
/** The first line of a column's name, the step from one line to the next, and the gap before its years. */
const LABEL_TOP = PLOT_BOTTOM + 20;
const LABEL_LINE = 15;
const PERIOD_GAP = 3;
const SPACE_BELOW = 23;

const MOBILE_W = 360;
const MOBILE_PAD_X = 6;
const MOBILE_BAR_W = MOBILE_W - MOBILE_PAD_X * 2;
const MOBILE_BAR_H = 18;

type PlacedDesktopBar = {
  step: WaterfallStep;
  x: number;
  cx: number;
  w: number;
  barTop: number;
  barBottom: number;
  valueY: number;
};

type PlacedMobileRow = {
  step: WaterfallStep;
  rowTop: number;
  barY: number;
  barX: number;
  barW: number;
  endX: number;
};

function barFill(step: WaterfallStep): string {
  if (step.tone === "stock") return "var(--ink)";
  return step.tone === "adds" ? "var(--adds)" : "var(--reduces)";
}

function valueToneClass(step: WaterfallStep): string {
  if (step.tone === "stock") return "waterfall-val stock";
  return step.tone === "adds" ? "waterfall-val adds" : "waterfall-val reduces";
}

function computeMaxValue(model: DebtWaterfallModel): number {
  let peak = 0;
  for (const step of model.steps) {
    peak = Math.max(peak, step.start, step.end);
  }
  if (model.endWithProposalStep) {
    peak = Math.max(peak, model.endWithProposalStep.end);
  }
  return peak;
}

function placeDesktopBars(model: DebtWaterfallModel, axisMax: number) {
  const yOf = (val: number) => PLOT_BOTTOM - (val / axisMax) * PLOT_H;

  const preEndSteps = model.steps.filter((step) => step.id !== "end");
  const endStep = model.steps.find((step) => step.id === "end") ?? model.steps[model.steps.length - 1];
  const endWithProposal = model.endWithProposalStep;
  const hasPairedEnd = endWithProposal !== null;

  const endWeight = hasPairedEnd ? 1.85 : 1;
  const totalWeight = preEndSteps.length + endWeight;
  const unitW = PLOT_W / totalWeight;

  const buildBar = (step: WaterfallStep, cx: number, w: number): PlacedDesktopBar => {
    const x = cx - w / 2;
    if (step.kind === "stock") {
      const top = yOf(step.end);
      const h = Math.max(PLOT_BOTTOM - top, 2);
      const barTop = PLOT_BOTTOM - h;
      return {
        step,
        x,
        cx,
        w,
        barTop,
        barBottom: PLOT_BOTTOM,
        valueY: Math.max(barTop - 8, 38),
      };
    }

    const yA = yOf(step.start);
    const yB = yOf(step.end);
    const rawTop = Math.min(yA, yB);
    const rawH = Math.abs(yB - yA);
    const minH = 4;
    let barTop = rawTop;
    let barBottom = rawTop + rawH;
    if (rawH < minH) {
      const mid = (yA + yB) / 2;
      barTop = Math.min(Math.max(mid - minH / 2, PLOT_TOP), PLOT_BOTTOM - minH);
      barBottom = barTop + minH;
    }

    let valueY: number;
    if (step.delta >= 0) {
      valueY = Math.max(barTop - 8, 38);
    } else if (barBottom + 18 <= PLOT_BOTTOM - 4) {
      valueY = barBottom + 16;
    } else {
      valueY = Math.max(barTop - 8, 38);
    }

    return { step, x, cx, w, barTop, barBottom, valueY };
  };

  const preEndBars: PlacedDesktopBar[] = preEndSteps.map((step, index) => {
    const cx = PLOT_LEFT + (index + 0.5) * unitW;
    const w = Math.min(82, unitW * 0.52);
    return buildBar(step, cx, w);
  });

  const endSlotX = PLOT_LEFT + preEndSteps.length * unitW;
  const endSlotW = endWeight * unitW;
  const pairCenter = endSlotX + endSlotW / 2;

  let baselineEndBar: PlacedDesktopBar;
  let proposalEndBar: PlacedDesktopBar | null = null;

  if (hasPairedEnd && endWithProposal) {
    const pairBarW = Math.min(62, endSlotW * 0.28);
    const pairGap = Math.min(28, endSlotW * 0.14);
    const baseCx = pairCenter - (pairBarW + pairGap) / 2;
    const propCx = pairCenter + (pairBarW + pairGap) / 2;
    baselineEndBar = buildBar(endStep, baseCx, pairBarW);
    proposalEndBar = buildBar(endWithProposal, propCx, pairBarW);
  } else {
    const w = Math.min(82, endSlotW * 0.52);
    baselineEndBar = buildBar(endStep, pairCenter, w);
  }

  return { yOf, preEndBars, baselineEndBar, proposalEndBar, pairCenter };
}

function placeMobileRows(model: DebtWaterfallModel, axisMax: number) {
  const xOf = (val: number) => MOBILE_PAD_X + (val / axisMax) * MOBILE_BAR_W;
  const orderedSteps: WaterfallStep[] = model.endWithProposalStep
    ? [...model.steps, model.endWithProposalStep]
    : [...model.steps];

  let cursorY = 10;
  const rows: PlacedMobileRow[] = orderedSteps.map((step) => {
    const rowTop = cursorY;
    const extraLines = Math.max(0, step.mobileLabelLines.length - 1);
    const barY = rowTop + 21 + extraLines * 14;
    let barX: number;
    let barW: number;

    if (step.kind === "stock") {
      barX = xOf(0);
      barW = Math.max(xOf(step.end) - barX, 3);
    } else {
      const x0 = xOf(Math.min(step.start, step.end));
      const x1 = xOf(Math.max(step.start, step.end));
      const rawW = x1 - x0;
      if (rawW < 4) {
        const mid = (x0 + x1) / 2;
        barX = Math.min(Math.max(mid - 2, MOBILE_PAD_X), MOBILE_W - MOBILE_PAD_X - 4);
        barW = 4;
      } else {
        barX = x0;
        barW = rawW;
      }
    }

    const rowHeight = 21 + extraLines * 14 + MOBILE_BAR_H + 14;
    cursorY = rowTop + rowHeight;

    return {
      step,
      rowTop,
      barY,
      barX,
      barW,
      endX: xOf(step.end),
    };
  });

  const axisY = cursorY + 8;
  const totalHeight = axisY + 42;
  return { xOf, rows, axisY, totalHeight };
}

function stepTooltip(step: WaterfallStep, model: DebtWaterfallModel): string {
  const formatted = formatWaterfallValue(step.delta, model.unit, step.kind);
  return `${step.label} (${step.periodLabel}): ${formatted}`;
}

export function DebtWaterfall({ model }: { model: DebtWaterfallModel }) {
  const ariaLabel = waterfallAriaLabel(model);
  const peak = computeMaxValue(model);
  const axis = computeNiceAxis(peak, model.unit);

  const { yOf, preEndBars, baselineEndBar, proposalEndBar, pairCenter } = placeDesktopBars(
    model,
    axis.max,
  );
  // The column a proposal adds has a longer name than the others, and the drawing grows with it.
  const labelLines = Math.max(...preEndBars.map((bar) => bar.step.desktopLabelLines.length));
  const svgH = LABEL_TOP + labelLines * LABEL_LINE + PERIOD_GAP + SPACE_BELOW;
  const { xOf, rows: mobileRows, axisY: mobileAxisY, totalHeight: mobileH } = placeMobileRows(
    model,
    axis.max,
  );

  const unitCaption =
    model.unit === "pct_gdp"
      ? "Percent of GDP (steps in percentage points)"
      : "Dollars (trillions)";
  const mobileUnitCaption =
    model.unit === "pct_gdp" ? "Percent of GDP" : "Dollars (trillions)";

  const proposalOverlayTone =
    model.overlay.status === "active" && model.overlay.totalDollars < 0 ? "var(--reduces)" : "var(--adds)";

  return (
    <div className="waterfall-wrap">
      {/* Desktop waterfall: solid grounded start/end stock columns bridged by floating flow steps */}
      <div className="waterfall-desktop">
        <svg
          className="waterfall-svg"
          viewBox={`0 0 ${SVG_W} ${svgH}`}
          role="img"
          aria-label={ariaLabel}
        >
          <text x={PLOT_LEFT} y={24} textAnchor="start" className="waterfall-unithead">
            {unitCaption}
          </text>

          {/* Horizontal gridlines and y-axis ticks */}
          {axis.ticks.map((tick) => {
            const y = yOf(tick);
            const isZero = tick === 0;
            const isParity = model.unit === "pct_gdp" && tick === 100;
            return (
              <g key={`tick-${tick}`}>
                <line
                  x1={PLOT_LEFT}
                  y1={y}
                  x2={PLOT_RIGHT}
                  y2={y}
                  stroke={isZero ? "var(--ink)" : isParity ? "var(--rule)" : "var(--grid)"}
                  strokeWidth={isZero ? 1.25 : 1}
                  strokeDasharray={isParity ? "4 3" : undefined}
                />
                <text x={PLOT_LEFT - 10} y={y + 4} textAnchor="end" className="waterfall-axis">
                  {formatWaterfallAxisTick(tick, model.unit)}
                </text>
              </g>
            );
          })}

          {/* Step-to-step connector lines (drawn behind bars) */}
          {preEndBars.map((bar, index) => {
            const next = preEndBars[index + 1];
            if (!next) return null;
            const connY = yOf(bar.step.end);
            return (
              <line
                key={`conn-${bar.step.id}`}
                x1={bar.x + bar.w}
                y1={connY}
                x2={next.x}
                y2={connY}
                stroke="var(--rule)"
                strokeWidth="1.25"
                strokeDasharray="3 3"
              />
            );
          })}

          {/* Connectors into end stock column(s) */}
          {preEndBars.length > 0 ? (
            proposalEndBar ? (
              <>
                <line
                  x1={preEndBars[preEndBars.length - 1].x + preEndBars[preEndBars.length - 1].w}
                  y1={yOf(baselineEndBar.step.end)}
                  x2={baselineEndBar.x}
                  y2={yOf(baselineEndBar.step.end)}
                  stroke="var(--rule)"
                  strokeWidth="1.25"
                  strokeDasharray="3 3"
                />
                <line
                  x1={preEndBars[preEndBars.length - 1].x + preEndBars[preEndBars.length - 1].w}
                  y1={yOf(proposalEndBar.step.end)}
                  x2={proposalEndBar.x}
                  y2={yOf(proposalEndBar.step.end)}
                  stroke="var(--ink)"
                  strokeOpacity="0.45"
                  strokeWidth="1.25"
                  strokeDasharray="4 3"
                />
              </>
            ) : (
              <line
                x1={preEndBars[preEndBars.length - 1].x + preEndBars[preEndBars.length - 1].w}
                y1={yOf(baselineEndBar.step.end)}
                x2={baselineEndBar.x}
                y2={yOf(baselineEndBar.step.end)}
                stroke="var(--rule)"
                strokeWidth="1.25"
                strokeDasharray="3 3"
              />
            )
          ) : null}

          {/* Start stock and cumulative flow bars */}
          {preEndBars.map((bar) => {
            const { step } = bar;
            const valueText = formatWaterfallValue(step.delta, model.unit, step.kind);
            const periodY = LABEL_TOP + step.desktopLabelLines.length * LABEL_LINE + PERIOD_GAP;

            return (
              <g key={step.id}>
                <rect
                  x={bar.x}
                  y={bar.barTop}
                  width={bar.w}
                  height={bar.barBottom - bar.barTop}
                  fill={barFill(step)}
                  fillOpacity={step.kind === "stock" ? 0.88 : step.isOverlay ? 0.82 : 0.92}
                  stroke={step.isOverlay ? "var(--ink)" : "none"}
                  strokeWidth={step.isOverlay ? 1.5 : 0}
                  strokeDasharray={step.isOverlay ? "4 2" : undefined}
                  rx="1"
                >
                  <title>{stepTooltip(step, model)}</title>
                </rect>
                <text x={bar.cx} y={bar.valueY} textAnchor="middle" className={valueToneClass(step)}>
                  {valueText}
                </text>
                {step.desktopLabelLines.map((line, lineIndex) => (
                  <text
                    key={`${step.id}-lbl-${lineIndex}`}
                    x={bar.cx}
                    y={LABEL_TOP + lineIndex * LABEL_LINE}
                    textAnchor="middle"
                    className={
                      step.isOverlay && lineIndex > 0
                        ? "waterfall-steplabel-sub"
                        : "waterfall-steplabel"
                    }
                  >
                    {line}
                  </text>
                ))}
                <text x={bar.cx} y={periodY} textAnchor="middle" className="waterfall-period">
                  {step.periodLabel}
                </text>
              </g>
            );
          })}

          {/* Baseline end stock column */}
          <g key="end-baseline">
            <rect
              x={baselineEndBar.x}
              y={baselineEndBar.barTop}
              width={baselineEndBar.w}
              height={baselineEndBar.barBottom - baselineEndBar.barTop}
              fill="var(--ink)"
              fillOpacity="0.88"
              rx="1"
            >
              <title>{stepTooltip(baselineEndBar.step, model)}</title>
            </rect>
            <text
              x={baselineEndBar.cx}
              y={baselineEndBar.valueY}
              textAnchor="middle"
              className="waterfall-val stock"
            >
              {formatWaterfallValue(baselineEndBar.step.delta, model.unit, "stock")}
            </text>
            {proposalEndBar ? (
              <text
                x={baselineEndBar.cx}
                y={PLOT_BOTTOM + 20}
                textAnchor="middle"
                className="waterfall-steplabel-sub"
              >
                Baseline
              </text>
            ) : (
              <>
                <text
                  x={baselineEndBar.cx}
                  y={PLOT_BOTTOM + 20}
                  textAnchor="middle"
                  className="waterfall-steplabel"
                >
                  {model.endLabel}
                </text>
                <text
                  x={baselineEndBar.cx}
                  y={PLOT_BOTTOM + 38}
                  textAnchor="middle"
                  className="waterfall-period"
                >
                  Debt
                </text>
              </>
            )}
          </g>

          {/* Optional second, outlined end stock column when a preset overlay is active */}
          {proposalEndBar ? (
            <g key="end-with-proposal">
              <rect
                x={proposalEndBar.x}
                y={proposalEndBar.barTop}
                width={proposalEndBar.w}
                height={proposalEndBar.barBottom - proposalEndBar.barTop}
                fill={proposalOverlayTone}
                fillOpacity="0.18"
                stroke="var(--ink)"
                strokeWidth="2"
                strokeDasharray="5 3"
                rx="1"
              >
                <title>{stepTooltip(proposalEndBar.step, model)}</title>
              </rect>
              <text
                x={proposalEndBar.cx}
                y={proposalEndBar.valueY}
                textAnchor="middle"
                className="waterfall-val stock"
              >
                {formatWaterfallValue(proposalEndBar.step.delta, model.unit, "stock")}
              </text>
              <text
                x={proposalEndBar.cx}
                y={PLOT_BOTTOM + 20}
                textAnchor="middle"
                className="waterfall-steplabel-sub"
              >
                {proposalEndBar.step.desktopLabelLines[0] ?? "With proposal"}
              </text>
              <text
                x={pairCenter}
                y={PLOT_BOTTOM + 39}
                textAnchor="middle"
                className="waterfall-steplabel"
              >
                {model.endLabel}
              </text>
              <text
                x={pairCenter}
                y={PLOT_BOTTOM + 56}
                textAnchor="middle"
                className="waterfall-period"
              >
                Debt
              </text>
            </g>
          ) : null}
        </svg>
      </div>

      {/* Phone (<640px): vertical waterfall (horizontal bars stacked downward on one shared scale) */}
      <div className="waterfall-mobile">
        <svg
          className="waterfall-svg"
          viewBox={`0 0 ${MOBILE_W} ${mobileH}`}
          role="img"
          aria-label={ariaLabel}
        >
          {/* Vertical reference gridlines behind bars */}
          {axis.ticks.map((tick) => {
            const x = xOf(tick);
            const isZero = tick === 0;
            return (
              <line
                key={`mgrid-${tick}`}
                x1={x}
                y1={6}
                x2={x}
                y2={mobileAxisY}
                stroke={isZero ? "var(--ink)" : "var(--grid)"}
                strokeWidth={isZero ? 1.25 : 1}
              />
            );
          })}

          {/* Vertical connector lines between consecutive steps */}
          {mobileRows.map((row, index) => {
            const next = mobileRows[index + 1];
            if (!next) return null;
            // When paired end rows sit below the proposal step, connect the last baseline
            // flow to the baseline end row, and connect the proposal step to with-proposal.
            if (row.step.id === "proposal" && next.step.id === "end") {
              const propEndRow = mobileRows.find((item) => item.step.id === "end_with_proposal");
              return (
                <g key={`mconn-${row.step.id}`}>
                  <line
                    x1={xOf(row.step.start)}
                    y1={row.barY + MOBILE_BAR_H}
                    x2={xOf(row.step.start)}
                    y2={next.barY}
                    stroke="var(--rule)"
                    strokeWidth="1.25"
                    strokeDasharray="3 3"
                  />
                  {propEndRow ? (
                    <line
                      x1={row.endX}
                      y1={row.barY + MOBILE_BAR_H}
                      x2={row.endX}
                      y2={propEndRow.barY}
                      stroke="var(--ink)"
                      strokeOpacity="0.45"
                      strokeWidth="1.25"
                      strokeDasharray="4 3"
                    />
                  ) : null}
                </g>
              );
            }
            if (row.step.id === "end" && next.step.id === "end_with_proposal") {
              return null;
            }
            return (
              <line
                key={`mconn-${row.step.id}`}
                x1={row.endX}
                y1={row.barY + MOBILE_BAR_H}
                x2={row.endX}
                y2={next.barY}
                stroke="var(--rule)"
                strokeWidth="1.25"
                strokeDasharray="3 3"
              />
            );
          })}

          {/* Stacked rows */}
          {mobileRows.map((row) => {
            const { step } = row;
            const isOutlinedEnd = step.id === "end_with_proposal";
            const valueText = formatWaterfallValue(step.delta, model.unit, step.kind);

            return (
              <g key={`mrow-${step.id}`}>
                {step.mobileLabelLines.map((line, lineIndex) => (
                  <text
                    key={`mlbl-${step.id}-${lineIndex}`}
                    x={MOBILE_PAD_X}
                    y={row.rowTop + 14 + lineIndex * 14}
                    textAnchor="start"
                    className={
                      lineIndex === 0 ? "waterfall-mobile-label" : "waterfall-mobile-sublabel"
                    }
                  >
                    {line}
                    {lineIndex === 0 ? (
                      <tspan className="waterfall-mobile-period">{` · ${step.periodLabel}`}</tspan>
                    ) : null}
                  </text>
                ))}
                <text
                  x={MOBILE_W - MOBILE_PAD_X}
                  y={row.rowTop + 14}
                  textAnchor="end"
                  className={valueToneClass(step)}
                >
                  {valueText}
                </text>
                <rect
                  x={row.barX}
                  y={row.barY}
                  width={row.barW}
                  height={MOBILE_BAR_H}
                  fill={isOutlinedEnd ? proposalOverlayTone : barFill(step)}
                  fillOpacity={
                    isOutlinedEnd
                      ? 0.18
                      : step.kind === "stock"
                        ? 0.88
                        : step.isOverlay
                          ? 0.82
                          : 0.92
                  }
                  stroke={isOutlinedEnd || step.isOverlay ? "var(--ink)" : "none"}
                  strokeWidth={isOutlinedEnd ? 2 : step.isOverlay ? 1.5 : 0}
                  strokeDasharray={isOutlinedEnd ? "5 3" : step.isOverlay ? "4 2" : undefined}
                  rx="1"
                >
                  <title>{stepTooltip(step, model)}</title>
                </rect>
              </g>
            );
          })}

          {/* Bottom horizontal axis */}
          <line
            x1={MOBILE_PAD_X}
            y1={mobileAxisY}
            x2={MOBILE_W - MOBILE_PAD_X}
            y2={mobileAxisY}
            stroke="var(--ink)"
            strokeWidth="1.25"
          />
          {axis.ticks.map((tick, index) => {
            const x = xOf(tick);
            const anchor =
              index === 0 ? "start" : tick >= axis.max ? "end" : "middle";
            return (
              <text
                key={`mtick-${tick}`}
                x={x}
                y={mobileAxisY + 15}
                textAnchor={anchor}
                className="waterfall-axis"
              >
                {formatWaterfallAxisTick(tick, model.unit)}
              </text>
            );
          })}
          <text
            x={MOBILE_W / 2}
            y={mobileAxisY + 33}
            textAnchor="middle"
            className="waterfall-period"
          >
            {mobileUnitCaption}
          </text>
        </svg>
      </div>

      {/* Teaching sentence under the chart (always built from the % of GDP figures) */}
      <p className="sentence waterfall-takeaway">{model.sentence}</p>

      {/* Show the numbers: step summary table + per-year table inside the same details */}
      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="waterfall-tables">
          <div className="tablewrap">
            <table className="sheet waterfall-summary-table">
              <caption className="sr-only">
                Ten-year debt waterfall steps for {model.windowLabel} in billions of dollars and
                percent of GDP
              </caption>
              <thead>
                <tr>
                  <th scope="col">Step</th>
                  <th scope="col">$ billions</th>
                  <th scope="col">% of GDP</th>
                </tr>
              </thead>
              <tbody>
                {model.summaryRows.map((row) => (
                  <tr
                    key={`wf-sum-${row.id}`}
                    className={row.kind === "stock" ? "sankey-table-total" : undefined}
                  >
                    {row.kind === "stock" ? (
                      <th scope="row">
                        {row.label}
                      </th>
                    ) : (
                      <td>{row.label}</td>
                    )}
                    <td>{formatWaterfallTableDollars(row.dollars, row.kind)}</td>
                    <td>{formatWaterfallTablePctGdp(row.pctGdp, row.kind)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="tablewrap">
            <table className="sheet">
              <caption>
                CBO&apos;s baseline by year ({model.windowLabel}, $ billions unless a column says otherwise)
              </caption>
              <thead>
                <tr>
                  <th scope="col">Year</th>
                  <th scope="col">Primary deficit</th>
                  <th scope="col">Net interest</th>
                  <th scope="col">Other financing</th>
                  <th scope="col">GDP</th>
                  <th scope="col">Debt at year end</th>
                  <th scope="col">Debt, % of GDP</th>
                </tr>
              </thead>
              <tbody>
                {model.years.map((row) => (
                  <tr key={`wf-yr-${row.year}`}>
                    <td>FY{row.year}</td>
                    <td>{formatBudgetDollars(row.primaryDeficit)}</td>
                    <td>{formatBudgetDollars(row.netInterest)}</td>
                    <td>{formatBudgetDollars(row.otherFinancing)}</td>
                    <td>{formatBudgetDollars(row.gdp)}</td>
                    <td>{formatBudgetDollars(row.debtEnd)}</td>
                    <td>{pct(row.debtPctGdp, 1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="note">
            At the {uncapitalized(model.startLabel)}, debt held by the public was{" "}
            {formatBudgetDollars(model.startDebtDollars)}, or {pct(model.startDebtPctGdp, 1)} of a nominal GDP of{" "}
            {formatBudgetDollars(model.startGdpDollars)}.
          </p>
        </div>
      </details>
    </div>
  );
}
