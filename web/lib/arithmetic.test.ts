import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { preset, presets, socialSecurity } from "./data";
import { project } from "./socialSecurity";
import {
  formatLedgerEquation,
  formatMacroIdentity,
  ledgerStep,
  MACRO_IDENTITY_TOLERANCE,
  macroSteps,
} from "./arithmetic";
import type { Derivation } from "./types";

const WEB_DIR = fileURLToPath(new URL("..", import.meta.url));

test("macroSteps identity holds for first and last years of corporate-28pct and top-rate-39-6", () => {
  const corp = preset("corporate-28pct");
  assert.ok(corp && corp.derivation, "expected corporate-28pct derivation");
  const corpSteps = macroSteps(corp.derivation);
  assert.ok(corpSteps);
  assert.equal(corpSteps.first.year, 2026);
  assert.equal(corpSteps.last.year, 2035);
  assert.equal(corpSteps.rows.length, 2);
  assert.equal(corpSteps.identityHolds, true);
  assert.match(corpSteps.capitalNote ?? "", /^A change in the corporate rate/);
  for (const row of corpSteps.rows) {
    assert.equal(row.identityHolds, true, `FY${row.year}`);
    assert.deepEqual(row.lines.map((line) => line.key), ["feedback", "existing", "added"], `FY${row.year}`);
    const sum = row.lines.reduce((total, line) => total + line.value, row.conventionalDeficit);
    assert.ok(Math.abs(sum - row.dynamicDeficit) <= MACRO_IDENTITY_TOLERANCE, `FY${row.year}`);
  }
  assert.equal(formatMacroIdentity(corpSteps.first), "FY2026: -$58.4B + $4.8B - $1.1B - $0.8B = -$55.5B");
  assert.equal(formatMacroIdentity(corpSteps.last), "FY2035: -$105.8B + $20.5B - $12.2B - $36.3B = -$133.8B");

  const top = preset("top-rate-39-6");
  assert.ok(top && top.derivation, "expected top-rate-39-6 derivation");
  const topSteps = macroSteps(top.derivation);
  assert.ok(topSteps);
  assert.equal(topSteps.first.year, 2026);
  assert.equal(topSteps.last.year, 2035);
  assert.equal(topSteps.rows.length, 2);
  assert.equal(topSteps.identityHolds, true);
  assert.equal(topSteps.capitalNote, null);
  for (const row of topSteps.rows) {
    assert.equal(row.identityHolds, true, `FY${row.year}`);
    const sum = row.lines.reduce((total, line) => total + line.value, row.conventionalDeficit);
    assert.ok(Math.abs(sum - row.dynamicDeficit) <= MACRO_IDENTITY_TOLERANCE, `FY${row.year}`);
  }
  assert.equal(formatMacroIdentity(topSteps.first), "FY2026: -$29.9B + $2.6B - $0.8B - $0.4B = -$28.5B");
  assert.equal(formatMacroIdentity(topSteps.last), "FY2035: -$62.5B + $3.7B - $11.3B - $22.3B = -$92.4B");

  // CBO's estimate for tariffs gives revenue feedback and interest on existing debt as one amount.
  const tariff = macroSteps(preset("tariff-universal-10pct")!.derivation);
  assert.ok(tariff);
  assert.deepEqual(tariff.last.lines.map((line) => line.key), ["feedback", "added"]);
  assert.equal(formatMacroIdentity(tariff.last), "FY2035: -$260.6B + $55.0B - $91.6B = -$297.1B");
});

test("macroSteps returns null when derivation or dynamic fields are missing", () => {
  assert.equal(macroSteps(null), null);
  assert.equal(macroSteps(undefined), null);

  for (const info of presets()) {
    const file = preset(info.id);
    if (!file || !file.derivation) {
      assert.equal(macroSteps(file?.derivation), null, info.id);
      continue;
    }
    const years = file.derivation.years;
    const first = years[0];
    const last = years[years.length - 1];
    const missingDyn =
      !first ||
      !last ||
      first.revenue_feedback === null ||
      first.debt_service === null ||
      first.dynamic_deficit === null ||
      last.revenue_feedback === null ||
      last.debt_service === null ||
      last.dynamic_deficit === null;
    if (missingDyn) {
      assert.equal(macroSteps(file.derivation), null, info.id);
    }
  }

  const withoutDynamic: Derivation = {
    schema: "fiscal-policy-calculator/derivation/v1",
    module: "other",
    years: [
      {
        year: 2026,
        static_revenue: 10,
        behavioral_offset: 2,
        outlays: null,
        conventional_deficit: -8,
        revenue_feedback: null,
        interest_on_existing_debt: null,
        debt_service: null,
        dynamic_deficit: null,
      },
    ],
    totals: {
      static_revenue: 10,
      behavioral_offset: 2,
      outlays: null,
      conventional_deficit: -8,
      revenue_feedback: null,
      interest_on_existing_debt: null,
      debt_service: null,
      dynamic_deficit: null,
    },
    checks: {
      conventional_identity: true,
      dynamic_identity: false,
    },
    behavior: null,
    parameters: [],
  };
  assert.equal(macroSteps(withoutDynamic), null);
  assert.equal(macroSteps({ ...withoutDynamic, years: [] }), null);
});

test("ledgerStep matches project() reserves for current law and selected provisions", () => {
  const data = socialSecurity();

  const law = project(data);
  assert.ok(law.depletionYear !== null);
  const lawDepIdx = law.years.indexOf(law.depletionYear);
  const lawDep = ledgerStep(data, [], law.depletionYear);
  assert.ok(lawDep);
  assert.equal(lawDep.year, law.depletionYear);
  assert.equal(lawDep.matchesProjection, true);
  assert.ok(Math.abs(lawDep.reserveStart - law.reservesEnd[lawDepIdx - 1]) < 1e-9);
  assert.ok(Math.abs(lawDep.reserveEnd - law.reservesEnd[lawDepIdx]) < 1e-9);
  assert.ok(Math.abs(lawDep.computedReserveEnd - law.reservesEnd[lawDepIdx]) < 1e-9);
  assert.ok(Math.abs(lawDep.incomeRate - law.incomeRate[lawDepIdx]) < 1e-9);
  assert.ok(Math.abs(lawDep.costRate - law.costRate[lawDepIdx]) < 1e-9);
  assert.ok(Math.abs(lawDep.reserveStart + lawDep.cashBalance + lawDep.interestTerm - lawDep.reserveEnd) < 1e-9);
  assert.ok(lawDep.reserveStart > 0 && lawDep.reserveEnd < 0);
  assert.ok(formatLedgerEquation(lawDep).includes("= -"));

  const lawFirst = ledgerStep(data, [], data.first_year);
  assert.ok(lawFirst);
  assert.equal(lawFirst.reserveStart, data.reserves_end_2025);
  assert.ok(Math.abs(lawFirst.reserveEnd - law.reservesEnd[0]) < 1e-9);
  assert.equal(ledgerStep(data, [], data.first_year - 10), null);

  const selected = ["A2", "E2.1"];
  const plan = project(data, selected);
  const planYear = plan.depletionYear ?? plan.years[plan.years.length - 1];
  const planIdx = plan.years.indexOf(planYear);
  const planStep = ledgerStep(data, selected, planYear);
  assert.ok(planStep);
  assert.equal(planStep.year, planYear);
  assert.equal(planStep.matchesProjection, true);
  assert.ok(Math.abs(planStep.reserveEnd - plan.reservesEnd[planIdx]) < 1e-9);
  assert.ok(
    Math.abs(planStep.reserveStart - (planIdx === 0 ? data.reserves_end_2025 : plan.reservesEnd[planIdx - 1])) < 1e-9,
  );
  const baseRow = data.baseline.find((r) => r.year === planYear);
  const a2 = data.provisions.find((p) => p.provision_id === "A2");
  const e21 = data.provisions.find((p) => p.provision_id === "E2.1");
  assert.ok(baseRow && a2 && e21);
  assert.ok(
    Math.abs(planStep.costRate - (baseRow.cost_rate + a2.change_cost_rate[planIdx] + e21.change_cost_rate[planIdx])) <
      1e-9,
  );
  assert.ok(
    Math.abs(
      planStep.incomeRate - (baseRow.income_rate + a2.change_income_rate[planIdx] + e21.change_income_rate[planIdx]),
    ) < 1e-9,
  );

  const single = project(data, ["E2.1"]);
  assert.ok(single.depletionYear !== null);
  const singleIdx = single.years.indexOf(single.depletionYear);
  const singleStep = ledgerStep(data, ["E2.1"], single.depletionYear);
  assert.ok(singleStep);
  assert.equal(singleStep.matchesProjection, true);
  assert.ok(Math.abs(singleStep.reserveEnd - single.reservesEnd[singleIdx]) < 1e-9);
  assert.ok(singleStep.reserveStart > 0 && singleStep.reserveEnd < 0);
});

test("drawer component and helper sources contain no dollar sign followed by a digit", () => {
  const files = [
    "components/EconomicEffects.tsx",
    "components/SocialSecurity.tsx",
    "lib/arithmetic.ts",
  ];
  for (const rel of files) {
    const source = fs.readFileSync(path.join(WEB_DIR, rel), "utf8");
    assert.doesNotMatch(source, /\$\d/, `${rel} contains "$" followed by a digit`);
  }
});
