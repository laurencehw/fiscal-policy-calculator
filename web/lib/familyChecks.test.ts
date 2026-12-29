import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { householdChecks } from "./data";
import { apart, familyGap, familySentences, paid } from "./familyChecks";

const WEB_DIR = path.resolve(import.meta.dirname, "..");

test("the export has the four credits, and each adds up to its rows", () => {
  const file = householdChecks();
  assert.ok(file, "expected site_data/validation/household_checks.json");
  assert.deepEqual(
    file.checks.map((check) => [check.id, check.credit, check.groups, check.rows.length]),
    [
      ["child_credit_of_2021", "The child credit of 2021", "by income", 7],
      ["child_credit_of_2023", "The child credit of 2023", "by how it is paid", 2],
      ["earned_income_credit_of_2023", "The earned income credit of 2023", "by number of children", 4],
      [
        "workers_without_children_of_2021",
        "The earned income credit of 2021 for workers without children",
        "by age",
        3,
      ],
    ],
  );
  for (const check of file.checks) {
    for (const who of ["irs", "here"] as const) {
      const sum = check.rows.reduce((total, row) => total + row[who], 0);
      assert.ok(Math.abs(sum - check[who]) < 1e-4, `${check.id} ${who}`);
    }
    assert.match(check.url, /^https:/);
    assert.ok(check.to_families_that_file_nothing >= 0 && check.to_families_that_file_nothing < check.here / 10, check.id);
  }
});

test("a gap is said in words", () => {
  assert.equal(apart({ irs: 100, here: 103.2 }), "3% above");
  assert.equal(apart({ irs: 100, here: 94.4 }), "6% below");
  assert.equal(apart({ irs: 100, here: 100.3 }), "level with");
  assert.equal(familyGap({ irs: 50, here: 60 }).toFixed(1), "20.0");
  assert.equal(paid(26.147), "$26.1B");
});

test("the sentences under the table are worked out from it", () => {
  const file = householdChecks();
  assert.ok(file);
  assert.deepEqual(familySentences(file), [
    "The child credit of 2021 comes out 2% above the IRS, and every group of incomes is within 5% of the IRS's figure.",
    "The child credit of 2023 comes out 3% above the IRS. The part that is paid out, to families whose tax is too small for all of it, is 6% below the IRS's figure.",
    "The earned income credit of 2023 comes out level with the IRS, because gaps in both directions cancel. It is 5% below the IRS's figure for families with one child, 5% below it for two and 16% above it for three or more. For workers without children, whose number I match, it is 2% below it.",
    "The larger credit that workers without children had in 2021 comes out 7% above the IRS. One reason is unemployment pay. It counts as income and not as earnings, so it lowers this credit, and many more people had it in 2021 than in 2023, the year of the incomes in my file.",
  ]);
});

test("the Methods page has the table, a link to it, and says what it is not", () => {
  const page = fs.readFileSync(path.join(WEB_DIR, "app", "methods", "page.tsx"), "utf8").replace(/\s+/g, " ");
  assert.match(page, /id="family-checks"/);
  assert.match(page, /href: "#family-checks"/);
  assert.match(page, /this is not a blind test, and the gaps enter none of my averages/);
});
