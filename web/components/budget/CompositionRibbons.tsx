"use client";

import {
  computeYearTicks,
  formatRibbonTableValue,
  formatRibbonValue,
  type CompositionRibbonsModel,
  type RibbonBandId,
  type RibbonBandPoint,
  type RibbonPanelModel,
  type RibbonTotalPoint,
} from "@/lib/ribbons";
import { formatWaterfallAxisTick } from "@/lib/waterfall";

const DESKTOP_W = 1160;
const DESKTOP_H = 304;
const D_LEFT = 58;
const D_RIGHT = 906;
const D_PLOT_W = D_RIGHT - D_LEFT;
const D_TOP = 24;
const D_BOTTOM = 268;
const D_PLOT_H = D_BOTTOM - D_TOP;
const D_LEADER_END_X = 926;
const D_SWATCH_X = 930;
const D_LABEL_X = 944;
const MIN_LABEL_GAP = 22;

const MOBILE_W = 360;
const MOBILE_H = 196;
const M_LEFT = 40;
const M_RIGHT = 352;
const M_PLOT_W = M_RIGHT - M_LEFT;
const M_TOP = 20;
const M_BOTTOM = 166;
const M_PLOT_H = M_BOTTOM - M_TOP;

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

function areaPath(
  points: RibbonBandPoint[],
  xOf: (year: number) => number,
  yOf: (val: number) => number,
): string {
  if (points.length === 0) return "";
  const parts: string[] = [];
  for (let i = 0; i < points.length; i += 1) {
    const p = points[i];
    parts.push(`${i === 0 ? "M" : "L"} ${xOf(p.year).toFixed(1)} ${yOf(p.y1).toFixed(1)}`);
  }
  for (let i = points.length - 1; i >= 0; i -= 1) {
    const p = points[i];
    parts.push(`L ${xOf(p.year).toFixed(1)} ${yOf(p.y0).toFixed(1)}`);
  }
  parts.push("Z");
  return parts.join(" ");
}

function linePath(
  totals: RibbonTotalPoint[],
  xOf: (year: number) => number,
  yOf: (val: number) => number,
): string {
  if (totals.length === 0) return "";
  return totals
    .map((pt, i) => `${i === 0 ? "M" : "L"} ${xOf(pt.year).toFixed(1)} ${yOf(pt.value).toFixed(1)}`)
    .join(" ");
}

type RightEdgeEntry = {
  id: string;
  label: string;
  value: number;
  idealY: number;
  color: string;
  isTotal: boolean;
};

function RibbonPanelDesktop<TId extends RibbonBandId>({
  panel,
  firstYear,
  lastYear,
  firstProjectedYear,
  xTicks,
}: {
  panel: RibbonPanelModel<TId>;
  firstYear: number;
  lastYear: number;
  firstProjectedYear: number;
  xTicks: number[];
}) {
  const yearSpan = Math.max(1, lastYear - firstYear);
  const xOf = (year: number) => D_LEFT + ((year - firstYear) / yearSpan) * D_PLOT_W;
  const yOf = (val: number) => D_BOTTOM - (val / panel.axis.max) * D_PLOT_H;

  const projX = xOf(firstProjectedYear);
  const projFitsRight = D_RIGHT - projX >= 92;
  const lastTotal = panel.totals[panel.totals.length - 1];

  // Order entries top-to-bottom in SVG y (Total first, then top band down to bottom band).
  const rawEntries: RightEdgeEntry[] = [
    {
      id: "__total__",
      label: panel.totalLabel,
      value: lastTotal ? lastTotal.value : 0,
      idealY: yOf(lastTotal ? lastTotal.value : 0),
      color: "var(--ink)",
      isTotal: true,
    },
    ...[...panel.bands].reverse().map((band) => ({
      id: band.id,
      label: band.label,
      value: band.lastValue,
      idealY: yOf(band.lastMidY),
      color: band.color,
      isTotal: false,
    })),
  ];

  const resolvedYs = resolvePositions(
    rawEntries.map((entry) => entry.idealY),
    MIN_LABEL_GAP,
    D_TOP + 8,
    D_BOTTOM - 8,
  );

  return (
    <svg
      className="ribbons-svg"
      viewBox={`0 0 ${DESKTOP_W} ${DESKTOP_H}`}
      role="img"
      aria-label={panel.ariaLabel}
    >
      {/* Faint background tint for the projected period */}
      <rect
        x={projX}
        y={D_TOP}
        width={Math.max(0, D_RIGHT - projX)}
        height={D_PLOT_H}
        fill="var(--accent)"
        fillOpacity="0.045"
      />

      {/* Horizontal gridlines and y-axis ticks */}
      {panel.axis.ticks.map((tick) => {
        const y = yOf(tick);
        const isZero = tick === 0;
        return (
          <g key={`d-ytick-${panel.id}-${tick}`}>
            <line
              x1={D_LEFT}
              y1={y}
              x2={D_RIGHT}
              y2={y}
              stroke={isZero ? "var(--ink)" : "var(--grid)"}
              strokeWidth={isZero ? 1.25 : 1}
            />
            <text x={D_LEFT - 10} y={y + 4} textAnchor="end" className="ribbons-axis">
              {formatWaterfallAxisTick(tick, panel.unit)}
            </text>
          </g>
        );
      })}

      {/* Stacked area bands */}
      {panel.bands.map((band) => (
        <path
          key={`d-band-${panel.id}-${band.id}`}
          d={areaPath(band.points, xOf, yOf)}
          fill={band.color}
          fillOpacity="0.78"
          stroke="var(--paper)"
          strokeWidth="0.75"
          strokeLinejoin="round"
        >
          <title>
            {`${band.label}: ${formatRibbonValue(band.points[0]?.value ?? 0, panel.unit)} in FY${firstYear}, ${formatRibbonValue(band.lastValue, panel.unit)} in FY${lastYear}`}
          </title>
        </path>
      ))}

      {/* Total line along the top of the stack */}
      <path
        d={linePath(panel.totals, xOf, yOf)}
        fill="none"
        stroke="var(--ink)"
        strokeWidth="2"
        strokeLinejoin="round"
      >
        <title>
          {`${panel.totalLabel}: ${formatRibbonValue(panel.totals[0]?.value ?? 0, panel.unit)} in FY${firstYear}, ${formatRibbonValue(lastTotal?.value ?? 0, panel.unit)} in FY${lastYear}`}
        </title>
      </path>

      {/* Dashed vertical boundary at first_projected_year */}
      <line
        x1={projX}
        y1={D_TOP - 4}
        x2={projX}
        y2={D_BOTTOM}
        stroke="var(--ink)"
        strokeOpacity="0.65"
        strokeWidth="1.25"
        strokeDasharray="4 3"
      />
      <text
        x={projFitsRight ? projX + 5 : projX - 5}
        y={14}
        textAnchor={projFitsRight ? "start" : "end"}
        className="ribbons-projlabel"
      >
        CBO projection
      </text>

      {/* X-axis ticks */}
      {xTicks.map((yr) => {
        const x = xOf(yr);
        const anchor = yr === firstYear ? "start" : yr === lastYear ? "end" : "middle";
        const text = yr === firstYear || yr === lastYear ? `FY${yr}` : String(yr);
        return (
          <g key={`d-xtick-${panel.id}-${yr}`}>
            <line x1={x} y1={D_BOTTOM} x2={x} y2={D_BOTTOM + 4} stroke="var(--ink)" strokeWidth="1" />
            <text x={x} y={D_BOTTOM + 18} textAnchor={anchor} className="ribbons-axis">
              {text}
            </text>
          </g>
        );
      })}

      {/* Right-edge direct inline labels */}
      <text x={D_LABEL_X} y={14} textAnchor="start" className="ribbons-endyear">
        FY{lastYear}
      </text>
      {rawEntries.map((entry, idx) => {
        const labelY = resolvedYs[idx];
        return (
          <g key={`d-lbl-${panel.id}-${entry.id}`}>
            <line
              x1={D_RIGHT + 3}
              y1={entry.idealY}
              x2={D_LEADER_END_X}
              y2={labelY}
              stroke={entry.isTotal ? "var(--ink)" : "var(--rule)"}
              strokeOpacity={entry.isTotal ? 0.55 : 1}
              strokeWidth="1"
            />
            {entry.isTotal ? (
              <line
                x1={D_SWATCH_X}
                y1={labelY}
                x2={D_SWATCH_X + 10}
                y2={labelY}
                stroke="var(--ink)"
                strokeWidth="2.2"
              />
            ) : (
              <rect
                x={D_SWATCH_X}
                y={labelY - 4}
                width={9}
                height={8}
                fill={entry.color}
                fillOpacity="0.82"
              />
            )}
            <text x={D_LABEL_X} y={labelY + 4} textAnchor="start">
              <tspan className={entry.isTotal ? "ribbons-label-total" : "ribbons-label-name"}>
                {entry.label}
              </tspan>
              <tspan className="ribbons-label-val">{`  ${formatRibbonValue(entry.value, panel.unit)}`}</tspan>
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function RibbonPanelMobile<TId extends RibbonBandId>({
  panel,
  firstYear,
  lastYear,
  firstProjectedYear,
  xTicks,
}: {
  panel: RibbonPanelModel<TId>;
  firstYear: number;
  lastYear: number;
  firstProjectedYear: number;
  xTicks: number[];
}) {
  const yearSpan = Math.max(1, lastYear - firstYear);
  const xOf = (year: number) => M_LEFT + ((year - firstYear) / yearSpan) * M_PLOT_W;
  const yOf = (val: number) => M_BOTTOM - (val / panel.axis.max) * M_PLOT_H;
  const projX = xOf(firstProjectedYear);
  const lastTotal = panel.totals[panel.totals.length - 1];

  return (
    <div className="ribbons-mobile-block">
      <svg
        className="ribbons-svg"
        viewBox={`0 0 ${MOBILE_W} ${MOBILE_H}`}
        role="img"
        aria-label={panel.ariaLabel}
      >
        <rect
          x={projX}
          y={M_TOP}
          width={Math.max(0, M_RIGHT - projX)}
          height={M_PLOT_H}
          fill="var(--accent)"
          fillOpacity="0.045"
        />

        {panel.axis.ticks.map((tick) => {
          const y = yOf(tick);
          const isZero = tick === 0;
          return (
            <g key={`m-ytick-${panel.id}-${tick}`}>
              <line
                x1={M_LEFT}
                y1={y}
                x2={M_RIGHT}
                y2={y}
                stroke={isZero ? "var(--ink)" : "var(--grid)"}
                strokeWidth={isZero ? 1.25 : 1}
              />
              <text x={M_LEFT - 6} y={y + 3.5} textAnchor="end" className="ribbons-axis-mobile">
                {formatWaterfallAxisTick(tick, panel.unit)}
              </text>
            </g>
          );
        })}

        {panel.bands.map((band) => (
          <path
            key={`m-band-${panel.id}-${band.id}`}
            d={areaPath(band.points, xOf, yOf)}
            fill={band.color}
            fillOpacity="0.78"
            stroke="var(--paper)"
            strokeWidth="0.6"
            strokeLinejoin="round"
          >
            <title>
              {`${band.label}: ${formatRibbonValue(band.points[0]?.value ?? 0, panel.unit)} in FY${firstYear}, ${formatRibbonValue(band.lastValue, panel.unit)} in FY${lastYear}`}
            </title>
          </path>
        ))}

        <path
          d={linePath(panel.totals, xOf, yOf)}
          fill="none"
          stroke="var(--ink)"
          strokeWidth="1.75"
          strokeLinejoin="round"
        />

        <line
          x1={projX}
          y1={M_TOP - 3}
          x2={projX}
          y2={M_BOTTOM}
          stroke="var(--ink)"
          strokeOpacity="0.65"
          strokeWidth="1.15"
          strokeDasharray="3 2.5"
        />
        <text x={M_RIGHT} y={12} textAnchor="end" className="ribbons-projlabel">
          CBO projection
        </text>

        {xTicks.map((yr) => {
          const x = xOf(yr);
          const anchor = yr === firstYear ? "start" : yr === lastYear ? "end" : "middle";
          const text = yr === firstYear || yr === lastYear ? `FY${yr}` : String(yr);
          return (
            <g key={`m-xtick-${panel.id}-${yr}`}>
              <line x1={x} y1={M_BOTTOM} x2={x} y2={M_BOTTOM + 3} stroke="var(--ink)" strokeWidth="1" />
              <text x={x} y={M_BOTTOM + 16} textAnchor={anchor} className="ribbons-axis-mobile">
                {text}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Compact band readout ordered top-to-bottom to match the stack */}
      <ul className="ribbons-mobile-list" aria-label={`${panel.title} bands in FY${lastYear}`}>
        <li className="ribbons-mobile-total">
          <span className="ribbons-mobile-name">
            <span className="ribbons-swatch-line" aria-hidden="true" />
            <span>
              {panel.totalLabel} (FY{lastYear})
            </span>
          </span>
          <span className="ribbons-mobile-val">
            {formatRibbonValue(lastTotal?.value ?? 0, panel.unit)}
          </span>
        </li>
        {[...panel.bands].reverse().map((band) => (
          <li key={`m-item-${panel.id}-${band.id}`}>
            <span className="ribbons-mobile-name">
              <span
                className="sankey-swatch"
                style={{ background: band.color, opacity: 0.85 }}
                aria-hidden="true"
              />
              <span>{band.label}</span>
            </span>
            <span className="ribbons-mobile-val">
              {formatRibbonValue(band.lastValue, panel.unit)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function PanelTable<TId extends RibbonBandId>({
  panel,
  caption,
}: {
  panel: RibbonPanelModel<TId>;
  caption: string;
}) {
  return (
    <div className="tablewrap">
      <table className="sheet">
        <caption className="ribbons-table-caption">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Year</th>
            {panel.bands.map((band) => (
              <th scope="col" key={`th-${panel.id}-${band.id}`}>
                {band.label}
              </th>
            ))}
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {panel.rows.map((row) => (
            <tr key={`tr-${panel.id}-${row.year}`}>
              <td>FY{row.year}</td>
              {panel.bands.map((band) => (
                <td key={`td-${panel.id}-${row.year}-${band.id}`}>
                  {formatRibbonTableValue(row.values[band.id], panel.unit)}
                </td>
              ))}
              <td>{formatRibbonTableValue(row.total, panel.unit)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function RibbonPanelSection<TId extends RibbonBandId>({
  panel,
  flowTag,
  firstYear,
  lastYear,
  firstProjectedYear,
  desktopXTicks,
  mobileXTicks,
}: {
  panel: RibbonPanelModel<TId>;
  flowTag: string;
  firstYear: number;
  lastYear: number;
  firstProjectedYear: number;
  desktopXTicks: number[];
  mobileXTicks: number[];
}) {
  return (
    <div className="ribbons-panel">
      <div className="ribbons-panel-head">
        <h3>{panel.title}</h3>
        <span className="ribbons-flowtag">{flowTag}</span>
      </div>

      <div className="ribbons-desktop">
        <RibbonPanelDesktop
          panel={panel}
          firstYear={firstYear}
          lastYear={lastYear}
          firstProjectedYear={firstProjectedYear}
          xTicks={desktopXTicks}
        />
      </div>

      <div className="ribbons-mobile">
        <RibbonPanelMobile
          panel={panel}
          firstYear={firstYear}
          lastYear={lastYear}
          firstProjectedYear={firstProjectedYear}
          xTicks={mobileXTicks}
        />
      </div>
    </div>
  );
}

export function CompositionRibbons({ model }: { model: CompositionRibbonsModel }) {
  const desktopXTicks = computeYearTicks(model.firstYear, model.lastYear, 10, 4);
  const mobileXTicks = computeYearTicks(model.firstYear, model.lastYear, 20, 10);

  const flowTag =
    model.unit === "pct_gdp"
      ? "Per year, % of GDP (shared scale)"
      : "Per year, nominal dollars";
  const tableUnitLabel = model.unit === "pct_gdp" ? "% of GDP" : "$ billions";

  return (
    <div className="ribbons-wrap">
      <RibbonPanelSection
        panel={model.revenues}
        flowTag={flowTag}
        firstYear={model.firstYear}
        lastYear={model.lastYear}
        firstProjectedYear={model.firstProjectedYear}
        desktopXTicks={desktopXTicks}
        mobileXTicks={mobileXTicks}
      />
      <RibbonPanelSection
        panel={model.outlays}
        flowTag={flowTag}
        firstYear={model.firstYear}
        lastYear={model.lastYear}
        firstProjectedYear={model.firstProjectedYear}
        desktopXTicks={desktopXTicks}
        mobileXTicks={mobileXTicks}
      />

      {/* Data-computed teaching captions */}
      <div className="ribbons-captions">
        <p className="sentence">
          {model.captions.revenueBand} {model.captions.defenseShare} {model.captions.netInterest}
        </p>
        <p className="note">
          {model.captions.nettingNote}
          {model.captions.negativeOtherMandatoryNote
            ? ` ${model.captions.negativeOtherMandatoryNote}`
            : ""}
        </p>
      </div>

      {/* Show the numbers: one table per panel in the active unit */}
      <details className="numbers">
        <summary>Show the numbers</summary>
        <div className="ribbons-tables">
          <p className="scrollhint">Swipe horizontally to see all columns.</p>
          <PanelTable
            panel={model.revenues}
            caption={`Federal revenues by source, FY${model.firstYear}-FY${model.lastYear} (${tableUnitLabel}, per year)`}
          />
          <PanelTable
            panel={model.outlays}
            caption={`Federal outlays by category, FY${model.firstYear}-FY${model.lastYear} (${tableUnitLabel}, per year)`}
          />
          <p className="note">
            Actuals cover FY{model.firstYear}-FY{model.firstProjectedYear - 1}; CBO projections cover FY
            {model.firstProjectedYear}-FY{model.lastYear}.
          </p>
        </div>
      </details>
    </div>
  );
}
