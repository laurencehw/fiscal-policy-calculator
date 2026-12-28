"use client";
// Tailor: describe a rate change, score it on the engine, share the link.
import { useEffect, useRef, useState } from "react";
import { EstimateTag } from "@/components/EstimateTag";
import { ScaleCheck } from "@/components/budget/ScaleCheck";
import { ResultSections } from "@/components/ResultSections";
import { Checked, YearTable } from "@/components/ScoreParts";
import { YearChart } from "@/components/YearChart";
import { bringIntoView } from "@/lib/bringIntoView";
import { capitalized, direction, money } from "@/lib/format";
import { estimateIdentity, type EstimateIdentity } from "@/lib/identity";
import { matchingPreset } from "@/lib/adjust";
import { withVersion } from "@/lib/share";
import { frozenFrom, frozenQuery, frozenRefusal, type Frozen } from "@/lib/frozen";
import {
  CGE_MAX,
  CGE_MIN,
  DEFAULT_CGE,
  DEFAULT_ETI,
  DEFAULT_INPUT,
  ETI_MAX,
  ETI_MIN,
  RATE_MAX,
  RATE_MIN,
  WHO_CHOICES,
  describe,
  fromQuery,
  isStaleDraft,
  runDelta,
  toQuery,
  type TailorInput,
} from "@/lib/tailor";
import { TAILOR_NODE_MAP, type ScaleCheckReference } from "@/lib/scaleCheck";
import type { Credibility, ScoreResult, Views } from "@/lib/types";
import { activeYears, quietYears } from "@/lib/yearPath";

/** A preset Tailor can reproduce, with its page's published-score record. */
export type PresetMatch = {
  id: string;
  name: string;
  tenYear: number;
  credibility: Credibility | null;
  published: EstimateIdentity | null;
};

/** One-tap rate changes, in percentage points. */
const RATE_PICKS = [-2, -1, 1, 2, 5];

/**
 * One-tap realization elasticities for capital gains. 0.72 is the module's frozen
 * persistent response; lower values are where most published scorers sit for large
 * increases at the top (the sealed Tax Foundation row on the Audit page), higher
 * values put the revenue peak below today's rate.
 */
const CGE_PICKS: { value: number; label: string }[] = [
  { value: 0.3, label: "0.30" },
  { value: 0.5, label: "0.50" },
  { value: 0.72, label: "0.72 (base)" },
  { value: 1.0, label: "1.00" },
];

/** One-tap ETI sensitivity presets (0 = static, 0.25 = the default for people in the top bracket). */
const ETI_PICKS: { value: number; label: string }[] = [
  { value: 0, label: "0 (static)" },
  { value: 0.15, label: "0.15" },
  { value: 0.25, label: "0.25 (base)" },
  { value: 0.4, label: "0.40" },
];

type ViewsState = { status: "idle" | "loading" } | { status: "done"; views: Views } | { status: "error"; message: string };

// Draft (the form), scoring, complete and failure are distinct; a run carries the input it scored.
type State =
  | { status: "idle" }
  | { status: "scoring"; input: TailorInput }
  | { status: "done"; result: ScoreResult; input: TailorInput }
  | { status: "error"; message: string; input: TailorInput };

type LastRun = { input: TailorInput; tenYear: number };

export function Tailor({
  scoresDate = "",
  presetMatches = {},
  scaleCheckRef = null,
  irsYear = null,
}: {
  scoresDate?: string;
  presetMatches?: Record<string, PresetMatch>;
  scaleCheckRef?: ScaleCheckReference | null;
  /** The IRS data year an income threshold is stated in; null hides the sentence about it. */
  irsYear?: number | null;
}) {
  const [input, setInput] = useState<TailorInput>(DEFAULT_INPUT);
  const [state, setState] = useState<State>({ status: "idle" });
  // The run before the one on screen, so a new result can say how far it moved.
  const [previous, setPrevious] = useState<LastRun | null>(null);
  const lastDone = useRef<LastRun | null>(null);
  const [views, setViews] = useState<ViewsState>({ status: "idle" });
  // A frozen assignment link locks every input; ?classroom=1 shows the control that makes one.
  const [frozen, setFrozen] = useState<Frozen>({ frozen: false });
  const [instructor, setInstructor] = useState(false);
  const started = useRef(false);
  // Only the latest run may write results; an older answer arriving late is dropped.
  const latest = useRef(0);
  // After a press of Score it, bring the result into view if it landed off the screen (phones).
  const scrollToResult = useRef(false);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (state.status !== "done" || !scrollToResult.current) return;
    scrollToResult.current = false;
    bringIntoView(resultRef.current);
  }, [state]);

  async function score(next: TailorInput, lock: Frozen = frozen, teaching = instructor) {
    const id = ++latest.current;
    setState({ status: "scoring", input: next });
    setViews({ status: "idle" });
    // A frozen link keeps its own address; the student's copy must stay the assignment.
    if (!lock.frozen) {
      window.history.replaceState(null, "", `${window.location.pathname}?${toQuery(next)}${teaching ? "&classroom=1" : ""}`);
    }
    try {
      const response = await fetch("/api/score", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(next),
      });
      const data = await response.json().catch(() => null);
      if (id !== latest.current) return;
      if (!response.ok) {
        setState({ status: "error", message: data?.error ?? "Scoring failed. Try again in a moment.", input: next });
        return;
      }
      const result = data as ScoreResult;
      const refusal = frozenRefusal(lock, result.baseline_vintage);
      if (refusal) {
        setState({ status: "error", message: refusal, input: next });
        return;
      }
      setPrevious(lastDone.current);
      lastDone.current = { input: next, tenYear: result.ten_year_deficit_impact };
      setState({ status: "done", result, input: next });
      void loadViews(next, id);
    } catch {
      if (id !== latest.current) return;
      setState({ status: "error", message: "Could not reach the site. Check your connection and try again.", input: next });
    }
  }

  // The detail sections take a few seconds more (the distribution runs on every
  // tax return in the sample), so they load after the headline is on screen.
  async function loadViews(next: TailorInput, id: number) {
    setViews({ status: "loading" });
    try {
      const response = await fetch("/api/views", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(next),
      });
      const data = await response.json().catch(() => null);
      if (id !== latest.current) return;
      if (!response.ok) {
        setViews({ status: "error", message: data?.error ?? "Who pays and the economic effects did not load." });
        return;
      }
      setViews({ status: "done", views: data as Views });
    } catch {
      if (id !== latest.current) return;
      setViews({ status: "error", message: "Who pays and the economic effects did not load. Check your connection." });
    }
  }

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(window.location.search);
    const { input: fromLink, run } = fromQuery(params);
    const lock = frozenFrom(params);
    const teaching = params.get("classroom") === "1";
    setInput(fromLink);
    setFrozen(lock);
    setInstructor(teaching);
    if (run || lock.frozen) void score(fromLink, lock, teaching);
  }, []);

  const set = (patch: Partial<TailorInput>) =>
    setInput((cur) => {
      const next = { ...cur, ...patch };
      if (next.kind === "corporate") next.who = 0;
      else if (patch.kind && patch.kind !== "corporate" && cur.kind === "corporate") next.who = DEFAULT_INPUT.who;
      if (next.kind !== "income") delete next.eti;
      if (next.kind !== "capital_gains") delete next.cge;
      return next;
    });

  const delta =
    state.status === "done"
      ? runDelta(previous, { input: state.input, tenYear: state.result.ten_year_deficit_impact }, money)
      : "";

  return (
    <>
      {frozen.frozen ? (
        <div className="frozen" role="note">
          <p>
            <b>Frozen for this assignment.</b> Your instructor&apos;s link fixes the policy and the baseline, so everyone in the
            class gets the same numbers.
          </p>
        </div>
      ) : null}
      <form
        className="tailorform wide"
        onSubmit={(e) => {
          e.preventDefault();
          if (input.rate === 0 || state.status === "scoring") return;
          scrollToResult.current = true;
          void score(input);
        }}
      >
        <fieldset className="lockable" disabled={frozen.frozen}>
          <div className="tailorfields">
            <fieldset>
              <legend>Tax</legend>
              <label>
                <input type="radio" name="kind" checked={input.kind === "income"} onChange={() => set({ kind: "income" })} />{" "}
                Individual income tax
              </label>
              <label>
                <input
                  type="radio"
                  name="kind"
                  checked={input.kind === "capital_gains"}
                  onChange={() => set({ kind: "capital_gains" })}
                />{" "}
                Capital gains and dividends
              </label>
              <label>
                <input type="radio" name="kind" checked={input.kind === "corporate"} onChange={() => set({ kind: "corporate" })} />{" "}
                Corporate income tax
              </label>
            </fieldset>
            <div className="field">
              <label className="field">
                <span>Rate change, in points</span>
                <input
                  type="number"
                  min={RATE_MIN}
                  max={RATE_MAX}
                  step={0.1}
                  value={input.rate}
                  onChange={(e) => set({ rate: Number(e.target.value) })}
                  required
                />
              </label>
              <div className="chips" role="group" aria-label="Common rate changes">
                {RATE_PICKS.map((r) => (
                  <button key={r} type="button" aria-pressed={input.rate === r} onClick={() => set({ rate: r })}>
                    {r > 0 ? `+${r}` : r}
                  </button>
                ))}
              </div>
            </div>
            {input.kind !== "corporate" ? (
              <div className="field">
                <label className="field">
                  <span>Who it applies to</span>
                  <select value={input.who} onChange={(e) => set({ who: Number(e.target.value) })}>
                    {WHO_CHOICES.map((c) => (
                      <option key={c.token} value={c.dollars}>
                        {c.label}
                      </option>
                    ))}
                    {WHO_CHOICES.some((c) => c.dollars === input.who) ? null : (
                      <option value={input.who}>Above ${input.who.toLocaleString("en-US")}</option>
                    )}
                  </select>
                </label>
                {input.kind === "income" && input.who > 0 && irsYear !== null ? (
                  <p className="note">
                    The threshold is in {irsYear} dollars and rises with incomes each year. One fixed in dollars would
                    reach more people over time, so its effect would be larger.
                  </p>
                ) : null}
              </div>
            ) : null}
            <label className="field">
              <span>Years in effect</span>
              <input
                type="number"
                min={1}
                max={10}
                step={1}
                value={input.duration}
                onChange={(e) => set({ duration: Math.max(1, Math.min(10, Math.trunc(Number(e.target.value) || 1))) })}
              />
            </label>
            {input.kind === "income" ? (
              <div className="field">
                <label className="field">
                  <span>Elasticity of taxable income (ETI)</span>
                  <input
                    type="number"
                    min={ETI_MIN}
                    max={ETI_MAX}
                    step={0.05}
                    value={input.eti ?? DEFAULT_ETI}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      if (!Number.isFinite(v)) return;
                      const clamped = Math.max(ETI_MIN, Math.min(ETI_MAX, Math.round(v * 100) / 100));
                      set({ eti: Math.abs(clamped - DEFAULT_ETI) > 1e-6 ? clamped : undefined });
                    }}
                  />
                </label>
                <div className="chips" role="group" aria-label="Common ETI values">
                  {ETI_PICKS.map((p) => {
                    const active = Math.abs((input.eti ?? DEFAULT_ETI) - p.value) < 1e-6;
                    return (
                      <button
                        key={p.value}
                        type="button"
                        aria-pressed={active}
                        onClick={() => set({ eti: Math.abs(p.value - DEFAULT_ETI) > 1e-6 ? p.value : undefined })}
                      >
                        {p.label}
                      </button>
                    );
                  })}
                </div>
                <p className="note">
                  This measures how strongly the taxable income of people in the top bracket responds to the tax rate.
                  Everybody else responds about an eighth as much. At 0 there is no response.
                </p>
              </div>
            ) : null}
            {input.kind === "capital_gains" ? (
              <div className="field">
                <label className="field">
                  <span>Realization elasticity</span>
                  <input
                    type="number"
                    min={CGE_MIN}
                    max={CGE_MAX}
                    step={0.05}
                    value={input.cge ?? DEFAULT_CGE}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      if (!Number.isFinite(v)) return;
                      const clamped = Math.max(CGE_MIN, Math.min(CGE_MAX, Math.round(v * 100) / 100));
                      set({ cge: Math.abs(clamped - DEFAULT_CGE) > 1e-6 ? clamped : undefined });
                    }}
                  />
                </label>
                <div className="chips" role="group" aria-label="Common realization elasticities">
                  {CGE_PICKS.map((p) => {
                    const active = Math.abs((input.cge ?? DEFAULT_CGE) - p.value) < 1e-6;
                    return (
                      <button
                        key={p.value}
                        type="button"
                        aria-pressed={active}
                        onClick={() => set({ cge: Math.abs(p.value - DEFAULT_CGE) > 1e-6 ? p.value : undefined })}
                      >
                        {p.label}
                      </button>
                    );
                  })}
                </div>
                <p className="note">
                  This measures how strongly asset sales respond to the tax rate. At the base of 0.72, revenue peaks
                  near a 31% rate, so a large increase at the top raises little. Most published scores of such
                  increases imply a weaker response. The extra response in the first year, when people also change the
                  timing of sales, scales with it.
                </p>
              </div>
            ) : null}
          </div>
          <div className="tailorgo">
            {/* While it scores, the button is greyed out with aria-disabled: one that is switched off drops the
                keyboard's place. */}
            <button type="submit" disabled={input.rate === 0} aria-disabled={state.status === "scoring" || undefined}>
              {state.status === "scoring" ? "Scoring…" : "Score it"}
            </button>
            <p className="note">
              {input.rate === 0 ? (
                "Choose a rate change other than zero."
              ) : (
                <>
                  Ready to score: <b>{describe(input)}</b>, for {input.duration} year{input.duration === 1 ? "" : "s"}
                  {input.kind === "income" && input.eti !== undefined ? ` (ETI ${input.eti.toFixed(2)})` : ""}
                  {input.kind === "capital_gains" && input.cge !== undefined
                    ? ` (realization elasticity ${input.cge.toFixed(2)})`
                    : ""}
                  .
                </>
              )}
            </p>
          </div>
        </fieldset>
      </form>
      {instructor && !frozen.frozen && state.status === "done" ? (
        <AssignmentLink query={toQuery(state.input)} vintage={state.result.baseline_vintage} />
      ) : null}

      <div ref={resultRef} className="tailorout" tabIndex={-1}>
        {/* A screen reader reads this part out when it changes. The result below it, with its charts and tables, would
            take minutes. */}
        <div aria-live="polite" className="runnote">
          {state.status === "idle" ? (
            <div className="tailorempty">
              <p>
                Your result will appear here: the effect on the deficit over ten years, a year-by-year chart, who pays,
                and the effects on the economy.
              </p>
            </div>
          ) : null}
          {state.status === "scoring" ? (
            <div className="tailorempty">
              <p>
                Scoring <b>{describe(state.input)}</b>. The first run after a quiet spell can take up to ten seconds.
              </p>
            </div>
          ) : null}
          {state.status === "error" ? (
            <p className="note warn">
              {describe(state.input)} was not scored. {state.message}
            </p>
          ) : null}
          {state.status === "done" ? (
            <p className="sr-only">
              Scored: {describe(state.input)}. It {direction(state.result.ten_year_deficit_impact)}:{" "}
              {money(state.result.ten_year_deficit_impact)} over ten years.
            </p>
          ) : null}
          {state.status === "done" && isStaleDraft(input, state.input) && !frozen.frozen ? (
            <div className="note warn tailorstale">
              <p>
                The result below is from your last run, <b>{describe(state.input)}</b>. The form now describes{" "}
                <b>{describe(input)}</b>, which has not been scored. The share link still points to the last run.
              </p>
              {input.rate !== 0 ? (
                <div className="buttons">
                  <button
                    type="button"
                    onClick={() => {
                      // This button goes away with its note, so the keyboard's place moves to the result.
                      resultRef.current?.focus({ preventScroll: true });
                      scrollToResult.current = true;
                      void score(input);
                    }}
                  >
                    Score {describe(input)}
                  </button>
                </div>
              ) : null}
            </div>
          ) : null}
          {delta ? <p className="note">{delta}</p> : null}
        </div>
        {state.status === "done" ? (
          <Result
            result={state.result}
            input={state.input}
            scoresDate={scoresDate}
            presetMatches={presetMatches}
            scaleCheckRef={scaleCheckRef}
          />
        ) : null}
      </div>
      {state.status === "done" ? (
        <div className="tailorviews">
          <div aria-live="polite">
            {views.status === "loading" ? <p className="note">Loading who pays, economic effects and other models…</p> : null}
            {views.status === "error" ? <p className="note warn">{views.message}</p> : null}
          </div>
          {views.status === "done" ? (
            <ResultSections
              views={views.views}
              conventional={estimateIdentity(state.result, "model")}
              dynamic={estimateIdentity(state.result, "model-dynamic")}
            />
          ) : null}
        </div>
      ) : null}
    </>
  );
}

function Result({
  result,
  input,
  scoresDate,
  presetMatches,
  scaleCheckRef,
}: {
  result: ScoreResult;
  input: TailorInput;
  scoresDate: string;
  presetMatches: Record<string, PresetMatch>;
  scaleCheckRef: ScaleCheckReference | null;
}) {
  const headline = result.ten_year_deficit_impact;
  // The same policy as a preset, scored to the same figure: show that preset's published score.
  const candidate = presetMatches[matchingPreset(input) ?? ""];
  const match =
    candidate && Math.abs(candidate.tenYear - headline) <= 0.005 * Math.max(1, Math.abs(candidate.tenYear)) ? candidate : null;
  const modelResult = match ? { ...result, credibility: match.credibility ?? result.credibility } : result;
  const modelIdentity = estimateIdentity(modelResult, "model");
  const dyn = result.dynamic_adjusted_impact;
  const name = describe(input);
  return (
    <section className="tailorresult">
      <span className="eyebrow">
        {result.budget_window} · CBO {result.baseline_vintage} baseline
      </span>
      <h2>{name}</h2>
      <div className="headline">
        <div className="stage">
          <span className="q">Ten-year deficit effect, conventional</span>
          <span className={`v ${headline > 0 ? "adds" : "reduces"}`}>{money(headline)}</span>
          <EstimateTag identity={modelIdentity} />
          <span className="q">
            {capitalized(direction(headline))}
            {yearlySize(result)}
          </span>
        </div>
        <div className="stage">
          <span className="q">With economic feedback and interest on the debt</span>
          <span className="v">{dyn === null ? "Not available" : money(dyn)}</span>
          <EstimateTag identity={estimateIdentity(result, "model-dynamic")} />
          <span className="q">{result.dynamic_model ?? result.error_message ?? ""}</span>
        </div>
      </div>
      <ScaleCheck
        tenYearBillions={headline}
        reference={scaleCheckRef}
        target={TAILOR_NODE_MAP[input.kind]}
        quiet={quietYears(result.year_by_year)}
        presetId={match?.id ?? null}
        linkLabel={match ? "See it in the budget" : "Explore the federal budget"}
      />
      {match ? null : (
        <p className="note">
          The budget page can draw proposals from Explore, but not a run of your own, so that link opens the budget
          without it.
        </p>
      )}
      {match ? (
        <p className="note">
          This is the same policy as <a href={`/explore/${match.id}`}>{match.name}</a> on Explore
          {match.published ? ", so its published score applies" : ""}.
        </p>
      ) : null}
      <Checked
        cred={match?.credibility ?? result.credibility}
        point={headline}
        window={result.budget_window}
        baseline={result.baseline_vintage}
        published={match?.published ?? null}
      />
      <section className="chart">
        <div className="head">
          <h2>Year by year</h2>
          <EstimateTag identity={modelIdentity} />
        </div>
        <YearChart
          rows={result.year_by_year.map((row) => ({ year: row.year, value: row.final_effect }))}
          label={`Annual deficit effect of ${name}, ${result.budget_window}`}
        />
        <YearTable c={result} d={result} />
      </section>
      <ShareLink query={toQuery(input)} scoresDate={scoresDate} />
    </section>
  );
}

/**
 * ", about $27.7B a year from FY2026 to FY2028": the size of a year in which the
 * change applies, unsigned because the headline already says which way it goes.
 */
function yearlySize(result: ScoreResult): string {
  const active = activeYears(result.year_by_year);
  if (!active) return "";
  const years = active.last - active.first + 1;
  if (years === 1) return `, all of it in FY${active.first}`;
  const each = money(Math.abs(result.ten_year_deficit_impact) / years).replace("+", "");
  return `, about ${each} a year${years < result.year_by_year.length ? ` from FY${active.first} to FY${active.last}` : ""}`;
}

function ShareLink({ query, scoresDate }: { query: string; scoresDate: string }) {
  const [copied, setCopied] = useState(false);
  const href = withVersion(`/tailor?${query}`, scoresDate);
  return (
    <div className="buttons">
      <button
        type="button"
        className="quiet"
        onClick={() => {
          const link = `${window.location.origin}${href}`;
          navigator.clipboard?.writeText(link).then(
            () => setCopied(true),
            () => setCopied(false),
          );
        }}
      >
        {copied ? "Link copied" : "Copy a link to this result"}
      </button>
      <a className="note" href={href}>
        Permanent link
      </a>
    </div>
  );
}

function AssignmentLink({ query, vintage }: { query: string; vintage: string }) {
  const [link, setLink] = useState("");
  const [copied, setCopied] = useState(false);
  return (
    <div className="frozen">
      <p>
        <b>For instructors.</b> A frozen link opens this policy with every input locked, scored on the {vintage} baseline. If the site
        later moves to a new baseline, the link refuses to score rather than show different numbers.
      </p>
      <div className="buttons">
        <button
          type="button"
          onClick={() => {
            setLink(`${window.location.origin}${window.location.pathname}?${frozenQuery(query, vintage)}`);
            setCopied(false);
          }}
        >
          Make an assignment link
        </button>
        {link ? (
          <button
            type="button"
            className="quiet"
            onClick={() => {
              navigator.clipboard?.writeText(link).then(
                () => setCopied(true),
                () => setCopied(false),
              );
            }}
          >
            {copied ? "Copied" : "Copy"}
          </button>
        ) : null}
      </div>
      {link ? <input className="linkbox" type="text" readOnly value={link} aria-label="Assignment link" onFocus={(e) => e.currentTarget.select()} /> : null}
    </div>
  );
}
