import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { trackerIndex } from "./data";
import { STATUS, billNumber, congressEnd, congressNames, deficitEffect, dollars, statusNote } from "./tracker";
import type { TrackerRow } from "./types";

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

test("every status on the list has a name, and a law has its number", () => {
  for (const row of trackerIndex().rows) {
    assert.ok(row.status === null || STATUS[row.status], `${row.id}: ${row.status}`);
    assert.ok(row.reached === null || STATUS[row.reached], `${row.id}: ${row.reached}`);
    assert.equal(row.status === "enacted", row.law !== null, row.id);
    assert.equal(row.status === null, statusNote(row, null) === null, row.id);
  }
});

test("under a status stand its last step, how far a lapsed bill came, and the day of an older reading", () => {
  const row = {
    status: "passed_house",
    reached: null,
    law: null,
    latest_action_date: "2026-05-19",
    read_on: "2027-01-05",
  } as TrackerRow;
  assert.equal(statusNote(row, "2027-01-05"), "Last step 19 May 2026");
  assert.equal(statusNote(row, "2027-01-06"), "Last step 19 May 2026, as of 5 January 2027");
  const lapsed = { ...row, status: "lapsed", reached: "passed_house" };
  assert.equal(statusNote(lapsed, "2027-01-05"), "Passed House, last step 19 May 2026");
  const law = { ...row, status: "enacted", law: "119-21", latest_action_date: "2025-07-04" };
  assert.equal(statusNote(law, "2027-01-06"), "P.L. 119-21, 4 July 2025");
  const unread = { ...row, status: null, latest_action_date: null, read_on: null };
  assert.equal(statusNote(unread, "2027-01-05"), null);
});

test("the page names each Congress on the list and the day it ends", () => {
  const old = { number: 119, ends: "2027-01-03", over: true };
  const next = { number: 120, ends: "2029-01-03", over: false };
  assert.equal(congressNames([old]), "119th Congress");
  assert.equal(congressNames([old, next]), "119th and 120th Congresses");
  assert.equal(congressNames([{ ...next, number: 121 }]), "121st Congress");
  assert.equal(congressEnd({ ...old, over: false }), "The 119th Congress ends on 3 January 2027.");
  assert.equal(congressEnd(old), "The 119th Congress ended on 3 January 2027.");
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
