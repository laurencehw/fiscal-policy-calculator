import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { manifest, preset, presets } from "./data";
import { presetDisplayName, shortLabel } from "./format";
import { estimateIdentity, onItsBaseline, PRE_2025_BASELINE } from "./identity";
import { againstTariffs } from "./lawStatus";
import { quoteGuide } from "./quoting";
import { checkStage, publishedScore } from "./scoreparts";
import { citation, versionRef } from "./share";
import { siteUrl } from "./site";

const OFFICIAL_DONT = "Do not call this an official score. It does not come from CBO, JCT or the Treasury.";
const CALIBRATED_DONT =
  "Do not cite how close the two figures are as a test of the calculator. I set its number from an existing figure for the policy.";
const PRE_2025_DONT =
  "Do not quote this as the cost of enacting the proposal today. It is measured against the tax law in force before July 2025.";
const WINDOW_DONT =
  "Do not quote the gap between the two figures without saying that they cover different years.";
const NO_PUBLISHED_DONT = "Do not describe this figure as checked against a published score. It has not been.";
const CONVENTIONAL_DONT =
  "This is a conventional score, which leaves out the proposal's effect on the size of the economy. Do not set it beside a dynamic score without saying so.";

const SAMPLE_URL = "https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07";

test("pre-registered with a published score on the same window", () => {
  const guide = quoteGuide({
    name: "Top Rate to 39.6%",
    modelBillions: -231.44,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "out_of_sample",
    published: { source: "Treasury", billions: -245.9, window: "FY2026-2035" },
    pre2025Law: false,
    url: SAMPLE_URL,
  });

  assert.equal(
    guide.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Top Rate to 39.6%" would reduce federal deficits by $231.4B over FY2026-2035, on the CBO Feb 2026 baseline. Treasury\'s published score is -$245.9B over FY2026-2035. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
  assert.deepEqual(guide.donts, [OFFICIAL_DONT, CONVENTIONAL_DONT]);
});

test("unfitted with a published score on a different window", () => {
  const guide = quoteGuide({
    name: "Corporate Rate 28%",
    modelBillions: -968.816,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "reconstruction",
    published: { source: "Treasury", billions: -1347, window: "FY2025-2034" },
    pre2025Law: false,
    url: SAMPLE_URL,
  });

  assert.equal(
    guide.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Corporate Rate 28%" would reduce federal deficits by $968.8B over FY2026-2035, on the CBO Feb 2026 baseline. Treasury\'s published score is -$1,347.0B over FY2025-2034. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
  assert.deepEqual(guide.donts, [OFFICIAL_DONT, WINDOW_DONT, CONVENTIONAL_DONT]);
});

test("calibrated (fitted) tier with a published score", () => {
  const guide = quoteGuide({
    name: "Expand NIIT",
    modelBillions: -300.3,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "fitted",
    published: { source: "CBO", billions: -342.2, window: "FY2027-2036" },
    pre2025Law: false,
    url: SAMPLE_URL,
  });

  assert.equal(
    guide.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Expand NIIT" would reduce federal deficits by $300.3B over FY2026-2035, on the CBO Feb 2026 baseline. The calculator\'s number here was set from an existing figure, so quote CBO\'s published score of -$342.2B over FY2027-2036 as the estimate. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
  assert.deepEqual(guide.donts, [OFFICIAL_DONT, CALIBRATED_DONT, WINDOW_DONT, CONVENTIONAL_DONT]);
});

test("no published score", () => {
  const guide = quoteGuide({
    name: "Top Rate to 45%",
    modelBillions: -881.856,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "none",
    published: null,
    pre2025Law: false,
    url: SAMPLE_URL,
  });

  assert.equal(
    guide.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Top Rate to 45%" would reduce federal deficits by $881.9B over FY2026-2035, on the CBO Feb 2026 baseline. This figure has not been checked against a published score. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
  assert.deepEqual(guide.donts, [OFFICIAL_DONT, NO_PUBLISHED_DONT, CONVENTIONAL_DONT]);
});

test("pre-2025 law with a published score", () => {
  const guide = quoteGuide({
    name: "TCJA Full Extension",
    modelBillions: 3350.4,
    budgetWindow: "FY2026-2035",
    baseline: PRE_2025_BASELINE,
    tierKey: "reconstruction",
    published: { source: "CBO", billions: 3423, window: "FY2025-2034" },
    pre2025Law: true,
    url: SAMPLE_URL,
  });

  assert.equal(
    guide.sentence,
    'Measured against the tax law in force before July 2025, the Fiscal Policy Calculator estimates that the proposal "TCJA Full Extension" would add $3,358.5B to federal deficits over FY2026-2035. CBO\'s published score is +$3,423.0B over FY2025-2034. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
  assert.deepEqual(guide.donts, [OFFICIAL_DONT, PRE_2025_DONT, WINDOW_DONT, CONVENTIONAL_DONT]);

  const tuned = quoteGuide({
    name: "A tuned proposal",
    modelBillions: 90,
    budgetWindow: "FY2026-2035",
    baseline: PRE_2025_BASELINE,
    tierKey: "fitted",
    published: { source: "CBO", billions: 100, window: "FY2025-2034" },
    pre2025Law: true,
    url: SAMPLE_URL,
  });
  assert.match(tuned.sentence, /was set from an existing figure, so quote CBO's published score of \+\$100\.0B over FY2025-2034/);
  assert.deepEqual(tuned.donts, [OFFICIAL_DONT, CALIBRATED_DONT, PRE_2025_DONT, WINDOW_DONT, CONVENTIONAL_DONT]);
});

test("positive figure and zero figure openings, with and without a baseline", () => {
  const positive = quoteGuide({
    name: "Eliminate Estate Tax",
    modelBillions: 412.5,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "none",
    published: null,
    pre2025Law: false,
    url: SAMPLE_URL,
  });
  assert.equal(
    positive.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Eliminate Estate Tax" would add $412.5B to federal deficits over FY2026-2035, on the CBO Feb 2026 baseline. This figure has not been checked against a published score. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );

  const zero = quoteGuide({
    name: "Revenue-Neutral Reform",
    modelBillions: 0,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "none",
    published: null,
    pre2025Law: false,
    url: SAMPLE_URL,
  });
  assert.equal(
    zero.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Revenue-Neutral Reform" would not change federal deficits over FY2026-2035, on the CBO Feb 2026 baseline. This figure has not been checked against a published score. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );

  const zeroNoBaseline = quoteGuide({
    name: "Revenue-Neutral Reform",
    modelBillions: 0,
    budgetWindow: "FY2026-2035",
    baseline: "",
    tierKey: "none",
    published: null,
    pre2025Law: false,
    url: SAMPLE_URL,
  });
  assert.equal(
    zeroNoBaseline.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Revenue-Neutral Reform" would not change federal deficits over FY2026-2035. This figure has not been checked against a published score. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
});

test("the sentence names each organization behind a source, and one ending in s takes an apostrophe only", () => {
  const fitted = quoteGuide({
    name: "Example Proposal",
    modelBillions: -3200,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "fitted",
    published: { source: "Example Actuaries", billions: -3200, window: null },
    pre2025Law: false,
    url: SAMPLE_URL,
  });
  assert.equal(
    fitted.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Example Proposal" would reduce federal deficits by $3,200.0B over FY2026-2035, on the CBO Feb 2026 baseline. The calculator\'s number here was set from an existing figure, so quote Example Actuaries\' published score of -$3,200.0B as the estimate. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );

  const unfitted = quoteGuide({
    name: "Another Example Proposal",
    modelBillions: -200,
    budgetWindow: "FY2026-2035",
    baseline: "CBO Feb 2026 baseline",
    tierKey: "reconstruction",
    published: { source: "Tax Policy Center/Jones-Summers (Table 3)", billions: -340, window: null },
    pre2025Law: false,
    url: SAMPLE_URL,
  });
  assert.equal(
    unfitted.sentence,
    'The Fiscal Policy Calculator estimates that the proposal "Another Example Proposal" would reduce federal deficits by $200.0B over FY2026-2035, on the CBO Feb 2026 baseline. The Tax Policy Center and Jones-Summers\' published score is -$340.0B. Negative figures reduce the deficit and positive figures add to it. Source: https://fiscal.lwilsesamson.com/explore/example?v=2026-12-07',
  );
});

test("every exported preset produces a well-formed quoting guide", () => {
  const index = presets();
  assert.ok(index.length > 0);
  const m = manifest();
  const scoresDate = versionRef(m.scores_date, m.scores_fingerprint);
  const site = siteUrl();
  let pre2025Count = 0;
  let calibratedPublishedCount = 0;

  for (const info of index) {
    const file = preset(info.id);
    assert.ok(file, `missing preset file for ${info.id}`);
    const c = file.conventional;
    const name = presetDisplayName(info) || shortLabel(c.policy_name);
    const status = info.status ?? null;
    const modelIdentity = onItsBaseline(estimateIdentity(c, "model"), status);
    const cite = citation({ title: name, identity: modelIdentity, path: `/explore/${info.id}`, scoresDate, site });
    const chk = checkStage(c.credibility);
    const pub = publishedScore(info, c.credibility);
    const guide = quoteGuide({
      name,
      modelBillions: c.ten_year_deficit_impact,
      budgetWindow: modelIdentity.window,
      baseline: modelIdentity.baseline,
      tierKey: chk.tierKey,
      published: pub,
      pre2025Law: Boolean(status?.pre_2025_law),
      scoredAgainst: status?.scored_against,
      url: cite.url,
    });

    assert.match(guide.sentence, /Source: https?:\/\/\S+[?&]v=\S+$/, `${info.id}: missing versioned source URL`);
    if (status?.pre_2025_law) {
      pre2025Count += 1;
      const law = status.scored_against || "the tax law in force before July 2025";
      assert.ok(guide.sentence.startsWith(`Measured against ${law}, `), `${info.id}: sentence missing its law`);
      const misuse = againstTariffs(status) ? "new revenue on top of today's tariffs" : "enacting the proposal today";
      assert.ok(
        guide.donts.some((item) => item.includes(misuse) && item.includes(law)),
        `${info.id}: donts missing its law`,
      );
    }
    if (chk.tierKey === "fitted" && pub !== null) {
      calibratedPublishedCount += 1;
      assert.ok(guide.sentence.includes("was set from an existing figure"), `${info.id}: tuned sentence does not say so`);
    }
    for (const text of [guide.sentence, ...guide.donts]) {
      assert.doesNotMatch(text, /confidence interval/i, `${info.id}: forbidden phrase`);
      assert.doesNotMatch(text, /out-of-sample/i, `${info.id}: forbidden phrase`);
      assert.doesNotMatch(text, /[\u2013\u2014]/, `${info.id}: em-dash or en-dash in "${text}"`);
    }
    assert.equal(guide.donts[0], OFFICIAL_DONT, `${info.id}: first guardrail`);
    assert.equal(guide.donts[guide.donts.length - 1], CONVENTIONAL_DONT, `${info.id}: last guardrail`);
  }

  assert.ok(pre2025Count > 0, "expected at least one pre-2025-law preset");
  assert.ok(calibratedPublishedCount > 0, "expected at least one calibrated preset with a published score");
});

test("quoting.ts contains no preset id from the index", () => {
  const source = fs.readFileSync(new URL("./quoting.ts", import.meta.url), "utf8");
  const index = presets();
  assert.ok(index.length > 0);
  for (const info of index) {
    assert.ok(!source.includes(info.id), `web/lib/quoting.ts must not mention preset id "${info.id}"`);
  }
});
