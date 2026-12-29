import { test } from "node:test";
import assert from "node:assert/strict";
import { glossary, parameters } from "./data";
import {
  BENCHMARK_TIERS_GROUP,
  allGlossaryAnchors,
  benchmarkTierEntries,
  groupAnchor,
  groupGlossaryEntries,
  indexGlossaryParameters,
  parameterSourceNote,
  relatedLabel,
  resolveGlossaryParameters,
} from "./glossary";
import { FIGURE_TIER_KEYS, FIGURE_TIERS, RETIRED_TIER } from "./tiers";

test("resolveGlossaryParameters joins entries to parameters.json display and source", () => {
  const file = glossary();
  const params = parameters();
  const byId = indexGlossaryParameters(params);

  const etiEntry = file.entries.find((entry) => entry.id === "elasticity-of-taxable-income");
  assert.ok(etiEntry, "expected elasticity-of-taxable-income entry");
  const joinedEti = resolveGlossaryParameters(etiEntry, byId);
  const liveEti = byId.eti;
  assert.ok(liveEti);
  assert.equal(joinedEti[0].id, "eti");
  assert.equal(joinedEti[0].display, liveEti.display);
  assert.equal(joinedEti[0].source, liveEti.source);
  assert.equal(joinedEti[0].href, "/parameters#eti");

  const crowdEntry = file.entries.find((entry) => entry.id === "crowding-out");
  assert.ok(crowdEntry, "expected crowding-out entry");
  const joinedCrowd = resolveGlossaryParameters(crowdEntry, byId);
  assert.deepEqual(joinedCrowd.map((item) => item.id), crowdEntry.parameter_ids);
  assert.ok(joinedCrowd.some((item) => item.id === "investment_from_long_rate"));

  // A parameter without a source is my assumption, and the glossary says so.
  const unsourced = params.find((param) => !param.source);
  assert.ok(unsourced, "expected a parameter without a source");
  const [assumed] = resolveGlossaryParameters({ ...etiEntry, parameter_ids: [unsourced.id] }, byId);
  assert.equal(parameterSourceNote(assumed), ". My assumption");

  let totalLinked = 0;
  for (const entry of file.entries) {
    const resolved = resolveGlossaryParameters(entry, byId);
    assert.equal(resolved.length, entry.parameter_ids.length, entry.id);
    for (const item of resolved) {
      totalLinked += 1;
      const live = byId[item.id];
      assert.ok(live, item.id);
      assert.equal(item.display, live.display, item.id);
      assert.equal(item.source, live.source, item.id);
      assert.equal(item.href, `/parameters#${live.id}`, item.id);
    }
  }
  assert.ok(totalLinked >= 10, `expected at least 10 parameter joins, got ${totalLinked}`);
});

test("anchors are unique across glossary entries, benchmark tier anchors, and group anchors", () => {
  const file = glossary();
  const tiers = benchmarkTierEntries();
  const anchors = allGlossaryAnchors(file.entries, tiers);
  assert.equal(new Set(anchors).size, anchors.length, "duplicate entry or tier anchor");

  const groupIds = [
    ...groupGlossaryEntries(file).map((section) => section.id),
    groupAnchor(BENCHMARK_TIERS_GROUP),
  ];
  assert.equal(new Set(groupIds).size, groupIds.length, "duplicate group anchor");

  const combined = [...anchors, ...groupIds];
  assert.equal(new Set(combined).size, combined.length, "collision between group and item anchors");
});

test("benchmarkTierEntries reads directly from web/lib/tiers.ts with tier-<key> anchors", () => {
  const tiers = benchmarkTierEntries();
  const expectedKeys = [...FIGURE_TIER_KEYS, RETIRED_TIER.key];
  assert.deepEqual(
    tiers.map((item) => item.key),
    expectedKeys,
  );
  for (const item of tiers) {
    assert.equal(item.anchor, `tier-${item.key}`);
    if (item.key === RETIRED_TIER.key) {
      assert.equal(item.name, RETIRED_TIER.name);
      assert.equal(item.description, RETIRED_TIER.description);
      assert.equal(item.href, RETIRED_TIER.href);
    } else {
      const source = FIGURE_TIERS[item.key as keyof typeof FIGURE_TIERS];
      assert.equal(item.name, source.name);
      assert.equal(item.description, source.description);
      assert.equal(item.href, source.href);
    }
  }
});

test("groupGlossaryEntries keeps exported group order and relatedLabel formats routes", () => {
  const file = glossary();
  const sections = groupGlossaryEntries(file);
  assert.deepEqual(
    sections.map((section) => section.group),
    file.groups,
  );
  assert.equal(
    sections.reduce((sum, section) => sum + section.entries.length, 0),
    file.entries.length,
  );
  assert.equal(relatedLabel("/methods"), "Methods");
  assert.equal(relatedLabel("/audit#ledger"), "Audit (benchmark ledger)");
  assert.equal(relatedLabel("/social-security"), "Social Security");
});
