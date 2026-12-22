import { test } from "node:test";
import assert from "node:assert/strict";
import { presets, views } from "./data";
import { HEADLINE_MODEL, pilotComparison } from "./pilot";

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
