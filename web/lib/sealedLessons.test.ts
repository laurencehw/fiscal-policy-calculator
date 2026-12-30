import { test } from "node:test";
import assert from "node:assert/strict";
import { sealedBattery } from "./data";
import { POINT_BEFORE_RESPONSES, cutLesson, gainsLesson } from "./sealedLessons";
import type { SealedBattery } from "./types";

const battery = sealedBattery()!;
const row = (id: string) => battery.rows.find((r) => r.case_id === id)!;

test("the lesson on the top-rate cut stands on the blind rows it names", () => {
  const { title, text } = cutLesson(battery)!;
  const cut = row("tf3_opt1_top_rate_35");
  const rise = row("tf3_opt4_top_rate_50");
  assert.match(title, /cut in the top rate comes out too small, and the rise too large/);
  assert.ok(cut.model_10yr_billions! < cut.published_10yr_billions);
  assert.ok(rise.model_10yr_billions! < rise.published_10yr_billions);
  assert.ok(text.includes("50% under on the cut and 27% over on the rise"), text);
  // Two points for the cut and thirteen for the rise.
  assert.ok(text.includes("$312.7B a point for the cut to 35% and $123.4B a point for the rise to 50%"), text);
  // One amount for a point, up or down.
  const each = [cut.model_10yr_billions! / 2, -rise.model_10yr_billions! / 13];
  assert.ok(Math.abs(each[0] - each[1]) < 0.05, String(each));
  assert.ok(text.includes("the calculator has $157.0B for each point of the top rate, up or down"), text);
  // "About two-thirds", and "the response is not the main reason".
  const base = (POINT_BEFORE_RESPONSES * 2) / cut.published_10yr_billions;
  assert.ok(base > 0.62 && base < 0.7, String(base));
  const gap = cut.published_10yr_billions - cut.model_10yr_billions!;
  assert.ok((POINT_BEFORE_RESPONSES * 2 - cut.model_10yr_billions!) / gap < 0.4);
});

test("the lesson on the gains rate gives Tax Foundation's own elasticity and claims no reason it does not print", () => {
  const { text } = gainsLesson(battery)!;
  assert.ok(Math.abs(row("tf3_opt8_cg_top_rate_30").model_10yr_billions!) < 50, "close to nothing");
  assert.ok(text.includes("Tax Foundation finds -$362.5B."), text);
  assert.ok(text.includes("0.79 as the lasting elasticity"), text);
  // Until 27 December 2026 the page said that Tax Foundation uses a lower one.
  assert.doesNotMatch(text, /Agersnap|lower/);
  assert.ok(text.endsWith("the calculator would give -$208.8B."), text);
});

test("a battery without the rows has no lesson about them", () => {
  const none = { ...battery, rows: [] } as SealedBattery;
  assert.equal(cutLesson(none), null);
  assert.equal(gainsLesson(none), null);
});
