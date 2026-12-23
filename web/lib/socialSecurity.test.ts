import assert from "node:assert/strict";
import { test } from "node:test";
import { socialSecurity } from "./data";
import { orderIds, packageSolvency, project, selectOption, solvencySlice } from "./socialSecurity";

const data = socialSecurity();

test("the TypeScript ledger matches the Python ledger for current law and every option alone", () => {
  assert.equal(data.checks.length, data.provisions.length + 1);
  for (const check of data.checks) {
    const got = project(data, check.provision_ids);
    const id = check.provision_ids.join(",") || "current law";
    assert.equal(got.depletionYear, check.depletion_year, id);
    if (check.payable_at_depletion === null) assert.equal(got.payableAtDepletion, null, id);
    else assert.ok(Math.abs(got.payableAtDepletion! - check.payable_at_depletion) < 1e-9, id);
    assert.ok(Math.abs(got.computedActuarialBalance - check.computed_actuarial_balance) < 1e-9, id);
    assert.ok(Math.abs(got.changeInActuarialBalance - check.change_in_actuarial_balance) < 1e-9, id);
    assert.equal(got.trustFundRatio.length, check.trust_fund_ratio.length, id);
    got.trustFundRatio.forEach((r, i) => assert.ok(Math.abs(r - check.trust_fund_ratio[i]) < 1e-6, `${id} ${i}`));
  }
});

test("current law lands on the Trustees' published figures", () => {
  const law = project(data);
  assert.equal(law.depletionYear, data.trustees.oasdi_depletion_year);
  assert.equal(Math.round(law.payableAtDepletion! * 100), data.trustees.oasdi_payable_pct);
  assert.equal(law.shareClosed, 0);
});

test("a second setting of the same lever replaces the first", () => {
  const grouped = data.provisions.filter((p) => p.exclusive_group === data.provisions[0].exclusive_group);
  assert.ok(grouped.length >= 2);
  let sel = selectOption(data, [], grouped[0].provision_id);
  sel = selectOption(data, sel, grouped[1].provision_id);
  assert.deepEqual(sel, [grouped[1].provision_id]);
  assert.deepEqual(selectOption(data, sel, grouped[1].provision_id), []);
  assert.deepEqual(orderIds(data, ["nope", grouped[1].provision_id, grouped[0].provision_id]), [grouped[0].provision_id]);
});

test("Build's trust fund line is the ledger's answer, on the trimmed data it ships", () => {
  const slice = solvencySlice(data);
  assert.equal(packageSolvency(slice, ["corporate-28pct"]), null);
  const donut = packageSolvency(slice, ["ss-donut-250k", "corporate-28pct"])!;
  assert.match(donut.text, /from 2034 to 2057 and closes 57% of the 75-year shortfall/);
  assert.equal(donut.href, "/social-security?options=E2.5");
  const cola = packageSolvency(slice, ["ss-chained-cpi-cola", "social-security-retirement-age"])!;
  assert.match(cola.text, /running out in 2034 and closes 15%/);
  assert.match(cola.text, /That leaves out raising the retirement age to 70, because .* no matching table for it\./);
  assert.doesNotMatch(donut.text, /leaves out/);
  const age = packageSolvency(slice, ["social-security-retirement-age"])!;
  assert.equal(age.href, null);
  // Two policies on one option count once.
  assert.equal(packageSolvency(slice, ["ss-chained-cpi-cola", "chained-cpi-mandatory"])!.href, "/social-security?options=A3");
});

test("Build's trust fund line names each option it leaves out, and no other", () => {
  const uniform = packageSolvency(data, ["ss-cap-eliminate", "social-security-uniform-benefit"])!;
  assert.match(uniform.text, /leaves out the uniform benefit for new beneficiaries, because/);
  assert.doesNotMatch(uniform.text, /retirement age/);
  const both = packageSolvency(data, ["social-security-retirement-age", "social-security-uniform-benefit"])!;
  assert.match(both.text, /can't say .* no matching table for raising the retirement age to 70 and the uniform benefit for new beneficiaries\.$/);
});

test("every policy the trust fund line reads maps to an option in the menu", () => {
  const ids = new Set(data.provisions.map((p) => p.provision_id));
  for (const provision of Object.values(data.build_provisions)) assert.ok(ids.has(provision), provision);
});
