import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

const STYLESHEET = fileURLToPath(new URL("../app/globals.css", import.meta.url));

/** The lines that open a block which is never closed, and those that close one which was never opened. */
function unbalanced(css: string): string[] {
  const withoutComments = css.replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.replace(/[^\n]/g, " "));
  const open: string[] = [];
  const problems: string[] = [];
  withoutComments.split("\n").forEach((line, index) => {
    for (const character of line) {
      if (character === "{") open.push(`line ${index + 1} opens a block that is never closed: ${line.trim()}`);
      if (character === "}" && !open.pop()) problems.push(`line ${index + 1} closes a block that was never opened`);
    }
  });
  return [...problems, ...open];
}

test("every block in the stylesheet is closed", () => {
  // The build closes an open block at the end of the file by itself. When that block is "@media (max-width: 720px)",
  // every rule below it applies on phones only, and nothing says so.
  assert.deepEqual(unbalanced(fs.readFileSync(STYLESHEET, "utf8")), []);
});

test("the check sees a block that is left open, and one closed twice", () => {
  assert.equal(unbalanced("@media print {\n  .a { color: red; }\n.b { color: blue; }\n").length, 1);
  assert.equal(unbalanced(".a { color: red; } }\n").length, 1);
  assert.equal(unbalanced("/* { */\n.a { color: red; }\n").length, 0);
});
