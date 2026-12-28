import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  DEFAULT_PAIR,
  MAX_COMPARE,
  STARTING_SETS,
  compareHref,
  difference,
  droppedSentences,
  parseIds,
  sharedAxis,
  toggleId,
  type CompareItem,
} from "./compare";

const known = new Set(["a", "b", "c", "d"]);

function item(id: string, values: number[], window = "FY2026-2035", baseline = "February 2026"): CompareItem {
  return {
    id,
    name: id.toUpperCase(),
    window,
    baseline,
    tenYear: values.reduce((sum, v) => sum + v, 0),
    years: values.map((value, i) => ({ year: 2026 + i, value })),
  };
}

test("ids are read in order, deduplicated, and unknown ones are dropped and named", () => {
  const parsed = parseIds("b, a,zzz,b", known);
  assert.deepEqual(parsed.ids, ["b", "a"]);
  assert.deepEqual(parsed.unknown, ["zzz"]);
  assert.deepEqual(parsed.refused, []);
  const lines = droppedSentences(parsed);
  assert.equal(lines.length, 1);
  assert.match(lines[0], /"zzz"/);
  assert.deepEqual(parseIds(["a", "c"], known).ids, ["a", "c"]);
  assert.deepEqual(parseIds(undefined, known), { ids: [], unknown: [], refused: [] });
});

test("a fourth id is refused, in the URL and in the picker", () => {
  const parsed = parseIds("a,b,c,d", known);
  assert.equal(parsed.ids.length, MAX_COMPARE);
  assert.deepEqual(parsed.refused, ["d"]);
  assert.match(droppedSentences(parsed).join(" "), /at most 3 .*"d"/);
  assert.deepEqual(toggleId(["a", "b", "c"], "d"), ["a", "b", "c"]);
  assert.deepEqual(toggleId(["a", "b", "c"], "b"), ["a", "c"]);
  assert.deepEqual(toggleId(["a"], "b"), ["a", "b"]);
  assert.equal(compareHref(["a", "b", "c", "d"]), "/compare?ids=a,b,c");
  assert.equal(compareHref([]), "/compare");
});

test("the shared axis covers every series and includes zero", () => {
  const items = [item("a", [-30, -40, -55]), item("b", [10, 120, 260]), item("c", [-5, 5])];
  const axis = sharedAxis(items);
  for (const it of items) {
    for (const row of it.years) {
      assert.ok(row.value >= axis.lo && row.value <= axis.hi, `${it.id} ${row.year} outside the axis`);
    }
  }
  assert.ok(axis.lo <= 0 && axis.hi >= 0);
  assert.deepEqual(sharedAxis([]).ticks.includes(0), true);
});

test("a pair scored for different years shows the reason and no difference", () => {
  const result = difference([item("a", [1, 2]), item("b", [3, 4], "FY2025-2034")]);
  assert.equal(result.drawn, false);
  assert.ok(!result.drawn && /different years/.test(result.reason));
  const baselines = difference([item("a", [1]), item("b", [2], "FY2026-2035", "June 2024")]);
  assert.ok(!baselines.drawn && /different baselines/.test(baselines.reason));
});

test("a pair on one window and baseline gets a difference; one or three never do", () => {
  const pair = difference([item("a", [-100, -200]), item("b", [-50, -50])]);
  assert.ok(pair.drawn);
  assert.equal(pair.drawn && pair.billions, 200);
  assert.match(pair.drawn ? pair.sentence : "", /"B" leaves the deficit \$200\.0B higher than "A" does/);
  assert.match(pair.drawn ? pair.sentence : "", /not the effect of doing both/);
  assert.equal(difference([item("a", [1])]).drawn, false);
  const three = difference([item("a", [1]), item("b", [2]), item("c", [3])]);
  assert.ok(!three.drawn && /no difference or total/.test(three.reason));
});

test("the default pair names two presets that exist", () => {
  const index = JSON.parse(
    fs.readFileSync(new URL("../../site_data/presets/index.json", import.meta.url), "utf8"),
  ) as {
    presets: { id: string; cbo_published: boolean; cbo_score: number | null; status?: { pre_2025_law?: boolean } | null }[];
  };
  const byId = new Map(index.presets.map((row) => [row.id, row]));
  for (const id of DEFAULT_PAIR) {
    const file = new URL(`../../site_data/presets/${id}.json`, import.meta.url);
    assert.ok(fs.existsSync(file), id);
    const info = byId.get(id);
    assert.ok(info, id);
    assert.ok(!info.status?.pre_2025_law, id);
    assert.equal(info.cbo_published, true, id);
    assert.notEqual(info.cbo_score, null, id);
    // Both carry their own published score with no constant fitted to it.
    const cred = JSON.parse(fs.readFileSync(file, "utf8")).conventional.credibility;
    assert.ok(cred.own_row_tier === "out_of_sample" || cred.own_row_tier === "reconstruction", id);
  }
});

test("each proposal that an empty page offers has a published score, and the calculator is not tuned to it", async () => {
  const { homeCandidates } = await import("./home");
  const allowed = new Set(homeCandidates().map((candidate) => candidate.id));
  assert.ok(STARTING_SETS.length >= 3);
  for (const { label, ids } of STARTING_SETS) {
    assert.ok(ids.length >= 2 && ids.length <= MAX_COMPARE, label);
    for (const id of ids) assert.ok(allowed.has(id), `${label}: ${id}`);
  }
});

test("Build's package link is offered only when every proposal survives into the package", async () => {
  const { buildPackageHref } = await import("./compareData");
  assert.equal(buildPackageHref(["top-rate-39-6", "corporate-28pct"]), "/build?policies=top-rate-39-6,corporate-28pct&basis=calculator");
  // Two alternatives for the same rate: Build keeps one, so no link.
  assert.equal(buildPackageHref(["corporate-28pct", "corporate-15pct"]), null);
  assert.equal(buildPackageHref(["corporate-28pct"]), null);
  assert.equal(buildPackageHref(["corporate-28pct", "no-such-proposal"]), null);
});

test("a card's gap drivers come only from approved explanations", async () => {
  const { compareCards } = await import("./compareData");
  const { missExplanations } = await import("./data");
  const approved = missExplanations();
  assert.ok(approved, "miss_explanations.json is exported");
  // A proposal with its own published row and no approved explanation names no driver.
  const index = JSON.parse(
    fs.readFileSync(new URL("../../site_data/presets/index.json", import.meta.url), "utf8"),
  ) as { presets: { id: string }[] };
  const unexplained = index.presets
    .map((row) => row.id)
    .filter((id) => {
      const file = new URL(`../../site_data/presets/${id}.json`, import.meta.url);
      const own = JSON.parse(fs.readFileSync(file, "utf8")).conventional.credibility.own_row_policy_id;
      return own && !approved!.rows[own];
    });
  assert.ok(unexplained.length > 0, "at least one published row has no approved explanation");
  for (const id of unexplained) assert.equal(compareCards([id])[0].gap ?? null, null, id);
  const [foreign] = compareCards(["gilti-reform"]);
  const gap = foreign.gap!;
  assert.ok(gap, "the foreign-profits proposal has an approved explanation");
  const row = approved!.rows.foreign_profits_full_rate;
  assert.deepEqual(gap.drivers, [...new Set(row.causes.map((cause) => cause.label))]);
  assert.equal(gap.href, "/audit#bench-foreign_profits_full_rate");
  // The card is FY2026-2035 and CBO's row FY2027-2036, so the check's own figure is given.
  assert.match(gap.check, /^On the published figure's own terms \(FY2027-2036\), the calculator scores -\$[\d,.]+B, 36\.1% from it\.$/);
  // The figure behind the insulin page is for a bill that did more than cap private plans' prices.
  const [insulin] = compareCards(["insulin-cap-universal"]);
  assert.match(insulin.gap!.check, /^On the published figure's own years \(FY2023-2032\).+ The two do not cover exactly the same policy\.$/);
  // CBO counts this relief inside a full extension of the 2017 law, and the check scores it alone.
  assert.match(
    compareCards(["amt-extend-tcja-relief"])[0].gap!.check,
    /^On the published figure's own years \(FY2025-2034\), the calculator scores \+\$[\d,.]+B, \d+\.\d% from it\. The two do not cover exactly the same policy\.$/,
  );
  // The Joint Committee's table for the estate bill opens a year before the check does.
  assert.match(
    compareCards(["estate-exemption-3-5m"])[0].gap!.check,
    /^The published figure covers FY2021-2031\. In its check, run on FY2022-2031 .*the calculator scores -\$[\d,.]+B, \d+\.\d% from it\. The two do not cover exactly the same policy\.$/,
  );
  // Every card with drivers maps to an approved row and only approved labels.
  for (const card of compareCards(Object.keys(approved!.rows).length ? ["corporate-15pct", "amt-extend-tcja-relief", "salt-cap-repeal"] : [])) {
    for (const label of card.gap?.drivers ?? []) assert.ok(Object.values(approved!.cause_labels).includes(label), label);
  }
});
