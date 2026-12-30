---
source: https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf
title: How much taxable income responds to tax rates (the elasticity of taxable income)
org: Saez, Slemrod and Giertz, Journal of Economic Literature
year: 2012
keywords: [eti, elasticity of taxable income, saez slemrod giertz, gruber saez, kleven schultz, diamond saez, feldstein, lindsey, weber, behavioral response, behavioral offset, net-of-tax rate, tax rate, marginal rate, top marginal rate, top income, high earners, income shifting, retiming, labor supply, laffer curve, revenue-maximizing rate, optimal top tax rate]
---

# How much taxable income responds to tax rates

When a tax rate rises, people report somewhat less taxable income. The
elasticity of taxable income (ETI) says how much less. It is the percentage
change in taxable income divided by the percentage change in the share of an
extra dollar that people keep after tax.

If a rate rises from 30% to 40%, people keep 60 cents of an extra dollar instead
of 70, which is 14% less. With an ETI of 0.25, taxable income falls by about
3.6%.

The ETI counts every kind of response together: working less, taking pay in
another form, moving income to another year, claiming more deductions, and
reporting less.

## What studies find for the elasticity of taxable income

- The standard review puts the best long-run estimates between 0.12 and 0.40, and
  uses 0.25, about the middle, in its examples
  ([Saez, Slemrod and Giertz, 2012](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf)).
- Gruber and Saez found 0.4 overall and 0.57 for people with incomes above
  \$100,000, with less than a third of that for everyone else
  ([NBER working paper, 2000](https://www.nber.org/papers/w7512)).
- Most studies that compare groups before and after a tax change find between 0.1
  and 0.4. Feldstein's figure, above 1.0, and Weber's, 0.86, are well outside
  that range
  ([Joint Committee on Taxation, January 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).
- Kleven and Schultz used tax records for the whole Danish population, which
  avoids two problems of earlier studies: inequality that changes for other
  reasons, and incomes that drift back toward their usual level. The abstract
  gives no single figure
  ([American Economic Journal: Economic Policy, 2014](https://researchonline.lse.ac.uk/id/eprint/66122)).

## High incomes respond more, and much of it is timing

- The top federal rates rose in 2013. The response measured right away was 1.16,
  mostly because people had moved income into 2012. By 2015 it was about 0.26,
  and at most 20% of the projected revenue was lost
  ([Saez, 2017](https://eml.berkeley.edu/~saez/saezTPE17.pdf)).
- The Joint Committee on Taxation's staff looked for people keeping their income
  just below the point where a higher bracket starts. At most of the high-income
  points they found close to none
  ([January 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).

## What the official scorekeepers assume

The Joint Committee on Taxation's staff use elasticities that rise with income,
and their report does not list the values. Their conventional estimates let
people change how much income they report but hold the size of the economy fixed
([January 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).
These notes have no published figure for the elasticity that CBO or the Treasury
uses, so an answer should not give one.

## The top rate that would raise the most money

Above some rate, the income people stop reporting costs more than the higher
rate brings in. The usual formula for that point is 1 ÷ (1 + a × ETI). The
number a says how thick the top of the income distribution is, and is about 1.5
in the United States.

- With an ETI of 0.25 the answer is 72.7%
  ([Saez, Slemrod and Giertz, 2012](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf)).
- With an ETI of 0.57 it is about 54%
  ([Diamond and Saez, 2011](https://eml.berkeley.edu/~saez/diamond-saezJEP11full.pdf)).

These rates count every tax on the income together. Diamond and Saez compare
their 73% with a combined rate of 42.5% at the time, made up of the top federal
income tax rate, the Medicare tax and average state income and sales taxes. So
73% is not a proposal for the federal income tax rate alone.

## How this calculator applies it

For an ordinary income-tax rate change, this calculator uses the formula in Saez,
Slemrod and Giertz's review (equation 3) for two groups of people:

```
w = τ / (1 − τ) × a
final = static × (1 − 0.25 × w)
```

- **People whose income reaches the top bracket** respond with an ETI of 0.25.
- **Everybody else** responds with 0.03, the middle of the 0.00 to 0.06 that the
  Joint Committee on Taxation's staff measured where the old 15% bracket ended
  ([January 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).
  So they count at 12% in w. For the brackets from 24% to 35% this is the
  calculator's assumption.
- **τ** is the federal rate the affected income already faces, by filing status,
  from CBO's table of tax parameters.
- **a** is the income of the people affected divided by the part of it above the
  floor, from CBO's income by tax bracket and IRS returns. With no floor, a is 1.

The weight w is about 0.15 for a change to every bracket, about 0.76 from \$400K
and about 0.9 from \$600K up. Capital gains, corporate, payroll and credit
proposals use their own responses.

## A worked example: 2.6 points more on income above \$400,000

With one floor for every filing status, over FY2026-2035 (a minus sign means a
smaller deficit):

- Static effect: about **-\$634B** over 10 years.
- Weight w averages 0.759, so the offset is about 19% of the static effect.
- Final: about **-\$514B**.

Treasury's **-\$245.9B** over FY2025-2034
([FY2025 Green Book, March 2024](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf))
is not a score of the same change. Treasury measured it against early-2024 law,
under which the top rate was going back to 39.6% in 2026 by itself. From then on
the proposal reached only income between its own floors (\$400,000 single,
\$450,000 joint) and the scheduled top bracket. Asked that question,
the model gives **-\$178.4B**, 27% below Treasury.

## Why the assumption matters

Doubling the ETI from 0.25 to 0.50 doubles the revenue lost to the response. In
the example above it would go from 19% of the static estimate to 38%. The site's
[Laffer curve exercise](https://fiscal.lwilsesamson.com/classroom/laffer_curve)
lets students change the elasticity and see the result.
