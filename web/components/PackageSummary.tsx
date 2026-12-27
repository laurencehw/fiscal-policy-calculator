"use client";
// Build's summary panel, drawn entirely from the selected estimate (outside
// review, 12 Dec 2026, task 02): the headline, its eyebrow, the bars, the target
// and the scale check all read one record, so nothing on the panel can quietly
// switch to the other method's total. The other total sits below, named as such,
// and the reader can switch to it on purpose. Sticky beside the list on a wide
// screen, and a bottom sheet on a phone. The sheet has to leave room to tick
// policies, so closed it holds the total, its direction, what it leaves out and
// any opposite-sign warning, and everything marked `sheetonly` opens on demand.
import { forwardRef, useState } from "react";
import { EstimateTag } from "@/components/EstimateTag";
import { ScaleCheck } from "@/components/budget/ScaleCheck";
import { buildPackageBudgetLink } from "@/lib/budgetLink";
import { money } from "@/lib/format";
import type { EstimateIdentity } from "@/lib/identity";
import { towardTarget } from "@/lib/package";
import { basisEyebrow, basisName, directionSentence, criticalNotes, estimateNotes, type Basis, type PackageEstimate } from "@/lib/packageEstimate";
import type { PackageSolvency } from "@/lib/socialSecurity";
import type { ScaleCheckReference } from "@/lib/scaleCheck";

export type SummaryTarget = { name: string; gapBillions: number; pctGdp: number };

type Props = {
  estimate: PackageEstimate;
  /** The tag for the list-price sum, shown beside it whichever total leads. */
  packageIdentity: EstimateIdentity;
  /** The tag for the calculator total. */
  calculatorIdentity?: EstimateIdentity | null;
  onBasis: (basis: Basis) => void;
  /** Said once when an old link would have led with the other total. */
  migration?: string | null;
  target: SummaryTarget | null;
  notice: string | null;
  canUndo: boolean;
  onUndo: () => void;
  onClear: () => void;
  /** How the ticked policies interact, one sentence per finding; empty under two policies. */
  interactions?: string[];
  /** What the package does to the Social Security trust funds; null when nothing touches them. */
  solvency?: PackageSolvency | null;
  /** Which tiers the calculator's scored rows sit in. */
  tierLine?: string | null;
  scaleCheckRef?: ScaleCheckReference | null;
  /** Build ids that have a calculator conventional year-by-year path for /budget overlays. */
  budgetOverlayIds?: string[];
};

const signClass = (v: number) => (v > 0 ? "adds" : v < 0 ? "reduces" : "");

export const PackageSummary = forwardRef<HTMLParagraphElement, Props>(function PackageSummary(
  {
    estimate: e,
    packageIdentity,
    calculatorIdentity = null,
    onBasis,
    migration = null,
    target,
    notice,
    canUndo,
    onUndo,
    onClear,
    interactions = [],
    solvency = null,
    tierLine = null,
    scaleCheckRef = null,
    budgetOverlayIds = [],
  },
  noticeRef,
) {
  const [open, setOpen] = useState(false);
  const items = [
    ...e.components.map((c) => ({ key: c.id, label: c.label, amount: c.amount })),
    ...e.interactions.map((o) => ({ key: `${o.a}+${o.b}`, label: "Measured overlap", amount: o.billions })),
  ];
  const scale = Math.max(1, ...items.map((r) => Math.abs(r.amount)));
  const progress = target ? towardTarget(e.value, target.gapBillions) : null;
  const budgetLink = e.counted.length > 0 ? buildPackageBudgetLink(e.counted, budgetOverlayIds) : null;
  const notes = estimateNotes(e);
  // Coverage and historical-law notes stay visible on a phone; the rest fold into the sheet. The basis
  // note folds too, because the line over the total names the basis.
  const critical = criticalNotes(e);
  // The opposite-sign sentence is the one a reader must not miss: it stays outside the collapsed notes.
  const warning = e.oppositeSign ? notes[notes.length - 1] : null;
  const rest = warning ? notes.slice(0, -1) : notes;
  const leadTag = e.basis === "calculator" ? calculatorIdentity : packageIdentity;
  const otherTag = e.basis === "calculator" ? packageIdentity : calculatorIdentity;
  const hasAny = e.selected.length > 0;
  const kept = (n: string) => critical.has(n) && n !== notes[0];
  return (
    <aside className={`buildtotal summary${open ? " open" : ""}`} aria-label="Your package" id="your-package" tabIndex={-1}>
      <div className="summarynotice" aria-live="polite">
        {notice ? (
          <p className="note" ref={noticeRef} tabIndex={-1}>
            {notice}{" "}
            {canUndo ? (
              <button type="button" className="undo" onClick={onUndo}>
                Undo
              </button>
            ) : null}
          </p>
        ) : null}
      </div>

      <div className="summarytotal">
        <div className="summaryhead">
          <span className="eyebrow">Your package · {hasAny ? basisEyebrow(e) : "nothing ticked"}</span>
          {hasAny ? (
            <>
              <p className={`fig big ${signClass(e.value)}`} aria-describedby="package-direction">
                {money(e.value)}
              </p>
              <button
                type="button"
                className="sheettoggle"
                aria-expanded={open}
                aria-controls="summary-more"
                onClick={() => setOpen((v) => !v)}
              >
                {open ? "Hide" : "Show"} details
              </button>
            </>
          ) : null}
        </div>
        <p className="sentence packagedirection" id="package-direction" role="status">
          {hasAny ? `${directionSentence(e.value)}${e.subtotal ? " (subtotal)" : ""}.` : "Tick policies to add their ten-year figures."}
        </p>
        {hasAny ? (
          <>
            {leadTag ? (
              <div className="sheetonly">
                <EstimateTag identity={leadTag} />
              </div>
            ) : null}
            {warning ? <p className="note exclusion packagewarning">{warning}</p> : null}
            {migration ? <p className="note packagemigration">{migration}</p> : null}
            {rest.map((n) => (
              <p className={kept(n) ? "note summarykeep" : "note sheetonly"} key={n}>
                {n}
              </p>
            ))}
            {tierLine && e.basis === "calculator" ? <p className="note sheetonly">{tierLine}</p> : null}
            {interactions.map((n) => (
              <p className="note exclusion sheetonly" key={n}>
                {n}
              </p>
            ))}
            {target && progress ? (
              <p className="note summarytarget">
                <span className="sheetonly">
                  &ldquo;{target.name}&rdquo; aims for a deficit of {target.pctGdp.toFixed(1)}% of GDP, which takes a
                  reduction of {money(target.gapBillions).replace("+", "")} over ten years. I measure progress on the{" "}
                  {e.basis === "calculator" ? "calculator's total" : "list prices"}.{" "}
                </span>
                {progress.remaining > 0
                  ? `${money(progress.remaining).replace("+", "")} left to find (${Math.round(progress.share * 100)}% of the way to the target).`
                  : `This package reaches the target (${Math.round(progress.share * 100)}% of the way).`}
              </p>
            ) : null}
            {e.other ? (
              <div className="secondtotal sheetonly">
                <p>
                  <span className="eyebrow">{basisName({ ...e, ...e.other })}</span>{" "}
                  <span className={`fig ${signClass(e.other.value)}`}>{money(e.other.value)}</span>
                </p>
                {otherTag ? <EstimateTag identity={otherTag} /> : null}
                <button type="button" className="linkish basisswitch" onClick={() => onBasis(e.other!.basis)}>
                  Lead with {e.other.basis === "calculator" ? "the calculator's total" : "the list prices"} instead
                </button>
              </div>
            ) : null}
            <div className="summarymore sheetonly" id="summary-more">
              <ul className="summarylist">
                {items.map((r) => (
                  <li key={r.key}>
                    <span className="summaryname">{r.label}</span>
                    <span className={`fig ${signClass(r.amount)}`}>{money(r.amount)}</span>
                    <span className="summarybar" aria-hidden="true">
                      <span
                        className={r.amount > 0 ? "adds" : "reduces"}
                        style={{
                          width: `${(Math.abs(r.amount) / scale) * 50}%`,
                          [r.amount > 0 ? "left" : "right"]: "50%",
                        }}
                      />
                    </span>
                  </li>
                ))}
                {e.excluded.map((x) => (
                  <li key={`x-${x.id}`} className="summaryexcluded">
                    <span className="summaryname">{x.label}</span>
                    <span className="fig">not scored</span>
                  </li>
                ))}
              </ul>
              <button type="button" className="clear" onClick={onClear}>
                Clear
              </button>
              <ScaleCheck tenYearBillions={e.value} reference={scaleCheckRef} target={null} compact showLink={false} />
              {budgetLink ? (
                <div className="summary-budget">
                  <a className="scale-check-link" href={budgetLink.href}>
                    See it in the budget
                  </a>
                  {e.basis === "list" ? (
                    <p className="summary-budget-note">The budget draws the calculator&apos;s year-by-year scores, not these list prices.</p>
                  ) : null}
                  {e.interactions.length ? (
                    <p className="summary-budget-note">
                      The budget adds up each policy&apos;s own yearly scores, so it leaves out the measured overlap of{" "}
                      {money(e.interactions.reduce((s, o) => s + o.billions, 0))}.
                    </p>
                  ) : null}
                  {budgetLink.note ? <p className="summary-budget-note">{budgetLink.note}</p> : null}
                </div>
              ) : null}
              {solvency ? (
                <p className="note">
                  {solvency.text} {solvency.href ? <a href={solvency.href}>See these options on the Social Security page</a> : null}
                </p>
              ) : null}
            </div>
          </>
        ) : null}
      </div>
    </aside>
  );
});
