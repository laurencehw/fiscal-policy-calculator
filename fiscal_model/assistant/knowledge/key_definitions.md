---
source: https://www.cbo.gov/about/products/budget-economic-data
title: Key public-finance definitions used in this app
org: app authors (synthesized from CBO and Treasury usage)
year: 2026
keywords: [definitions, glossary, eti, elasticity, dynamic scoring, static scoring, conventional, baseline, primary deficit, primary balance, fiscal gap, debt held by public, gross debt, olg, frb us, multipliers, marginal rate, effective rate, deficit, deficit financing, tax expenditure, salt, gilti, fdii, niit, amt, ctc, eitc, tcja]
---

# Key definitions

This file is the model's quick reference for terms it should define on
first use. Numbers and conventions match the app's scoring engine and
docs/METHODOLOGY.md.

## Scoring conventions

- **Static (conventional) scoring**: applies only mechanical effects of
  a policy change — for a tax cut, `ΔRevenue = ΔRate × Base × Filers`.
  No behavioral or macro feedback.
- **Behavioral offset (ETI)**: adjusts the static effect for taxpayers'
  reported-income response to a rate change. The app uses an elasticity
  of taxable income (ETI) of **0.25** (Saez, Slemrod, Giertz 2012),
  applied as `Final = Static × (1 − ETI × w)`, where for an ordinary
  income-tax rate change `w = τ/(1−τ) × a` (Saez, Slemrod and Giertz
  2012): about 0.35 for every bracket, about 0.9-1.0 from $200K up.
  Other policies keep w = 0.5.
- **Dynamic scoring**: adds macro feedback — GDP and employment respond
  to fiscal stance, generating revenue feedback. The app's
  `FRBUSAdapterLite` uses FRB/US-calibrated multipliers: spending **1.4**
  (year 1, 0.75 decay), tax **-0.7**, with **15%** crowding-out on
  cumulative deficit.
- **Marginal revenue rate (for dynamic feedback)**: **0.25** — used to
  translate a GDP change into a revenue change.

## Elasticities

- **ETI** (elasticity of taxable income, all individuals): **0.25**.
- **Capital gains elasticity** (time-varying): short-run **0.8** (years
  1–3, timing effects), long-run **0.4** (permanent response), transition
  over **3** years (CBO/JCT methodology).
- **Corporate profit shifting**: each point added to the federal corporate
  rate lowers the profits companies report in the United States by
  **0.8%**, the figure from a review of 27 studies (Heckemeyer and
  Overesch 2017).
- **Labor supply elasticity**: **0.1** (default in `TaxPolicy`).

## Budget definitions

- **Deficit**: outlays minus revenues in a given year (positive = deficit).
- **Primary deficit**: deficit excluding net interest. Useful because
  net interest reflects past debt and current rates rather than current
  policy.
- **Debt held by the public**: federal debt held outside government
  accounts (intragovernmental holdings excluded). The standard solvency
  measure.
- **Debt-to-GDP**: debt held by public divided by nominal GDP. Conventional
  ratio for cross-country comparisons.
- **Fiscal gap**: present-value imbalance between projected primary
  surpluses and the change in debt over a horizon (typically 75 years).

## Tax-system terms

- **Tax expenditure**: revenue lost from a deduction, exclusion, credit,
  or preferential rate relative to a "normal" baseline. JCT publishes
  annual estimates.
- **SALT cap**: the limit on deducting state and local taxes. The 2017
  tax law set it at \$10,000. The July 2025 law raised it to \$40,000 for
  2025, rising 1% a year through 2029, and returns it to \$10,000 from
  2030. It shrinks for incomes above \$500,000. Ending the cap on today's
  law costs about \$916 billion over 2027-2036 (Tax Foundation, July 2026).
- **GILTI**: Global Intangible Low-Taxed Income, the tax on the profits of
  American companies' foreign subsidiaries. Since January 2026 the law calls
  that income "net CFC tested income" and taxes it at 12.6% before credits.
- **FDII**: Foreign-Derived Intangible Income, a lower rate on what companies
  earn at home from foreign customers. Since January 2026 the law calls it
  "foreign-derived deduction eligible income" and taxes it at 14%.
- **NIIT**: Net Investment Income Tax — 3.8% on investment income for
  high earners (enacted as part of the ACA).
- **AMT**: Alternative Minimum Tax. Individual AMT was largely
  neutralized by TCJA; Corporate AMT (CAMT) was introduced by the IRA.
- **CTC / EITC**: Child Tax Credit / Earned Income Tax Credit.

## The 2017 tax law (TCJA) in brief

- The July 2025 law (Public Law 119-21) made nearly all of the 2017 law's
  individual provisions permanent, so extending them adds nothing to
  current-law deficits. The 21% corporate rate was permanent from the
  start.
- Before that, CBO (May 2024) put extending the individual and estate
  provisions at about **\$3.4 trillion** over FY2025-2034, before interest.
  The \$4.6 trillion often quoted adds \$550 billion for business
  provisions and \$605 billion of interest.
- Letting the \$10,000 SALT cap end as well would have added about
  **\$1.2 trillion** over FY2026-2035 (Committee for a Responsible
  Federal Budget, August 2024).

## OLG and long-run

- **OLG**: Overlapping Generations model — captures how a policy affects
  different birth cohorts' lifetime tax burdens and consumption.
- The app's OLG model (in `fiscal_model/models/olg/`) is a 30-period
  Auerbach–Kotlikoff model used primarily for Social Security and
  Medicare reform.

> Cite this file as the definitions source only when the user explicitly
> asks for terminology; for substantive numerical claims, prefer the
> primary source.
