// Ask: request checks, the server-sent event reader, and the answer's own
// small markdown (paragraphs, lists, tables, bold, links, [^N] citations, a
// Sources list). Parsed to plain data so the page renders it without raw HTML.

export type Turn = { role: "user" | "assistant"; content: string };

export type AskInput = { question: string; history: Turn[] };

export const QUESTION_MAX = 2000;
// The engine enforces the same three limits (api.py ASK_*), since it can be
// called directly; tests/test_ask_input_caps_and_reservation.py pins them equal.
// Every history message is resent to the model on each call of a turn.
export const HISTORY_MESSAGES_MAX = 20;
export const HISTORY_CHARS_MAX = 8_000;
export const HISTORY_TOTAL_CHARS_MAX = 16_000;
/** The request body, in bytes: the question and history at their caps, as JSON, with room to spare. */
export const BODY_BYTES_MAX = 96 * 1024;

export function validateAsk(body: unknown): AskInput | string {
  if (!body || typeof body !== "object") return "Expected an object.";
  const b = body as Record<string, unknown>;
  if (typeof b.question !== "string" || !b.question.trim()) return "Type a question first.";
  if (b.question.length > QUESTION_MAX) return `Questions are limited to ${QUESTION_MAX} characters.`;
  const history: Turn[] = [];
  if (b.history !== undefined) {
    if (!Array.isArray(b.history)) return "History must be a list.";
    if (b.history.length > HISTORY_MESSAGES_MAX) return "This conversation is too long. Start a new one.";
    let total = 0;
    for (const t of b.history) {
      if (!t || typeof t !== "object") return "Bad history entry.";
      const { role, content } = t as Record<string, unknown>;
      if ((role !== "user" && role !== "assistant") || typeof content !== "string") return "Bad history entry.";
      const kept = content.slice(0, HISTORY_CHARS_MAX);
      total += kept.length;
      if (total > HISTORY_TOTAL_CHARS_MAX) return "This conversation is too long. Start a new one.";
      history.push({ role, content: kept });
    }
  }
  return { question: b.question.trim(), history };
}

/**
 * The most recent part of a conversation that fits the history limits, so a
 * long conversation keeps working instead of being refused. Each message is
 * cut to its own cap, older turns are dropped first, and the kept history
 * starts with a question, as the model requires.
 */
export function trimHistory(turns: Turn[]): Turn[] {
  const kept: Turn[] = [];
  let total = 0;
  for (let i = turns.length - 1; i >= 0 && kept.length < HISTORY_MESSAGES_MAX; i--) {
    const content = turns[i].content.slice(0, HISTORY_CHARS_MAX);
    if (total + content.length > HISTORY_TOTAL_CHARS_MAX) break;
    total += content.length;
    kept.unshift({ role: turns[i].role, content });
  }
  while (kept.length && kept[0].role !== "user") kept.shift();
  return kept;
}

/**
 * Read a request body as text, refusing (``null``) once it passes ``maxBytes``:
 * a declared Content-Length over the cap is refused before anything is read,
 * and an undeclared or understated one is cut off as it streams.
 */
export async function readCappedText(request: Request, maxBytes = BODY_BYTES_MAX): Promise<string | null> {
  const declared = Number(request.headers.get("content-length") ?? "");
  if (Number.isFinite(declared) && declared > maxBytes) return null;
  if (!request.body) return "";
  const reader = request.body.getReader();
  const decoder = new TextDecoder();
  let size = 0;
  let text = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > maxBytes) {
      await reader.cancel().catch(() => undefined);
      return null;
    }
    text += decoder.decode(value, { stream: true });
  }
  return text + decoder.decode();
}

/**
 * A minimal same-origin check: a request whose Origin header names another
 * host is refused. No Origin (a same-origin GET, curl, a server) passes; the
 * engine's own key and limits still apply. Local to Ask until a shared helper
 * exists, at which point this should be replaced by it.
 */
export function sameOrigin(origin: string | null, host: string | null): boolean {
  if (!origin) return true;
  if (!host) return false;
  try {
    return new URL(origin).host.toLowerCase() === host.trim().toLowerCase();
  } catch {
    return false;
  }
}

/** The first address in X-Forwarded-For, which Vercel sets to the visitor's. */
export function clientAddress(forwardedFor: string | null, realIp: string | null): string {
  const first = (forwardedFor ?? "").split(",")[0]?.trim();
  return first || (realIp ?? "").trim() || "unknown";
}

// ---- Server-sent events ----

export type SseFrame = { event: string; data: string };

/** Split a buffer into complete frames; the rest waits for more bytes. */
export function readFrames(buffer: string): { frames: SseFrame[]; rest: string } {
  const frames: SseFrame[] = [];
  const parts = buffer.replace(/\r\n/g, "\n").split("\n\n");
  const rest = parts.pop() ?? "";
  for (const part of parts) {
    let event = "message";
    const data: string[] = [];
    for (const line of part.split("\n")) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      else if (line.startsWith("data:")) data.push(line.slice(5).startsWith(" ") ? line.slice(6) : line.slice(5));
    }
    if (data.length || event !== "message") frames.push({ event, data: data.join("\n") });
  }
  return { frames, rest };
}

/**
 * The answer to keep once the ``done`` frame arrives: its ``final_text`` (the
 * engine's post-processed answer) when present, else what was streamed.
 */
export function finalAnswer(doneData: string, streamed: string): string {
  try {
    const done: unknown = JSON.parse(doneData);
    if (done && typeof done === "object") {
      const text = (done as Record<string, unknown>).final_text;
      if (typeof text === "string" && text.trim()) return text;
    }
  } catch {}
  return streamed;
}

// ---- The answer's markdown ----

export type Inline =
  | { t: "text"; v: string }
  | { t: "b"; v: string }
  | { t: "i"; v: string }
  | { t: "code"; v: string }
  | { t: "link"; v: string; href: string }
  | { t: "cite"; n: number; href?: string };

export type Block =
  | { t: "h"; v: Inline[] }
  | { t: "p"; v: Inline[] }
  | { t: "quote"; v: Inline[] }
  | { t: "math"; v: string }
  | { t: "hr" }
  /** `start` is set where a numbered list picks up after something that stood between its items. */
  | { t: "ul" | "ol"; items: Inline[][]; start?: number }
  /** `right` marks the columns of figures. */
  | { t: "table"; head: Inline[][]; rows: Inline[][][]; right: boolean[] };

export type Source = { n: number; text: string; href?: string };

export type Answer = { blocks: Block[]; sources: Source[] };

const SOURCES_HEADING = /^\s*(?:#{2,}\s*Sources|\*\*Sources\*\*)\s*$/m;
const SOURCE_ENTRY = /^\s*\[\^(\d+)\]:\s*(.*)$/gm;
const URL_RE = /https?:\/\/[^\s)\]}>"']+/;

export function safeHref(url: string): string | undefined {
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.toString() : undefined;
  } catch {
    return undefined;
  }
}

/** The engine escapes every dollar sign (a backslash before it) so Streamlit won't read it as math. */
export function unescapeDollars(text: string): string {
  return text.replace(/\\\$/g, "$");
}

const SYMBOLS: Record<string, string> = {
  Delta: "Δ", delta: "δ", times: "×", cdot: "·", approx: "≈", le: "≤", leq: "≤", ge: "≥", geq: "≥",
  ne: "≠", neq: "≠", pm: "±", alpha: "α", beta: "β", gamma: "γ", sigma: "σ", tau: "τ", pi: "π",
  rho: "ρ", epsilon: "ε", varepsilon: "ε", eta: "η", theta: "θ", lambda: "λ", mu: "μ", sum: "Σ",
  to: "→", rightarrow: "→", infty: "∞", left: "", right: "", quad: " ", qquad: " ",
};

/** LaTeX from a ``$$...$$`` block as readable plain text: fractions as a / b, Greek letters as symbols. */
export function plainMath(tex: string): string {
  let s = tex.trim();
  const group = (v: string) => (/^[\w.ΔΣ]+$/u.test(v.trim()) ? v.trim() : `(${v.trim()})`);
  for (let i = 0; i < 10; i++) {
    const before = s;
    s = s.replace(/\\(?:text|mathrm|mathit|textbf|operatorname)\{([^{}]*)\}/g, "$1");
    s = s.replace(/\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}/g, (_m, a: string, b: string) => `${group(a)} / ${group(b)}`);
    if (s === before) break;
  }
  s = s.replace(/\\([A-Za-z]+)/g, (_m, name: string) => (name in SYMBOLS ? SYMBOLS[name] : name));
  s = s.replace(/\\([%$&#_,;!])/g, (_m, c: string) => (c === "," || c === ";" || c === "!" ? " " : c));
  s = s.replace(/[{}]/g, "").replace(/\s+/g, " ");
  return s.trim();
}

function inline(text: string, sources: Map<number, Source>, final: boolean): Inline[] {
  const out: Inline[] = [];
  const pattern = /\[\^(\d+)\]|\*\*([^*]+)\*\*|`([^`]+)`|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)|(https?:\/\/[^\s)\]}>"']+)|(?<![*\w])\*(?![\s*])([^*\n]+?)(?<!\s)\*(?![*\w])/g;
  let last = 0;
  for (const m of text.matchAll(pattern)) {
    const at = m.index ?? 0;
    if (at > last) out.push({ t: "text", v: text.slice(last, at) });
    last = at + m[0].length;
    if (m[1]) {
      const n = Number(m[1]);
      const source = sources.get(n);
      // A marker with no Sources entry carries nothing to follow, once the answer is complete.
      if (source || !final) out.push({ t: "cite", n, href: source?.href });
    } else if (m[2]) {
      // A citation inside bold text is still a citation.
      for (const part of m[2].split(/(\[\^\d+\])/)) {
        const n = /^\[\^(\d+)\]$/.exec(part)?.[1];
        if (n) out.push(...inline(part, sources, final));
        else if (part) out.push({ t: "b", v: part });
      }
    }
    else if (m[3]) out.push({ t: "code", v: m[3] });
    else if (m[4] && m[5]) {
      const href = safeHref(m[5]);
      out.push(href ? { t: "link", v: m[4], href } : { t: "text", v: m[4] });
    } else if (m[6]) {
      const href = safeHref(m[6]);
      out.push(href ? { t: "link", v: m[6], href } : { t: "text", v: m[6] });
    } else if (m[7]) out.push({ t: "i", v: m[7] });
  }
  if (last < text.length) out.push({ t: "text", v: text.slice(last) });
  return out;
}

/** The cells of one line of a table. A pipe with a backslash before it belongs to the text. */
function cells(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/(?<!\\)\|$/, "")
    .split(/(?<!\\)\|/)
    .map((cell) => cell.replace(/\\\|/g, "|").trim());
}

const DIVIDER = /^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$/;
const FIGURE = /^[~≈<>]?\s*[-+−–]?\s*\$?\s*\d[\d,.]*\s*(?:%|pp|points?|trillion|billion|million|[TBMK])?$/i;

/** A column of figures lines up on the right, as in the site's own tables, unless the answer says otherwise. */
function figureColumn(divider: string, column: string[]): boolean {
  if (divider.endsWith(":")) return !divider.startsWith(":");
  if (divider.startsWith(":")) return false;
  const written = column.map((cell) => cell.replace(/\[\^\d+\]|\*\*/g, "").trim()).filter((cell) => cell && !/^(?:n\/a|none|[-–—])$/i.test(cell));
  return written.length > 0 && written.every((cell) => FIGURE.test(cell));
}

/** Parse an answer, streaming (``final`` false) or complete. */
export function parseAnswer(raw: string, final = true): Answer {
  // Display math first: once the escapes are gone, a currency sign and a math delimiter look alike.
  const maths: string[] = [];
  const text = unescapeDollars(
    raw.replace(/(?<!\\)\$\$([\s\S]+?)(?<!\\)\$\$/g, (_m, tex: string) => {
      maths.push(plainMath(tex));
      return `\n\n\u0000MATH${maths.length - 1}\u0000\n\n`;
    }),
  );
  const heading = SOURCES_HEADING.exec(text);
  const body = heading ? text.slice(0, heading.index) : text;
  const tail = heading ? text.slice(heading.index + heading[0].length) : "";

  const sources = new Map<number, Source>();
  for (const m of tail.matchAll(SOURCE_ENTRY)) {
    const entry = m[2].trim();
    const url = URL_RE.exec(entry)?.[0];
    sources.set(Number(m[1]), { n: Number(m[1]), text: entry, href: url ? safeHref(url) : undefined });
  }
  // Notes the server appends after Sources (a cut-off answer, stripped citations) stay visible.
  const notes = tail
    .split("\n")
    .filter((l) => l.trimStart().startsWith(">"))
    .join("\n");

  const blocks: Block[] = [];
  const lines = `${body.trimEnd()}${notes ? `\n\n${notes}` : ""}`.split("\n");
  let para: string[] = [];
  let list: { t: "ul" | "ol"; items: string[]; start: number } | null = null;
  let gap = false;
  const read = (v: string) => inline(v, sources, final);
  const flush = () => {
    if (para.length) blocks.push({ t: "p", v: read(para.join(" ")) });
    para = [];
    if (list) blocks.push({ t: list.t, items: list.items.map(read), ...(list.start > 1 ? { start: list.start } : {}) });
    list = null;
  };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trimEnd();
    const bullet = /^\s*[-*•]\s+(.*)$/.exec(line);
    const numbered = /^\s*(\d+)[.)]\s+(.*)$/.exec(line);
    const head = /^\s*#{1,6}\s+(.*)$/.exec(line);
    const quote = /^\s*>\s?(.*)$/.exec(line);
    const math = /^\s*\u0000MATH(\d+)\u0000\s*$/.exec(line);
    const names = line.includes("|") ? cells(line) : [];
    if (!line.trim()) {
      // A blank line ends a paragraph. A list goes on if its next item follows.
      if (para.length) flush();
      gap = true;
      continue;
    }
    if (math) {
      flush();
      blocks.push({ t: "math", v: maths[Number(math[1])] });
    } else if (names.length > 1 && DIVIDER.test(lines[i + 1] ?? "") && cells(lines[i + 1]).length === names.length) {
      flush();
      const divider = cells(lines[i + 1]);
      const rows: string[][] = [];
      for (i += 2; i < lines.length && lines[i].includes("|"); i++) rows.push(cells(lines[i]));
      i -= 1;
      // While the answer is being written, its last row may still be short of cells.
      if (!final && i === lines.length - 1 && rows.length && rows[rows.length - 1].length < names.length) rows.pop();
      blocks.push({
        t: "table",
        head: names.map(read),
        rows: rows.map((row) => names.map((_, j) => read(row[j] ?? ""))),
        right: divider.map((d, j) => figureColumn(d, rows.map((row) => row[j] ?? ""))),
      });
    } else if (!final && line.trimStart().startsWith("|") && lines.slice(i).every((l) => l.trimStart().startsWith("|"))) {
      // The first lines of a table that is still being written.
      break;
    } else if (/^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
      flush();
      blocks.push({ t: "hr" });
    } else if (head) {
      flush();
      blocks.push({ t: "h", v: read(head[1]) });
    } else if (quote) {
      flush();
      blocks.push({ t: "quote", v: read(quote[1]) });
    } else if (bullet || numbered) {
      const kind = bullet ? "ul" : "ol";
      const n = numbered ? Number(numbered[1]) : 1;
      if (para.length || (list && (list.t !== kind || (gap && numbered && n === 1)))) flush();
      list ??= { t: kind, items: [], start: n };
      list.items.push(bullet ? bullet[1] : numbered![2]);
    } else if (list && /^\s{2,}/.test(lines[i])) {
      list.items[list.items.length - 1] += ` ${line.trim()}`;
    } else {
      if (list) flush();
      para.push(line.trim());
    }
    gap = false;
  }
  flush();
  return { blocks, sources: [...sources.values()].sort((a, b) => a.n - b.n) };
}
