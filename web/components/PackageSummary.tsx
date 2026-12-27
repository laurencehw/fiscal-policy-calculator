"use client";
// Build's summary panel, drawn entirely from the selected estimate (outside
// review, 12 Dec 2026, task 02): the headline, its eyebrow, the bars, the target
// and the scale check all read one record, so nothing on the panel can quietly
// switch to the other method's total. The other total sits below, named as such,
// and the reader can switch to it on purpose. The policies come next, each with a
// button that takes it out, and the longer notes on how they interact come last.
// Sticky beside the list on a wide screen, and a bottom sheet on a phone. The
// sheet has to leave room to tick policies, so closed it holds the total, its
// direction, what it leaves out and any opposite-sign warning, and everything
// marked `sheetonly` opens on demand.
import { forwardRef, useEffect, useRef, useState } from "react";
import { EstimateTag } from "@/components/EstimateTag";
import { ScaleCheck } from "@/components/budget/ScaleCheck";
import { buildPackageBudgetLink } from "@/lib/budgetLink";
import { money } from "@/lib/format";
import type { EstimateIdentity } from "@/lib/identity";
import { towardTarget } from "@/lib/package";
import { basisName, basisWords, coverageWords, directionSentence, criticalNotes, estimateNotes, totalKind, type Basis, type PackageEstimate } from "@/lib/packageEstimate";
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
  /** Take one policy out of the package. */
  onRemove: (id: string) => void;
  /** Ticked policies that current law keeps out of the total, with what stands in place of their figure. */
  aside?: { id: string; label: string; figure: string }[];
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

/** One line of the package: a policy or a measured overlap with its amount, or a ticked policy the total leaves out. */
type PackageLine = {
  key: string;
  label: string;
  /** Billions of dollars, deficit convention. Missing where the total leaves the policy out. */
  amount?: number;
  /** What stands in place of the amount. */
  figure?: string;
  /** The policy to take out; an overlap goes when one of its two policies does. */
  id?: string;
};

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
    onRemove,
    aside = [],
    interactions = [],
    solvency = null,
    tierLine = null,
    scaleCheckRef = null,
    budgetOverlayIds = [],
  },
  noticeRef,
) {
  const [open, setOpen] = useState(false);
  const panel = useRef<HTMLElement>(null);
  const items: PackageLine[] = [
    ...e.components.map((c) => ({ key: c.id, id: c.id, label: c.label, amount: c.amount })),
    ...e.interactions.map((o) => ({ key: `${o.a}+${o.b}`, label: "Measured overlap", amount: o.billions })),
    ...e.excluded.map((x) => ({ key: x.id, id: x.id, label: x.label, figure: "not scored" })),
    ...aside.map((x) => ({ key: x.id, id: x.id, label: x.label, figure: x.figure })),
  ];
  const scale = Math.max(1, ...items.map((r) => Math.abs(r.amount ?? 0)));
  const progress = target ? towardTarget(e.value, target.gapBillions) : null;
  const budgetLink = e.counted.length > 0 ? buildPackageBudgetLink(e.counted, budgetOverlayIds) : null;
  const notes = estimateNotes(e);
  // Coverage and historical-law notes stay visible on a phone; the rest fold into the sheet. The basis
  // note folds too, because the line over the total names the basis.
  const critical = criticalNotes(e);
  // The opposite-sign sentence is the one a reader must not miss: it stays outside the collapsed notes.
  const warning = e.oppositeSign ? notes[notes.length - 1] : null;
  const rest = warning ? notes.slice(0, -1) : notes;
  // What the total is and what it leaves out stand beside it. Where the list prices come from waits below.
  const beside = rest.filter((n) => critical.has(n));
  const below = rest.filter((n) => !critical.has(n));
  const leadTag = e.basis === "calculator" ? calculatorIdentity : packageIdentity;
  const otherTag = e.basis === "calculator" ? packageIdentity : calculatorIdentity;
  const hasAny = e.selected.length > 0;
  // A package of archived policies alone has no figures to describe: it adds $0, or it has no total, and then
  // the sentence under the total has said it for every policy.
  const total = totalKind(e);
  const figures = hasAny && total === "figures";

  // The sheet closes with its last policy, so the next tick doesn't open it over the list.
  useEffect(() => {
    if (!hasAny) setOpen(false);
  }, [hasAny]);

  /** The button goes with its line, so the keyboard moves to the next one, or to the panel after the last. */
  function takeOut(id: string, button: HTMLElement) {
    const line = button.closest("li");
    const next = (line?.nextElementSibling ?? line?.previousElementSibling)?.querySelector("button");
    onRemove(id);
    (next ?? panel.current)?.focus({ preventScroll: true });
  }

  return (
    <aside
      className={`buildtotal summary${open ? " open" : ""}`}
      aria-label="Your package"
      id="your-package"
      tabIndex={-1}
      ref={panel}
    >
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
          <span className="eyebrow">
            {/* On a wide screen the tag under the total names the basis. A closed sheet has no room for the tag. */}
            Your package{" · "}
            {figures ? <span className="basis">{basisWords(e)} · </span> : null}
            {figures ? coverageWords(e) : hasAny ? `${items.length} ${items.length === 1 ? "policy" : "policies"}` : "nothing ticked"}
          </span>
          {hasAny ? (
            <>
              <p className={`fig big ${signClass(e.value)}`} aria-describedby="package-direction">
                {figures ? money(e.value) : total === "nothing" ? "$0" : "No total"}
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
          {!hasAny
            ? "Tick policies to add their ten-year figures."
            : total === "none"
              ? `${items.length === 1 ? "This policy has no" : "None of these policies has a"} score on current law.`
              : `${directionSentence(e.value)}${e.subtotal ? " (subtotal)" : ""}.`}
        </p>
        {hasAny ? (
          <>
            {figures && leadTag ? (
              <div className="sheetonly">
                <EstimateTag identity={leadTag} />
              </div>
            ) : null}
            {warning ? <p className="note exclusion packagewarning">{warning}</p> : null}
            {migration ? <p className="note packagemigration">{migration}</p> : null}
            {beside.filter((n) => figures || (total === "nothing" && n !== notes[0])).map((n) => (
              <p className={n === notes[0] ? "note sheetonly" : "note summarykeep"} key={n}>
                {n}
              </p>
            ))}
            {target && progress ? (
              <p className="note summarytarget">
                {progress.remaining > 0
                  ? `${money(progress.remaining).replace("+", "")} left to find (${Math.round(progress.share * 100)}% of the way to the target).`
                  : `This package reaches the target (${Math.round(progress.share * 100)}% of the way).`}
                <span className="sheetonly">
                  {" "}
                  &ldquo;{target.name}&rdquo; aims for a deficit of {target.pctGdp.toFixed(1)}% of GDP, which takes a
                  reduction of {money(target.gapBillions).replace("+", "")} over ten years. I measure progress on the{" "}
                  {e.basis === "calculator" ? "calculator's total" : "list prices"}.
                </span>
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
              <div className="summarylisthead">
                <span className="eyebrow">In the package</span>
                <button
                  type="button"
                  className="clear"
                  onClick={() => {
                    onClear();
                    panel.current?.focus({ preventScroll: true });
                  }}
                >
                  Clear all
                </button>
              </div>
              <ul className="summarylist">
                {items.map((r) => (
                  <li key={r.key} className={r.amount === undefined ? "summaryexcluded" : undefined}>
                    <span className="summaryname">{r.label}</span>
                    <span className={`fig ${signClass(r.amount ?? 0)}`}>{r.amount === undefined ? r.figure : money(r.amount)}</span>
                    {r.id ? (
                      <button
                        type="button"
                        className="takeout"
                        aria-label={`Take out: ${r.label}`}
                        title="Take it out"
                        onClick={(event) => takeOut(r.id!, event.currentTarget)}
                      >
                        <span aria-hidden="true">×</span>
                      </button>
                    ) : null}
                    {r.amount === undefined ? null : (
                      <span className="summarybar" aria-hidden="true">
                        <span
                          className={r.amount > 0 ? "adds" : "reduces"}
                          style={{
                            width: `${(Math.abs(r.amount) / scale) * 50}%`,
                            [r.amount > 0 ? "left" : "right"]: "50%",
                          }}
                        />
                      </span>
                    )}
                  </li>
                ))}
              </ul>
              <p className="summarylinks">
                {total === "none" ? null : (
                  <a href="#exports" onClick={() => setOpen(false)}>
                    Download, copy or cite it
                  </a>
                )}
                {budgetLink ? <a href={budgetLink.href}>See it in the budget</a> : null}
              </p>
              {budgetLink ? (
                <>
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
                </>
              ) : null}
              {interactions.map((n) => (
                <p className="note exclusion" key={n}>
                  {n}
                </p>
              ))}
              {below.map((n) => (
                <p className="note" key={n}>
                  {n}
                </p>
              ))}
              {tierLine && e.basis === "calculator" ? <p className="note">{tierLine}</p> : null}
              {figures ? (
                <ScaleCheck tenYearBillions={e.value} reference={scaleCheckRef} target={null} compact showLink={false} />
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
