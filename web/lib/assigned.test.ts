import assert from "node:assert/strict";
import { test } from "node:test";
import { assignedFrom, assignedLink, assignedNotice, assignedQuery, courseFromHash, courseHash, submissionLine } from "./assigned";
import { LEVELS } from "./classroom";

const CURRENT = { ref: "2026-12-07-3163fcaedec6", baseline: "CBO Feb 2026 baseline" };
const EARLIER = "2026-11-05-3fe9d5533318";

test("assignedFrom reads a valid lock and ignores missing or unsupported levels", () => {
  assert.deepEqual(
    assignedFrom(new URLSearchParams(`level=graduate&v=${CURRENT.ref}&lock=1`), ["undergraduate", "graduate"]),
    { lock: true, level: "graduate", v: CURRENT.ref },
  );
  assert.deepEqual(
    assignedFrom(new URLSearchParams(`level=advanced&v=${CURRENT.ref}&lock=1`), ["undergraduate", "graduate"]),
    { lock: false, level: null, v: CURRENT.ref },
  );
  assert.deepEqual(
    assignedFrom(new URLSearchParams("lock=1"), ["undergraduate", "graduate"]),
    { lock: false, level: null, v: "" },
  );
  assert.deepEqual(
    assignedFrom(new URLSearchParams("level=graduate&v=not-a-ref&lock=1"), ["undergraduate", "graduate"]),
    { lock: true, level: "graduate", v: "" },
  );
  assert.deepEqual(
    assignedFrom(new URLSearchParams(""), ["undergraduate", "graduate"]),
    { lock: false, level: null, v: "" },
  );
});

test("assignedQuery and assignedFrom round-trip for every level", () => {
  for (const level of LEVELS) {
    const withV = assignedQuery(level, CURRENT.ref);
    assert.equal(withV, `level=${level}&v=${CURRENT.ref}&lock=1`);
    assert.deepEqual(assignedFrom(new URLSearchParams(withV), LEVELS), { lock: true, level, v: CURRENT.ref });

    const withoutV = assignedQuery(level, "");
    assert.equal(withoutV, `level=${level}&lock=1`);
    assert.deepEqual(assignedFrom(new URLSearchParams(withoutV), LEVELS), { lock: true, level, v: "" });
  }
});

test("courseFromHash and courseHash clean, cap and round-trip course labels", () => {
  const hash = courseHash("ECON 301");
  assert.equal(hash, "#course=ECON%20301");
  assert.equal(courseFromHash(hash), "ECON 301");

  assert.equal(courseFromHash("#course=ECON%20301%2F02%20-%20Sec.%201"), "ECON 301/02 - Sec. 1");
  assert.equal(courseHash("ECON 301! @#$% (Fall)"), "#course=ECON%20301%20%20Fall");
  assert.equal(courseFromHash("#course=ECON%20301!%20%3Cscript%3E"), "ECON 301 script");

  const longLabel = "ECON 301 Public Finance Fall Semester 2026 Section 1";
  const capped = courseFromHash(courseHash(longLabel));
  assert.equal(capped.length, 40);
  assert.equal(capped, longLabel.slice(0, 40).trim());

  assert.equal(courseFromHash("#exports"), "");
  assert.equal(courseFromHash("#other=ECON%20301"), "");
  assert.equal(courseFromHash(""), "");
  assert.equal(courseFromHash("#course=%ZZ"), "");
  assert.equal(courseHash("   !!!   "), "");
});

test("assignedLink puts the course label after # and never in the query string", () => {
  const href = assignedLink("https://fiscal.lwilsesamson.com", "/classroom/laffer_curve", "graduate", CURRENT.ref, "ECON 301");
  const parsed = new URL(href);
  assert.equal(parsed.origin, "https://fiscal.lwilsesamson.com");
  assert.equal(parsed.pathname, "/classroom/laffer_curve");
  assert.equal(parsed.search, `?level=graduate&v=${CURRENT.ref}&lock=1`);
  assert.equal(parsed.searchParams.get("course"), null);
  assert.equal(parsed.hash, "#course=ECON%20301");
  assert.equal(courseFromHash(parsed.hash), "ECON 301");

  const noCourse = assignedLink("https://fiscal.lwilsesamson.com", "/classroom/laffer_curve", "undergraduate", "", "");
  assert.equal(noCourse, "https://fiscal.lwilsesamson.com/classroom/laffer_curve?level=undergraduate&lock=1");
});

test("assignedNotice returns the three exact texts, stale flags, no-baseline form and null when unlocked", () => {
  assert.equal(assignedNotice({ lock: false, level: "graduate", v: CURRENT.ref }, CURRENT), null);
  assert.equal(assignedNotice({ lock: false, level: null, v: "" }, CURRENT), null);

  assert.deepEqual(assignedNotice({ lock: true, level: "graduate", v: "" }, CURRENT), {
    text: "Assigned at the graduate level. Answers are checked against today's figures (7 December 2026, CBO Feb 2026 baseline).",
    stale: false,
  });

  assert.deepEqual(assignedNotice({ lock: true, level: "undergraduate", v: CURRENT.ref }, CURRENT), {
    text: "Assigned at the undergraduate level on the figures of 7 December 2026, CBO Feb 2026 baseline. Those are the figures the site serves now.",
    stale: false,
  });

  // A date-only v on today's date is not stale, matching staleNotice.
  assert.deepEqual(assignedNotice({ lock: true, level: "undergraduate", v: "2026-12-07" }, CURRENT), {
    text: "Assigned at the undergraduate level on the figures of 7 December 2026, CBO Feb 2026 baseline. Those are the figures the site serves now.",
    stale: false,
  });

  assert.deepEqual(assignedNotice({ lock: true, level: "advanced", v: EARLIER }, CURRENT), {
    text: "Assigned at the advanced level on the figures of 5 November 2026. I have recomputed the numbers since, on 7 December 2026. Answers here are checked against today's figures, so a worked number from your instructor may differ. Tell your instructor.",
    stale: true,
  });

  // Same date, different snapshot hash is stale.
  assert.deepEqual(assignedNotice({ lock: true, level: "graduate", v: "2026-12-07-aaaaaaaaaaaa" }, CURRENT), {
    text: "Assigned at the graduate level on the figures of 7 December 2026. I have recomputed the numbers since, on 7 December 2026. Answers here are checked against today's figures, so a worked number from your instructor may differ. Tell your instructor.",
    stale: true,
  });

  // No-baseline forms omit the comma and baseline.
  const noBaseline = { ref: CURRENT.ref, baseline: "" };
  assert.deepEqual(assignedNotice({ lock: true, level: "graduate", v: "" }, noBaseline), {
    text: "Assigned at the graduate level. Answers are checked against today's figures (7 December 2026).",
    stale: false,
  });
  assert.deepEqual(assignedNotice({ lock: true, level: "graduate", v: CURRENT.ref }, noBaseline), {
    text: "Assigned at the graduate level on the figures of 7 December 2026. Those are the figures the site serves now.",
    stale: false,
  });
});

test("submissionLine states the current snapshot, notes an earlier assigned snapshot, and is empty without a ref", () => {
  assert.equal(
    submissionLine({ lock: false, level: null, v: "" }, CURRENT),
    `Checked against the figures of 7 December 2026 (${CURRENT.ref}), CBO Feb 2026 baseline.`,
  );
  assert.equal(
    submissionLine({ lock: true, level: "graduate", v: CURRENT.ref }, CURRENT),
    `Checked against the figures of 7 December 2026 (${CURRENT.ref}), CBO Feb 2026 baseline.`,
  );
  assert.equal(
    submissionLine({ lock: true, level: "graduate", v: EARLIER }, CURRENT),
    `Checked against the figures of 7 December 2026 (${CURRENT.ref}), CBO Feb 2026 baseline. Assigned on the figures of 5 November 2026 (${EARLIER}).`,
  );
  assert.equal(
    submissionLine({ lock: false, level: "graduate", v: EARLIER }, CURRENT),
    `Checked against the figures of 7 December 2026 (${CURRENT.ref}), CBO Feb 2026 baseline.`,
  );
  assert.equal(
    submissionLine({ lock: false, level: null, v: "" }, { ref: CURRENT.ref, baseline: "" }),
    `Checked against the figures of 7 December 2026 (${CURRENT.ref}).`,
  );
  assert.equal(submissionLine({ lock: true, level: "graduate", v: EARLIER }, { ref: "", baseline: CURRENT.baseline }), "");
});

test("generated notices and submission lines avoid banned terms and typographic dashes", () => {
  const strings = [
    assignedNotice({ lock: true, level: "undergraduate", v: "" }, CURRENT)?.text ?? "",
    assignedNotice({ lock: true, level: "graduate", v: CURRENT.ref }, CURRENT)?.text ?? "",
    assignedNotice({ lock: true, level: "advanced", v: EARLIER }, CURRENT)?.text ?? "",
    submissionLine({ lock: false, level: null, v: "" }, CURRENT),
    submissionLine({ lock: true, level: "graduate", v: EARLIER }, CURRENT),
  ];
  for (const s of strings) {
    assert.ok(s.length > 0);
    assert.doesNotMatch(s, /confidence interval/i);
    assert.doesNotMatch(s, /out-of-sample/i);
    assert.ok(!s.includes("\u2014"), `em-dash in: ${s}`);
    assert.ok(!s.includes("\u2013"), `en-dash in: ${s}`);
  }
});
