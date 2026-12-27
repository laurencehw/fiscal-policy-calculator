import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { adjustable, matchingPreset, TAILOR_SHAPES, tailorHref } from "./adjust";
import { DEFAULT_INPUT } from "./tailor";

const dir = new URL("../../site_data/presets/", import.meta.url);

test("every shape is a preset with a page, and links to Tailor", () => {
  const ids = readdirSync(dir)
    .filter((name) => name.endsWith(".json") && name !== "index.json")
    .map((name) => name.replace(/\.json$/, ""));
  const adjustableIds = ids.filter((id) => adjustable(id));
  assert.deepEqual(adjustableIds.sort(), Object.keys(TAILOR_SHAPES).sort());
  for (const id of adjustableIds) assert.match(tailorHref(id) ?? "", /^\/tailor\?/);
  assert.equal(adjustable("corporate-15pct"), false);
  assert.equal(adjustable("tcja-full-extension"), false);
  assert.equal(tailorHref("tcja-full-extension"), null);
});

test("Tailor's default request is the Biden 2025 preset (review B8)", () => {
  assert.equal(matchingPreset(DEFAULT_INPUT), "top-rate-39-6");
  assert.equal(matchingPreset({ ...DEFAULT_INPUT, rate: 2.5 }), null);
  assert.equal(matchingPreset({ ...DEFAULT_INPUT, duration: 5 }), null);
  for (const [id, shape] of Object.entries(TAILOR_SHAPES)) assert.equal(matchingPreset(shape), id);
});
