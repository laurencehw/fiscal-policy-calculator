"use client";
// One Classroom assignment: exercises at the chosen level, hints, answer checks on
// the engine, progress saved in this browser, and a printable submission.
import { useEffect, useRef, useState } from "react";
import { useFlash } from "@/components/ChartActions";
import { ClassroomBlocks } from "@/components/ClassroomText";
import {
  assignedFrom,
  assignedLink,
  assignedNotice,
  courseFromHash,
  submissionLine,
  type Assigned,
  type CurrentFigures,
} from "@/lib/assigned";
import {
  BLANK_WORKSHEET_BODY_CLASS,
  EMPTY_PROGRESS,
  LEVEL_LABELS,
  TYPE_LABELS,
  answerLabel,
  assignmentMarkdown,
  baselineTag,
  completed,
  defaultParams,
  formatAnswer,
  levelFrom,
  parseProgress,
  progressKey,
  stepDigits,
  type CheckResult,
  type ClassroomAssignment,
  type ClassroomExercise,
  type ClassroomParam,
  type ExerciseProgress,
  type Level,
  type Progress,
} from "@/lib/classroom";
import { copyText } from "@/lib/pngdraw";

function load(key: string): Progress {
  try {
    return parseProgress(window.localStorage.getItem(key));
  } catch {
    return { ...EMPTY_PROGRESS, exercises: {} };
  }
}

function save(key: string, progress: Progress) {
  try {
    window.localStorage.setItem(key, JSON.stringify(progress));
  } catch {
    // Private windows and full storage: the page still works, it just forgets.
  }
}

export function Classroom({ assignment, current }: { assignment: ClassroomAssignment; current: CurrentFigures }) {
  const [level, setLevel] = useState<Level>(assignment.levels[0]);
  const [assigned, setAssigned] = useState<Assigned>({ lock: false, level: null, v: "" });
  const [progress, setProgress] = useState<Progress>({ ...EMPTY_PROGRESS, exercises: {} });
  const [ready, setReady] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);
  const [copyNote, flashCopy] = useFlash();
  const started = useRef(false);

  useEffect(
    () => () => {
      document.body.classList.remove(BLANK_WORKSHEET_BODY_CLASS);
    },
    [],
  );

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(window.location.search);
    const nextAssigned = assignedFrom(params, assignment.levels);
    const hashCourse = courseFromHash(window.location.hash);
    const first = levelFrom(params.get("level"), assignment.levels);
    const saved = load(progressKey(assignment.id, first));
    const initial = hashCourse && !saved.course.trim() ? { ...saved, course: hashCourse } : saved;
    setAssigned(nextAssigned);
    setLevel(first);
    setProgress(initial);
    setReady(true);
  }, [assignment]);

  useEffect(() => {
    if (ready) save(progressKey(assignment.id, level), progress);
  }, [ready, assignment.id, level, progress]);

  function chooseLevel(next: Level) {
    if (assigned.lock) return;
    setLevel(next);
    setProgress(load(progressKey(assignment.id, next)));
    setConfirmReset(false);
    const params = new URLSearchParams(window.location.search);
    params.set("level", next);
    window.history.replaceState(null, "", `${window.location.pathname}?${params.toString()}`);
  }

  const update = (id: string, patch: Partial<ExerciseProgress>) =>
    setProgress((cur) => ({
      ...cur,
      exercises: { ...cur.exercises, [id]: { ...(cur.exercises[id] ?? { hints: 0, done: false }), ...patch } },
    }));

  function printBlankWorksheet() {
    document.body.classList.add(BLANK_WORKSHEET_BODY_CLASS);
    window.addEventListener(
      "afterprint",
      () => document.body.classList.remove(BLANK_WORKSHEET_BODY_CLASS),
      { once: true },
    );
    window.print();
  }

  async function copyAssignmentText() {
    const params = new URLSearchParams(window.location.search);
    const rawLevel = params.get("level");
    const urlLevel = assignment.levels.find((l) => l === rawLevel) ?? null;
    const url = `${window.location.origin}${window.location.pathname}${window.location.search}`;
    const text = assignmentMarkdown({
      title: assignment.title,
      url,
      levels: assignment.levels,
      urlLevel,
      minutes: assignment.minutes,
    });
    await copyText(text);
    flashCopy("Copied");
  }

  const exercises = assignment.exercises.filter((e) => e.level === level);
  const done = completed(progress, exercises);
  const notice = assignedNotice(assigned, current);
  const figuresLine = submissionLine(assigned, current);

  return (
    <>
      <section className="classbar noprint">
        {assigned.lock ? (
          <p className="assignedlevel">Level: {LEVEL_LABELS[level]}</p>
        ) : assignment.levels.length > 1 ? (
          <div className="seg" role="group" aria-label="Level">
            {assignment.levels.map((l) => (
              <button key={l} type="button" aria-pressed={l === level} onClick={() => chooseLevel(l)}>
                {LEVEL_LABELS[l]}
              </button>
            ))}
          </div>
        ) : null}
        {notice ? (
          <p className={notice.stale ? "note assigned stale" : "note assigned"} role="status">
            {notice.text}
          </p>
        ) : null}
        <p className="note">
          {done} of {exercises.length} {exercises.length === 1 ? "exercise" : "exercises"} complete at the{" "}
          {LEVEL_LABELS[level].toLowerCase()} level. Saved in this browser.
        </p>
      </section>

      <p className="note blankonly">
        {LEVEL_LABELS[level]} · Name: ________________________ · Course: ________________
      </p>

      <div className="exercises noprint">
        {exercises.map((exercise, i) => (
          <Exercise
            key={`${level}-${exercise.id}`}
            n={i + 1}
            assignmentId={assignment.id}
            exercise={exercise}
            saved={progress.exercises[exercise.id]}
            update={(patch) => update(exercise.id, patch)}
          />
        ))}
      </div>

      <Submission
        assignment={assignment}
        level={level}
        exercises={exercises}
        progress={progress}
        figuresLine={figuresLine}
        fill={(patch) => setProgress((p) => ({ ...p, ...patch }))}
      />

      <div className="buttons noprint">
        <button type="button" onClick={() => window.print()}>
          Print or save as PDF
        </button>
        <button
          type="button"
          className="quiet"
          onClick={() => {
            if (!confirmReset) {
              setConfirmReset(true);
              return;
            }
            setProgress((p) => ({ ...p, exercises: {} }));
            setConfirmReset(false);
          }}
        >
          {confirmReset ? "Press again to clear every answer at this level" : "Start this level over"}
        </button>
      </div>

      {assigned.lock ? null : (
        <details className="assign noprint">
          <summary>For instructors</summary>
          <div className="assignbody">
            <AssignLink levels={assignment.levels} activeLevel={level} current={current} />
            <p>
              You can also copy a short text for a course page, with the title, the link, the level and the time to allow, or
              print this level&apos;s questions as a blank worksheet.
            </p>
            <div className="buttons">
              <button type="button" className="quiet" onClick={() => void copyAssignmentText()}>
                {copyNote || "Copy the text"}
              </button>
              <button type="button" className="quiet" onClick={printBlankWorksheet}>
                Print the worksheet
              </button>
              <span className="sr-only" aria-live="polite">
                {copyNote}
              </span>
            </div>
          </div>
        </details>
      )}
    </>
  );
}

type CheckState = { status: "idle" | "checking" } | { status: "error"; message: string };

function Exercise({
  n,
  assignmentId,
  exercise,
  saved,
  update,
}: {
  n: number;
  assignmentId: string;
  exercise: ClassroomExercise;
  saved: ExerciseProgress | undefined;
  update: (patch: Partial<ExerciseProgress>) => void;
}) {
  const [params, setParams] = useState<Record<string, number>>({ ...defaultParams(exercise), ...saved?.params });
  const [answer, setAnswer] = useState(saved?.answer === undefined ? "" : String(saved.answer));
  const [note, setNote] = useState(saved?.note ?? "");
  const [check, setCheck] = useState<CheckState>({ status: "idle" });
  const hints = saved?.hints ?? 0;
  const shown = exercise.hints.slice(0, hints);
  const unit = exercise.answer_unit || "$B";
  const setting = ({ name, step }: ClassroomParam) => {
    const digits = stepDigits(step);
    return params[name].toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  };

  async function submit() {
    const value = Number(answer);
    if (answer.trim() === "" || !Number.isFinite(value)) {
      setCheck({ status: "error", message: "Enter a number as your answer." });
      return;
    }
    setCheck({ status: "checking" });
    try {
      const response = await fetch("/api/classroom/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ assignment_id: assignmentId, exercise_id: exercise.id, params, answer: value, hints_used: hints }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        setCheck({ status: "error", message: data?.error ?? "Could not check the answer. Try again in a moment." });
        return;
      }
      const r = data as CheckResult;
      setCheck({ status: "idle" });
      update({
        params: r.params,
        answer: value,
        correct: r.correct,
        done: r.correct || Boolean(saved?.done),
        model_answer: r.model_answer,
        unit: r.unit,
        feedback: r.feedback,
      });
    } catch {
      setCheck({ status: "error", message: "Could not reach the site. Check your connection and try again." });
    }
  }

  return (
    <section className="chart exercise">
      <div className="head">
        <h2>
          {n}. {exercise.title}
        </h2>
        <span className="tag">
          {TYPE_LABELS[exercise.type]}
          {saved?.done ? <span className="savedanswer"> · complete</span> : null}
        </span>
      </div>
      <div className="prompt">
        <ClassroomBlocks text={exercise.prompt} />
      </div>
      <div className="blankonly">
        {exercise.parameters.length ? (
          <p>Settings: {exercise.parameters.map((p) => `${p.label}: ${setting(p)}`).join("; ")}</p>
        ) : null}
        <p className="answerline">
          {exercise.checked ? `${answerLabel(unit)}:` : "Your write-up, on a separate page"}
        </p>
      </div>

      <form
        className="tailorform"
        onSubmit={(e) => {
          e.preventDefault();
          if (check.status === "checking") return;
          if (exercise.checked) void submit();
          else update({ done: true, note });
        }}
      >
        {exercise.parameters.map((p) => (
          <label className="field" key={p.name}>
            <span>
              {p.label}: <b>{setting(p)}</b>
            </span>
            <input
              type="range"
              min={p.min}
              max={p.max}
              step={p.step}
              value={params[p.name]}
              onChange={(e) => setParams((cur) => ({ ...cur, [p.name]: Number(e.target.value) }))}
            />
            {p.description ? <small className="q">{p.description}</small> : null}
          </label>
        ))}

        {exercise.hints.length ? (
          <div className="hints">
            {shown.map((h) => (
              <div key={h.level} className="hint prompt">
                <ClassroomBlocks text={h.text} lead={<b>Hint {h.level}.</b>} />
              </div>
            ))}
            {hints < exercise.hints.length ? (
              <button type="button" className="quiet" onClick={() => update({ hints: hints + 1 })}>
                Show hint {hints + 1} of {exercise.hints.length}
              </button>
            ) : null}
          </div>
        ) : null}

        {exercise.checked ? (
          <>
            <label className="field">
              <span>{answerLabel(unit)}</span>
              <input type="number" step="any" inputMode="decimal" value={answer} onChange={(e) => setAnswer(e.target.value)} required />
            </label>
            <button type="submit" aria-disabled={check.status === "checking" || undefined}>
              {check.status === "checking" ? "Checking…" : "Check my answer"}
            </button>
          </>
        ) : (
          <>
            <label className="field">
              <span>Your write-up</span>
              <textarea rows={8} value={note} maxLength={20000} onChange={(e) => setNote(e.target.value)} onBlur={() => update({ note })} />
            </label>
            <button type="submit">{saved?.done ? "Save" : "Mark complete"}</button>
          </>
        )}
      </form>

      <div aria-live="polite" className="feedback">
        {check.status === "checking" ? <p className="note">Checking your answer. The first check after a quiet spell can take up to ten seconds.</p> : null}
        {check.status === "error" ? <p className="note warn">{check.message}</p> : null}
        {saved?.feedback && check.status === "idle" ? <p className={saved.correct ? "check" : "check no"}>{saved.feedback.replace(/\*\*/g, "")}</p> : null}
      </div>
      {saved?.done && exercise.insight ? (
        <div className="checked prompt">
          <ClassroomBlocks text={exercise.insight} lead={<b>Key insight.</b>} />
        </div>
      ) : null}
    </section>
  );
}

function status(exercise: ClassroomExercise, saved: ExerciseProgress | undefined): string {
  if (!saved || (saved.answer === undefined && !saved.done)) return "Not attempted";
  if (!exercise.checked) return saved.done ? "Complete" : "Started";
  return saved.correct ? "Correct" : "Not yet correct";
}

function Submission({
  assignment,
  level,
  exercises,
  progress,
  figuresLine,
  fill,
}: {
  assignment: ClassroomAssignment;
  level: Level;
  exercises: ClassroomExercise[];
  progress: Progress;
  figuresLine: string;
  fill: (patch: Partial<Progress>) => void;
}) {
  const [today, setToday] = useState("");
  useEffect(() => setToday(new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })), []);
  return (
    <section className="chart submission">
      <div className="head">
        <h2>Submission</h2>
        <span className="tag">
          {LEVEL_LABELS[level]} · {completed(progress, exercises)} of {exercises.length} complete
        </span>
      </div>
      <div className="tailorform classnames noprint">
        <label className="field">
          <span>Your name</span>
          <input type="text" autoComplete="name" value={progress.name} maxLength={200} onChange={(e) => fill({ name: e.target.value })} />
        </label>
        <label className="field">
          <span>Course</span>
          <input type="text" value={progress.course} maxLength={200} onChange={(e) => fill({ course: e.target.value })} />
        </label>
      </div>
      <p className="note">
        {progress.name || "Name not given"}
        {progress.course ? ` · ${progress.course}` : ""}
        {today ? ` · ${today}` : ""} · {assignment.title}
      </p>
      {exercises.map((exercise, i) => {
        const saved = progress.exercises[exercise.id];
        const unit = saved?.unit ?? exercise.answer_unit ?? "$B";
        return (
          <div className="subitem" key={exercise.id}>
            <h3>
              {i + 1}. {exercise.title} <small>{status(exercise, saved)}</small>
            </h3>
            {exercise.checked && saved?.answer !== undefined ? (
              <p>
                Answer {formatAnswer(saved.answer, unit)}
                {saved.model_answer !== null && saved.model_answer !== undefined ? ` · model ${formatAnswer(saved.model_answer, unit)}` : ""}
                {` · hints used ${saved.hints}`}
                {saved.params && exercise.parameters.length
                  ? ` · settings ${exercise.parameters
                      .map((p) => `${p.label.split(" (")[0]} ${(saved.params?.[p.name] ?? p.default).toLocaleString("en-US")}`)
                      .join(", ")}`
                  : ""}
              </p>
            ) : null}
            {!exercise.checked && saved?.note ? <p className="writeup">{saved.note}</p> : null}
          </div>
        );
      })}
      {figuresLine ? <p className="note">{figuresLine}</p> : null}
      {baselineTag(assignment.baseline_mode).archived ? (
        <p className="note">These questions are about archived law, from before July 2025.</p>
      ) : null}
      <p className="note">Answers are checked against the Fiscal Policy Calculator at the settings shown.</p>
    </section>
  );
}

function AssignLink({
  levels,
  activeLevel,
  current,
}: {
  levels: Level[];
  activeLevel: Level;
  current: CurrentFigures;
}) {
  const [chosenLevel, setChosenLevel] = useState<Level>(activeLevel);
  const [course, setCourse] = useState("");
  const [link, setLink] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setChosenLevel(activeLevel);
    setLink("");
    setCopied(false);
  }, [activeLevel]);

  const figureDetails = [current.ref, current.baseline].filter(Boolean).join(", ");

  return (
    <div className="frozen">
      <p>
        This link opens the problem set at one level with the level switch hidden, and records the figures it was made
        on{figureDetails ? ` (${figureDetails})` : ""}. If I recompute the numbers later, the page tells the student.
        Answers are always checked against the calculator as it stands that day.
      </p>
      <div className="tailorform assignfields">
        <label className="field">
          <span>Level</span>
          <select
            value={chosenLevel}
            onChange={(e) => {
              setChosenLevel(e.target.value as Level);
              setLink("");
              setCopied(false);
            }}
          >
            {levels.map((l) => (
              <option key={l} value={l}>
                {LEVEL_LABELS[l]}
              </option>
            ))}
          </select>
        </label>
        <div className="field">
          <label className="field">
            <span>Course label (optional)</span>
            <input
              type="text"
              value={course}
              maxLength={40}
              onChange={(e) => {
                setCourse(e.target.value);
                setLink("");
                setCopied(false);
              }}
            />
          </label>
          <p className="note">
            The label is added after the # in the link, so it is never sent to the site. It fills in the Course line on
            the student&apos;s sheet.
          </p>
        </div>
        <div className="buttons">
          <button
            type="button"
            onClick={() => {
              setLink(assignedLink(window.location.origin, window.location.pathname, chosenLevel, current.ref, course));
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
      </div>
      {link ? (
        <input
          className="linkbox"
          type="text"
          readOnly
          value={link}
          aria-label="Assignment link"
          onFocus={(e) => e.currentTarget.select()}
        />
      ) : null}
    </div>
  );
}
