import { test } from "node:test";
import assert from "node:assert/strict";
import {
  arrange,
  buildPriceNote,
  byBench,
  byDirection,
  filterRows,
  gapWords,
  queryFromView,
  scaleOf,
  viewFromQuery,
  type ExploreRow,
  type ExploreView,
} from "./explore";
import type { Credibility } from "./types";

const rows: ExploreRow[] = [
  { id: "a", name: "TCJA Full Extension", area: "TCJA / Individual", conventional: 4581.9, published: 4600, tier: "fitted", gapPct: 0.4 },
  { id: "b", name: "Biden Corporate 28%", area: "Corporate", conventional: -1310.9, published: -1347, tier: "reconstruction", gapPct: 29.1 },
  { id: "c", name: "Repeal EV Credits", area: "Climate / energy", conventional: -228.4, published: null, tier: null, gapPct: null },
  { id: "d", name: "Trump Corporate 15%", area: "Corporate", conventional: 1562.8, published: 673, tier: "out_of_sample", gapPct: 12.5 },
];

test("filtering matches every word against the name and the topic", () => {
  assert.deepEqual(filterRows(rows, "corporate").map((r) => r.id), ["b", "d"]);
  assert.deepEqual(filterRows(rows, "  corporate  trump ").map((r) => r.id), ["d"]);
  assert.deepEqual(filterRows(rows, "climate").map((r) => r.id), ["c"]);
  assert.equal(filterRows(rows, "").length, 4);
});

test("topic order keeps the export's groups; size order is one list by absolute effect", () => {
  assert.deepEqual(arrange(rows, "topic").map((g) => g.area), ["TCJA / Individual", "Corporate", "Climate / energy"]);
  const size = arrange(rows, "size");
  assert.equal(size.length, 1);
  assert.deepEqual(size[0].rows.map((r) => r.id), ["a", "d", "b", "c"]);
});

test("gap order is one list, largest audited gap first, null gaps last in incoming order", () => {
  const gap = arrange(rows, "gap");
  assert.equal(gap.length, 1);
  assert.equal(gap[0].area, null);
  assert.deepEqual(gap[0].rows.map((r) => r.id), ["b", "d", "a", "c"]);
  const withSecondNull: ExploreRow[] = [
    ...rows,
    { id: "e", name: "Carbon Tax $25/ton", area: "Climate / energy", conventional: -900, published: null, tier: null, gapPct: null },
  ];
  assert.deepEqual(arrange(withSecondNull, "gap")[0].rows.map((r) => r.id), ["b", "d", "a", "c", "e"]);
});

test("the benchmark filter keeps the chosen published status or tier", () => {
  assert.deepEqual(byBench(rows, "all").map((r) => r.id), ["a", "b", "c", "d"]);
  assert.deepEqual(byBench(rows, "published").map((r) => r.id), ["a", "b", "d"]);
  assert.deepEqual(byBench(rows, "preregistered").map((r) => r.id), ["d"]);
  assert.deepEqual(byBench(rows, "unfitted").map((r) => r.id), ["b"]);
  assert.deepEqual(byBench(rows, "calibrated").map((r) => r.id), ["a"]);
  assert.deepEqual(byBench(rows, "none").map((r) => r.id), ["c"]);
});

test("a row's gap says which run it measures, and names the years when they differ", () => {
  const cred = (own: Partial<Credibility>) => ({ own_row_official_billions: 1000, own_row_abs_pct_error: 10, ...own }) as Credibility;
  const same = cred({ own_row_window: "FY2025-2034", own_row_scored_window: "FY2025-2034" });
  assert.equal(gapWords(same, 1300, "FY2026-2035").label, "gap, same terms");
  // The same years as the row, and the same figure: the gap needs no explanation.
  const plain = cred({ own_row_window: "FY2026-2035", own_row_scored_window: "FY2026-2035" });
  assert.deepEqual(gapWords(plain, 1100, "FY2026-2035"), { label: "gap", title: null });
  // The figure is the row's own, but the published score covers other years.
  const apart = cred({ own_row_window: "FY2025-2034", own_row_scored_window: "FY2026-2035" });
  assert.deepEqual(gapWords(apart, 1100, "FY2026-2035"), {
    label: "gap",
    title: "The published figure covers FY2025-2034, and the calculator was run on FY2026-2035.",
  });
  // The check ran on other terms than the row, and on other years than the published score.
  const both = gapWords(apart, 700, "FY2026-2035");
  assert.equal(both.label, "gap in its check");
  assert.match(both.title ?? "", /^Measured with the calculator run on the published estimate's terms.+ The published figure covers FY2025-2034/);
  // The published figure is for a slightly different policy: never "matched", and the tooltip says so.
  const scope = { own_row_scope_differs: "It also counts the tariffs on drugs." };
  const said = "The two do not cover exactly the same policy.";
  const years = { own_row_window: "FY2025-2034", own_row_scored_window: "FY2025-2034" };
  const other = gapWords(cred({ ...years, ...scope }), 1300, "FY2026-2035");
  assert.equal(other.label, "gap in its check");
  assert.ok(other.title?.endsWith(said), other.title ?? "");
  assert.deepEqual(gapWords(cred({ own_row_window: "FY2026-2035", own_row_scored_window: "FY2026-2035", ...scope }), 1100, "FY2026-2035"), {
    label: "gap",
    title: said,
  });
});

test("bars share one scale, the largest figure of either kind", () => {
  assert.equal(scaleOf(rows), 4600);
  assert.equal(scaleOf([]), 1);
});

test("the direction filter and the URL view", () => {
  assert.deepEqual(byDirection(rows, "reduces").map((r) => r.id), ["b", "c"]);
  assert.deepEqual(byDirection(rows, "adds").map((r) => r.id), ["a", "d"]);
  assert.equal(byDirection(rows, "all").length, 4);
  assert.deepEqual(viewFromQuery("?show=reduces&sort=size"), { query: "", sort: "size", show: "reduces", bench: "all" });
  assert.deepEqual(viewFromQuery("?show=bogus&sort=x&q=tariff"), { query: "tariff", sort: "topic", show: "all", bench: "all" });
  assert.deepEqual(viewFromQuery("?bench=published&sort=gap"), { query: "", sort: "gap", show: "all", bench: "published" });
  assert.deepEqual(viewFromQuery("?bench=bogus"), { query: "", sort: "topic", show: "all", bench: "all" });
});

test("queryFromView serializes non-default view fields and round-trips through viewFromQuery", () => {
  assert.equal(queryFromView({ query: "", sort: "topic", show: "all", bench: "all" }), "");
  assert.equal(
    queryFromView({ query: "tariff", sort: "gap", show: "reduces", bench: "unfitted" }),
    "?q=tariff&show=reduces&bench=unfitted&sort=gap",
  );
  const views: ExploreView[] = [
    { query: "", sort: "topic", show: "all", bench: "all" },
    { query: "tariff", sort: "gap", show: "reduces", bench: "unfitted" },
    { query: "R&D credit", sort: "size", show: "adds", bench: "preregistered" },
    { query: "", sort: "gap", show: "all", bench: "calibrated" },
    { query: "SALT", sort: "topic", show: "all", bench: "none" },
  ];
  for (const view of views) {
    assert.deepEqual(viewFromQuery(queryFromView(view)), view);
  }
});

test("Explore warns when Build will list the policy at another figure (second review)", () => {
  const money = (v: number) => `${v < 0 ? "-" : "+"}$${Math.abs(v).toFixed(1)}B`;
  const note = buildPriceNote({ score: -245.9, source: "Treasury", cbo_published: true }, -309.76, money);
  assert.match(note, /-\$245\.9B, Treasury's published score, not the calculator's -\$309\.8B/);
  // Build opens on the calculator's total even where it scores only part of a package.
  assert.match(note, /^Build leads with the calculator's own total\. Beside it is a sum of list prices/);
  assert.match(
    buildPriceNote({ score: -148.8, source: "CBO/JCT (pub. 60557), Option 63", cbo_published: true }, -110.2, money),
    /-\$148\.8B, CBO and JCT's published score, not the calculator's/,
  );
  assert.equal(buildPriceNote({ score: -309.8, source: "Treasury" }, -309.76, money), "");
  assert.equal(buildPriceNote(null, -309.76, money), "");
  // Without a published score, Build lists the calculator's own figure, so there is nothing to explain.
  assert.equal(buildPriceNote({ score: -100, source: "This calculator (no published score)", cbo_published: false }, -50, money), "");
  // Build never adds up a score measured against the law before July 2025.
  const archived = { score: 692.8, source: "Tax Policy Center", cbo_published: true, status: { pre_2025_law: true } };
  assert.equal(buildPriceNote(archived, 600, money), "");
});
