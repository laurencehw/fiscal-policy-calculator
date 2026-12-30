import { test } from "node:test";
import assert from "node:assert/strict";
import { byDate, byReason, changeReason, changeSentence, collapseSameDay, recentChanges, scoreMove, type ChangeItem } from "./changes";
import { changes } from "./data";

function item(date: string, id: string, extra: Partial<ChangeItem> = {}): ChangeItem {
  return { date, category: "score", kind: "preset", id, title: id, old: -100, new: -102, href: `/explore/${id}`, ...extra };
}

test("the page lists the last 30 days, newest first", () => {
  const list = recentChanges([item("2026-09-01", "old"), item("2026-11-01", "b"), item("2026-11-05", "a")], "2026-11-06");
  assert.deepEqual(list.map((i) => i.id), ["a", "b"]);
  assert.deepEqual(byDate([item("2026-11-05", "a"), item("2026-11-05", "c"), item("2026-11-01", "b")]).map((g) => g.items.length), [2, 1]);
});

test("a new projection and a bill on the tracker each get their own sentence", () => {
  assert.match(changeSentence(item("2026-11-05", "s", { category: "data", kind: "cbo_listed", old: null, new: null })), /I added CBO's estimate of this bill/);
  assert.match(
    changeSentence(item("2026-11-05", "baseline", { category: "data", kind: "baseline", old: "January 2025", new: "February 2026" })),
    /moved from CBO's January 2025 projection to its February 2026 one\./,
  );
});

test("the exported changes file reads", () => {
  const file = changes();
  assert.ok(Array.isArray(file.items));
});

test("known moves carry a reason", () => {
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

test("a pair of figures says so where the score did not move", () => {
  assert.deepEqual(scoreMove(-100, -102), { before: "-$100.0B", after: "-$102.0B", moved: true });
  assert.deepEqual(scoreMove(-968.8, -968.8), { before: "-$968.8B", after: "No change", moved: false });
  // Less than the last digit on the page is no move. An export without the pair has nothing to show.
  assert.equal(scoreMove(-968.81, -968.84)!.after, "No change");
  assert.equal(scoreMove(undefined, undefined), null);
});

test("scores that moved for one reason are listed together, and none is left out", () => {
  const file = changes();
  for (const { date, items } of byDate(collapseSameDay(file.items))) {
    const scores = items.filter((i) => i.kind === "preset");
    const groups = byReason(scores, file.items);
    assert.deepEqual(groups.flatMap((g) => g.scores.map((i) => i.id)).sort(), scores.map((i) => i.id).sort(), date);
    const reasons = groups.map((g) => g.reason?.text ?? "");
    assert.equal(new Set(reasons).size, reasons.length, date);
  }
  // Two proposals share a reason, and a third has its own.
  const day = ["corporate-15pct", "corporate-28pct", "gilti-reform"].map((id) => item("2026-12-23", id));
  assert.deepEqual(byReason([day[0], day[2], day[1]]).map((g) => g.scores.map((i) => i.id)), [["corporate-15pct", "corporate-28pct"], ["gilti-reform"]]);
});

test("every preset move in the last export window carries a reason", () => {
  const file = changes();
  const missing = collapseSameDay(file.items)
    .filter((i) => i.kind === "preset" && i.date >= "2026-11-01")
    .filter((i) => !changeReason(i, file.items))
    .map((i) => `${i.date}:${i.id}`);
  assert.deepEqual(missing, []);
});

test("a page whose score had moved earlier on 29 December gives both reasons, and the others the one", () => {
  const reason = (id: string) => changeReason(item("2026-12-29", id))!.text;
  const second = /\. The total with economic feedback moved for a second reason\. How much people would work now comes from /;
  assert.match(reason("salt-cap-40k-permanent"), /^Since 2026 people who itemize /);
  for (const id of ["salt-cap-40k-permanent", "ctc-expansion-2021", "eitc-childless-expansion"]) assert.match(reason(id), second);
  for (const id of ["mortgage-deduction-eliminate", "salt-deduction-eliminate", "working-americans-tax-cut"])
    assert.match(reason(id), /^The view with economic feedback counts how much more or less people would work\. .* The score itself did not move$/);
});

test("the household file's new mix of incomes comes last where a page had moved earlier that day", () => {
  const reason = (id: string) => changeReason(item("2026-12-29", id))!;
  const mix = /(^|\. )People report too little of their pensions, benefits, profits and capital gains to the survey /;
  for (const id of ["senior-deduction-permanent", "tips-deduction-permanent", "top-rate-39-6", "ss-donut-250k"]) {
    assert.match(reason(id).text, /^People report too little /, id);
    assert.match(reason(id).href, /pull\/485$/, id);
  }
  for (const [id, first] of [["millionaire-surtax-5pp", 482], ["american-family-act-child-credit", 475], ["keep-your-pay-act", 476]] as const) {
    assert.match(reason(id).text, mix, id);
    assert.doesNotMatch(reason(id).text, /^People report/, id);
    assert.ok(reason(id).href.endsWith(`/pull/${first}`), id);
  }
  // Two pages moved by less than the half percent that lists a page, so this step is not among their reasons.
  for (const id of ["salt-cap-40k-permanent", "salt-deduction-eliminate"]) assert.doesNotMatch(reason(id).text, mix, id);
});

test("the day the returns got CBO's incomes of each year, each page says which way its score went", () => {
  const listed = collapseSameDay(changes().items)
    .filter((i) => i.kind === "preset" && i.date === "2026-12-30")
    .filter((i) => /^The tax returns behind this score are the IRS's for 2023, /.test(changeReason(i)?.text ?? ""));
  assert.ok(listed.length >= 15, `${listed.length} pages`);
  for (const i of listed) {
    const { text, href } = changeReason(i)!;
    assert.ok(href.endsWith("/pull/486"), i.id);
    const said = text.match(/(raises|costs) (?:a little )?(more|less)(?=$|\. )/);
    assert.ok(said, `${i.id}: ${text.slice(-90)}`);
    assert.equal(said[1] === "costs", Number(i.new) > 0, i.id);
    assert.equal(said[2] === "more", Math.abs(Number(i.new)) > Math.abs(Number(i.old)), i.id);
  }
});

test("on the day of the new view with economic feedback, a score that moved still needs its own reason", () => {
  const moved = (id: string, extra: Partial<ChangeItem> = {}) =>
    item("2026-12-28", id, { old: -100, new: -100, old_dynamic: -110, new_dynamic: -120, ...extra });
  assert.match(changeReason(moved("corporate-28pct"))!.text, /^The view with economic feedback is worked out anew/);
  for (const id of ["tariff-universal-10pct", "tariffs-end-metals"]) {
    assert.match(changeReason(moved(id))!.text, /CBO's own estimate of what tariffs do/, id);
  }
  // A page that had moved earlier that day says that first, and links to it.
  const twice = changeReason(moved("top-rate-39-6", { old: -80 }))!;
  assert.match(twice.text, /^The income that a rate change falls on.*The total with economic feedback moved for a second reason\./);
  assert.match(twice.href, /pull\/458$/);
  assert.equal(changeReason(moved("corporate-28pct", { old: -80 })), null);
  assert.equal(changeReason({ ...moved("corporate-28pct"), date: "2026-12-29" }), null);
  // Every page has one, and only pages whose score moved before have the second sentence.
  const day = collapseSameDay(changes().items).filter((i) => i.kind === "preset" && i.date === "2026-12-28");
  for (const i of day) assert.equal(/second reason/.test(changeReason(i)!.text), i.old !== i.new, i.id);
});

test("a score that moves on the day of a new CBO projection has that as its reason, unless one is written for it", () => {
  const move = item("2027-02-20", "baseline", { category: "data", kind: "baseline", old: "February 2026", new: "February 2027", href: "/methods" });
  const score = item("2027-02-20", "corporate-28pct");
  assert.equal(changeReason(score, [move, score])!.text, "The score is now on CBO's February 2027 projection and the ten fiscal years that go with it");
  assert.equal(changeReason(score, [move, score])!.href, "/methods");
  // Another day, or no new projection: a reason has to be written.
  assert.equal(changeReason(item("2027-02-21", "corporate-28pct"), [move]), null);
  assert.equal(changeReason(score, [score]), null);
  // A written reason comes first, and the projection itself needs none.
  assert.match(changeReason(item("2026-12-25", "ctc-extension"), [{ ...move, date: "2026-12-25" }])!.href, /pull\/413$/);
  assert.equal(changeReason(move, [move]), null);
});
