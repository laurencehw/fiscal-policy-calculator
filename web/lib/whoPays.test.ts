import { test } from "node:test";
import assert from "node:assert/strict";
import { preset, presets, views } from "./data";
import type { DistGrouping } from "./types";
import { countsShown, cutoffs, methodText, noTableReason, readingText, totalCaption } from "./whoPays";

const KEYS = ["quintile", "decile", "jct_dollar"] as const;

function quintiles(id: string): { g: DistGrouping; notes: string[] } {
  const dist = views(id)!.distribution;
  assert.ok(dist.available, id);
  return { g: dist.groupings.quintile!, notes: dist.notes ?? [] };
}

test("every table adds up to its own page's score in the year it names", () => {
  let tables = 0;
  for (const info of presets()) {
    const dist = views(info.id)!.distribution;
    if (!dist.available) continue;
    for (const key of KEYS) {
      const g = dist.groupings[key];
      assert.ok(g, `${info.id}: ${key}`);
      tables += 1;
      const year = preset(info.id)!.conventional.year_by_year.find((row) => row.year === g.year);
      assert.ok(year, `${info.id}: FY${g.year} is not in the score's window`);
      assert.equal(g.scaled_to_score, true, `${info.id}: ${key}`);
      // revenue_effect is before any behavioral response; positive means more tax.
      assert.ok(
        Math.abs(g.total_tax_change_billions - year.revenue_effect) < 0.01,
        `${info.id} ${key}: table ${g.total_tax_change_billions}, score ${year.revenue_effect}`,
      );
      // Returns times the average is the dollars, group by group.
      const summed = g.groups.reduce((sum, row) => sum + (row.returns_millions * row.avg_tax_change) / 1000, 0);
      assert.ok(Math.abs(summed - g.total_tax_change_billions) < 0.01, `${info.id} ${key}: groups add to ${summed}`);
    }
  }
  assert.ok(tables >= 60, String(tables));
});

test("no two proposals share a table", () => {
  const seen = new Map<string, string>();
  for (const info of presets()) {
    const dist = views(info.id)!.distribution;
    if (!dist.available) continue;
    const averages = dist.groupings.quintile!.groups.map((row) => row.avg_tax_change.toFixed(2)).join(" ");
    assert.equal(seen.get(averages), undefined, `${info.id} has the table of ${seen.get(averages)}`);
    seen.set(averages, info.id);
  }
});

test("the caption says which year the total is for, and why that one", () => {
  assert.equal(
    totalCaption(quintiles("millionaire-surtax-5pp").g),
    "This total is the score's estimate for FY2026, the first year the proposal applies, before any change in behavior. " +
      "Shares are of that one year, not of the ten-year figure.",
  );
  assert.match(totalCaption(quintiles("corporate-28pct").g), /for FY2027, the proposal's first full year,/);
  assert.match(totalCaption(quintiles("ss-payroll-rate-13-4").g), /for FY2035, when the phase-in has gone furthest,/);
});

test("a table that could not be scaled says why and claims nothing about the score", () => {
  const { g } = quintiles("millionaire-surtax-5pp");
  const raw = { ...g, scaled_to_score: false };
  assert.match(totalCaption(raw), /not scaled to the score, because the score does not move the same way\. Its dollars are at 2023 incomes/);
  const mixed = { ...raw, groups: raw.groups.map((row, i) => ({ ...row, share_of_total: i === 0 ? -0.2 : 0.3 })) };
  assert.match(totalCaption(mixed), /because some groups pay more while others pay less\./);
  assert.doesNotMatch(methodText(raw), /I scale every group/);
  // A payload from before December 2026 carries none of the new fields.
  const { year_basis: _basis, income_year: _income, scaled_to_score: _scaled, own_total_billions: _own, ...old } = g;
  assert.equal(totalCaption(old), "Shares are of this table's own one-year total, not of the ten-year figure.");
  assert.doesNotMatch(methodText(old), /undefined|NaN/);
});

test("the method text gives the calculation's own total beside the scaled one", () => {
  const surtax = quintiles("millionaire-surtax-5pp");
  assert.equal(
    methodText(surtax.g, surtax.notes),
    "The split comes from a separate calculation on a file of 2023 tax returns, built from Census survey data and adjusted to match IRS totals. " +
      "On its own, at 2023 incomes, that calculation gives +$80.4B. I scale every group by the same factor so the table adds up to the score. " +
      "The added rate also applies to capital gains and dividends above the threshold.",
  );
  // A method that only shares out a given total has no total of its own to report.
  const corp = quintiles("corporate-28pct");
  const text = methodText(corp.g, corp.notes);
  assert.match(text, /^This table is approximate\. It splits the total across IRS income classes for 2022/);
  assert.match(text, /owners of capital bear three-quarters of the corporate tax/);
  assert.doesNotMatch(text, /On its own/);
  assert.match(text, /does not count how many returns pay more, so I do not show that column\.$/);
});

test("both SALT pages name the two laws they compare, and show no count of returns", () => {
  const repeal = quintiles("salt-cap-repeal");
  assert.match(methodText(repeal.g, repeal.notes), /compares no cap with a 2026 cap of \$40,400/);
  assert.equal(countsShown(repeal.g), false);
  const raised = quintiles("salt-cap-40k-permanent");
  assert.match(methodText(raised.g, raised.notes), /compares a 2030 cap of \$42,040 .* with a 2030 cap of \$10,000/);
  assert.equal(countsShown(raised.g), false);
  // The reason is given once, by the engine's own note.
  assert.equal(methodText(repeal.g, repeal.notes).match(/I do not show/g)?.length, 1);
});

test("the reading text gives the cutoffs with their dollar year and says who the average counts", () => {
  const { g } = quintiles("top-rate-45");
  assert.match(
    readingText(g, "quintile"),
    /^Each group holds a fifth of tax returns, ranked by adjusted gross income, with cutoffs at \$\d+K, \$\d+K, \$\d+K and \$\d+K in 2023 dollars\. The average counts every return in the group/,
  );
  const brackets = views("top-rate-45")!.distribution.groupings.jct_dollar!;
  assert.match(readingText(brackets, "jct_dollar"), /^Groups are fixed ranges of adjusted gross income in 2023 dollars/);
  assert.equal(cutoffs({ groups: [0, 20_000, 1_500_000].map((floor) => ({ ...g.groups[0], floor })) }), "$20K and $1.5M");
});

test("a page with no table says why", () => {
  assert.match(noTableReason("not_representable"), /cannot yet split this kind of proposal by income/);
  assert.match(noTableReason("not_a_tax_policy"), /spending or sector policy/);
  assert.equal(noTableReason(undefined), "There is no table by income group for this policy.");
});
