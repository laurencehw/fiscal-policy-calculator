import { test } from "node:test";
import assert from "node:assert/strict";
import {
  NODE_LABELS,
  NODE_SCALE_PHRASES,
  PRESET_NODE_MAP,
  TARGET_NODE_IDS,
  type BudgetAnatomyYear,
} from "./anatomy";
import { budgetAnatomy, preset } from "./data";
import {
  buildScaleCheck,
  extractScaleCheckReference,
  MIN_PRIMARY_DEFICIT_BILLIONS,
  SCALE_CHECK_YEARS,
  scaleCheckReferenceFromRow,
  TAILOR_NODE_MAP,
  TAILOR_TARGET_NODE_IDS,
} from "./scaleCheck";
import { TAILOR_KINDS } from "./tailor";

const HAND_MADE_ROW: BudgetAnatomyYear = {
  year: 2030,
  projected: true,
  gdp: 35000,
  revenue: {
    individual_income: 2500,
    payroll: 1500,
    corporate_income: 500,
    customs: 200,
    other: 300,
    total: 5000,
  },
  offsetting_receipts: 400,
  mandatory: {
    social_security: 1800,
    medicare: 1400,
    medicaid: 800,
    income_security: 400,
    veterans_and_federal_retirement: 500,
    other: 300,
    total_gross: 5200,
  },
  discretionary: {
    defense: 900,
    nondefense: 1100,
    total: 2000,
  },
  net_interest: 1000,
  outlays_total: 7800,
  deficit: 1800,
  debt_held_by_public_end: 36000,
  other_means_of_financing: 50,
};

test("computes average year, percentages, sentence, and bar geometry on a hand-made row", () => {
  const ref = scaleCheckReferenceFromRow(HAND_MADE_ROW);
  assert.equal(ref.year, 2030);
  assert.equal(ref.netInterest, 1000);
  assert.equal(ref.primaryDeficit, 800);
  assert.equal(ref.lineItems.rev_corporate_income, 500);

  // Deficit reduction (-$1,000B over 10 years = -$100B/yr)
  const reduces = buildScaleCheck(-1000, ref, "rev_corporate_income");
  assert.ok(reduces);
  assert.equal(reduces.averageYearBillions, -100);
  assert.equal(reduces.absAverageYearBillions, 100);
  assert.equal(reduces.averageYearText, "$100.0B");
  assert.equal(reduces.tone, "reduces");
  assert.equal(reduces.comparisons.length, 3);
  assert.deepEqual(
    reduces.comparisons.map((c) => ({ kind: c.kind, percentText: c.percentText })),
    [
      { kind: "net_interest", percentText: "10.0%" },
      { kind: "primary_deficit", percentText: "12.5%" },
      { kind: "line_item", percentText: "20.0%" },
    ],
  );
  assert.equal(
    reduces.sentence,
    "About $100.0B a year in deficit reduction: 10.0% of net interest in FY2030, 12.5% of the primary deficit, and 20.0% of corporate income tax receipts.",
  );
  assert.ok(reduces.bar);
  assert.equal(reduces.bar.scaleMaxBillions, 1000);
  assert.equal(reduces.bar.proposalWidthPct, 10);
  assert.equal(reduces.bar.exceedsAllBenchmarks, false);
  assert.deepEqual(
    reduces.bar.ticks.map((t) => ({ kind: t.kind, positionPct: t.positionPct })),
    [
      { kind: "line_item", positionPct: 50 },
      { kind: "primary_deficit", positionPct: 80 },
      { kind: "net_interest", positionPct: 100 },
    ],
  );

  // Added deficits (+$4,000B over 10 years = +$400B/yr), target "several"
  const adds = buildScaleCheck(4000, ref, "several");
  assert.ok(adds);
  assert.equal(adds.averageYearBillions, 400);
  assert.equal(adds.tone, "adds");
  assert.equal(
    adds.sentence,
    "About $400.0B a year in added deficits: 40.0% of net interest in FY2030 and 50.0% of the primary deficit.",
  );

  // A proposal that starts late: the same average, and the sentence says what it averages.
  const late = buildScaleCheck(-1000, ref, "several", "the deficit does not change before FY2033");
  assert.ok(late);
  assert.equal(late.averageYearBillions, -100);
  assert.equal(
    late.sentence,
    "About $100.0B a year in deficit reduction, averaged over all ten years although the deficit does not change before FY2033: 10.0% of net interest in FY2030 and 12.5% of the primary deficit.",
  );

  // Proposal larger than all benchmarks (+$20,000B over 10 years = +$2.00T/yr)
  const huge = buildScaleCheck(20000, ref, null);
  assert.ok(huge);
  assert.equal(huge.averageYearText, "$2.00T");
  assert.ok(huge.bar);
  assert.equal(huge.bar.scaleMaxBillions, 2000);
  assert.equal(huge.bar.proposalWidthPct, 100);
  assert.equal(huge.bar.exceedsAllBenchmarks, true);
  assert.deepEqual(
    huge.bar.ticks.map((t) => ({ kind: t.kind, positionPct: t.positionPct })),
    [
      { kind: "primary_deficit", positionPct: 40 },
      { kind: "net_interest", positionPct: 50 },
    ],
  );
  assert.equal(
    huge.sentence,
    "About $2.00T a year in added deficits: 200.0% of net interest in FY2030 and 250.0% of the primary deficit.",
  );
});

test("reference year matches first_projected_year in committed budget-anatomy.json", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const ref = extractScaleCheckReference(file);
  assert.ok(ref, "expected a reference row for first_projected_year");
  assert.equal(ref.year, file.first_projected_year);

  const sourceRow = file.years.find((row) => row.year === file.first_projected_year);
  assert.ok(sourceRow);
  assert.equal(ref.netInterest, sourceRow.net_interest);
  assert.equal(ref.primaryDeficit, sourceRow.deficit - sourceRow.net_interest);
  assert.equal(ref.lineItems.rev_corporate_income, sourceRow.revenue.corporate_income);

  // Narrow prop subsets for client pages stay minimal.
  const buildRef = extractScaleCheckReference(file, []);
  assert.ok(buildRef);
  assert.deepEqual(Object.keys(buildRef.lineItems), []);

  const tailorRef = extractScaleCheckReference(file, TAILOR_TARGET_NODE_IDS);
  assert.ok(tailorRef);
  assert.deepEqual(Object.keys(tailorRef.lineItems).sort(), [...TAILOR_TARGET_NODE_IDS].sort());

  // Committed corporate-28pct preset computes directly from the exported score and JSON row.
  const corp = preset("corporate-28pct");
  assert.ok(corp);
  const model = buildScaleCheck(
    corp.conventional.ten_year_deficit_impact,
    ref,
    PRESET_NODE_MAP["corporate-28pct"],
  );
  assert.ok(model);
  assert.equal(model.year, file.first_projected_year);
  assert.equal(model.tone, "reduces");
  assert.equal(model.comparisons.length, 3);
  assert.equal(
    model.averageYearBillions,
    corp.conventional.ten_year_deficit_impact / SCALE_CHECK_YEARS,
  );
  assert.match(model.sentence, new RegExp(`in FY${file.first_projected_year}`));
  assert.match(model.sentence, /deficit reduction/);
  assert.match(model.sentence, /corporate income tax receipts\.$/);
});

test("omits primary deficit comparison when primary balance is a surplus, zero, or tiny", () => {
  const surplusRef = scaleCheckReferenceFromRow({
    ...HAND_MADE_ROW,
    deficit: -200,
    net_interest: 250,
  });
  assert.ok(surplusRef.primaryDeficit < 0);
  const surplusModel = buildScaleCheck(-500, surplusRef, "rev_corporate_income");
  assert.ok(surplusModel);
  assert.deepEqual(
    surplusModel.comparisons.map((c) => c.kind),
    ["net_interest", "line_item"],
  );
  assert.doesNotMatch(surplusModel.sentence, /primary deficit/);

  const zeroPrimaryRef = scaleCheckReferenceFromRow({
    ...HAND_MADE_ROW,
    deficit: 1000,
    net_interest: 1000,
  });
  assert.equal(zeroPrimaryRef.primaryDeficit, 0);
  const zeroModel = buildScaleCheck(-500, zeroPrimaryRef, null);
  assert.ok(zeroModel);
  assert.deepEqual(
    zeroModel.comparisons.map((c) => c.kind),
    ["net_interest"],
  );

  const tinyPrimaryRef = scaleCheckReferenceFromRow({
    ...HAND_MADE_ROW,
    deficit: 1000 + MIN_PRIMARY_DEFICIT_BILLIONS - 1,
    net_interest: 1000,
  });
  const tinyModel = buildScaleCheck(-500, tinyPrimaryRef, null);
  assert.ok(tinyModel);
  assert.deepEqual(
    tinyModel.comparisons.map((c) => c.kind),
    ["net_interest"],
  );

  const atThresholdRef = scaleCheckReferenceFromRow({
    ...HAND_MADE_ROW,
    deficit: 1000 + MIN_PRIMARY_DEFICIT_BILLIONS,
    net_interest: 1000,
  });
  const atThresholdModel = buildScaleCheck(-500, atThresholdRef, null);
  assert.ok(atThresholdModel);
  assert.deepEqual(
    atThresholdModel.comparisons.map((c) => c.kind),
    ["net_interest", "primary_deficit"],
  );
});

test("sentence grammar reads naturally with 3, 2, and 1 comparisons and handles neutral and invalid inputs", () => {
  const fullRef = scaleCheckReferenceFromRow(HAND_MADE_ROW);
  const primarySurplusRef = scaleCheckReferenceFromRow({
    ...HAND_MADE_ROW,
    deficit: 800,
    net_interest: 1000,
  });

  // 3 comparisons
  const three = buildScaleCheck(-1000, fullRef, "rev_corporate_income");
  assert.ok(three);
  assert.equal(
    three.sentence,
    "About $100.0B a year in deficit reduction: 10.0% of net interest in FY2030, 12.5% of the primary deficit, and 20.0% of corporate income tax receipts.",
  );

  // 2 comparisons (net interest + primary deficit, no line item)
  const twoNoTarget = buildScaleCheck(-1000, fullRef, "several");
  assert.ok(twoNoTarget);
  assert.equal(
    twoNoTarget.sentence,
    "About $100.0B a year in deficit reduction: 10.0% of net interest in FY2030 and 12.5% of the primary deficit.",
  );
  assert.ok(!twoNoTarget.sentence.includes(","));

  // 2 comparisons (net interest + line item, primary deficit omitted)
  const twoNoPrimary = buildScaleCheck(-1000, primarySurplusRef, "rev_corporate_income");
  assert.ok(twoNoPrimary);
  assert.equal(
    twoNoPrimary.sentence,
    "About $100.0B a year in deficit reduction: 10.0% of net interest in FY2030 and 20.0% of corporate income tax receipts.",
  );
  assert.ok(!twoNoPrimary.sentence.includes(","));

  // 1 comparison (net interest only)
  const one = buildScaleCheck(-1000, primarySurplusRef, null);
  assert.ok(one);
  assert.equal(
    one.sentence,
    "About $100.0B a year in deficit reduction: 10.0% of net interest in FY2030.",
  );
  assert.ok(!one.sentence.includes(","));
  assert.ok(!one.sentence.includes(" and "));

  // Passing net_interest as target does not duplicate net interest
  const netInterestTarget = buildScaleCheck(-1000, primarySurplusRef, "net_interest");
  assert.ok(netInterestTarget);
  assert.equal(netInterestTarget.comparisons.length, 1);

  // Zero / neutral score
  const zero = buildScaleCheck(0, fullRef, null);
  assert.ok(zero);
  assert.equal(zero.tone, "neutral");
  assert.equal(
    zero.sentence,
    "About $0.0B a year in net deficit change: 0.0% of net interest in FY2030 and 0.0% of the primary deficit.",
  );

  // A small score is small, which is different from nothing: $1.2B over ten years.
  const small = buildScaleCheck(1.2, fullRef, null);
  assert.ok(small);
  assert.equal(small.tone, "adds");
  assert.equal(
    small.sentence,
    "About $0.1B a year in added deficits: less than 0.1% of net interest in FY2030 and less than 0.1% of the primary deficit.",
  );

  // Non-finite score returns null
  assert.equal(buildScaleCheck(Number.NaN, fullRef, null), null);
  assert.equal(buildScaleCheck(Number.POSITIVE_INFINITY, fullRef, null), null);

  // No em-dash or en-dash in generated copy
  for (const model of [three, twoNoTarget, twoNoPrimary, one, zero]) {
    assert.ok(!/[\u2013\u2014]/.test(model.sentence), `dash found in sentence: ${model.sentence}`);
    assert.ok(!/[\u2013\u2014]/.test(model.ariaLabel), `dash found in ariaLabel: ${model.ariaLabel}`);
  }
});

test("every Tailor policy type is explicitly mapped to a known target or several", () => {
  assert.deepEqual(Object.keys(TAILOR_NODE_MAP).sort(), [...TAILOR_KINDS].sort());

  const validTargets = new Set<string>([...TARGET_NODE_IDS, "several"]);
  for (const kind of TAILOR_KINDS) {
    const target = TAILOR_NODE_MAP[kind];
    assert.ok(validTargets.has(target), `Tailor kind ${kind} maps to unknown target ${target}`);
    if (target !== "several") {
      assert.ok(
        TAILOR_TARGET_NODE_IDS.includes(target),
        `TAILOR_TARGET_NODE_IDS missing ${target}`,
      );
      assert.ok(
        NODE_SCALE_PHRASES[target]?.trim().length > 0,
        `missing scale phrase for Tailor target ${target}`,
      );
      assert.ok(
        NODE_LABELS[target]?.trim().length > 0,
        `missing node label for Tailor target ${target}`,
      );
    }
  }
});

test("every PRESET_NODE_MAP target and every TargetNodeId has a line-item phrase", () => {
  assert.deepEqual(Object.keys(NODE_SCALE_PHRASES).sort(), [...TARGET_NODE_IDS].sort());

  for (const id of TARGET_NODE_IDS) {
    const phrase = NODE_SCALE_PHRASES[id];
    assert.equal(typeof phrase, "string", `missing phrase for ${id}`);
    assert.ok(phrase.trim().length > 0, `empty phrase for ${id}`);
    assert.ok(!/[\u2013\u2014]/.test(phrase), `dash found in phrase for ${id}: ${phrase}`);
  }

  for (const [presetId, target] of Object.entries(PRESET_NODE_MAP)) {
    if (target === "several") continue;
    assert.ok(
      NODE_SCALE_PHRASES[target]?.trim().length > 0,
      `preset ${presetId} target ${target} has no scale-check phrase`,
    );
    assert.ok(
      NODE_LABELS[target]?.trim().length > 0,
      `preset ${presetId} target ${target} has no node label`,
    );
  }
});
