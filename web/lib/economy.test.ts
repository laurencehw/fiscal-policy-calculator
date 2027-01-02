import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { feedbackChecks, preset, presets, views } from "./data";
import {
  ADDED_LINE,
  assumptionText,
  checkFigure,
  checkSize,
  checkGaps,
  checksSentence,
  EXISTING_LINE,
  FEEDBACK_LINE,
  feedbackLines,
  gdpParts,
  jobs,
  JOINED_LINE,
  largest,
  lostToFeedback,
  OTHERS_ON_THE_28_PERCENT_RATE,
  responsesText,
} from "./economy";
import type { DynamicAssumptions } from "./types";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));

/** Every page's ten-year result with economic feedback. */
const pages = presets().map((info) => ({ id: info.id, dynamic: preset(info.id)!.dynamic }));

const isTariff = (id: string) => /^tariffs?-/.test(id);

/** The sentences as "Economic effects" prints them. */
function assumed(id: string): string[] {
  const econ = views(id)?.economic;
  assert.ok(econ?.available, id);
  return assumptionText(econ.assumptions, econ.years.at(-1)!);
}

test("the conventional score and the lines add up to the total on every page", () => {
  assert.ok(pages.length > 60, "expected every page");
  for (const { id, dynamic } of pages) {
    const { revenue_feedback, interest_on_existing_debt, debt_service } = dynamic;
    assert.ok(revenue_feedback !== null && debt_service !== null && interest_on_existing_debt !== null, id);
    const lines = feedbackLines({ revenue_feedback, interest_on_existing_debt, debt_service });
    const sum = lines.reduce((total, line) => total + line.value, dynamic.ten_year_deficit_impact);
    assert.ok(Math.abs(sum - dynamic.dynamic_adjusted_impact!) < 0.05, `${id}: ${sum}`);
    assert.deepEqual(
      lines.map((line) => line.label),
      isTariff(id) ? [JOINED_LINE, ADDED_LINE] : [FEEDBACK_LINE, EXISTING_LINE, ADDED_LINE],
      id,
    );
  }
});

test("each line says which way it goes and why", () => {
  const rise = feedbackLines({ revenue_feedback: -5, interest_on_existing_debt: -4, debt_service: -3 });
  assert.deepEqual(
    rise.map((line) => [line.value, line.note]),
    [
      [5, "A smaller economy brings in less."],
      [-4, "Lower interest rates make the debt that is there anyway cost less."],
      [-3, "Less borrowing saves interest."],
    ],
  );
  const cut = feedbackLines({ revenue_feedback: 5, interest_on_existing_debt: 4, debt_service: 3 });
  assert.deepEqual(
    cut.map((line) => [line.value, line.note]),
    [
      [-5, "A larger economy brings in more."],
      [4, "Higher interest rates make the debt that is there anyway cost more."],
      [3, "More borrowing adds interest."],
    ],
  );
});

test("a saved version from before the interest on existing debt was counted has no line for it", () => {
  for (const missing of [null, undefined]) {
    const lines = feedbackLines({ revenue_feedback: -5, interest_on_existing_debt: missing, debt_service: -3 });
    assert.deepEqual(
      lines.map((line) => [line.label, line.value]),
      [
        [FEEDBACK_LINE, 5],
        [ADDED_LINE, -3],
      ],
    );
  }
});

test("a year without interest on existing debt keeps the lines of its table", () => {
  const year = { revenue_feedback: -1, interest_on_existing_debt: 0, debt_service: -1 };
  assert.equal(feedbackLines(year, false).length, 3);
  assert.equal(feedbackLines(year, true).length, 2);
});

test("every page says what it assumes about spending and work, in plain sentences", () => {
  for (const { id, dynamic } of pages) {
    const a = dynamic.dynamic_assumptions;
    assert.ok(a, id);
    const sentences = assumed(id);
    assert.equal(sentences.length, isTariff(id) ? 1 : 2, id);
    for (const sentence of sentences) {
      assert.match(sentence, /^[A-Z].*\.$/, `${id}: ${sentence}`);
      assert.doesNotMatch(sentence, /undefined|null|NaN|[–—]/, `${id}: ${sentence}`);
    }
    if (a.share_spent !== null && a.whose_money !== "purchases") {
      assert.ok(sentences[0].includes(`I count ${Math.round(100 * a.share_spent)} cents of each dollar`), `${id}: ${sentences[0]}`);
    }
    if (a.work_from === "households" && Math.abs(a.hours_pct!) >= 0.005) {
      const word = a.hours_pct! > 0 ? "more" : "fewer";
      assert.ok(sentences[1].includes(`${Math.abs(a.hours_pct!).toFixed(2)}% ${word} hours`), `${id}: ${sentences[1]}`);
    }
  }
});

test("a tariff page names CBO's estimate, and no other page does", () => {
  for (const { id } of pages) {
    assert.equal(/CBO's own estimate of June 2025/.test(assumed(id).join(" ")), isTariff(id), id);
  }
});

test("the sentences cover kinds of money and work that no page has today", () => {
  const text = (a: Partial<DynamicAssumptions>) =>
    assumptionText({ whose_money: "top_third", share_spent: 0.29, work_from: "not_counted", hours_pct: 0, ...a }, 2035);
  assert.match(text({ whose_money: "purchases", share_spent: 1 })[0], /^I count all of the money as spent/);
  assert.match(text({ work_from: "households", hours_pct: 0.001 })[1], /almost no change in work by 2035\.$/);
  assert.deepEqual(assumptionText(null, 2035), []);
});

test("the parts of the change in GDP add up to it, and tariffs have none", () => {
  for (const { id } of pages) {
    const econ = views(id)?.economic;
    assert.ok(econ?.available, id);
    const parts = gdpParts(econ);
    if (isTariff(id)) {
      assert.deepEqual(parts, [], id);
      continue;
    }
    econ.gdp_level_pct.forEach((total, i) => {
      const sum = parts.reduce((all, part) => all + part.values[i], 0);
      assert.ok(Math.abs(sum - total) < 0.005, `${id} year ${i}: ${sum} against ${total}`);
    });
  }
  const withCompanies = pages.map(({ id }) => id).filter((id) => {
    const econ = views(id)?.economic;
    return econ?.available && gdpParts(econ).some((part) => part.label === "From the cost of capital for companies");
  });
  assert.deepEqual(withCompanies.sort(), ["bonus-depreciation-repeal", "corporate-15pct", "corporate-28pct"]);
});

test("a page says that the responses are CBO's, and which part is not", () => {
  const text = (id: string) => {
    const econ = views(id)?.economic;
    assert.ok(econ?.available, id);
    return responsesText(econ);
  };
  assert.equal(text("top-rate-39-6"), "The responses of the economy are ones that CBO has published.");
  for (const id of ["corporate-28pct", "corporate-15pct", "bonus-depreciation-repeal"]) {
    assert.match(text(id), /except for what a different cost of capital does to companies\. That part is my own calculation\.$/);
  }
  assert.equal(text("tariff-universal-10pct"), "");
});

test("jobs read as people would say them", () => {
  assert.equal(jobs(1.1), "+1.1 million");
  assert.equal(jobs(-0.2163), "-216,000");
  assert.equal(jobs(-1.04), "-1.0 million");
  assert.equal(jobs(0.0002), "0");
  assert.equal(largest([null, -0.3, 0.2]), -0.3);
  assert.equal(largest([null]), null);
});

test("what the Methods page says about CBO's estimates is worked out from them", () => {
  const checks = feedbackChecks();
  assert.ok(checks, "expected site_data/validation/feedback_checks.json");
  assert.deepEqual(
    checks.laws.map((law) => law.id),
    ["law_of_2025", "law_of_2017", "spending_caps_of_2023"],
  );
  assert.deepEqual(checkGaps(checks).map(Math.round), [39, 69, 74]);
  assert.equal(
    checksSentence(checks),
    "Every line has the same sign as CBO's, but the calculation is 39%, 69% and 74% away from CBO on what the economy adds to the deficit or takes off it.",
  );
  // With one sign the other way the sentence may not claim that they agree.
  const turned = structuredClone(checks);
  turned.laws[0].lines[0].here *= -1;
  assert.doesNotMatch(checksSentence(turned), /same sign/);

  // "For the two older laws it makes interest about twice as large as CBO did."
  const interest = checks.laws.map((law) => law.lines.find((line) => line.what.startsWith("Interest"))!);
  for (const line of interest.slice(1)) assert.ok(line.here / line.cbo > 1.8 && line.here / line.cbo < 2.2, line.what);
  assert.ok(Math.abs(interest[0].here / interest[0].cbo - 1) < 0.05, "the 2025 law's interest is close to CBO's");
  const page = fs.readFileSync(path.join(WEB_DIR, "app", "methods", "page.tsx"), "utf8").replace(/\s+/g, " ");
  assert.match(page, /For the two older laws it makes interest about twice as large as CBO did\./);
});

test("a check's figure is printed in its own unit", () => {
  assert.equal(checkFigure(441, "$B"), "+$441.0B");
  assert.equal(checkFigure(-0.5, "%"), "-0.50%");
  assert.equal(checkFigure(0.14, "points"), "+0.14 points");
  assert.equal(checkSize(-3.269), "3.3");
  assert.equal(checkSize(0.7349, 2), "0.73");
});

test("the 28% corporate rate beside two other groups, as the Methods page puts it", () => {
  const { taxFoundation, pennWharton } = OTHERS_ON_THE_28_PERCENT_RATE;
  assert.equal(Math.round(100 * lostToFeedback(taxFoundation.conventional, taxFoundation.withFeedback)), 29);
  const econ = views("corporate-28pct")?.economic;
  assert.ok(econ?.available);
  // "Penn Wharton's estimate of 2021 has the opposite sign."
  assert.ok(econ.gdp_level_pct.at(-1)! < 0 && pennWharton.output > 0);
  // "Less debt raises investment here too, but by much less than the higher tax rate lowers it."
  const last = Object.fromEntries(gdpParts(econ).map((part) => [part.label, part.values.at(-1)!]));
  const rates = last["From interest rates and investment"];
  const companies = last["From the cost of capital for companies"];
  assert.ok(rates > 0 && companies < 0 && Math.abs(companies) > 2 * rates, `${rates} and ${companies}`);
});
