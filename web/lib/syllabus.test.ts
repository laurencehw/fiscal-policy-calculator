import assert from "node:assert/strict";
import { test } from "node:test";
import { classroomIndex, presets } from "./data";
import { presetDisplayName } from "./format";
import { NAV_ITEMS } from "./nav";
import { SYLLABUS_MAP, syllabusRows, type SyllabusTopic } from "./syllabus";

test("every assignment id in SYLLABUS_MAP exists in the classroom index and all eight assignments appear", () => {
  const index = classroomIndex();
  assert.equal(index.length, 8);
  const validIds = new Set(index.map((row) => row.id));
  const referenced = new Set<string>();
  for (const row of SYLLABUS_MAP) {
    for (const id of row.assignments) {
      assert.ok(validIds.has(id), `${row.id}: unknown assignment "${id}"`);
      referenced.add(id);
    }
  }
  for (const row of index) {
    assert.ok(referenced.has(row.id), `assignment "${row.id}" is missing from SYLLABUS_MAP`);
  }
});

test("every page path in SYLLABUS_MAP is a route present in nav.ts", () => {
  const navHrefs = new Set(NAV_ITEMS.map((item) => item.href));
  for (const row of SYLLABUS_MAP) {
    for (const href of row.pages) {
      assert.ok(navHrefs.has(href), `${row.id}: unknown page "${href}"`);
    }
  }
});

test("every preset id in SYLLABUS_MAP exists in site_data/presets/index.json", () => {
  const presetIds = new Set(presets().map((item) => item.id));
  for (const row of SYLLABUS_MAP) {
    for (const id of row.presets) {
      assert.ok(presetIds.has(id), `${row.id}: unknown preset "${id}"`);
    }
  }
});

test("topic ids are unique and topic strings carry no digits, em-dashes, en-dashes or name-year patterns", () => {
  const ids = SYLLABUS_MAP.map((row) => row.id);
  assert.equal(new Set(ids).size, ids.length, "duplicate topic id");
  for (const row of SYLLABUS_MAP) {
    assert.ok(row.topic.trim().length > 0, `${row.id}: empty topic`);
    assert.doesNotMatch(row.topic, /\d/, `${row.id}: digit in "${row.topic}"`);
    assert.doesNotMatch(row.topic, /[\u2013\u2014]/, `${row.id}: en-dash or em-dash in "${row.topic}"`);
    assert.doesNotMatch(row.topic, /\b[A-Z][a-z]+\s*\(?\d{4}\)?/, `${row.id}: name-year pattern in "${row.topic}"`);
  }
});

test("syllabusRows drops unknown assignments, pages and presets and keeps the order", () => {
  const sample: SyllabusTopic[] = [
    {
      id: "first",
      topic: "First topic",
      assignments: ["a2", "unknown_set", "a1"],
      pages: ["/p2", "/unknown-route", "/p1"],
      presets: ["unknown-preset", "pr1"],
    },
    {
      id: "second",
      topic: "Second topic",
      assignments: ["unknown_only"],
      pages: ["/also-unknown"],
      presets: ["missing-preset"],
    },
  ];
  const assignments = [
    { id: "a1", title: "Assignment One" },
    { id: "a2", title: "Assignment Two" },
  ];
  const pages: Record<string, string> = { "/p1": "Page One", "/p2": "Page Two" };
  const presetMap: Record<string, string> = { pr1: "Preset One" };

  const rows = syllabusRows(
    sample,
    assignments,
    (href) => pages[href] ?? null,
    (id) => presetMap[id] ?? null,
  );

  assert.deepEqual(rows, [
    {
      id: "first",
      topic: "First topic",
      sets: [
        { href: "/classroom/a2", label: "Assignment Two" },
        { href: "/classroom/a1", label: "Assignment One" },
      ],
      tools: [
        { href: "/p2", label: "Page Two" },
        { href: "/p1", label: "Page One" },
        { href: "/explore/pr1", label: "Preset One" },
      ],
    },
    {
      id: "second",
      topic: "Second topic",
      sets: [],
      tools: [],
    },
  ]);
});

test("syllabusRows resolves every entry in SYLLABUS_MAP against live site data", () => {
  const pageLabels = new Map(NAV_ITEMS.map((item) => [item.href, item.label]));
  const presetNames = new Map(presets().map((item) => [item.id, presetDisplayName(item)]));
  const resolved = syllabusRows(
    SYLLABUS_MAP,
    classroomIndex(),
    (href) => pageLabels.get(href) ?? null,
    (id) => presetNames.get(id) ?? null,
  );

  assert.equal(resolved.length, SYLLABUS_MAP.length);
  resolved.forEach((row, index) => {
    const source = SYLLABUS_MAP[index];
    assert.equal(row.id, source.id);
    assert.equal(row.topic, source.topic);
    assert.equal(row.sets.length, source.assignments.length, row.id);
    assert.equal(row.tools.length, source.pages.length + source.presets.length, row.id);
  });
});
