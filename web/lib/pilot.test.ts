import { test } from "node:test";
import assert from "node:assert/strict";
import { presets, views } from "./data";
import { HEADLINE_MODEL, pilotComparison, pilotNote } from "./pilot";

const run = (model: string, ten_year_billions: number) => ({
  model,
  ten_year_billions,
  annual_billions: [],
  methodology: "",
  confidence: null,
  notes: [],
});

test("the pilot sentence follows the two figures", () => {
  assert.equal(pilotComparison([run(HEADLINE_MODEL, -100)]), null);
  assert.equal(pilotComparison([run("pilot", -100)]), null);
  assert.match(pilotComparison([run(HEADLINE_MODEL, -100), run("pilot", -80)])!, /smaller effect/);
  assert.match(pilotComparison([run(HEADLINE_MODEL, 100), run("pilot", 120)])!, /larger effect/);
  assert.match(pilotComparison([run(HEADLINE_MODEL, 100), run("pilot", 100)])!, /same figure/);
  assert.match(pilotComparison([run(HEADLINE_MODEL, 100), run("pilot", -5)])!, /other way/);
});

test("the note says how the pilot works only when its own row does not", () => {
  const without = pilotNote([run(HEADLINE_MODEL, -100)]);
  assert.match(without, /one year's income tax for households/);
  assert.doesNotMatch(without, /official range|headline/);
  const withFigure = pilotNote([run(HEADLINE_MODEL, -100), run("pilot", -80)]);
  assert.match(withFigure, /Here it gives a smaller effect than the headline\. Where the two disagree/);
  assert.doesNotMatch(withFigure, /one year's income tax/);
});

test("the table's reasons and methods are plain sentences", () => {
  for (const p of presets()) {
    const table = views(p.id)?.models;
    if (!table) continue;
    const lines = [
      ...table.skipped.map((s) => s.reason),
      ...table.results.flatMap((r) => [r.methodology, ...r.notes]),
      ...table.blockers,
      ...table.warnings,
    ];
    for (const line of lines) {
      assert.match(line, /^[A-Z].*\.$/, `${p.id}: ${line}`);
      assert.doesNotMatch(line, /Policy\)|microsim |microdata|TCJA|OASDI|ETI|SOI|sprint|\\/, `${p.id}: ${line}`);
    }
  }
});

test("every published page with a pilot figure gets a sentence that matches its table", () => {
  let covered = 0;
  for (const p of presets()) {
    const results = views(p.id)?.models.results ?? [];
    const headline = results.find((r) => r.model === HEADLINE_MODEL);
    const pilot = results.find((r) => r.model !== HEADLINE_MODEL);
    if (!headline || !pilot) continue;
    covered++;
    const larger = Math.abs(pilot.ten_year_billions) > Math.abs(headline.ten_year_billions);
    assert.match(pilotComparison(results)!, larger ? /larger/ : /smaller/, p.id);
  }
  assert.ok(covered >= 8, `${covered}`);
});
