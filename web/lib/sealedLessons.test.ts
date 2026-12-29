import { test } from "node:test";
import assert from "node:assert/strict";
import { sealedBattery } from "./data";
import { cutLesson, gainsLesson } from "./sealedLessons";
import type { SealedBattery } from "./types";

const battery = sealedBattery()!;
const row = (id: string) => battery.rows.find((r) => r.case_id === id)!;

test("the lesson on the top-rate cut stands on the blind rows it names", () => {
  const { title, text } = cutLesson(battery)!;
  const cut = row("tf3_opt1_top_rate_35");
  const rise = row("tf3_opt4_top_rate_50");
  // "Understated by more than half", and "within 7%".
  assert.match(title, /understated by more than half/);
  assert.ok(cut.model_10yr_billions! / cut.published_10yr_billions < 0.5);
  assert.ok(rise.abs_percent_error! < 7);
  // Two points for the cut and thirteen for the rise.
  assert.ok(text.includes("$312.7B for the cut and $123.4B for the rise"), text);
});

test("the lesson on the gains rate gives Tax Foundation's own elasticity and claims no reason it does not print", () => {
  const { text } = gainsLesson(battery)!;
  assert.ok(Math.abs(row("tf3_opt8_cg_top_rate_30").model_10yr_billions!) < 50, "close to nothing");
  assert.ok(text.includes("Tax Foundation finds -$362.5B."), text);
  assert.ok(text.includes("0.79 as the lasting elasticity"), text);
  // Until 27 December 2026 the page said that Tax Foundation uses a lower one.
  assert.doesNotMatch(text, /Agersnap|lower/);
  assert.ok(text.endsWith("the calculator would give -$236.5B."), text);
});

test("a battery without the rows has no lesson about them", () => {
  const none = { ...battery, rows: [] } as SealedBattery;
  assert.equal(cutLesson(none), null);
  assert.equal(gainsLesson(none), null);
});
