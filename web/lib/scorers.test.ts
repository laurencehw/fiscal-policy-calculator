import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { PEER_SCORERS, SCORERS_INTRO, scorersVerifiedOn } from "./scorers";

const EXPECTED_IDS = [
  "cbo",
  "jct",
  "treasury-ota",
  "tpc",
  "pwbm",
  "tax-foundation",
  "policyengine",
  "crfb",
  "budget-lab",
];

const BANNED_WORDS = /\b(?:best|leading|world-class|unlike|worse|inferior|biased|partisan)\b/i;

function parseIsoDateUtc(iso: string): Date | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!match) return null;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const date = new Date(Date.UTC(year, month - 1, day));
  if (
    Number.isNaN(date.getTime()) ||
    date.getUTCFullYear() !== year ||
    date.getUTCMonth() !== month - 1 ||
    date.getUTCDate() !== day
  ) {
    return null;
  }
  return date;
}

test("PEER_SCORERS has nine unique entries in the expected order", () => {
  assert.equal(PEER_SCORERS.length, 9);
  const ids = PEER_SCORERS.map((entry) => entry.id);
  assert.equal(new Set(ids).size, ids.length);
  assert.deepEqual(ids, EXPECTED_IDS);
});

test("every peer scorer entry has required text, https URLs, sentence form and valid verified_date", () => {
  const maxAllowedMs = Date.now() + 24 * 60 * 60 * 1000;

  for (const entry of PEER_SCORERS) {
    assert.ok(entry.name.trim().length > 0, `${entry.id}: empty name`);
    assert.ok(entry.role.trim().length > 0, `${entry.id}: empty role`);
    assert.ok(entry.relation.trim().length > 0, `${entry.id}: empty relation`);
    assert.ok(entry.goThere.trim().length > 0, `${entry.id}: empty goThere`);

    assert.ok(entry.url.startsWith("https://"), `${entry.id}: url must start with https://`);
    assert.ok(entry.source_urls.length >= 1, `${entry.id}: must have at least one source_urls entry`);
    for (const sourceUrl of entry.source_urls) {
      assert.ok(sourceUrl.startsWith("https://"), `${entry.id}: source URL must start with https://`);
    }

    assert.match(entry.verified_date, /^\d{4}-\d{2}-\d{2}$/, `${entry.id}: invalid verified_date format`);
    const parsed = parseIsoDateUtc(entry.verified_date);
    assert.ok(parsed !== null, `${entry.id}: verified_date is not a real date`);
    assert.ok(parsed.getTime() <= maxAllowedMs, `${entry.id}: verified_date is in the future`);

    assert.ok(entry.goThere.startsWith("For "), `${entry.id}: goThere must start with "For "`);
    assert.ok(entry.goThere.endsWith("."), `${entry.id}: goThere must end with a period`);
    assert.ok(entry.relation.endsWith("."), `${entry.id}: relation must end with a period`);
    assert.ok(entry.role.endsWith("."), `${entry.id}: role must end with a period`);
  }
});

test("scorers module strings contain no dashes, dollar signs or editorializing words", () => {
  const strings: [string, string][] = [["SCORERS_INTRO", SCORERS_INTRO]];
  for (const entry of PEER_SCORERS) {
    strings.push(
      [`${entry.id}.id`, entry.id],
      [`${entry.id}.name`, entry.name],
      [`${entry.id}.url`, entry.url],
      [`${entry.id}.role`, entry.role],
      [`${entry.id}.relation`, entry.relation],
      [`${entry.id}.goThere`, entry.goThere],
      [`${entry.id}.verified_date`, entry.verified_date],
    );
    entry.source_urls.forEach((sourceUrl, idx) => {
      strings.push([`${entry.id}.source_urls[${idx}]`, sourceUrl]);
    });
  }

  for (const [label, text] of strings) {
    assert.doesNotMatch(text, /[\u2014\u2013]/, `${label}: em-dash or en-dash not allowed`);
    assert.ok(!text.includes("$"), `${label}: dollar sign not allowed`);
    // Allow "nonpartisan" / "non-partisan", plus the attributed TPC self-description
    // "says it is best known for" copied verbatim from TPC's own about page.
    const cleaned = text
      .replace(/\bnon-?partisan\b/gi, "")
      .replace(/\bsays it is best known for\b/gi, "");
    assert.doesNotMatch(cleaned, BANNED_WORDS, `${label}: disallowed word in "${text}"`);
  }
});

test("SCORERS_INTRO and scorersVerifiedOn return expected content", () => {
  assert.ok(SCORERS_INTRO.includes("I do not compete"));
  assert.ok(SCORERS_INTRO.includes("go there directly"));

  const expectedMax = [...PEER_SCORERS.map((entry) => entry.verified_date)].sort().at(-1);
  assert.equal(scorersVerifiedOn(), expectedMax);
  assert.equal(
    scorersVerifiedOn([
      { ...PEER_SCORERS[0], verified_date: "2025-05-01" },
      { ...PEER_SCORERS[1], verified_date: "2026-12-07" },
      { ...PEER_SCORERS[2], verified_date: "2026-03-15" },
    ]),
    "2026-12-07",
  );
});

test("about and methods pages wire up the other-scorers section and anchor link", () => {
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const aboutSource = fs.readFileSync(path.join(webDir, "app", "about", "page.tsx"), "utf8");
  assert.ok(aboutSource.includes('id="other-scorers"'), 'about/page.tsx missing id="other-scorers"');
  assert.match(aboutSource, /from\s+["']@\/lib\/scorers["']/, 'about/page.tsx must import from "@/lib/scorers"');

  const methodsSource = fs.readFileSync(path.join(webDir, "app", "methods", "page.tsx"), "utf8");
  assert.ok(methodsSource.includes("/about#other-scorers"), 'methods/page.tsx missing "/about#other-scorers"');
});

test("warns without failing if any verified_date is more than 365 days old", () => {
  const cutoffMs = Date.now() - 365 * 24 * 60 * 60 * 1000;
  const staleIds: string[] = [];
  for (const entry of PEER_SCORERS) {
    const parsed = parseIsoDateUtc(entry.verified_date);
    if (parsed && parsed.getTime() < cutoffMs) {
      staleIds.push(entry.id);
    }
  }
  if (staleIds.length > 0) {
    console.warn(`Peer scorer descriptions older than 365 days (re-check): ${staleIds.join(", ")}`);
  }
  assert.ok(Array.isArray(staleIds));
});
