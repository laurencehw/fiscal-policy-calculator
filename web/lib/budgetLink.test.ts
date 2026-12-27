import { test } from "node:test";
import assert from "node:assert/strict";
import { buildPackageBudgetLink } from "./budgetLink";
import { MAX_BUDGET_PRESETS } from "./budgetUrl";
import { buildCatalog, preset } from "./data";

test("buildPackageBudgetLink builds /budget?preset=a,b for eligible policies and counts left-out list-price policies", () => {
  const eligible = new Set(["corporate-28pct", "top-rate-39-6", "salt-cap-repeal"]);

  // Empty selection
  const empty = buildPackageBudgetLink([], eligible);
  assert.equal(empty.href, "/budget");
  assert.deepEqual(empty.includedIds, []);
  assert.equal(empty.leftOutCount, 0);
  assert.equal(empty.cappedCount, 0);
  assert.equal(empty.note, null);

  // Single eligible policy
  const one = buildPackageBudgetLink(["corporate-28pct"], eligible);
  assert.equal(one.href, "/budget?preset=corporate-28pct");
  assert.deepEqual(one.includedIds, ["corporate-28pct"]);
  assert.equal(one.leftOutCount, 0);
  assert.equal(one.note, null);

  // Multiple eligible policies, order preserved and duplicates dropped
  const multi = buildPackageBudgetLink(
    ["top-rate-39-6", "corporate-28pct", "top-rate-39-6"],
    eligible,
  );
  assert.equal(multi.href, "/budget?preset=top-rate-39-6,corporate-28pct");
  assert.deepEqual(multi.includedIds, ["top-rate-39-6", "corporate-28pct"]);
  assert.equal(multi.leftOutCount, 0);
  assert.equal(multi.note, null);

  // Mix with 1 list-price-only policy
  const mixOne = buildPackageBudgetLink(
    ["corporate-28pct", "defense-budget-cut", "top-rate-39-6"],
    eligible,
  );
  assert.equal(mixOne.href, "/budget?preset=corporate-28pct,top-rate-39-6");
  assert.deepEqual(mixOne.includedIds, ["corporate-28pct", "top-rate-39-6"]);
  assert.deepEqual(mixOne.leftOutIds, ["defense-budget-cut"]);
  assert.equal(mixOne.leftOutCount, 1);
  assert.equal(
    mixOne.note,
    "The calculator does not score 1 of these policies year by year, so the budget page leaves it out.",
  );

  // Mix with 2 list-price-only policies
  const mixTwo = buildPackageBudgetLink(
    ["corporate-28pct", "defense-budget-cut", "medicare-part-b-premiums"],
    eligible,
  );
  assert.equal(mixTwo.href, "/budget?preset=corporate-28pct");
  assert.equal(mixTwo.leftOutCount, 2);
  assert.equal(
    mixTwo.note,
    "The calculator does not score 2 of these policies year by year, so the budget page leaves them out.",
  );

  // All selected policies are list-price-only
  const onlyOneListPrice = buildPackageBudgetLink(["defense-budget-cut"], eligible);
  assert.equal(onlyOneListPrice.href, "/budget");
  assert.equal(onlyOneListPrice.leftOutCount, 1);
  assert.match(onlyOneListPrice.note ?? "", /opens without it/);

  const onlyTwoListPrice = buildPackageBudgetLink(
    ["defense-budget-cut", "medicare-part-b-premiums"],
    eligible,
  );
  assert.equal(onlyTwoListPrice.href, "/budget");
  assert.equal(onlyTwoListPrice.leftOutCount, 2);
  assert.match(onlyTwoListPrice.note ?? "", /any of these 2 policies .* opens without them/);

  // No em-dash or en-dash in any note
  for (const res of [mixOne, mixTwo, onlyOneListPrice, onlyTwoListPrice]) {
    assert.doesNotMatch(res.note ?? "", /[\u2013\u2014]/);
  }
});

test("buildPackageBudgetLink enforces the preset cap and reports overflow cleanly", () => {
  const manyEligible = Array.from({ length: MAX_BUDGET_PRESETS + 2 }, (_, i) => `policy-${i + 1}`);
  const capped = buildPackageBudgetLink(manyEligible, manyEligible);
  assert.equal(capped.includedIds.length, MAX_BUDGET_PRESETS);
  assert.equal(capped.cappedCount, 2);
  assert.equal(capped.leftOutCount, 0);
  assert.equal(
    capped.href,
    `/budget?preset=${manyEligible.slice(0, MAX_BUDGET_PRESETS).join(",")}`,
  );
  assert.match(capped.note ?? "", /at most 12 policies/);
  assert.doesNotMatch(capped.note ?? "", /[\u2013\u2014]/);

  // Both list-price-only and capped policies
  const both = buildPackageBudgetLink([...manyEligible, "list-price-only"], manyEligible);
  assert.equal(both.includedIds.length, MAX_BUDGET_PRESETS);
  assert.equal(both.leftOutCount, 1);
  assert.equal(both.cappedCount, 2);
  assert.match(both.note ?? "", /does not score 1 of these policies/);
  assert.match(both.note ?? "", /at most 12 at a time, so it leaves out that one and 2 more/);
  assert.doesNotMatch(both.note ?? "", /[\u2013\u2014]/);
});

test("buildPackageBudgetLink against committed build catalog drops list-price-only spending rows", () => {
  const catalog = buildCatalog();
  const overlayEligible = new Set(
    catalog
      .filter((row) => {
        const yby = preset(row.build_id)?.conventional.year_by_year;
        return Array.isArray(yby) && yby.length > 0;
      })
      .map((row) => row.build_id),
  );

  assert.ok(overlayEligible.has("corporate-28pct"));
  assert.ok(overlayEligible.has("top-rate-39-6"));
  assert.equal(overlayEligible.has("defense-budget-cut"), false);

  const link = buildPackageBudgetLink(
    ["corporate-28pct", "defense-budget-cut", "top-rate-39-6"],
    overlayEligible,
  );
  assert.equal(link.href, "/budget?preset=corporate-28pct,top-rate-39-6");
  assert.equal(link.leftOutCount, 1);
  assert.deepEqual(link.leftOutIds, ["defense-budget-cut"]);
});
