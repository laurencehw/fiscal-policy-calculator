// A comparison figure counts as published only when a document prints it (24 Dec 2026).
import { test } from "node:test";
import assert from "node:assert/strict";
import { compareCards } from "./compareData";
import { buildCatalog, preset, presets, snapshotFile, snapshotIndex, views } from "./data";
import { buildPriceNote } from "./explore";
import { money } from "./format";
import { frozenView } from "./frozenPreset";
import { estimateIdentity, tierBadge } from "./identity";
import { currentLawFigure } from "./lawStatus";
import { ogCard } from "./ogcard";
import { listPriceStatus } from "./package";
import { latestEntry } from "./research";
import { checkStage, checkedSentence, closestFigures, closestLabel, publishedScore, publishedStage } from "./scoreparts";
import { takeaway } from "./takeaway";

const unscored = presets().filter((p) => p.cbo_score !== null && !p.cbo_published);
const buildRows = new Map(buildCatalog().map((r) => [r.build_id, r]));

test("a page whose figure nobody published says why and links the closest published figures", () => {
  assert.ok(unscored.length > 0);
  for (const info of unscored) {
    const c = preset(info.id)!.conventional;
    const cred = c.credibility!;
    const reason = cred.no_score_reason ?? "";
    assert.match(reason, /^[A-Z].+\.$/, info.id);
    assert.deepEqual(publishedStage(info, cred, c.budget_window), { kind: "unpublished", line: reason }, info.id);
    assert.equal(
      checkedSentence(cred, c.ten_year_deficit_impact, c.budget_window),
      `${reason.slice(0, -1)}, so this page shows no gap.`,
      info.id,
    );
    const closest = closestFigures(cred);
    assert.ok(closest.length > 0, info.id);
    for (const figure of closest) {
      assert.match(figure.url, /^https:\/\//, info.id);
      assert.match(figure.text, /\$[\d,.]+B.*\.$/, info.id);
      assert.ok(figure.source, info.id);
    }
    assert.equal(closestLabel(closest), closest.length === 1 ? "Closest published figure" : "Closest published figures", info.id);
  }
});

test("so does a page that was never compared with anything, when a search found no score of it", () => {
  const cred = preset("bonus-depreciation-repeal")!.conventional.credibility!;
  const info = presets().find((p) => p.id === "bonus-depreciation-repeal")!;
  assert.equal(info.cbo_score, null);
  assert.deepEqual(publishedStage(info, cred, "FY2026-2035"), {
    kind: "none",
    line: "I found no published score of ending the write-off.",
  });
  assert.equal(
    checkedSentence(cred, -538.4, "FY2026-2035"),
    "I found no published score of ending the write-off, so this page shows no gap.",
  );
  assert.deepEqual(closestFigures(cred).map((f) => f.source), [
    "Joint Committee on Taxation, July 2025",
    "Budget Lab at Yale, January 2025",
  ]);
});

test("a page with a published score has no such reason", () => {
  for (const info of presets()) {
    if (!info.cbo_published) continue;
    const cred = preset(info.id)!.conventional.credibility;
    assert.equal(cred?.no_score_reason ?? null, null, info.id);
    assert.deepEqual(closestFigures(cred), [], info.id);
  }
});

test("no such page quotes the figure nobody published, or a gap from it", () => {
  for (const info of unscored) {
    const c = preset(info.id)!.conventional;
    const lawNow = currentLawFigure(info.status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
    assert.equal(publishedScore(info, c.credibility), null, info.id);
    assert.equal(compareCards([info.id])[0].gap ?? null, null, info.id);
    const said = [
      takeaway({ c, dist: views(info.id)?.distribution, status: info.status, currentLaw: lawNow, isPublished: false }),
      checkedSentence(c.credibility!, c.ten_year_deficit_impact, c.budget_window),
      checkStage(c.credibility).line ?? "",
      buildPriceNote(buildRows.get(info.id)!, c.ten_year_deficit_impact, money),
      JSON.stringify(ogCard(c, info, lawNow, [])),
    ].join("\n");
    assert.doesNotMatch(said, /\d% (from|away|off)/, `${info.id}: ${said}`);
    // The child credit's own score equals its reference figure, because it was set to match it.
    const reference = money(info.cbo_score!);
    if (reference !== money(c.ten_year_deficit_impact)) assert.ok(!said.includes(reference), `${info.id}: ${said}`);
  }
});

test("the tag beside such a score gives the reason, and says where a range comes from or why there is none", () => {
  for (const info of unscored) {
    const c = preset(info.id)!.conventional;
    const reason = c.credibility!.no_score_reason!;
    const checks = c.credibility!.n_tier1_rows ?? 0;
    const identity = estimateIdentity(c, "model");
    assert.equal(identity.tier, checks > 0 ? "out_of_sample" : "none", info.id);
    const badge = tierBadge(identity)!;
    assert.equal(badge.label, "No benchmark", info.id);
    assert.ok(badge.title.startsWith(reason), `${info.id}: ${badge.title}`);
    assert.equal(badge.title === reason, !c.credibility!.withheld_class && checks === 0, info.id);
    if (checks > 0) assert.match(badge.title, new RegExp(` On ${checks} CBO, JCT and Treasury options of this kind `), info.id);
  }
});

test("Build lists a policy nobody has scored at the calculator's own figure", () => {
  for (const info of unscored) {
    const row = buildRows.get(info.id);
    assert.ok(row, info.id);
    assert.equal(listPriceStatus(row), "calculator", info.id);
    assert.ok(Math.abs(row.score - preset(info.id)!.conventional.ten_year_deficit_impact) < 0.051, info.id);
    assert.equal(row.source_date, "", info.id);
    assert.equal(row.source_url, "", info.id);
  }
  for (const row of buildRows.values()) assert.notEqual(listPriceStatus(row), "unpublished", row.build_id);
});

test("a dated page gives the reason its snapshot recorded", () => {
  const { data } = snapshotFile(latestEntry(snapshotIndex())!);
  for (const info of unscored) {
    const line = preset(info.id)!.conventional.credibility!.no_score_reason;
    assert.deepEqual(frozenView(data, info.id)!.published, { kind: "unpublished", line }, info.id);
  }
});
