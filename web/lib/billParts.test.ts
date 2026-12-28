import assert from "node:assert/strict";
import test from "node:test";

import { otherPart, partsColumns, partsIntro, partsNote, SPLIT_BILLS } from "./billParts";
import { buildCatalog, preset, presets, scorecardEntries, views } from "./data";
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

test("a page for a whole bill or law shows parts that add up to its score", () => {
  const withParts = presets()
    .map((row) => ({ id: row.id, parts: views(row.id)?.parts }))
    .filter((page) => page.parts);
  assert.deepEqual(
    withParts.map((page) => page.id).sort(),
    ["keep-your-pay-act", "tcja-extension-no-salt-cap", "tcja-full-extension"],
  );
  for (const { id, parts } of withParts) {
    assert.ok(parts);
    const columns = partsColumns(parts);
    assert.ok(Math.abs(columns[0].total - score(id)!) < 0.05, id);
    for (const { name, amounts } of columns) assert.equal(amounts.length, parts.rows.length, `${id} ${name}`);
    for (const source of parts.sources) assert.ok(columns.some((column) => column.href === source.url), source.name);
    assert.ok(!`${partsIntro(parts)} ${partsNote(parts)}`.includes("undefined"));
  }
});

test("one published total on the bill's page is the score that Build has beside it", () => {
  const columns = partsColumns(views("keep-your-pay-act")!.parts!);
  const benchmark = buildCatalog().find((row) => row.build_id === "keep-your-pay-act")!;
  assert.ok(columns.slice(1).some(({ total }) => Math.abs(total - benchmark.score) < 0.05));
  assert.ok(columns.every(({ years }) => years === null), "every column covers the page's own years");
});

test("a source on other years has the calculator's amounts for its years in front of it", () => {
  const parts = views("tcja-full-extension")!.parts!;
  const columns = partsColumns(parts);
  assert.deepEqual(
    columns.map(({ name, years, href }) => [name, years, href !== null]),
    [
      ["Calculator", "2026–2035", false],
      ["Calculator", "2025–2034", false],
      ["Congressional Research Service", "2025–2034", true],
    ],
  );
  // The comparison on Accuracy runs on the same years and the same projection.
  const row = scorecardEntries().find((entry) => entry.policy_id === "tcja_full_extension")!;
  assert.ok(Math.abs(columns[1].total - row.model_10yr_billions) < 0.05);
  const note = partsNote(parts);
  assert.ok(note.includes("cover 2025 to 2034. There the extension starts in 2026, so those years hold nine years of costs."), note);
});

test("a source on other years without amounts of mine for them says which years it covers", () => {
  const parts = {
    whole: "bill",
    years: "2027-2036",
    rows: [{ name: "One", ten_year: 3, published: [2], same_years: [null] }],
    sources: [{ name: "House A", date: "2026-03-16", years: "2026-2035", starts: null, url: "https://example.test/a" }],
    note: "The order matters.",
  };
  assert.deepEqual(
    partsColumns(parts).map(({ name, years }) => [name, years]),
    [["Calculator", "2027–2036"], ["House A", "2026–2035"]],
  );
  assert.equal(
    partsNote(parts),
    "House A's figures are from 16 March 2026 and cover 2026 to 2035. Plus adds to the deficit. The order matters.",
  );
});

test("the sentences beside the parts name each organization and the day of its figures", () => {
  const source = (name: string, date: string) => ({ name, date, years: "2026-2035", starts: null, url: `https://example.test/${name}` });
  const parts = {
    whole: "bill",
    years: "2026-2035",
    rows: [{ name: "One", ten_year: 3, published: [2, 4], same_years: [null, null] }],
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
