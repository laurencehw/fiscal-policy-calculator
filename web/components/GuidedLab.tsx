"use client";
// Guided 15-minute walkthrough at /classroom/lab: five steps on one of three presets,
// saved in localStorage per preset, with zero network calls and a printable summary sheet.
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useFlash } from "@/components/ChartActions";
import { yearsText } from "@/lib/comparisonYears";
import { capitalized, direction, money, pct } from "@/lib/format";
import { SUPPLY_SIDE_FOR } from "@/lib/identity";
import {
  checkOffsetShare,
  defaultQuoteDraft,
  EMPTY_LAB_PROGRESS,
  isCloseMatchATest,
  labPresetIdFrom,
  labProgressKey,
  parseLabProgress,
  predictionMatches,
  whoPaysCaveat,
  type LabPreset,
  type LabPresetId,
  type LabProgress,
} from "@/lib/lab";
import { copyText } from "@/lib/pngdraw";
import { normalizeWindow } from "@/lib/scoreparts";
import { longDate } from "@/lib/share";
import { FIGURE_TIERS } from "@/lib/tiers";
import { noTableReason } from "@/lib/whoPays";

function loadProgress(key: string): LabProgress {
  try {
    return parseLabProgress(window.localStorage.getItem(key));
  } catch {
    return { ...EMPTY_LAB_PROGRESS };
  }
}

function saveProgress(key: string, progress: LabProgress) {
  try {
    window.localStorage.setItem(key, JSON.stringify(progress));
  } catch {
    // Private windows or full storage: the lab still works, it forgets on reload.
  }
}

const DYNAMIC_CAVEAT = `The dynamic score adds economic feedback from demand, and debt service, to the conventional score. It has a supply side for ${SUPPLY_SIDE_FOR}, and it is not checked against published dynamic estimates.`;

export function GuidedLab({
  presets,
  scoresDate,
  baseline,
  pinnedSnapshotId = null,
}: {
  presets: LabPreset[];
  scoresDate: string;
  baseline: string;
  pinnedSnapshotId?: string | null;
}) {
  const [presetId, setPresetId] = useState<LabPresetId>(presets[0].id);
  const [progress, setProgress] = useState<LabProgress>(() => ({ ...EMPTY_LAB_PROGRESS }));
  const [ready, setReady] = useState(false);
  const [offsetError, setOffsetError] = useState("");
  const [today, setToday] = useState("");
  const [copyNote, flashCopy] = useFlash();
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(window.location.search);
    const initial = labPresetIdFrom(params.get("preset"));
    setPresetId(initial);
    setProgress(loadProgress(labProgressKey(initial, pinnedSnapshotId)));
    setToday(new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" }));
    setReady(true);
  }, [pinnedSnapshotId]);

  useEffect(() => {
    if (ready) saveProgress(labProgressKey(presetId, pinnedSnapshotId), progress);
  }, [ready, presetId, pinnedSnapshotId, progress]);

  const active = presets.find((item) => item.id === presetId) ?? presets[0];
  const tier = FIGURE_TIERS[active.tierKey];
  const testAnswer = isCloseMatchATest(active.tierKey);
  const offsetCheck =
    active.firstYear && progress.offsetChecked && progress.offsetInput.trim() !== ""
      ? checkOffsetShare(Number(progress.offsetInput), active.firstYear.offsetSharePct)
      : null;
  const signMatch = predictionMatches(progress.predictSign, active.tenYearConventional);
  const draftValue = progress.quoteDraft ?? defaultQuoteDraft(active.quoteGuide.sentence, progress.takeaway);

  function choosePreset(next: LabPresetId) {
    if (next === presetId) return;
    setPresetId(next);
    setProgress(loadProgress(labProgressKey(next, pinnedSnapshotId)));
    setOffsetError("");
    const params = new URLSearchParams(window.location.search);
    params.set("preset", next);
    window.history.replaceState(null, "", `${window.location.pathname}?${params.toString()}`);
  }

  function patch(update: Partial<LabProgress>) {
    setProgress((current) => ({ ...current, ...update }));
  }

  const figuresNote = [
    pinnedSnapshotId
      ? `Pinned to figures dated ${longDate(scoresDate)} (snapshot ${pinnedSnapshotId})`
      : scoresDate
        ? `Current figures dated ${longDate(scoresDate)}`
        : "Current figures",
    baseline,
  ]
    .filter(Boolean)
    .join(", ");

  const whoPaysMissing = pinnedSnapshotId
    ? "This snapshot does not record who pays."
    : (active.whoPaysUnavailableReason ?? noTableReason());

  const predictSignLabel =
    progress.predictSign === "reduces"
      ? "Reduces the deficit"
      : progress.predictSign === "adds"
        ? "Adds to the deficit"
        : "Not answered";

  const showTenYear = active.firstYear === null || progress.step2Revealed;

  return (
    <div className="lab">
      <div className="classbar noprint">
        <div className="seg labpicker" role="group" aria-label="Choose a proposal">
          {presets.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={item.id === active.id}
              onClick={() => choosePreset(item.id)}
            >
              {item.name}
            </button>
          ))}
        </div>
        <p className="note">
          <b>{active.name}.</b> {active.summary ? `${active.summary} ` : ""}
          <Link href={active.explorePath}>Open the proposal page</Link>
        </p>
      </div>

      <section className="chart labstep noprint" aria-labelledby="lab-step-1">
        <h2 id="lab-step-1">1. Predict</h2>
        <p>
          Before looking at the score, predict whether this proposal reduces or adds to the federal deficit over ten
          years, and note a rough size. Your prediction is kept for comparison and is not graded.
        </p>
        <div className="seg" role="group" aria-label="Predicted deficit direction">
          <button
            type="button"
            aria-pressed={progress.predictSign === "reduces"}
            onClick={() => patch({ predictSign: "reduces" })}
          >
            Reduces the deficit
          </button>
          <button
            type="button"
            aria-pressed={progress.predictSign === "adds"}
            onClick={() => patch({ predictSign: "adds" })}
          >
            Adds to the deficit
          </button>
        </div>
        <div className="tailorform">
          <label className="field">
            <span>Rough ten-year size (optional)</span>
            <input
              type="text"
              maxLength={200}
              value={progress.predictSize}
              onChange={(e) => patch({ predictSize: e.target.value })}
            />
          </label>
        </div>
        {progress.predictSign ? (
          <p className="note">
            Saved prediction: {predictSignLabel.toLowerCase()}
            {progress.predictSize.trim() ? ` (${progress.predictSize.trim()})` : ""}.
          </p>
        ) : null}
      </section>

      <section className="chart labstep noprint" aria-labelledby="lab-step-2">
        <h2 id="lab-step-2">2. Trace the arithmetic</h2>
        {active.firstYear ? (
          <>
            <p>
              A score starts with the static revenue change, which holds behavior fixed, and then counts how taxpayers
              respond. In this step, positive figures mean more revenue. In the ten-year figure, which measures the
              deficit, positive figures add to the deficit and negative ones reduce it.
            </p>
            <div className="cycle two">
              <div className="stage">
                <span className="q">First-year static revenue (FY{active.firstYear.year})</span>
                <span className="v">{money(active.firstYear.staticRevenue)}</span>
                <span className="q">change in revenue before any response</span>
              </div>
              <div className="stage">
                <span className="q">First-year behavioral response (FY{active.firstYear.year})</span>
                <span className="v">{money(-active.firstYear.behavioralOffset)}</span>
                <span className="q">change in revenue as taxpayers respond</span>
              </div>
            </div>
            <form
              className="tailorform"
              onSubmit={(e) => {
                e.preventDefault();
                const raw = progress.offsetInput.trim();
                const value = Number(raw);
                if (raw === "" || !Number.isFinite(value)) {
                  setOffsetError("Enter a percentage as a number.");
                  return;
                }
                setOffsetError("");
                patch({ offsetChecked: true, step2Revealed: true });
              }}
            >
              <label className="field">
                <span>Size of the response, as a share of static revenue (percent)</span>
                <input
                  type="number"
                  step="any"
                  inputMode="decimal"
                  value={progress.offsetInput}
                  onChange={(e) => {
                    setOffsetError("");
                    patch({ offsetInput: e.target.value, offsetChecked: false });
                  }}
                />
              </label>
              <div className="buttons">
                <button type="submit">Check</button>
                {!progress.step2Revealed ? (
                  <button
                    type="button"
                    className="quiet"
                    onClick={() => patch({ step2Revealed: true })}
                  >
                    Show the ten-year figure
                  </button>
                ) : null}
              </div>
            </form>
            <div aria-live="polite" className="feedback">
              {offsetError ? <p className="note warn">{offsetError}</p> : null}
              {offsetCheck ? (
                <p className={offsetCheck.withinTolerance ? "check" : "check no"}>
                  {offsetCheck.withinTolerance ? "That is close enough." : "That is not close enough."} The first-year
                  response is {pct(offsetCheck.expectedPct)} of static revenue (you entered {pct(offsetCheck.answerPct)}).
                </p>
              ) : null}
            </div>
          </>
        ) : (
          <p className="note">{active.unbrokenNote}</p>
        )}

        {showTenYear ? (
          <div className="checked">
            <p>
              <b>Ten-year conventional deficit effect ({active.budgetWindow}):</b>{" "}
              <span className={active.tenYearConventional > 0 ? "adds" : "reduces"}>
                {money(active.tenYearConventional)}
              </span>{" "}
              ({direction(active.tenYearConventional)}, {active.baseline}).
            </p>
            <p className="note">
              {signMatch === null
                ? "Pick a direction in step 1 to compare it with this result."
                : signMatch
                  ? "This matches the direction you predicted in step 1."
                  : "This is the opposite of the direction you predicted in step 1."}
            </p>
          </div>
        ) : null}
      </section>

      <section className="chart labstep noprint" aria-labelledby="lab-step-3">
        <h2 id="lab-step-3">3. Check it against a published score</h2>
        <p>I check the model in separate groups, and each group answers a different question.</p>
        <div className="cycle two">
          <div className="stage">
            <span className="q">Published score</span>
            {active.published ? (
              <>
                <span className="v">{money(active.published.figure)}</span>
                <span className="q">
                  {active.published.source}
                  {active.published.date ? `, ${active.published.date}` : ""}
                </span>
                {active.published.window ? (
                  <span className="q">
                    Years: {yearsText(active.published.window)}
                    {normalizeWindow(active.published.window) !== normalizeWindow(active.budgetWindow)
                      ? ` (calculator figure covers ${active.budgetWindow})`
                      : ""}
                  </span>
                ) : null}
              </>
            ) : (
              <span className="q">{active.noPublishedNote}</span>
            )}
          </div>
          <div className="stage">
            <span className="q">Kind of check</span>
            <span className="checktier">
              <span className="tierbadge" data-tier={active.tierKey} title={tier.description}>
                {tier.badge}
              </span>
            </span>
            <span className="q">{tier.description}</span>
            {active.ownRowErrorLine ? <span className="q">{active.ownRowErrorLine}</span> : null}
            {active.benchHref ? (
              <span className="stagelinks">
                <Link href={active.benchHref}>Its row on Audit</Link>
              </span>
            ) : null}
          </div>
        </div>
        <p>
          <b>Is a close match here a test of the calculator?</b>
        </p>
        <div className="seg" role="group" aria-label="Is a close match here a test of the calculator?">
          <button
            type="button"
            aria-pressed={progress.isTestAnswer === "yes"}
            onClick={() => patch({ isTestAnswer: "yes" })}
          >
            Yes
          </button>
          <button
            type="button"
            aria-pressed={progress.isTestAnswer === "no"}
            onClick={() => patch({ isTestAnswer: "no" })}
          >
            No
          </button>
        </div>
        <div aria-live="polite" className="feedback">
          {progress.isTestAnswer !== null ? (
            <p className={(progress.isTestAnswer === "yes") === testAnswer.isTest ? "check" : "check no"}>
              {testAnswer.explanation}
            </p>
          ) : null}
        </div>
      </section>

      <section className="chart labstep noprint" aria-labelledby="lab-step-4">
        <h2 id="lab-step-4">4. Who pays and the wider economy</h2>
        {active.whoPays ? (
          <div className="checked">
            <p>
              <b>
                Who pays ({active.whoPays.groupName}, FY{active.whoPays.year}):
              </b>{" "}
              {pct(active.whoPays.topSharePct)} of that year&apos;s tax change of{" "}
              {money(active.whoPays.totalTaxChangeBillions)}.
            </p>
            <p className="note">{whoPaysCaveat(active.whoPays)}</p>
          </div>
        ) : (
          <p className="note">{whoPaysMissing}</p>
        )}

        {active.dynamic ? (
          <>
            <div className="cycle four">
              <div className="stage">
                <span className="q">Conventional ({active.budgetWindow})</span>
                <span className="v">{money(active.dynamic.conventional)}</span>
              </div>
              <div className="stage">
                <span className="q">Revenue feedback (effect on the deficit)</span>
                <span className="v">{money(active.dynamic.revenueFeedbackDeficit)}</span>
              </div>
              <div className="stage">
                <span className="q">Debt service</span>
                <span className="v">{money(active.dynamic.debtService)}</span>
              </div>
              <div className="stage">
                <span className="q">Dynamic score</span>
                <span className="v">{money(active.dynamic.total)}</span>
                <span className="q">{capitalized(direction(active.dynamic.total))}</span>
              </div>
            </div>
            <p className="note">{DYNAMIC_CAVEAT}</p>
          </>
        ) : (
          <p className="note">There is no dynamic score for this policy.</p>
        )}

        <div className="tailorform">
          <label className="field">
            <span>Your one-sentence takeaway</span>
            <textarea
              rows={3}
              maxLength={4000}
              value={progress.takeaway}
              onChange={(e) => patch({ takeaway: e.target.value })}
            />
          </label>
        </div>
      </section>

      <section className="chart labstep noprint" aria-labelledby="lab-step-5">
        <h2 id="lab-step-5">5. Write and quote</h2>
        <p>
          The box holds the sentence I suggest for quoting this figure, with your takeaway from step 4 after it. Edit it,
          then check it against the list of what not to say.
        </p>
        <div className="tailorform">
          <label className="field">
            <span>Your quote and takeaway</span>
            <textarea
              rows={8}
              maxLength={8000}
              value={draftValue}
              onChange={(e) => patch({ quoteDraft: e.target.value })}
            />
          </label>
        </div>
        {draftValue.includes(active.quoteGuide.sentence) ? null : (
          <details>
            <summary>The sentence I suggested</summary>
            <p className="quotetext">{active.quoteGuide.sentence}</p>
          </details>
        )}
        <div className="cite">
          <span className="tag">What not to say</span>
          <ul className="quotedonts">
            {active.quoteGuide.donts.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div className="buttons">
          <button type="button" onClick={() => void copyText(draftValue).then(() => flashCopy("Copied"))}>
            {copyNote || "Copy"}
          </button>
          <button type="button" className="quiet" onClick={() => window.print()}>
            Print or save as PDF
          </button>
        </div>
        <span className="sr-only" aria-live="polite">
          {copyNote}
        </span>
      </section>

      <section className="chart submission labprint" aria-label="Printable lab summary">
        <div className="head">
          <h2>{active.name}</h2>
          <span className="tag">{active.budgetWindow}</span>
        </div>
        <p className="note">
          {today ? `${today} · ` : ""}
          {figuresNote}.
        </p>

        <div className="subitem">
          <h3>1. Predict</h3>
          <p>
            Direction: {predictSignLabel}
            {progress.predictSize.trim() ? ` · Rough size: ${progress.predictSize.trim()}` : ""}
          </p>
        </div>

        <div className="subitem">
          <h3>2. Trace the arithmetic</h3>
          {active.firstYear ? (
            <p>
              First-year static revenue (FY{active.firstYear.year}): {money(active.firstYear.staticRevenue)} ·
              Behavioral response: {money(-active.firstYear.behavioralOffset)} · Its size as a share of static revenue:{" "}
              {pct(active.firstYear.offsetSharePct)}
              {progress.offsetInput.trim() ? ` · Your answer: ${progress.offsetInput.trim()}%` : ""} · Ten-year
              conventional: {money(active.tenYearConventional)} ({direction(active.tenYearConventional)})
            </p>
          ) : (
            <p>
              {active.unbrokenNote} Ten-year conventional: {money(active.tenYearConventional)} (
              {direction(active.tenYearConventional)}).
            </p>
          )}
        </div>

        <div className="subitem">
          <h3>3. Check it against a published score</h3>
          <p>
            {active.published
              ? `Published score: ${money(active.published.figure)}, ${active.published.source}${active.published.window ? `, ${yearsText(active.published.window)}` : ""}`
              : active.noPublishedNote}{" "}
            · Kind of check: {tier.badge} · Is a close match a test? Your answer:{" "}
            {progress.isTestAnswer === "yes" ? "Yes" : progress.isTestAnswer === "no" ? "No" : "Not answered"} · Correct
            answer: {testAnswer.label}
          </p>
        </div>

        <div className="subitem">
          <h3>4. Who pays and the wider economy</h3>
          <p>
            {active.whoPays
              ? `${active.whoPays.groupName} (FY${active.whoPays.year}): ${pct(active.whoPays.topSharePct)} of that year's tax change`
              : whoPaysMissing}
            {active.dynamic
              ? ` · Dynamic score: ${money(active.dynamic.total)} (conventional ${money(active.dynamic.conventional)}, revenue feedback ${money(active.dynamic.revenueFeedbackDeficit)}, debt service ${money(active.dynamic.debtService)})`
              : ""}
          </p>
          {progress.takeaway.trim() ? <p className="writeup">{progress.takeaway.trim()}</p> : null}
        </div>

        <div className="subitem">
          <h3>5. Write and quote</h3>
          <p className="writeup">{draftValue}</p>
        </div>
      </section>
    </div>
  );
}
