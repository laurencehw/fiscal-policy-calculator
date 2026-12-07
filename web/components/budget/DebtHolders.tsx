"use client";

import { pct } from "@/lib/format";
import {
  formatDebtAxisTick,
  formatDebtStockDollars,
  type DebtHolderSegment,
  type DebtHoldersModel,
  type DebtMaturitySegment,
} from "@/lib/debtHolders";

const SVG_W = 1160;
const SVG_H = 492;
const PLOT_LEFT = 68;
const PLOT_RIGHT = 1140;
const PLOT_TOP = 84;
const PLOT_BOTTOM = 434;
const PLOT_H = PLOT_BOTTOM - PLOT_TOP;

const BAR_W = 112;
const COL1_X = 104;
const COL1_RIGHT = COL1_X + BAR_W;
const COL1_CX = COL1_X + BAR_W / 2;
const COL1_GROUP_BAR_X = 238;
const COL1_LABEL_X = 248;

const COL2_X = 636;
const COL2_RIGHT = COL2_X + BAR_W;
const COL2_CX = COL2_X + BAR_W / 2;
const COL2_LABEL_X = 778;

const MOBILE_BAR_W = 360;
const MOBILE_BAR_H = 40;
const MOBILE_PAD_X = 2;
const MOBILE_TRACK_W = MOBILE_BAR_W - MOBILE_PAD_X * 2;

type PlacedSegmentRect<T> = {
  seg: T;
  top: number;
  bottom: number;
  height: number;
  midY: number;
};

type PlacedLabel<T> = PlacedSegmentRect<T> & {
  centerY: number;
  boxHeight: number;
};

function relaxCenters(
  items: { idealY: number; boxHeight: number }[],
  minTopY: number,
  maxBottomY: number,
  pad: number,
): number[] {
  if (items.length === 0) return [];
  const centers = items.map((item) => item.idealY);

  const firstMin = minTopY + items[0].boxHeight / 2;
  if (centers[0] < firstMin) {
    centers[0] = firstMin;
  }

  for (let i = 1; i < items.length; i += 1) {
    const minY = centers[i - 1] + (items[i - 1].boxHeight + items[i].boxHeight) / 2 + pad;
    if (centers[i] < minY) {
      centers[i] = minY;
    }
  }

  const last = items.length - 1;
  const lastMax = maxBottomY - items[last].boxHeight / 2;
  if (centers[last] > lastMax) {
    centers[last] = lastMax;
  }

  for (let i = last - 1; i >= 0; i -= 1) {
    const maxY = centers[i + 1] - (items[i + 1].boxHeight + items[i].boxHeight) / 2 - pad;
    if (centers[i] > maxY) {
      centers[i] = maxY;
    }
  }

  if (centers[0] < firstMin) {
    const shift = firstMin - centers[0];
    for (let i = 0; i < centers.length; i += 1) {
      centers[i] += shift;
    }
  }

  return centers;
}

function holderSegmentTooltip(seg: DebtHolderSegment, dateLabel: string): string {
  if (seg.shareOfPublic !== null) {
    return `${seg.label} (${dateLabel}): ${seg.formatted} (${pct(seg.shareOfPublic, 1)} of debt held by the public, ${pct(seg.shareOfGross, 1)} of gross debt)`;
  }
  return `${seg.label} (${dateLabel}): ${seg.formatted} (${pct(seg.shareOfGross, 1)} of gross debt)`;
}

function maturitySegmentTooltip(seg: DebtMaturitySegment, dateLabel: string): string {
  return `${seg.tableLabel} (${dateLabel}): ${seg.formatted} (${pct(seg.shareOfMarketable, 1)} of marketable debt held by the public, average interest rate ${seg.rateFormatted})`;
}

function MobileStackedBar({
  segments,
  scaleMax,
  scaleTicks,
  titlePrefix,
}: {
  segments: { id: string; label: string; start: number; end: number; color: string; formatted: string }[];
  scaleMax: number;
  scaleTicks: number[];
  titlePrefix: string;
}) {
  const denom = scaleMax > 0 ? scaleMax : 1;
  const xOf = (val: number) => MOBILE_PAD_X + (val / denom) * MOBILE_TRACK_W;

  return (
    <svg
      className="debt-holders-mobile-svg"
      viewBox={`0 0 ${MOBILE_BAR_W} ${MOBILE_BAR_H}`}
      aria-hidden="true"
    >
      <rect
        x={MOBILE_PAD_X}
        y={2}
        width={MOBILE_TRACK_W}
        height={18}
        fill="var(--grid)"
        fillOpacity="0.45"
      />
      {scaleTicks.map((tick) => {
        const x = xOf(tick);
        return (
          <line
            key={`m-grid-${tick}`}
            x1={x}
            y1={2}
            x2={x}
            y2={24}
            stroke={tick === 0 ? "var(--ink)" : "var(--rule)"}
            strokeWidth={tick === 0 ? 1.5 : 1}
          />
        );
      })}
      {segments.map((seg) => {
        const x = xOf(seg.start);
        const w = Math.max(xOf(seg.end) - x, 2);
        return (
          <rect
            key={`m-seg-${seg.id}`}
            x={x}
            y={2}
            width={w}
            height={18}
            fill={seg.color}
            fillOpacity="0.9"
            stroke="var(--paper)"
            strokeWidth="1"
          >
            <title>{`${titlePrefix}: ${seg.label} ${seg.formatted}`}</title>
          </rect>
        );
      })}
      <line
        x1={MOBILE_PAD_X}
        y1={20}
        x2={MOBILE_BAR_W - MOBILE_PAD_X}
        y2={20}
        stroke="var(--ink)"
        strokeWidth="1"
      />
      {scaleTicks.map((tick, index) => {
        const x = xOf(tick);
        const anchor =
          index === 0 ? "start" : index === scaleTicks.length - 1 ? "end" : "middle";
        return (
          <text
            key={`m-tick-${tick}`}
            x={x}
            y={35}
            textAnchor={anchor}
            className="debt-holders-axis-mobile"
          >
            {formatDebtAxisTick(tick)}
          </text>
        );
      })}
    </svg>
  );
}

export function DebtHolders({ model }: { model: DebtHoldersModel }) {
  const denom = model.scaleMax > 0 ? model.scaleMax : 1;
  const yOf = (val: number) => PLOT_BOTTOM - (val / denom) * PLOT_H;

  // Column 1 geometry (stacked bottom to top).
  const holderRects: PlacedSegmentRect<DebtHolderSegment>[] = model.holdersColumn.segments.map(
    (seg) => {
      const top = yOf(seg.end);
      const bottom = yOf(seg.start);
      const height = Math.max(bottom - top, 2);
      return {
        seg,
        top,
        bottom,
        height,
        midY: (top + bottom) / 2,
      };
    },
  );

  const intraRect = holderRects.find((r) => r.seg.group === "intragovernmental") ?? null;
  const publicRectsTopDown = holderRects
    .filter((r) => r.seg.group === "public")
    .reverse();

  const intraCenterY = intraRect ? Math.max(intraRect.midY, PLOT_TOP + 16) : PLOT_TOP + 16;
  const intraBottomY = intraCenterY + 16;
  const publicTopBarY = yOf(model.holdersColumn.heldByPublic);
  const publicHeaderY = Math.max(publicTopBarY + 14, intraBottomY + 18);

  const publicCenters = relaxCenters(
    publicRectsTopDown.map((r) => ({
      idealY: r.midY,
      boxHeight: r.seg.desktopLabelLines.length * 14 + 16,
    })),
    publicHeaderY + 10,
    PLOT_BOTTOM - 4,
    8,
  );

  const publicLabels: PlacedLabel<DebtHolderSegment>[] = publicRectsTopDown.map((rect, idx) => ({
    ...rect,
    centerY: publicCenters[idx],
    boxHeight: rect.seg.desktopLabelLines.length * 14 + 16,
  }));

  const publicGroupTopY = publicHeaderY - 12;
  const publicGroupBottomY =
    publicLabels.length > 0
      ? publicLabels[publicLabels.length - 1].centerY +
        publicLabels[publicLabels.length - 1].boxHeight / 2
      : PLOT_BOTTOM;

  // Column 2 geometry (stacked bottom to top, labels relaxed top to bottom).
  const maturityRects: PlacedSegmentRect<DebtMaturitySegment>[] = model.maturityColumn.segments.map(
    (seg) => {
      const top = yOf(seg.end);
      const bottom = yOf(seg.start);
      const height = Math.max(bottom - top, 2);
      return {
        seg,
        top,
        bottom,
        height,
        midY: (top + bottom) / 2,
      };
    },
  );

  const nonmkt = model.maturityColumn.nonmarketable;
  const nonmktRect = nonmkt
    ? (() => {
        const top = yOf(nonmkt.end);
        const bottom = yOf(nonmkt.start);
        return { top, bottom, height: Math.max(bottom - top, 2), midY: (top + bottom) / 2 };
      })()
    : null;

  const maturityRectsTopDown = [...maturityRects].reverse();
  const col2LabelIdeals = [
    ...(nonmktRect ? [{ idealY: nonmktRect.midY, boxHeight: 32 }] : []),
    ...maturityRectsTopDown.map((r) => ({ idealY: r.midY, boxHeight: 32 })),
  ];
  const col2Centers = relaxCenters(col2LabelIdeals, PLOT_TOP + 12, PLOT_BOTTOM - 6, 8);
  const nonmktCenterY = nonmktRect ? col2Centers[0] : null;
  const maturityCenters = nonmktRect ? col2Centers.slice(1) : col2Centers;
  const maturityLabels: PlacedLabel<DebtMaturitySegment>[] = maturityRectsTopDown.map(
    (rect, idx) => ({
      ...rect,
      centerY: maturityCenters[idx],
      boxHeight: 32,
    }),
  );

  const col1TopY = yOf(model.holdersColumn.gross);
  const col2TopY = yOf(model.maturityColumn.columnTotal);

  const publicSegmentsForTable = [...model.holdersColumn.segments]
    .filter((seg) => seg.group === "public")
    .reverse();
  const mobilePublicSegments = model.holdersColumn.segments.filter((seg) => seg.group === "public");
  const mobileIntraSegment = model.holdersColumn.segments.find(
    (seg) => seg.group === "intragovernmental",
  );

  const firstHistoryQuarter = model.history[0]?.quarter ?? "";
  const lastHistoryQuarter = model.history[model.history.length - 1]?.quarter ?? "";

  return (
    <div className="debt-holders-wrap">
      <div className="debt-holders-intro">
        {model.introSentences.map((sentence) => (
          <p key={sentence} className="sentence">
            {sentence}
          </p>
        ))}
      </div>

      {/* Desktop SVG: two grounded stock columns on one shared dollar scale */}
      <div className="debt-holders-desktop">
        <svg
          className="debt-holders-svg"
          viewBox={`0 0 ${SVG_W} ${SVG_H}`}
          role="img"
          aria-label={model.ariaLabel}
        >
          <text x={PLOT_LEFT} y={20} textAnchor="start" className="waterfall-unithead">
            Dollars (trillions)
          </text>

          {/* Column titles */}
          <text x={COL1_CX} y={44} textAnchor="middle" className="debt-holders-colhead">
            {model.holdersColumn.heading}
          </text>
          <text x={COL2_CX} y={44} textAnchor="middle" className="debt-holders-colhead">
            {model.maturityColumn.heading}
          </text>
          <text x={COL2_CX} y={62} textAnchor="middle" className="debt-holders-subhead">
            {nonmkt ? "Marketable avg. interest rate" : "Avg. interest rate"}{" "}
            {model.maturityColumn.avgRateMarketableFormatted}
          </text>

          {/* Shared horizontal gridlines and y-axis ticks */}
          {model.scaleTicks.map((tick) => {
            const y = yOf(tick);
            const isZero = tick === 0;
            return (
              <g key={`dh-tick-${tick}`}>
                <line
                  x1={PLOT_LEFT}
                  y1={y}
                  x2={PLOT_RIGHT}
                  y2={y}
                  stroke={isZero ? "var(--ink)" : "var(--grid)"}
                  strokeWidth={isZero ? 1.5 : 1}
                />
                <text x={PLOT_LEFT - 10} y={y + 4} textAnchor="end" className="waterfall-axis">
                  {formatDebtAxisTick(tick)}
                </text>
              </g>
            );
          })}

          {/* Column 1: gross federal debt by holder */}
          <g>
            {holderRects.map((rect) => (
              <rect
                key={`c1-${rect.seg.id}`}
                x={COL1_X}
                y={rect.top}
                width={BAR_W}
                height={rect.height}
                fill={rect.seg.color}
                fillOpacity="0.9"
                stroke="var(--paper)"
                strokeWidth="1.25"
              >
                <title>{holderSegmentTooltip(rect.seg, model.holdersColumn.dateLabel)}</title>
              </rect>
            ))}

            {/* Divider line between held by the public and intragovernmental */}
            <line
              x1={COL1_X}
              y1={publicTopBarY}
              x2={COL1_RIGHT}
              y2={publicTopBarY}
              stroke="var(--paper)"
              strokeWidth="2"
            />

            {/* Column 1 total above the bar */}
            <text
              x={COL1_CX}
              y={Math.max(col1TopY - 10, PLOT_TOP - 4)}
              textAnchor="middle"
              className="waterfall-val stock"
            >
              {model.holdersColumn.grossFormatted}
            </text>

            {/* Intragovernmental inline label */}
            {intraRect ? (
              <g>
                <line
                  x1={COL1_RIGHT}
                  y1={intraRect.midY}
                  x2={COL1_GROUP_BAR_X - 2}
                  y2={intraCenterY - 2}
                  stroke="var(--rule)"
                  strokeWidth="1"
                />
                <text
                  x={COL1_LABEL_X}
                  y={intraCenterY - 4}
                  textAnchor="start"
                  className="debt-holders-segname"
                >
                  {intraRect.seg.label}
                </text>
                <text
                  x={COL1_LABEL_X}
                  y={intraCenterY + 11}
                  textAnchor="start"
                  className="debt-holders-segval"
                >
                  {`${intraRect.seg.formatted} (${pct(intraRect.seg.shareOfGross, 1)} of gross)`}
                </text>
              </g>
            ) : null}

            {/* Held by the public group bracket and heading */}
            <line
              x1={COL1_GROUP_BAR_X}
              y1={publicGroupTopY}
              x2={COL1_GROUP_BAR_X}
              y2={publicGroupBottomY}
              stroke="var(--ink)"
              strokeOpacity="0.35"
              strokeWidth="2"
            />
            <text
              x={COL1_LABEL_X}
              y={publicHeaderY}
              textAnchor="start"
              className="debt-holders-grouphead"
            >
              {`Held by the public: ${model.holdersColumn.heldByPublicFormatted} (${pct(model.holdersColumn.heldByPublicShareOfGross, 1)} of gross)`}
            </text>

            {/* Public holder segments */}
            {publicLabels.map((item) => {
              const topY = item.centerY - item.boxHeight / 2;
              const valY = topY + item.seg.desktopLabelLines.length * 14 + 12;
              return (
                <g key={`c1-lbl-${item.seg.id}`}>
                  <line
                    x1={COL1_RIGHT}
                    y1={item.midY}
                    x2={COL1_GROUP_BAR_X - 2}
                    y2={topY + 10}
                    stroke="var(--rule)"
                    strokeWidth="1"
                  />
                  {item.seg.desktopLabelLines.map((line, lineIdx) => (
                    <text
                      key={`c1-line-${item.seg.id}-${lineIdx}`}
                      x={COL1_LABEL_X}
                      y={topY + 12 + lineIdx * 14}
                      textAnchor="start"
                      className={lineIdx === 0 ? "debt-holders-segname" : "debt-holders-segsub"}
                    >
                      {line}
                    </text>
                  ))}
                  <text
                    x={COL1_LABEL_X}
                    y={valY}
                    textAnchor="start"
                    className="debt-holders-segval"
                  >
                    {`${item.seg.formatted} (${pct(item.seg.shareOfPublic ?? 0, 1)} of public)`}
                  </text>
                </g>
              );
            })}

            {/* Column 1 dated stock label under baseline */}
            <text x={COL1_CX} y={PLOT_BOTTOM + 22} textAnchor="middle" className="waterfall-steplabel">
              {model.holdersColumn.dateLabel}
            </text>
            <text x={COL1_CX} y={PLOT_BOTTOM + 40} textAnchor="middle" className="waterfall-period">
              Stock
            </text>
          </g>

          {/* Column 2: marketable debt held by the public by security type */}
          <g>
            {maturityRects.map((rect) => (
              <rect
                key={`c2-${rect.seg.id}`}
                x={COL2_X}
                y={rect.top}
                width={BAR_W}
                height={rect.height}
                fill={rect.seg.color}
                fillOpacity="0.9"
                stroke="var(--paper)"
                strokeWidth="1.25"
              >
                <title>{maturitySegmentTooltip(rect.seg, model.maturityColumn.dateLabel)}</title>
              </rect>
            ))}

            {/* Nonmarketable debt held by the public, stacked on the marketable types */}
            {nonmkt && nonmktRect ? (
              <rect
                x={COL2_X}
                y={nonmktRect.top}
                width={BAR_W}
                height={nonmktRect.height}
                fill={nonmkt.color}
                fillOpacity="0.9"
                stroke="var(--paper)"
                strokeWidth="1.25"
              >
                <title>{`Nonmarketable debt held by the public (${model.maturityColumn.dateLabel}): ${nonmkt.formatted} (${pct(nonmkt.shareOfPublic, 1)} of debt held by the public)`}</title>
              </rect>
            ) : null}

            {/* Column 2 total above the bar */}
            <text
              x={COL2_CX}
              y={Math.max(col2TopY - 10, PLOT_TOP - 4)}
              textAnchor="middle"
              className="waterfall-val stock"
            >
              {model.maturityColumn.columnTotalFormatted}
            </text>

            {nonmkt && nonmktRect && nonmktCenterY !== null ? (
              <g>
                <line
                  x1={COL2_RIGHT}
                  y1={nonmktRect.midY}
                  x2={COL2_LABEL_X - 6}
                  y2={nonmktCenterY - 3}
                  stroke="var(--rule)"
                  strokeWidth="1"
                />
                <text
                  x={COL2_LABEL_X}
                  y={nonmktCenterY - 4}
                  textAnchor="start"
                  className="debt-holders-segname"
                >
                  {nonmkt.label}
                </text>
                <text
                  x={COL2_LABEL_X}
                  y={nonmktCenterY + 11}
                  textAnchor="start"
                  className="debt-holders-segval"
                >
                  {`${nonmkt.formatted} (${pct(nonmkt.shareOfPublic, 1)} of public) · savings bonds and other`}
                </text>
              </g>
            ) : null}

            {/* Marketable security inline labels with average interest rates */}
            {maturityLabels.map((item) => (
              <g key={`c2-lbl-${item.seg.id}`}>
                <line
                  x1={COL2_RIGHT}
                  y1={item.midY}
                  x2={COL2_LABEL_X - 6}
                  y2={item.centerY - 3}
                  stroke="var(--rule)"
                  strokeWidth="1"
                />
                <text
                  x={COL2_LABEL_X}
                  y={item.centerY - 4}
                  textAnchor="start"
                  className="debt-holders-segname"
                >
                  {item.seg.label}
                </text>
                <text
                  x={COL2_LABEL_X}
                  y={item.centerY + 11}
                  textAnchor="start"
                  className="debt-holders-segval"
                >
                  {`${item.seg.formatted} (${pct(item.seg.shareOfMarketable, 1)}) · ${item.seg.rateFormatted} avg. rate`}
                </text>
              </g>
            ))}

            {/* Column 2 dated stock label under baseline */}
            <text x={COL2_CX} y={PLOT_BOTTOM + 22} textAnchor="middle" className="waterfall-steplabel">
              {model.maturityColumn.dateLabel}
            </text>
            <text x={COL2_CX} y={PLOT_BOTTOM + 40} textAnchor="middle" className="waterfall-period">
              Stock
            </text>
          </g>
        </svg>
      </div>

      {/* Phone (<640px): stacked grounded bars on one shared dollar scale, with lists underneath */}
      <div className="debt-holders-mobile" role="group" aria-label={model.ariaLabel}>
        <div className="debt-holders-mobile-panel">
          <div className="sankey-mobile-head">
            <h3>{model.holdersColumn.heading}</h3>
            <span className="fig">{model.holdersColumn.grossFormatted}</span>
          </div>
          <p className="debt-holders-mobile-date">
            {model.holdersColumn.dateLabel} (stock, shared dollar scale)
          </p>
          <MobileStackedBar
            segments={model.holdersColumn.segments}
            scaleMax={model.scaleMax}
            scaleTicks={model.scaleTicks}
            titlePrefix={model.holdersColumn.dateLabel}
          />
          <div className="sankey-mobile-group">
            <div className="sankey-mobile-grouphead">
              <span>Held by the public</span>
              <span className="fig">
                {model.holdersColumn.heldByPublicFormatted} (
                {pct(model.holdersColumn.heldByPublicShareOfGross, 1)} of gross)
              </span>
            </div>
            <ul className="sankey-mobile-list">
              {mobilePublicSegments.map((seg) => (
                <li key={`m-pub-${seg.id}`}>
                  <span className="sankey-mobile-name">
                    <span
                      className="sankey-swatch"
                      style={{ background: seg.color }}
                      aria-hidden="true"
                    />
                    <span>{seg.label}</span>
                  </span>
                  <span className="sankey-mobile-val">
                    {seg.formatted}
                    <span className="debt-holders-mobile-rate">
                      {pct(seg.shareOfPublic ?? 0, 1)} of public
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
          {mobileIntraSegment ? (
            <ul className="sankey-mobile-list">
              <li>
                <span className="sankey-mobile-name">
                  <span
                    className="sankey-swatch"
                    style={{ background: mobileIntraSegment.color }}
                    aria-hidden="true"
                  />
                  <span>{mobileIntraSegment.label}</span>
                </span>
                <span className="sankey-mobile-val">
                  {mobileIntraSegment.formatted}
                  <span className="debt-holders-mobile-rate">
                    {pct(mobileIntraSegment.shareOfGross, 1)} of gross
                  </span>
                </span>
              </li>
            </ul>
          ) : null}
        </div>

        <div className="debt-holders-mobile-panel">
          <div className="sankey-mobile-head">
            <h3>{model.maturityColumn.heading}</h3>
            <span className="fig">{model.maturityColumn.columnTotalFormatted}</span>
          </div>
          <p className="debt-holders-mobile-date">
            {model.maturityColumn.dateLabel} (stock, shared dollar scale)
          </p>
          <MobileStackedBar
            segments={
              nonmkt
                ? [...model.maturityColumn.segments, { id: "nonmarketable", ...nonmkt }]
                : model.maturityColumn.segments
            }
            scaleMax={model.scaleMax}
            scaleTicks={model.scaleTicks}
            titlePrefix={model.maturityColumn.dateLabel}
          />
          <ul className="sankey-mobile-list">
            {model.maturityColumn.segments.map((seg) => (
              <li key={`m-mkt-${seg.id}`}>
                <span className="sankey-mobile-name">
                  <span
                    className="sankey-swatch"
                    style={{ background: seg.color }}
                    aria-hidden="true"
                  />
                  <span>{seg.label}</span>
                </span>
                <span className="sankey-mobile-val">
                  {seg.formatted} ({pct(seg.shareOfMarketable, 1)})
                  <span className="debt-holders-mobile-rate">{seg.rateFormatted} avg. rate</span>
                </span>
              </li>
            ))}
            {nonmkt ? (
              <li>
                <span className="sankey-mobile-name">
                  <span
                    className="sankey-swatch"
                    style={{ background: nonmkt.color }}
                    aria-hidden="true"
                  />
                  <span>Nonmarketable (savings bonds and other)</span>
                </span>
                <span className="sankey-mobile-val">
                  {nonmkt.formatted}
                  <span className="debt-holders-mobile-rate">
                    {pct(nonmkt.shareOfPublic, 1)} of public
                  </span>
                </span>
              </li>
            ) : null}
          </ul>
          <p className="note">
            Average interest rate on marketable debt: {model.maturityColumn.avgRateMarketableFormatted}{" "}
            (all interest-bearing debt: {model.maturityColumn.avgRateInterestBearingFormatted}).
          </p>
        </div>
      </div>

      {/* Teaching sentences computed from data */}
      <div className="debt-holders-sentences">
        {model.summarySentences.map((sentence) => (
          <p key={sentence} className="sentence">
            {sentence}
          </p>
        ))}
      </div>

      {/* Show the numbers: one table per column plus recent quarterly holder history */}
      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="debt-holders-tables">
          <div className="debt-holders-tableblock">
            <p className="scrollhint">Swipe horizontally to see all columns.</p>
            <div className="tablewrap">
              <table className="sheet debt-holders-table">
                <caption className="debt-holders-table-caption">
                  Gross federal debt by holder ({model.holdersColumn.dateLabel}, stock, $ billions)
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Category</th>
                    <th scope="col">$ billions</th>
                    <th scope="col">Share of public</th>
                    <th scope="col">Share of gross</th>
                  </tr>
                </thead>
                <tbody>
                  {publicSegmentsForTable.map((seg) => (
                    <tr key={`tbl-h-${seg.id}`}>
                      <td>{seg.label}</td>
                      <td>{formatDebtStockDollars(seg.value, { trillions: false })}</td>
                      <td>{pct(seg.shareOfPublic ?? 0, 1)}</td>
                      <td>{pct(seg.shareOfGross, 1)}</td>
                    </tr>
                  ))}
                  <tr className="sankey-table-total">
                    <th scope="row" className="budget-comp-rowhead">
                      Debt held by the public
                    </th>
                    <td>
                      {formatDebtStockDollars(model.holdersColumn.heldByPublic, {
                        trillions: false,
                      })}
                    </td>
                    <td>{pct(100, 1)}</td>
                    <td>{pct(model.holdersColumn.heldByPublicShareOfGross, 1)}</td>
                  </tr>
                  <tr>
                    <td>Intragovernmental holdings</td>
                    <td>
                      {formatDebtStockDollars(model.holdersColumn.intragovernmental, {
                        trillions: false,
                      })}
                    </td>
                    <td className="budget-comp-na">Not applicable</td>
                    <td>{pct(model.holdersColumn.intragovernmentalShareOfGross, 1)}</td>
                  </tr>
                  <tr className="sankey-table-total">
                    <th scope="row" className="budget-comp-rowhead">
                      Gross federal debt
                    </th>
                    <td>
                      {formatDebtStockDollars(model.holdersColumn.gross, { trillions: false })}
                    </td>
                    <td className="budget-comp-na">Not applicable</td>
                    <td>{pct(100, 1)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="debt-holders-tableblock">
            <p className="scrollhint">Swipe horizontally to see all columns.</p>
            <div className="tablewrap">
              <table className="sheet debt-holders-table">
                <caption className="debt-holders-table-caption">
                  {nonmkt ? "Debt held by the public by type" : "Marketable debt held by the public"} and average interest rates (
                  {model.maturityColumn.dateLabel}, stock)
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Security type</th>
                    <th scope="col">$ billions</th>
                    <th scope="col">Share of marketable</th>
                    <th scope="col">Average interest rate</th>
                  </tr>
                </thead>
                <tbody>
                  {model.maturityColumn.segments.map((seg) => (
                    <tr key={`tbl-m-${seg.id}`}>
                      <td>{seg.tableLabel}</td>
                      <td>{formatDebtStockDollars(seg.value, { trillions: false })}</td>
                      <td>{pct(seg.shareOfMarketable, 1)}</td>
                      <td>{seg.rateExact}</td>
                    </tr>
                  ))}
                  <tr className="sankey-table-total">
                    <th scope="row" className="budget-comp-rowhead">
                      Total marketable debt held by the public
                    </th>
                    <td>
                      {formatDebtStockDollars(model.maturityColumn.totalMarketable, {
                        trillions: false,
                      })}
                    </td>
                    <td>{pct(100, 1)}</td>
                    <td>{model.maturityColumn.avgRateMarketableExact}</td>
                  </tr>
                  {nonmkt ? (
                    <tr>
                      <td>Nonmarketable debt held by the public</td>
                      <td>{formatDebtStockDollars(nonmkt.value, { trillions: false })}</td>
                      <td className="budget-comp-na">Not applicable</td>
                      <td className="budget-comp-na">Not applicable</td>
                    </tr>
                  ) : null}
                  {nonmkt ? (
                    <tr className="sankey-table-total">
                      <th scope="row" className="budget-comp-rowhead">
                        Debt held by the public
                      </th>
                      <td>
                        {formatDebtStockDollars(model.maturityColumn.columnTotal, {
                          trillions: false,
                        })}
                      </td>
                      <td className="budget-comp-na">Not applicable</td>
                      <td className="budget-comp-na">Not applicable</td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>
            <p className="note">
              On {model.maturityColumn.dateLabel}, total public debt outstanding in MSPD Table 1
              was{" "}
              {formatDebtStockDollars(model.maturityColumn.mspdTotalPublicDebt.total, {
                trillions: false,
              })}{" "}
              (
              {formatDebtStockDollars(model.maturityColumn.mspdTotalPublicDebt.heldByPublic, {
                trillions: false,
              })}{" "}
              held by the public and{" "}
              {formatDebtStockDollars(model.maturityColumn.mspdTotalPublicDebt.intragovernmental, {
                trillions: false,
              })}{" "}
              intragovernmental). The average interest rate on all interest-bearing debt was{" "}
              {model.maturityColumn.avgRateInterestBearingExact}.
            </p>
          </div>

          {model.history.length > 1 ? (
            <div className="debt-holders-tableblock">
              <p className="scrollhint">Swipe horizontally to see all quarterly columns.</p>
              <div className="tablewrap">
                <table className="sheet">
                  <caption className="debt-holders-table-caption">
                    Quarterly debt holders, {firstHistoryQuarter} to {lastHistoryQuarter}{" "}
                    (end-of-quarter stocks from FRED's quarterly series, $ billions)
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Quarter</th>
                      <th scope="col">Gross debt</th>
                      <th scope="col">Held by the public</th>
                      <th scope="col">Intragovernmental</th>
                      <th scope="col">Federal Reserve</th>
                      <th scope="col">Foreign</th>
                      <th scope="col">Other holders (residual)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {model.history.map((row) => (
                      <tr key={`tbl-q-${row.observation_date}`}>
                        <td>{row.quarter}</td>
                        <td>{formatDebtStockDollars(row.gross, { trillions: false })}</td>
                        <td>{formatDebtStockDollars(row.held_by_public, { trillions: false })}</td>
                        <td>
                          {formatDebtStockDollars(row.intragovernmental, { trillions: false })}
                        </td>
                        <td>
                          {formatDebtStockDollars(row.federal_reserve, { trillions: false })}
                        </td>
                        <td>{formatDebtStockDollars(row.foreign, { trillions: false })}</td>
                        <td>
                          {formatDebtStockDollars(row.other_domestic_residual, {
                            trillions: false,
                          })}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
        </div>
      </details>

      <div className="budget-notes">
        <p className="note">{model.residualMethodNote}</p>
        {model.holderDefinitionNote ? <p className="note">{model.holderDefinitionNote}</p> : null}
        <p className="note">{model.mspdContextNote}</p>
        <p className="note">{model.sourceNote}</p>
      </div>
    </div>
  );
}
