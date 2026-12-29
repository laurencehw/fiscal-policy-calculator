import assert from "node:assert/strict";
import fs from "node:fs";
import { test } from "node:test";
import { manifest, preset, presets, snapshotFile, snapshotIndex, views } from "./data";
import { presetDisplayName, shortLabel } from "./format";
import { estimateIdentity, onItsBaseline } from "./identity";
import {
  buildLabPreset,
  buildLabPresetFromSnapshot,
  checkOffsetShare,
  defaultQuoteDraft,
  EMPTY_LAB_PROGRESS,
  isCloseMatchATest,
  LAB_PRESET_IDS,
  labPinRef,
  labPresetIdFrom,
  labProgressKey,
  labUnavailableSentence,
  NO_PUBLISHED_SCORE_LINE,
  parseLabProgress,
  predictionMatches,
  whoPaysCaveat,
} from "./lab";
import { quoteGuide } from "./quoting";
import { latestEntry } from "./research";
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
    const modelIdentity = onItsBaseline(estimateIdentity(c, "model"), status);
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
      scoredAgainst: status?.scored_against,
      url: expectedCite.url,
    });

    assert.equal(v.name, expectedName);
    assert.equal(v.tenYearConventional, c.ten_year_deficit_impact);
    assert.equal(v.budgetWindow, modelIdentity.window);
    assert.equal(v.tierKey, expectedChk.tierKey);
    assert.deepEqual(v.quoteGuide, expectedGuide);

    if (v.dynamic) {
      const sum = v.dynamic.lines.reduce((total, line) => total + line.value, v.dynamic.conventional);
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

  // corporate-28pct: broken-out first year, Tax Foundation's published score, real-policy check, published who-pays.
  const corp = byId["corporate-28pct"];
  assert.ok(corp.firstYear);
  assert.ok(corp.firstYear.staticRevenue > 0);
  assert.ok(corp.firstYear.behavioralOffset > 0);
  assert.ok(corp.published);
  assert.equal(corp.published.source, "Tax Foundation");
  assert.equal(corp.tierKey, "reconstruction");
  assert.ok(corp.whoPays);
  assert.equal(corp.whoPays.engine, "published");
  assert.match(whoPaysCaveat(corp.whoPays), /The split is from the Joint Committee on Taxation\.$/);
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
  assert.match(v.quoteGuide.sentence, /This figure has not been checked against a published score\./);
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
  assert.equal(labProgressKey("top-rate-39-6", null), "fpc-classroom:lab:top-rate-39-6");
  assert.equal(labProgressKey("top-rate-39-6", ""), "fpc-classroom:lab:top-rate-39-6");
  const pinnedKey = labProgressKey("top-rate-39-6", "2026-11-05-3fe9d5533318");
  assert.notEqual(pinnedKey, labProgressKey("top-rate-39-6"));
  assert.ok(pinnedKey.includes("2026-11-05-3fe9d5533318"));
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

test("buildLabPresetFromSnapshot builds all three lab presets from the latest snapshot and matches buildLabPreset when current", () => {
  const index = snapshotIndex();
  const latest = latestEntry(index);
  assert.ok(latest, "expected at least one committed snapshot");
  const { data: snapshot } = snapshotFile(latest);
  const m = manifest();
  const currentRef = versionRef(m.scores_date, m.scores_fingerprint);
  const matchesToday = latest.id === currentRef || latest.scores_fingerprint === m.scores_fingerprint;
  const loaded = loadAllLabPresets();
  const site = siteUrl();

  for (const item of loaded) {
    const snapView = buildLabPresetFromSnapshot(snapshot, item.id, { site, info: item.info });
    assert.ok(snapView, `buildLabPresetFromSnapshot returned null for ${item.id}`);
    assert.equal(snapView.whoPays, null, `${item.id}: whoPays must be null on snapshot`);
    assert.equal(snapView.explorePath, `/explore/${item.id}?v=${snapshot.id}`);

    if (matchesToday && item.view) {
      assert.ok(snapView.firstYear && item.view.firstYear, `${item.id}: expected firstYear`);
      assert.equal(snapView.firstYear.year, item.view.firstYear.year);
      assert.ok(
        Math.abs(snapView.firstYear.staticRevenue - item.view.firstYear.staticRevenue) < 1e-3,
        `${item.id}: staticRevenue ${snapView.firstYear.staticRevenue} vs ${item.view.firstYear.staticRevenue}`,
      );
      assert.ok(
        Math.abs(snapView.firstYear.behavioralOffset - item.view.firstYear.behavioralOffset) < 1e-3,
        `${item.id}: behavioralOffset ${snapView.firstYear.behavioralOffset} vs ${item.view.firstYear.behavioralOffset}`,
      );
      assert.ok(
        Math.abs(snapView.tenYearConventional - item.view.tenYearConventional) < 1e-3,
        `${item.id}: tenYearConventional ${snapView.tenYearConventional} vs ${item.view.tenYearConventional}`,
      );
      assert.deepEqual(snapView.published, item.view.published, `${item.id}: published`);
      assert.equal(snapView.tierKey, item.view.tierKey, `${item.id}: tierKey`);
    }
  }

  assert.equal(buildLabPresetFromSnapshot(snapshot, "not-a-lab-preset", { site }), null);
  assert.equal(buildLabPresetFromSnapshot(snapshot, "salt-cap-repeal", { site }), null);
});

test("buildLabPresetFromSnapshot replays the oldest snapshot and helpers resolve pin refs and missing notices", () => {
  const index = snapshotIndex();
  assert.ok(index.snapshots.length >= 2, "expected at least two committed snapshots");
  const oldest = index.snapshots[0];
  const latest = latestEntry(index)!;
  const { data: oldSnapshot } = snapshotFile(oldest);
  const site = siteUrl();

  for (const id of LAB_PRESET_IDS) {
    const view = buildLabPresetFromSnapshot(oldSnapshot, id, { site });
    assert.ok(view, `oldest snapshot missing ${id}`);
    assert.equal(view.whoPays, null);
    assert.ok(view.firstYear, `${id}: expected firstYear in oldest snapshot`);
    assert.ok(view.dynamic, `${id}: expected dynamic in oldest snapshot`);
    // That version did not count the interest on existing debt.
    assert.deepEqual(view.dynamic.lines.map((line) => line.key), ["feedback", "added"], id);
    const sum = view.dynamic.lines.reduce((total, line) => total + line.value, view.dynamic.conventional);
    assert.ok(Math.abs(sum - view.dynamic.total) <= 0.05, `${id}: dynamic parts mismatch`);
    assert.ok(view.quoteGuide.sentence.includes(`v=${oldest.id}`), `${id}: quote sentence missing snapshot ref`);
  }

  const m = manifest();
  const currentRef = versionRef(m.scores_date, m.scores_fingerprint);
  assert.equal(labPinRef(index, currentRef), latest.id);
  assert.equal(labPinRef(index, "2099-01-01-000000000000"), latest.id);

  const missingDate = labUnavailableSentence(index, "2026-10-01");
  assert.match(missingDate, /^This link names figures dated 1 October 2026, and this site holds no snapshot from that date/);
  const missingId = labUnavailableSentence(index, "2026-11-19-000000000000");
  assert.match(missingId, /names snapshot 2026-11-19-000000000000, which this site has no record of/);
  assert.match(missingId, /Snapshots from that date: 2026-11-19-/);
});

test("next.config.ts rewrites /classroom/lab?v= to /classroom/lab/at/:v and the pinned route uses resolveSnapshot and noindex", () => {
  const nextConfig = fs.readFileSync(new URL("../next.config.ts", import.meta.url), "utf8");
  assert.ok(nextConfig.includes('source: "/classroom/lab"'), "next.config.ts should match /classroom/lab");
  assert.ok(
    nextConfig.includes('destination: "/classroom/lab/at/:v"'),
    "next.config.ts should rewrite to /classroom/lab/at/:v",
  );

  const pinnedPage = fs.readFileSync(new URL("../app/classroom/lab/at/[v]/page.tsx", import.meta.url), "utf8");
  assert.ok(pinnedPage.includes("resolveSnapshot"), "pinned lab route should call resolveSnapshot");
  assert.ok(pinnedPage.includes("latestEntry"), "pinned lab route should call latestEntry");
  assert.ok(pinnedPage.includes("index: false"), "pinned lab route should set robots index: false");
  assert.ok(pinnedPage.includes("dynamicParams = true"), "pinned lab route should set dynamicParams = true");
});

test("lab page and component sources contain no dollar figure, no API calls, and no em-dashes or en-dashes", () => {
  const files = [
    ["app/classroom/lab/page.tsx", new URL("../app/classroom/lab/page.tsx", import.meta.url)],
    ["app/classroom/lab/LabBody.tsx", new URL("../app/classroom/lab/LabBody.tsx", import.meta.url)],
    ["app/classroom/lab/at/[v]/page.tsx", new URL("../app/classroom/lab/at/[v]/page.tsx", import.meta.url)],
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
