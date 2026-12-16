import { test } from "node:test";
import assert from "node:assert/strict";
import { glossary } from "./data";
import { allGlossaryAnchors } from "./glossary";
import {
  READING_AIDS,
  READING_AID_PAGES,
  bulletText,
  countWords,
  isTermRef,
  resolveTermRef,
  type ReadingBullet,
} from "./readingAids";
import { FIGURE_TIER_KEYS, FIGURE_TIERS, RETIRED_TIER, isFigureTierKey } from "./tiers";

/** Template bullets for every page, with no data arguments passed. */
function allTemplateSets(): { label: string; bullets: readonly ReadingBullet[] }[] {
  return [
    ...FIGURE_TIER_KEYS.map((tierKey) => ({
      label: `explore (${tierKey})`,
      bullets: READING_AIDS.explore({ tierKey }),
    })),
    { label: "build", bullets: READING_AIDS.build },
    { label: "tailor", bullets: READING_AIDS.tailor },
    { label: "social-security", bullets: READING_AIDS["social-security"] },
    { label: "generations", bullets: READING_AIDS.generations },
    { label: "states", bullets: READING_AIDS.states() },
  ];
}

test("READING_AIDS covers all six pages with 1 to 3 bullets, at most 75 words, and at most 2 terms per bullet", () => {
  assert.deepEqual(Object.keys(READING_AIDS), [...READING_AID_PAGES]);

  const sets = [
    ...allTemplateSets(),
    ...FIGURE_TIER_KEYS.map((tierKey) => ({
      label: `explore (${tierKey}, with window)`,
      bullets: READING_AIDS.explore({ tierKey, budgetWindow: "FY2026-2035" }),
    })),
    { label: "states (with count)", bullets: READING_AIDS.states({ stateCount: 10 }) },
  ];

  for (const { label, bullets } of sets) {
    assert.ok(
      bullets.length >= 1 && bullets.length <= 3,
      `${label}: expected 1 to 3 bullets, got ${bullets.length}`,
    );
    const words = countWords(bullets);
    assert.ok(words <= 75, `${label}: expected at most 75 words, got ${words}`);
    bullets.forEach((bullet, index) => {
      const terms = bullet.filter(isTermRef);
      assert.ok(
        terms.length <= 2,
        `${label} bullet ${index + 1}: expected at most 2 terms, got ${terms.length}`,
      );
    });
  }
});

test("every term reference resolves to a glossary entry or tier with a live /glossary anchor", () => {
  const file = glossary();
  const validAnchors = new Set(allGlossaryAnchors(file.entries));
  const entryById = new Map(file.entries.map((entry) => [entry.id, entry]));

  for (const { label, bullets } of allTemplateSets()) {
    for (const bullet of bullets) {
      for (const part of bullet) {
        if (!isTermRef(part)) continue;
        const resolved = resolveTermRef(part, file);
        assert.ok(resolved, `${label}: unresolved term "${part.term}"`);
        assert.equal(resolved.text, part.text, `${label}: text mismatch for "${part.term}"`);
        assert.ok(resolved.definition.length > 0, `${label}: empty definition for "${part.term}"`);
        assert.ok(
          resolved.href.startsWith("/glossary#"),
          `${label}: href for "${part.term}" must link to /glossary#<id>`,
        );
        const anchor = resolved.href.slice("/glossary#".length);
        assert.ok(validAnchors.has(anchor), `${label}: anchor "#${anchor}" missing on /glossary`);

        if (part.term.startsWith("tier:")) {
          const key = part.term.slice("tier:".length);
          if (key === RETIRED_TIER.key) {
            assert.equal(resolved.definition, RETIRED_TIER.description);
          } else {
            assert.ok(isFigureTierKey(key), `${label}: unknown tier key "${key}"`);
            assert.equal(resolved.definition, FIGURE_TIERS[key].description);
          }
        } else {
          const entry = entryById.get(part.term);
          assert.ok(entry, `${label}: missing glossary entry "${part.term}"`);
          assert.equal(resolved.definition, entry.short_def);
        }
      }
    }
  }

  assert.equal(resolveTermRef({ term: "does-not-exist", text: "none" }, file), null);
  assert.equal(resolveTermRef({ term: "tier:unknown", text: "none" }, file), null);
});

test("bullet templates contain no digits, dollar signs, em-dashes, en-dashes, or banned filler", () => {
  const forbiddenVoice = /\b(simply|just|crucially)\b|it's important to note/i;

  for (const { label, bullets } of allTemplateSets()) {
    for (const bullet of bullets) {
      const text = bulletText(bullet);
      assert.doesNotMatch(text, /[0-9$]/, `${label}: digit or "$" found in "${text}"`);
      assert.doesNotMatch(text, /[\u2013\u2014]/, `${label}: en-dash or em-dash found in "${text}"`);
      assert.doesNotMatch(text, forbiddenVoice, `${label}: banned phrase found in "${text}"`);
    }
  }

  const exploreWithWindow = READING_AIDS.explore({ tierKey: "out_of_sample", budgetWindow: "FY2026-2035" });
  assert.ok(bulletText(exploreWithWindow[0]).includes("FY2026-2035"));

  const statesWithCount = READING_AIDS.states({ stateCount: 10 });
  assert.ok(bulletText(statesWithCount[0]).includes("10 largest states"));
});

test("explore tier term matches FIGURE_TIERS for every tier key", () => {
  const file = glossary();

  for (const tierKey of FIGURE_TIER_KEYS) {
    const bullets = READING_AIDS.explore({ tierKey, budgetWindow: "FY2026-2035" });
    const tierRefs = bullets
      .flat()
      .filter(isTermRef)
      .filter((ref) => ref.term.startsWith("tier:"));
    assert.equal(tierRefs.length, 1, `${tierKey}: expected exactly one tier term`);
    const ref = tierRefs[0];
    assert.equal(ref.term, `tier:${tierKey}`);
    assert.equal(ref.text, FIGURE_TIERS[tierKey].badge);

    const resolved = resolveTermRef(ref, file);
    assert.ok(resolved);
    assert.equal(resolved.definition, FIGURE_TIERS[tierKey].description);
    assert.equal(resolved.href, `/glossary#tier-${tierKey}`);
  }
});

test("countWords counts words across plain text and term references", () => {
  assert.equal(countWords([]), 0);
  assert.equal(
    countWords([
      ["One ", { term: "baseline", text: "two three" }, " four."],
      ["Five six."],
    ]),
    6,
  );
});
