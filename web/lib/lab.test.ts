import assert from "node:assert/strict";
import fs from "node:fs";
import { test } from "node:test";
import { manifest, preset, presets, views } from "./data";
import { presetDisplayName, shortLabel } from "./format";
import { againstPre2025Law, estimateIdentity } from "./identity";
import {
  buildLabPreset,
  checkOffsetShare,
  defaultQuoteDraft,
  EMPTY_LAB_PROGRESS,
  isCloseMatchATest,
  LAB_PRESET_IDS,
  labPresetIdFrom,
  labProgressKey,
  NO_PUBLISHED_SCORE_LINE,
  parseLabProgress,
  predictionMatches,
} from "./lab";
import { quoteGuide } from "./quoting";
import { checkStage, publishedScore } from "./scoreparts";
import { citation, versionRef } from "./share";
import { siteUrl } from "./site";
import { FIGURE_TIER_KEYS, FIGURE_TIERS } from "./tiers";

function loadAllLabPresets() {
  const m = manifest();
  const scoresDate = versionRef(m.scores_date, m.scores_fingerprint);
  const index = presets();
  const site = siteUrl();
  return LAB_PRESET_IDS.map((id) => {
    const file = preset(id);
    const info = index.find((row) => row.id === id) ?? null;
    const v = views(id);
    return {
      id,
      file,
      info,
      views: v,
      scoresDate,
      site,
      view: buildLabPreset({ id, file, info, views: v, scoresDate, site }),
    };
  });
}

test("each LAB_PRESET_ID loads from site_data and builds a lab view matching PresetBody", () => {
  assert.deepEqual([...LAB_PRESET_IDS], ["top-rate-39-6", "corporate-28pct", "millionaire-surtax-5pp"]);
  const loaded = loadAllLabPresets();

  for (const item of loaded) {
    assert.ok(item.file, `missing site_data preset file for ${item.id}`);
    assert.ok(item.view, `buildLabPreset returned null for ${item.id}`);
    const v = item.view;
    const c = item.file.conventional;
    const status = item.info?.status ?? null;
    const baseIdentity = estimateIdentity(c, "model");
    const modelIdentity = status?.pre_2025_law ? againstPre2025Law(baseIdentity) : baseIdentity;
    const expectedName = item.info ? presetDisplayName(item.info) : shortLabel(c.policy_name);
    const expectedCite = citation({
      title: expectedName,
      identity: modelIdentity,
      path: `/explore/${item.id}`,
      scoresDate: item.scoresDate,
      site: item.site,
    });
    const expectedPub = publishedScore(item.info, c.credibility);
    const expectedChk = checkStage(c.credibility);
    const expectedGuide = quoteGuide({
      name: expectedName,
      modelBillions: c.ten_year_deficit_impact,
      budgetWindow: modelIdentity.window,
      baseline: modelIdentity.baseline,
      tierKey: expectedChk.tierKey,
      published: expectedPub,
      pre2025Law: Boolean(status?.pre_2025_law),
      url: expectedCite.url,
    });

    assert.equal(v.name, expectedName);
    assert.equal(v.tenYearConventional, c.ten_year_deficit_impact);
    assert.equal(v.budgetWindow, modelIdentity.window);
    assert.equal(v.tierKey, expectedChk.tierKey);
    assert.deepEqual(v.quoteGuide, expectedGuide);

    if (v.dynamic) {
      const sum = v.dynamic.conventional + v.dynamic.revenueFeedbackDeficit + v.dynamic.debtService;
      assert.ok(
        Math.abs(sum - v.dynamic.total) <= 0.05,
        `${item.id}: dynamic parts (${sum}) differ from total (${v.dynamic.total})`,
      );
    }
  }

  const byId = Object.fromEntries(loaded.map((item) => [item.id, item.view!]));

  // top-rate-39-6: broken-out first year, Treasury published score, option check, microsim who-pays.
  const top = byId["top-rate-39-6"];
  assert.ok(top.firstYear);
  assert.ok(top.firstYear.staticRevenue > 0);
  assert.ok(top.firstYear.behavioralOffset > 0);
  assert.ok(
    Math.abs(
      top.firstYear.offsetSharePct -
        (Math.abs(top.firstYear.behavioralOffset) / Math.abs(top.firstYear.staticRevenue)) * 100,
    ) < 1e-9,
  );
  assert.ok(top.published);
  assert.equal(top.published.source, "Treasury");
  assert.equal(top.tierKey, "out_of_sample");
  assert.ok(top.whoPays);
  assert.equal(top.whoPays.engine, "microsim");
  assert.ok(top.dynamic);

  // corporate-28pct: broken-out first year, Treasury published score, real-policy check, synthetic who-pays.
  const corp = byId["corporate-28pct"];
  assert.ok(corp.firstYear);
  assert.ok(corp.firstYear.staticRevenue > 0);
  assert.ok(corp.firstYear.behavioralOffset > 0);
  assert.ok(corp.published);
  assert.equal(corp.published.source, "Treasury");
  assert.equal(corp.tierKey, "reconstruction");
  assert.ok(corp.whoPays);
  assert.equal(corp.whoPays.engine, "synthetic");
  assert.ok(corp.dynamic);
});

test("millionaire-surtax-5pp matches PresetBody: no published score, no benchmark, so a close match is not a test", () => {
  const loaded = loadAllLabPresets().find((item) => item.id === "millionaire-surtax-5pp")!;
  assert.ok(loaded.file && loaded.info && loaded.view);
  const v = loaded.view;

  assert.equal(publishedScore(loaded.info, loaded.file.conventional.credibility), null);
  assert.equal(v.published, null);
  assert.ok(v.noPublishedNote?.includes(NO_PUBLISHED_SCORE_LINE));
  assert.equal(v.tierKey, checkStage(loaded.file.conventional.credibility).tierKey);
  assert.equal(v.tierKey, "none");
  assert.equal(isCloseMatchATest(v.tierKey).isTest, false);
  assert.ok(v.firstYear);
  assert.ok(v.quoteGuide.sentence.includes(NO_PUBLISHED_SCORE_LINE));
});

test("unknown ids or missing preset files return null", () => {
  const sampleFile = preset("top-rate-39-6");
  assert.equal(
    buildLabPreset({
      id: "not-a-lab-preset",
      file: sampleFile,
      info: null,
      views: null,
      scoresDate: "2026-12-12",
      site: siteUrl(),
    }),
    null,
  );
  assert.equal(
    buildLabPreset({
      id: "salt-cap-repeal",
      file: preset("salt-cap-repeal"),
      info: null,
      views: null,
      scoresDate: "2026-12-12",
      site: siteUrl(),
    }),
    null,
  );
  assert.equal(
    buildLabPreset({
      id: "top-rate-39-6",
      file: null,
      info: null,
      views: null,
      scoresDate: "2026-12-12",
      site: siteUrl(),
    }),
    null,
  );
});

test("offset-share check accepts within 2 percentage points and rejects outside", () => {
  assert.equal(checkOffsetShare(34.6, 34.6)?.withinTolerance, true);
  assert.equal(checkOffsetShare(36.6, 34.6)?.withinTolerance, true);
  assert.equal(checkOffsetShare(32.6, 34.6)?.withinTolerance, true);
  assert.equal(checkOffsetShare(35, 34.6)?.withinTolerance, true);
  assert.equal(checkOffsetShare(36.7, 34.6)?.withinTolerance, false);
  assert.equal(checkOffsetShare(32.5, 34.6)?.withinTolerance, false);
  assert.equal(checkOffsetShare(10, 34.6)?.withinTolerance, false);
  assert.equal(checkOffsetShare(Number.NaN, 34.6), null);
  assert.equal(checkOffsetShare(34.6, Number.POSITIVE_INFINITY), null);
});

test("isCloseMatchATest answers no for fitted and none, yes for other tiers, worded from FIGURE_TIERS", () => {
  for (const key of FIGURE_TIER_KEYS) {
    const answer = isCloseMatchATest(key);
    const expectTest = key !== "fitted" && key !== "none";
    assert.equal(answer.isTest, expectTest, key);
    assert.equal(answer.label, expectTest ? "Yes" : "No", key);
    assert.ok(answer.explanation.startsWith(`${answer.label}. `), key);
    assert.ok(answer.explanation.includes(FIGURE_TIERS[key].description), key);
  }
});

test("progress key, defensive parsing, preset fallback, sign matching and default quote draft", () => {
  assert.equal(labProgressKey("top-rate-39-6"), "fpc-classroom:lab:top-rate-39-6");
  assert.equal(labPresetIdFrom("corporate-28pct"), "corporate-28pct");
  assert.equal(labPresetIdFrom("unknown"), "top-rate-39-6");
  assert.equal(labPresetIdFrom(null), "top-rate-39-6");

  assert.deepEqual(parseLabProgress(null), EMPTY_LAB_PROGRESS);
  assert.deepEqual(parseLabProgress("not json"), EMPTY_LAB_PROGRESS);
  assert.deepEqual(parseLabProgress("[]"), EMPTY_LAB_PROGRESS);

  const parsed = parseLabProgress(
    JSON.stringify({
      predictSign: "reduces",
      predictSize: "about a quarter trillion",
      offsetInput: "35",
      offsetChecked: true,
      isTestAnswer: "yes",
      takeaway: "Top-bracket responses reduce the static gain.",
      quoteDraft: 42,
    }),
  );
  assert.equal(parsed.predictSign, "reduces");
  assert.equal(parsed.predictSize, "about a quarter trillion");
  assert.equal(parsed.offsetInput, "35");
  assert.equal(parsed.offsetChecked, true);
  assert.equal(parsed.step2Revealed, true);
  assert.equal(parsed.isTestAnswer, "yes");
  assert.equal(parsed.takeaway, "Top-bracket responses reduce the static gain.");
  assert.equal(parsed.quoteDraft, null);

  const badSigns = parseLabProgress(JSON.stringify({ predictSign: "maybe", isTestAnswer: "sure" }));
  assert.equal(badSigns.predictSign, null);
  assert.equal(badSigns.isTestAnswer, null);

  assert.equal(predictionMatches("reduces", -231.4), true);
  assert.equal(predictionMatches("adds", -231.4), false);
  assert.equal(predictionMatches("adds", 100), true);
  assert.equal(predictionMatches(null, -231.4), null);
  assert.equal(predictionMatches("reduces", 0), null);

  assert.equal(defaultQuoteDraft("Guide sentence.", "My takeaway."), "Guide sentence.\n\nMy takeaway.");
  assert.equal(defaultQuoteDraft("Guide sentence.", "   "), "Guide sentence.");
});

test("lab page and component sources contain no dollar figure, no API calls, and no em-dashes or en-dashes", () => {
  const files = [
    ["app/classroom/lab/page.tsx", new URL("../app/classroom/lab/page.tsx", import.meta.url)],
    ["components/GuidedLab.tsx", new URL("../components/GuidedLab.tsx", import.meta.url)],
    ["lib/lab.ts", new URL("./lab.ts", import.meta.url)],
  ] as const;

  for (const [label, url] of files) {
    const source = fs.readFileSync(url, "utf8");
    assert.doesNotMatch(source, /\$\d/, `${label}: must not hardcode a dollar figure`);
    assert.doesNotMatch(source, /\bfetch\s*\(/, `${label}: must not call fetch`);
    assert.doesNotMatch(source, /\/api\//, `${label}: must not reference /api/`);
    assert.doesNotMatch(source, /[\u2013\u2014]/, `${label}: must not contain em-dash or en-dash`);
    assert.doesNotMatch(source, /dangerouslySetInnerHTML/, `${label}: must not use dangerouslySetInnerHTML`);
  }
});
