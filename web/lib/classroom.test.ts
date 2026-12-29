import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ASSIGNMENT_COPY_INSTRUCTION,
  answerLabel,
  assignmentMarkdown,
  baselineTag,
  completed,
  formatAnswer,
  levelFrom,
  parseProgress,
  progressKey,
  splitSitePaths,
  stepDigits,
  validateCheck,
  type ClassroomExercise,
} from "./classroom";

test("answers print in their own units, as the engine prints them", () => {
  assert.equal(formatAnswer(-265.7), "-$265.7B");
  assert.equal(formatAnswer(1353.9), "$1,353.9B");
  assert.equal(formatAnswer(15.77, "%"), "15.8%");
  assert.equal(formatAnswer(11, "policies"), "11 policies");
  assert.equal(formatAnswer(3.5, "pp"), "3.5 pp");
});

test("dollar answers point to the sign the question states", () => {
  assert.match(answerLabel("$B"), /sign the question asks for/);
  assert.doesNotMatch(answerLabel("$B"), /negative = revenue gain/);
  assert.doesNotMatch(answerLabel("%"), /revenue/);
});

test("a check request is held to ids, finite numbers and a few parameters", () => {
  const ok = validateCheck({ assignment_id: "laffer_curve", exercise_id: "laffer_ug_ex1", answer: -266, params: { rate_change: 0.02 }, hints_used: 2.7 });
  assert.deepEqual(ok, { assignment_id: "laffer_curve", exercise_id: "laffer_ug_ex1", params: { rate_change: 0.02 }, answer: -266, hints_used: 2 });
  assert.equal(typeof validateCheck({ assignment_id: "../x", exercise_id: "a", answer: 1 }), "string");
  assert.equal(typeof validateCheck({ assignment_id: "a", exercise_id: "b", answer: Number.NaN }), "string");
  assert.equal(typeof validateCheck({ assignment_id: "a", exercise_id: "b", answer: "1" }), "string");
  assert.equal(typeof validateCheck({ assignment_id: "a", exercise_id: "b", answer: 1, params: { "bad-name": 1 } }), "string");
  assert.equal(typeof validateCheck({ assignment_id: "a", exercise_id: "b", answer: 1, params: [1] }), "string");
});

test("saved progress keeps only well-formed fields", () => {
  assert.deepEqual(parseProgress(null), { name: "", course: "", exercises: {} });
  assert.deepEqual(parseProgress("not json"), { name: "", course: "", exercises: {} });
  const p = parseProgress(
    JSON.stringify({ name: "Ada", course: 7, exercises: { ex_1: { done: true, hints: 2, answer: 5, params: { a: 1, b: "x" } }, "bad id": { done: true } } }),
  );
  assert.equal(p.name, "Ada");
  assert.equal(p.course, "");
  assert.deepEqual(Object.keys(p.exercises), ["ex_1"]);
  assert.deepEqual(p.exercises.ex_1.params, { a: 1 });
  assert.equal(p.exercises.ex_1.done, true);
});

test("levels, keys, steps and counts", () => {
  assert.equal(levelFrom("graduate", ["undergraduate", "graduate"]), "graduate");
  assert.equal(levelFrom("advanced", ["undergraduate", "graduate"]), "undergraduate");
  assert.equal(progressKey("laffer_curve", "graduate"), "fpc-classroom:laffer_curve:graduate");
  assert.equal(stepDigits(0.01), 2);
  assert.equal(stepDigits(50000), 0);
  const ex = (id: string) => ({ id }) as ClassroomExercise;
  assert.equal(completed({ name: "", course: "", exercises: { a: { hints: 0, done: true }, b: { hints: 1, done: false } } }, [ex("a"), ex("b")]), 1);
});

test("baselineTag labels archived pre-2025 assignments and defaults everything else to current law", () => {
  assert.deepEqual(baselineTag("pre_2025_archived"), { label: "Archived pre-2025 law", archived: true });
  assert.deepEqual(baselineTag("current_law"), { label: "Current law", archived: false });
  assert.deepEqual(baselineTag(undefined), { label: "Current law", archived: false });
  assert.deepEqual(baselineTag("unknown_mode"), { label: "Current law", archived: false });
});

test("splitSitePaths links internal site paths without swallowing trailing punctuation", () => {
  assert.deepEqual(
    splitSitePaths('Open Build (/build?values=deficit-hawk) and read the panel.'),
    [
      { text: "Open Build (" },
      { text: "/build?values=deficit-hawk", href: "/build?values=deficit-hawk" },
      { text: ") and read the panel." },
    ],
  );
  assert.deepEqual(
    splitSitePaths('Try /build?values=deficit-hawk, /build?values=small-government.\nSee "/explore/corporate-28pct".'),
    [
      { text: "Try " },
      { text: "/build?values=deficit-hawk", href: "/build?values=deficit-hawk" },
      { text: ", " },
      { text: "/build?values=small-government", href: "/build?values=small-government" },
      { text: '.\nSee "' },
      { text: "/explore/corporate-28pct", href: "/explore/corporate-28pct" },
      { text: '".' },
    ],
  );
});

test("splitSitePaths keeps the dots and commas of a list of Social Security options", () => {
  assert.deepEqual(splitSitePaths("Open /social-security?options=A3,B1.2,C1.4. Then /social-security?options=E2.1, too."), [
    { text: "Open " },
    { text: "/social-security?options=A3,B1.2,C1.4", href: "/social-security?options=A3,B1.2,C1.4" },
    { text: ". Then " },
    { text: "/social-security?options=E2.1", href: "/social-security?options=E2.1" },
    { text: ", too." },
  ]);
});

test("splitSitePaths leaves fractions, slash words, external URLs, file paths, placeholders and plain text unlinked", () => {
  for (const plain of [
    "$2.2T / $10.0T",
    "2.2T/10.0T",
    "and/or",
    "https://example.com/build",
    "fiscal_model/models/olg.py",
    "/build?values=<archetype_id>",
    "/not-a-route/page",
    "No paths in this sentence.",
    "",
  ]) {
    assert.deepEqual(splitSitePaths(plain), [{ text: plain }]);
  }
});

test("assignmentMarkdown includes title, URL, single or all levels, optional time, and instruction", () => {
  const withLevel = assignmentMarkdown({
    title: "The Laffer Curve: Revenue and Incentives",
    url: "https://fiscal.lwilsesamson.com/classroom/laffer_curve?level=graduate",
    levels: ["undergraduate", "graduate", "advanced"],
    urlLevel: "graduate",
    minutes: 50,
  });
  assert.equal(
    withLevel,
    [
      "# The Laffer Curve: Revenue and Incentives",
      "",
      "Link: https://fiscal.lwilsesamson.com/classroom/laffer_curve?level=graduate",
      "Level: Graduate",
      "Estimated time: about 50 minutes",
      "",
      ASSIGNMENT_COPY_INSTRUCTION,
    ].join("\n"),
  );

  const withoutLevelOrTime = assignmentMarkdown({
    title: "The Laffer Curve: Revenue and Incentives",
    url: "https://fiscal.lwilsesamson.com/classroom/laffer_curve",
    levels: ["undergraduate", "graduate", "advanced"],
    urlLevel: null,
  });
  assert.equal(
    withoutLevelOrTime,
    [
      "# The Laffer Curve: Revenue and Incentives",
      "",
      "Link: https://fiscal.lwilsesamson.com/classroom/laffer_curve",
      "Levels: Undergraduate, Graduate, Advanced",
      "",
      ASSIGNMENT_COPY_INSTRUCTION,
    ].join("\n"),
  );
  assert.doesNotMatch(withoutLevelOrTime, /Estimated time/);
});
