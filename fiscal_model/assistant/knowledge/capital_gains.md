---
source: https://www.everycrsreport.com/reports/R48562.html
title: Capital gains taxes — how much people sell, and gains held until death
source_extras:
  - https://www.cbo.gov/budget-options/62994
  - https://www.jct.gov/publications/2026/jcx-56-26/
org: CRS, CBO, JCT and Treasury (synthesized by the app)
year: 2026
keywords: [capital gains, cap gains, realizations, realizations elasticity, elasticity, lock-in, lock in, step up basis, stepped-up basis, step-up at death, gains at death, tax gains at death, carryover basis, inherited assets, heirs, biden capital gains, qualified dividends, preferential rate, niit, net investment income tax, joulfaian, dowd, mcclelland, holding period, deferral, unrealized, mark to market, revenue maximizing rate, jct, treasury]
---

# Capital gains taxes

## How much selling responds to the tax rate

People choose when to sell an asset, so a higher rate on gains raises less
than the rate times today's gains.

- The **realizations elasticity** is the percentage change in the gains people
  take divided by the percentage change in the tax rate. Estimators let it
  grow with the rate, so a point added to a high rate raises less than a point
  added to a low one.
- At a 22% tax rate, JCT's elasticity is about **0.68**, Treasury's **0.72**
  and CBO's **0.46** (CRS R41364, March 2026, Table 1 and its notes). The recent
  studies that the Congressional Research Service compares run from 0.22 to 0.98
  (CRS R48562, June 2025, Table 4).
- This calculator uses the Treasury's **0.72** for the lasting response. A rate
  10 points higher then cuts the gains people take by about 28% in the long run.
  Past a rate of about 31%, a further increase would lose money.
- In the first year it adds **1.20** for the sales people move into or out of
  that year. This part is an assumption. Its size is from Dowd, McClelland and
  Muthitacharoen (2015), who measure the response to a rate that changes for one
  year.
- Sales that people make early to beat a higher rate are counted in the year
  before it starts, at the rate of that year.
- The gains start from the IRS's tables for 2023. In each class of income, gains
  and dividends then go to each year as CBO projects them. CBO has them well
  above 2023 in the first years, because 2023 was a weak year for gains.

## Gains held until death

An heir takes an asset at its value on the day of death, which is called
**stepped-up basis**. The gain up to that day is never taxed as income.

- **What it costs.** JCT puts the income tax lost at **\$77.6 billion** in
  fiscal 2026 and \$416 billion over 2026-2030 (JCX-56-26, December 2026).
  Treasury puts it at \$40.3 billion for 2026
  (*Tax Expenditures*, FY2027 edition).
- **Tax the gain at death, as if the asset had been sold.** This raises
  **\$757.5 billion** over FY2027-2036 (CBO, December 2026, Option 47,
  estimated by JCT). The option has no exemption.
- **Let the heir keep the original cost instead (carryover basis).** The gain
  is taxed when the heir sells. This raises \$280.4 billion over the same
  years (same option).
- This calculator (FY2026-2035): \$320 billion from taxing gains at death with
  no exemption, and \$114 billion if the first \$1 million a person leaves in
  gains were exempt. Over CBO's years its score is 55% below CBO's. Most of
  the difference is the amount of gain: the calculator starts from about half
  the lost tax that JCT does, close to Treasury's figure.

## Gains and wages are taxed at different rates

- The top rate on long-term gains is 20%, or **23.8%** with the 3.8% net
  investment income tax. The top rate on wages is 37%, and interest can be
  taxed at up to 40.8%.
- A higher rate on gains works better when gains at death are taxed too.
  Otherwise people can hold an asset for life and the tax is never paid.
- President Biden's last budget taxed gains and dividends as ordinary income
  above \$1 million of income, and taxed gains at death above \$5 million a
  person. Treasury put the two together at \$288.6 billion over FY2025-2034
  (*Green Book*, FY2025).

## How this maps to the app

- `CapitalGainsPolicy` holds the settings: `persistent_elasticity`,
  `transitory_elasticity`, `elasticity_reference_rate`, `eliminate_step_up`
  and `step_up_exemption`. How much more people sell once waiting for death no
  longer avoids the tax is worked out from holding periods. It is not a
  setting.
- The gains-at-death proposal on the site is `step-up-basis-eliminate`. Fetch
  it with `get_preset`.
- To see how close the app comes to published scores of capital gains
  proposals, call `get_validation_scorecard`.
- For a rate change, call
  `score_hypothetical_policy(policy_type='capital_gains_tax', ...)`.

> Cite CRS R48562 for elasticities, CBO's Option 47 for taxing gains at death
> and JCT for what stepped-up basis costs.
