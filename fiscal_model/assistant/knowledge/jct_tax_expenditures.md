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
  above the middle premium. This calculator (FY2026-2035): \$604 billion. It
  starts from CBO's projection of what the exclusion costs and not from JCT's
  list, which counts a deduction that people could take instead. CBO has
  \$825.7 billion for the same limit over FY2027-2036 (December 2026, Option
  41), where the calculator has \$757 billion.
- **Gains held until death.** The proposal is `step-up-basis-eliminate`. See
  the note on capital gains taxes.
- **Itemized deductions.** `salt-deduction-eliminate` and
  `mortgage-deduction-eliminate` end one, and the next section has what they
  raise. `salt-cap-repeal`, `salt-cap-40k-permanent` and
  `charitable-deduction-cap` change a limit.
- Fetch a proposal's live score with `get_preset`, and how close the app comes
  to published scores with `get_validation_scorecard`.

> Cite JCT for what a tax break costs. Cite CBO or JCT scores of a proposal
> for what ending or limiting it would raise.

## What ending the deduction for mortgage interest, or for state and local taxes, would raise

- **Mortgage interest.** This calculator gives \$301 billion over fiscal 2026-2035
  (`mortgage-deduction-eliminate`). Two published estimates on today's law are
  higher: \$368 billion over 2027-2036
  ([Tax Foundation, July 2026](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-home-mortgage-interest-deduction/))
  and \$495 billion over fiscal 2026-2035
  ([Congressional Research Service, March 2026](https://www.everycrsreport.com/reports/IF13190.html)).
- **State and local taxes.** This calculator gives \$301 billion over fiscal 2026-2035
  (`salt-deduction-eliminate`). Published estimates on today's law are far apart:
  \$207 billion over 2027-2036
  ([Tax Foundation, July 2026](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction/))
  and \$350 billion over ten years
  ([Committee for a Responsible Federal Budget, December 2026](https://www.crfb.org/Offsets)).
- **Both together** raise about 20% less than the sum of the two in this calculator,
  because fewer people itemize once one of the deductions is gone.
- Larger amounts are for the law before July 2025, when the \$10,000 cap was due to end
  after 2025. CBO had \$1,621 billion for state and local taxes over 2025-2034
  ([CBO, December 2024](https://www.cbo.gov/budget-options/60939)).
