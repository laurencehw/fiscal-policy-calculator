import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  AUDIENCE_DOORS,
  homeCandidateFor,
  homeCandidates,
  homeKicker,
  homePair,
  figureGuideText,
  homeRowLine,
  homeSectionText,
  homeTierNote,
  STARTING_POINTS,
  tierPhrase,
  trustStrip,
  WORKED_POLICY_IDS,
  workedRows,
  type HomeCandidateInput,
} from "./home";
import { DEFAULT_PAIR } from "./compare";
import { money } from "./format";
import { evidence, manifest, preset, presets, scorecardEntries, sealedBattery, tierOf } from "./data";
import { isArchived } from "./lawStatus";
import { contactText, privacyText } from "./legal";
import { POSITIONING_ONE_SENTENCE, SITE_DESCRIPTION } from "./site";
import type { Credibility } from "./types";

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
    "irs-enforcement-double",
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
  assert.deepEqual(homePair(undefined), [...DEFAULT_PAIR]);
  for (const id of homePair(undefined)) assert.ok(ids.includes(id), id);
  // Unknown, unpublished, calibrated and archived ids all fall back to DEFAULT_PAIR; a live candidate is taken.
  assert.deepEqual(homePair("nope"), [...DEFAULT_PAIR]);
  assert.deepEqual(homePair("medicare-surcharge-2pp"), [...DEFAULT_PAIR]);
  assert.deepEqual(homePair("niit-expand"), [...DEFAULT_PAIR]);
  assert.deepEqual(homePair("ss-cap-90pct"), [DEFAULT_PAIR[0], "ss-cap-90pct"]);
  assert.deepEqual(homePair("tcja-rates-only"), [...DEFAULT_PAIR]);
  assert.deepEqual(homePair("aca-ptc-repeal"), [...DEFAULT_PAIR]);
  assert.deepEqual(homePair("salt-cap-repeal"), [DEFAULT_PAIR[0], "salt-cap-repeal"]);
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
  // The average over every real proposal comes first, then the one over the rows with a published score.
  const both = `it is ${ev.calibrated.reconstruction.mean_abs_error.toFixed(1)}%, or ${real.mean_abs_error.toFixed(1)}% over those with a published score.`;
  assert.ok(strip.text.endsWith(both), strip.text);
});

test("homeTierNote describes each tier in the pair accurately", () => {
  const def = homeTierNote(DEFAULT_PAIR);
  assert.match(def, /an option check/);
  assert.match(def, /a real-policy check/);
  assert.match(def, /Rows whose number I set from a published score are left out/);
  // The tier descriptions live on the cards' "Checked as" lines, not here as well.
  assert.doesNotMatch(def, /development set|a miss tells us something/);
  assert.doesNotMatch(def, /are option checks/i);

  const reconstructions = homeCandidates().filter((c) => c.tier === "reconstruction");
  assert.ok(reconstructions.length >= 2);
  const bothRec = homeTierNote([reconstructions[0].id, reconstructions[1].id]);
  assert.match(bothRec, /are real-policy checks/);
  assert.doesNotMatch(bothRec, /is an option check/);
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
});

test("homeKicker reads the window and baseline vintage from the manifest", () => {
  const kicker = homeKicker();
  const m = manifest();
  assert.ok(kicker.includes(m.budget_windows[0]));
  assert.ok(kicker.includes(m.baseline_vintages[0]));
});

test("AUDIENCE_DOORS has four plain audience cards whose links resolve to real pages", () => {
  assert.deepEqual(
    AUDIENCE_DOORS.map((door) => door.who),
    ["Student", "Instructor", "Journalist", "Economist"],
  );
  for (const door of AUDIENCE_DOORS) {
    const words = door.body.trim().split(/\s+/);
    assert.ok(words.length <= 20, `${door.who} body has ${words.length} words`);
    assert.equal(door.links.length, 2, door.who);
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
});

test("each starting point opens a page that exists", () => {
  assert.equal(STARTING_POINTS.length, 4);
  for (const start of STARTING_POINTS) {
    const path = start.href.split("?")[0];
    assert.ok(fs.existsSync(new URL(`../app${path}/page.tsx`, import.meta.url)), start.href);
    assert.match(start.question, /\?$/);
  }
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

test("Universal Insulin Cap stays labeled Illustrative on Home and on its compare card", async () => {
  const { compareCards } = await import("./compareData");
  const { isIllustrative } = await import("./data");
  assert.ok(isIllustrative("insulin-cap-universal"));
  assert.ok(!isIllustrative("salt-cap-repeal"));
  const [card] = compareCards(["insulin-cap-universal"]);
  assert.equal(card.illustrative, true);
  // It is still listed under its benchmark group; the label adds model readiness, it does not replace the tier.
  assert.ok(homeCandidates().some((c) => c.id === "insulin-cap-universal"));
});
