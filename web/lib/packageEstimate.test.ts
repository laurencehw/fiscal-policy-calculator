// Review task 02 (12 Dec 2026): one selected estimate drives every output.
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCatalog, packageJoint, preset, valuesArchetypes } from "./data";
import { currentLawNotes, currentLawPackage, fromQuery } from "./package";
import { estimateIdentity } from "./identity";
import { packageBrief } from "./packageBrief";
import { basisName, basisWords, coverageWords, defaultBasis, estimateNotes, oldConventionDiffers, onPackageBaseline, packageEstimate, parseBasis, totalKind, type Basis } from "./packageEstimate";
import { packageCsv, packageSvg } from "./packageExport";

const rows = buildCatalog();
const joint = packageJoint();
const calculator: Record<string, number> = {};
for (const r of rows) {
  const v = preset(r.build_id)?.conventional?.ten_year_deficit_impact;
  if (typeof v === "number") calculator[r.build_id] = v;
}
const colors = { ink: "#000", muted: "#555", rule: "#ccc", adds: "#a00", reduces: "#00a", paper: "#fff" };

function est(ids: string[], basis: Basis | null = null, catalog = rows) {
  const selected = fromQuery(catalog, ids.join(","));
  const law = currentLawPackage(catalog, selected);
  return packageEstimate({
    rows: catalog,
    selected,
    law,
    lawNotes: currentLawNotes(catalog, law),
    calculator,
    joint,
    basis,
    budgetWindow: "FY2026-2035",
    baseline: "CBO February 2026 baseline",
    snapshot: "test",
  });
}

test("the words over the total name whose figures it adds up and how many it covers", () => {
  const mixed = est(["corporate-28pct", "medicare-part-b-premiums"]);
  assert.equal(`${basisWords(mixed)} · ${coverageWords(mixed)}`, "Calculator · conventional · FY2026-2035 · 1 of 2 scored");
  const list = est(["corporate-28pct", "medicare-part-b-premiums"], "list");
  assert.equal(`${basisWords(list)} · ${coverageWords(list)}`, "Published estimates · each for its own years · 2 of 2 priced");
});

test("a package of archived policies alone adds nothing or has no total, and neither is a figure", () => {
  const archived = (kind: string | undefined) => rows.find((r) => r.status?.pre_2025_law && r.status.current_law?.kind === kind)!.build_id;
  assert.equal(totalKind(est(["corporate-28pct"])), "figures");
  assert.equal(totalKind(est([archived("already_law")])), "nothing");
  assert.equal(totalKind(est([archived("already_law"), "corporate-28pct"])), "figures");
  const unscored = rows.filter((r) => est([r.build_id]).coverage.of > 0 && !est([r.build_id]).counted.length);
  assert.ok(unscored.length > 0);
  for (const r of unscored) assert.equal(totalKind(est([r.build_id])), "none", r.build_id);
  // One that is already law and one without a score: $0, and a subtotal.
  const mixed = est([archived("already_law"), unscored[0].build_id]);
  assert.equal(totalKind(mixed), "nothing");
  assert.equal(mixed.subtotal, true);
});

const r1 = (x: number) => Math.round(x * 10) / 10;

/** The total each output carries, read back out of the output itself. */
function exported(e: ReturnType<typeof est>) {
  const csv = packageCsv(rows, e, calculator, { link: "x", dated: "" });
  const selectedLine = csv.trim().split("\n").find((l) => l.startsWith("selected_total,"))!;
  const csvTotal = Number(selectedLine.split(",").at(-2));
  const { svg } = packageSvg(e, 640, colors);
  return { csv, csvTotal, svg };
}

test("one policy reads the same conventional figure as its own page", () => {
  const e = est(["corporate-28pct"]);
  assert.equal(e.basis, "calculator");
  assert.equal(e.value, calculator["corporate-28pct"]);
  assert.equal(r1(e.value), -899.6);
  assert.equal(e.other?.basis, "list");
  assert.equal(r1(e.other!.value), -1410.0);
  // Adding a second policy keeps the basis and the labels.
  const two = est(["corporate-28pct", "top-rate-39-6"]);
  assert.equal(two.basis, "calculator");
  assert.equal(basisName(two), "Calculator total, FY2026-2035");
});

test("estate repeal plus the foreign-profits tax: the calculator total is never replaced by the list sum", () => {
  const e = est(["estate-repeal", "gilti-reform"]);
  assert.equal(e.basis, "calculator");
  assert.ok(e.oppositeSign);
  const { csvTotal, svg } = exported(e);
  assert.equal(csvTotal, r1(e.value));
  assert.ok(e.value > 0 && e.other!.value < 0);
  assert.ok(svg.includes(`Calculator total, FY2026-2035</text>`));
  assert.ok(svg.includes(`+$${r1(e.value).toFixed(1)}B</text>`));
  const warning = estimateNotes(e).find((n) => /point the other way/.test(n))!;
  assert.match(warning, /reduce the deficit by \$/);
  assert.match(warning, /largest difference is/);
});

test("top rate plus mortgage repeal: one of two scored, and the unscored row is named", () => {
  const e = est(["top-rate-39-6", "mortgage-deduction-eliminate"]);
  assert.equal(e.basis, "calculator");
  assert.equal(e.subtotal, true);
  assert.deepEqual(e.coverage, { scored: 1, of: 2 });
  const text = estimateNotes(e).join(" ");
  assert.match(text, /1 of 2 scored/);
  assert.match(text, /not a score of the whole package/);
  assert.match(basisName(e), /\(subtotal\)/);
});

test("drug negotiation plus 28%: the calculator's own price is never called published", () => {
  const e = est(["drug-negotiation-expand", "corporate-28pct"], "list");
  assert.equal(e.producer, "Published estimates and this calculator");
  assert.equal(basisName(e), "Sum of published and calculated list prices");
  assert.equal(r1(e.value), r1(calculator["drug-negotiation-expand"] - 1410.0));
  const notes = estimateNotes(e).join(" ");
  assert.match(notes, /Expand Drug Negotiation has no published score on file, so its list price is the calculator's own score\./);
  assert.doesNotMatch(notes, /published figures|published estimate:/);
  const { csv, svg } = exported(e);
  assert.match(csv, /drug-negotiation-expand,[^\n]*,This calculator \(no published score\),,calculator,/);
  assert.match(csv, /corporate-28pct,[^\n]*,published,/);
  assert.ok(svg.includes("Sum of published and calculated list prices"));
  // The paragraph a reader copies says who stands behind which part.
  assert.match(
    packageBrief(e, { link: "x", dated: "today" }),
    /the sum of standalone published estimates from Tax Foundation, plus the calculator's own score of 1 policy that has no published one, added up by the Fiscal Policy Calculator\./,
  );
});

test("a package nobody has scored any part of has one total, the calculator's", () => {
  const ids = ["aca-ptc-repeal", "charitable-deduction-cap"];
  for (const basis of [null, "calculator", "list"] as (Basis | null)[]) {
    const e = est(ids, basis);
    assert.equal(e.basis, "calculator", `${basis}`);
    assert.equal(e.other, null, `${basis}`);
    assert.equal(r1(e.value), r1(calculator[ids[0]] + calculator[ids[1]]));
    assert.doesNotMatch(exported(e).csv, /other_total/);
  }
  // One published price among them brings the second total back.
  assert.equal(est([...ids, "corporate-28pct"]).other?.basis, "list");
});

test("two policies nobody has scored are named together beside a published one", () => {
  const e = est(["aca-ptc-repeal", "charitable-deduction-cap", "corporate-28pct"], "list");
  assert.match(
    estimateNotes(e).join(" "),
    /Repeal ACA Premium Credits and Cap Charitable Deduction have no published scores on file, so their list prices are the calculator's own scores\./,
  );
  assert.match(packageBrief(e, { link: "x", dated: "today" }), /plus the calculator's own scores of 2 policies that have no published one, added up/);
});

test("estate repeal paid for by chained CPI and less foreign aid: a zero list total gets dollars, never a percentage", () => {
  const e = est(["estate-repeal", "chained-cpi-mandatory", "international-affairs-funding"]);
  const list = e.basis === "list" ? e.value : e.other!.value;
  assert.equal(Math.abs(r1(list)), 0);
  assert.doesNotMatch(estimateNotes(e).join(" "), /%|Infinity|NaN/);
});

test("top rate plus SALT: every visible total reconciles with its components", () => {
  const e = est(["top-rate-39-6", "salt-cap-repeal"]);
  assert.equal(e.interactions.length, 1);
  const parts = e.components.reduce((s, c) => s + c.amount, 0) + e.interactions.reduce((s, o) => s + o.billions, 0);
  assert.ok(Math.abs(parts - e.value) < 1e-9);
  assert.equal(r1(e.value), 747.5);
  assert.equal(r1(e.other!.value), 670.4);
});

test("every two-policy package: each export carries the selected total, never only the other one", () => {
  let pairs = 0;
  let reversals = 0;
  for (let i = 0; i < rows.length; i++) {
    for (let j = i + 1; j < rows.length; j++) {
      const ids = [rows[i].build_id, rows[j].build_id];
      if (fromQuery(rows, ids.join(",")).length !== 2) continue;
      for (const basis of [null, "calculator", "list"] as (Basis | null)[]) {
        const e = est(ids, basis);
        const { csvTotal, svg } = exported(e);
        assert.equal(csvTotal, r1(e.value), `${ids} ${basis}: CSV`);
        assert.ok(svg.includes(basisName(e)), `${ids} ${basis}: chart name`);
        if (e.oppositeSign) assert.ok(estimateNotes(e).some((n) => /point the other way/.test(n)), `${ids}: no warning`);
      }
      pairs++;
      const d = est(ids);
      if (d.oppositeSign && d.basis === "calculator" && !d.subtotal) reversals++;
    }
  }
  assert.ok(pairs > 1000, `${pairs}`);
  assert.ok(reversals > 0);
});

test("the basis survives a link, and old links say what changed", () => {
  assert.equal(parseBasis("list"), "list");
  assert.equal(parseBasis("nonsense"), null);
  assert.equal(defaultBasis(["mortgage-deduction-eliminate"], calculator), "list");
  // Before 12 Dec 2026 a partly scored package led with the list sum.
  assert.equal(oldConventionDiffers(["top-rate-39-6", "mortgage-deduction-eliminate"], calculator, "calculator"), true);
  assert.equal(oldConventionDiffers(["top-rate-39-6", "corporate-28pct"], calculator, "calculator"), false);
});

const brief = (e: ReturnType<typeof est>) => packageBrief(e, { link: "x", dated: "today" });
const tag = estimateIdentity({ budget_window: "FY2026-2035", baseline_vintage: "February 2026", credibility: null }, "model");

test("a total with a live tariff in it names the tariffs in force beside the baseline", () => {
  const against = "CBO February 2026 baseline, with the tariffs in force in December 2026";
  const mixed = est(["corporate-28pct", "tariffs-end-metals"]);
  assert.equal(mixed.baseline, against);
  assert.equal(mixed.scoredAgainst?.current, true);
  assert.match(exported(mixed).csv, new RegExp(`Baseline: ${against}\\. Law`));
  assert.ok(brief(mixed).includes(`measured against the ${against}: `));
  // Both scores start from today's law, so the total rests on one baseline.
  assert.match(estimateNotes(mixed)[0], /for the same years and baseline/);
  assert.equal(onPackageBaseline(tag, mixed).baseline, "CBO Feb 2026 baseline, with the tariffs in force in December 2026");

  // An archived tariff leaves the total, and takes its starting point with it.
  const left = est(["corporate-28pct", "tariff-reciprocal"]);
  assert.equal(left.value, calculator["corporate-28pct"]);
  assert.equal(left.scoredAgainst, null);
  assert.equal(left.baseline, "CBO February 2026 baseline");
});

test("a package cited before 27 December 2026 is never said to rest on one baseline", () => {
  // Its five tariffs counted, at scores measured against 2024's tariffs.
  const cited = rows.map((r) =>
    r.status?.scored_against === "the tariffs in place in 2024"
      ? { ...r, status: { ...r.status, pre_2025_law: false, current_law: null } }
      : r,
  );
  const mixed = est(["corporate-28pct", "tariff-reciprocal"], null, cited);
  const against = "CBO February 2026 baseline and, for Reciprocal Tariffs, the tariffs in place in 2024";
  assert.equal(mixed.baseline, against);
  assert.match(exported(mixed).csv, new RegExp(`Baseline: ${against}\\. Law`));
  assert.ok(brief(mixed).includes(`measured against the ${against}: -$3,288.5B`));
  assert.match(estimateNotes(mixed)[0], /^My own conventional scores for the same years, added/);
  assert.equal(onPackageBaseline(tag, mixed).baseline, "CBO Feb 2026 baseline, and the tariffs in place in 2024");

  const tariffs = est(["tariff-auto-25pct", "tariff-china-60pct"], null, cited);
  assert.equal(tariffs.baseline, "tariffs in place in 2024");
  assert.ok(brief(tariffs).includes("measured against the tariffs in place in 2024: "));
  assert.equal(onPackageBaseline(tag, tariffs).baseline, "against the tariffs in place in 2024");

  const none = est(["corporate-28pct", "top-rate-39-6"]);
  assert.equal(none.scoredAgainst, null);
  assert.equal(none.baseline, "CBO February 2026 baseline");
  assert.match(estimateNotes(none)[0], /for the same years and baseline/);
  assert.equal(onPackageBaseline(tag, none), tag);

  assert.equal(est(["corporate-28pct", "tariff-reciprocal"], "list", cited).baseline, "each source's own baseline");
});

test("when the calculator covers part of a package, the opposite direction is put down to coverage", () => {
  const growth = valuesArchetypes().find((a) => a.id === "growth-first")!.picks.map((p) => p.policy_id);
  const list = est(growth, "list");
  assert.ok(list.value < 0 && list.other!.value > 0);
  assert.ok(list.oppositeSign && list.oppositeByCoverage);
  assert.equal(basisName({ ...list, ...list.other! }), "Calculator total, FY2026-2035 (subtotal)");
  const { scored, of } = list.calculatorCoverage;
  assert.ok(scored < of && of === growth.length);
  assert.equal(
    estimateNotes(list).at(-1),
    `The calculator's own scores point the other way, but they cover only ${scored} of these ${of} policies. Together those ${scored} add $${r1(list.other!.value).toFixed(1)}B to the deficit.`,
  );
  assert.doesNotMatch(packageBrief(list, { link: "x", dated: "today" }), /points the other way/);

  const calc = est(growth, "calculator");
  assert.ok(calc.oppositeByCoverage);
  assert.equal(basisName({ ...calc, ...calc.other! }), "Sum of published list prices");
  assert.ok(
    estimateNotes(calc)
      .at(-1)!
      .startsWith(`The published figures point the other way, because they include the ${of - scored} policies the calculator does not score. Together they reduce the deficit by $`),
  );

  // One scored policy that costs money beside one unscored policy that saves more.
  const pair = ["eitc-childless-expansion", "defense-budget-cut"];
  assert.match(estimateNotes(est(pair, "list")).at(-1)!, /they cover only 1 of these 2 policies\. That one alone would add \$[\d.]+B to the deficit\.$/);
  assert.match(estimateNotes(est(pair)).at(-1)!, /because they include the policy the calculator does not score\./);

  // Both policies scored, so the two methods disagree and the largest difference is named.
  const both = est(["estate-repeal", "gilti-reform"]);
  assert.ok(both.oppositeSign && !both.oppositeByCoverage);
  assert.match(estimateNotes(both).at(-1)!, /The largest difference is/);
});

test("the note says how the scores are added, and speaks of an exception only when there is one", () => {
  assert.match(estimateNotes(est(["tariffs-end-metals", "corporate-28pct"]))[0], / and baseline, added up as if each policy stood alone\.$/);
  assert.equal(estimateNotes(est(["tariffs-end-metals"]))[0], "My own conventional score of one policy.");
  assert.equal(estimateNotes(est(["tariffs-end-metals"], "list"))[0], "The list price of one policy, for its own source's years.");
  const overlapping = estimateNotes(est(["top-rate-39-6", "salt-cap-repeal"]))[0];
  assert.match(overlapping, /, added up and adjusted for the overlap I measured\. Otherwise each policy counts as if it stood alone\.$/);
});
