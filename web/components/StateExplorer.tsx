"use client";

import Link from "next/link";
import { useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS_TEXT } from "@/lib/chartaxis";
import { money, pct } from "@/lib/format";
import type { StatesData } from "@/lib/types";

const usd = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;
const incomeTick = (v: number) => (v >= 1_000_000 ? `$${v / 1_000_000}M` : `$${v / 1000}K`);
const SERIES = [
  ["federal_rate", "Federal", "var(--accent)"],
  ["state_rate", "State", "var(--muted)"],
  ["combined_rate", "Combined", "var(--ink)"],
] as const;

export function StateExplorer({ data }: { data: StatesData }) {
  const [code, setCode] = useState(data.states[0]?.code ?? "CA");
  const s = data.states.find((x) => x.code === code) ?? data.states[0];
  const rows = s.rate_curve.map((r) => ({ agi: r.agi, federal_rate: r.federal_rate * 100, state_rate: r.state_rate * 100, combined_rate: r.combined_rate * 100 }));
  return (
    <>
      <section className="chart">
        <div className="head">
          <h2>{s.name}</h2>
          <label className="statepick">
            State
            <select value={code} onChange={(e) => setCode(e.target.value)}>
              {data.states.map((x) => (
                <option key={x.code} value={x.code}>
                  {x.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="cycle three statefigs">
          <div className="stage">
            <span className="q">State income tax</span>
            <span className="v">{!s.has_income_tax ? "None" : s.flat_rate !== null ? `${pct(s.flat_rate * 100, 2)} flat` : `Up to ${pct(s.top_rate * 100)}`}</span>
          </div>
          <div className="stage">
            <span className="q">Median household income, 2025</span>
            <span className="v">{usd(s.median_household_income)}</span>
          </div>
          <div className="stage">
            <span className="q">State and local taxes of an average itemizer, 2022</span>
            <span className="v">{usd(s.salt_paid_per_deduction_2022)}</span>
          </div>
        </div>
        <h3>Effective tax rate by income</h3>
        <div className="ratecurve">
          <div>
            <div className="legend">
              {SERIES.map(([key, label, color]) => (
                <span key={label} className={key === "combined_rate" ? "dashed" : undefined} style={{ ["--c" as string]: color }}>
                  {label}
                </span>
              ))}
            </div>
            <div className="plot" role="img" aria-label={`Federal, state and combined effective income tax rates by income in ${s.name}`}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="var(--grid)" vertical={false} />
                  <XAxis dataKey="agi" scale="log" domain={["dataMin", "dataMax"]} type="number" tickFormatter={incomeTick} tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} />
                  <YAxis tick={AXIS_TEXT} tickLine={false} axisLine={false} width={44} tickFormatter={(v: number) => `${v}%`} />
                  <Tooltip
                    content={({ active, payload }) =>
                      active && payload?.length ? (
                        <div className="tip">
                          {usd((payload[0].payload as { agi: number }).agi)}:{" "}
                          {payload.map((p) => `${p.name} ${Number(p.value).toFixed(1)}%`).join(", ")}
                        </div>
                      ) : null
                    }
                  />
                  {SERIES.map(([key, label, color]) => (
                    <Line key={key} dataKey={key} name={label} stroke={color} strokeWidth={2} strokeDasharray={key === "combined_rate" ? "5 3" : undefined} dot={false} isAnimationActive={false} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="tablewrap">
            <table className="sheet">
              <thead>
                <tr>
                  <th>Income (AGI)</th>
                  <th>Federal</th>
                  <th>State</th>
                  <th>Combined</th>
                </tr>
              </thead>
              <tbody>
                {s.rate_curve.map((r) => (
                  <tr key={r.agi}>
                    <td>{usd(r.agi)}</td>
                    <td>{pct(r.federal_rate * 100)}</td>
                    <td>{pct(r.state_rate * 100)}</td>
                    <td>{pct(r.combined_rate * 100)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <p className="note">
          The effective rate is income tax paid divided by adjusted gross income (AGI), for a single person without
          children whose income is all wages. {sentence(s.notes)}
        </p>
      </section>

      <section className="chart">
        <div className="head">
          <h2>Lifting the SALT cap, state by state</h2>
          <span className="tag">per year</span>
        </div>
        <p className="note">
          The cap is ${data.salt_cap_baseline.toLocaleString("en-US")} in {data.year}, cut back toward $
          {data.salt_cap_reverted.toLocaleString("en-US")} for incomes above $
          {(data.salt_cap_phasedown_threshold ?? 0).toLocaleString("en-US")}. It returns to $
          {data.salt_cap_reverted.toLocaleString("en-US")} for everyone in {data.salt_cap_reversion_year}. The last column
          prices removing it then, at the same incomes. The table counts only people who itemized in 2022. The{" "}
          <Link href="/explore/salt-cap-repeal">score for the whole country</Link> also counts people who would start to
          itemize, so these figures are too low to set beside it.
        </p>
        <div className="tablewrap">
          <table className="sheet">
            <thead>
              <tr>
                <th>State</th>
                <th>Returns with a SALT deduction, 2022</th>
                <th>Filers above the cap</th>
                <th>Average deduction gain</th>
                <th>Federal deficit effect, {data.year}</th>
                <th>From {data.salt_cap_reversion_year}</th>
              </tr>
            </thead>
            <tbody>
              {data.states.map((x) => (
                <tr key={x.code}>
                  <td>{x.name}</td>
                  <td>{pct(x.salt_deduction_share_2022 * 100)}</td>
                  <td>{filers(x.salt_cap_lift.affected_filers_millions)}</td>
                  <td>{usd(x.salt_cap_lift.avg_deduction_change)}</td>
                  <td>{money(-x.salt_cap_lift.federal_revenue_change_billions)}</td>
                  <td>{money(-x.salt_cap_lift_reverted.federal_revenue_change_billions)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

/** A state's note as a sentence: the data leaves off the last period. */
function sentence(note: string): string {
  return !note || note.endsWith(".") ? note : `${note}.`;
}

/** Filer counts: thousands below a million, so small states do not print 0.0M. */
function filers(millions: number): string {
  if (millions >= 1) return `${millions.toFixed(1)}M`;
  return `${Math.round(millions * 1000).toLocaleString("en-US")}K`;
}
