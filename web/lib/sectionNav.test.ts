import { test } from "node:test";
import assert from "node:assert/strict";
import { currentSection } from "./sectionNav";

test("the current section is the last one whose heading has passed under the links", () => {
  assert.equal(currentSection([400, 900, 1500], 120), null);
  assert.equal(currentSection([100, 900, 1500], 120), 0);
  assert.equal(currentSection([-800, 119, 700], 120), 1);
  assert.equal(currentSection([-2000, -900, -10], 120), 2);
});

test("a section that is missing from the page is never the current one", () => {
  assert.equal(currentSection([-50, null, 700], 120), 0);
  assert.equal(currentSection([null, null], 120), null);
  assert.equal(currentSection([], 120), null);
});

test("at the end of the page the last section is current, however short it is", () => {
  assert.equal(currentSection([-900, -300, 640], 120, true), 2);
  assert.equal(currentSection([-900, -300, null], 120, true), 1);
});
