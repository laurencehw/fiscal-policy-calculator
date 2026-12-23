"use client";

import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { dollars, money, pct } from "@/lib/format";
import type { Distribution } from "@/lib/types";
import { countsShown, methodText, noTableReason, readingText, totalCaption } from "@/lib/whoPays";

const GROUPINGS = [
  ["quintile", "Quintiles"],
  ["decile", "Deciles"],
  ["jct_dollar", "Income brackets"],
] as const;

/** Who pays, by income group, in one year of the score. Tax change is in tax terms: positive means people pay more. */
export function WhoPays({ dist }: { dist: Distribution }) {
  const [key, setKey] = useState<(typeof GROUPINGS)[number][0]>("quintile");
  if (!dist.available) {
    return <p className="note">{noTableReason(dist.reason)}</p>;
  }
  const g = dist.groupings[key] ?? dist.groupings.quintile;
  if (!g) return null;
  const rows = g.groups.map((r) => ({ name: r.name.replace(/ Quintile| Decile/, ""), value: r.avg_tax_change }));
  const counted = countsShown(g);
  const dense = rows.length > 5;
  return (
    <>
      <div className="seg" role="group" aria-label="Income grouping">
        {GROUPINGS.map(([k, label]) => (
          <button key={k} type="button" aria-pressed={k === key} onClick={() => setKey(k)}>
            {label}
          </button>
        ))}
      </div>
      <div className={counted ? "cycle three" : "cycle"}>
        <div className="stage">
          <span className="q">Total tax change, FY{g.year}</span>
          <span className="v">{money(g.total_tax_change_billions)}</span>
          <span className="q">{g.total_tax_change_billions > 0 ? "people pay more" : g.total_tax_change_billions < 0 ? "people pay less" : "no change"}</span>
        </div>
        {counted ? (
          <>
            <div className="stage">
              <span className="q">Tax returns paying more</span>
              <span className="v">{pct(g.pct_with_increase ?? 0)}</span>
            </div>
            <div className="stage">
              <span className="q">Tax returns paying less</span>
              <span className="v">{pct(g.pct_with_decrease ?? 0)}</span>
            </div>
          </>
        ) : null}
      </div>
      <p className="note incidencecap">{totalCaption(g)}</p>
      <div className="plot" role="img" aria-label={`Average tax change per return by income group, FY${g.year}`}>
        <ResponsiveContainer width="100%" height={dense ? 275 : 240}>
          <BarChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: dense ? 24 : 0, left: 8 }}>
            <CartesianGrid stroke="var(--grid)" vertical={false} />
            <XAxis
              dataKey="name"
              tick={{ fill: "var(--muted)", fontSize: dense ? 10 : 11 }}
              tickLine={false}
              axisLine={{ stroke: "var(--rule)" }}
              interval={0}
              angle={dense ? -35 : 0}
              textAnchor={dense ? "end" : "middle"}
              height={dense ? 64 : 30}
            />
            <YAxis tick={{ fill: "var(--muted)", fontSize: 12 }} tickLine={false} axisLine={false} width={64} tickFormatter={(v: number) => dollars(v)} />
            <ReferenceLine y={0} stroke="var(--ink)" />
            <Tooltip
              cursor={{ fill: "var(--grid)" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="tip">
                    {(payload[0].payload as { name: string }).name}: {dollars((payload[0].payload as { value: number }).value)} per return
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
      <p className="scrollhint" aria-hidden="true">Scroll table sideways to see all columns →</p>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Distribution table by income group">
        <table className="sheet">
          <thead>
            <tr>
              <th>Income group</th>
              <th>Tax returns</th>
              <th>Average change</th>
              <th>As % of after-tax income</th>
              <th>Share of total</th>
              {counted ? (
                <>
                  <th>Paying more</th>
                  <th>Paying less</th>
                </>
              ) : null}
              <th>Tax rate before</th>
              <th>Tax rate after</th>
            </tr>
          </thead>
          <tbody>
            {g.groups.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td>{r.returns_millions.toFixed(1)}M</td>
                <td>{dollars(r.avg_tax_change)}</td>
                <td>{pct(r.pct_of_income, 2)}</td>
                <td>{pct(r.share_of_total * 100)}</td>
                {counted ? (
                  <>
                    <td>{pct(r.pct_with_increase ?? 0)}</td>
                    <td>{pct(r.pct_with_decrease ?? 0)}</td>
                  </>
                ) : null}
                <td>{pct(r.baseline_etr * 100)}</td>
                <td>{pct(r.new_etr * 100)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="note">{methodText(g, dist.notes)}</p>
      <p className="note">{readingText(g, key)}</p>
    </>
  );
}
