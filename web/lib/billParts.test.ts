import assert from "node:assert/strict";
import test from "node:test";

import { otherPart, partsIntro, partsNote, partsTotals, SPLIT_BILLS } from "./billParts";
import { buildCatalog, preset, presets, views } from "./data";
import { money, presetDisplayName } from "./format";
import { fromQuery } from "./package";

const score = (id: string) => preset(id)?.conventional.ten_year_deficit_impact ?? null;

test("each part of a bill points to the other one and to both in Build", () => {
  const rows = buildCatalog();
  const pages = presets();
  for (const { name, parts } of SPLIT_BILLS) {
    for (const [here, there] of [parts, [...parts].reverse()]) {
      const other = otherPart(here.id, rows, score);
      assert.ok(other);
      assert.equal(other.href, `/explore/${there.id}`);
      assert.equal(other.name, there.name);
      const page = pages.find((row) => row.id === here.id);
      assert.ok(page && presetDisplayName(page).startsWith(name), here.id);

      const both = new URL(other.togetherHref, "https://example.test").searchParams.get("policies");
      assert.deepEqual(new Set(fromQuery(rows, both)), new Set(parts.map((part) => part.id)));
    }
  }
});

test("the sentence on the whole bill adds up the pages' own figures", () => {
  const rows = buildCatalog();
  for (const { parts } of SPLIT_BILLS) {
    const mine = parts.reduce((sum, part) => sum + score(part.id)!, 0);
    const published = parts.reduce((sum, part) => sum + rows.find((row) => row.build_id === part.id)!.score, 0);
    const said = otherPart(parts[0].id, rows, score)!.total;
    assert.ok(said?.includes(`${money(mine)} by my scores`), said ?? "");
    assert.ok(said?.includes(`${money(published)} by `), said ?? "");
  }
});

test("without two published scores from one organization there is no sentence", () => {
  const [bill] = SPLIT_BILLS;
  const rows = bill.parts.map((part, i) => ({ build_id: part.id, score: 1, source: `House ${i}` }));
  assert.equal(otherPart(bill.parts[0].id, rows, () => 1)!.total, null);
});

test("a page that stands alone has no other part", () => {
  assert.equal(otherPart("millionaires-surtax-act", buildCatalog(), score), null);
});

test("a page for a whole bill shows parts that add up to its score", () => {
  const withParts = presets()
    .map((row) => ({ id: row.id, parts: views(row.id)?.parts }))
    .filter((page) => page.parts);
  assert.deepEqual(withParts.map((page) => page.id), ["keep-your-pay-act"]);
  for (const { id, parts } of withParts) {
    assert.ok(parts);
    const totals = partsTotals(parts);
    assert.ok(Math.abs(totals.mine - score(id)!) < 0.05, id);
    assert.equal(totals.published.length, parts.sources.length);
    for (const row of parts.rows) assert.equal(row.published.length, parts.sources.length, row.name);
    const benchmark = buildCatalog().find((row) => row.build_id === id)!;
    assert.ok(totals.published.some((amount) => Math.abs(amount - benchmark.score) < 0.05), id);
    assert.ok(!partsNote(parts).includes("undefined"));
  }
});

test("the sentences beside the parts name each organization and the day of its figures", () => {
  const source = (name: string, date: string) => ({ name, date, years: "2026-2035", url: `https://example.test/${name}` });
  const parts = {
    rows: [{ name: "One", ten_year: 3, published: [2, 4] }],
    sources: [source("House A", "2026-03-16"), source("House B", "2026-03-11")],
    note: "The order matters.",
  };
  assert.equal(
    partsIntro(parts),
    "The ten-year score, part by part, beside what House A and House B have for the same parts.",
  );
  assert.equal(
    partsNote(parts),
    "House A's figures are from 16 March 2026. House B's figures are from 11 March 2026. " +
      "Plus adds to the deficit. The order matters.",
  );
  assert.ok(partsIntro({ ...parts, sources: parts.sources.slice(0, 1) }).includes("what House A has for"));
  assert.equal(partsIntro({ ...parts, sources: [] }), "The ten-year score, part by part.");
});
