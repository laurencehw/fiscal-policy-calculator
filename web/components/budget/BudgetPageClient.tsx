"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  buildYearSankey,
  computeOverlay,
  type BudgetAnatomyFile,
  type BudgetUnit,
  type PresetOverlayInput,
} from "@/lib/anatomy";
import { buildDebtWaterfall } from "@/lib/waterfall";
import { BudgetSankey } from "./BudgetSankey";
import { DebtWaterfall } from "./DebtWaterfall";

export function BudgetPageClient({
  data,
  presetOverlays,
}: {
  data: BudgetAnatomyFile;
  presetOverlays: Record<string, PresetOverlayInput>;
}) {
  const searchParams = useSearchParams();
  const queryPresetId = searchParams.get("preset") ?? "";
  const [dismissedPresetId, setDismissedPresetId] = useState<string | null>(null);
  const [year, setYear] = useState<number>(data.first_projected_year);
  const [unit, setUnit] = useState<BudgetUnit>("dollars");
  const [waterfallUnit, setWaterfallUnit] = useState<BudgetUnit>("pct_gdp");

  const yearMap = useMemo(
    () => new Map(data.years.map((row) => [row.year, row])),
    [data.years],
  );

  const activeRow = yearMap.get(year) ?? yearMap.get(data.first_projected_year) ?? data.years[0];
  const model = useMemo(() => buildYearSankey(activeRow), [activeRow]);

  const activePreset =
    queryPresetId && queryPresetId !== dismissedPresetId ? (presetOverlays[queryPresetId] ?? null) : null;

  const overlay = useMemo(
    () => computeOverlay(model, activePreset, unit),
    [model, activePreset, unit],
  );

  const waterfallModel = useMemo(
    () => buildDebtWaterfall(data, waterfallUnit, activePreset),
    [data, waterfallUnit, activePreset],
  );

  function stepYear(delta: number) {
    setYear((current) => {
      const next = current + delta;
      if (next < data.first_year) return data.first_year;
      if (next > data.last_year) return data.last_year;
      return next;
    });
  }

  function clearPreset() {
    setDismissedPresetId(queryPresetId);
    if (typeof window !== "undefined") {
      window.history.replaceState(null, "", window.location.pathname);
    }
  }

  const headingSuffix = model.projected ? "CBO projection" : "Actual";

  return (
    <>
      <section className="chart budget-section" aria-labelledby="budget-sankey-heading">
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
            aria-pressed={unit === "dollars"}
            onClick={() => setUnit("dollars")}
          >
            Dollars
          </button>
          <button
            type="button"
            aria-pressed={unit === "pct_gdp"}
            onClick={() => setUnit("pct_gdp")}
          >
            Percent of GDP
          </button>
        </div>
      </div>

      <div className="budget-controls">
        <div className="budget-yearnav">
          <button
            type="button"
            className="budget-step"
            onClick={() => stepYear(-1)}
            disabled={year <= data.first_year}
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
              value={year}
              onChange={(event) => setYear(Number(event.target.value))}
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
            disabled={year >= data.last_year}
            aria-label="Next fiscal year"
          >
            Next
          </button>
        </div>
      </div>

      {overlay.status !== "none" ? (
        <div className="budget-overlay" role="status" aria-live="polite">
          <p className="sentence budget-overlay-text">{overlay.message}</p>
          <div className="budget-overlay-actions">
            <Link href={`/explore/${overlay.presetId}`}>Open proposal page</Link>
            <button type="button" className="linkish" onClick={clearPreset}>
              Clear overlay
            </button>
          </div>
        </div>
      ) : null}

      <BudgetSankey model={model} unit={unit} overlay={overlay} />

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
    </section>

    <section className="chart budget-section" aria-labelledby="budget-waterfall-heading">
      <div className="head">
        <div className="budget-title">
          <h2 id="budget-waterfall-heading">Ten years of debt</h2>
          <span className="budget-status projected">CBO projection</span>
        </div>
        <div className="seg" role="group" aria-label="Debt waterfall units">
          <button
            type="button"
            aria-pressed={waterfallUnit === "pct_gdp"}
            onClick={() => setWaterfallUnit("pct_gdp")}
          >
            Percent of GDP
          </button>
          <button
            type="button"
            aria-pressed={waterfallUnit === "dollars"}
            onClick={() => setWaterfallUnit("dollars")}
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
          <div className="budget-overlay-actions">
            <Link href={`/explore/${waterfallModel.overlay.presetId}`}>Open proposal page</Link>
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
    </>
  );
}
