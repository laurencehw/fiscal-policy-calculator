---
source: https://www.jct.gov/publications/2026/jcx-56-26/
title: JCT — Estimates of Federal Tax Expenditures, fiscal years 2026-2030
org: Joint Committee on Taxation
year: 2026
keywords: [jct, tax expenditures, tax breaks, largest tax breaks, deductions, exclusions, credits, preferential rates, employer health, employer-sponsored insurance, health exclusion, mortgage interest, charitable, salt, capital gains preference, qbi, 199a, step up basis, gains at death, retirement, pensions, 401k, eitc, ctc, research credit]
---

# JCT tax expenditure estimates

A **tax expenditure** is what a special exclusion, exemption, deduction,
credit, lower rate or deferral costs the government in lost tax. The Joint
Committee on Taxation (JCT) estimates each one every year. The current edition
is JCX-56-26, December 8, 2026. It covers fiscal 2026 to 2030, on CBO's
February 2026 baseline.

## The tax breaks that cost the most, fiscal 2026-2030

Five-year totals from Table 1, individuals and corporations together. These
are the lines of at least \$250 billion. The three lines for charitable gifts
are added together.

| Tax break | Five years |
|---|---:|
| Employer health coverage left out of taxable income | \$1,444 billion |
| Lower rates on long-term gains and dividends | \$1,263 billion |
| 401(k)-type retirement plans | \$1,220 billion |
| Defined-benefit pensions | \$932 billion |
| Child tax credit and the credit for other dependents | \$652 billion |
| Charitable gifts | \$437 billion |
| Health insurance credits on the exchanges | \$421 billion |
| Deduction for qualified business income | \$416 billion |
| Gains held until death | \$416 billion |
| Research credit | \$378 billion |
| Earned income tax credit | \$338 billion |
| Gains on the sale of a home | \$322 billion |
| Faster depreciation of equipment | \$311 billion |
| Untaxed Social Security benefits | \$286 billion |
| State and local tax deduction | \$281 billion |
| Mortgage interest deduction | \$253 billion |

## Why repealing a break would not raise the amount listed

- They hold behavior fixed. A score of ending the break would allow for what
  people do next (p. 15).
- They leave out payroll taxes. Employer health coverage also escapes the
  payroll tax, and that loss is not in its line.
- They can't be added up. Each line assumes the others stay in the law, and
  ending several at once could raise more or less than the sum (p. 14).
- They count the tax owed for a year, which is not when it is paid (p. 16).

## How this maps to the app

- **Employer health coverage.** The proposal on the site is
  `cap-employer-health-exclusion`. From 2030 it taxes the part of a premium
  above the middle premium. This calculator (FY2026-2035): \$525 billion,
  starting from JCT's yearly cost of the exclusion. CBO has \$825.7 billion for
  the same limit over FY2027-2036 (December 2026, Option 41).
- **Gains held until death.** The proposal is `step-up-basis-eliminate`. See
  the note on capital gains taxes.
- **State and local taxes and charitable gifts.** The proposals are
  `salt-cap-repeal`, `salt-cap-40k-permanent` and `charitable-deduction-cap`. No
  page covers the mortgage interest deduction.
- Fetch a proposal's live score with `get_preset`, and how close the app comes
  to published scores with `get_validation_scorecard`.

> Cite JCT for what a tax break costs. Cite CBO or JCT scores of a proposal
> for what ending or limiting it would raise.
