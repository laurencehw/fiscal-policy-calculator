import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  JOURNALIST_WHERE_HREFS,
  PREFERRED_STRICTEST_PRESET_ID,
  journalistExamples,
  journalistTierRows,
  journalistWhereLinks,
  selectJournalistExamples,
  type JournalistCandidate,
} from "./journalists";
import { NAV_ITEMS } from "./nav";
import { FIGURE_TIERS } from "./tiers";

test("selectJournalistExamples picks strictest tier, first fitted with published score, and first pre-2025-law preset", () => {
  const fixture: JournalistCandidate[] = [
    { id: "pre-fitted", tierKey: "fitted", hasPublished: true, pre2025Law: true },
    { id: "recon-1", tierKey: "reconstruction", hasPublished: true, pre2025Law: false },
    { id: "fitted-no-pub", tierKey: "fitted", hasPublished: false, pre2025Law: false },
    { id: "fitted-1", tierKey: "fitted", hasPublished: true, pre2025Law: false },
    { id: "oos-1", tierKey: "out_of_sample", hasPublished: true, pre2025Law: false },
    { id: PREFERRED_STRICTEST_PRESET_ID, tierKey: "out_of_sample", hasPublished: true, pre2025Law: false },
    { id: "pre-2", tierKey: "reconstruction", hasPublished: true, pre2025Law: true },
  ];

  assert.deepEqual(selectJournalistExamples(fixture), [
    { slot: "strictest", id: PREFERRED_STRICTEST_PRESET_ID },
    { slot: "fitted", id: "fitted-1" },
    { slot: "pre2025", id: "pre-fitted" },
  ]);

  // A sealed preset with a published score outranks an out_of_sample top-rate-39-6.
  const withSealed: JournalistCandidate[] = [
    ...fixture,
    { id: "sealed-1", tierKey: "sealed", hasPublished: true, pre2025Law: false },
  ];
  assert.deepEqual(selectJournalistExamples(withSealed), [
    { slot: "strictest", id: "sealed-1" },
    { slot: "fitted", id: "fitted-1" },
    { slot: "pre2025", id: "pre-fitted" },
  ]);

  // When no sealed or option-check preset qualifies, falls back to reconstruction.
  const onlyRecon: JournalistCandidate[] = [
    { id: "recon-no-pub", tierKey: "reconstruction", hasPublished: false, pre2025Law: false },
    { id: "recon-pub", tierKey: "reconstruction", hasPublished: true, pre2025Law: false },
    { id: "fitted-pub", tierKey: "fitted", hasPublished: true, pre2025Law: false },
  ];
  assert.deepEqual(selectJournalistExamples(onlyRecon), [
    { slot: "strictest", id: "recon-pub" },
    { slot: "fitted", id: "fitted-pub" },
  ]);
});

test("selectJournalistExamples omits any slot with no match and never duplicates a preset", () => {
  assert.deepEqual(selectJournalistExamples([]), []);

  const unbenchmarked: JournalistCandidate[] = [
    { id: "none-1", tierKey: "none", hasPublished: false, pre2025Law: false },
    { id: "oos-no-pub", tierKey: "out_of_sample", hasPublished: false, pre2025Law: false },
    { id: "fitted-no-pub", tierKey: "fitted", hasPublished: false, pre2025Law: false },
  ];
  assert.deepEqual(selectJournalistExamples(unbenchmarked), []);

  // A single preset that is both fitted and pre-2025 fills only the pre-2025 slot.
  const singlePreFitted: JournalistCandidate[] = [
    { id: "pre-only", tierKey: "fitted", hasPublished: true, pre2025Law: true },
  ];
  assert.deepEqual(selectJournalistExamples(singlePreFitted), [
    { slot: "pre2025", id: "pre-only" },
  ]);

  // Missing fitted slot is omitted while strictest and pre2025 stay.
  const noFitted: JournalistCandidate[] = [
    { id: "oos-1", tierKey: "out_of_sample", hasPublished: true, pre2025Law: false },
    { id: "pre-1", tierKey: "none", hasPublished: false, pre2025Law: true },
  ];
  assert.deepEqual(selectJournalistExamples(noFitted), [
    { slot: "strictest", id: "oos-1" },
    { slot: "pre2025", id: "pre-1" },
  ]);
});

test("journalistExamples builds three distinct quoting guides from live site_data", () => {
  const examples = journalistExamples();
  assert.equal(examples.length, 3);
  assert.deepEqual(
    examples.map((e) => e.slot),
    ["strictest", "fitted", "pre2025"],
  );
  assert.equal(new Set(examples.map((e) => e.id)).size, 3);

  const [strictest, fitted, pre2025] = examples;
  assert.equal(strictest.pre2025Law, false);
  assert.equal(fitted.tierKey, "fitted");
  assert.ok(fitted.guide.sentence.includes("was set from an existing figure"));
  assert.equal(pre2025.pre2025Law, true);
  assert.ok(pre2025.guide.sentence.includes("before July 2025"));

  for (const ex of examples) {
    assert.ok(ex.name.trim().length > 0);
    assert.match(ex.guide.sentence, /Source: https?:\/\/\S+[?&]v=\S+$/);
    assert.ok(ex.guide.donts.length >= 2);
  }
});

test("tier badges come from FIGURE_TIERS and are not written as literals in the page source", () => {
  assert.deepEqual(
    journalistTierRows().map((t) => t.badge),
    Object.values(FIGURE_TIERS).map((t) => t.badge),
  );

  const pageSource = fs.readFileSync(new URL("../app/for/journalists/page.tsx", import.meta.url), "utf8");
  for (const tier of Object.values(FIGURE_TIERS)) {
    assert.ok(!pageSource.includes(tier.badge), `page.tsx must not hardcode tier badge "${tier.badge}"`);
    assert.ok(!pageSource.includes(tier.name), `page.tsx must not hardcode tier name "${tier.name}"`);
  }

  const whereLinks = journalistWhereLinks();
  assert.deepEqual(
    whereLinks.map((item) => item.href),
    [...JOURNALIST_WHERE_HREFS],
  );
  const byHref = new Map(NAV_ITEMS.map((item) => [item.href, item]));
  for (const item of whereLinks) {
    assert.equal(item.blurb, byHref.get(item.href)?.blurb);
  }
});

test("for/journalists page source has no typed dollar figures, no @, and obeys voice rules", () => {
  const pageSource = fs.readFileSync(new URL("../app/for/journalists/page.tsx", import.meta.url), "utf8");
  assert.doesNotMatch(pageSource, /\$\d/, "page.tsx must not contain '$' followed by a digit");
  assert.ok(!pageSource.includes("@"), "page.tsx must not contain '@'");
  assert.doesNotMatch(pageSource, /[\u2013\u2014]/, "page.tsx must not contain em-dash or en-dash");
  assert.doesNotMatch(pageSource, /\b(simply|just|crucially|NYU)\b/i, "page.tsx contains forbidden word");
  assert.ok(
    pageSource.includes('If you have a question about a figure, please <Link href="/contact">write to me</Link>.'),
    "page.tsx must carry the exact contact line",
  );
});
