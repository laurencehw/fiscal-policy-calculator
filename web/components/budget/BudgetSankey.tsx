"use client";

import {
  formatBudgetDollars,
  formatBudgetValue,
  formatComparisonDiff,
  formatComparisonLevel,
  formatShare,
  NO_COMPARABLE_ACTUAL_TEXT,
  sankeyAriaLabel,
  type ActualComparisonModel,
  type BudgetGroupId,
  type BudgetNode,
  type BudgetNodeId,
  type BudgetUnit,
  type OverlayBand,
  type OverlayResult,
  type YearSankeyModel,
} from "@/lib/anatomy";
import { money, pct } from "@/lib/format";

const SVG_W = 1160;
const SVG_H = 610;
const PLOT_TOP = 74;
const PLOT_BOTTOM = 556;
const PLOT_H = PLOT_BOTTOM - PLOT_TOP;

const LEFT_LABEL_X = 232;
const LEFT_BAR_X = 242;
const BAR_W = 18;
const CENTER_BAR_X = 476;
const CENTER_BAR_W = 22;
const RIGHT_BAR_X = 714;
const RIGHT_LABEL_X = 742;
const BRACKET_X = 974;
const BRACKET_LABEL_X = 986;

const NODE_GAP = 8;
const GROUP_GAP = 20;
const MIN_LABEL_GAP = 32;
const MIN_BRACKET_GAP = 38;

type PlacedNode = {
  node: BudgetNode;
  y0: number;
  y1: number;
  rawH: number;
  midY: number;
  labelY: number;
  centerY0: number;
  centerY1: number;
};

type PlacedGroup = {
  id: BudgetGroupId;
  label: string;
  total: number;
  share: number;
  y0: number;
  y1: number;
  labelY: number;
};

/** Resolve vertical label positions to guarantee at least minGap between adjacent labels. */
function resolvePositions(ideals: number[], minGap: number, minY: number, maxY: number): number[] {
  if (ideals.length === 0) return [];
  const ys = [...ideals];
  for (let i = 1; i < ys.length; i += 1) {
    if (ys[i] < ys[i - 1] + minGap) {
      ys[i] = ys[i - 1] + minGap;
    }
  }
  if (ys[ys.length - 1] > maxY) {
    ys[ys.length - 1] = maxY;
    for (let i = ys.length - 2; i >= 0; i -= 1) {
      if (ys[i] > ys[i + 1] - minGap) {
        ys[i] = ys[i + 1] - minGap;
      }
    }
  }
  if (ys[0] < minY) {
    ys[0] = minY;
    for (let i = 1; i < ys.length; i += 1) {
      if (ys[i] < ys[i - 1] + minGap) {
        ys[i] = ys[i - 1] + minGap;
      }
    }
  }
  return ys;
}

function ribbonPath(x0: number, y0a: number, y0b: number, x1: number, y1a: number, y1b: number): string {
  const cx = (x0 + x1) / 2;
  return [
    `M ${x0} ${y0a}`,
    `C ${cx} ${y0a}, ${cx} ${y1a}, ${x1} ${y1a}`,
    `L ${x1} ${y1b}`,
    `C ${cx} ${y1b}, ${cx} ${y0b}, ${x0} ${y0b}`,
    "Z",
  ].join(" ");
}

function formatOverlayDelta(band: OverlayBand, gdp: number, unit: BudgetUnit): string {
  const sign = band.delta > 0 ? "+" : "-";
  if (unit === "pct_gdp") {
    const share = (band.absValue / (gdp > 0 ? gdp : 1)) * 100;
    return `${sign}${pct(share, 1)}`;
  }
  return money(band.delta, { trillions: true });
}

function nodeFill(node: BudgetNode, hatchId: string): string {
  return node.hatched ? `url(#${hatchId})` : node.color;
}

function layoutDesktop(model: YearSankeyModel) {
  const leftGaps = Math.max(0, model.left.length - 1) * NODE_GAP;
  let rightGaps = 0;
  for (let i = 1; i < model.right.length; i += 1) {
    rightGaps += model.right[i].group !== model.right[i - 1].group ? GROUP_GAP : NODE_GAP;
  }

  const flowHeight = Math.max(120, PLOT_H - Math.max(leftGaps, rightGaps));
  const total = Math.max(model.leftTotal, model.rightTotal, 1);
  const scale = flowHeight / total;

  const leftStackH = model.leftTotal * scale + leftGaps;
  const rightStackH = model.rightTotal * scale + rightGaps;
  const centerY0 = PLOT_TOP + (PLOT_H - flowHeight) / 2;
  const centerY1 = centerY0 + flowHeight;

  let leftCursor = PLOT_TOP + (PLOT_H - leftStackH) / 2;
  let centerLeftCursor = centerY0;
  const leftPlaced: PlacedNode[] = model.left.map((node, index) => {
    const rawH = node.value * scale;
    const y0 = leftCursor;
    const y1 = y0 + rawH;
    const cy0 = centerLeftCursor;
    const cy1 = cy0 + rawH;
    leftCursor = y1 + (index < model.left.length - 1 ? NODE_GAP : 0);
    centerLeftCursor = cy1;
    return {
      node,
      y0,
      y1,
      rawH,
      midY: (y0 + y1) / 2,
      labelY: (y0 + y1) / 2,
      centerY0: cy0,
      centerY1: cy1,
    };
  });

  let rightCursor = PLOT_TOP + (PLOT_H - rightStackH) / 2;
  let centerRightCursor = centerY0;
  const rightPlaced: PlacedNode[] = model.right.map((node, index) => {
    const rawH = node.value * scale;
    const y0 = rightCursor;
    const y1 = y0 + rawH;
    const cy0 = centerRightCursor;
    const cy1 = cy0 + rawH;
    const next = model.right[index + 1];
    const gap = next ? (next.group !== node.group ? GROUP_GAP : NODE_GAP) : 0;
    rightCursor = y1 + gap;
    centerRightCursor = cy1;
    return {
      node,
      y0,
      y1,
      rawH,
      midY: (y0 + y1) / 2,
      labelY: (y0 + y1) / 2,
      centerY0: cy0,
      centerY1: cy1,
    };
  });

  const leftLabelYs = resolvePositions(
    leftPlaced.map((item) => item.midY),
    MIN_LABEL_GAP,
    PLOT_TOP + 12,
    PLOT_BOTTOM - 12,
  );
  leftPlaced.forEach((item, i) => {
    item.labelY = leftLabelYs[i];
  });

  const rightLabelYs = resolvePositions(
    rightPlaced.map((item) => item.midY),
    MIN_LABEL_GAP,
    PLOT_TOP + 12,
    PLOT_BOTTOM - 12,
  );
  rightPlaced.forEach((item, i) => {
    item.labelY = rightLabelYs[i];
  });

  const groups: PlacedGroup[] = model.groups
    .map((group) => {
      const members = rightPlaced.filter((item) => item.node.group === group.id);
      if (members.length === 0) return null;
      const y0 = members[0].y0;
      const y1 = members[members.length - 1].y1;
      return {
        id: group.id,
        label: group.label,
        total: group.total,
        share: group.share,
        y0,
        y1,
        labelY: (y0 + y1) / 2,
      };
    })
    .filter((group): group is PlacedGroup => group !== null);

  const bracketYs = resolvePositions(
    groups.map((group) => group.labelY),
    MIN_BRACKET_GAP,
    PLOT_TOP + 14,
    PLOT_BOTTOM - 14,
  );
  groups.forEach((group, i) => {
    group.labelY = bracketYs[i];
  });

  return { scale, centerY0, centerY1, leftPlaced, rightPlaced, groups };
}

function MobileStackedBar({
  nodes,
  total,
  bandByNode,
  hatchId,
  label,
}: {
  nodes: BudgetNode[];
  total: number;
  bandByNode: Map<BudgetNodeId, OverlayBand>;
  hatchId: string;
  label: string;
}) {
  const width = 360;
  const height = 28;
  const denom = total > 0 ? total : 1;
  let cursor = 0;

  return (
    <svg className="sankey-mobile-bar" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
      <defs>
        <pattern id={hatchId} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" fill="var(--adds)" fillOpacity="0.18" />
          <line x1="0" y1="0" x2="0" y2="6" stroke="var(--adds)" strokeWidth="2" />
        </pattern>
      </defs>
      {nodes.map((node) => {
        const w = (node.value / denom) * width;
        const x = cursor;
        cursor += w;
        const band = bandByNode.get(node.id);
        const bandW = band ? Math.min(Math.max((band.absValue / denom) * width, 4), Math.max(w, 4)) : 0;
        return (
          <g key={node.id}>
            <rect
              x={x}
              y={0}
              width={Math.max(w, 0.75)}
              height={height}
              fill={nodeFill(node, hatchId)}
              stroke="var(--paper)"
              strokeWidth="1"
            />
            {band ? (
              <rect
                x={band.delta < 0 ? Math.max(x, x + w - bandW) : x}
                y={1}
                width={bandW}
                height={height - 2}
                fill="var(--ink)"
                fillOpacity="0.22"
                stroke="var(--ink)"
                strokeWidth="1.5"
                strokeDasharray="3 2"
              />
            ) : null}
          </g>
        );
      })}
    </svg>
  );
}

function ComparisonTable({
  comparison,
  unit,
  caption,
}: {
  comparison: ActualComparisonModel;
  unit: BudgetUnit;
  caption: string;
}) {
  return (
    <div className="budget-comparison-tableblock">
      <p className="scrollhint">Swipe horizontally to see all columns.</p>
      <div className="tablewrap">
        <table className="sheet budget-comparison-table">
          <caption className="budget-comparison-caption">{caption}</caption>
          <thead>
            <tr>
              <th scope="col">Line item</th>
              <th scope="col">Projection</th>
              <th scope="col">Actual</th>
              <th scope="col">Difference</th>
            </tr>
          </thead>
          <tbody>
            {comparison.rows.map((row) => {
              const rowLabel = row.basisNote ? `${row.label} (${row.basisNote})` : row.label;
              const projText = formatComparisonLevel(row.projected, comparison.gdp, unit);
              const actualText =
                row.actual === null
                  ? NO_COMPARABLE_ACTUAL_TEXT
                  : formatComparisonLevel(row.actual, comparison.gdp, unit);
              const diffText = formatComparisonDiff(row.difference, comparison.gdp, unit);

              return (
                <tr key={row.id} className={row.isTotal ? "sankey-table-total" : undefined}>
                  {row.isTotal ? (
                    <th scope="row" className="budget-comp-rowhead">
                      {rowLabel}
                    </th>
                  ) : (
                    <td>{rowLabel}</td>
                  )}
                  <td>{projText}</td>
                  <td className={row.actual === null ? "budget-comp-na" : undefined}>
                    {actualText}
                  </td>
                  <td>{diffText}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function BudgetSankey({
  model,
  unit,
  overlay,
  comparison = null,
}: {
  model: YearSankeyModel;
  unit: BudgetUnit;
  overlay: OverlayResult;
  comparison?: ActualComparisonModel | null;
}) {
  const ariaLabel = sankeyAriaLabel(model, unit);
  const { scale, centerY0, centerY1, leftPlaced, rightPlaced, groups } = layoutDesktop(model);

  const bandByNode = new Map<BudgetNodeId, OverlayBand>();
  if (overlay.status === "active") {
    for (const band of overlay.nodeBands) {
      bandByNode.set(band.nodeId, band);
    }
  }

  const isActualBasis = model.basis === "actual";
  const basisKey = model.basis ?? "baseline";
  const desktopHatchId = `budget-hatch-desktop-${model.year}-${basisKey}`;
  const mobileInHatchId = `budget-hatch-in-${model.year}-${basisKey}`;
  const mobileOutHatchId = `budget-hatch-out-${model.year}-${basisKey}`;

  const centerTitle = `Federal budget, FY${model.year}`;
  const centerFlowTag = isActualBasis
    ? `Per year, FY${model.year} · ${model.basisLabel ?? "Treasury MTS actual"}`
    : model.projected
      ? `Per year, FY${model.year} · CBO projection`
      : `Per year, FY${model.year}`;
  const totalFormatted = formatBudgetValue(model.rightTotal, model.gdp, unit, {
    trillions: true,
    includeGdpSuffix: true,
  });
  const comparisonCaption = comparison
    ? `FY${comparison.year} projected vs actual (${unit === "pct_gdp" ? "% of GDP" : "$ billions"}; difference is actual minus projection)`
    : "";

  return (
    <div className="sankey-wrap">
      <div className="sankey-desktop">
        <svg className="sankey-svg" viewBox={`0 0 ${SVG_W} ${SVG_H}`} role="img" aria-label={ariaLabel}>
          <defs>
            <pattern id={desktopHatchId} width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="8" height="8" fill="var(--adds)" fillOpacity="0.16" />
              <line x1="0" y1="0" x2="0" y2="8" stroke="var(--adds)" strokeWidth="2.4" />
            </pattern>
          </defs>

          <text x={LEFT_BAR_X + BAR_W} y={24} textAnchor="end" className="sankey-colhead">
            Money in
          </text>
          <text x={CENTER_BAR_X + CENTER_BAR_W / 2} y={24} textAnchor="middle" className="sankey-centerhead">
            {centerTitle}
          </text>
          <text x={CENTER_BAR_X + CENTER_BAR_W / 2} y={42} textAnchor="middle" className="sankey-subhead">
            {centerFlowTag}
          </text>
          <text x={RIGHT_BAR_X} y={24} textAnchor="start" className="sankey-colhead">
            Money out
          </text>

          {/* Left ribbons: revenue, offsetting receipts, borrowing -> center */}
          {leftPlaced.map((item) => {
            const band = bandByNode.get(item.node.id);
            const bandH = band ? Math.min(Math.max(band.absValue * scale, 3), Math.max(item.rawH, 3)) : 0;
            const bandY0 = band && band.delta < 0 ? Math.max(item.y0, item.y1 - bandH) : item.y0;
            const bandCY0 = band && band.delta < 0 ? Math.max(item.centerY0, item.centerY1 - bandH) : item.centerY0;

            return (
              <g key={`left-ribbon-${item.node.id}`}>
                <path
                  d={ribbonPath(
                    LEFT_BAR_X + BAR_W,
                    item.y0,
                    item.y1,
                    CENTER_BAR_X,
                    item.centerY0,
                    item.centerY1,
                  )}
                  fill={nodeFill(item.node, desktopHatchId)}
                  fillOpacity={item.node.hatched ? 0.55 : 0.28}
                >
                  <title>
                    {`${item.node.label}: ${formatBudgetValue(item.node.value, model.gdp, unit, { trillions: true, includeGdpSuffix: true })} (${formatShare(item.node.share)})`}
                  </title>
                </path>
                {band ? (
                  <path
                    d={ribbonPath(
                      LEFT_BAR_X + BAR_W,
                      bandY0,
                      bandY0 + bandH,
                      CENTER_BAR_X,
                      bandCY0,
                      bandCY0 + bandH,
                    )}
                    fill="var(--ink)"
                    fillOpacity="0.16"
                    stroke="var(--ink)"
                    strokeWidth="1"
                    strokeDasharray="4 2"
                  />
                ) : null}
              </g>
            );
          })}

          {/* Right ribbons: center -> mandatory, discretionary, net interest, surplus */}
          {rightPlaced.map((item) => {
            const band = bandByNode.get(item.node.id);
            const bandH = band ? Math.min(Math.max(band.absValue * scale, 3), Math.max(item.rawH, 3)) : 0;
            const bandY0 = band && band.delta < 0 ? Math.max(item.y0, item.y1 - bandH) : item.y0;
            const bandCY0 = band && band.delta < 0 ? Math.max(item.centerY0, item.centerY1 - bandH) : item.centerY0;

            return (
              <g key={`right-ribbon-${item.node.id}`}>
                <path
                  d={ribbonPath(
                    CENTER_BAR_X + CENTER_BAR_W,
                    item.centerY0,
                    item.centerY1,
                    RIGHT_BAR_X,
                    item.y0,
                    item.y1,
                  )}
                  fill={item.node.color}
                  fillOpacity="0.28"
                >
                  <title>
                    {`${item.node.label}: ${formatBudgetValue(item.node.value, model.gdp, unit, { trillions: true, includeGdpSuffix: true })} (${formatShare(item.node.share)})`}
                  </title>
                </path>
                {band ? (
                  <path
                    d={ribbonPath(
                      CENTER_BAR_X + CENTER_BAR_W,
                      bandCY0,
                      bandCY0 + bandH,
                      RIGHT_BAR_X,
                      bandY0,
                      bandY0 + bandH,
                    )}
                    fill="var(--ink)"
                    fillOpacity="0.16"
                    stroke="var(--ink)"
                    strokeWidth="1"
                    strokeDasharray="4 2"
                  />
                ) : null}
              </g>
            );
          })}

          {/* Center column */}
          <rect
            x={CENTER_BAR_X}
            y={centerY0}
            width={CENTER_BAR_W}
            height={centerY1 - centerY0}
            fill="var(--ink)"
            rx="1"
          />
          <text
            x={CENTER_BAR_X + CENTER_BAR_W / 2}
            y={centerY1 + 22}
            textAnchor="middle"
            className="sankey-centertotal"
          >
            {totalFormatted}
          </text>

          {/* Left nodes and inline labels */}
          {leftPlaced.map((item) => {
            const barH = Math.max(item.rawH, 1.5);
            const band = bandByNode.get(item.node.id);
            const bandH = band ? Math.min(Math.max(band.absValue * scale, 5), Math.max(barH, 10)) : 0;
            const bandY = band && band.delta < 0 ? Math.max(item.y0, item.y0 + barH - bandH) : item.y0;
            const needsLeader = Math.abs(item.labelY - item.midY) > 3;
            const valueText = `${formatBudgetValue(item.node.value, model.gdp, unit, { trillions: true })} (${formatShare(item.node.share)})`;

            return (
              <g key={`left-node-${item.node.id}`}>
                <rect
                  x={LEFT_BAR_X}
                  y={item.y0}
                  width={BAR_W}
                  height={barH}
                  fill={nodeFill(item.node, desktopHatchId)}
                  stroke={item.node.hatched ? "var(--adds)" : "none"}
                  strokeWidth={item.node.hatched ? 1 : 0}
                />
                {band ? (
                  <rect
                    x={LEFT_BAR_X - 3}
                    y={bandY}
                    width={BAR_W + 6}
                    height={bandH}
                    fill="var(--ink)"
                    fillOpacity="0.2"
                    stroke="var(--ink)"
                    strokeWidth="1.5"
                    strokeDasharray="3 2"
                  />
                ) : null}
                {needsLeader ? (
                  <line
                    x1={LEFT_LABEL_X + 3}
                    y1={item.labelY}
                    x2={LEFT_BAR_X - 2}
                    y2={item.midY}
                    stroke="var(--rule)"
                    strokeWidth="1"
                  />
                ) : null}
                <text x={LEFT_LABEL_X} y={item.labelY - 2} textAnchor="end" className="sankey-nodelabel">
                  {item.node.label}
                </text>
                <text x={LEFT_LABEL_X} y={item.labelY + 12} textAnchor="end" className="sankey-nodeval">
                  {valueText}
                  {band ? `  [${formatOverlayDelta(band, model.gdp, unit)}]` : ""}
                </text>
              </g>
            );
          })}

          {/* Right nodes and inline labels */}
          {rightPlaced.map((item) => {
            const barH = Math.max(item.rawH, 1.5);
            const band = bandByNode.get(item.node.id);
            const bandH = band ? Math.min(Math.max(band.absValue * scale, 5), Math.max(barH, 10)) : 0;
            const bandY = band && band.delta < 0 ? Math.max(item.y0, item.y0 + barH - bandH) : item.y0;
            const needsLeader = Math.abs(item.labelY - item.midY) > 3;
            const valueText = `${formatBudgetValue(item.node.value, model.gdp, unit, { trillions: true })} (${formatShare(item.node.share)})`;

            return (
              <g key={`right-node-${item.node.id}`}>
                <rect x={RIGHT_BAR_X} y={item.y0} width={BAR_W} height={barH} fill={item.node.color} />
                {band ? (
                  <rect
                    x={RIGHT_BAR_X - 3}
                    y={bandY}
                    width={BAR_W + 6}
                    height={bandH}
                    fill="var(--ink)"
                    fillOpacity="0.2"
                    stroke="var(--ink)"
                    strokeWidth="1.5"
                    strokeDasharray="3 2"
                  />
                ) : null}
                {needsLeader ? (
                  <line
                    x1={RIGHT_BAR_X + BAR_W + 2}
                    y1={item.midY}
                    x2={RIGHT_LABEL_X - 3}
                    y2={item.labelY}
                    stroke="var(--rule)"
                    strokeWidth="1"
                  />
                ) : null}
                <text x={RIGHT_LABEL_X} y={item.labelY - 2} textAnchor="start" className="sankey-nodelabel">
                  {item.node.label}
                </text>
                <text x={RIGHT_LABEL_X} y={item.labelY + 12} textAnchor="start" className="sankey-nodeval">
                  {valueText}
                  {band ? `  [${formatOverlayDelta(band, model.gdp, unit)}]` : ""}
                </text>
              </g>
            );
          })}

          {/* Right group brackets */}
          {groups.map((group) => {
            const mid = (group.y0 + group.y1) / 2;
            const spanH = Math.max(group.y1 - group.y0, 2);
            const y0 = group.y0;
            const y1 = group.y0 + spanH;
            return (
              <g key={`group-${group.id}`}>
                <path
                  d={`M ${BRACKET_X - 6} ${y0} L ${BRACKET_X} ${y0} L ${BRACKET_X} ${y1} L ${BRACKET_X - 6} ${y1}`}
                  fill="none"
                  stroke="var(--rule)"
                  strokeWidth="1.25"
                />
                <line
                  x1={BRACKET_X}
                  y1={mid}
                  x2={BRACKET_LABEL_X - 4}
                  y2={group.labelY}
                  stroke="var(--rule)"
                  strokeWidth="1"
                />
                <text x={BRACKET_LABEL_X} y={group.labelY - 2} textAnchor="start" className="sankey-grouplabel">
                  {group.label}
                </text>
                <text x={BRACKET_LABEL_X} y={group.labelY + 13} textAnchor="start" className="sankey-groupval">
                  {`${formatBudgetValue(group.total, model.gdp, unit, { trillions: true })} (${formatShare(group.share)})`}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Phone (<640px): two horizontal 100% stacked bars with full inline labels */}
      <div className="sankey-mobile">
        <p className="sankey-mobile-flowtag">{centerFlowTag}</p>

        <div className="sankey-mobile-panel">
          <div className="sankey-mobile-head">
            <h3>Money in</h3>
            <span className="fig">
              {formatBudgetValue(model.leftTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}
            </span>
          </div>
          <MobileStackedBar
            nodes={model.left}
            total={model.leftTotal}
            bandByNode={bandByNode}
            hatchId={mobileInHatchId}
            label={`Money in for FY${model.year}, totaling ${formatBudgetValue(model.leftTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`}
          />
          <ul className="sankey-mobile-list">
            {model.left.map((node) => {
              const band = bandByNode.get(node.id);
              return (
                <li key={node.id}>
                  <span className="sankey-mobile-name">
                    <span
                      className={node.hatched ? "sankey-swatch hatched" : "sankey-swatch"}
                      style={node.hatched ? undefined : { background: node.color }}
                      aria-hidden="true"
                    />
                    <span>
                      {node.label}
                      {node.note ? <small className="sankey-inline-note">{node.note}</small> : null}
                    </span>
                  </span>
                  <span className="sankey-mobile-val">
                    {formatBudgetValue(node.value, model.gdp, unit, { trillions: true })} ({formatShare(node.share)})
                    {band ? <em className="sankey-delta">{formatOverlayDelta(band, model.gdp, unit)}</em> : null}
                  </span>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="sankey-mobile-panel">
          <div className="sankey-mobile-head">
            <h3>Money out</h3>
            <span className="fig">
              {formatBudgetValue(model.rightTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}
            </span>
          </div>
          <MobileStackedBar
            nodes={model.right}
            total={model.rightTotal}
            bandByNode={bandByNode}
            hatchId={mobileOutHatchId}
            label={`Money out for FY${model.year}, totaling ${formatBudgetValue(model.rightTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`}
          />
          {model.groups.length > 0 ? (
            model.groups.map((group) => {
              const members = model.right.filter((node) => node.group === group.id);
              return (
                <div key={group.id} className="sankey-mobile-group">
                  <div className="sankey-mobile-grouphead">
                    <span>{group.label}</span>
                    <span className="fig">
                      {formatBudgetValue(group.total, model.gdp, unit, { trillions: true })} ({formatShare(group.share)})
                    </span>
                  </div>
                  <ul className="sankey-mobile-list">
                    {members.map((node) => {
                      const band = bandByNode.get(node.id);
                      return (
                        <li key={node.id}>
                          <span className="sankey-mobile-name">
                            <span className="sankey-swatch" style={{ background: node.color }} aria-hidden="true" />
                            <span>
                              {node.label}
                              {node.note ? <small className="sankey-inline-note">{node.note}</small> : null}
                            </span>
                          </span>
                          <span className="sankey-mobile-val">
                            {formatBudgetValue(node.value, model.gdp, unit, { trillions: true })} ({formatShare(node.share)})
                            {band ? <em className="sankey-delta">{formatOverlayDelta(band, model.gdp, unit)}</em> : null}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              );
            })
          ) : (
            <ul className="sankey-mobile-list">
              {model.right.map((node) => {
                const band = bandByNode.get(node.id);
                return (
                  <li key={node.id}>
                    <span className="sankey-mobile-name">
                      <span className="sankey-swatch" style={{ background: node.color }} aria-hidden="true" />
                      <span>
                        {node.label}
                        {node.note ? <small className="sankey-inline-note">{node.note}</small> : null}
                      </span>
                    </span>
                    <span className="sankey-mobile-val">
                      {formatBudgetValue(node.value, model.gdp, unit, { trillions: true })} ({formatShare(node.share)})
                      {band ? <em className="sankey-delta">{formatOverlayDelta(band, model.gdp, unit)}</em> : null}
                    </span>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>

      {/* Gap sentences and projected-vs-actual comparison table on the actual basis */}
      {comparison ? (
        <div className="budget-actual-gaps">
          <p className="sentence">{comparison.gaps.revenue}</p>
          <p className="sentence">{comparison.gaps.customsRefunds}</p>
          {comparison.gaps.cboReview ? (
            <p className="sentence">
              CBO&apos;s{" "}
              <a href={comparison.gaps.cboReview.url} target="_blank" rel="noopener noreferrer">
                {comparison.gaps.cboReview.title}
              </a>{" "}
              ({comparison.gaps.cboReview.date}) attributes the revenue shortfall to{" "}
              {comparison.gaps.cboReview.revenueReason}.
            </p>
          ) : null}
          <p className="sentence">{comparison.gaps.outlaysAndDeficit}</p>
        </div>
      ) : null}

      {comparison ? (
        <ComparisonTable comparison={comparison} unit={unit} caption={comparisonCaption} />
      ) : null}

      {/* Show the numbers table (required for every chart) */}
      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="sankey-numbers-tables">
          <div className="tablewrap">
            <table className="sheet">
              <caption className="sr-only">
                Federal budget flows for FY{model.year} in billions of dollars, percent of GDP, and{" "}
                {isActualBasis ? "share of net outlays" : "share of outlays"}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Line item</th>
                  <th scope="col">$ billions</th>
                  <th scope="col">% of GDP</th>
                  <th scope="col">{isActualBasis ? "Share of net outlays" : "Share of outlays"}</th>
                </tr>
              </thead>
              <tbody>
                <tr className="sankey-table-section">
                  <th scope="row" colSpan={4}>
                    Money in
                  </th>
                </tr>
                {model.left.map((node) => (
                  <tr key={`tbl-l-${node.id}`}>
                    <td>{node.label}</td>
                    <td>{formatBudgetDollars(node.value)}</td>
                    <td>{pct(node.pctGdp, 1)}</td>
                    <td>{formatShare(node.share)}</td>
                  </tr>
                ))}
                <tr className="sankey-table-total">
                  <th scope="row">Total money in</th>
                  <td>{formatBudgetDollars(model.leftTotal)}</td>
                  <td>{pct((model.leftTotal / model.gdp) * 100, 1)}</td>
                  <td>{formatShare((model.leftTotal / model.rightTotal) * 100)}</td>
                </tr>
                <tr className="sankey-table-section">
                  <th scope="row" colSpan={4}>
                    Money out
                  </th>
                </tr>
                {model.right.map((node) => (
                  <tr key={`tbl-r-${node.id}`}>
                    <td>{node.label}</td>
                    <td>{formatBudgetDollars(node.value)}</td>
                    <td>{pct(node.pctGdp, 1)}</td>
                    <td>{formatShare(node.share)}</td>
                  </tr>
                ))}
                <tr className="sankey-table-total">
                  <th scope="row">Total money out</th>
                  <td>{formatBudgetDollars(model.rightTotal)}</td>
                  <td>{pct((model.rightTotal / model.gdp) * 100, 1)}</td>
                  <td>{formatShare(100)}</td>
                </tr>
              </tbody>
            </table>
            <p className="note">
              {isActualBasis
                ? `FY${model.year} nominal GDP (CBO projection): ${formatBudgetDollars(model.gdp)}. Shares are percentages of net outlays (${formatBudgetDollars(model.outlaysTotal)}).`
                : `FY${model.year} nominal GDP: ${formatBudgetDollars(model.gdp)}. Net outlays (after offsetting receipts): ${formatBudgetDollars(model.outlaysTotal)}.`}
            </p>
          </div>
          {comparison ? (
            <ComparisonTable comparison={comparison} unit={unit} caption={comparisonCaption} />
          ) : null}
        </div>
      </details>
    </div>
  );
}
