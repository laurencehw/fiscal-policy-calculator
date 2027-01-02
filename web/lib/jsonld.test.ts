import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import sitemap from "../app/sitemap";
import { manifest, presets, snapshotIndex } from "./data";
import {
  AUTHOR_NAME,
  DATA_LICENSE_URL,
  dataPageJsonLd,
  homeJsonLd,
  proposalJsonLd,
  serializeJsonLd,
} from "./jsonld";
import { homeMeta } from "./meta";
import { latestEntry } from "./research";
import { AUTHOR_URL, REPO_URL, siteUrl } from "./site";

test("homeMeta builds the home page title and description from live export data", () => {
  const count = presets().length;
  const window = manifest().budget_windows[0];
  const meta = homeMeta({ count, window });
  const expectedTitle = `Fiscal Policy Calculator: the ten-year cost of ${count} U.S. tax and spending proposals`;
  const expectedDesc = `See what ${count} U.S. tax and spending proposals add to or cut from the federal deficit over ${window}, who pays, and how each estimate compares with published scores from CBO, JCT and Treasury.`;
  assert.deepEqual(meta.title, { absolute: expectedTitle });
  assert.equal(meta.description, expectedDesc);
  assert.deepEqual(meta.alternates, { canonical: "/" });
  const og = meta.openGraph as { title: string; description: string; url: string };
  assert.equal(og.title, expectedTitle);
  assert.equal(og.description, expectedDesc);
  assert.equal(og.url, "/");
  const tw = meta.twitter as { title: string; description: string };
  assert.equal(tw.title, expectedTitle);
  assert.equal(tw.description, expectedDesc);
});

test("homeJsonLd emits WebSite and Person in one graph, without SearchAction", () => {
  const site = siteUrl();
  const ld = homeJsonLd({ site, count: presets().length, window: manifest().budget_windows[0] });
  const serialized = serializeJsonLd(ld);
  const parsed = JSON.parse(serialized) as { "@context": string; "@graph": Record<string, unknown>[] };
  assert.equal(parsed["@context"], "https://schema.org");
  assert.equal(parsed["@graph"].length, 2);

  const webSite = parsed["@graph"].find((node) => node["@type"] === "WebSite");
  assert.ok(webSite);
  assert.equal(webSite.name, "Fiscal Policy Calculator");
  assert.equal(webSite.url, `${site}/`);
  assert.equal("potentialAction" in webSite, false, "SearchAction stays out while /explore has no ?q= on main");

  const person = parsed["@graph"].find((node) => node["@type"] === "Person");
  assert.ok(person);
  assert.equal(person.name, AUTHOR_NAME);
  assert.equal(person.url, AUTHOR_URL);
  assert.deepEqual(person.sameAs, [REPO_URL]);
});

test("proposalJsonLd emits a free Dataset with export date, creator, license and JSON download", () => {
  const site = siteUrl();
  const dateModified = manifest().scores_date;
  const ld = proposalJsonLd({
    site,
    id: "tips-deduction-permanent",
    name: "Keep No Tax on Tips After 2028",
    description: "Adds $42.2B to the deficit over FY2026-2035.",
    dateModified,
  });
  const parsed = JSON.parse(serializeJsonLd(ld)) as Record<string, unknown>;
  assert.equal(parsed["@type"], "Dataset");
  assert.equal(parsed.name, "Keep No Tax on Tips After 2028");
  assert.equal(parsed.dateModified, dateModified);
  assert.equal(parsed.license, DATA_LICENSE_URL);
  assert.equal(parsed.isAccessibleForFree, true);
  assert.deepEqual(parsed.creator, {
    "@type": "Person",
    name: AUTHOR_NAME,
    url: AUTHOR_URL,
    sameAs: [REPO_URL],
  });
  const dist = parsed.distribution as Record<string, unknown>[];
  assert.equal(dist[0].contentUrl, `${site}/api/v1/presets/tips-deduction-permanent`);
});

test("dataPageJsonLd emits a Dataset pointing to the frozen snapshots and JSON API", () => {
  const site = siteUrl();
  const latest = latestEntry(snapshotIndex());
  const ld = dataPageJsonLd({
    site,
    dateModified: manifest().scores_date,
    latestSnapshotId: latest?.id ?? null,
  });
  const parsed = JSON.parse(serializeJsonLd(ld)) as Record<string, unknown>;
  assert.equal(parsed["@type"], "Dataset");
  assert.equal(parsed.url, `${site}/data`);
  assert.equal(parsed.license, DATA_LICENSE_URL);
  assert.equal(parsed.isAccessibleForFree, true);
  const dist = parsed.distribution as { contentUrl: string }[];
  const urls = dist.map((item) => item.contentUrl);
  assert.ok(urls.includes(`${site}/api/v1`));
  assert.ok(urls.includes(`${site}/api/v1/presets`));
  assert.ok(urls.includes(`${site}/api/v1/snapshots`));
  if (latest) assert.ok(urls.includes(`${site}/api/v1/snapshots/${latest.id}`));
});

test("serializeJsonLd escapes closing script tags safely", () => {
  const raw = serializeJsonLd({ text: "</script><script>alert(1)</script>" });
  assert.ok(!raw.includes("</script>"));
  assert.deepEqual(JSON.parse(raw), { text: "</script><script>alert(1)</script>" });
});

test("sitemap sets lastModified from manifest.scores_date on every entry", () => {
  const expected = manifest().scores_date;
  assert.ok(expected, "manifest should have scores_date");
  const entries = sitemap();
  assert.ok(entries.length > presets().length);
  for (const entry of entries) {
    assert.equal(entry.lastModified, expected, entry.url);
  }
});

test("home, proposal and data pages each render one JsonLd component", () => {
  for (const rel of ["../app/page.tsx", "../app/home/[vs]/page.tsx", "../app/explore/[id]/page.tsx", "../app/data/page.tsx"]) {
    const source = fs.readFileSync(fileURLToPath(new URL(rel, import.meta.url)), "utf8");
    const matches = source.match(/<JsonLd\b/g) ?? [];
    assert.equal(matches.length, 1, rel);
  }
});
