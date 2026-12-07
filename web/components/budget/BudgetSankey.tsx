"use client";

import {
  buildSankeyLedger,
  formatBudgetDollars,
  formatBudgetValue,
  formatComparisonDiff,
  formatComparisonLevel,
  formatShare,
  NO_COMPARABLE_ACTUAL_TEXT,
  overlayStylePhrase,
  sankeyAriaLabel,
  type ActualComparisonModel,
  type BudgetGroupId,
  type BudgetNode,
  type BudgetNodeId,
  type BudgetUnit,
  type OverlayBand,
  type OverlayBandStyle,
  type OverlayResult,
  type SankeyLedgerTerm,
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

function formatOverlayDelta(delta: number, gdp: number, unit: BudgetUnit): string {
  const absValue = Math.abs(delta);
  if (absValue < 0.05) {
    return unit === "pct_gdp" ? "0.0%" : "$0.0B";
  }
  const sign = delta > 0 ? "+" : "-";
  if (unit === "pct_gdp") {
    const share = (absValue / (gdp > 0 ? gdp : 1)) * 100;
    return `${sign}${pct(share, 1)}`;
  }
  return money(delta, { trillions: true });
}

type PlacedOverlaySlice = {
  band: OverlayBand;
  offset: number;
  size: number;
};

/**
 * Stack one or more overlay bands inside a node's span without colliding or
 * overflowing. Positive-delta bands stack from the leading edge (offset 0),
 * negative-delta bands stack inward from the trailing edge.
 */
function placeStackedBands(
  bands: readonly OverlayBand[],
  availSpan: number,
  unitScale: number,
  minBandSize: number,
): PlacedOverlaySlice[] {
  if (bands.length === 0) return [];
  const span = Math.max(availSpan, minBandSize);
  const rawSizes = bands.map((band) => Math.max(band.absValue * unitScale, minBandSize));
  const rawTotal = rawSizes.reduce((sum, s) => sum + s, 0);
  const shrink = rawTotal > span ? span / rawTotal : 1;
  const sizes = rawSizes.map((s) => s * shrink);

  let topCursor = 0;
  let bottomCursor = span;
  const placed: PlacedOverlaySlice[] = [];
  for (let i = 0; i < bands.length; i += 1) {
    const band = bands[i];
    const size = sizes[i];
    if (band.delta < 0) {
      bottomCursor = Math.max(0, bottomCursor - size);
      placed.push({ band, offset: bottomCursor, size });
    } else {
      placed.push({ band, offset: topCursor, size });
      topCursor += size;
    }
  }
  return placed;
}

function overlayBandAttrs(
  style: OverlayBandStyle,
  overlayHatchId: string,
  surface: "ribbon" | "node" | "mobile",
): {
  fill: string;
  fillOpacity: number;
  stroke: string;
  strokeOpacity: number;
  strokeWidth: number;
  strokeDasharray?: string;
} {
  if (style === "solid") {
    return {
      fill: "var(--ink)",
      fillOpacity: surface === "ribbon" ? 0.14 : 0.22,
      stroke: "var(--ink)",
      strokeOpacity: 1,
      strokeWidth: surface === "ribbon" ? 1.5 : surface === "node" ? 2 : 1.5,
    };
  }
  if (style === "dashed") {
    return {
      fill: "var(--ink)",
      fillOpacity: surface === "ribbon" ? 0.14 : 0.18,
      stroke: "var(--ink)",
      strokeOpacity: 1,
      strokeWidth: surface === "ribbon" ? 1.25 : 1.5,
      strokeDasharray: surface === "ribbon" ? "5 3" : "3 2",
    };
  }
  return {
    fill: `url(#${overlayHatchId})`,
    fillOpacity: 1,
    stroke: "var(--ink)",
    strokeOpacity: 0.6,
    strokeWidth: surface === "ribbon" ? 0.9 : 1,
  };
}

function overlayBandTitle(band: OverlayBand, gdp: number, unit: BudgetUnit): string {
  return `${band.label}: ${formatOverlayDelta(band.delta, gdp, unit)} (${overlayStylePhrase(band.style)})`;
}

function nodeFill(node: BudgetNode, hatchId: string): string {
  return node.hatched ? `url(#${hatchId})` : node.color;
}

function layoutDesktop(model: YearSankeyModel) {
  const isRevenue = (node: BudgetNode) => node.id.startsWith("rev_");
  const leftGapAfter = (index: number) => {
    const next = model.left[index + 1];
    if (!next) return 0;
    return isRevenue(next) !== isRevenue(model.left[index]) ? GROUP_GAP : NODE_GAP;
  };
  let leftGaps = 0;
  for (let i = 0; i < model.left.length - 1; i += 1) leftGaps += leftGapAfter(i);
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
    leftCursor = y1 + leftGapAfter(index);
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
  bandsByNode,
  hatchId,
  overlayHatchId,
  gdp,
  unit,
  label,
}: {
  nodes: BudgetNode[];
  total: number;
  bandsByNode: Map<BudgetNodeId, OverlayBand[]>;
  hatchId: string;
  overlayHatchId: string;
  gdp: number;
  unit: BudgetUnit;
  label: string;
}) {
  const width = 360;
  const height = 28;
  const denom = total > 0 ? total : 1;
  const scale = width / denom;
  let cursor = 0;

  return (
    <svg className="sankey-mobile-bar" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
      <defs>
        <pattern id={hatchId} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" fill="var(--adds)" fillOpacity="0.18" />
          <line x1="0" y1="0" x2="0" y2="6" stroke="var(--adds)" strokeWidth="2" />
        </pattern>
        <pattern
          id={overlayHatchId}
          width="6"
          height="6"
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(-45)"
        >
          <rect width="6" height="6" fill="var(--ink)" fillOpacity="0.08" />
          <line x1="0" y1="0" x2="0" y2="6" stroke="var(--ink)" strokeOpacity="0.6" strokeWidth="1.6" />
        </pattern>
      </defs>
      {nodes.map((node) => {
        const w = (node.value / denom) * width;
        const x = cursor;
        cursor += w;
        const bands = bandsByNode.get(node.id) ?? [];
        const slices = placeStackedBands(bands, w, scale, 4);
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
            {slices.map((slice, sliceIndex) => {
              const attrs = overlayBandAttrs(slice.band.style, overlayHatchId, "mobile");
              return (
                <rect
                  key={`${node.id}-mband-${slice.band.presetId ?? "sum"}-${sliceIndex}`}
                  x={x + slice.offset}
                  y={1}
                  width={slice.size}
                  height={height - 2}
                  fill={attrs.fill}
                  fillOpacity={attrs.fillOpacity}
                  stroke={attrs.stroke}
                  strokeOpacity={attrs.strokeOpacity}
                  strokeWidth={attrs.strokeWidth}
                  strokeDasharray={attrs.strokeDasharray}
                >
                  <title>{overlayBandTitle(slice.band, gdp, unit)}</title>
                </rect>
              );
            })}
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

function ledgerTermText(term: SankeyLedgerTerm): string {
  return `${formatBudgetDollars(term.billions, { trillions: true })} (${pct(term.pctGdp, 1)} of GDP)`;
}

function SankeyLedgerLine({ model }: { model: YearSankeyModel }) {
  const ledger = buildSankeyLedger(model);
  return (
    <p className="note budget-ledger">
      {ledger.terms.map((term, index) => (
        <span key={term.label}>
          {index > 0 ? " + " : null}
          <strong>{term.label}</strong> {ledgerTermText(term)}
        </span>
      ))}
      {" = "}
      <strong>{ledger.total.label.toLowerCase()}</strong> {ledgerTermText(ledger.total)}.
      {ledger.netOutlays ? (
        <>
          {" "}
          CBO&apos;s headline outlays, net of offsetting receipts: {ledgerTermText(ledger.netOutlays)}.
        </>
      ) : null}
    </p>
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

  const bandsByNode = new Map<BudgetNodeId, OverlayBand[]>();
  const netDeltaByNode = new Map<BudgetNodeId, number>();
  if (overlay.status === "active") {
    for (const band of overlay.nodeBands) {
      const existing = bandsByNode.get(band.nodeId) ?? [];
      existing.push(band);
      bandsByNode.set(band.nodeId, existing);
      netDeltaByNode.set(band.nodeId, (netDeltaByNode.get(band.nodeId) ?? 0) + band.delta);
    }
  }

  const isActualBasis = model.basis === "actual";
  const basisKey = model.basis ?? "baseline";
  const desktopHatchId = `budget-hatch-desktop-${model.year}-${basisKey}`;
  const desktopOverlayHatchId = `budget-overlay-hatch-desktop-${model.year}-${basisKey}`;
  const mobileInHatchId = `budget-hatch-in-${model.year}-${basisKey}`;
  const mobileInOverlayHatchId = `budget-overlay-hatch-in-${model.year}-${basisKey}`;
  const mobileOutHatchId = `budget-hatch-out-${model.year}-${basisKey}`;
  const mobileOutOverlayHatchId = `budget-overlay-hatch-out-${model.year}-${basisKey}`;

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
      <SankeyLedgerLine model={model} />
      <div className="sankey-desktop">
        <svg className="sankey-svg" viewBox={`0 0 ${SVG_W} ${SVG_H}`} role="img" aria-label={ariaLabel}>
          <defs>
            <pattern id={desktopHatchId} width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="8" height="8" fill="var(--adds)" fillOpacity="0.16" />
              <line x1="0" y1="0" x2="0" y2="8" stroke="var(--adds)" strokeWidth="2.4" />
            </pattern>
            <pattern
              id={desktopOverlayHatchId}
              width="7"
              height="7"
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(-45)"
            >
              <rect width="7" height="7" fill="var(--ink)" fillOpacity="0.08" />
              <line x1="0" y1="0" x2="0" y2="7" stroke="var(--ink)" strokeOpacity="0.55" strokeWidth="1.6" />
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
            const bands = bandsByNode.get(item.node.id) ?? [];
            const slices = placeStackedBands(bands, item.rawH, scale, 3);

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
                {slices.map((slice, sliceIndex) => {
                  const attrs = overlayBandAttrs(slice.band.style, desktopOverlayHatchId, "ribbon");
                  const bandY0 = item.y0 + slice.offset;
                  const bandCY0 = item.centerY0 + slice.offset;
                  return (
                    <path
                      key={`left-band-${item.node.id}-${slice.band.presetId ?? "sum"}-${sliceIndex}`}
                      d={ribbonPath(
                        LEFT_BAR_X + BAR_W,
                        bandY0,
                        bandY0 + slice.size,
                        CENTER_BAR_X,
                        bandCY0,
                        bandCY0 + slice.size,
                      )}
                      fill={attrs.fill}
                      fillOpacity={attrs.fillOpacity}
                      stroke={attrs.stroke}
                      strokeOpacity={attrs.strokeOpacity}
                      strokeWidth={attrs.strokeWidth}
                      strokeDasharray={attrs.strokeDasharray}
                    >
                      <title>{overlayBandTitle(slice.band, model.gdp, unit)}</title>
                    </path>
                  );
                })}
              </g>
            );
          })}

          {/* Right ribbons: center -> mandatory, discretionary, net interest, surplus */}
          {rightPlaced.map((item) => {
            const bands = bandsByNode.get(item.node.id) ?? [];
            const slices = placeStackedBands(bands, item.rawH, scale, 3);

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
                {slices.map((slice, sliceIndex) => {
                  const attrs = overlayBandAttrs(slice.band.style, desktopOverlayHatchId, "ribbon");
                  const bandY0 = item.y0 + slice.offset;
                  const bandCY0 = item.centerY0 + slice.offset;
                  return (
                    <path
                      key={`right-band-${item.node.id}-${slice.band.presetId ?? "sum"}-${sliceIndex}`}
                      d={ribbonPath(
                        CENTER_BAR_X + CENTER_BAR_W,
                        bandCY0,
                        bandCY0 + slice.size,
                        RIGHT_BAR_X,
                        bandY0,
                        bandY0 + slice.size,
                      )}
                      fill={attrs.fill}
                      fillOpacity={attrs.fillOpacity}
                      stroke={attrs.stroke}
                      strokeOpacity={attrs.strokeOpacity}
                      strokeWidth={attrs.strokeWidth}
                      strokeDasharray={attrs.strokeDasharray}
                    >
                      <title>{overlayBandTitle(slice.band, model.gdp, unit)}</title>
                    </path>
                  );
                })}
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
            const bands = bandsByNode.get(item.node.id) ?? [];
            const slices = placeStackedBands(bands, barH, scale, 5);
            const netDelta = netDeltaByNode.get(item.node.id);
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
                {slices.map((slice, sliceIndex) => {
                  const attrs = overlayBandAttrs(slice.band.style, desktopOverlayHatchId, "node");
                  return (
                    <rect
                      key={`left-node-band-${item.node.id}-${slice.band.presetId ?? "sum"}-${sliceIndex}`}
                      x={LEFT_BAR_X - 3}
                      y={item.y0 + slice.offset}
                      width={BAR_W + 6}
                      height={slice.size}
                      fill={attrs.fill}
                      fillOpacity={attrs.fillOpacity}
                      stroke={attrs.stroke}
                      strokeOpacity={attrs.strokeOpacity}
                      strokeWidth={attrs.strokeWidth}
                      strokeDasharray={attrs.strokeDasharray}
                    >
                      <title>{overlayBandTitle(slice.band, model.gdp, unit)}</title>
                    </rect>
                  );
                })}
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
                  {netDelta !== undefined ? `  [${formatOverlayDelta(netDelta, model.gdp, unit)}]` : ""}
                </text>
              </g>
            );
          })}

          {/* Right nodes and inline labels */}
          {rightPlaced.map((item) => {
            const barH = Math.max(item.rawH, 1.5);
            const bands = bandsByNode.get(item.node.id) ?? [];
            const slices = placeStackedBands(bands, barH, scale, 5);
            const netDelta = netDeltaByNode.get(item.node.id);
            const needsLeader = Math.abs(item.labelY - item.midY) > 3;
            const valueText = `${formatBudgetValue(item.node.value, model.gdp, unit, { trillions: true })} (${formatShare(item.node.share)})`;

            return (
              <g key={`right-node-${item.node.id}`}>
                <rect x={RIGHT_BAR_X} y={item.y0} width={BAR_W} height={barH} fill={item.node.color} />
                {slices.map((slice, sliceIndex) => {
                  const attrs = overlayBandAttrs(slice.band.style, desktopOverlayHatchId, "node");
                  return (
                    <rect
                      key={`right-node-band-${item.node.id}-${slice.band.presetId ?? "sum"}-${sliceIndex}`}
                      x={RIGHT_BAR_X - 3}
                      y={item.y0 + slice.offset}
                      width={BAR_W + 6}
                      height={slice.size}
                      fill={attrs.fill}
                      fillOpacity={attrs.fillOpacity}
                      stroke={attrs.stroke}
                      strokeOpacity={attrs.strokeOpacity}
                      strokeWidth={attrs.strokeWidth}
                      strokeDasharray={attrs.strokeDasharray}
                    >
                      <title>{overlayBandTitle(slice.band, model.gdp, unit)}</title>
                    </rect>
                  );
                })}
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
                  {netDelta !== undefined ? `  [${formatOverlayDelta(netDelta, model.gdp, unit)}]` : ""}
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
            bandsByNode={bandsByNode}
            hatchId={mobileInHatchId}
            overlayHatchId={mobileInOverlayHatchId}
            gdp={model.gdp}
            unit={unit}
            label={`Money in for FY${model.year}, totaling ${formatBudgetValue(model.leftTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`}
          />
          <ul className="sankey-mobile-list">
            {model.left.map((node) => {
              const netDelta = netDeltaByNode.get(node.id);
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
                    {netDelta !== undefined ? (
                      <em className="sankey-delta">{formatOverlayDelta(netDelta, model.gdp, unit)}</em>
                    ) : null}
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
            bandsByNode={bandsByNode}
            hatchId={mobileOutHatchId}
            overlayHatchId={mobileOutOverlayHatchId}
            gdp={model.gdp}
            unit={unit}
            label={`Money out for FY${model.year}, totaling ${formatBudgetValue(model.rightTotal, model.gdp, unit, { trillions: true, includeGdpSuffix: true })}`}
          />
          {model.groups.length > 0 ? (
            model.groups.map((group) => {
              const members = model.right.filter((node) => node.group === group.id);
              const soleMember = members.length === 1 && members[0].label === group.label ? members[0] : null;
              const soleDelta = soleMember ? netDeltaByNode.get(soleMember.id) : undefined;
              return (
                <div key={group.id} className="sankey-mobile-group">
                  <div className="sankey-mobile-grouphead">
                    <span>{group.label}</span>
                    <span className="fig">
                      {formatBudgetValue(group.total, model.gdp, unit, { trillions: true })} ({formatShare(group.share)})
                      {soleDelta !== undefined ? (
                        <em className="sankey-delta">{formatOverlayDelta(soleDelta, model.gdp, unit)}</em>
                      ) : null}
                    </span>
                  </div>
                  {soleMember ? (
                    soleMember.note ? <p className="sankey-mobile-gloss">{soleMember.note}</p> : null
                  ) : (
                  <ul className="sankey-mobile-list">
                    {members.map((node) => {
                      const netDelta = netDeltaByNode.get(node.id);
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
                            {netDelta !== undefined ? (
                              <em className="sankey-delta">{formatOverlayDelta(netDelta, model.gdp, unit)}</em>
                            ) : null}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                  )}
                </div>
              );
            })
          ) : (
            <ul className="sankey-mobile-list">
              {model.right.map((node) => {
                const netDelta = netDeltaByNode.get(node.id);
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
                      {netDelta !== undefined ? (
                        <em className="sankey-delta">{formatOverlayDelta(netDelta, model.gdp, unit)}</em>
                      ) : null}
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
