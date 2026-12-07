import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { billMoney, filterBills } from "./tracker";
import { money } from "./format";
import type { TrackerRow } from "./types";

const row = (over: Partial<TrackerRow>): TrackerRow => ({ ...({} as TrackerRow), ...over });
const rows = [
  row({ id: "1", type: "hr", number: "1", title: "An act to provide for reconciliation", status: "enacted" }),
  row({ id: "2", type: "s", number: "2779", title: "Tax Cut for Striking Workers Act", status: "committee" }),
  row({ id: "3", type: "hr", number: "5810", title: "Federal Supervisor Education Act", status: "committee" }),
];

test("bills filter by number, by words in the title, and by status", () => {
  assert.deepEqual(filterBills(rows, "h.r. 5810", "").map((r) => r.id), ["3"]);
  assert.deepEqual(filterBills(rows, "s2779", "").map((r) => r.id), ["2"]);
  assert.deepEqual(filterBills(rows, "tax workers", "").map((r) => r.id), ["2"]);
  assert.deepEqual(filterBills(rows, "", "committee").map((r) => r.id), ["2", "3"]);
  assert.deepEqual(filterBills(rows, "act", "enacted").map((r) => r.id), ["1"]);
});

test("amounts that round to zero say so instead of printing a signed zero", () => {
  assert.equal(billMoney(0.04, money), "+ under $0.1B");
  assert.equal(billMoney(-0.01, money), "- under $0.1B");
  assert.equal(billMoney(0, money), "$0.0B");
  assert.equal(billMoney(3.3, money), "+$3.3B");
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
