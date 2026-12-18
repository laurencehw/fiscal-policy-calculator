import assert from "node:assert/strict";
import fs from "node:fs";
import { test } from "node:test";
import { classroomIndex, classroomRubrics, snapshotFile, snapshotIndex } from "./data";
import { NAV_ITEMS } from "./nav";
import { latestEntry } from "./research";

test("rubrics.json ids match classroom/index.json plus lab and contain no digits", () => {
  const file = classroomRubrics();
  assert.equal(file.schema, "fiscal-policy-calculator/classroom-rubrics/v1");

  const ids = file.entries.map((entry) => entry.id);
  assert.equal(new Set(ids).size, ids.length, "duplicate rubric id");

  const expected = [...classroomIndex().map((row) => row.id), "lab"];
  assert.deepEqual([...ids].sort(), [...expected].sort());

  for (const entry of file.entries) {
    assert.ok(entry.full_credit.length >= 2 && entry.full_credit.length <= 4, entry.id);
    assert.ok(entry.misconceptions.length >= 2 && entry.misconceptions.length <= 3, entry.id);
    assert.ok(entry.debrief.length >= 2 && entry.debrief.length <= 3, entry.id);
    assert.ok(entry.drawn_from.length >= 1, entry.id);

    for (const line of [...entry.full_credit, ...entry.misconceptions, ...entry.debrief]) {
      assert.ok(line.trim().length > 0, entry.id);
      assert.doesNotMatch(line, /\d/, `${entry.id}: rubric text must not contain digits: ${line}`);
      assert.doesNotMatch(line, /[\u2013\u2014]/, `${entry.id}: rubric text must not contain em/en-dash: ${line}`);
    }

    for (const sourcePath of entry.drawn_from) {
      const target = new URL(`../../${sourcePath}`, import.meta.url);
      assert.ok(fs.existsSync(target), `${entry.id}: missing drawn_from file ${sourcePath}`);
    }
  }
});

test("instructors page has no mailto, no @, reads license from snapshot, and obeys voice rules", () => {
  const pageSource = fs.readFileSync(
    new URL("../app/classroom/instructors/page.tsx", import.meta.url),
    "utf8",
  );

  assert.doesNotMatch(pageSource, /mailto:/i, "instructors page must not contain mailto:");
  const bodySource = pageSource
    .split("\n")
    .filter((line) => !line.startsWith("import "))
    .join("\n");
  assert.ok(!bodySource.includes("@"), "instructors page must not contain '@' outside its imports");
  assert.ok(
    pageSource.includes('className="placeholder"'),
    "instructors page must include a placeholder block",
  );
  assert.ok(
    pageSource.includes("How to request answer notes: to be announced."),
    "instructors page must include the exact placeholder text",
  );
  assert.ok(
    pageSource.includes("Contact details pending Laurence's decision."),
    "instructors page must include the contact TODO comment",
  );
  assert.doesNotMatch(pageSource, /CC BY/i, "instructors page must read license from snapshot, not type it");
  assert.doesNotMatch(pageSource, /\$\d/, "instructors page must not hardcode dollar figures");
  assert.doesNotMatch(pageSource, /[\u2013\u2014]/, "instructors page must not contain em-dash or en-dash");
  assert.doesNotMatch(pageSource, /dangerouslySetInnerHTML/, "instructors page must not use dangerouslySetInnerHTML");
  assert.doesNotMatch(pageSource, /\b(simply|just|crucially)\b/i, "instructors page contains forbidden word");

  const latest = latestEntry(snapshotIndex());
  assert.ok(latest, "expected at least one snapshot for license lookup");
  const license = snapshotFile(latest).data.license;
  assert.match(license, /CC BY 4\.0/);
  assert.match(license, /MIT/);
});

test("instructors route is wired in classroom, sitemap, and layout-check, and kept out of main nav", () => {
  const classroomSource = fs.readFileSync(
    new URL("../app/classroom/page.tsx", import.meta.url),
    "utf8",
  );
  const sitemapSource = fs.readFileSync(
    new URL("../app/sitemap.ts", import.meta.url),
    "utf8",
  );
  const layoutSource = fs.readFileSync(
    new URL("../scripts/layout-check.mjs", import.meta.url),
    "utf8",
  );

  assert.ok(classroomSource.includes('href="/classroom/instructors"'));
  assert.ok(classroomSource.includes("Teaching with this?"));
  assert.ok(sitemapSource.includes('"/classroom/instructors"'));
  assert.ok(layoutSource.includes('"/classroom/instructors"'));
  assert.ok(
    !NAV_ITEMS.some((item) => item.href === "/classroom/instructors"),
    "/classroom/instructors must not be in NAV_ITEMS",
  );
});
