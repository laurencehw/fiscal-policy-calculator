import assert from "node:assert/strict";
import test from "node:test";

import { otherPart, SPLIT_BILLS } from "./billParts";
import { buildCatalog, preset, presets } from "./data";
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
