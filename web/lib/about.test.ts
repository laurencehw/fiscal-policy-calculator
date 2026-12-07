import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  ABOUT_AUTHOR_BIO,
  ABOUT_DISCLOSURES_DRAFT,
  ABOUT_LEDE,
  ABOUT_LICENSE,
  ABOUT_WEIGHT_INTRO,
  ABOUT_WHAT_IT_IS,
  ABOUT_WHAT_IT_IS_NOT,
  aboutTierRows,
} from "./about";
import { gapPct } from "./audit";
import { evidence, sealedBattery } from "./data";

function stripComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/(^|\s)\/\/.*$/gm, "$1");
}

function walkSourceFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkSourceFiles(full));
    else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) out.push(full);
  }
  return out;
}

test("aboutTierRows matches evidence() and sealedBattery() in exact reading order without pooling", () => {
  const ev = evidence();
  const sealed = sealedBattery();
  const rows = aboutTierRows(ev, sealed);

  const expectedOrder = sealed
    ? ["sealed", "out-of-sample", "reconstruction", "fitted"]
    : ["out-of-sample", "reconstruction", "fitted"];
  assert.deepEqual(
    rows.map((row) => row.id),
    expectedOrder,
  );

  for (const row of rows) {
    assert.doesNotMatch(row.label, /out-of-sample/i);
    assert.doesNotMatch(row.label, /\b(overall|all|pooled)\b/i);
    assert.equal(row.href, `/audit#tier-${row.id}`);
  }

  const preRegistered = rows.find((row) => row.id === "out-of-sample");
  assert.ok(preRegistered);
  assert.equal(preRegistered.label, "Pre-registered predictions");
  assert.equal(preRegistered.count, ev.out_of_sample.n);
  assert.equal(preRegistered.meanAbsError, ev.out_of_sample.mean_abs_error);
  assert.equal(preRegistered.averageGap, gapPct(ev.out_of_sample.mean_abs_error));

  const reconstruction = rows.find((row) => row.id === "reconstruction");
  assert.ok(reconstruction);
  assert.equal(reconstruction.label, "Unfitted reconstructions");
  assert.equal(reconstruction.count, ev.calibrated.reconstruction.n);
  assert.equal(reconstruction.meanAbsError, ev.calibrated.reconstruction.mean_abs_error);
  assert.equal(reconstruction.averageGap, gapPct(ev.calibrated.reconstruction.mean_abs_error));

  const fitted = rows.find((row) => row.id === "fitted");
  assert.ok(fitted);
  assert.equal(fitted.label, "Calibrated references");
  assert.equal(fitted.count, ev.calibrated.fitted.n);
  assert.equal(fitted.meanAbsError, ev.calibrated.fitted.mean_abs_error);
  assert.equal(fitted.averageGap, gapPct(ev.calibrated.fitted.mean_abs_error));

  if (sealed) {
    const sealedRow = rows.find((row) => row.id === "sealed");
    assert.ok(sealedRow);
    assert.equal(sealedRow.label, "Sealed checks");
    assert.equal(sealedRow.count, sealed.summary.scored);
    assert.equal(sealedRow.meanAbsError, sealed.summary.mean_abs_error);
    assert.equal(
      sealedRow.averageGap,
      sealed.summary.mean_abs_error === null ? "Not yet scored" : gapPct(sealed.summary.mean_abs_error),
    );
  }

  // Without a sealed battery file, the sealed row is omitted cleanly.
  assert.deepEqual(
    aboutTierRows(ev, null).map((row) => row.id),
    ["out-of-sample", "reconstruction", "fitted"],
  );
});

test("about copy follows voice rules and has no literal accuracy figures in page.tsx", () => {
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const aboutPage = path.join(webDir, "app", "about", "page.tsx");
  const code = stripComments(fs.readFileSync(aboutPage, "utf8"));

  // All five required heading ids exist on /about.
  for (const headingId of ["what-it-is", "what-it-is-not", "who", "weight", "corrections"]) {
    assert.match(code, new RegExp(`id="${headingId}"`), `missing heading id ${headingId}`);
  }

  // No tier count or average gap from data appears as a literal in web/app/about/page.tsx.
  const rows = aboutTierRows(evidence(), sealedBattery());
  for (const row of rows) {
    assert.doesNotMatch(code, new RegExp(`\\b${row.count}\\b`), `literal count ${row.count} in about/page.tsx`);
    if (row.meanAbsError !== null) {
      const escapedGap = row.averageGap.replace(".", "\\.");
      const escapedRaw = String(row.meanAbsError).replace(".", "\\.");
      assert.doesNotMatch(code, new RegExp(escapedGap), `literal gap ${row.averageGap} in about/page.tsx`);
      assert.doesNotMatch(code, new RegExp(`\\b${escapedRaw}\\b`), `literal number ${row.meanAbsError} in about/page.tsx`);
    }
  }
  assert.doesNotMatch(code, /\b\d+(\.\d+)?%/, "literal percentage in about/page.tsx");
  assert.doesNotMatch(code, /out-of-sample/i, "out-of-sample wording in about/page.tsx");
  assert.doesNotMatch(code, /—/, "em-dash in about/page.tsx");

  const prose = [
    ABOUT_LEDE,
    ABOUT_WHAT_IT_IS,
    ...ABOUT_WHAT_IT_IS_NOT.flatMap((item) => [item.lead, item.body]),
    ABOUT_AUTHOR_BIO,
    ABOUT_WEIGHT_INTRO,
    ABOUT_LICENSE,
  ].join(" ");
  assert.match(ABOUT_WEIGHT_INTRO, /by construction/i);
  assert.match(ABOUT_WEIGHT_INTRO, /never averaged together/i);
  assert.doesNotMatch(prose, /out-of-sample/i);
  assert.doesNotMatch(prose, /—/);
  assert.doesNotMatch(prose, /\bmodelling\b|\blicence\b/i);
});

test("ABOUT_DISCLOSURES_DRAFT is never imported or referenced under web/app or web/components", () => {
  assert.ok(Object.keys(ABOUT_DISCLOSURES_DRAFT).length > 0);
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const files = [
    ...walkSourceFiles(path.join(webDir, "app")),
    ...walkSourceFiles(path.join(webDir, "components")),
  ];
  assert.ok(files.length > 0);
  for (const file of files) {
    const source = fs.readFileSync(file, "utf8");
    assert.doesNotMatch(
      source,
      /\bABOUT_DISCLOSURES_DRAFT\b/,
      `${path.relative(webDir, file)} must not reference ABOUT_DISCLOSURES_DRAFT`,
    );
  }
});
