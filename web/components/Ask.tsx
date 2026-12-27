"use client";
// Ask: a conversation with the citation-grounded assistant, streamed from the engine.
import { Fragment, useEffect, useRef, useState } from "react";
import { bringIntoView } from "@/lib/bringIntoView";
import { QUESTION_MAX, finalAnswer, parseAnswer, readFrames, trimHistory, unescapeDollars, type Inline, type Turn } from "@/lib/ask";

const STARTERS = [
  "What deficit does CBO project over ten years, and what is driving it?",
  "How does extending the 2017 tax law in full affect each income group?",
  "Compare Penn Wharton and CBO on a corporate rate increase.",
  "Explain dynamic scoring as this calculator applies it.",
  "When is the Social Security trust fund projected to run out?",
  "Score a 25% corporate tax rate. How much would it raise?",
];

type Status = { status: "idle" } | { status: "asking" } | { status: "error"; message: string };

export function Ask() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState("");
  const [question, setQuestion] = useState("");
  const [status, setStatus] = useState<Status>({ status: "idle" });
  const abort = useRef<AbortController | null>(null);
  const started = useRef(false);
  const conversation = useRef<HTMLDivElement>(null);

  async function ask(text: string) {
    const q = text.trim();
    if (!q || status.status === "asking") return;
    const history = turns;
    setTurns([...history, { role: "user", content: q }]);
    setQuestion("");
    setPending("");
    setStatus({ status: "asking" });
    const controller = new AbortController();
    abort.current = controller;
    let answer = "";
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // Only the most recent turns that fit the limits are sent; the page keeps the whole conversation.
        body: JSON.stringify({ question: q, history: trimHistory(history) }),
        signal: controller.signal,
      });
      if (!response.ok || !response.body) {
        const data = await response.json().catch(() => null);
        throw new Error(data?.error ?? "The assistant did not answer. Try again in a moment.");
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let finished = false;
      while (!finished) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const { frames, rest } = readFrames(buffer);
        buffer = rest;
        for (const frame of frames) {
          if (frame.event === "reset") {
            answer = "";
            setPending("");
          } else if (frame.event === "token") {
            answer += frame.data;
            setPending(answer);
          } else if (frame.event === "error") {
            let detail = "The assistant stopped with an error. Try again in a moment.";
            try {
              detail = JSON.parse(frame.data).detail ?? detail;
            } catch {}
            throw new Error(detail);
          } else if (frame.event === "done") {
            // The tokens are the model's raw text; the finished answer (unsupported
            // citations replaced, notes appended) replaces what was shown.
            answer = finalAnswer(frame.data, answer);
            finished = true;
          }
        }
      }
      if (!answer.trim()) throw new Error("The assistant returned an empty answer. Try asking again.");
      setTurns((cur) => [...cur, { role: "assistant", content: answer }]);
      setPending("");
      setStatus({ status: "idle" });
    } catch (e) {
      if (controller.signal.aborted) {
        if (answer.trim()) setTurns((cur) => [...cur, { role: "assistant", content: `${answer}\n\n> Stopped before the answer finished.` }]);
        else {
          // Nothing was answered yet, so the question goes back into its box, unless another one is being typed there.
          setTurns((cur) => cur.slice(0, -1));
          setQuestion((cur) => cur || q);
        }
        setPending("");
        setStatus({ status: "idle" });
        return;
      }
      // A failed question comes off the conversation so it can be asked again.
      setTurns((cur) => cur.slice(0, -1));
      setQuestion(q);
      setPending("");
      setStatus({ status: "error", message: unescapeDollars(e instanceof Error ? e.message : "Something went wrong.") });
    } finally {
      abort.current = null;
    }
  }

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const q = new URLSearchParams(window.location.search).get("q");
    if (q) setQuestion(q.slice(0, QUESTION_MAX));
  }, []);

  const asking = status.status === "asking";

  /** Some buttons go away once they are pressed. The keyboard's place then moves to the conversation. */
  function keepPlace() {
    conversation.current?.focus({ preventScroll: true });
  }

  // The question goes above the box it was typed in, so an example chosen lower down would leave it off the screen.
  useEffect(() => {
    const asked = conversation.current?.querySelectorAll(".asked");
    if (asking && asked) bringIntoView(asked[asked.length - 1]);
  }, [asking]);

  return (
    <div className="ask">
      {/* A screen reader waits for the end of an answer: read as it is written, it would come in pieces. */}
      <div className="conversation" aria-live="polite" aria-busy={asking} ref={conversation} tabIndex={-1}>
        {turns.map((t, i) =>
          t.role === "user" ? (
            <p key={i} className="asked">
              {t.content}
            </p>
          ) : (
            <AnswerView key={i} text={t.content} final />
          ),
        )}
        {asking ? (
          pending ? (
            <AnswerView text={pending} final={false} />
          ) : (
            <p className="note">Thinking. The assistant looks things up before it answers, which can take half a minute.</p>
          )
        ) : null}
      </div>

      {status.status === "error" ? (
        <p className="note warn" role="alert">
          {status.message}
        </p>
      ) : null}

      <form
        className="tailorform askform"
        onSubmit={(e) => {
          e.preventDefault();
          void ask(question);
        }}
      >
        <label className="field">
          <span>{turns.length ? "Follow-up question" : "Your question"}</span>
          <textarea
            rows={3}
            value={question}
            maxLength={QUESTION_MAX}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              // Enter also picks a word in a Chinese or Japanese keyboard, and that is not a question yet.
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void ask(question);
              }
            }}
            placeholder="Ask about the budget, a tax or spending policy, or a score on this site"
          />
          {question.length > QUESTION_MAX * 0.8 ? (
            <small className="q">
              {question.length.toLocaleString("en-US")} of {QUESTION_MAX.toLocaleString("en-US")} characters
            </small>
          ) : null}
        </label>
        <div className="buttons">
          {/* Stop has a place of its own. In the place of Ask, a second press of Enter would stop the answer. */}
          <button type="submit" aria-disabled={asking || !question.trim() || undefined}>
            Ask
          </button>
          {asking ? (
            <button
              type="button"
              className="quiet"
              onClick={() => {
                keepPlace();
                abort.current?.abort();
              }}
            >
              Stop
            </button>
          ) : null}
          {turns.length && !asking ? (
            <button
              type="button"
              className="quiet"
              onClick={() => {
                keepPlace();
                setTurns([]);
                setStatus({ status: "idle" });
              }}
            >
              New conversation
            </button>
          ) : null}
        </div>
      </form>

      {turns.length === 0 && !asking ? (
        <section className="starters" aria-labelledby="starters-head">
          <h2 className="eyebrow" id="starters-head">
            Or ask one of these
          </h2>
          <ul>
            {STARTERS.map((s) => (
              <li key={s}>
                <button
                  type="button"
                  className="card"
                  onClick={() => {
                    keepPlace();
                    void ask(s);
                  }}
                >
                  {s}
                </button>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

function Inlines({ parts }: { parts: Inline[] }) {
  return (
    <>
      {parts.map((p, i) => {
        if (p.t === "text") return <Fragment key={i}>{p.v}</Fragment>;
        if (p.t === "b") return <b key={i}>{p.v}</b>;
        if (p.t === "i") return <i key={i}>{p.v}</i>;
        if (p.t === "code") return <code key={i}>{p.v}</code>;
        if (p.t === "link")
          return (
            <a key={i} href={p.href} rel="noopener noreferrer nofollow" target="_blank">
              {p.v}
            </a>
          );
        return (
          <sup key={i} className="fn">
            {p.href ? (
              <a href={p.href} rel="noopener noreferrer nofollow" target="_blank">
                [{p.n}]
              </a>
            ) : (
              `[${p.n}]`
            )}
          </sup>
        );
      })}
    </>
  );
}

function AnswerView({ text, final }: { text: string; final: boolean }) {
  const { blocks, sources } = parseAnswer(text, final);
  return (
    <div className="answer">
      {blocks.map((b, i) => {
        if (b.t === "h")
          return (
            <h3 key={i}>
              <Inlines parts={b.v} />
            </h3>
          );
        if (b.t === "p")
          return (
            <p key={i}>
              <Inlines parts={b.v} />
            </p>
          );
        if (b.t === "hr") return <hr key={i} />;
        if (b.t === "math")
          return (
            <p key={i} className="math">
              {b.v}
            </p>
          );
        if (b.t === "quote")
          return (
            <p key={i} className="note">
              <Inlines parts={b.v} />
            </p>
          );
        if (b.t === "table")
          return (
            <div className="tablewrap" key={i}>
              <table className="sheet words">
                <thead>
                  <tr>
                    {b.head.map((cell, j) => (
                      <th key={j} scope="col" className={b.right[j] ? "num" : undefined}>
                        <Inlines parts={cell} />
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {b.rows.map((row, k) => (
                    <tr key={k}>
                      {row.map((cell, j) => (
                        <td key={j} className={b.right[j] ? "num" : undefined}>
                          <Inlines parts={cell} />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        const List = b.t === "ul" ? "ul" : "ol";
        return (
          <List key={i} start={b.start}>
            {b.items.map((item, j) => (
              <li key={j}>
                <Inlines parts={item} />
              </li>
            ))}
          </List>
        );
      })}
      {sources.length ? (
        <div className="sources">
          <span className="tag">Sources</span>
          <ol>
            {sources.map((s) => (
              <li key={s.n} value={s.n}>
                {s.href ? (
                  <a href={s.href} rel="noopener noreferrer nofollow" target="_blank">
                    {s.text.replace(/https?:\/\/\S+/g, "").replace(/[,;\s]+$/, "") || s.href}
                  </a>
                ) : (
                  s.text
                )}
              </li>
            ))}
          </ol>
        </div>
      ) : null}
    </div>
  );
}
