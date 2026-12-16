import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { FOOTER_LINKS, groupOf, NAV_GROUPS, NAV_ITEMS } from "./nav";

test("five nav groups, every section has a page and blurb, no duplicates, and footer links exist outside the header", () => {
  assert.deepEqual(
    NAV_GROUPS.map((group) => ({
      name: group.name,
      href: group.href,
      items: group.items.map((item) => item.href),
    })),
    [
      { name: "Explore", href: undefined, items: ["/explore", "/budget"] },
      { name: "Tools", href: undefined, items: ["/build", "/compare", "/tailor", "/ask"] },
      { name: "Models", href: undefined, items: ["/social-security", "/states", "/generations", "/tracker"] },
      { name: "Classroom", href: "/classroom", items: ["/classroom"] },
      { name: "Audit & Data", href: undefined, items: ["/methods", "/parameters", "/glossary", "/audit", "/estimates", "/data", "/changes", "/about"] },
    ],
  );

  for (const item of NAV_ITEMS) {
    const page = new URL(`../app${item.href}/page.tsx`, import.meta.url);
    assert.ok(fs.existsSync(page), `${item.href} has no page`);
    assert.ok(item.blurb.trim().length > 0, `${item.href} has no blurb`);
  }
  const navHrefs = new Set(NAV_ITEMS.map((item) => item.href));
  assert.equal(navHrefs.size, NAV_ITEMS.length);

  assert.deepEqual(
    FOOTER_LINKS.map((link) => link.href),
    ["/for/journalists", "/contact", "/privacy"],
  );
  for (const link of FOOTER_LINKS) {
    const page = new URL(`../app${link.href}/page.tsx`, import.meta.url);
    assert.ok(fs.existsSync(page), `${link.href} has no page`);
    assert.ok(!navHrefs.has(link.href), `${link.href} should not appear in NAV_ITEMS`);
  }
});

test("groupOf matches exact routes and child routes to their nav group", () => {
  assert.equal(groupOf("/explore/top-rate-39-6")?.name, "Explore");
  assert.equal(groupOf("/budget")?.name, "Explore");
  assert.equal(groupOf("/classroom/anything")?.name, "Classroom");
  assert.equal(groupOf("/audit")?.name, "Audit & Data");
  assert.equal(groupOf("/glossary")?.name, "Audit & Data");
  assert.equal(groupOf("/estimates")?.name, "Audit & Data");
  assert.equal(groupOf("/"), null);
  assert.equal(groupOf("/contact"), null);
  assert.equal(groupOf("/for/journalists"), null);
  assert.equal(groupOf("/explore-other"), null);
});

test("every nav page is a page the sitemap lists", () => {
  const sitemap = fs.readFileSync(new URL("../app/sitemap.ts", import.meta.url), "utf8");
  assert.match(sitemap, /NAV_ITEMS/);
  assert.doesNotMatch(sitemap, /["']\/changes["']/);
  assert.doesNotMatch(sitemap, /["']\/data["']/);
  assert.match(sitemap, /["']\/for\/journalists["']/);
  assert.match(sitemap, /["']\/contact["']/);
  assert.match(sitemap, /["']\/privacy["']/);
  for (const item of NAV_ITEMS) {
    const page = new URL(`../app${item.href}/page.tsx`, import.meta.url);
    assert.ok(fs.existsSync(page), `${item.href} would be missing from the sitemap`);
  }
});

test("no nav page repeats its literal eyebrow at the start of its literal h1", () => {
  let checked = 0;
  for (const item of NAV_ITEMS) {
    const source = fs.readFileSync(new URL(`../app${item.href}/page.tsx`, import.meta.url), "utf8");
    const eyebrowMatch = source.match(/<span className="eyebrow">([^<{]+)<\/span>/);
    const titleMatch = source.match(/<h1>([^<{]+)<\/h1>/);
    if (!eyebrowMatch || !titleMatch) continue;
    checked += 1;
    const eyebrow = eyebrowMatch[1].replace(/&amp;/g, "&").trim().toLowerCase();
    const title = titleMatch[1].replace(/&amp;/g, "&").trim().toLowerCase();
    assert.ok(!title.startsWith(eyebrow), `${item.href}: h1 "${titleMatch[1]}" starts with eyebrow "${eyebrowMatch[1]}"`);
  }
  assert.ok(checked >= 10, `expected to check at least 10 pages, checked ${checked}`);
});

test("the blurbs carry no dollar figures, which would go stale between exports", () => {
  for (const item of NAV_ITEMS) assert.doesNotMatch(item.blurb, /\$[0-9]|\b\d{2,}\s+proposals/, item.href);
});
