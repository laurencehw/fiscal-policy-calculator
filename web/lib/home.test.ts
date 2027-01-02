import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  accuracySentence,
  AUDIENCE_DOORS,
  HOME_CHIP_PRESET_IDS,
  HOME_PAIR,
  homeByline,
  homeCandidateFor,
  homeCandidates,
  homeChips,
  homeKicker,
  homePair,
  figureGuideText,
  homeRowLine,
  homeSectionText,
  homeTierNote,
  homeTools,
  tierPhrase,
  trustStrip,
  WORKED_POLICY_IDS,
  workedRows,
  type HomeCandidateInput,
} from "./home";
import { formatBudgetDollars } from "./anatomy";
import { DEFAULT_PAIR } from "./compare";
import { money, presetDisplayName } from "./format";
import {
  budgetAnatomy,
  evidence,
  manifest,
  preset,
  presets,
  scorecardEntries,
  sealedBattery,
  socialSecurity,
  tierOf,
  valuesArchetypes,
} from "./data";
import { isArchived } from "./lawStatus";
import { contactText, privacyText } from "./legal";
import { longDate } from "./share";
import { AUTHOR_URL, HOME_HEADLINE, POSITIONING_ONE_SENTENCE, SITE_DESCRIPTION } from "./site";
import type { Credibility, Evidence } from "./types";

test("the homepage guide is short, names both figures, and reads its window from the export", () => {
  const text = homeSectionText();
  assert.ok(text.length <= 400, `home guide is ${text.length} characters`);
  const m = manifest();
  for (const window of m.budget_windows) assert.ok(text.includes(window), window);
  for (const vintage of m.baseline_vintages) assert.ok(text.includes(vintage), vintage);
  assert.match(text, /published score/);
  assert.match(text, /do not retune/);
  // The worked rows live on Audit, not on the home page.
  for (const row of workedRows()) assert.ok(!text.includes(row.name), row.id);
  const view = fs.readFileSync(new URL("../components/HomeView.tsx", import.meta.url), "utf8");
  assert.match(view, /\/audit#read-a-figure/);
});

test("the figure guide on Audit names both figures and reads them from the export", () => {
  const text = figureGuideText();
  assert.ok(text.length >= 500, `guide is ${text.length} characters`);
  assert.match(text, /conventional ten-year estimate/);
  // How Build totals a package is explained on Build, beside its own totals, not here.
  assert.doesNotMatch(text, /published list price/);
  const audit = fs.readFileSync(new URL("../app/audit/page.tsx", import.meta.url), "utf8");
  assert.match(audit, /id="read-a-figure"/);
  const rows = workedRows();
  assert.deepEqual(rows.map((row) => row.id), [...WORKED_POLICY_IDS]);
  for (const row of rows) {
    const entry = scorecardEntries().find((item) => item.policy_id === row.id);
    assert.ok(entry, row.id);
    assert.equal(tierOf(entry), "out_of_sample", row.id);
    assert.equal(row.tier, "out_of_sample", row.id);
    assert.equal(row.href, `/audit#bench-${row.id}`, row.id);
    const line = homeRowLine(row);
    assert.ok(text.includes(line), row.id);
    assert.ok(line.includes(money(entry.model_10yr_billions)), row.id);
    assert.ok(line.includes(money(entry.official_10yr_billions)), row.id);
    assert.match(line, /Option check/);
    assert.doesNotMatch(line, /Tuned|Fitted|Calibrated/);
  }
});

test("a fitted row is never presented without saying it is tuned and not a test", () => {
  assert.match(tierPhrase("fitted", 0.4), /Tuned to match \(not a test\)/);
  assert.doesNotMatch(tierPhrase("out_of_sample", 1.3), /Tuned|Fitted|Calibrated/i);
});

test("the three worked rows follow the rule that picks them: close, typical of its class, and the largest miss", () => {
  const ev = evidence();
  const rows = workedRows();
  assert.ok(rows[0].gapPct < 5, `close example is ${rows[0].gapPct}`);
  const mean = ev.out_of_sample_classes.ordinary_rate_change.mean_abs_error;
  const nearest = ev.out_of_sample_rows
    .filter((row) => row.class === "ordinary_rate_change")
    .sort((a, b) => Math.abs(a.error - mean) - Math.abs(b.error - mean))[0];
  assert.equal(rows[1].id, nearest.policy_id, `nearest to the ${mean}% class mean`);
  const largest = [...ev.out_of_sample_rows].sort((a, b) => b.error - a.error)[0];
  assert.equal(rows[2].id, largest.policy_id, `largest miss is ${largest.error}%`);
});

test("the homepage does not hardcode a dollar figure", () => {
  for (const file of ["home.ts", "../app/page.tsx", "../components/HomeView.tsx"]) {
    const source = fs.readFileSync(new URL(file, import.meta.url), "utf8");
    assert.doesNotMatch(source, /\$[0-9]/, file);
    assert.doesNotMatch(source, /\b2700\b/, file);
    assert.doesNotMatch(source, /\b1426\.8\b/, file);
  }
});

test("contact and privacy are real pages, with no street address", () => {
  assert.ok(contactText().length >= 500, `contact is ${contactText().length}`);
  assert.ok(privacyText().length >= 500, `privacy is ${privacyText().length}`);
  assert.match(contactText(), /laurence@lwilsesamson.com/);
  assert.match(privacyText(), /Anthropic/);
  assert.match(privacyText(), /not stored/);
  assert.match(privacyText(), /no analytics or tracking script/);
  assert.doesNotMatch(privacyText(), /Vercel Web Analytics/);
  assert.doesNotMatch(`${contactText()} ${privacyText()}`, /streetAddress|PostalAddress|\d{5}(?:-\d{4})?/);
});

test("Explore labels a figure published only when the export says it is", () => {
  const unpublished = presets()
    .filter((row) => row.cbo_score !== null && !row.cbo_published)
    .map((row) => row.id)
    .sort();
  assert.deepEqual(unpublished, [
    "aca-ptc-repeal",
    "charitable-deduction-cap",
    "drug-negotiation-expand",
    "drug-reference-pricing",
    "pillar-two-adoption",
  ]);
  const source = fs.readFileSync(new URL("../app/explore/page.tsx", import.meta.url), "utf8");
  assert.match(source, /cbo_published/);
});

test("every home candidate has its own published score that no constant is fitted to", () => {
  const candidates = homeCandidates();
  assert.ok(candidates.length >= 10, `expected at least 10 candidates, got ${candidates.length}`);
  const byId = new Map(presets().map((row) => [row.id, row]));
  for (const c of candidates) {
    const info = byId.get(c.id);
    assert.ok(info, c.id);
    assert.equal(isArchived(info.status), false, c.id);
    assert.equal(info.cbo_published, true, c.id);
    assert.notEqual(info.cbo_score, null, c.id);
    const cred = preset(c.id)!.conventional.credibility!;
    assert.notEqual(cred.own_row_tier, "fitted", c.id);
    assert.ok(cred.own_row_tier === "out_of_sample" || cred.own_row_tier === "reconstruction", c.id);
    assert.equal(c.tier, cred.own_row_tier, c.id);
  }
  const ids = candidates.map((c) => c.id);
  assert.deepEqual(homePair(undefined), [...HOME_PAIR]);
  for (const id of homePair(undefined)) assert.ok(ids.includes(id), id);
  // Unknown, unpublished, calibrated and archived ids all fall back to HOME_PAIR; a live candidate is taken.
  assert.deepEqual(homePair("nope"), [...HOME_PAIR]);
  assert.deepEqual(homePair("medicare-surcharge-2pp"), [...HOME_PAIR]);
  assert.deepEqual(homePair("niit-expand"), [...HOME_PAIR]);
  assert.deepEqual(homePair("ss-cap-90pct"), [HOME_PAIR[0], "ss-cap-90pct"]);
  assert.deepEqual(homePair("tcja-rates-only"), [...HOME_PAIR]);
  assert.deepEqual(homePair("aca-ptc-repeal"), [...HOME_PAIR]);
  assert.deepEqual(homePair("salt-cap-repeal"), [HOME_PAIR[0], "salt-cap-repeal"]);
});

test("HOME_PAIR follows the rule: one adds and one reduces, both live candidates, neither best nor worst match", () => {
  const candidates = homeCandidates();
  const byId = new Map(presets().map((row) => [row.id, row]));
  const candidateIds = new Set(candidates.map((c) => c.id));
  const gaps = candidates
    .map((c) => preset(c.id)?.conventional.credibility?.own_row_abs_pct_error)
    .filter((g): g is number => typeof g === "number" && Number.isFinite(g));
  const minGap = Math.min(...gaps);
  const maxGap = Math.max(...gaps);

  const [firstId, secondId] = HOME_PAIR;
  const impacts: number[] = [];
  for (const id of [firstId, secondId]) {
    const info = byId.get(id);
    assert.ok(info, id);
    assert.equal(isArchived(info.status), false, id);
    assert.ok(candidateIds.has(id), `${id} must be a home candidate`);
    const scored = preset(id)!.conventional;
    impacts.push(scored.ten_year_deficit_impact);
    const gap = scored.credibility?.own_row_abs_pct_error;
    assert.equal(typeof gap, "number", id);
    assert.ok(gap! > minGap && gap! < maxGap, `${id} gap ${gap} must sit strictly between ${minGap} and ${maxGap}`);
  }
  assert.ok(impacts.some((v) => v > 0), "HOME_PAIR must include a proposal that adds to the deficit");
  assert.ok(impacts.some((v) => v < 0), "HOME_PAIR must include a proposal that reduces the deficit");
});

test("every home topic chip points to an existing non-archived preset or live tool page", () => {
  const byId = new Map(presets().map((row) => [row.id, row]));
  const chips = homeChips();
  const presetChips = chips.filter((chip) => chip.kind === "preset");
  assert.deepEqual(
    presetChips.map((chip) => chip.id),
    [...HOME_CHIP_PRESET_IDS],
  );
  for (const chip of presetChips) {
    const info = byId.get(chip.id);
    assert.ok(info, chip.id);
    assert.equal(isArchived(info.status), false, `${chip.id} must not be archived`);
    assert.equal(chip.label, presetDisplayName(info), chip.id);
    assert.equal(chip.href, `/explore/${chip.id}`, chip.id);
    const live = preset(chip.id)!.conventional.ten_year_deficit_impact;
    assert.equal(chip.figure, money(live), chip.id);
  }
  const depletionYear = socialSecurity().trustees.oasdi_depletion_year;
  assert.ok(
    chips.some((chip) => chip.kind === "page" && chip.href === "/social-security" && chip.label === `Social Security in ${depletionYear}`),
  );
  assert.ok(
    chips.some((chip) => chip.kind === "page" && chip.href === "/budget" && chip.label === "Where the money goes"),
  );
});

test("accuracySentence omits the published-target clause when both rounded figures are equal", () => {
  const base = evidence();
  const equalEv: Evidence = {
    ...base,
    calibrated: {
      ...base.calibrated,
      reconstruction: { ...base.calibrated.reconstruction, n: 79, mean_abs_error: 26.34 },
      reconstruction_published_targets: { ...base.calibrated.reconstruction_published_targets!, n: 76, mean_abs_error: 26.31 },
    },
  };
  const equalText = accuracySentence(equalEv);
  assert.ok(equalText.endsWith("it is 26.3%."), equalText);
  assert.doesNotMatch(equalText, /over those with a published score/);

  const diffEv: Evidence = {
    ...base,
    calibrated: {
      ...base.calibrated,
      reconstruction: { ...base.calibrated.reconstruction, n: 79, mean_abs_error: 26.3 },
      reconstruction_published_targets: { ...base.calibrated.reconstruction_published_targets!, n: 76, mean_abs_error: 26.2 },
    },
  };
  const diffText = accuracySentence(diffEv);
  assert.ok(diffText.endsWith("it is 26.3%, or 26.2% over those with a published score."), diffText);
});

test("the trust strip is one count of untuned checks, no tier names, accuracy read from the export", () => {
  const ev = evidence();
  const strip = trustStrip();
  const sealed = sealedBattery()?.rows.length ?? 0;
  assert.equal(strip.sealed, sealed);
  // The count says "published scores", so real proposals without one are left out of it.
  const real = ev.calibrated.reconstruction_published_targets!;
  assert.ok(real.n < ev.calibrated.reconstruction.n);
  assert.equal(strip.count, ev.out_of_sample.n + real.n + sealed);
  assert.ok(strip.text.startsWith(`Checked against ${strip.count} published scores`));
  assert.doesNotMatch(strip.text, /pre-registered|unfitted|calibrated|sealed|leave-one-out/i);
  assert.ok(strip.text.includes(`${ev.out_of_sample.mean_abs_error.toFixed(1)}%`));
  const allReal = ev.calibrated.reconstruction.mean_abs_error.toFixed(1);
  const scoredReal = real.mean_abs_error.toFixed(1);
  const expectedTail =
    allReal === scoredReal
      ? `it is ${allReal}%.`
      : `it is ${allReal}%, or ${scoredReal}% over those with a published score.`;
  assert.ok(strip.text.endsWith(expectedTail), strip.text);
});

test("homeTierNote states the selection rule and describes each check kind in the pair accurately", () => {
  const def = homeTierNote(HOME_PAIR);
  assert.match(def, /adds to the deficit and one that reduces it/);
  assert.match(def, /smallest or the largest gap/);
  assert.match(def, /are real-policy checks/);
  assert.match(def, /Rows whose number I set from an existing figure are left out/);
  assert.doesNotMatch(def, /development set|a miss tells us something/);
  assert.doesNotMatch(def, /is an option check/);

  const mixed = homeTierNote([DEFAULT_PAIR[0], HOME_PAIR[0]]);
  assert.match(mixed, /an option check/);
  assert.match(mixed, /a real-policy check/);
  assert.doesNotMatch(mixed, /are option checks/i);
});

test("home cards expose compact like-for-like comparison data from credibility", async () => {
  const { compareCards, cardComparison } = await import("./compareData");
  const cards = compareCards([...HOME_PAIR]);
  assert.equal(cards.length, 2);
  for (const card of cards) {
    assert.ok(card.comparison, card.item.id);
    assert.equal(card.comparison.differs, true, card.item.id);
    assert.equal(card.comparison.whyHref, `/explore/${card.item.id}#why-differ`, card.item.id);
    assert.equal(card.hasWorking, true, card.item.id);
    assert.equal(card.inBuild, true, card.item.id);
    const cred = preset(card.item.id)!.conventional.credibility!;
    assert.equal(card.comparison.matchedValue, cred.own_row_model_billions, card.item.id);
    assert.equal(card.comparison.gapPct, cred.own_row_abs_pct_error, card.item.id);
  }
  const [tariff] = compareCards(["tariffs-end-added-since-2025"]);
  assert.equal(tariff.comparison?.scopeDiffers, true);
  // Same window, baseline, scope and figure -> differs is false.
  const same = cardComparison(
    { id: "probe", window: "FY2026-2035", baseline: "February 2026", tenYear: -100 },
    {
      own_row_tier: "reconstruction",
      own_row_official_billions: -110,
      own_row_model_billions: -100,
      own_row_abs_pct_error: 9.1,
      own_row_window: "FY2026-2035",
      own_row_scored_window: "FY2026-2035",
      own_row_scored_baseline: "February 2026",
    } as Credibility,
    { cbo_published: true, cbo_score: -110, cbo_source: "CBO", cbo_date: "2026-06", status: null },
  );
  assert.equal(same?.differs, false);
});

test("positioning copy stays short, plain, and matches README.md", () => {
  assert.ok(POSITIONING_ONE_SENTENCE.length <= 160, `length is ${POSITIONING_ONE_SENTENCE.length}`);
  assert.doesNotMatch(
    POSITIONING_ONE_SENTENCE,
    /\b(powerful|seamless|leading|best|cutting-edge|world-class|revolutionary|comprehensive)\b/i,
  );
  const readme = fs.readFileSync(new URL("../../README.md", import.meta.url), "utf8");
  assert.ok(readme.includes(POSITIONING_ONE_SENTENCE), "README.md should include POSITIONING_ONE_SENTENCE verbatim");
  assert.equal(SITE_DESCRIPTION, POSITIONING_ONE_SENTENCE);
  assert.equal(HOME_HEADLINE, "See what U.S. tax and spending proposals cost over ten years");
});

test("homeKicker reads the window and baseline vintage from the manifest", () => {
  const kicker = homeKicker();
  const m = manifest();
  assert.ok(kicker.startsWith("U.S. federal budget scoring \u00b7 "));
  assert.ok(kicker.includes(m.budget_windows[0]));
  assert.ok(kicker.includes(m.baseline_vintages[0]));
});

test("homeTools reads live figures from budget-anatomy, values and social-security exports", () => {
  const tools = homeTools();
  assert.deepEqual(
    tools.map((tool) => tool.id),
    ["budget", "build", "social-security"],
  );
  for (const tool of tools) {
    assert.ok(fs.existsSync(new URL(`../app${tool.href}/page.tsx`, import.meta.url)), tool.href);
    assert.doesNotMatch(`${tool.title} ${tool.figure} ${tool.unit} ${tool.body}`, /—/, tool.id);
  }

  const anatomy = budgetAnatomy()!;
  const row =
    anatomy.years.find((y) => y.year === anatomy.first_projected_year) ?? anatomy.years[anatomy.years.length - 1];
  const budget = tools[0];
  assert.equal(budget.href, "/budget");
  assert.equal(budget.figure, formatBudgetDollars(row.outlays_total, { trillions: true }));
  assert.ok(budget.body.includes(`Where the money comes from and goes in FY${row.year}`), budget.body);

  const archetypes = valuesArchetypes();
  const build = tools[1];
  assert.equal(build.href, "/build");
  assert.equal(build.figure, String(archetypes.length));
  assert.ok(build.body.startsWith("Start from your values:"), build.body);
  for (const item of archetypes) assert.ok(build.body.includes(item.name), item.name);

  const ss = socialSecurity().trustees;
  const social = tools[2];
  assert.equal(social.href, "/social-security");
  assert.equal(social.figure, String(ss.oasdi_depletion_year));
  assert.ok(social.body.includes(`The trust funds run out in ${ss.oasdi_depletion_year}`), social.body);
  assert.ok(social.body.includes(`${100 - ss.oasdi_payable_pct}%`), social.body);
  assert.ok(social.unit.includes(`${100 - ss.oasdi_payable_pct}%`), social.unit);
});

test("homeByline links AUTHOR_URL, reads the manifest export date, and matches About's disclosure scope", () => {
  const m = manifest();
  assert.ok(m.scores_date, "manifest should carry scores_date");
  const expectedDate = longDate(m.scores_date);
  const byline = homeByline(m);
  assert.equal(byline.authorName, "Laurence Wilse-Samson");
  assert.equal(byline.authorUrl, AUTHOR_URL);
  assert.equal(byline.lastRunDate, expectedDate);
  assert.match(byline.text, /^Built by Laurence Wilse-Samson, an independent economist/);
  assert.match(byline.text, /a personal, non-commercial project/);
  assert.ok(byline.text.includes(`Last nightly run: ${expectedDate}.`), byline.text);
  assert.doesNotMatch(byline.text, /no funder/i);
  assert.doesNotMatch(byline.text, /—/);
});

test("AUDIENCE_DOORS has four plain audience cards whose links resolve to real pages", () => {
  assert.deepEqual(
    AUDIENCE_DOORS.map((door) => door.who),
    ["General reader", "Journalist", "Classroom", "Economist"],
  );
  const byWho = new Map(AUDIENCE_DOORS.map((door) => [door.who, door]));
  assert.deepEqual(
    byWho.get("General reader")?.links.map((link) => link.href),
    ["/budget", "/build", "/explore?show=reduces&sort=size"],
  );
  assert.deepEqual(
    byWho.get("Classroom")?.links.map((link) => link.href),
    ["/classroom", "/explore/top-rate-39-6#working", "/tailor?classroom=1"],
  );
  for (const door of AUDIENCE_DOORS) {
    const words = door.body.trim().split(/\s+/);
    assert.ok(words.length <= 20, `${door.who} body has ${words.length} words`);
    assert.ok(door.links.length >= 2 && door.links.length <= 3, door.who);
    assert.doesNotMatch(door.body, /[0-9$]/, door.who);
    for (const link of door.links) {
      assert.doesNotMatch(link.label, /[0-9$]/, link.label);
      const route = link.href.split(/[?#]/)[0];
      if (route.startsWith("/explore/")) {
        const id = route.slice("/explore/".length);
        assert.ok(fs.existsSync(new URL("../app/explore/[id]/page.tsx", import.meta.url)), link.href);
        assert.ok(preset(id) !== null, `missing preset ${id}`);
      } else {
        assert.ok(fs.existsSync(new URL(`../app${route}/page.tsx`, import.meta.url)), link.href);
      }
    }
  }
  const view = fs.readFileSync(new URL("../components/HomeView.tsx", import.meta.url), "utf8");
  assert.doesNotMatch(view, /Or start from a question/);
  assert.match(view, /How to read a figure/);
});

test("homeCandidateFor accepts live published pre-registered and reconstruction rows and rejects fitted, unpublished, null-score and archived inputs", () => {
  const baseInfo: HomeCandidateInput = {
    id: "probe",
    name: "Probe Policy",
    display_name: "Probe Policy",
    cbo_published: true,
    cbo_score: -250,
    status: {
      status: "proposed",
      label: "Proposed",
      note: "",
      pre_2025_law: false,
      as_of: "2026-11-17",
    },
  };

  assert.deepEqual(homeCandidateFor(baseInfo, { own_row_tier: "out_of_sample" } as Credibility), {
    id: "probe",
    name: "Probe Policy",
    tier: "out_of_sample",
    basis: "option check, with its own published score",
  });

  assert.deepEqual(homeCandidateFor(baseInfo, { own_row_tier: "reconstruction" } as Credibility), {
    id: "probe",
    name: "Probe Policy",
    tier: "reconstruction",
    basis: "real-policy check, with its own published score",
  });

  // Fitted row is rejected.
  assert.equal(homeCandidateFor(baseInfo, { own_row_tier: "fitted" } as Credibility), null);
  // Missing own row or missing credibility is rejected.
  assert.equal(homeCandidateFor(baseInfo, { own_row_tier: null } as Credibility), null);
  assert.equal(homeCandidateFor(baseInfo, null), null);
  // Unpublished figure is rejected.
  assert.equal(
    homeCandidateFor({ ...baseInfo, cbo_published: false }, { own_row_tier: "reconstruction" } as Credibility),
    null,
  );
  // Null score is rejected.
  assert.equal(
    homeCandidateFor({ ...baseInfo, cbo_score: null }, { own_row_tier: "out_of_sample" } as Credibility),
    null,
  );
  // Archived (pre-2025-law) proposal is rejected.
  assert.equal(
    homeCandidateFor(
      {
        ...baseInfo,
        status: {
          status: "superseded",
          label: "Superseded by later law",
          note: "",
          pre_2025_law: true,
          as_of: "2026-11-17",
        },
      },
      { own_row_tier: "reconstruction" } as Credibility,
    ),
    null,
  );
});

test("the insulin cap stays labeled Illustrative on Home and on its compare card", async () => {
  const { compareCards } = await import("./compareData");
  const { isIllustrative } = await import("./data");
  assert.ok(isIllustrative("insulin-cap-universal"));
  assert.ok(!isIllustrative("salt-cap-repeal"));
  const [card] = compareCards(["insulin-cap-universal"]);
  assert.equal(card.illustrative, true);
  // It is still listed under its benchmark group; the label adds model readiness, it does not replace the tier.
  assert.ok(homeCandidates().some((c) => c.id === "insulin-cap-universal"));
});
