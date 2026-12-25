import { test } from "node:test";
import assert from "node:assert/strict";
import { byDate, changeReason, changeSentence, collapseSameDay, isNegligibleEstimate, recentChanges, type ChangeItem } from "./changes";
import { changes } from "./data";

function item(date: string, id: string, extra: Partial<ChangeItem> = {}): ChangeItem {
  return { date, category: "score", kind: "preset", id, title: id, old: -100, new: -102, href: `/explore/${id}`, ...extra };
}

test("the page lists the last 30 days, newest first", () => {
  const list = recentChanges([item("2026-09-01", "old"), item("2026-11-01", "b"), item("2026-11-05", "a")], "2026-11-06");
  assert.deepEqual(list.map((i) => i.id), ["a", "b"]);
  assert.deepEqual(byDate([item("2026-11-05", "a"), item("2026-11-05", "c"), item("2026-11-01", "b")]).map((g) => g.items.length), [2, 1]);
});

test("each kind gets its own sentence, and a score change is never called a refresh", () => {
  assert.match(changeSentence(item("2026-11-05", "a", { old_dynamic: -90, new_dynamic: -95 })), /from -\$100\.0B to -\$102\.0B; with macroeconomic feedback, from -\$90\.0B to -\$95\.0B/);
  assert.match(changeSentence(item("2026-11-05", "s", { category: "data", kind: "cbo_estimate", old: null, new: -40 })), /CBO published a ten-year estimate of -\$40\.0B/);
  assert.match(changeSentence(item("2026-11-05", "baseline", { category: "data", kind: "baseline", old: "January 2025", new: "February 2026" })), /January 2025 to February 2026/);
});

test("the exported changes file reads", () => {
  const file = changes();
  assert.ok(Array.isArray(file.items));
});

test("tiny CBO estimates are counted, not listed, and known moves carry a reason", () => {
  const tiny = { date: "2026-11-19", category: "data", kind: "cbo_estimate", id: "hr-1-119", title: "", old: null, new: 0, href: "" } as const;
  assert.equal(isNegligibleEstimate(tiny), true);
  assert.equal(isNegligibleEstimate({ ...tiny, new: 3.3 }), false);
  const donut = { date: "2026-11-19", category: "score", kind: "preset", id: "ss-donut-250k", title: "", old: -2700, new: -1794.7, href: "" } as const;
  assert.match(changeReason(donut)!.href, /pull\/262$/);
  for (const id of ["ctc-extension", "amt-extend-tcja-relief", "tcja-extension-no-salt-cap"]) {
    assert.match(changeReason(item("2026-12-25", id))!.href, /pull\/413$/, id);
  }
});

test("two steps for one preset on one day are listed once, from the first figure to the last", () => {
  const late = item("2026-11-17", "corp", { old: -1006.6, new: -968.8, old_dynamic: -1128.1, new_dynamic: -1085.9 });
  const early = item("2026-11-17", "corp", { old: -1310.9, new: -1006.6, old_dynamic: -1467.3, new_dynamic: -1128.1 });
  const out = collapseSameDay([late, early, item("2026-11-17", "other")]);
  assert.equal(out.length, 2);
  assert.deepEqual([out[0].old, out[0].new, out[0].old_dynamic, out[0].new_dynamic], [-1310.9, -968.8, -1467.3, -1085.9]);
});

test("a move only in the dynamic figure says the conventional score did not move", () => {
  const s = changeSentence(item("2026-11-25", "c", { old: -968.8, new: -968.8, old_dynamic: -1085.9, new_dynamic: -923.7 }));
  assert.match(s, /did not move \(-\$968\.8B\); with macroeconomic feedback, it moved from -\$1,085\.9B to -\$923\.7B/);
});

test("every preset move in the last export window carries a reason", () => {
  const file = changes();
  const missing = collapseSameDay(file.items)
    .filter((i) => i.kind === "preset" && i.date >= "2026-11-01")
    .filter((i) => !changeReason(i))
    .map((i) => `${i.date}:${i.id}`);
  assert.deepEqual(missing, []);
});
