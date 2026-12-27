import assert from "node:assert/strict";
import { test } from "node:test";
import { classroomAssignment, classroomIndex } from "./data";
import { parsePrompt, promptWords, type PromptBlock, type PromptList } from "./prompt";

/** A short picture of the blocks: a paragraph is P, lines set apart are L2, and a list is its markers. */
function shape(blocks: PromptBlock[]): string {
  return blocks
    .map((b) =>
      b.t === "p" ? "P" : b.t === "lines" ? `L${b.lines.length}` : `[${b.items.map((i) => `${i.mark}${i.blocks.length > 1 ? `{${shape(i.blocks.slice(1))}}` : ""}`).join(" ")}]`,
    )
    .join(" ");
}

test("a line at the margin is a paragraph, and an indented one is set apart", () => {
  const blocks = parsePrompt("Using the formula:\n  weight = [t / (1 - t)] x a\n  |Offset| = ETI x weight\n\nSet the rate.\nEnter the effect.");
  assert.equal(shape(blocks), "P L2 P P");
  assert.deepEqual(blocks[1], { t: "lines", lines: ["weight = [t / (1 - t)] x a", "|Offset| = ETI x weight"] });
});

test("an item goes on in the lines under it, and a list goes on over a blank line", () => {
  const blocks = parsePrompt("Three steps.\n1. Use the model to show\n   the path.\n\n2. Compare it.\n3. Write it up.\nThen stop.");
  assert.equal(shape(blocks), "P [1. 2. 3.] P");
  assert.deepEqual((blocks[1] as PromptList).items[0].blocks, [{ t: "p", text: "Use the model to show the path." }]);
});

test("a list inside an item belongs to it, and so does the paragraph after that list", () => {
  const blocks = parsePrompt("  1. Compare.\n  2. Tell the two apart:\n     - Partial\n     - General,\n       with prices\n     In theory it differs.\n  3. Write.");
  assert.equal(shape(blocks), "[1. 2.{[- -] P} 3.]");
  const inner = (blocks[0] as PromptList).items[1].blocks[1] as PromptList;
  assert.deepEqual(inner.items[1].blocks, [{ t: "p", text: "General, with prices" }]);
});

test("a marker in the middle of a sentence that was cut there is text", () => {
  const blocks = parsePrompt("1. Report: (a) taxes, (b) benefits, (c) net burden,\n   (d) the net rate.\n2. Compare.");
  assert.equal(shape(blocks), "[1. 2.]");
  assert.deepEqual((blocks[0] as PromptList).items[0].blocks, [{ t: "p", text: "Report: (a) taxes, (b) benefits, (c) net burden, (d) the net rate." }]);
});

test("a line set apart that is too long for its row is one line", () => {
  assert.deepEqual(parsePrompt("Steps:\n\n  Step 1: base = 2,240\n  Step 2: volume falls,\n    so the base = 2,173\n  Step 3: revenue"), [
    { t: "p", text: "Steps:" },
    { t: "lines", lines: ["Step 1: base = 2,240", "Step 2: volume falls, so the base = 2,173", "Step 3: revenue"] },
  ]);
});

test("a marker of another kind starts another list, and its marker is kept as written", () => {
  assert.equal(shape(parsePrompt("Two views:\nA) Owners pay\n   all of it\nB) Workers pay\n\n  - one\n  - two")), "P [A) B)] [- -]");
  assert.equal(shape(parsePrompt("This is because:\n\n  (a) one\n  (b) two")), "P [(a) (b)]");
});

const texts = classroomIndex().flatMap((row) =>
  classroomAssignment(row.id)!.exercises.flatMap((e) => [
    { id: `${e.id} question`, text: e.prompt },
    { id: `${e.id} insight`, text: e.insight },
    ...e.hints.map((h) => ({ id: `${e.id} hint ${h.level}`, text: h.text })),
  ]),
);

test("no word of an assignment is lost", () => {
  assert.ok(texts.length > 100);
  for (const { id, text } of texts) assert.equal(promptWords(parsePrompt(text)), text.replace(/\s+/g, " ").trim(), id);
});

// The assignments are written in folded YAML, which runs lines together unless they are indented under their paragraph.
test("no assignment has a list that runs on in one line, or one that skips a number", () => {
  const each = (blocks: PromptBlock[], see: (block: PromptBlock) => void) => {
    for (const block of blocks) {
      see(block);
      if (block.t === "list") for (const item of block.items) each(item.blocks, see);
    }
  };
  for (const { id, text } of texts) {
    each(parsePrompt(text), (block) => {
      if (block.t === "p") {
        assert.doesNotMatch(block.text, /(?:^|\s)1\. .*\s2\. |\sA\) .*\sB\) |Step 1: .*Step 2: /, `${id}: ${block.text.slice(0, 80)}`);
        assert.doesNotMatch(block.text, /\(a\) [^,;]*\s\(b\) /, `${id}: ${block.text.slice(0, 80)}`);
        assert.doesNotMatch(block.text, /[.?!] \d\. [A-Z]/, `${id}: ${block.text.slice(0, 80)}`);
      }
      if (block.t !== "list" || block.kind !== "number") return;
      assert.deepEqual(block.items.map((item) => item.mark), block.items.map((_, i) => `${i + 1}.`), id);
    });
  }
});
