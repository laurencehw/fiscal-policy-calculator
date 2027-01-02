import { test } from "node:test";
import assert from "node:assert/strict";
import { AREA_WITHOUT_BUILD_ROW, buildCatalog, catalogAreas, evidence, scorecardEntries, tierOf, manifest, preset, presets, presetsByArea, scoreSchema, trackerIndex, statesData, views, yearCsv } from "./data";

test("every listed preset has its file, in both modes", () => {
  const list = presets();
  assert.equal(list.length, manifest().presets);
  for (const info of list) {
    const file = preset(info.id);
    assert.ok(file, info.id);
    assert.equal(file.conventional.policy_name, info.name);
    assert.equal(file.conventional.ten_year_deficit_impact, file.dynamic.ten_year_deficit_impact, info.id);
    assert.equal(file.conventional.year_by_year.length, file.dynamic.year_by_year.length, info.id);
  }
});

test("an id outside the export is not read", () => {
  assert.equal(preset("../manifest"), null);
  assert.equal(preset("no-such-preset"), null);
});

test("the fields the site reads are in the API's schema", () => {
  const schema = scoreSchema();
  for (const key of ["policy_name", "baseline_vintage", "budget_window", "ten_year_deficit_impact", "dynamic_adjusted_impact", "year_by_year", "credibility"]) {
    assert.ok(key in schema.properties, key);
  }
  for (const key of ["year", "final_effect", "dynamic_effect", "debt_service"]) {
    assert.ok(key in schema.$defs.YearlyEffect.properties, key);
  }
  for (const key of ["own_row_official_billions", "own_row_abs_pct_error", "caption", "uncertainty_low"]) {
    assert.ok(key in schema.$defs.ResultCredibilityModel.properties, key);
  }
});

test("grouping keeps every preset once", () => {
  const grouped = presetsByArea().flatMap((group) => group.presets.map((p) => p.id));
  assert.deepEqual([...grouped].sort(), presets().map((p) => p.id).sort());
  assert.ok(buildCatalog().length > 0);
  const areas = presetsByArea().map((group) => group.area);
  // Illustrative reconstructions come after the live areas; the archived pre-2025-law
  // group comes last of all.
  assert.match(areas[areas.length - 2], /^Illustrative/);
  assert.match(areas[areas.length - 1], /^Archived/);
  // Every preset has a topic: nothing lands under "Other", and every mapped area is a real one.
  assert.ok(!areas.includes("Other"), "a preset has no topic; add it to AREA_WITHOUT_BUILD_ROW");
  for (const area of Object.values(AREA_WITHOUT_BUILD_ROW)) assert.ok(catalogAreas().includes(area), area);
  // A topic outlives its Build rows: IRS enforcement has one, and it is archived.
  const irs = presetsByArea().find((group) => group.area === "IRS enforcement");
  assert.deepEqual(irs?.presets.map((p) => p.id), ["irs-enforcement-high-income"]);
});

test("the CSV has a row per year and sums to the headline", () => {
  const file = preset("tcja-full-extension")!;
  const csv = yearCsv(file.conventional, file.dynamic).trim().split("\n");
  const rows = csv.filter((line) => /^\d{4},/.test(line));
  assert.equal(rows.length, file.conventional.year_by_year.length);
  const header = csv.find((line) => line.startsWith("year,"))!.split(",");
  const total = rows.reduce((sum, line) => sum + Number(line.split(",")[header.indexOf("final_effect")]), 0);
  assert.ok(Math.abs(total - file.conventional.ten_year_deficit_impact) < 0.01);
});

test("each amount on the tracker is one bill's, links to CBO, and adds up", () => {
  const index = trackerIndex();
  assert.equal(index.listed, manifest().tracker_bills);
  assert.equal(index.last_read, manifest().tracker_last_update);
  assert.equal(index.rows.length, index.listed);
  assert.equal(new Set(index.rows.map((row) => row.id)).size, index.listed);
  let previous = Infinity;
  for (const { id, estimate, note, note_url } of index.rows) {
    assert.match(estimate.url, /^https:\/\/www\.cbo\.gov\//, id);
    assert.ok([9, 10].includes(estimate.last_year - estimate.first_year), id);
    const { direct_spending_millions: spending, revenues_millions: revenues, deficit_millions: deficit } = estimate;
    if (spending !== null && revenues !== null) assert.ok(Math.abs(spending - revenues - deficit) <= 0.5, id);
    assert.equal(note === null, note_url === null, id);
    assert.ok(Math.abs(deficit) <= previous, id);
    previous = Math.abs(deficit);
  }
});

test("the scorecard splits into the tiers the evidence report counts", () => {
  const ev = evidence();
  const count = (tier: string) => scorecardEntries().filter((e) => tierOf(e) === tier).length;
  assert.equal(count("out_of_sample"), ev.out_of_sample.n);
  assert.equal(count("fitted"), ev.calibrated.fitted.n);
  assert.equal(count("reconstruction"), ev.calibrated.reconstruction.n);
  assert.equal(count("retired"), ev.calibrated.retired_targets.n);
  const mean = (tier: string) => {
    const rows = scorecardEntries().filter((e) => tierOf(e) === tier);
    return rows.reduce((s, e) => s + e.abs_percent_difference, 0) / rows.length;
  };
  assert.ok(Math.abs(mean("out_of_sample") - ev.out_of_sample.mean_abs_error) < 0.05);
  assert.ok(Math.abs(mean("fitted") - ev.calibrated.fitted.mean_abs_error) < 0.05);
  assert.ok(Math.abs(mean("reconstruction") - ev.calibrated.reconstruction.mean_abs_error) < 0.05);
});

test("the who-pays gap the Methods page calls its weak spot is the widest of the eight", () => {
  const tests = evidence().distribution_tests ?? [];
  assert.equal(tests.length, 8);
  const widest = tests.reduce((a, b) => (b.average_gap_pp > a.average_gap_pp ? b : a));
  assert.equal(widest.policy_id, "jct_salt_cap_2019");
  assert.equal(widest.largest_gap_group, widest.groups[widest.groups.length - 1].group);
});

test("every philosophy's package loads whole into the Build list", async () => {
  const { valuesArchetypes } = await import("./data");
  const { fromQuery } = await import("./package");
  const rows = buildCatalog();
  const archetypes = valuesArchetypes();
  assert.equal(archetypes.length, manifest().values_archetypes);
  for (const a of archetypes) {
    const ids = a.picks.map((p) => p.policy_id);
    assert.ok(ids.length > 0, a.id);
    assert.deepEqual([...fromQuery(rows, ids.join(","))].sort(), [...ids].sort(), a.id);
    assert.ok(a.off_limits.length > 0, a.id);
    assert.match(a.off_the_table, /^The largest option off the table is .+, because you ruled out .+\.$/, a.id);
  }
});

test("a spending row links the page that prints its figure", () => {
  const spending = buildCatalog().filter((r) => /^CBO, Options 2027-2036/.test(r.source) && !preset(r.build_id));
  assert.ok(spending.length >= 16, `${spending.length}`);
  for (const r of spending) assert.match(r.source_url ?? "", /^https:\/\/www\.cbo\.gov\/budget-options\/\d+$/, r.build_id);
  // A row nobody has scored shows the calculator's own figure, so it links nothing.
  for (const r of buildCatalog()) if (r.cbo_published === false) assert.equal(r.source_url, "", r.build_id);
});

test("every preset has who-pays and economic views", () => {
  let tables = 0;
  for (const info of presets()) {
    const v = views(info.id);
    assert.ok(v, info.id);
    if (v.distribution.available) {
      tables += 1;
      // A published table comes only in its source's groups. Every other page has all three.
      const { quintile, decile, jct_dollar: brackets } = v.distribution.groupings;
      const published = Boolean(v.distribution.sources);
      const families = [
        "american-family-act-child-credit",
        "car-loan-interest-deduction-permanent",
        "ctc-expansion-2021",
        "eitc-childless-expansion",
        "keep-your-pay-act",
        "overtime-deduction-permanent",
        "senior-deduction-permanent",
        "tips-deduction-permanent",
      ];
      assert.equal(quintile?.engine === "score", families.includes(info.id), info.id);
      assert.ok(published || (quintile && decile && brackets), info.id);
      assert.ok(quintile || brackets, info.id);
      if (quintile) assert.equal(quintile.groups.length, 5, info.id);
    }
    if (v.economic.available) {
      const d = preset(info.id)!.dynamic;
      assert.ok(Math.abs(v.economic.dynamic_total_billions - (d.dynamic_adjusted_impact ?? NaN)) < 0.01, info.id);
    }
  }
  assert.ok(tables > 10);
});

test("every views file carries the model comparison, led by the headline model", () => {
  for (const info of presets()) {
    const m = views(info.id)!.models;
    assert.equal(m.results[0]?.model, "CBO-Style", info.id);
    assert.ok(Math.abs(m.results[0].ten_year_billions - preset(info.id)!.conventional.ten_year_deficit_impact) < 0.01, info.id);
  }
});

test("the states file covers the ten modeled states", () => {
  const s = statesData();
  assert.equal(s.states.length, 10);
  assert.ok(s.states.every((x) => x.rate_curve.length > 0));
});
