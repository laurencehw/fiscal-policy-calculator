"use client";

import { Fragment, useState } from "react";
import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS_TEXT, labelRoom, nameAxis, zeroAxis } from "@/lib/chartaxis";
import { dollars, money, pct } from "@/lib/format";
import type { Distribution, DistSource } from "@/lib/types";
import { countsShown, methodText, noTableReason, readingText, shareOrNone, tableYear, totalCaption, unitWords } from "@/lib/whoPays";

const GROUPINGS = [
  ["quintile", "Quintiles"],
  ["decile", "Deciles"],
  ["jct_dollar", "Income brackets"],
] as const;

/** The published documents behind a table, or behind the note in its place. */
function Sources({ sources = [] }: { sources?: DistSource[] }) {
  if (!sources.length) return null;
  return (
    <p className="note">
      {sources.length > 1 ? "Sources: " : "Source: "}
      {sources.map((source, i) => (
        <Fragment key={source.url}>
          {i > 0 ? "; " : ""}
          {source.publisher}, <a href={source.url}>{source.title}</a>, {source.table}, {source.date}
        </Fragment>
      ))}
      .
    </p>
  );
}

/** Who pays, by income group, in one year of the score. Tax change is in tax terms: positive means people pay more. */
export function WhoPays({ dist }: { dist: Distribution }) {
  // A published table comes only in the groups its source prints.
  const offered = GROUPINGS.filter(([k]) => dist.groupings[k]);
  const [chosen, setChosen] = useState<(typeof GROUPINGS)[number][0]>("quintile");
  const [chartWidth, setChartWidth] = useState<number | null>(null);
  const key = dist.groupings[chosen] ? chosen : offered[0]?.[0];
  const g = key && dist.groupings[key];
  if (!dist.available || !g) {
    return (
      <>
        <p className="note">{noTableReason(dist)}</p>
        <Sources sources={dist.sources} />
      </>
    );
  }
  const rows = g.groups.map((r) => ({ name: r.name.replace(/ Quintile| Decile/, ""), value: r.avg_tax_change }));
  const { ticks } = zeroAxis(rows.map((r) => r.value));
  const axisWidth = labelRoom(ticks.map(dollars));
  const counted = countsShown(g);
  const { one, many } = unitWords(g);
  // A source may leave these out for every group. Never show a column of blanks.
  const incomeShare = g.groups.some((r) => r.pct_of_income !== null);
  const taxRates = g.groups.some((r) => r.baseline_etr !== null && r.new_etr !== null);
  // What one group's bar and name have of the chart, without its axis and margins.
  const barSpace = chartWidth === null ? 90 : (chartWidth - axisWidth - 16) / rows.length;
  const names = nameAxis(rows.map((r) => r.name), barSpace);
  return (
    <>
      {offered.length > 1 ? (
        <div className="seg" role="group" aria-label="Income grouping">
          {offered.map(([k, label]) => (
            <button key={k} type="button" aria-pressed={k === key} onClick={() => setChosen(k)}>
              {label}
            </button>
          ))}
        </div>
      ) : null}
      <div className={counted ? "cycle three" : "cycle"}>
        <div className="stage">
          <span className="q">Total tax change, {tableYear(g)}</span>
          <span className="v">{money(g.total_tax_change_billions)}</span>
          <span className="q">{g.total_tax_change_billions > 0 ? "people pay more" : g.total_tax_change_billions < 0 ? "people pay less" : "no change"}</span>
        </div>
        {counted ? (
          <>
            <div className="stage">
              <span className="q">{many} paying more</span>
              <span className="v">{pct(g.pct_with_increase ?? 0)}</span>
            </div>
            <div className="stage">
              <span className="q">{many} paying less</span>
              <span className="v">{pct(g.pct_with_decrease ?? 0)}</span>
            </div>
          </>
        ) : null}
      </div>
      <p className="note incidencecap">{totalCaption(g)}</p>
      <div className="plot" role="img" aria-label={`Average tax change per ${one} by income group, ${tableYear(g)}`}>
        <ResponsiveContainer width="100%" height={210 + names.height} onResize={(width) => setChartWidth(width)}>
          <BarChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
            <CartesianGrid stroke="var(--grid)" vertical={false} />
            <XAxis
              dataKey="name"
              // A width sets a name on two lines where it has a space. The style is what the library measures it with.
              tick={{ ...AXIS_TEXT, width: names.turned ? undefined : barSpace, style: { fontFamily: AXIS_TEXT.fontFamily, fontSize: "13px" } }}
              tickLine={false}
              axisLine={{ stroke: "var(--rule)" }}
              interval={0}
              angle={names.turned ? -45 : 0}
              textAnchor={names.turned ? "end" : "middle"}
              height={names.height}
            />
            <YAxis
              tick={AXIS_TEXT}
              tickLine={false}
              axisLine={false}
              width={axisWidth}
              // Recharts leaves zero off the axis when every group's change is negative, and then a
              // group that gets two thirds as much as another looks as if it gets almost nothing.
              domain={[ticks[0], ticks[ticks.length - 1]]}
              ticks={ticks}
              tickFormatter={(v: number) => dollars(v)}
            />
            <ReferenceLine y={0} stroke="var(--ink)" />
            <Tooltip
              cursor={{ fill: "var(--grid)" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="tip">
                    {(payload[0].payload as { name: string }).name}: {dollars((payload[0].payload as { value: number }).value)} per {one}
                  </div>
                ) : null
              }
            />
            <Bar
              dataKey="value"
              isAnimationActive={false}
              shape={(props: { x?: number; y?: number; width?: number; height?: number; payload?: { value: number } }) => {
                const { x = 0, y = 0, width = 0, height = 0, payload } = props;
                // Paying more shrinks the deficit, so it takes the "reduces" colour.
                const fill = (payload?.value ?? 0) > 0 ? "var(--reduces)" : "var(--adds)";
                return <rect x={x} y={height < 0 ? y + height : y} width={width} height={Math.abs(height)} fill={fill} />;
              }}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Distribution table by income group">
        <table className="sheet">
          <thead>
            <tr>
              <th>Income group</th>
              <th>{many}</th>
              <th>Average change</th>
              {incomeShare ? <th>As % of after-tax income</th> : null}
              <th>Share of total</th>
              {counted ? (
                <>
                  <th>Paying more</th>
                  <th>Paying less</th>
                </>
              ) : null}
              {taxRates ? (
                <>
                  <th>Tax rate before</th>
                  <th>Tax rate after</th>
                </>
              ) : null}
            </tr>
          </thead>
          <tbody>
            {g.groups.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td>{r.returns_millions.toFixed(1)}M</td>
                <td>{dollars(r.avg_tax_change)}</td>
                {incomeShare ? <td>{shareOrNone(r.pct_of_income, 2)}</td> : null}
                <td>{pct(r.share_of_total * 100)}</td>
                {counted ? (
                  <>
                    <td>{pct(r.pct_with_increase ?? 0)}</td>
                    <td>{pct(r.pct_with_decrease ?? 0)}</td>
                  </>
                ) : null}
                {taxRates ? (
                  <>
                    <td>{shareOrNone(r.baseline_etr === null ? null : r.baseline_etr * 100)}</td>
                    <td>{shareOrNone(r.new_etr === null ? null : r.new_etr * 100)}</td>
                  </>
                ) : null}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="note">{methodText(g, dist.notes)}</p>
      <p className="note">{readingText(g, key)}</p>
      <Sources sources={dist.sources} />
    </>
  );
}
