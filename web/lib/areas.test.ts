import assert from "node:assert/strict";
import { test } from "node:test";
import { ILLUSTRATIVE_AREA, ILLUSTRATIVE_CHIP_NOTE, ILLUSTRATIVE_NOTE, ILLUSTRATIVE_TITLE, areaNote, areaTitle } from "./areas";
import { buildCatalog, presets, presetsByArea } from "./data";
import { ARCHIVED_AREA, ARCHIVED_NOTE } from "./lawStatus";

test("the illustrative group's name here is the one in the exported catalog", () => {
  const rows = buildCatalog().filter((row) => row.illustrative);
  assert.ok(rows.length > 0);
  for (const row of rows) assert.equal(row.area, ILLUSTRATIVE_AREA, row.build_id);
  const group = presetsByArea().find((g) => g.area === ILLUSTRATIVE_AREA);
  assert.ok(group && group.presets.length >= rows.length);
});

test("a reader sees a plain title and a plain note over that group", () => {
  assert.equal(areaTitle(ILLUSTRATIVE_AREA), ILLUSTRATIVE_TITLE);
  assert.equal(areaNote(ILLUSTRATIVE_AREA), ILLUSTRATIVE_NOTE);
  for (const text of [ILLUSTRATIVE_TITLE, ILLUSTRATIVE_NOTE, ILLUSTRATIVE_CHIP_NOTE]) {
    assert.doesNotMatch(text, /unfitted|reconstruction|calibrated/i);
  }
});

test("the note's claim holds: several of the group's policies have no published score", () => {
  const ids = new Set(presetsByArea().find((g) => g.area === ILLUSTRATIVE_AREA)?.presets.map((p) => p.id));
  const without = presets().filter((p) => ids.has(p.id) && !p.cbo_published);
  assert.ok(without.length >= 2, without.map((p) => p.id).join(", "));
});

test("every other group keeps its own name, and only the archived one has a note", () => {
  for (const { area } of presetsByArea()) {
    if (area === ILLUSTRATIVE_AREA) continue;
    assert.equal(areaTitle(area), area);
    assert.equal(areaNote(area), area === ARCHIVED_AREA ? ARCHIVED_NOTE : null);
  }
});
