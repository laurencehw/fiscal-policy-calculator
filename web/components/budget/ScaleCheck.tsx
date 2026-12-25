// Inline scale check under headline ten-year scores (PR 4).
// Shared server/client component: pure markup and CSS bar, no budget-anatomy.json import.

import { formatBudgetDollars, type PresetTarget } from "@/lib/anatomy";
import { buildScaleCheck, type ScaleCheckReference } from "@/lib/scaleCheck";

export type ScaleCheckProps = {
  /** Ten-year headline deficit effect in $ billions (+ adds to deficit, - reduces deficit). */
  tenYearBillions: number | null | undefined;
  /** Small reference-year object extracted on the server from budget-anatomy.json. */
  reference: ScaleCheckReference | null | undefined;
  /** Optional single budget line item changed by this policy, or "several" / null for none. */
  target?: PresetTarget | null;
  /** The years of the window in which nothing changes, in words (quietYears in lib/yearPath.ts). */
  quiet?: string;
  /** Preset id on Explore pages, linking to /budget?preset=<id>. Omit on Tailor and Build. */
  presetId?: string | null;
  /** Compact density for Build's narrow sticky summary panel. */
  compact?: boolean;
  /** Leave out the "See it in the budget" link where the page already has one (Explore's action row). */
  showLink?: boolean;
  /** The link's words; a link that cannot carry the result must not claim to show it. */
  linkLabel?: string;
};

export function ScaleCheck({
  tenYearBillions,
  reference,
  target = null,
  quiet = "",
  presetId = null,
  compact = false,
  showLink = true,
  linkLabel,
}: ScaleCheckProps) {
  if (tenYearBillions === null || tenYearBillions === undefined || !reference) {
    return null;
  }

  const model = buildScaleCheck(tenYearBillions, reference, target, quiet);
  if (!model) {
    return null;
  }

  const href = presetId ? `/budget?preset=${encodeURIComponent(presetId)}` : "/budget";

  return (
    <div className={compact ? "scale-check compact" : "scale-check"}>
      <p className="scale-check-text">{model.sentence}</p>
      {model.bar ? (
        <div className="scale-check-bar" role="img" aria-label={model.ariaLabel}>
          <span className="scale-check-rail" aria-hidden="true" />
          {model.bar.proposalWidthPct > 0 ? (
            <span
              className={`scale-check-fill ${model.tone}`}
              style={{ width: `${Math.min(100, model.bar.proposalWidthPct)}%` }}
              aria-hidden="true"
            />
          ) : null}
          {model.bar.ticks.map((tick) => {
            const pos = Math.min(100, Math.max(0, tick.positionPct));
            const edgeClass = pos >= 99 ? "edge-end" : pos <= 1 ? "edge-start" : "";
            return (
              <span
                key={tick.kind}
                className={`scale-check-tick ${tick.kind}${edgeClass ? ` ${edgeClass}` : ""}`}
                style={{ left: `${pos}%` }}
                title={`${tick.label}: ${formatBudgetDollars(tick.benchmarkBillions, { trillions: true })} a year`}
                aria-hidden="true"
              />
            );
          })}
        </div>
      ) : null}
      <div className="scale-check-foot">
        {model.bar ? (
          <span className="scale-check-ticks">
            Marks on the bar, per year in FY{model.year}:{" "}
            {model.bar.ticks
              .map(
                (tick) =>
                  `${tick.label} ${formatBudgetDollars(tick.benchmarkBillions, { trillions: true })}`,
              )
              .join(" · ")}
          </span>
        ) : null}
        {showLink ? (
          <a className="scale-check-link" href={href}>
            {linkLabel ?? (presetId ? "See it in the budget" : "Explore the federal budget")}
          </a>
        ) : null}
      </div>
    </div>
  );
}
