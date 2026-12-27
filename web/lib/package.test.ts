import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, valuesArchetypes } from "./data";
import { addToPackage, besideListPrice, choose, contributions, covered, currentLawPackage, fromQuery, philosophyResult, philosophyTotal, publishedYearsNote, replacedBy, searchRows, setAside, tickedFor, towardTarget, total, undoReplacement, calculatorGap, sameBasis } from "./package";
import type { EstimateIdentity } from "./identity";

const rows = buildCatalog();

test("adding a policy twice does not duplicate the row", () => {
  let s = addToPackage(rows, [], "corporate-28pct").selected;
  const again = addToPackage(rows, s, "corporate-28pct");
  assert.deepEqual(again.selected, ["corporate-28pct"]);
  assert.deepEqual(again.replaced, []);
  const swapped = addToPackage(rows, s, "corporate-15pct");
  assert.deepEqual(swapped.selected, ["corporate-15pct"]);
  assert.deepEqual(swapped.replaced, ["corporate-28pct"]);
});

test("one policy per exclusive group", () => {
  let s = choose(rows, [], "corporate-28pct");
  s = choose(rows, s, "corporate-15pct");
  assert.deepEqual(s, ["corporate-15pct"]);
});

test("a broader policy drops and covers the ones it contains", () => {
  let s = choose(rows, [], "ctc-extension");
  s = choose(rows, s, "tcja-full-extension");
  assert.deepEqual(s, ["tcja-full-extension"]);
  assert.equal(covered(rows, s).get("ctc-extension"), "tcja-full-extension");
});

test("the total is the sum of list prices", () => {
  const s = ["tcja-full-extension", "corporate-28pct"];
  const expected = rows.filter((r) => s.includes(r.build_id)).reduce((a, r) => a + r.score, 0);
  assert.equal(total(rows, s), expected);
});

test("a share link drops unknown ids and conflicts", () => {
  assert.deepEqual(fromQuery(rows, "corporate-28pct,nope,corporate-15pct"), ["corporate-15pct"]);
  assert.deepEqual(fromQuery(rows, "tcja-full-extension,ctc-extension"), ["tcja-full-extension"]);
  assert.deepEqual(fromQuery(rows, null), []);
});

test("Build flags a row when the calculator is a quarter or more from the published price", () => {
  // Trump Corporate 15%: published +$673.1B, calculator +$1,562.8B.
  assert.deepEqual(calculatorGap(673.1, 1562.8).differs, true);
  // A published +$4,600B beside a calculator +$4,581.9B.
  const close = calculatorGap(4600, 4581.9);
  assert.equal(close.differs, false);
  assert.ok(close.share < 0.01);
  assert.equal(calculatorGap(-100, -125).differs, true);
  assert.equal(calculatorGap(-100, -124).differs, false);
  // Opposite signs always differ, however small the numbers.
  assert.equal(calculatorGap(11.4, -2).differs, true);
});

test("a search finds a policy by its name, its topic or the source of its list price", () => {
  const ids = (query: string) => searchRows(rows, query).map((r) => r.build_id);
  assert.equal(ids("").length, rows.length);
  assert.deepEqual(ids("rate 28%"), ["corporate-28pct"]);
  assert.ok(ids("medicare").includes("medicare-part-b-premiums"));
  // "Social Security" is the topic of a policy whose name says only "SS".
  assert.ok(ids("social security").includes("ss-cap-90pct"));
  assert.ok(ids("treasury").includes("top-rate-39-6"));
  assert.deepEqual(ids("no policy has these words"), []);
});

test("a score is set beside a list price in words only where the two are on the same terms", () => {
  const on = (window: string, baseline = ""): EstimateIdentity => ({ window, baseline }) as EstimateIdentity;
  const same = { listed: on("2026-2035"), model: on("FY2026-2035") };
  assert.deepEqual(besideListPrice({ score: -1500, cbo_range: null }, -749.7, same), { text: "my score is 50% smaller", far: true });
  assert.deepEqual(besideListPrice({ score: 311, cbo_range: null }, 506, same), { text: "my score is 63% larger", far: true });
  assert.deepEqual(besideListPrice({ score: 11.4, cbo_range: null }, -2, same), { text: "my score has the opposite sign", far: true });
  // Close together, or for other years: nothing to say.
  assert.equal(besideListPrice({ score: 350, cbo_range: null }, 365.7, same), null);
  assert.equal(besideListPrice({ score: -1410, cbo_range: null }, -899.6, { listed: on("calendar 2027-2036"), model: on("FY2026-2035") }), null);
  // A range gets a place and no percentage.
  assert.deepEqual(besideListPrice({ score: -100, cbo_range: [-100, -200] }, -103.7, null), { text: "my score is inside that range", far: false });
});

test("a line of the panel takes out the policy, or the archived one it stands in for", () => {
  const kept = rows.find((r) => r.build_id === "corporate-28pct")!;
  assert.deepEqual(tickedFor(["corporate-28pct", "salt-cap-repeal"], currentLawPackage(rows, ["corporate-28pct", "salt-cap-repeal"]), kept.build_id), ["corporate-28pct"]);
  const law = { ids: ["b"], zero: [], mapped: [{ id: "old-b", to: "b", reason: "", dropped: [] }], unscored: [] };
  assert.deepEqual(tickedFor(["a", "old-b"], law, "b"), ["old-b"]);
});

test("every ticked policy has a line: the ones current law keeps out of the total say so", () => {
  const ticked = ["corporate-28pct", "tcja-full-extension"];
  const law = currentLawPackage(rows, ticked);
  assert.deepEqual(setAside(rows, law), [{ id: "tcja-full-extension", label: "TCJA Full Extension", figure: "$0" }]);
  for (const r of rows.filter((x) => x.status?.pre_2025_law)) {
    const alone = currentLawPackage(rows, [r.build_id]);
    const lines = [...alone.ids.filter((id) => tickedFor([r.build_id], alone, id).length), ...setAside(rows, alone).map((x) => x.id)];
    assert.equal(lines.length, 1, `${r.build_id} has ${lines.length} lines`);
  }
});

test("replacedBy names the added policy and what it pushed out, and nothing for a plain untick", () => {
  const before = choose(rows, [], "corporate-28pct");
  const after = choose(rows, before, "corporate-15pct");
  assert.deepEqual(replacedBy(rows, before, after), { added: "corporate-15pct", dropped: ["corporate-28pct"] });
  assert.deepEqual(replacedBy(rows, after, []), { added: null, dropped: [] });
  const plain = choose(rows, before, "estate-repeal");
  assert.deepEqual(replacedBy(rows, before, plain).dropped, []);
  // A broader policy that contains a ticked one replaces it too.
  const ctc = choose(rows, [], "ctc-extension");
  const tcja = choose(rows, ctc, "tcja-full-extension");
  assert.deepEqual(replacedBy(rows, ctc, tcja), { added: "tcja-full-extension", dropped: ["ctc-extension"] });
});

test("undo restores the previous selection and keeps edits made since", () => {
  const before = choose(rows, choose(rows, [], "estate-repeal"), "corporate-28pct");
  const after = choose(rows, before, "corporate-15pct");
  const change = replacedBy(rows, before, after);
  assert.ok(change.added);
  const undone = undoReplacement(rows, after, { added: change.added!, dropped: change.dropped });
  assert.deepEqual([...undone].sort(), [...before].sort());
  const edited = choose(rows, after, "salt-cap-repeal");
  const kept = undoReplacement(rows, edited, { added: change.added!, dropped: change.dropped });
  assert.ok(kept.includes("salt-cap-repeal") && kept.includes("corporate-28pct") && !kept.includes("corporate-15pct"));
});

test("contribution bars share one scale and the target share is signed for a deficit cut", () => {
  const s = ["corporate-28pct", "estate-repeal"];
  const { rows: list, scale } = contributions(rows, s);
  assert.equal(list.length, 2);
  assert.equal(scale, Math.max(...list.map((r) => Math.abs(r.score))));
  assert.deepEqual(towardTarget(-750, 1000), { share: 0.75, remaining: 250 });
  assert.deepEqual(towardTarget(200, 1000), { share: -0.2, remaining: 1200 });
});

test("a percentage gap is printed only on the same window and baseline", () => {
  const a = { window: "FY2026-2035", baseline: "CBO Feb 2026" };
  assert.equal(sameBasis(a, { ...a }), true);
  assert.equal(sameBasis(a, { window: "FY2025–2034", baseline: "CBO Feb 2026" }), false);
  assert.equal(sameBasis(a, { window: "FY2026-2035", baseline: "CBO Jun 2024" }), false);
  // Unknown terms are not a match.
  assert.equal(sameBasis(null, a), false);
  assert.equal(sameBasis(a, { window: "", baseline: "" }), false);
});

test("a window written with or without FY is the same window", () => {
  assert.equal(sameBasis({ window: "FY2026-2035", baseline: "" }, { window: "2026-2035", baseline: "" }), true);
});

test("a list price names the years it covers once", () => {
  const listed = { kind: "published" as const, window: "FY2025-2034" };
  assert.equal(publishedYearsNote("Treasury", listed), ", for FY2025-2034");
  assert.equal(publishedYearsNote("CBO, Options 2025-2034, Option 62 alternative 1", listed), "");
  assert.equal(publishedYearsNote("Tax Foundation", { ...listed, window: "" }), "");
  assert.equal(publishedYearsNote("This calculator", { kind: "model", window: "FY2026-2035" }), "");
  assert.equal(publishedYearsNote("CBO", undefined), "");
});

test("a philosophy's line carries its list-price share and what it rules out", () => {
  for (const a of valuesArchetypes()) {
    const ids = a.picks.map((p) => p.policy_id);
    // The list-price total under "Your package" is the one the line quotes.
    const share = Math.round(towardTarget(total(rows, ids), a.gap_billions).share * 100);
    assert.ok(philosophyResult(a).startsWith(`${ids.length} policies, ${share}% of the target at list prices. Off limits: `), a.id);
    assert.ok(philosophyTotal(a).endsWith(a.off_the_table), a.id);
  }
  const one = { ...valuesArchetypes()[0], off_limits: [], off_the_table: "", gap_billions: 1000, total_billions: -500, target_pct_gdp: 3 };
  assert.equal(philosophyResult({ ...one, picks: one.picks.slice(0, 1) }), "1 policy, 50% of the target at list prices.");
  assert.equal(philosophyTotal(one), "At list prices, the package adds up to -$500.0B. Bringing the deficit to 3.0% of GDP takes a reduction of $1,000.0B over ten years.");
});

test("the Small government package raises no taxes", () => {
  const small = valuesArchetypes().find((a) => a.id === "small-government")!;
  assert.deepEqual(small.off_limits, ["tax increases"]);
  for (const p of small.picks) assert.equal(p.tags.direction, "cut_spending", p.policy_id);
});
