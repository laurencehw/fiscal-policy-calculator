"use client";
// The overlapping-generations explorer: two long-run levers, run on the engine.
import { useEffect, useRef, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS_TEXT, verticalAxis } from "@/lib/chartaxis";
import { bringIntoView } from "@/lib/bringIntoView";
import { signed } from "@/lib/format";
import { OLG_SLIDERS, againstTheEconomy, changedRates, olgFromQuery, olgToQuery, payrollFromQuery, sameRates, wageTax, type OlgKey } from "@/lib/olg";
import type { OlgResult } from "@/lib/types";

const BASE = Object.fromEntries(OLG_SLIDERS.map((s) => [s.key, s.base])) as Record<OlgKey, number>;

const PATHS = [
  ["gdp_path_pct", "GDP", "%"],
  ["capital_path_pct", "Capital stock", "%"],
  ["interest_path_ppts", "Interest rate", " pt"],
] as const;

// A result keeps the rates it was run on, because the sliders can move after it.
type State =
  | { status: "idle" | "running" }
  | { status: "done"; result: OlgResult; rates: Record<OlgKey, number> }
  | { status: "error"; message: string };

export function Generations() {
  const [values, setValues] = useState<Record<OlgKey, number>>(BASE);
  const [state, setState] = useState<State>({ status: "idle" });
  const [linkPayroll, setLinkPayroll] = useState<number | null>(null);
  const started = useRef(false);
  const latest = useRef(0);
  // After a press of "Run the model", bring the result into view if it landed off the screen (phones).
  const scrollToResult = useRef(false);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (state.status !== "done" || !scrollToResult.current) return;
    scrollToResult.current = false;
    bringIntoView(resultRef.current);
  }, [state]);

  async function run(next: Record<OlgKey, number>) {
    const id = ++latest.current;
    setState({ status: "running" });
    window.history.replaceState(null, "", `${window.location.pathname}?${olgToQuery(next)}`);
    try {
      const response = await fetch("/api/olg", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(next),
      });
      const data = await response.json().catch(() => null);
      if (id !== latest.current) return;
      if (!response.ok) {
        setState({ status: "error", message: data?.error ?? "The model did not run. Try again in a moment." });
        return;
      }
      setState({ status: "done", result: data as OlgResult, rates: next });
    } catch {
      if (id !== latest.current) return;
      setState({ status: "error", message: "Could not reach the site. Check your connection and try again." });
    }
  }

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(window.location.search);
    const fromLink = olgFromQuery(params);
    setValues(fromLink);
    setLinkPayroll(payrollFromQuery(params));
    if (OLG_SLIDERS.some((s) => params.has(s.param))) void run(fromLink);
  }, []);

  const unchanged = sameRates(values, BASE);
  const atRest = unchanged && state.status === "idle";

  function press() {
    if (state.status === "running") return;
    scrollToResult.current = true;
    void run(values);
  }

  /** The sliders and the result go back together, with the address. A run still under way is dropped. */
  function reset() {
    if (atRest) return;
    latest.current += 1;
    setValues(BASE);
    setState({ status: "idle" });
    window.history.replaceState(null, "", window.location.pathname);
  }

  return (
    <>
      <form
        className="tailorform"
        onSubmit={(e) => {
          e.preventDefault();
          press();
        }}
      >
        {OLG_SLIDERS.map((s) => (
          <label className="field" key={s.key}>
            <span>
              {s.label}: <b>{values[s.key].toFixed(s.step < 1 ? 1 : 0)}%</b>
              {Math.abs(values[s.key] - s.base) >= 0.05 ? ` (baseline ${s.base}%)` : " (baseline)"}
            </span>
            <input
              type="range"
              min={s.min}
              max={s.max}
              step={s.step}
              value={values[s.key]}
              onChange={(e) => setValues((cur) => ({ ...cur, [s.key]: Number(e.target.value) }))}
            />
            <small className="q">{s.help}</small>
          </label>
        ))}
        <div className="buttons">
          {/* A button that greys out after its own press is marked with aria-disabled, because one that is switched
              off drops the keyboard's place. */}
          <button type="submit" disabled={unchanged} aria-disabled={state.status === "running" || undefined}>
            {state.status === "running" ? "Running…" : "Run the model"}
          </button>
          <button type="button" className="quiet" onClick={reset} aria-disabled={atRest || undefined}>
            Back to baseline
          </button>
          {unchanged ? <span className="note">Move a slider to run the model.</span> : null}
        </div>
        <p className="note">
          {linkPayroll === null
            ? "There is no slider for the payroll tax, because it changes no result here."
            : `The link you opened also sets the payroll tax at ${linkPayroll}%. I left that out, because it changes no result here.`}{" "}
          People in this model work fixed hours, and a general tax on wages balances the budget. When the payroll tax
          goes up, the general tax comes down by as much.
        </p>
      </form>
      <div ref={resultRef} className="tailorout" tabIndex={-1}>
        <div aria-live="polite" className="runnote">
          {state.status === "running" ? <p className="note">Running the model. The first run after a quiet spell can take up to ten seconds.</p> : null}
          {state.status === "error" ? <p className="note warn">{state.message}</p> : null}
          {state.status === "done" && changedRates(state.rates) ? (
            sameRates(values, state.rates) ? (
              <p className="note">The results below are for {changedRates(state.rates)}.</p>
            ) : (
              <div className="note warn tailorstale">
                <p>
                  The results below are for <b>{changedRates(state.rates)}</b>. The sliders have moved since.
                </p>
                {unchanged ? null : (
                  <div className="buttons">
                    <button
                      type="button"
                      onClick={() => {
                        // This button goes away with its note, so the keyboard's place moves to the result.
                        resultRef.current?.focus({ preventScroll: true });
                        press();
                      }}
                    >
                      Run the model again
                    </button>
                  </div>
                )}
              </div>
            )
          ) : null}
        </div>
        {state.status === "done" ? <Result r={state.result} /> : null}
      </div>
    </>
  );
}

function Result({ r }: { r: OlgResult }) {
  const [path, setPath] = useState<(typeof PATHS)[number][0]>("gdp_path_pct");
  if (!r.changed) return <p className="note">These are the baseline rates, so nothing changes.</p>;
  if (!r.converged || !r.long_run) {
    // Every setting of the sliders has a long run; this is for the ones that a changed engine might not solve.
    return <p className="note warn">The model has no long run for these settings, so there are no results to show. Try a smaller change.</p>;
  }
  const lr = r.long_run;
  const tax = wageTax(lr);
  const years = r.path_settles && r.years?.length ? r.years : null;
  const meta = PATHS.find((p) => p[0] === path) ?? PATHS[0];
  const series = r[path] ?? [];
  const rows = (years ?? []).map((year, i) => ({ year, value: series[i] ?? null }));
  return (
    <>
      <section className="chart">
        <div className="head">
          <h2>Long run</h2>
          <span className="tag">change from the baseline</span>
        </div>
        <div className={tax ? "cycle" : "cycle four"}>
          <div className="stage">
            <span className="q">GDP</span>
            <span className="v">{signed(lr.gdp_pct, 2)}%</span>
          </div>
          <div className="stage">
            <span className="q">Capital stock</span>
            <span className="v">{signed(lr.capital_pct, 2)}%</span>
          </div>
          <div className="stage">
            <span className="q">Real wage, before tax</span>
            <span className="v">{signed(lr.wage_pct, 2)}%</span>
          </div>
          <div className="stage">
            <span className="q">Interest rate</span>
            <span className="v">{signed(lr.interest_rate_ppts, 2)} pt</span>
          </div>
          {tax ? (
            <div className="stage">
              <span className="q">Tax on wages</span>
              <span className="v">{signed(tax.to - tax.from, 2)} pt</span>
              <span className="q">
                {tax.from.toFixed(1)}% to {tax.to.toFixed(1)}%
              </span>
            </div>
          ) : null}
        </div>
        <p className="note">
          Capital per unit of output moves from {lr.capital_output_baseline.toFixed(2)} to {lr.capital_output_reform.toFixed(2)}.
          {years && typeof r.year_30_gdp_pct === "number" ? ` Thirty years in, GDP is ${signed(r.year_30_gdp_pct, 2)}% from baseline.` : null}
          {tax ? " The tax on wages counts the payroll tax and the general tax that balances the budget." : null}
        </p>
      </section>
      {years ? (
      <section className="chart">
        <div className="head">
          <h2>Transition</h2>
          <span className="tag">{years.length} years from {years[0]}</span>
        </div>
        <div className="seg" role="group" aria-label="Path shown">
          {PATHS.map(([k, label]) => (
            <button key={k} type="button" aria-pressed={k === path} onClick={() => setPath(k)}>
              {label}
            </button>
          ))}
        </div>
        <div className="plot" role="img" aria-label={`${meta[1]}, change from baseline, ${years[0]} to ${years[years.length - 1]}`}>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
              <CartesianGrid stroke="var(--grid)" vertical={false} />
              <XAxis dataKey="year" tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} minTickGap={24} />
              <YAxis
                tick={AXIS_TEXT}
                tickLine={false}
                axisLine={false}
                width={56}
                {...verticalAxis(rows.flatMap((r) => r.value ?? []), (tick, digits) => `${tick.toFixed(digits)}${meta[2]}`)}
              />
              <ReferenceLine y={0} stroke="var(--ink)" />
              <Tooltip
                content={({ active, payload }) =>
                  active && payload?.length ? (
                    <div className="tip">
                      {(payload[0].payload as { year: number }).year}: {meta[1]} {signed(Number(payload[0].value ?? 0), 2)}
                      {meta[2]}
                    </div>
                  ) : null
                }
              />
              <Line dataKey="value" stroke="var(--accent)" strokeWidth={2} dot={false} isAnimationActive={false} connectNulls={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="note">
          Every generation alive at the start re-plans the rest of its life from the savings it already has, and every later generation
          plans its whole life. All of them see the wages, taxes and interest rates that the reform brings. Capital builds up or runs
          down as successive generations save more or less, so the economy takes decades to reach its new long run.
        </p>
      </section>
      ) : (
        <section className="chart">
          <div className="head">
            <h2>Transition</h2>
            <span className="tag">not shown</span>
          </div>
          <p className="note warn">
            The model found the long run for these settings but no settled path of the years on the way there, so I show only the
            long-run figures above.
          </p>
        </section>
      )}
      {years && r.welfare_by_birth_year?.length ? <Welfare rows={r.welfare_by_birth_year} start={years[0]} why={againstTheEconomy(r)} /> : null}
      {years && r.accounts ? <Accounts a={r.accounts} /> : null}
    </>
  );
}

function Welfare({ rows, start, why }: { rows: { born: number; pct: number }[]; start: number; why: string | null }) {
  const living = rows.filter((x) => x.born <= start - 21);
  const future = rows.filter((x) => x.born > start - 21);
  const worst = rows.reduce((a, b) => (b.pct < a.pct ? b : a));
  const best = rows.reduce((a, b) => (b.pct > a.pct ? b : a));
  const last = future.length ? future[future.length - 1] : rows[rows.length - 1];
  return (
    <section className="chart">
      <div className="head">
        <h2>Who gains and who loses</h2>
        <span className="tag">welfare by year of birth</span>
      </div>
      <div className="cycle three">
        <div className="stage">
          <span className="q">Hit hardest</span>
          <span className="v">{signed(worst.pct, 2)}%</span>
          <span className="q">born {worst.born}</span>
        </div>
        <div className="stage">
          <span className="q">Gain most</span>
          <span className="v">{signed(best.pct, 2)}%</span>
          <span className="q">born {best.born}</span>
        </div>
        <div className="stage">
          <span className="q">Generations to come</span>
          <span className="v">{signed(last.pct, 2)}%</span>
          <span className="q">born {last.born}</span>
        </div>
      </div>
      {why ? <p className="note">{why}</p> : null}
      <div className="plot" role="img" aria-label="Welfare change by year of birth">
        <ResponsiveContainer width="100%" height={220}>
          <BarChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
            <CartesianGrid stroke="var(--grid)" vertical={false} />
            <XAxis dataKey="born" tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} minTickGap={24} />
            <YAxis tick={AXIS_TEXT} tickLine={false} axisLine={false} width={56} {...verticalAxis(rows.map((r) => r.pct))} />
            <ReferenceLine y={0} stroke="var(--ink)" />
            <ReferenceLine x={start - 21} stroke="var(--muted)" strokeDasharray="3 3" />
            <Tooltip
              cursor={{ fill: "var(--grid)" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="tip">
                    Born {(payload[0].payload as { born: number }).born}: {signed(Number(payload[0].value ?? 0), 2)}%
                  </div>
                ) : null
              }
            />
            <Bar
              dataKey="pct"
              isAnimationActive={false}
              shape={(props: { x?: number; y?: number; width?: number; height?: number; payload?: { pct: number } }) => {
                const { x = 0, y = 0, width = 0, height = 0, payload } = props;
                const fill = (payload?.pct ?? 0) >= 0 ? "var(--reduces)" : "var(--adds)";
                return <rect x={x} y={height < 0 ? y + height : y} width={width} height={Math.abs(height)} fill={fill} />;
              }}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="note">
        Each bar is the percentage change in consumption, every year for the rest of that generation&rsquo;s life, that would leave it as
        well off as the reform does. Positive means the generation gains. The {living.length} generations up to the dashed line were
        already 21 or older at the start, and the {future.length} to its right turn 21 later. The tax on wages adjusts to keep the budget
        in balance, so a gain for one generation is often paid for by another.
      </p>
    </section>
  );
}

function Accounts({ a }: { a: NonNullable<OlgResult["accounts"]> }) {
  const usePct =
    a.newborn_burden_change_pct != null &&
    a.weighted_burden_change_pct != null &&
    a.by_age.every((r) => r.change_pct !== undefined);
  const rows = a.by_age.map((r) => ({
    age: r.age,
    baseline: usePct ? r.baseline_pct! : r.baseline,
    reform: usePct ? r.reform_pct! : r.reform,
    value: usePct ? r.change_pct! : r.change,
  }));
  const newbornVal = usePct ? a.newborn_burden_change_pct! : a.newborn_burden_change;
  const weightedVal = usePct ? a.weighted_burden_change_pct! : a.weighted_burden_change;
  const shiftVal = usePct && a.shift_to_young_pct != null ? a.shift_to_young_pct : a.generational_imbalance;
  const fmt = (v: number) => (usePct ? `${signed(v, 2)}%` : signed(v, 3));
  const fmtShift = (v: number) => (usePct ? `${signed(v, 2)} pt` : signed(v, 3));

  return (
    <section className="chart">
      <div className="head">
        <h2>Who carries it</h2>
        <span className="tag">{usePct ? "lifetime net taxes, % of a new worker's lifetime earnings" : "lifetime net taxes by age today"}</span>
      </div>
      <div className="cycle three">
        <div className="stage">
          <span className="q">Youngest workers (age 21)</span>
          <span className="v">{fmt(newbornVal)}</span>
          {usePct ? <span className="q">of a new worker's baseline lifetime earnings</span> : null}
        </div>
        <div className="stage">
          <span className="q">Average across living ages</span>
          <span className="v">{fmt(weightedVal)}</span>
          <span className="q">weighted by population</span>
        </div>
        <div className="stage">
          <span className="q">Shift to the young</span>
          <span className="v">{fmtShift(shiftVal)}</span>
          <span className="q">{shiftVal > 0 ? "more burden on the young" : "less burden on the young"}</span>
        </div>
      </div>
      <div className="plot" role="img" aria-label="Change in remaining lifetime net taxes by current age">
        <ResponsiveContainer width="100%" height={220}>
          <BarChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
            <CartesianGrid stroke="var(--grid)" vertical={false} />
            <XAxis dataKey="age" tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} minTickGap={16} />
            <YAxis
              tick={AXIS_TEXT}
              tickLine={false}
              axisLine={false}
              width={56}
              {...verticalAxis(rows.map((r) => r.value), usePct ? undefined : (tick, digits) => tick.toFixed(digits))}
            />
            <ReferenceLine y={0} stroke="var(--ink)" />
            <Tooltip
              cursor={{ fill: "var(--grid)" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <div className="tip">
                    Age {(payload[0].payload as { age: number }).age}: {fmt(Number(payload[0].value ?? 0))}
                    {usePct ? " of a new worker's lifetime earnings" : ""}
                  </div>
                ) : null
              }
            />
            <Bar
              dataKey="value"
              isAnimationActive={false}
              shape={(props: { x?: number; y?: number; width?: number; height?: number; payload?: { value: number } }) => {
                const { x = 0, y = 0, width = 0, height = 0, payload } = props;
                // The colors of "Who gains and who loses" above: paying more over the
                // rest of life in rust, paying less in teal.
                const fill = (payload?.value ?? 0) > 0 ? "var(--adds)" : "var(--reduces)";
                return <rect x={x} y={height < 0 ? y + height : y} width={width} height={Math.abs(height)} fill={fill} />;
              }}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details>
        <summary>Table by age</summary>
        <div className="tablewrap">
          <table className="sheet">
            <thead>
              <tr>
                <th>Age today</th>
                <th>{usePct ? "Baseline (%)" : "Baseline"}</th>
                <th>{usePct ? "Reform (%)" : "Reform"}</th>
                <th>{usePct ? "Change (%)" : "Change"}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.age}>
                  <td>{row.age}</td>
                  <td>{usePct ? `${row.baseline.toFixed(2)}%` : row.baseline.toFixed(3)}</td>
                  <td>{usePct ? `${row.reform.toFixed(2)}%` : row.reform.toFixed(3)}</td>
                  <td>{fmt(row.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <p className="note">
        {usePct
          ? "Each bar is the change in what people of that age still have to pay: the present value of their taxes, less the Social Security benefits they will get, as a percentage of what a new worker earns over a lifetime at baseline."
          : "Each bar is the change in what people of that age still have to pay: the present value of their taxes, less the Social Security benefits they will get, in the model's own units."}{" "}
        Positive bars (rust) mean they pay more, and negative bars (teal) that they pay less. The welfare chart above also counts wages and
        the return on savings, so the two can differ. With a benefit of 35% instead of 40%, for example, people of 40 pay less and still
        lose.
      </p>
    </section>
  );
}
