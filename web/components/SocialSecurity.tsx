"use client";
// Social Security reform menu: pick OCACT options, see the share of the 75-year
// shortfall closed, the depletion year and the trust fund ratio path. State lives
// in ?options=, so a plan can be shared. On a phone the four figures stay at the
// bottom of the screen while the options are in view.
import { useEffect, useMemo, useRef, useState } from "react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  formatLedgerEquation,
  formatLevelBillions,
  formatRatePct,
  formatSignedRate,
  ledgerStep,
} from "@/lib/arithmetic";
import { AXIS_TEXT, verticalAxis } from "@/lib/chartaxis";
import { money } from "@/lib/format";
import { orderIds, project, runsOut, selectOption, shareAlone, signed, yearsLater, type SSData, type SSProvision } from "@/lib/socialSecurity";

const NO_CHANGE = "none";

/** Heading over each set of alternative settings of one lever (as in the app). */
const GROUP_LABELS: Record<string, string> = {
  cola: "How the COLA is computed",
  initial_benefits: "Initial benefit formula",
  across_the_board: "Benefit level",
  retirement_age: "Normal retirement age",
  payroll_rate: "Payroll tax rate increase",
  taxable_maximum: "Earnings subject to the payroll tax",
  benefit_taxation: "Income tax on benefits",
};

/** An option's name and the share of the shortfall that it closes on its own. */
function OptionText({ data, option }: { data: SSData; option: SSProvision }) {
  return (
    <>
      <span title={option.description}>{option.label}</span>
      <span className="share">
        <span className="sr-only">, share of the shortfall closed </span>
        {shareAlone(data, option)}
      </span>
    </>
  );
}

export function SocialSecurityMenu({ data }: { data: SSData }) {
  const [selected, setSelected] = useState<string[]>([]);
  const menu = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const raw = new URLSearchParams(window.location.search).get("options");
    if (raw) setSelected(orderIds(data, raw.split(",")));
  }, [data]);

  useEffect(() => {
    const url = new URL(window.location.href);
    url.searchParams.delete("options");
    const rest = url.searchParams.toString();
    const query = [rest, selected.length ? `options=${selected.join(",")}` : ""].filter(Boolean).join("&");
    window.history.replaceState(null, "", `${url.pathname}${query ? `?${query}` : ""}${url.hash}`);
  }, [selected]);

  const baseline = useMemo(() => project(data), [data]);
  const plan = useMemo(() => project(data, selected), [data, selected]);
  const byId = useMemo(() => new Map(data.provisions.map((p) => [p.provision_id, p])), [data]);
  const targetYear = plan.depletionYear ?? plan.years[plan.years.length - 1];
  const step = useMemo(
    () => (targetYear === undefined ? null : ledgerStep(data, selected, targetYear)),
    [data, selected, targetYear],
  );

  const chart = baseline.years.map((year, i) => ({
    year,
    law: Math.round(baseline.trustFundRatio[i]),
    plan: selected.length ? Math.round(plan.trustFundRatio[i]) : undefined,
  }));

  const delta =
    selected.length && plan.depletionYear && baseline.depletionYear
      ? plan.depletionYear - baseline.depletionYear
      : null;

  const fate = (year: number | null) => (year === null ? `does not run out by ${data.last_year}` : `runs out in ${year}`);
  const lawLine = `Current law ${fate(baseline.depletionYear)}`;
  const planLine = selected.length ? `Your plan ${fate(plan.depletionYear)}` : null;

  function groupChoice(group: string, members: SSProvision[]) {
    const current = members.find((p) => selected.includes(p.provision_id))?.provision_id ?? NO_CHANGE;
    return (
      <fieldset key={group}>
        <legend>{GROUP_LABELS[group] ?? group} (choose one)</legend>
        <label>
          <input
            type="radio"
            name={`ss-${group}`}
            checked={current === NO_CHANGE}
            onChange={() => setSelected((s) => s.filter((x) => byId.get(x)?.exclusive_group !== group))}
          />
          <span>No change</span>
        </label>
        {members.map((p) => (
          <label key={p.provision_id}>
            <input
              type="radio"
              name={`ss-${group}`}
              checked={current === p.provision_id}
              onChange={() => setSelected((s) => selectOption(data, s.filter((x) => x !== p.provision_id), p.provision_id))}
            />
            <OptionText data={data} option={p} />
          </label>
        ))}
      </fieldset>
    );
  }

  return (
    <>
      <div className="ssgrid">
        <div className="ssmenu" role="group" aria-labelledby="ssmenu-label" ref={menu} tabIndex={-1}>
          <span className="eyebrow" id="ssmenu-label">
            Options
          </span>
          <p className="note">
            Beside each option is the share of the 75-year shortfall that it closes on its own. A minus means it adds to
            the shortfall.
          </p>
          {Object.entries(data.categories).map(([category, heading], index) => {
            const members = data.provisions.filter((p) => p.category === category);
            if (!members.length) return null;
            const groups = [...new Set(members.filter((p) => p.exclusive_group).map((p) => p.exclusive_group))];
            const singles = members.filter((p) => !p.exclusive_group);
            const count = members.filter((p) => selected.includes(p.provision_id)).length;
            return (
              <details key={category} open={index === 0 || count > 0 || undefined}>
                <summary>
                  {heading}
                  {count ? ` (${count})` : ""}
                </summary>
                {groups.map((g) => groupChoice(g, members.filter((p) => p.exclusive_group === g)))}
                {singles.map((p) => (
                  <label key={p.provision_id} className="single">
                    <input
                      type="checkbox"
                      checked={selected.includes(p.provision_id)}
                      onChange={() => setSelected((s) => selectOption(data, s, p.provision_id))}
                    />
                    <OptionText data={data} option={p} />
                  </label>
                ))}
              </details>
            );
          })}
          {selected.length ? (
            <button
              type="button"
              onClick={() => {
                // This button goes away with the choices, so the keyboard's place moves to the list of options.
                menu.current?.focus({ preventScroll: true });
                setSelected([]);
              }}
            >
              Clear all
            </button>
          ) : null}
        </div>

        <div className="ssresult">
          <div className="ssfigures" aria-live="polite">
            <div className="cycle four">
              <div className="stage">
                <span className="q">75-year shortfall closed</span>
                <span className="v">{Math.round(plan.shareClosed * 100)}%</span>
              </div>
              <div className="stage">
                <span className="q">Trust funds run out</span>
                <span className="v">
                  {runsOut(data, plan.depletionYear)}
                  {delta !== null ? <small> {yearsLater(delta)}</small> : null}
                </span>
              </div>
              <div className="stage">
                <span className="q">Benefit cut when they do</span>
                <span className="v">{plan.cutAtDepletion === null ? "None" : `${Math.round(plan.cutAtDepletion * 100)}%`}</span>
              </div>
              <div className="stage">
                <span className="q">75-year balance</span>
                <span className="v">
                  {signed(plan.actuarialBalance)} <small>% of payroll</small>
                </span>
              </div>
            </div>
            <p className="cyclenote">
              {selected.length
                ? selected.length === 1
                  ? "One option, on OCACT's estimate."
                  : `The sum of ${selected.length} options, without interactions.`
                : "This is current law. Pick options to build a plan."}
            </p>
          </div>

          <section className="chart">
            <div className="head">
              <span className="tag">Trust fund ratio</span>
            </div>
            <p className="units">Reserves at the start of each year as a percent of that year&apos;s cost</p>
            <div className="legend">
              <span className={planLine ? "dashed" : undefined} style={{ ["--c" as string]: "var(--ink)" }}>
                {lawLine}
              </span>
              {planLine ? <span style={{ ["--c" as string]: "var(--accent)" }}>{planLine}</span> : null}
            </div>
            <div className="plot" role="img" aria-label={`Trust fund ratio by year. ${[lawLine, planLine].filter(Boolean).join(". ")}.`}>
              <ResponsiveContainer width="100%" height={280}>
                <LineChart accessibilityLayer={false} data={chart} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                  <CartesianGrid stroke="var(--grid)" vertical={false} />
                  <XAxis dataKey="year" tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} interval={9} />
                  <YAxis tick={AXIS_TEXT} tickLine={false} axisLine={false} width={56} {...verticalAxis(chart.flatMap((row) => [row.law, row.plan ?? 0]))} />
                  <Tooltip
                    content={({ active, payload, label }) =>
                      active && payload?.length ? (
                        <div className="tip">
                          {label}:{" "}
                          {payload.map((p) => `${p.name} ${p.value}%`).join(" · ")}
                        </div>
                      ) : null
                    }
                  />
                  {/* The years are in the legend: a label here was crossed by the plan's line. */}
                  {baseline.depletionYear ? (
                    <ReferenceLine x={baseline.depletionYear} stroke="var(--muted)" strokeDasharray="2 3" />
                  ) : null}
                  {selected.length && plan.depletionYear && plan.depletionYear !== baseline.depletionYear ? (
                    <ReferenceLine x={plan.depletionYear} stroke="var(--accent)" strokeDasharray="2 3" />
                  ) : null}
                  <Line type="monotone" dataKey="law" name="Current law" stroke="var(--ink)" strokeWidth={1.5} strokeDasharray={selected.length ? "4 4" : undefined} dot={false} isAnimationActive={false} />
                  {selected.length ? (
                    <Line type="monotone" dataKey="plan" name="Your plan" stroke="var(--accent)" strokeWidth={2} dot={false} isAnimationActive={false} />
                  ) : null}
                </LineChart>
              </ResponsiveContainer>
            </div>
            <details className="numbers">
              <summary>The numbers in this chart</summary>
              <div className="tablewrap">
                <table className="sheet">
                  <caption className="sr-only">Trust fund ratio by year, percent of the year&apos;s cost</caption>
                  <thead>
                    <tr>
                      <th scope="col">Year</th>
                      <th scope="col">Current law</th>
                      {selected.length ? <th scope="col">Your plan</th> : null}
                    </tr>
                  </thead>
                  <tbody>
                    {chart.map((row) => (
                      <tr key={row.year}>
                        <th scope="row">{row.year}</th>
                        <td>{row.law}%</td>
                        {selected.length ? <td>{row.plan}%</td> : null}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </section>

          {step ? (
            <details className="arithmetic">
              <summary>Show the ledger math for one year</summary>
              <div className="arithmeticbody">
                <p className="note">
                  Reserves at the end of a year are the starting reserves, carried forward by the ratio of year-end
                  interest factors, plus the year&apos;s cash balance (the income rate less the cost rate, times taxable
                  payroll), carried from mid-year to year end. Each year-end factor is the geometric mean of the
                  neighboring mid-year factors. The funds run out in the first year that ends with negative reserves.
                </p>
                <p className="readout">
                  {"R(t) = R(t-1) * (E(t) / E(t-1)) + (income(t) - cost(t)) * P(t) * (E(t) / F(t)), with E(t) = sqrt(F(t) * F(t+1))"}
                </p>
                <p className="note">
                  {plan.depletionYear !== null
                    ? `Depletion year, ${step.year}:`
                    : `Last projected year, ${step.year} (the plan stays solvent until then):`}
                </p>
                <div className="tablescroll">
                  <table className="sheet words">
                    <thead>
                      <tr>
                        <th scope="col">Item</th>
                        <th scope="col" className="num">
                          Value
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>{"Starting reserves (R(t-1))"}</td>
                        <td className="num">{formatLevelBillions(step.reserveStart)}</td>
                      </tr>
                      <tr>
                        <td>Income rate</td>
                        <td className="num">{formatRatePct(step.incomeRate)}</td>
                      </tr>
                      <tr>
                        <td>Cost rate</td>
                        <td className="num">{formatRatePct(step.costRate)}</td>
                      </tr>
                      <tr>
                        <td>Taxable payroll (P(t))</td>
                        <td className="num">{formatLevelBillions(step.taxablePayroll)}</td>
                      </tr>
                      <tr>
                        <td>Annual cash balance ((income - cost) * payroll)</td>
                        <td className="num">{money(step.cashBalance)}</td>
                      </tr>
                      <tr>
                        <td>Mid-year interest factor (F(t))</td>
                        <td className="num">{step.interestFactor.toFixed(4)}</td>
                      </tr>
                      <tr>
                        <td>{"Reserve carry factor (E(t) / E(t-1))"}</td>
                        <td className="num">{step.reserveCarryFactor.toFixed(4)}</td>
                      </tr>
                      <tr>
                        <td>Cash balance factor (E(t) / F(t))</td>
                        <td className="num">{step.cashCarryFactor.toFixed(4)}</td>
                      </tr>
                      <tr>
                        <td>Interest term</td>
                        <td className="num">{money(step.interestTerm)}</td>
                      </tr>
                      <tr>
                        <td>Ending reserves (R(t))</td>
                        <td className="num">{formatLevelBillions(step.reserveEnd)}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
                <p className="readout">{formatLedgerEquation(step)}</p>
                {selected.length ? (
                  <>
                    <p className="note">The options you picked, added up without interactions:</p>
                    <ul className="marked">
                      {selected.map((id) => {
                        const p = byId.get(id);
                        if (!p) return null;
                        return (
                          <li key={id}>
                            <b>{p.label}</b>: {p.provision_id}, OCACT run {p.ocact_run}, change in balance{" "}
                            {formatSignedRate(p.ocact_change_actuarial_balance)}% of payroll
                          </li>
                        );
                      })}
                    </ul>
                  </>
                ) : (
                  <p className="note">No options are picked, so this is current law.</p>
                )}
              </div>
            </details>
          ) : null}
        </div>
      </div>

      {selected.length ? (
        <section>
          <h2>Your options</h2>
          <div className="tablewrap">
            <table className="sheet named ssoptions">
              <thead>
                <tr>
                  <th scope="col">Option</th>
                  <th scope="col">Change in balance</th>
                  <th scope="col">Share of shortfall</th>
                  <th scope="col">Runs out (alone)</th>
                  <th scope="col">Source</th>
                </tr>
              </thead>
              <tbody>
                {selected.map((id) => {
                  const p = byId.get(id)!;
                  return (
                    <tr key={id}>
                      <td className="billtitle">
                        {p.label}
                        <small>{p.description}.</small>
                      </td>
                      <td>{signed(p.ocact_change_actuarial_balance)}</td>
                      <td>{shareAlone(data, p)}</td>
                      <td>{runsOut(data, p.ocact_depletion_year)}</td>
                      <td>
                        <a href={p.source_url}>OCACT run {p.ocact_run}</a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </>
  );
}
