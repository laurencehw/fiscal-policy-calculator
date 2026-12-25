"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  closedYearProjectionNote,
  presetPickerGroups,
  buildActualComparison,
  buildActualSankey,
  buildYearSankey,
  computeOverlay,
  currentLawOverlays,
  projectionBasisLabel,
  type BudgetAnatomyFile,
  type BudgetBasis,
  type BudgetFundView,
  type BudgetUnit,
  type OverlayResult,
  type PresetOverlayInput,
} from "@/lib/anatomy";
import {
  buildBudgetQuery,
  parseBudgetParams,
  type BudgetUrlState,
  type BudgetView,
} from "@/lib/budgetUrl";
import { money } from "@/lib/format";
import { budgetOverlapNote, type BudgetPairOverlap } from "@/lib/budgetLink";
import { buildCompositionRibbons } from "@/lib/ribbons";
import { buildDebtHoldersModel, formatIsoDate } from "@/lib/debtHolders";
import { buildTaxExpendituresModel } from "@/lib/taxExpenditures";
import { buildTrustFundsSplitModel, resolveTrustFundsCoverage } from "@/lib/trustFunds";
import { buildDebtWaterfall } from "@/lib/waterfall";
import { BudgetSankey } from "./BudgetSankey";
import { CompositionRibbons } from "./CompositionRibbons";
import { DebtHolders } from "./DebtHolders";
import { DebtWaterfall } from "./DebtWaterfall";
import { TaxExpendituresChart } from "./TaxExpendituresChart";
import { TrustFundsSplit } from "./TrustFundsSplit";

export function BudgetPageClient({
  data,
  presetOverlays,
  pairOverlaps = [],
}: {
  data: BudgetAnatomyFile;
  presetOverlays: Record<string, PresetOverlayInput>;
  /** Measured pair overlaps from package-joint.json. */
  pairOverlaps?: BudgetPairOverlap[];
}) {
  const searchParams = useSearchParams();
  const searchString = searchParams.toString();

  const knownPresetIds = useMemo(
    () => new Set(Object.keys(presetOverlays)),
    [presetOverlays],
  );

  const [urlState, setUrlState] = useState<BudgetUrlState>(() =>
    parseBudgetParams(searchParams, data, { knownPresets: knownPresetIds }),
  );

  const initialViewRef = useRef<BudgetView | null>(urlState.view);
  const prevSearchRef = useRef<string>(searchString);
  const lastWrittenQueryRef = useRef<string | null>(null);

  // On initial load, scroll the requested section anchor into view if present.
  useEffect(() => {
    const target = initialViewRef.current;
    if (!target) return;
    const el = document.getElementById(target);
    if (el) {
      el.scrollIntoView({ behavior: "auto", block: "start" });
    }
  }, []);

  // Keep local state in sync when external navigation changes the query string.
  useEffect(() => {
    if (searchString === prevSearchRef.current) return;
    prevSearchRef.current = searchString;
    // Compare normalized query strings so unencoded commas in ?preset=a,b match useSearchParams().
    if (typeof window !== "undefined") {
      const windowParams = new URLSearchParams(window.location.search).toString();
      if (searchString !== windowParams) {
        return;
      }
    }
    if (lastWrittenQueryRef.current !== null) {
      const lastWrittenParams = new URLSearchParams(lastWrittenQueryRef.current).toString();
      if (searchString === lastWrittenParams) {
        return;
      }
    }
    lastWrittenQueryRef.current = null;
    const next = parseBudgetParams(searchString, data, { knownPresets: knownPresetIds });
    setUrlState(next);
    if (next.view) {
      const el = document.getElementById(next.view);
      if (el) {
        el.scrollIntoView({ behavior: "auto", block: "start" });
      }
    }
  }, [searchString, data, knownPresetIds]);

  const actualByYear = useMemo(
    () => new Map((data.actuals ?? []).map((item) => [item.year, item])),
    [data.actuals],
  );

  const trustFundsByYear = useMemo(
    () => new Map((data.trust_funds?.years ?? []).map((item) => [item.year, item])),
    [data.trust_funds],
  );

  function commitUrlState(next: BudgetUrlState) {
    const targetYear = next.fy ?? data.first_projected_year;
    const normalized: BudgetUrlState = {
      ...next,
      basis: actualByYear.has(targetYear) ? next.basis : null,
      fund: trustFundsByYear.has(targetYear) ? next.fund : null,
    };
    setUrlState(normalized);
    if (typeof window !== "undefined") {
      const query = buildBudgetQuery(normalized);
      lastWrittenQueryRef.current = query;
      const nextUrl = `${window.location.pathname}${query}`;
      if (nextUrl !== `${window.location.pathname}${window.location.search}`) {
        window.history.replaceState(null, "", nextUrl);
      }
    }
  }

  const activeYear = urlState.fy ?? data.first_projected_year;
  // When unit= is absent from the URL, each chart keeps its own default.
  const sankeyUnit: BudgetUnit = urlState.unit ?? "dollars";
  const waterfallUnit: BudgetUnit = urlState.unit ?? "pct_gdp";
  const ribbonsUnit: BudgetUnit = urlState.unit ?? "pct_gdp";

  const yearMap = useMemo(
    () => new Map(data.years.map((row) => [row.year, row])),
    [data.years],
  );

  const activeRow =
    yearMap.get(activeYear) ?? yearMap.get(data.first_projected_year) ?? data.years[0];
  const activeActual = actualByYear.get(activeRow.year) ?? null;
  const activeBasis: BudgetBasis =
    activeActual && urlState.basis === "actual" ? "actual" : "baseline";
  const trustFundsCoverage = useMemo(
    () => resolveTrustFundsCoverage(data.trust_funds, activeRow.year),
    [data.trust_funds, activeRow.year],
  );
  const activeFund: BudgetFundView =
    trustFundsCoverage.available && urlState.fund === "split" ? "split" : "unified";
  const pickerGroups = useMemo(
    () => presetPickerGroups(Object.values(presetOverlays).map((item) => ({ id: item.id, name: item.name }))),
    [presetOverlays],
  );
  const projectionLabel = useMemo(
    () => projectionBasisLabel(data.source.vintage_label),
    [data.source.vintage_label],
  );

  const model = useMemo(
    () =>
      activeBasis === "actual" && activeActual
        ? buildActualSankey(activeRow, activeActual)
        : buildYearSankey(activeRow),
    [activeRow, activeActual, activeBasis],
  );

  const trustFundsModel = useMemo(
    () =>
      activeFund === "split" && data.trust_funds && trustFundsCoverage.yearRecord
        ? buildTrustFundsSplitModel({
            trustFunds: data.trust_funds,
            yearRecord: trustFundsCoverage.yearRecord,
            sankeyRow: activeRow,
            sankeyBasis: activeBasis,
            sankeyActual: activeActual,
            vintageLabel: data.source.vintage_label,
          })
        : null,
    [
      activeFund,
      data.trust_funds,
      trustFundsCoverage.yearRecord,
      activeRow,
      activeBasis,
      activeActual,
      data.source.vintage_label,
    ],
  );

  const comparison = useMemo(
    () =>
      activeBasis === "actual" && activeActual
        ? buildActualComparison(activeRow, activeActual, data.source.vintage_label)
        : null,
    [activeRow, activeActual, activeBasis, data.source.vintage_label],
  );

  // Read against current law (review task 01): a preset scored against pre-2025 law
  // never brings its old path into the Sankey or the debt waterfall.
  const lawResolved = useMemo(
    () => currentLawOverlays(urlState.presets, presetOverlays),
    [urlState.presets, presetOverlays],
  );
  const activePresets: PresetOverlayInput[] = lawResolved.presets;
  const overlapNote = useMemo(
    () =>
      budgetOverlapNote(
        activePresets.map((p) => p.id),
        pairOverlaps,
        Object.fromEntries(activePresets.map((p) => [p.id, p.years.reduce((sum, y) => sum + y.effect, 0)])),
        Object.fromEntries(activePresets.map((p) => [p.id, p.name])),
        money,
      ),
    [activePresets, pairOverlaps],
  );

  const overlay: OverlayResult = useMemo(
    () =>
      activeBasis === "actual"
        ? { status: "none" }
        : computeOverlay(model, activePresets, sankeyUnit),
    [activeBasis, model, activePresets, sankeyUnit],
  );

  const waterfallModel = useMemo(
    () => buildDebtWaterfall(data, waterfallUnit, activePresets),
    [data, waterfallUnit, activePresets],
  );

  const ribbonsModel = useMemo(
    () => buildCompositionRibbons(data, ribbonsUnit),
    [data, ribbonsUnit],
  );

  const debtHoldersModel = useMemo(
    () => (data.debt ? buildDebtHoldersModel(data.debt) : null),
    [data.debt],
  );

  const presetNames = useMemo(
    () => Object.fromEntries(Object.values(presetOverlays).map((item) => [item.id, item.name])),
    [presetOverlays],
  );

  const taxExpendituresModel = useMemo(
    () =>
      data.tax_expenditures
        ? buildTaxExpendituresModel(data.tax_expenditures, presetNames)
        : null,
    [data.tax_expenditures, presetNames],
  );

  function selectYear(rawYear: number) {
    const clamped = Math.min(data.last_year, Math.max(data.first_year, Math.round(rawYear)));
    commitUrlState({
      ...urlState,
      fy: clamped,
      view: "sankey",
      basis: activeActual && actualByYear.has(clamped) ? urlState.basis : null,
      fund: trustFundsByYear.has(clamped) ? urlState.fund : null,
    });
  }

  function stepYear(delta: number) {
    selectYear(activeYear + delta);
  }

  function selectBasis(nextBasis: BudgetBasis) {
    if (!activeActual) return;
    if (activeBasis === nextBasis && urlState.basis === nextBasis) {
      return;
    }
    commitUrlState({
      ...urlState,
      basis: nextBasis,
      view: "sankey",
    });
  }

  function selectFund(nextFund: BudgetFundView) {
    if (nextFund === "split" && !trustFundsCoverage.available) return;
    if (activeFund === nextFund && urlState.fund === nextFund) {
      return;
    }
    if (nextFund === "unified" && activeFund === "unified" && urlState.fund === null) {
      return;
    }
    commitUrlState({
      ...urlState,
      fund: nextFund,
      view: "sankey",
    });
  }

  function selectUnit(nextUnit: BudgetUnit, section: BudgetView, currentSectionUnit: BudgetUnit) {
    if (currentSectionUnit === nextUnit && urlState.unit === nextUnit) {
      return;
    }
    if (currentSectionUnit === nextUnit && urlState.unit === null) {
      return;
    }
    commitUrlState({
      ...urlState,
      unit: nextUnit,
      view: section,
    });
  }

  function clearPreset() {
    commitUrlState({
      ...urlState,
      presets: [],
    });
  }

  const headingSuffix = model.projected ? "CBO projection" : "Actual";

  return (
    <>
      <section id="sankey" className="chart budget-section" aria-labelledby="budget-sankey-heading">
        <div className="head">
          <div className="budget-title">
            <h2 id="budget-sankey-heading">Federal budget, FY{model.year}</h2>
            <span className={model.projected ? "budget-status projected" : "budget-status"}>
              {headingSuffix}
            </span>
          </div>
          <div className="seg" role="group" aria-label="Units">
            <button
              type="button"
              aria-pressed={sankeyUnit === "pct_gdp"}
              onClick={() => selectUnit("pct_gdp", "sankey", sankeyUnit)}
            >
              Percent of GDP
            </button>
            <button
              type="button"
              aria-pressed={sankeyUnit === "dollars"}
              onClick={() => selectUnit("dollars", "sankey", sankeyUnit)}
            >
              Dollars
            </button>
          </div>
        </div>

        <div className="budget-controls">
          <div className="budget-yearnav">
            <button
              type="button"
              className="budget-step"
              onClick={() => stepYear(-1)}
              disabled={activeYear <= data.first_year}
              aria-label="Previous fiscal year"
            >
              Previous
            </button>
            <div className="budget-sliderwrap">
              <label htmlFor="budget-year-slider" className="sr-only">
                Select fiscal year
              </label>
              <input
                id="budget-year-slider"
                type="range"
                min={data.first_year}
                max={data.last_year}
                step={1}
                value={activeYear}
                onChange={(event) => selectYear(Number(event.target.value))}
              />
              <div className="budget-ticks" aria-hidden="true">
                <span>FY{data.first_year}</span>
                <span>FY{data.first_projected_year} projection starts</span>
                <span>FY{data.last_year}</span>
              </div>
            </div>
            <button
              type="button"
              className="budget-step"
              onClick={() => stepYear(1)}
              disabled={activeYear >= data.last_year}
              aria-label="Next fiscal year"
            >
              Next
            </button>
          </div>
          {activeActual || data.trust_funds ? (
            <div className="budget-toggles">
              {activeActual ? (
                <div className="budget-basis-row">
                  <span className="budget-basis-label">Basis</span>
                  <div className="seg budget-basis-seg" role="group" aria-label="Budget basis">
                    <button
                      type="button"
                      aria-pressed={activeBasis === "baseline"}
                      onClick={() => selectBasis("baseline")}
                    >
                      {projectionLabel}
                    </button>
                    <button
                      type="button"
                      aria-pressed={activeBasis === "actual"}
                      onClick={() => selectBasis("actual")}
                    >
                      {activeActual.label}
                    </button>
                  </div>
                </div>
              ) : null}
              {data.trust_funds ? (
                <div className="budget-fund-group">
                  <div className="budget-basis-row">
                    <span className="budget-basis-label">Funds</span>
                    <div className="seg budget-basis-seg" role="group" aria-label="Fund view">
                      <button
                        type="button"
                        aria-pressed={activeFund === "unified"}
                        onClick={() => selectFund("unified")}
                      >
                        Unified budget
                      </button>
                      <button
                        type="button"
                        aria-pressed={activeFund === "split"}
                        disabled={!trustFundsCoverage.available}
                        onClick={() => selectFund("split")}
                      >
                        Trust funds and federal funds
                      </button>
                    </div>
                  </div>
                  {trustFundsCoverage.disabledMessage ? (
                    <p className="note budget-fund-note">{trustFundsCoverage.disabledMessage}</p>
                  ) : null}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>

        <div className="budget-picker">
          <label htmlFor="budget-preset-picker">Draw a proposal on this budget</label>
          <select
            id="budget-preset-picker"
            value={urlState.presets.length === 1 ? urlState.presets[0] : urlState.presets.length > 1 ? "__several" : ""}
            onChange={(event) => {
              const value = event.target.value;
              if (value === "__several") return;
              commitUrlState({ ...urlState, presets: value ? [value] : [] });
            }}
          >
            <option value="">None</option>
            {urlState.presets.length > 1 ? (
              <option value="__several">{`${urlState.presets.length} proposals (from the link)`}</option>
            ) : null}
            {pickerGroups.map((group) => (
              <optgroup key={group.label} label={group.label}>
                {group.options.map((option) => (
                  <option key={option.id} value={option.id}>
                    {option.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          <p className="note budget-picker-note">
            Or open <Link href="/build">Build</Link> and use &ldquo;See it in the budget&rdquo; to draw a whole package. Related
            tools: <Link href="/social-security">Social Security options</Link>, <Link href="/tailor">your own tax rate
            change</Link>, <Link href="/explore">every proposal</Link>.
          </p>
        </div>

        {activeBasis === "baseline" && activeActual ? (
          <p className="note budget-closed-note">{closedYearProjectionNote(activeActual, projectionLabel)}</p>
        ) : null}

        {lawResolved.notes.length ? (
          <div className="budget-overlay budget-overlay-law" role="status">
            {lawResolved.notes.map((n) => (
              <p className="note" key={n}>
                {n}
              </p>
            ))}
          </div>
        ) : null}

        {activeBasis === "actual" && activePresets.length > 0 ? (
          <div className="budget-overlay" role="status" aria-live="polite">
            <p className="sentence budget-overlay-text">
              {activePresets.length === 1
                ? `The overlay for ${activePresets[0].name} is drawn on the ${projectionLabel}.`
                : `The overlay for these ${activePresets.length} proposals is drawn on the ${projectionLabel}.`}
            </p>
            <div className="budget-overlay-actions">
              <button type="button" className="linkish" onClick={() => selectBasis("baseline")}>
                Switch to {projectionLabel}
              </button>
              {activePresets.length === 1 ? (
                <Link href={`/explore/${activePresets[0].id}`}>Open proposal page</Link>
              ) : null}
              <button type="button" className="linkish" onClick={clearPreset}>
                Clear overlay
              </button>
            </div>
          </div>
        ) : overlay.status !== "none" ? (
          <div className="budget-overlay" role="status" aria-live="polite">
            <p className="sentence budget-overlay-text">{overlay.message}</p>
            {overlapNote ? <p className="note warn budget-overlay-overlap">{overlapNote}</p> : null}
            {overlay.status === "active" && overlay.packageNote ? (
              <p className="note budget-overlay-packagenote">{overlay.packageNote}</p>
            ) : null}
            {overlay.items.length === 1 ? (
              <p className="note budget-overlay-evidence">
                <span
                  className={
                    overlay.status === "active" && overlay.nodeBands.length > 0
                      ? `overlay-swatch ${overlay.items[0].style}`
                      : "overlay-swatch none"
                  }
                  aria-hidden="true"
                />
                <span>
                  {overlay.items[0].evidenceSentence}
                  {overlay.status === "active" && overlay.nodeBands.length > 0
                    ? ` Shown with a ${overlay.items[0].stylePhrase}.`
                    : ""}
                </span>
              </p>
            ) : (
              <ul className="budget-overlay-list">
                {overlay.items.map((item) => {
                  const hasBand =
                    item.inWindow && item.effect !== null && Math.abs(item.effect) >= 0.05;
                  return (
                    <li key={item.id}>
                      <span
                        className={hasBand ? `overlay-swatch ${item.style}` : "overlay-swatch none"}
                        aria-hidden="true"
                      />
                      <span className="budget-overlay-itembody">
                        <Link href={`/explore/${item.id}`}>{item.name}</Link>
                        {item.inWindow && item.effectText ? (
                          <span className="budget-overlay-itemval"> ({item.effectText})</span>
                        ) : null}
                        {item.outsideWindowNote ? (
                          <span className="budget-overlay-itemstatus">
                            : {item.outsideWindowNote}.
                          </span>
                        ) : (
                          ":"
                        )}{" "}
                        <span>{item.evidenceSentence}</span>
                        {hasBand ? (
                          <span className="budget-overlay-itemstyle"> ({item.stylePhrase})</span>
                        ) : null}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
            <div className="budget-overlay-actions">
              {overlay.items.length === 1 ? (
                <Link href={`/explore/${overlay.presetId}`}>Open proposal page</Link>
              ) : null}
              <button type="button" className="linkish" onClick={clearPreset}>
                Clear overlay
              </button>
            </div>
          </div>
        ) : null}

        <BudgetSankey model={model} unit={sankeyUnit} overlay={overlay} comparison={comparison} />

        {trustFundsModel ? <TrustFundsSplit model={trustFundsModel} /> : null}

        {activeBasis === "actual" && activeActual ? (
          <div className="budget-notes">
            <p className="note">
              Shares are percentages of net outlays. Monthly Treasury Statement outlays are reported net of offsetting
              receipts, so no offsetting receipts node or mandatory and discretionary group brackets appear on this
              basis.
            </p>
            <p className="note">
              Percent-of-GDP figures divide Treasury actual flows by CBO&apos;s projected nominal GDP for FY
              {model.year} ({data.source.vintage_label}).
            </p>
            <p className="note">
              Source: {activeActual.source.publisher} (record date {formatIsoDate(activeActual.source.record_date)}). Baseline
              comparison and GDP: {data.source.publisher} ({data.source.vintage_label}).
            </p>
          </div>
        ) : (
          <div className="budget-notes">
            <p className="note">
              {model.isSurplus
                ? "Shares are percentages of the right-hand total (gross outlays plus the surplus, before subtracting offsetting receipts on the left)."
                : "Shares are percentages of the right-hand total (gross outlays before subtracting offsetting receipts, which appear on the left)."}
            </p>
            <p className="note">
              Offsetting receipts are mostly Medicare premiums; CBO nets them against mandatory spending. Other mandatory
              includes health programs other than Medicare and Medicaid.
              {model.hasRepaymentInflow
                ? ` In FY${model.year}, net repayments exceeded other mandatory outlays, so that line appears on the left as an inflow.`
                : ""}
            </p>
            <p className="note">
              Source: {data.source.publisher} ({data.source.vintage_label}). {data.source.gdp_note}
            </p>
          </div>
        )}
      </section>

      <section id="debt" className="chart budget-section" aria-labelledby="budget-waterfall-heading">
        <div className="head">
          <div className="budget-title">
            <h2 id="budget-waterfall-heading">Ten years of debt</h2>
            <span className="budget-status projected">CBO projection</span>
          </div>
          <div className="seg" role="group" aria-label="Debt waterfall units">
            <button
              type="button"
              aria-pressed={waterfallUnit === "pct_gdp"}
              onClick={() => selectUnit("pct_gdp", "debt", waterfallUnit)}
            >
              Percent of GDP
            </button>
            <button
              type="button"
              aria-pressed={waterfallUnit === "dollars"}
              onClick={() => selectUnit("dollars", "debt", waterfallUnit)}
            >
              Dollars
            </button>
          </div>
        </div>

        <p className="sentence">
          This chart bridges federal debt held by the public from the end of FY{waterfallModel.startStockYear} to the end
          of FY{waterfallModel.windowEndYear} across the ten-year scoring window ({waterfallModel.windowLabel}). The
          solid columns at each end are stocks of debt on a single date, and the floating steps between them are ten years
          of cumulative flows.
        </p>

        {waterfallModel.overlay.status !== "none" ? (
          <div className="budget-overlay" role="status" aria-live="polite">
            <p className="sentence budget-overlay-text">{waterfallModel.overlay.message}</p>
            {overlapNote ? <p className="note warn budget-overlay-overlap">{overlapNote}</p> : null}
            {waterfallModel.overlay.outsideWindowPresets.length > 0 &&
            waterfallModel.overlay.presetIds.length > 1 ? (
              <ul className="budget-overlay-list">
                {waterfallModel.overlay.outsideWindowPresets.map((item) => (
                  <li key={`wf-out-${item.id}`}>
                    <span className="overlay-swatch none" aria-hidden="true" />
                    <span className="budget-overlay-itembody">
                      <Link href={`/explore/${item.id}`}>{item.name}</Link>
                      <span className="budget-overlay-itemstatus">: {item.note}.</span>
                    </span>
                  </li>
                ))}
              </ul>
            ) : null}
            <div className="budget-overlay-actions">
              {waterfallModel.overlay.presetIds.length === 1 ? (
                <Link href={`/explore/${waterfallModel.overlay.presetId}`}>Open proposal page</Link>
              ) : null}
              <button type="button" className="linkish" onClick={clearPreset}>
                Clear overlay
              </button>
            </div>
          </div>
        ) : null}

        <DebtWaterfall model={waterfallModel} />

        <div className="budget-notes">
          <p className="note">
            {waterfallUnit === "pct_gdp"
              ? `Start and end columns are debt held by the public at fiscal year end (stocks). Each step sums ten annual ratios to that year's GDP across ${waterfallModel.windowLabel}, and growth in GDP is the annual dilution term from rising nominal GDP.`
              : `Start and end columns are debt held by the public at fiscal year end (stocks). Each step sums ten annual flows across ${waterfallModel.windowLabel}: primary deficits (deficits minus net interest), net interest, and other means of financing.`}
          </p>
          <p className="note">
            Source: {data.source.publisher} ({data.source.vintage_label}). {data.source.gdp_note}
          </p>
        </div>
      </section>

      {debtHoldersModel ? (
        <section
          id="holders"
          className="chart budget-section"
          aria-labelledby="budget-holders-heading"
        >
          <div className="head">
            <div className="budget-title">
              <h2 id="budget-holders-heading">Who holds the debt</h2>
              <span className="budget-status">Dated stocks</span>
            </div>
          </div>

          <DebtHolders model={debtHoldersModel} />
        </section>
      ) : null}

      <section id="over-time" className="chart budget-section" aria-labelledby="budget-ribbons-heading">
        <div className="head">
          <div className="budget-title">
            <h2 id="budget-ribbons-heading">The budget over time</h2>
            <span className="budget-status">Per year</span>
          </div>
          <div className="seg" role="group" aria-label="Budget over time units">
            <button
              type="button"
              aria-pressed={ribbonsUnit === "pct_gdp"}
              onClick={() => selectUnit("pct_gdp", "over-time", ribbonsUnit)}
            >
              Percent of GDP
            </button>
            <button
              type="button"
              aria-pressed={ribbonsUnit === "dollars"}
              onClick={() => selectUnit("dollars", "over-time", ribbonsUnit)}
            >
              Dollars
            </button>
          </div>
        </div>

        <p className="sentence">
          Federal revenue and spending have moved differently from FY{data.first_year} through FY{data.last_year}. Each
          panel stacks annual flows from the bottom up, with a dashed vertical line where the {data.source.vintage_label}{" "}
          projection begins in FY{data.first_projected_year}.
        </p>

        <CompositionRibbons model={ribbonsModel} />

        <div className="budget-notes">
          <p className="note">
            {ribbonsUnit === "pct_gdp"
              ? "Both panels share one percent-of-GDP scale so total revenue and total outlays can be compared by eye."
              : "In nominal dollars, each panel uses its own vertical scale so the revenue bands remain readable alongside larger outlays."}
          </p>
          <p className="note">
            Source: {data.source.publisher} ({data.source.vintage_label}). {data.source.gdp_note}
          </p>
        </div>
      </section>

      {taxExpendituresModel ? (
        <section
          id="tax-expenditures"
          className="chart budget-section"
          aria-labelledby="budget-te-heading"
        >
          <div className="head">
            <div className="budget-title">
              <h2 id="budget-te-heading">Spending through the tax code</h2>
              <span className="budget-status">Per year, FY{taxExpendituresModel.year}</span>
            </div>
          </div>

          <p className="sentence">
            Federal policy also works through tax preferences in the income tax code, called tax
            expenditures. These paired bars compare FY{taxExpendituresModel.outlaysYear} direct
            outlays (Treasury MTS actuals, per year) with the plain sum of FY
            {taxExpendituresModel.year} income tax expenditure estimates from Treasury&apos;s Office
            of Tax Analysis, grouped by budget function on one dollar scale.
          </p>

          <TaxExpendituresChart model={taxExpendituresModel} />
        </section>
      ) : null}
    </>
  );
}
