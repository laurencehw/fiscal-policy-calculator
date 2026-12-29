// Renders each page of the built site at a desktop and a phone width and fails
// on what a reader would see as broken: a page that does not load, a missing
// title, a page wider than the screen, or a script error. Screenshots are
// written to the output directory so CI can upload them for a look.
//
//   node scripts/layout-check.mjs [baseUrl] [outDir] [only]
//
// `only` is a regular expression over "route @ screen", to run again just the views that failed.
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const BASE = (process.argv[2] ?? "http://localhost:3000").replace(/\/$/, "");
const OUT = process.argv[3] ?? "layout-shots";
const ONLY = new RegExp(process.argv[4] ?? "");

// Oldest snapshot in site_data/snapshots containing corporate-28pct (hard-coded).
const FROZEN_PRESET_ROUTE = "/explore/corporate-28pct?v=2026-11-05-3fe9d5533318";

export const PAGES = [
  "/",
  "/?vs=aca-ptc-repeal",
  "/explore",
  "/explore?show=reduces&sort=size",
  "/budget",
  "/budget?preset=corporate-28pct",
  "/explore/tcja-full-extension",
  "/explore/corporate-28pct",
  FROZEN_PRESET_ROUTE,
  "/explore/corporate-15pct",
  "/explore/keep-your-pay-act",
  "/explore/salt-cap-repeal/worked",
  "/compare",
  "/compare?ids=corporate-28pct,corporate-15pct",
  "/compare?ids=top-rate-39-6,top-rate-45,tariff-universal-10pct",
  "/build",
  "/build?policies=corporate-28pct,estate-repeal,salt-cap-repeal",
  "/build?values=deficit-hawk",
  "/explore/top-rate-39-6?v=2020-01-01",
  "/tailor",
  "/social-security",
  "/states",
  "/generations",
  "/tracker",
  "/ask",
  "/classroom",
  "/classroom/lab",
  "/classroom/laffer_curve",
  "/classroom/instructors",
  "/classroom/lab?v=2026-11-05-3fe9d5533318",
  "/methods",
  "/parameters",
  "/glossary",
  "/estimates",
  "/audit",
  "/about",
  "/for/journalists",
  "/contact",
  "/privacy",
  "/changes",
  "/data",
];

const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "phone", width: 390, height: 844 },
];

// Pages with columns set in pixels, or with drawings that change with the screen, at two widths in between.
// Explore's list was wider than a laptop window for a day while both widths above were clean.
const COLUMN_PAGES = ["/explore", "/build", "/audit", "/compare?ids=corporate-28pct,corporate-15pct", "/budget"];
const BETWEEN = [
  { name: "laptop", width: 1100, height: 800 },
  { name: "tablet", width: 768, height: 1024 },
];

// The scoring engine is a separate service. Without it, client calls to /api/*
// fail; that is the engine's health, which public-app-health.yml watches.
const ENGINE_PATH = /\/api\//;

// Where the first page of a run has its header, for each screen. Every other page has it in the same place.
const frames = new Map();

// What the Tab key does on a page with every fold open. A box that slides sideways has to be one of its stops, with a
// name, or the figures at its far side are out of reach. And no stop, on the way down or back up, may sit behind a
// part that stays on the screen: on a phone's width, 51 of Build's once sat behind the panel at the bottom.
async function checkKeyboard(page) {
  await page.waitForTimeout(200);
  return page.evaluate(() => {
    const found = [];
    for (const box of document.querySelectorAll("main :is(.tablewrap, .tablescroll, pre)")) {
      if (box.scrollWidth <= box.clientWidth + 1 || getComputedStyle(box).overflowX === "visible") continue;
      if (box.tabIndex === 0 && box.getAttribute("role") && box.getAttribute("aria-label")) continue;
      found.push(`the Tab key does not reach a box that slides: "${box.textContent.trim().slice(0, 40)}"`);
    }

    const stops = [...document.querySelectorAll("main :is(a[href], button, input, select, textarea, summary, [tabindex='0'])")].filter(
      (el) => !el.disabled && el.checkVisibility(),
    );
    // The first line of a link that wraps. A tick box can be drawn by its label, so its own box is a pixel wide.
    const boxOf = (el) => {
      const own = el.getClientRects()[0];
      return own?.width > 2 && own.height > 2 ? own : (el.closest("label") ?? el).getBoundingClientRect();
    };
    const nameOf = (el) =>
      (el.getAttribute("aria-label") || el.textContent || el.closest("label")?.textContent || el.tagName).trim().slice(0, 40);
    const behind = (el) => {
      const box = boxOf(el);
      const [left, right] = [Math.max(box.left, 0), Math.min(box.right, window.innerWidth)];
      const [top, bottom] = [Math.max(box.top, 0), Math.min(box.bottom, window.innerHeight)];
      if (left >= right || top >= bottom) return true;
      return [0.1, 0.5, 0.9].every((down) => {
        const at = document.elementFromPoint((left + right) / 2, top + (bottom - top) * down);
        return !at || !(el.contains(at) || at.contains(el) || el.closest("label")?.contains(at));
      });
    };
    for (const way of ["down", "up"]) {
      const list = way === "down" ? stops : [...stops].reverse();
      document.activeElement?.blur();
      window.scrollTo(0, way === "down" ? 0 : document.documentElement.scrollHeight);
      const hidden = list.filter((el) => {
        el.focus();
        return document.activeElement === el && behind(el);
      });
      if (hidden.length) found.push(`on the way ${way}, the Tab key stops at ${hidden.length} things that cannot be seen, such as "${nameOf(hidden[0])}"`);
    }
    return found.slice(0, 6);
  });
}

async function checkPage(browser, route, viewport) {
  const page = await browser.newPage({ viewport: { width: viewport.width, height: viewport.height } });
  const errors = [];
  page.on("pageerror", (err) => errors.push(`script error: ${err.message}`));
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    const where = msg.location()?.url ?? "";
    if (ENGINE_PATH.test(where) || ENGINE_PATH.test(msg.text())) return;
    errors.push(`console error: ${msg.text()}`);
  });
  page.on("requestfailed", (req) => {
    if (ENGINE_PATH.test(req.url())) return;
    // A link prefetch to a page rendered on first request (a /compare?ids= list not built ahead)
    // is cancelled when the check closes the page. A reader never sees it.
    if (/[?&]_rsc=/.test(req.url()) && req.failure()?.errorText === "net::ERR_ABORTED") return;
    errors.push(`request failed: ${req.url()} (${req.failure()?.errorText})`);
  });

  const problems = [];
  const response = await page.goto(BASE + route, { waitUntil: "networkidle", timeout: 60_000 });
  if (!response || response.status() !== 200) problems.push(`status ${response?.status() ?? "none"}`);
  await page.waitForTimeout(500);

  const layout = await page.evaluate(() => {
    const h1 = document.querySelector("h1");
    const rect = h1?.getBoundingClientRect();
    const wide = [];
    for (const el of document.body.querySelectorAll("*")) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.right <= window.innerWidth + 1) continue;
      // Content inside a scroll container is meant to be wider than the screen.
      let scrolls = false;
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const ox = getComputedStyle(p).overflowX;
        if (ox === "auto" || ox === "scroll" || ox === "hidden" || ox === "clip") { scrolls = true; break; }
      }
      if (!scrolls) wide.push(`${el.tagName.toLowerCase()}${el.className ? "." + String(el.className).split(" ")[0] : ""}`);
    }
    return {
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      h1: h1 ? h1.textContent.trim() : null,
      h1Visible: !!rect && rect.width > 0 && rect.height > 0,
      wide: wide.slice(0, 5),
      untaggedStages: [...document.querySelectorAll(".headline .stage")].filter(
        (stage) => stage.querySelector(".v") && !stage.querySelector(".estimatetag"),
      ).length,
      publishedTags: [...document.querySelectorAll('.estimatetag[data-kind="published"]')].map((el) => ({
        producer: el.getAttribute("data-producer") || "",
        text: el.textContent || "",
      })),
    };
  });
  if (viewport.name === "phone") {
    // Every primary control is a 44px target on a phone (WCAG 2.5.5); text links in sentences are exempt.
    const small = await page.evaluate(() =>
      [...document.querySelectorAll('main button, main select, main input[type="search"], main input[type="text"], main input[type="number"], main summary, main .actions a')]
        .filter((el) => {
          const box = el.getBoundingClientRect();
          return box.width > 0 && box.height > 0 && box.height < 43.5 && !el.classList.contains("skip");
        })
        .map((el) => `${el.tagName.toLowerCase()} "${(el.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 30)}"`),
    );
    if (small.length) problems.push(`controls under 44px on a phone: ${small.slice(0, 4).join(", ")}`);
    // The brand, the sections and the menu button take two lines, not a quarter of the screen.
    const header = await page.evaluate(() => document.querySelector("nav.site")?.getBoundingClientRect().bottom ?? 0);
    if (header > 120) problems.push(`the page header is ${Math.round(header)}px tall on a phone`);
  }
  // A line that opens something shows a triangle. Styling the line as a flex row once took them all away on phones.
  // Help worded as a question ("Why the gap?") is underlined instead.
  const unmarked = await page.evaluate(() =>
    [...document.querySelectorAll("main details:not(.whytip, .missnote) > summary")]
      .filter((el) => el.getBoundingClientRect().height > 0 && getComputedStyle(el, "::before").content === "none")
      .map((el) => (el.textContent || "").trim().slice(0, 30)),
  );
  if (unmarked.length) problems.push(`nothing shows that these open: ${unmarked.slice(0, 4).join(", ")}`);
  // A chart drawn by a library must not be a keyboard stop of its own: its wrapper carries the label.
  const chartStops = await page.evaluate(() => document.querySelectorAll('main .plot svg[tabindex="0"]').length);
  if (chartStops) problems.push(`${chartStops} charts are keyboard stops with nothing to say`);
  // A drawing shrinks with its place, and its words with it. On a tablet, Budget's were 7 pixels tall.
  const tiny = await page.evaluate(() => {
    const found = new Map();
    for (const text of document.querySelectorAll("main svg text")) {
      if (text.getBoundingClientRect().width === 0) continue;
      const matrix = text.getScreenCTM();
      const size = parseFloat(getComputedStyle(text).fontSize) * Math.hypot(matrix.a, matrix.b);
      if (size < 11) found.set((text.textContent || "").trim().slice(0, 24), size.toFixed(1));
    }
    return [...found].slice(0, 3).map(([words, size]) => `"${words}" at ${size}px`);
  });
  if (tiny.length) problems.push(`words in a chart too small to read: ${tiny.join(", ")}`);
  // A drawing cuts off what stands outside it. Budget's debt chart lost the years under a proposal drawn on it.
  const cut = await page.evaluate(() => {
    const found = new Set();
    for (const svg of document.querySelectorAll("main svg")) {
      if (getComputedStyle(svg).overflow === "visible") continue;
      const edge = svg.getBoundingClientRect();
      for (const text of svg.querySelectorAll("text")) {
        const words = (text.textContent || "").trim();
        const box = text.getBoundingClientRect();
        if (!words || box.width === 0) continue;
        const inside =
          box.left >= edge.left - 0.5 && box.right <= edge.right + 0.5 && box.top >= edge.top - 1 && box.bottom <= edge.bottom + 1;
        if (!inside) found.add(`"${words.slice(0, 24)}"`);
      }
    }
    return [...found].slice(0, 3);
  });
  if (cut.length) problems.push(`a chart's edge cuts off ${cut.join(", ")}`);
  if (route.startsWith("/budget")) {
    // Each part is drawn twice, for a wide and for a narrow screen, and one of the two always shows.
    const undrawn = await page.evaluate(() =>
      ["sankey", "debt", "holders", "over-time"].filter(
        (id) => ![...document.querySelectorAll(`#${id} svg`)].some((svg) => svg.getBoundingClientRect().width > 200),
      ),
    );
    if (undrawn.length) problems.push(`Budget shows no drawing under: ${undrawn.join(", ")}`);
  }
  if (route === "/explore") {
    const headings = await page.evaluate(() => document.querySelectorAll(".explorelist .exploresection h2").length);
    if (headings === 0) problems.push("Explore's category rows are not headings");
    // Ticking a row far down the list shows the link to Compare on the same screen.
    const box = page.locator(".comparebox input").nth(20);
    await box.check();
    const linked = await page.evaluate(() => {
      const link = document.querySelector(".comparepick a")?.getBoundingClientRect();
      return !!link && link.top >= 0 && link.bottom <= window.innerHeight;
    });
    if (!linked) problems.push("ticking a proposal does not show the link to Compare on the same screen");
    // "Clear" goes away with the ticks. The keyboard's place stays at the list instead of the top of the page.
    await page.locator(".comparepick button").press("Enter");
    if (await page.evaluate(() => document.activeElement === document.body)) problems.push('"Clear" drops the keyboard\'s place');
    await page.evaluate(() => window.scrollTo(0, 0));
    // A name, its law-status chip and its current-law line stay inside the name cell,
    // never drawn over the figure columns (the phone bug of 19 Nov 2026).
    const spill = await page.evaluate(() =>
      [...document.querySelectorAll(".explorelist .rowname")].flatMap((cell) => {
        const edge = cell.getBoundingClientRect().right + 1;
        return [...cell.querySelectorAll("a, .lawchip, .currentlaw")]
          .filter((el) => el.getBoundingClientRect().right > edge)
          .map((el) => (cell.querySelector("a")?.textContent ?? "").trim().slice(0, 30));
      }),
    );
    if (spill.length) problems.push(`Explore rows run into the figure columns: ${[...new Set(spill)].slice(0, 4).join(", ")}`);
  }
  if (layout.untaggedStages) problems.push(`${layout.untaggedStages} headline figures have no estimate tag`);
  if (route === "/explore/corporate-28pct") {
    const named = layout.publishedTags.filter((tag) => tag.producer.includes("Tax Foundation"));
    if (named.length === 0) problems.push("published tag does not name Tax Foundation");
    if (named.some((tag) => /\bCBO\b/.test(tag.text))) problems.push("published tag names CBO");
  }
  if (route.startsWith("/compare?ids=")) {
    const cards = await page.evaluate(() =>
      [...document.querySelectorAll(".comparecard")].map((el) => Math.round(el.getBoundingClientRect().left)),
    );
    const expected = route.split("=")[1].split(",").length;
    if (cards.length !== expected) problems.push(`${cards.length} compare cards for ${expected} ids`);
    const columns = new Set(cards).size;
    if (viewport.name === "phone" && columns !== 1) problems.push("compare multiples do not stack on a phone");
    if (viewport.name === "desktop" && columns !== cards.length) problems.push("compare multiples are not side by side");
    const diff = await page.evaluate(() => document.querySelector("#difference")?.textContent ?? "");
    if (!diff) problems.push("compare page has no difference line or reason");
    // Two comparisons open in two tabs can be told apart.
    const tab = await page.title();
    if (tab.split(";").length !== expected) problems.push(`the page's title does not name its proposals: "${tab}"`);
  }
  if (viewport.name === "desktop" && (route === "/" || route.startsWith("/?"))) {
    const fold = await page.evaluate(() => {
      const seen = (sel) => {
        const box = document.querySelector(sel)?.getBoundingClientRect();
        return !!box && box.top >= 0 && box.top < window.innerHeight;
      };
      return { chart: seen(".comparecard .smallmultiple"), figure: seen(".comparecard .v") };
    });
    if (!fold.chart) problems.push("home: no chart above the fold");
    if (!fold.figure) problems.push("home: no scored figure above the fold");
  }
  // Two bars are compared by eye, so in a list every track is as long as the next one.
  const tracks = await page.evaluate(() => {
    const widths = [...document.querySelectorAll("main .bartrack")].map((el) => el.getBoundingClientRect().width).filter((width) => width > 0);
    return widths.length ? Math.max(...widths) - Math.min(...widths) : 0;
  });
  if (tracks > 1) problems.push(`the bars in the list don't share a scale (their tracks differ by ${Math.round(tracks)}px)`);
  if (route === "/build") {
    // The list, and the box that searches it, start on the first screen.
    const first = await page.evaluate(() => {
      const bottom = Math.min(window.innerHeight, document.querySelector(".builder .summary")?.getBoundingClientRect().top || Infinity);
      const inside = (edge) => (el) => el.getBoundingClientRect().bottom <= edge;
      return {
        search: [...document.querySelectorAll('.exploretools input[type="search"]')].some(inside(bottom)),
        policies: [...document.querySelectorAll(".buildrow")].filter(inside(window.innerHeight)).length,
      };
    });
    if ((viewport.name === "phone" && !first.search) || (viewport.name === "desktop" && first.policies < 3)) {
      problems.push(`Build's list starts too low (${first.policies} policies on the first screen)`);
    }
    // A search keeps what is ticked, it still looks among the archived policies, which are folded, and a policy
    // can be taken out from the panel.
    const search = page.locator('.exploretools input[type="search"]');
    const takeOut = page.locator(".summarylist .takeout").first();
    if (await search.isVisible()) {
      const policies = page.locator(".buildrow");
      const all = await policies.count();
      await search.fill("corporate 28%");
      await policies.locator("input").first().check();
      const found = await policies.count();
      await search.fill("pillar two");
      const archived = await policies.count();
      await search.fill("");
      const ticked = await page.locator(".buildrow input:checked").count();
      if (found < 1 || found >= all || archived !== 1 || ticked !== 1 || (await policies.count()) !== all) {
        problems.push(`Build's search: ${found} of ${all} policies found, ${archived} archived, ${ticked} ticked after it is cleared`);
      }
      const sheet = page.locator(".sheettoggle");
      if (await sheet.isVisible()) await sheet.click();
      if (await takeOut.isVisible()) await takeOut.click();
      if (await page.locator(".buildrow input:checked").count()) problems.push("Build's panel does not take a policy out");
    } else {
      problems.push("Build's list has no search box");
    }
    await page.evaluate(() => window.scrollTo(0, 0));
  }
  if (route.startsWith("/build?")) {
    // The total is on the first screen, whatever stands above the list.
    const opened = await page.evaluate(() => {
      const box = document.querySelector(".summarytotal .big")?.getBoundingClientRect();
      return !!box && box.top >= 0 && box.bottom <= window.innerHeight;
    });
    if (!opened) problems.push("package total is not on the first screen");
    const summary = await page.evaluate(() => {
      const block = document.querySelector(".summarytotal");
      // A package whose two totals point opposite ways opens with a warning in the same style,
      // so read every note in the block and not only the first.
      const notes = [...(block?.querySelectorAll(".exclusion") ?? [])].map((note) => note.textContent ?? "");
      return {
        together: !!block?.querySelector(".big") && notes.length > 0,
        exclusion: notes.join(" "),
      };
    });
    if (!summary.together) problems.push("the exclusion sentence is not in the same block as the package total");
    // Bet 4: the sentence depends on the selection, but a package of two or more always gets one.
    if (!/not modell?ed|overlap|by construction|joint model/.test(summary.exclusion)) problems.push("exclusion sentence missing");
    // Scrolled halfway down the list, the total and the gap must still be on screen.
    const inView = await page.evaluate(async () => {
      window.scrollTo(0, document.documentElement.scrollHeight / 2);
      await new Promise((r) => setTimeout(r, 150));
      const box = document.querySelector(".summarytotal .big")?.getBoundingClientRect();
      return !!box && box.top >= 0 && box.bottom <= window.innerHeight;
    });
    if (!inView) problems.push("package total scrolls out of view");
    // On a phone the panel is a sheet over the list. Closed, it leaves the reader most of the screen to pick from.
    if (viewport.name === "phone") {
      const share = await page.evaluate(() => {
        const box = document.querySelector(".builder .summary")?.getBoundingClientRect();
        return box ? box.height / window.innerHeight : 1;
      });
      if (share > 0.4) problems.push(`Build's closed summary covers ${Math.round(share * 100)}% of a phone screen`);
    }
    const exports = await page.evaluate(() => ({
      buttons: [...document.querySelectorAll(".packageexports button")].map((b) => b.textContent ?? ""),
      cite: document.querySelector(".packageexports .citetext")?.textContent ?? "",
    }));
    for (const label of ["Download CSV", "Download PNG", "Copy link"]) {
      if (!exports.buttons.includes(label)) problems.push(`Build exports have no ${label}`);
    }
    // Review task 02: the citation names the selected basis and carries the figure the page leads with.
    if (!/calculator total|sum of published list prices|sum of mixed reference prices/i.test(exports.cite)) {
      problems.push("Build citation does not name the selected total");
    }
    const lead = await page.evaluate(() => document.querySelector(".summarytotal .big")?.textContent?.trim() ?? "");
    if (lead && !exports.cite.includes(lead.replace(/\s+/g, ""))) problems.push(`Build citation does not carry the total shown (${lead})`);
    await page.evaluate(() => window.scrollTo(0, 0));
  }
  if (route === "/compare") {
    // With nothing chosen, the page used to be a search box and a sentence.
    const sets = await page.evaluate(() => {
      const links = [...document.querySelectorAll('main a[href^="/compare?ids="]')];
      return links.filter((link) => link.getBoundingClientRect().bottom <= window.innerHeight).length;
    });
    if (sets < 3) problems.push(`an empty page offers ${sets} sets of proposals on the first screen`);
  }
  if (route === "/classroom/laffer_curve") {
    // Its questions have paragraphs and formulas, which used to be one block with bare line breaks.
    const runs = await page.evaluate(
      () => [...document.querySelectorAll("main .prompt")].filter((prompt) => prompt.children.length < 2).length,
    );
    if (runs) problems.push(`${runs} questions print as one block of text`);
  }
  if (route === "/ask") {
    // The box is what a reader comes for. The examples used to fill the screen above it.
    const box = await page.evaluate(() => document.querySelector("main textarea")?.getBoundingClientRect().bottom ?? Infinity);
    if (box > viewport.height) problems.push("the question box is below the first screen");
    // Enter pressed twice still asks. The second press used to land on Stop and lose the question. No answer comes here.
    await page.route("**/api/ask", () => {});
    await page.locator("main textarea").fill("What is the deficit this year?");
    const ask = page.locator('.askform button[type="submit"]');
    await ask.press("Enter");
    await page.waitForTimeout(150);
    await page.keyboard.press("Enter");
    await page.waitForTimeout(150);
    if ((await page.locator(".conversation .asked").count()) !== 1) problems.push("a second press of Enter stops the question");
    // Stopped before it is answered, the question goes back into its box.
    await page.getByRole("button", { name: "Stop" }).click({ timeout: 2000 }).catch(() => problems.push("a question cannot be stopped"));
    if (!(await page.locator("main textarea").inputValue())) problems.push("a stopped question is lost");
    await page.evaluate(() => window.scrollTo(0, 0));
  }
  if (route === "/social-security") {
    // A tick shows what it did: the figures are on the same screen as the option, on a phone too.
    const figure = () =>
      page.evaluate(() => {
        const value = document.querySelector(".cycle.four .v");
        const box = value?.getBoundingClientRect();
        return { text: value?.textContent, seen: !!box && box.top >= 0 && box.bottom <= window.innerHeight };
      });
    const before = await figure();
    await page.locator('.ssmenu input[type="radio"]').nth(1).click();
    await page.waitForTimeout(150);
    const after = await figure();
    if (after.text === before.text) problems.push("ticking an option changes no figure");
    if (!after.seen) problems.push("ticking an option changes a figure that is not on the screen");
    await page.evaluate(() => window.scrollTo(0, 0));
  }
  if (route.includes("?v=2020-01-01")) {
    const notice = await page.evaluate(() => document.querySelector(".stalelink")?.textContent ?? "");
    if (!/recomputed/.test(notice)) problems.push("an old link does not say the figures were recomputed");
  }
  // Frozen replay pages render plain cite links in #cite rather than the interactive CiteBlock (.cite .citetext).
  if ((route.startsWith("/explore/") && route !== FROZEN_PRESET_ROUTE) || route.startsWith("/compare?ids=")) {
    const cite = await page.evaluate(() => document.querySelector(".cite .citetext, .worked .quotetext")?.textContent ?? "");
    if (!/v=\d{4}-\d{2}-\d{2}/.test(cite)) problems.push("citation has no v= link");
  }
  if (viewport.name === "desktop" && route.startsWith("/explore/")) {
    const above = await page.evaluate(() => {
      const figure = document.querySelector(".headline .v");
      if (!figure) return false;
      const box = figure.getBoundingClientRect();
      return box.top < window.innerHeight && box.bottom > 0;
    });
    if (!above) problems.push("headline figure is below the fold");
  }
  if (route === "/explore/corporate-28pct" && viewport.name === "desktop") {
    // What a reader can do with the figure is on the first screen of a computer.
    const buttons = await page.evaluate(() => document.querySelector("nav.actions")?.getBoundingClientRect().bottom ?? Infinity);
    if (buttons > viewport.height) problems.push("the buttons under the figure are below the fold");
  }
  // The wordmark, the menu and the title have one place on every page. They used to move from page to page.
  const frame = await page.evaluate(() => {
    const nav = document.querySelector("nav.site")?.getBoundingClientRect();
    const title = document.querySelector("main h1")?.getBoundingClientRect();
    return nav && title ? { top: nav.top, left: nav.left, right: nav.right, title: title.left } : null;
  });
  if (!frame) problems.push("no page header");
  else {
    if (!frames.has(viewport.name)) frames.set(viewport.name, { route, frame });
    const first = frames.get(viewport.name);
    const moved = Object.keys(frame).filter((edge) => Math.abs(frame[edge] - first.frame[edge]) > 1);
    if (moved.length) problems.push(`the header or the title is not where ${first.route} has it (${moved.join(", ")})`);
  }
  // A link to a part of the page needs that part.
  const dead = await page.evaluate(() =>
    [...document.querySelectorAll('main a[href^="#"]')]
      .map((link) => link.getAttribute("href"))
      .filter((href) => href.length > 1 && !document.getElementById(decodeURIComponent(href.slice(1)))),
  );
  if (dead.length) problems.push(`links to a part of the page that is not there: ${[...new Set(dead)].slice(0, 4).join(", ")}`);
  // A long page's links to its sections stay in view: as a row, which the heading a link leads to stops under, or on
  // a wide screen as a list beside the text. The section being read is marked, and a link opens a part that is folded.
  if (await page.locator(".sectionnav").count()) {
    const lost = await page.evaluate(async () => {
      const row = document.querySelector(".sectionnav");
      const links = [...row.querySelectorAll("a")].filter((a) => a.getBoundingClientRect().height > 0);
      const inner = links.filter((a) => a.classList.contains("sub"));
      const found = [];
      for (const link of [links[1], inner[inner.length >> 1]].filter(Boolean)) {
        link.click();
        await new Promise((r) => setTimeout(r, 300));
        const name = `"${link.textContent}"`;
        const target = document.getElementById(link.hash.slice(1));
        const heading = (target?.querySelector("h2, h3") ?? target)?.getBoundingClientRect();
        const nav = row.getBoundingClientRect();
        const top = heading && nav.left >= heading.right ? 0 : nav.bottom;
        if (!heading || nav.top < 0 || heading.top < top || heading.top > top + 120) found.push(`${name} does not land with its heading in view under the links`);
        if (target?.tagName === "DETAILS" && !target.open) found.push(`${name} does not open its part`);
        if (link.getAttribute("aria-current") !== "location") found.push(`${name} is being read and not marked`);
      }
      history.replaceState(null, "", location.pathname + location.search);
      window.scrollTo(0, 0);
      return found;
    });
    if (lost.length) problems.push(`section links: ${lost.join("; ")}`);
  }
  if (viewport.name === "desktop" && route === "/explore") {
    const visible = await page.evaluate(() =>
      [...document.querySelectorAll(".explorelist a")].filter((el) => {
        const box = el.getBoundingClientRect();
        return box.top < window.innerHeight && box.bottom > 80;
      }).length,
    );
    if (visible < 12) problems.push(`only ${visible} proposals visible on first load`);
  }
  const wideProse = await page.evaluate(() => {
    const nodes = [...document.querySelectorAll(".work .sentence, .work .lede, .work .note, .work header p, .work .checked p, .work .checknotes p, .whytable small")];
    const over = [];
    for (const el of nodes) {
      const probe = document.createElement("span");
      probe.style.cssText = `position:absolute;visibility:hidden;white-space:nowrap;font:${getComputedStyle(el).font}`;
      probe.textContent = "0".repeat(75);
      document.body.appendChild(probe);
      const limit = probe.getBoundingClientRect().width;
      probe.remove();
      if (el.getBoundingClientRect().width > limit + 1) over.push(el.className || el.tagName.toLowerCase());
    }
    return over.slice(0, 4);
  });
  if (wideProse.length) problems.push(`prose wider than 75 characters (${wideProse.join(", ")})`);
  if (!layout.h1 || !layout.h1Visible) problems.push("no visible page title (h1)");
  if (layout.overflow > 1) {
    problems.push(`page is ${layout.overflow}px wider than the screen (${layout.wide.join(", ") || "element not found"})`);
  }
  problems.push(...errors);

  const file = `${route === "/" ? "home" : route.slice(1).replace(/[/?=,&]/g, "-")}-${viewport.name}.png`;
  await page.screenshot({ path: path.join(OUT, file), fullPage: true });

  // Last, with every fold open. On a computer screen a table wider than its place cuts off a figure. On a narrow
  // screen it may slide, if its first column stays in view. Nothing else may run past the edge of the page. Headings
  // that stay at the top of the screen stop below the links to the page's sections, where those stay there too.
  const opened = await page.evaluate((roomy) => {
    for (const fold of document.querySelectorAll("main details")) fold.open = true;
    const found = [];
    for (const table of document.querySelectorAll("main table.sheet")) {
      const needs = Math.round(table.getBoundingClientRect().width);
      const has = Math.round(table.parentElement.getBoundingClientRect().width);
      if (needs <= has + 1) continue;
      const name = (table.caption ?? table.tHead)?.textContent.trim().slice(0, 40);
      const first = table.querySelector("tbody tr > :first-child:not([colspan])");
      if (roomy) found.push(`the table "${name}" needs ${needs}px and has ${has}`);
      else if (first && getComputedStyle(first).position !== "sticky") found.push(`the table "${name}" slides without its first column`);
    }
    const links = document.querySelector("main .sectionnav");
    const held = links && getComputedStyle(links).position === "sticky" ? links.getBoundingClientRect().height : 0;
    const behind = [...document.querySelectorAll("main table thead")].filter((head) => {
      const { position, top } = getComputedStyle(head);
      return position === "sticky" && parseFloat(top) < held - 1;
    });
    if (behind.length) found.push(`the headings of ${behind.length} tables stay behind the links to the page's sections`);
    const over = document.documentElement.scrollWidth - window.innerWidth;
    if (over > 1) found.push(`page is ${over}px wider than the screen with every fold open`);
    return found.slice(0, 4);
  }, viewport.width >= 1100);
  problems.push(...opened);
  problems.push(...(await checkKeyboard(page)));
  // A proposal's link to its row on Audit shows the row, though the list that holds it is folded away there.
  if (route === "/explore/corporate-28pct") {
    await page.locator('main a[href^="/audit#bench-"]').first().click();
    await page.waitForURL(/\/audit#bench-/);
    await page.waitForTimeout(700);
    const shown = await page.evaluate(() => {
      const box = document.getElementById(location.hash.slice(1))?.getBoundingClientRect();
      return !!box && box.height > 0 && box.top >= 0 && box.top < window.innerHeight;
    });
    if (!shown) problems.push("the link to the proposal's row on Audit does not show the row");
  }
  await page.close();
  return problems;
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch(
    process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {},
  );
  let failed = 0;
  const views = [
    ...PAGES.flatMap((route) => VIEWPORTS.map((viewport) => [route, viewport])),
    ...COLUMN_PAGES.flatMap((route) => BETWEEN.map((viewport) => [route, viewport])),
  ].filter(([route, viewport]) => ONLY.test(`${route} @ ${viewport.name}`));
  for (const [route, viewport] of views) {
    const problems = await checkPage(browser, route, viewport);
    const label = `${route} @ ${viewport.name}`;
    if (problems.length) {
      failed += 1;
      console.log(`FAIL ${label}`);
      for (const p of problems) console.log(`     ${p}`);
    } else {
      console.log(`ok   ${label}`);
    }
  }
  await browser.close();
  console.log(`\n${views.length - failed} of ${views.length} page views clean; screenshots in ${OUT}/`);
  if (failed) process.exit(1);
}

await main();
