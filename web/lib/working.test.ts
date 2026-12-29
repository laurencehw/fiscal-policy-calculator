import { test } from "node:test";
import assert from "node:assert/strict";
import { parameters, preset, presets } from "./data";
import { indexParameters, rateBaseNote, stepOfParameter, workingIntro, workingSteps } from "./working";
import type { Derivation } from "./types";

const paramsById = indexParameters(parameters());

const TOP_RATE_DERIVATION: Derivation = {
  schema: "fiscal-policy-calculator/derivation/v1",
  module: "individual_income",
  years: [],
  totals: {
    static_revenue: 354.0132736735006,
    behavioral_offset: 122.56861097776228,
    outlays: null,
    conventional_deficit: -231.44466269573832,
    revenue_feedback: -19.760010617303315,
    interest_on_existing_debt: -12.5,
    debt_service: -47.87500828644654,
    dynamic_deficit: -272.05966036488155,
  },
  checks: {
    conventional_identity: true,
    dynamic_identity: true,
  },
  behavior: {
    kind: "eti_rate_change",
    elasticity: 0.25,
    elasticity_param: "eti",
    weight: 1.384904127160896,
    weight_param: "eti_weight",
    share: 0.346226031790224,
  },
  parameters: [
    "eti",
    "eti_weight",
    "spent_top_third",
    "work_tenth_10",
    "normal_rate_from_debt",
    "investment_from_long_rate",
    "revenue_per_dollar_output",
    "interest_on_added_debt",
  ],
};

test("top-rate-39-6 shape yields four steps whose terms sum to their results within 0.05", () => {
  const steps = workingSteps(TOP_RATE_DERIVATION, paramsById);
  assert.equal(steps.length, 4);
  assert.deepEqual(
    steps.map((s) => s.id),
    ["static", "behavior", "conventional", "dynamic"],
  );

  for (const step of steps) {
    assert.ok(step.terms.length > 0, step.id);
    assert.ok(step.result !== null, step.id);
    const sum = step.terms.reduce((acc, term) => acc + term.value, 0);
    assert.ok(
      Math.abs(sum - step.result) <= 0.05,
      `${step.id}: sum ${sum} differs from result ${step.result}`,
    );
    assert.ok(step.equation, step.id);
    assert.ok(step.resultDirection, step.id);
  }

  const [staticStep, behaviorStep, convStep, dynStep] = steps;
  assert.equal(staticStep.broken_down, false);
  assert.equal(
    staticStep.note,
    "The direct change in revenue, with behavior held fixed. This page does not yet show how it is built up from its inputs; Methods covers that for most kinds of proposal.",
  );
  assert.match(staticStep.equation!, /\+\$354\.0B/);
  assert.equal(staticStep.resultDirection, "reduces the deficit");

  assert.equal(behaviorStep.broken_down, true);
  assert.ok(behaviorStep.formula);
  assert.match(behaviorStep.formula, /0\.25 × 1\.385 = 34\.6% of the static change given back/);
  assert.match(behaviorStep.equation!, /\+\$354\.0B.*\$122\.6B.*= \+\$231\.4B/);
  assert.deepEqual(behaviorStep.parameterIds, ["eti", "eti_weight"]);

  assert.equal(convStep.broken_down, true);
  assert.match(convStep.equation!, /-\$354\.0B.*\$122\.6B.*= -\$231\.4B/);
  assert.equal(convStep.resultDirection, "reduces the deficit");

  assert.equal(dynStep.broken_down, true);
  assert.match(dynStep.equation!, /-\$231\.4B.*\$19\.8B.*\$12\.5B.*\$47\.9B.*= -\$272\.1B/);
  assert.equal(dynStep.resultDirection, "reduces the deficit");
  assert.deepEqual(dynStep.parameterIds, TOP_RATE_DERIVATION.parameters.slice(2));
  assert.ok(dynStep.parameters.length === dynStep.parameterIds.length);
});

test("a score worked out by tax year starts from the tax years and says what falls outside", () => {
  const year = { ...TOP_RATE_DERIVATION.totals, year: 2026 };
  const derivation: Derivation = {
    ...TOP_RATE_DERIVATION,
    years: [year, { ...year, year: 2035 }],
    tax_years: { total: 400, minimum_tax: 30, after_window: 400 - 30 - TOP_RATE_DERIVATION.totals.static_revenue },
    parameters: ["arrival_rates", "eti", "eti_below_top", "eti_weight"],
  };
  const step = workingSteps(derivation, paramsById).find((s) => s.id === "static")!;
  assert.deepEqual(
    step.terms.map((term) => term.label),
    ["Tax years 2026 to 2035", "Offset by the minimum tax", "Arrives after September 2035"],
  );
  assert.ok(Math.abs(step.terms.reduce((sum, term) => sum + term.value, 0) - step.result!) < 1e-9);
  assert.equal(
    step.equation,
    "Tax years 2026 to 2035 +$400.0B - Offset by the minimum tax $30.0B - Arrives after September 2035 $16.0B = +$354.0B",
  );
  assert.match(step.note, /for 2035 after that September falls outside the ten fiscal years\. People who owe the alternative minimum tax/);
  assert.deepEqual(step.parameterIds, ["arrival_rates"]);
  // A step that rounds to nothing is left out, with its sentence.
  const alone = { ...derivation, tax_years: { total: 354.0132736735006, minimum_tax: 0, after_window: 0.01 } };
  const only = workingSteps(alone, paramsById).find((s) => s.id === "static")!;
  assert.deepEqual(only.terms.map((term) => term.label), ["Tax years 2026 to 2035"]);
  assert.doesNotMatch(only.note, /minimum tax/);
});

test("a change of the ordinary rates says what income it falls on, in its first year", () => {
  const sources =
    "CBO projects how much income each tax bracket holds, and tax returns say how it is spread inside a bracket.";
  const base = {
    year: 2026,
    threshold: 476372.6,
    returns_millions: 2.909,
    income_billions: 2013.3,
    points: 2.6,
    amount_billions: 52.3458,
  };
  assert.equal(
    rateBaseNote(base),
    "In 2026, 2.9 million tax returns have more than $476,000 of taxable income besides long-term gains and most dividends, and $2,013.3B of it lies above. " +
      `That is the threshold after incomes have grown since 2023. 2.6 points of the income is $52.3B. ${sources}`,
  );
  // A cut is described by its size, and one point in the singular.
  assert.match(rateBaseNote({ ...base, points: -1, amount_billions: -20.133 }), / One point of the income is \$20\.1B\. /);
  // No threshold: everybody with such income, and no sentence on how the threshold moves.
  assert.equal(
    rateBaseNote({ ...base, threshold: 0, returns_millions: 132.4, income_billions: 12400.4, points: -5, amount_billions: -620.02 }),
    `In 2026, 132.4 million tax returns have taxable income besides long-term gains and most dividends, $12,400.4B in all. 5 points of the income is $620.0B. ${sources}`,
  );
  // A bracket of the law starts at another amount for each filing status.
  assert.match(
    rateBaseNote({ ...base, threshold: null }),
    /^In 2026, 2\.9 million tax returns have taxable income besides long-term gains and most dividends above the threshold for their filing status, and \$2,013\.3B of it lies above\. 2\.6 points/,
  );
});

test("the pages on a change of the ordinary rates show that income, and other pages don't", () => {
  const shown = presets()
    .map((info) => ({ id: info.id, derivation: preset(info.id)?.derivation }))
    .filter(({ derivation }) => derivation?.base);
  assert.deepEqual(shown.map(({ id }) => id).sort(), [
    "across-the-board-rate-cut-5pp",
    "middle-class-rate-cut-2pp",
    "top-rate-39-6",
    "top-rate-45",
  ]);
  for (const { id, derivation } of shown) {
    const { base } = derivation!;
    assert.ok(Math.abs((base!.points / 100) * base!.income_billions - base!.amount_billions) < 1e-6, id);
    const step = workingSteps(derivation, paramsById).find((s) => s.id === "static")!;
    assert.ok(step.note.includes(rateBaseNote(base!)), id);
    assert.doesNotMatch(step.note, /does not yet show/, id);
  }
});

test("a policy with no revenue side shows its deficit figure, never a zero static revenue", () => {
  const spending: Derivation = {
    schema: "fiscal-policy-calculator/derivation/v1",
    module: "other",
    years: [],
    totals: {
      static_revenue: 0.0,
      behavioral_offset: 0.0,
      outlays: 6.958884615384616,
      conventional_deficit: 6.958884615384616,
      revenue_feedback: 0.6604734649414572,
      interest_on_existing_debt: 0.25,
      debt_service: 1.5309546153846156,
      dynamic_deficit: 8.079365765827774,
    },
    checks: {
      conventional_identity: true,
      dynamic_identity: true,
    },
    behavior: null,
    parameters: ["output_in_two_years", "normal_rate_from_debt", "revenue_per_dollar_output"],
  };

  const steps = workingSteps(spending, paramsById);
  assert.deepEqual(
    steps.map((s) => s.id),
    ["conventional", "dynamic"],
  );

  const convStep = steps[0];
  assert.equal(convStep.title, "Spending");
  assert.equal(convStep.note, "This policy changes spending, so there is no revenue or behavioral step.");
  assert.equal(convStep.broken_down, true);
  assert.equal(convStep.terms.length, 1);
  assert.equal(convStep.terms[0].label, "Outlays");
  assert.ok(Math.abs(convStep.terms[0].value - convStep.result!) <= 0.05);
  assert.equal(convStep.resultDirection, "adds to the deficit");

  // A module that reports one deficit figure (no revenue side, no outlays, identity not checkable).
  const direct = workingSteps(
    { ...spending, totals: { ...spending.totals, outlays: null }, checks: { conventional_identity: false, dynamic_identity: true } },
    paramsById,
  );
  assert.deepEqual(
    direct.map((s) => s.id),
    ["conventional", "dynamic"],
  );
  assert.equal(direct[0].title, "Conventional");
  assert.equal(direct[0].broken_down, false);
  assert.match(direct[0].note, /reports this proposal's effect on the deficit as one figure/);
  assert.doesNotMatch(JSON.stringify(direct), /Static revenue/);

  const dynStep = steps.find((s) => s.id === "dynamic")!;
  const dynSum = dynStep.terms.reduce((acc, t) => acc + t.value, 0);
  assert.ok(Math.abs(dynSum - dynStep.result!) <= 0.05);
  assert.equal(dynStep.resultDirection, "adds to the deficit");
});

test("module with its own non-zero behavioral offset marks step as not broken out yet", () => {
  const corporate: Derivation = {
    schema: "fiscal-policy-calculator/derivation/v1",
    module: "corporate",
    years: [],
    totals: {
      static_revenue: 1248.47,
      behavioral_offset: 279.66,
      outlays: null,
      conventional_deficit: -968.81,
      revenue_feedback: -248.77,
      interest_on_existing_debt: -71.4,
      debt_service: -203.66,
      dynamic_deficit: -995.1,
    },
    checks: {
      conventional_identity: true,
      dynamic_identity: true,
    },
    behavior: null,
    parameters: [
      "corporate_base_per_receipt_dollar",
      "corporate_credit_factor",
      "corp_profit_shifting_semi_elasticity",
      "corp_estimated_payment_same_fy",
      "output_in_two_years",
      "capital_share",
    ],
  };

  const steps = workingSteps(corporate, paramsById);
  const staticStep = steps.find((s) => s.id === "static")!;
  assert.deepEqual(staticStep.parameterIds, [
    "corporate_base_per_receipt_dollar",
    "corporate_credit_factor",
    "corp_estimated_payment_same_fy",
  ]);

  const behaviorStep = steps.find((s) => s.id === "behavior")!;
  assert.equal(behaviorStep.broken_down, false);
  assert.equal(
    behaviorStep.note,
    "This kind of proposal has its own behavioral response, and this page does not yet show how it is worked out.",
  );
  assert.deepEqual(behaviorStep.parameterIds, ["corp_profit_shifting_semi_elasticity"]);
  assert.equal(behaviorStep.resultDirection, "adds to the deficit");
});

test("failed identity checks drop only the failing step's arithmetic", () => {
  const badConv: Derivation = {
    ...TOP_RATE_DERIVATION,
    checks: { conventional_identity: false, dynamic_identity: true },
  };
  assert.deepEqual(
    workingSteps(badConv, paramsById).map((s) => s.id),
    ["static", "behavior", "dynamic"],
  );

  const badDyn: Derivation = {
    ...TOP_RATE_DERIVATION,
    checks: { conventional_identity: true, dynamic_identity: false },
  };
  assert.deepEqual(
    workingSteps(badDyn, paramsById).map((s) => s.id),
    ["static", "behavior", "conventional"],
  );
});

test("the sentence above the steps says which way each one counts", () => {
  const four = workingIntro(workingSteps(TOP_RATE_DERIVATION, paramsById));
  assert.match(four, /The first two count revenue, where a plus sign means more of it/);
  assert.match(four, /The ones after them count the deficit, where a plus sign adds to it/);
  for (const info of presets()) {
    const steps = workingSteps(preset(info.id)?.derivation, paramsById);
    const revenue = steps.filter((step) => step.id === "static" || step.id === "behavior").length;
    assert.ok(revenue === 0 || revenue === 2, info.id);
    assert.equal(/count revenue/.test(workingIntro(steps)), revenue === 2, info.id);
  }
});

test("missing derivation returns no steps, including for committed presets without the key", () => {
  assert.deepEqual(workingSteps(undefined, paramsById), []);
  assert.deepEqual(workingSteps(null, paramsById), []);

  const file = preset("top-rate-39-6");
  assert.ok(file);
  if (!file.derivation) {
    assert.deepEqual(workingSteps(file.derivation, paramsById), []);
  } else {
    const liveSteps = workingSteps(file.derivation, paramsById);
    assert.equal(liveSteps.length, 4);
    for (const step of liveSteps) {
      assert.ok(step.result !== null, step.id);
      const sum = step.terms.reduce((acc, term) => acc + term.value, 0);
      assert.ok(Math.abs(sum - step.result) <= 0.05, step.id);
    }
  }
});

test("working copy follows US spelling and uses no em-dashes", () => {
  const steps = workingSteps(TOP_RATE_DERIVATION, paramsById);
  const allText = [
    workingIntro(steps),
    workingIntro([]),
    ...steps.flatMap((s) => [
      s.title,
      s.note,
      s.formula ?? "",
      s.equation ?? "",
      s.resultDirection ?? "",
    ]),
  ].join(" ");
  assert.doesNotMatch(allText, /—/);
  assert.doesNotMatch(allText, /\bbehaviour|\bmodelled|\blabour/i);
});

test("every parameter in the registry is filed under a step, so a new one cannot go missing from the panel", () => {
  for (const param of parameters()) {
    assert.ok(stepOfParameter(param.id), `${param.id} is in the registry but under no step in web/lib/working.ts`);
  }
});

test("a surtax's response is shown in its three parts, which add up to it", () => {
  for (const id of ["millionaires-surtax-act", "millionaire-surtax-5pp", "medicare-surcharge-2pp"]) {
    const derivation = preset(id)!.derivation!;
    const behavior = derivation.behavior!;
    assert.ok(behavior.kind === "surtax", id);
    const parts = behavior.lost_on_gains + behavior.lost_on_other_income - behavior.from_early_sales;
    assert.ok(Math.abs(parts - derivation.totals.behavioral_offset) < 0.01, id);

    const response = workingSteps(derivation, paramsById).find((step) => step.id === "behavior")!;
    assert.equal(response.broken_down, true);
    assert.match(response.note, /^People sell less when a sale is taxed more, which loses \$/);
    assert.match(response.note, /Some sell in the year before the surtax starts/);
    assert.equal(response.note.match(/ \$[\d,.]+B/g)?.length, 3, response.note);
    assert.ok(response.parameterIds.includes("eti") && response.parameterIds.includes("cg_elasticity_persistent"));
  }
});

test("a cut in a surtax brings money back on gains and on other income, and people wait for it", () => {
  const derivation = preset("millionaire-surtax-5pp")!.derivation!;
  const behavior = derivation.behavior!;
  assert.ok(behavior.kind === "surtax");
  const cut: Derivation = {
    ...derivation,
    totals: {
      ...derivation.totals,
      static_revenue: -derivation.totals.static_revenue,
      behavioral_offset: -derivation.totals.behavioral_offset,
    },
    behavior: {
      kind: "surtax",
      lost_on_gains: -behavior.lost_on_gains,
      lost_on_other_income: -behavior.lost_on_other_income,
      from_early_sales: -behavior.from_early_sales,
    },
  };
  const note = workingSteps(cut, paramsById).find((step) => step.id === "behavior")!.note;
  assert.match(note, /^People sell more when a sale is taxed less, which brings back \$[\d,.]+B\. /);
  assert.match(note, /Some wait for the lower rate, and the tax they don't pay in the year before costs \$[\d,.]+B\.$/);
  assert.doesNotMatch(note, /[-+]\$/);
});

test("a tariff's response is shown in its two parts, which add up to it", () => {
  for (const [id, lead] of [
    ["tariffs-end-metals", "These tariffs bring in less than their rates suggest, so ending them costs less too."],
    ["tariff-all-imports-2pt", "A tariff brings in less than its rate suggests."],
  ]) {
    const derivation = preset(id)!.derivation!;
    const behavior = derivation.behavior!;
    assert.ok(behavior.kind === "tariff");
    const parts = behavior.lost_to_response + behavior.lost_in_other_taxes;
    assert.ok(Math.abs(parts - derivation.totals.behavioral_offset) < 0.01, id);

    const steps = workingSteps(derivation, paramsById);
    const response = steps.find((step) => step.id === "behavior")!;
    assert.equal(response.broken_down, true);
    assert.ok(response.note.startsWith(lead), response.note);
    // Two amounts without a sign: each one shrinks what the tariff brings in.
    assert.equal(response.note.match(/ \$[\d,.]+B/g)?.length, 2, response.note);
    assert.match(steps.find((step) => step.id === "static")!.note, /^The duty at the tariff's rates/);
  }
});

test("the response to ending the mortgage deduction is one share of the static amount, with its study", () => {
  const derivation = preset("mortgage-deduction-eliminate")!.derivation!;
  const behavior = derivation.behavior!;
  assert.ok(behavior.kind === "mortgage_paid_down");
  const { static_revenue: before, behavioral_offset: lost } = derivation.totals;
  assert.ok(Math.abs(lost - behavior.share * before) < 0.01);

  const response = workingSteps(derivation, paramsById).find((step) => step.id === "behavior")!;
  assert.equal(response.broken_down, true);
  assert.match(response.note, /takes 14\.5% off the static amount\.$/);
  assert.deepEqual(response.parameterIds, ["mortgage_paid_down"]);
  assert.match(paramsById.mortgage_paid_down.source, /^Poterba and Sinai/);
});

test("ending the deduction for state and local taxes has no response of its own", () => {
  const derivation = preset("salt-deduction-eliminate")!.derivation!;
  assert.equal(derivation.behavior, null);
  assert.equal(derivation.totals.behavioral_offset, 0);
});

test("the response to a buyback tax is shown in its three parts, which add up to it", () => {
  const derivation = preset("stock-buyback-tax-4pct")!.derivation!;
  const behavior = derivation.behavior!;
  assert.ok(behavior.kind === "buybacks");
  const parts = behavior.lost_to_fewer_buybacks + behavior.lost_in_other_taxes - behavior.from_dividends;
  assert.ok(Math.abs(parts - derivation.totals.behavioral_offset) < 0.01);

  const steps = workingSteps(derivation, paramsById);
  const response = steps.find((step) => step.id === "behavior")!;
  assert.equal(response.broken_down, true);
  assert.equal(response.note.match(/ \$[\d,.]+B/g)?.length, 3, response.note);
  assert.ok(response.parameterIds.includes("buyback_fewer_per_point"));
  assert.match(steps.find((step) => step.id === "static")!.note, /^CBO projects what today's 1% tax brings in\./);
});
