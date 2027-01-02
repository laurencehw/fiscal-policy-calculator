import { test } from "node:test";
import assert from "node:assert/strict";
import { evidence, preset, presets, views } from "./data";
import type { DistGrouping } from "./types";
import {
  countsShown,
  cutoffs,
  groupsTogether,
  hasTable,
  methodText,
  noTableReason,
  publishers,
  readingText,
  shareOrNone,
  totalCaption,
  unitWords,
} from "./whoPays";

const KEYS = ["quintile", "decile", "jct_dollar"] as const;

/** A page's table by fifths, or by income range where its source prints no fifths. */
function table(id: string): { g: DistGrouping; notes: string[] } {
  const dist = views(id)!.distribution;
  assert.ok(dist.available, id);
  return { g: (dist.groupings.quintile ?? dist.groupings.jct_dollar)!, notes: dist.notes ?? [] };
}

test("every table adds up to its own page's score in the year it names", () => {
  let tables = 0;
  for (const info of presets()) {
    const dist = views(info.id)!.distribution;
    if (!dist.available) continue;
    for (const key of KEYS) {
      const g = dist.groupings[key];
      // A published table is shown only in the groups its source prints.
      if (!g) {
        assert.ok(dist.sources, `${info.id}: ${key}`);
        continue;
      }
      tables += 1;
      const year = preset(info.id)!.conventional.year_by_year.find((row) => row.year === g.year);
      assert.ok(year, `${info.id}: FY${g.year} is not in the score's window`);
      assert.equal(g.scaled_to_score, true, `${info.id}: ${key}`);
      // revenue_effect is before any behavioral response; positive means more tax.
      const both = `${info.id} ${key}: table ${g.total_tax_change_billions}, score ${year.revenue_effect}`;
      if (g.tax_year) {
        // This score is worked out by tax year and its table is for a whole one, the first. The page's
        // fiscal year has the part of it that arrives by then. tests/test_who_pays_tables.py compares
        // the table with the tax year itself.
        assert.ok(preset(info.id)!.derivation?.tax_years, `${info.id}: no tax years behind the score`);
        const arrived = year.revenue_effect / g.total_tax_change_billions;
        assert.ok(arrived > 0 && arrived < 1, both);
      } else {
        assert.ok(Math.abs(g.total_tax_change_billions - year.revenue_effect) < 0.01, both);
      }
      // Returns times the average is the dollars, group by group.
      const summed = g.groups.reduce((sum, row) => sum + (row.returns_millions * row.avg_tax_change) / 1000, 0);
      // The Treasury prints rounded counts and averages, and its total includes
      // families with negative income, who are in no group.
      const slack = g.unit === "family" ? 0.004 * Math.abs(g.total_tax_change_billions) : 0.01;
      assert.ok(Math.abs(summed - g.total_tax_change_billions) < slack, `${info.id} ${key}: groups add to ${summed}`);
    }
  }
  assert.ok(tables >= 60, String(tables));
});

test("no two proposals share a table", () => {
  const seen = new Map<string, string>();
  for (const info of presets()) {
    const dist = views(info.id)!.distribution;
    if (!dist.available) continue;
    const averages = table(info.id).g.groups.map((row) => row.avg_tax_change.toFixed(2)).join(" ");
    assert.equal(seen.get(averages), undefined, `${info.id} has the table of ${seen.get(averages)}`);
    seen.set(averages, info.id);
  }
});

test("the caption says which year the total is for, and why that one", () => {
  assert.equal(
    totalCaption(table("millionaire-surtax-5pp").g),
    "This total is the score's estimate for tax year 2026, the first year the proposal applies, before any change in behavior. " +
      "Part of that money reaches the Treasury in the next fiscal year. " +
      "Shares are of that one year, not of the ten-year figure.",
  );
  assert.match(totalCaption(table("corporate-28pct").g), /for FY2027, the proposal's first full year,/);
  assert.match(totalCaption(table("ss-payroll-rate-13-4").g), /for tax year 2035, when the phase-in has gone furthest,/);
});

test("a table that could not be scaled says why and claims nothing about the score", () => {
  const { g } = table("millionaire-surtax-5pp");
  const raw = { ...g, scaled_to_score: false };
  assert.match(totalCaption(raw), /not scaled to the score, because the score does not move the same way\. Its dollars are at 2026 incomes/);
  const mixed = { ...raw, groups: raw.groups.map((row, i) => ({ ...row, share_of_total: i === 0 ? -0.2 : 0.3 })) };
  assert.match(totalCaption(mixed), /because some groups pay more while others pay less\./);
  assert.doesNotMatch(methodText(raw), /I scale every group/);
  // A payload from before December 2026 carries none of the new fields.
  const { year_basis: _basis, income_year: _income, scaled_to_score: _scaled, own_total_billions: _own, ...old } = g;
  assert.equal(totalCaption(old), "Shares are of this table's own one-year total, not of the ten-year figure.");
  assert.doesNotMatch(methodText(old), /undefined|NaN|I raise their incomes/);
});

test("the method text gives the calculation's own total beside the scaled one", () => {
  const surtax = table("millionaire-surtax-5pp");
  assert.equal(
    methodText(surtax.g, surtax.notes),
    "The split comes from a separate calculation on a file of families, built from Census survey data for 2023 and adjusted to match IRS totals. " +
      "It includes families who file no tax return. " +
      "I raise their incomes to 2026 with the Congressional Budget Office's projection and use the tax law of 2026. " +
      "On its own, that calculation gives +$111.5B. I scale every group by the same factor so the table adds up to the score. " +
      "The threshold rises with incomes, as in the score, and is about $1,191,000 in 2026. " +
      "The added rate also applies to capital gains and dividends above the threshold.",
  );
  // A page that begins later has the incomes and the law of its own first year.
  const kept = table("salt-cap-40k-permanent");
  assert.match(methodText(kept.g, kept.notes), /I raise their incomes to 2030 .* and use the tax law of 2030\./);
  const limit = table("charitable-deduction-cap");
  assert.match(methodText(limit.g, limit.notes), /On its own, that calculation gives \+\$8\.6B\. .* saves today above 28 cents\./);
  // A method that only shares out a given total has no total of its own to report. No page has one
  // since January 2027, and the package can still give one.
  const shared = { ...limit.g, engine: "synthetic" as const, income_year: 2022, own_total_billions: null, counts_measured: false };
  const text = methodText(shared, []);
  assert.match(text, /^This table is approximate\. It splits the total across IRS income classes for 2022/);
  assert.doesNotMatch(text, /On its own/);
  assert.match(text, /does not count how many returns pay more, so I do not show that column\.$/);
});

test("a published table says whose it is, what its groups are, and links to it", () => {
  const published = presets().filter((info) => views(info.id)!.distribution.groupings?.quintile?.engine === "published"
    || views(info.id)!.distribution.groupings?.jct_dollar?.engine === "published");
  assert.deepEqual(published.map((info) => info.id).sort(), [
    "corporate-15pct",
    "corporate-28pct",
    "tcja-extension-no-salt-cap",
    "tcja-full-extension",
  ]);
  for (const { id } of published) {
    const dist = views(id)!.distribution;
    const { g, notes } = table(id);
    const method = methodText(g, notes);
    assert.match(method, /I did not calculate (it|either)\b/, id);
    assert.doesNotMatch(method, /file of \d{4} tax returns|This table is approximate/, id);
    assert.ok(readingText(g, "quintile").startsWith(g.reading!), id);
    assert.match(readingText(g, "quintile"), /A plus sign means the group pays more tax\.$/, id);
    assert.equal(countsShown(g), false, id);
    assert.ok(dist.sources!.length > 0, id);
    for (const source of dist.sources!) assert.match(source.url, /^https:\/\//, id);
  }
  assert.equal(unitWords(table("tcja-full-extension").g).many, "Families");
  assert.equal(unitWords(table("corporate-28pct").g).many, "Tax returns");
  assert.equal(publishers(views("corporate-28pct")!.distribution.sources), "the Joint Committee on Taxation");
  assert.equal(
    publishers(views("tcja-extension-no-salt-cap")!.distribution.sources),
    "the U.S. Treasury and the Joint Committee on Taxation",
  );
});

test("a score that adds up families is its own table", () => {
  const { g, notes } = table("ctc-expansion-2021");
  assert.equal(g.engine, "score");
  assert.equal(unitWords(g).many, "Families");
  assert.equal(countsShown(g), true);
  const method = methodText(g, notes);
  assert.match(method, /^The score adds up families one by one, so this table is the score itself, split by income\. /);
  assert.match(method, /today's child credit, which is \$2,200 a child in 2026\./);
  assert.doesNotMatch(method, /approximate|I scale|tax returns, built/);
  assert.equal(
    readingText(g, "quintile"),
    `Each group holds a fifth of families, ranked by adjusted gross income, with cutoffs at ${cutoffs(g)} in 2026 dollars. ` +
      "The average counts every family in the group, including those whose tax does not change. " +
      "A plus sign means the group pays more tax.",
  );
  assert.match(cutoffs(g), /^\$\d+K, \$\d+K, \$\d+K and \$\d+K$/);
});

test("a bill that is scored on families and on tax returns says which part is which", () => {
  const { g, notes } = table("keep-your-pay-act");
  assert.equal(g.engine, "score");
  const method = methodText(g, notes);
  assert.match(method, /^The score works out the two credits family by family, and the larger deduction and the higher rates on tax returns\. /);
  assert.match(method, / This table adds up to it\. /);
  assert.doesNotMatch(method, /adds up families one by one|this table is the score itself/);
});

test("the full extension's top tenth gets the Treasury's share of the tax cut", () => {
  const top = views("tcja-full-extension")!.distribution.groupings.decile!.groups.at(-1)!;
  assert.equal((100 * top.share_of_total).toFixed(1), "59.5");
  const brackets = views("corporate-28pct")!.distribution.groupings.jct_dollar!.groups;
  assert.equal((100 * brackets.at(-1)!.share_of_total).toFixed(1), "23.1");
});

test("the lowest tenth ends at a low income, and the text says why", () => {
  const { quintile, decile } = views("top-rate-45")!.distribution.groupings;
  assert.match(cutoffs(decile!), /^\$1K, \$\d+K, /);
  const why = / The first cutoff is that low because many families have little or no income that counts for tax\. /;
  assert.match(readingText(decile!, "decile"), why);
  // Incomes grow, so a table for a later year starts higher.
  const later = views("ss-payroll-rate-13-4")!.distribution.groupings.decile!;
  assert.match(cutoffs(later), /^\$3K, \$\d+K, /);
  assert.match(readingText(later, "decile"), why);
  assert.doesNotMatch(readingText(quintile!, "quintile"), /that low/);
  // A table made from the score's own families says it in its notes. Its tenths end where they
  // do on the other pages.
  const own = views("ctc-expansion-2021")!.distribution;
  assert.equal(cutoffs(own.groupings.decile!), cutoffs(decile!));
  assert.doesNotMatch(readingText(own.groupings.decile!, "decile"), /that low/);
  assert.match(methodText(own.groupings.decile!, own.notes), /families have no income that counts for tax/);
});

test("both SALT pages name the two laws they compare, and set their count of families beside the Joint Committee's", () => {
  const repeal = table("salt-cap-repeal");
  assert.match(methodText(repeal.g, repeal.notes), /compares no cap with a 2026 cap of \$40,400/);
  assert.equal(countsShown(repeal.g), true);
  const raised = table("salt-cap-40k-permanent");
  assert.match(methodText(raised.g, raised.notes), /compares a 2030 cap of \$42,040 .* with a 2030 cap of \$10,000/);
  assert.equal(countsShown(raised.g), true);
  // Until 28 December 2026 the file had too many families paying less, and the pages left the count out.
  for (const { g, notes } of [repeal, raised]) {
    assert.match(methodText(g, notes), /has \d+ million families paying less, at 2023 incomes, where the Joint Committee has \d+ million for 2019\./);
    assert.doesNotMatch(methodText(g, notes), /I do not show/);
  }
});

test("the reading text gives the cutoffs with their dollar year and says who the average counts", () => {
  const { g } = table("top-rate-45");
  assert.match(
    readingText(g, "quintile"),
    /^Each group holds a fifth of families, ranked by adjusted gross income, with cutoffs at \$\d+K, \$\d+K, \$\d+K and \$\d+K in 2026 dollars\. The average counts every family in the group/,
  );
  const brackets = views("top-rate-45")!.distribution.groupings.jct_dollar!;
  assert.match(readingText(brackets, "jct_dollar"), /^Groups are fixed ranges of adjusted gross income in 2026 dollars/);
  assert.equal(cutoffs({ groups: [0, 20_000, 1_500_000].map((floor) => ({ ...g.groups[0], floor })) }), "$20K and $1.5M");
});

test("a group with no rate reads n/a, and the reading text says why", () => {
  assert.equal(shareOrNone(null), "n/a");
  assert.equal(shareOrNone(12.34), "12.3%");
  assert.equal(shareOrNone(0.5, 2), "0.50%");
  const { g } = table("top-rate-45");
  const row = { ...g.groups[0], baseline_etr: 0.1, new_etr: 0.1 };
  const rated: DistGrouping = { ...g, groups: [row, row] };
  assert.doesNotMatch(readingText(rated, "decile"), /has no rate/);
  const first = { ...row, pct_of_income: null, baseline_etr: null, new_etr: null };
  assert.match(
    readingText({ ...g, groups: [first, row] }, "decile"),
    /added in the last column\. Business losses take the lowest group's combined income below zero, so it has no rate\.$/,
  );
  // A published table has no rates for anyone, which is not the same thing.
  assert.doesNotMatch(readingText({ ...g, groups: [first, first] }, "decile"), /has no rate/);
});

test("a payroll tax table counts families and says whose pay it goes by", () => {
  for (const id of ["ss-cap-eliminate", "ss-donut-250k", "ss-cap-90pct", "ss-payroll-rate-13-4"]) {
    const { g, notes } = table(id);
    assert.equal(g.engine, "microsim", id);
    assert.ok(countsShown(g), id);
    assert.equal(unitWords(g).many, "Families", id);
    const text = methodText(g, notes);
    assert.match(text, /weight its families again, until each class of income above \$10,000 has the wages/, id);
    assert.match(text, /workers bear both halves of the payroll tax/, id);
  }
  // The rate rises in steps, so its table is for the last year, when it has gone furthest.
  assert.match(totalCaption(table("ss-payroll-rate-13-4").g), /when the phase-in has gone furthest/);
  const owners = table("niit-expand");
  assert.match(methodText(owners.g, owners.notes), /The IRS counts profits from S corporations by class of income/);
});

test("the Methods page adds up the two groups just above the Social Security maximum", () => {
  const maximum = evidence().distribution_tests!.find(
    (row) => row.policy_id === "pwbm_social_security_maximum_2021",
  );
  const together = groupsTogether(maximum, ["80th to 90th percentile", "90th to 95th percentile"])!;
  assert.equal(Math.round(together.published), 26);
  assert.equal(Math.round(together.calculated), 15);
  // A group that the table doesn't have gives no sentence at all.
  assert.equal(groupsTogether(maximum, ["80th to 95th percentile"]), null);
  assert.equal(groupsTogether(undefined, ["Highest 0.1%"]), null);
});

test("a page with no table says why", () => {
  assert.match(noTableReason({ reason: "not_representable" }), /cannot yet split this kind of proposal by income/);
  assert.match(noTableReason({ reason: "not_a_tax_policy" }), /drug prices and clean-energy credits/);
  assert.equal(noTableReason(undefined), "There is no table by income group for this policy.");
  // Two proposals have no published split, so their pages quote the whole tax break's and link to it.
  for (const id of ["cap-employer-health-exclusion", "step-up-basis-eliminate"]) {
    const dist = views(id)!.distribution;
    assert.equal(hasTable(dist), false, id);
    assert.match(
      noTableReason(dist),
      /^I found no published split for .*so there is no table here\. For the (whole tax break|tax break it would end), the Congressional Budget Office found/,
      id,
    );
    assert.equal(dist.sources!.length, 1, id);
  }
  // The heading's "one year, by income group" describes a table, so it goes when the table does.
  assert.equal(hasTable(views("top-rate-39-6")!.distribution), true);
  assert.equal(hasTable({ available: true, groupings: {} }), false);
});
