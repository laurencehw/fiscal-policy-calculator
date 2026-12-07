import { test } from "node:test";
import assert from "node:assert/strict";
import { billMoney, filterBills, showsAutoFigure } from "./tracker";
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

test("an automated figure shows only when confident, unwithheld and non-zero", () => {
  const base = { auto_ten_year_billions: -50, auto_confidence: "medium" };
  assert.equal(showsAutoFigure(row(base)), true);
  assert.equal(showsAutoFigure(row({ ...base, auto_confidence: "low" })), false);
  assert.equal(showsAutoFigure(row({ ...base, auto_ten_year_billions: 0 })), false);
  assert.equal(showsAutoFigure(row({ ...base, auto_ten_year_billions: null })), false);
  assert.equal(showsAutoFigure(row({ ...base, auto_withheld: ["a reason"] })), false);
});

test("resolutions get no experimental reading, and no low-confidence figure is ever listed", async () => {
  const { listsReading } = await import("./tracker");
  const { trackerGroups } = await import("./data");
  assert.equal(listsReading(row({ type: "hres" })), false);
  assert.equal(listsReading(row({ type: "hr" })), true);
  const { auto, autoLow } = trackerGroups();
  assert.ok([...auto, ...autoLow].every((r) => !["hres", "sres", "hconres", "sconres"].includes(r.type)));
  assert.ok(auto.every(showsAutoFigure));
});
