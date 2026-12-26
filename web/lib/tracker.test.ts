import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { trackerIndex } from "./data";
import { STATUS, billNumber, deficitEffect, dollars } from "./tracker";

test("a bill's number reads the way Congress writes it", () => {
  assert.equal(billNumber({ type: "hr", number: "1834" }), "H.R. 1834");
  assert.equal(billNumber({ type: "s", number: "2" }), "S. 2");
  assert.equal(billNumber({ type: "hjres", number: "25" }), "H.J.Res. 25");
});

test("CBO's millions read in the unit a reader would use, with the deficit's sign", () => {
  assert.equal(deficitEffect(3_394_444), "+$3,394B");
  assert.equal(deficitEffect(12_750), "+$12.8B");
  // CBO printed this one rounded to billions, so no decimal is added.
  assert.equal(deficitEffect(66_000), "+$66B");
  assert.equal(deficitEffect(944), "+$944M");
  assert.equal(deficitEffect(-117), "-$117M");
  assert.equal(deficitEffect(0), "No net change");
  assert.equal(dollars(21_401), "$21.4B");
});

test("every bill on the list has a status the page can name, and a law has its number", () => {
  for (const row of trackerIndex().rows) {
    assert.ok(STATUS[row.status], `${row.id}: ${row.status}`);
    assert.equal(row.status === "enacted", row.law !== null, row.id);
  }
});

test("tracker module exports no helper for automated readings", async () => {
  const mod = await import("./tracker");
  assert.equal("showsAutoFigure" in mod, false);
  assert.equal("listsReading" in mod, false);
  assert.equal("NO_READING_TYPES" in mod, false);
});

test("no page, component or lib file mentions experimental readings, withheld figures or mapping confidence", () => {
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const self = path.resolve(fileURLToPath(import.meta.url));
  const walk = (dir: string): string[] => {
    const out: string[] = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) out.push(...walk(full));
      else if (/\.(ts|tsx)$/.test(entry.name)) out.push(full);
    }
    return out;
  };
  const files = ["app", "components", "lib"].flatMap((sub) => walk(path.join(webDir, sub)));
  for (const file of files) {
    if (path.resolve(file) === self) continue;
    const source = fs.readFileSync(file, "utf8");
    const rel = path.relative(webDir, file);
    // "withheld" on its own is the band gate's word for a class band it does not show, so only the tracker phrases are barred.
    assert.doesNotMatch(source, /\bexperimental\b|mapping confidence|withheld (figure|reading|score|estimate)s?/i, rel);
  }
});
