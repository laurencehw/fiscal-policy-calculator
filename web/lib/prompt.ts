// The text of a problem set, read into paragraphs, lists and lines set apart. The assignments are written as plain
// text (classroom/assignments/*.yaml): a line at the margin is a paragraph, an indented line is set apart (a formula,
// say), and a marker starts an item, which goes on in the lines indented under it.

export type PromptBlock =
  | { t: "p"; text: string }
  /** Lines that stand on their own, such as a formula or a row of published figures. */
  | { t: "lines"; lines: string[] }
  | PromptList;
export type PromptList = { t: "list"; kind: "bullet" | "number" | "letter"; items: PromptItem[] };
/** `mark` is the marker as written ("2.", "(a)", "B)"), because the text around the list refers to it. */
export type PromptItem = { mark: string; blocks: PromptBlock[] };

const MARKER = /^(?:(-|•)|(\d+\.)|(\([a-z]\)|[A-Z]\)))\s+(?=\S)/;

const FIRST = /^(?:-|•|1\.|\(a\)|A\))/;

type Open = { list: PromptList; item: PromptItem; at: number; body: number };

export function parsePrompt(text: string): PromptBlock[] {
  const root: PromptBlock[] = [];
  /** The items still being written, outermost first. `at` is the column of the marker, `body` that of its text. */
  const open: Open[] = [];
  let apart: { block: { lines: string[] }; at: number } | null = null;
  let gap = false;

  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) {
      gap = true;
      apart = null;
      continue;
    }
    const at = raw.length - raw.trimStart().length;
    // A list starts with its first marker. "(d)" at the start of a line that goes on from the last one is only text.
    const found = MARKER.exec(line);
    const marker = found && (FIRST.test(found[0]) || open.some((o) => o.at === at)) ? found : null;

    if (marker) {
      const kind = marker[1] ? "bullet" : marker[2] ? "number" : "letter";
      while (open.length && at < open[open.length - 1].at) open.pop();
      const last = open[open.length - 1];
      const nested = last && at >= last.body;
      if (last && !nested && last.list.kind !== kind) open.pop();
      const item: PromptItem = { mark: marker[0].trim(), blocks: [{ t: "p", text: line.slice(marker[0].length) }] };
      const place = { at, body: at + marker[0].length };
      const beside = open[open.length - 1];
      if (beside && at < beside.body) {
        beside.list.items.push(item);
        Object.assign(beside, { item, ...place });
      } else {
        const list: PromptList = { t: "list", kind, items: [item] };
        (beside ? beside.item.blocks : root).push(list);
        open.push({ list, item, ...place });
      }
      apart = null;
    } else if (at > 0 && open.length) {
      // The deepest item whose text starts no further in than this line. A line that is out by a space is the last item's.
      while (open.length > 1 && at < open[open.length - 1].body) open.pop();
      const blocks = open[open.length - 1].item.blocks;
      const before = blocks[blocks.length - 1];
      if (before.t === "p" && !gap) before.text += ` ${line}`;
      else blocks.push({ t: "p", text: line });
    } else if (at > 0) {
      if (apart && at > apart.at) apart.block.lines[apart.block.lines.length - 1] += ` ${line}`;
      else if (apart) apart.block.lines.push(line);
      else {
        const block = { t: "lines" as const, lines: [line] };
        root.push(block);
        apart = { block, at };
      }
    } else {
      open.length = 0;
      apart = null;
      root.push({ t: "p", text: line });
    }
    gap = false;
  }
  return root;
}

/** Every word of the blocks in order, markers included, for checking that none is lost. */
export function promptWords(blocks: PromptBlock[]): string {
  return blocks
    .map((block) =>
      block.t === "p"
        ? block.text
        : block.t === "lines"
          ? block.lines.join(" ")
          : block.items.map((item) => `${item.mark} ${promptWords(item.blocks)}`).join(" "),
    )
    .join(" ")
    .replace(/\s+/g, " ")
    .trim();
}
