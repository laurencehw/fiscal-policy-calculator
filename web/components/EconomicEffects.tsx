"use client";

import Link from "next/link";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatMacroIdentity, formatSum, macroSteps, type MacroSteps } from "@/lib/arithmetic";
import { AXIS_TEXT, LAST_YEAR, verticalAxis } from "@/lib/chartaxis";
import {
  assumptionText,
  ECONOMY_METHODS_HREF,
  feedbackLines,
  gdpParts,
  interestIsJoined,
  jobs,
  largest,
  responsesText,
  totalAlone,
} from "@/lib/economy";
import { money, signed } from "@/lib/format";
import type { Derivation, Economic } from "@/lib/types";

type Available = Extract<Economic, { available: true }>;

/** The paths behind the score with economic feedback: GDP, jobs, interest rates, and what they do to the budget. */
export function EconomicEffects({ econ, derivation }: { econ: Economic; derivation?: Derivation | null }) {
  if (!econ.available) return <p className="note">The economic calculation did not run for this policy.</p>;
  const last = econ.years[econ.years.length - 1];
  const lines = totalLines(econ);
  const steps = macroSteps(derivation);
  const parts = gdpParts(econ);
  return (
    <>
      <EconomyFigures econ={econ} />
      <div className={`cycle ${lines.length === 3 ? "three" : "two"}`}>
        {lines.map((line) => (
          <div className="stage" key={line.key}>
            <span className="q">{line.label} (effect on the deficit)</span>
            <span className="v">{money(line.value)}</span>
            <span className="q">{line.note}</span>
          </div>
        ))}
      </div>
      <p className="note">{assumptionText(econ.assumptions, last).join(" ")}</p>
      <p className="units">GDP, difference from CBO&apos;s projection</p>
      <GdpChart econ={econ} />
      <YearTable econ={econ} />
      {parts.length ? (
        <details className="numbers">
          <summary>Where the change in GDP comes from</summary>
          <div className="tablewrap">
            <table className="sheet">
              <thead>
                <tr>
                  <th scope="col">Fiscal year</th>
                  {parts.map((part) => (
                    <th scope="col" key={part.label}>
                      {part.label}
                    </th>
                  ))}
                  <th scope="col">GDP</th>
                </tr>
              </thead>
              <tbody>
                {econ.years.map((year, i) => (
                  <tr key={year}>
                    <td>{year}</td>
                    {parts.map((part) => (
                      <td key={part.label}>{signed(part.values[i], 3)}%</td>
                    ))}
                    <td>{signed(econ.gdp_level_pct[i], 3)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      ) : null}
      <p className="note">
        With economic feedback, the score is the conventional one plus these effects on the deficit:{" "}
        {formatSum(econ.conventional_billions, lines, econ.dynamic_total_billions)}. {responsesText(econ)}{" "}
        <Link href={ECONOMY_METHODS_HREF}>Methods</Link> has the steps{totalAlone(econ) ? " for the other proposals" : ""}, and
        how far they are from CBO&apos;s own estimates for three laws.
      </p>
      {steps ? <Arithmetic steps={steps} joined={lines.length < 3} /> : null}
    </>
  );
}

function totalLines(econ: Available) {
  return feedbackLines({
    revenue_feedback: econ.revenue_feedback_billions,
    interest_on_existing_debt: econ.interest_on_existing_debt_billions,
    debt_service: econ.debt_service_billions,
  });
}

/** What the proposal does to the economy, in three figures. A tariff page has the first alone. */
function EconomyFigures({ econ }: { econ: Available }) {
  const peakJobs = largest(econ.employment_millions);
  const peakRate = largest(econ.long_rate_ppts);
  const missing = <span className="q">CBO gives no number for tariffs</span>;
  return (
    <div className="cycle three">
      <div className="stage">
        <span className="q">GDP, average over the ten years</span>
        <span className="v">{signed(econ.gdp_percent_years / econ.years.length, 2)}%</span>
      </div>
      <div className="stage">
        <span className="q">Jobs, in the year with the largest change</span>
        {peakJobs === null ? missing : <span className="v">{jobs(peakJobs)}</span>}
      </div>
      <div className="stage">
        <span className="q">10-year interest rate, at its largest change</span>
        {peakRate === null ? missing : (
          <>
            <span className="v">{signed(peakRate, 2)}</span>
            <span className="q">percentage points</span>
          </>
        )}
      </div>
    </div>
  );
}

function GdpChart({ econ }: { econ: Available }) {
  const rows = econ.years.map((year, i) => ({ year, gdp: econ.gdp_level_pct[i] }));
  return (
    <div className="plot" role="img" aria-label={`GDP level, percent difference from baseline, ${econ.years[0]} to ${econ.years[econ.years.length - 1]}`}>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart accessibilityLayer={false} data={rows} margin={{ top: 8, right: LAST_YEAR, bottom: 0, left: 8 }}>
          <CartesianGrid stroke="var(--grid)" vertical={false} />
          <XAxis dataKey="year" tick={AXIS_TEXT} tickLine={false} axisLine={{ stroke: "var(--rule)" }} interval="preserveStartEnd" minTickGap={8} />
          <YAxis tick={AXIS_TEXT} tickLine={false} axisLine={false} width={56} {...verticalAxis(rows.map((r) => r.gdp))} />
          <ReferenceLine y={0} stroke="var(--ink)" />
          <Tooltip
            content={({ active, payload }) =>
              active && payload?.length ? (
                <div className="tip">
                  FY{(payload[0].payload as { year: number }).year}: GDP {signed((payload[0].payload as { gdp: number }).gdp, 3)}%
                </div>
              ) : null
            }
          />
          <Line dataKey="gdp" stroke="var(--accent)" strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Year by year. The columns that CBO's estimate for tariffs has no numbers for are left out there. */
function YearTable({ econ }: { econ: Available }) {
  const rates = largest(econ.long_rate_ppts) !== null;
  const joined = interestIsJoined({
    revenue_feedback: econ.revenue_feedback_billions,
    interest_on_existing_debt: econ.interest_on_existing_debt_billions,
  });
  const byYear = econ.years.map((_, i) =>
    feedbackLines(
      {
        revenue_feedback: econ.revenue_feedback_by_year[i],
        interest_on_existing_debt: econ.interest_on_existing_debt_by_year[i],
        debt_service: econ.debt_service_by_year[i],
      },
      joined,
    ),
  );
  return (
    <div className="tablewrap">
      <table className="sheet">
        <thead>
          <tr>
            <th scope="col">Fiscal year</th>
            <th scope="col">GDP</th>
            {rates ? (
              <>
                <th scope="col">Jobs</th>
                <th scope="col">Unemployment</th>
                <th scope="col">10-year rate</th>
              </>
            ) : null}
            {byYear[0].map((line) => (
              <th scope="col" key={line.key}>
                {line.label}, deficit
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {econ.years.map((year, i) => (
            <tr key={year}>
              <td>{year}</td>
              <td>{signed(econ.gdp_level_pct[i], 3)}%</td>
              {rates ? (
                <>
                  <td>{jobs(econ.employment_millions[i] ?? 0)}</td>
                  <td>{signed(econ.unemployment_rate_ppts[i] ?? 0, 2)} pp</td>
                  <td>{signed(econ.long_rate_ppts[i] ?? 0, 2)} pp</td>
                </>
              ) : null}
              {byYear[i].map((line) => (
                <td key={line.key}>{money(line.value)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The first and the last year with every line, so that a reader can add them up. */
function Arithmetic({ steps, joined }: { steps: MacroSteps; joined: boolean }) {
  return (
    <details className="arithmetic">
      <summary>Show the feedback and interest arithmetic</summary>
      <div className="arithmeticbody">
        {joined ? (
          <p className="note">
            CBO&apos;s estimate for tariffs gives one amount for the revenue that a smaller economy loses and for the
            interest on the debt that is there anyway. I take it in proportion to the loss of output.
          </p>
        ) : (
          <>
            <p className="note">
              Revenue feedback is the change in output times the share of each added dollar that comes back to the
              budget, so more output shrinks the deficit and less output adds to it.
            </p>
            <p className="note">
              Interest on existing debt changes when a proposal moves interest rates, because the debt that is there
              anyway is refinanced at the new rates over time.
            </p>
          </>
        )}
        <p className="note">
          Interest on added debt is the interest on the change in borrowing so far. More borrowing adds interest, and less
          borrowing saves it.
        </p>
        {steps.capitalNote ? <p className="note">{steps.capitalNote}</p> : null}
        <div className="tablescroll">
          <table className="sheet">
            <thead>
              <tr>
                <th scope="col">Fiscal year</th>
                <th scope="col">Conventional deficit</th>
                {steps.first.lines.map((line) => (
                  <th scope="col" key={line.key}>
                    {line.label}
                  </th>
                ))}
                <th scope="col">Deficit with economic feedback</th>
              </tr>
            </thead>
            <tbody>
              {steps.rows.map((row) => (
                <tr key={row.year}>
                  <td>{row.year}</td>
                  <td>{money(row.conventionalDeficit)}</td>
                  {row.lines.map((line) => (
                    <td key={line.key}>{money(line.value)}</td>
                  ))}
                  <td>{money(row.dynamicDeficit)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          Every column is an effect on the deficit, and the last one is the sum of the others. Each amount is rounded, so the
          last digit of a sum can be off by one:
        </p>
        <ul className="arithmeticlist">
          {steps.rows.map((row) => (
            <li key={row.year} className="readout">
              {formatMacroIdentity(row)}
            </li>
          ))}
        </ul>
      </div>
    </details>
  );
}
