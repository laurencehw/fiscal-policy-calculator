# Pay above the Social Security maximum, from CBO's own share

*Registered on December 28, 2026, before any of it was run. Branch `claude/pay-above-maximum`, on top of
`claude/income-above-threshold` (pull request 458).*

This is the second item on the [roadmap](../ROADMAP.md).

## 1. What is wrong

Three proposals tax pay above the Social Security maximum ($184,500 in 2026): ending the maximum, taxing
pay above $250,000, and raising the maximum until it covers 90% of earnings. All three start from Social
Security's table of workers by wages for 2025. The table is moved to later years with the average wage
and with CBO's total of wages. That has three faults.

1. **The table leaves out what self-employed people earn.** They owe the same 12.4%. In 2023 they had
   $304 billion above the maximum, 16% of all covered pay above it.
2. **The spread of pay stays as it was in 2025.** CBO expects high pay to grow faster than the rest. In
   its projection of February 2026, 16.6% of covered pay is above the maximum in 2025 and 17.8% in 2036.
   The calculator has about 14.5% of a larger total in every year.
3. **The table counts jobs that are outside Social Security.** Some state and local workers do not pay
   the tax. This fault runs the other way and is smaller. In 2023 the table has $1,698 billion above the
   maximum, and Social Security's count of covered wages has $1,613 billion.

What the calculator taxes for ending the maximum, beside what CBO's projection implies, in billions:

| Pay above the maximum | 2026 | 2027 | 2030 | 2035 | 2036 |
|---|--:|--:|--:|--:|--:|
| In the calculator today | 2,023 | 2,116 | 2,368 | 2,841 | 2,947 |
| In CBO's projection (section 2) | 2,273 | 2,415 | 2,778 | 3,388 | 3,529 |

## 2. Method

**The amount.** CBO prints the share of covered earnings below the maximum for every year, in its
long-term economic projections ([publication 57054](https://www.cbo.gov/publication/57054), series
`earnings_below_taxable_max_share` in [CBO's data repository](https://github.com/US-CBO/cbo-data)). The
pay above the maximum in a calendar year is then

> (1 − CBO's share below) × covered earnings.

**Covered earnings** are CBO's wages for the calendar year times one ratio, measured on 2023: the
earnings that Social Security covers ($11,755.9 billion, self-employed people included, table 4.B1 of
Social Security's [statistical supplement for 2025](https://www.ssa.gov/policy/docs/statcomps/supplement/2025/4b.html))
over CBO's wages of that year ($11,732.4 billion). The module already has the earnings that Medicare
covers from the same kind of ratio on the same year. The ratio is 1.002 in 2023 and was between 0.989 and
1.006 in every year from 2010 to 2024.

**The spread.** Social Security's table of 2025 keeps one job. It says how the pay above the maximum is
spread over higher thresholds, and how the pay below it is spread over lower ones. Each side gets one
factor a year, so that it adds up to CBO's amount. This is the rule that pull request 458 brought in for
income above a threshold, where CBO prints the income in each tax bracket. It takes the self-employed to
be spread like wage earners. That is an assumption, and the third check below tests it.

**Each projection has its own share.** The site and the comparison of December 2026 run on the shares of
February 2026. The two comparisons with CBO's volume of December 2024 run on those of March 2024, which
belong to the projection that volume was priced on.

**What stays.** How other taxes fall when pay falls (pull request 456), when the tax arrives (pull request
457), and the levels of the new maximums do not change. A tax on all wages, the higher Medicare rates,
and the pages that follow the Social Security actuaries' tables do not use the pay above the maximum.

### Checks on the amount, made before the plan

None of these is a score, and none of them set an input.

- **CBO's own receipts.** The pay below the maximum times 12.4%, with 78% of a year's tax arriving in its
  own fiscal year, should be what CBO projects the tax to bring in. CBO books the government's own share
  for its workers apart from revenue, so I add it back. The result is 0.8% to 1.1% above CBO in every
  year from 2026 to 2036. On the projection of 2025 it is 0.6% to 0.8% above, and on the one of 2024
  between 0.4% below and 1.4% above.
- **The Social Security actuaries.** They print what ending the maximum would bring in, year by year,
  after wages fall by 5% of the new tax. Before that it is $299 billion in 2027 and $451 billion in 2036.
  The amounts above give $299 billion and $438 billion. The calculator has $262 billion and $365 billion
  today.
- **The level that covers 90% of earnings.** The Joint Committee on Taxation put it at $305,100 for 2024.
  CBO's share and the spread in the table put 90.1% of covered pay below that level.
- **Two open-source models** have less. The payroll tax alone from ending the maximum is $2,900 billion
  over calendar 2026 to 2035 in Tax-Calculator, where these amounts give $3,515 billion. Both models
  start from tax returns, which do not say how a couple's wages are split. I follow the published counts.

### What I did not choose

- *CBO's receipts divided by 12.4% as the amount.* It would give about 1% less, but it needs the
  government's own share and a rule for the timing first.
- *The Trustees' share* (82.5% below the maximum in 2035). It is close to CBO's 82.3%, but the site's
  budget projection is CBO's.
- *A separate table for the self-employed.* Social Security prints how much they earn above the maximum,
  and I found no table of how that is spread.
- *Any change of the response.* See section 3.

## 3. What I expect

These come from today's yearly amounts and the ratios of the two rows above, by hand.

**Pages**, in billions for 2026 to 2035:

| Page | Today | Expected |
|---|--:|--:|
| End the maximum (`ss-cap-eliminate`) | -1,714.8 | -1,985 to -2,025 |
| Tax above $250,000 (`ss-donut-250k`) | -1,491.4 | -1,730 to -1,765 |
| Maximum at 90% of earnings (`ss-cap-90pct`) | -875.1 | -1,010 to -1,038 |
| Rate to 13.4% (`ss-payroll-rate-13-4`) | -394.0 | -394 to -396 |
| New state and local workers (`ss-cover-state-local`) | -130.6 | the same |

**Comparisons** (over means a larger amount than the published one):

| Comparison | Gap today | Expected |
|---|--:|--:|
| `ss_eliminate_cap`, CBO December 2026 | 6.1% under | 9.5% to 11.5% over |
| `ss_donut_250k`, CBO December 2024 | 5.9% under | 8.5% to 10.5% over |
| `ss_cap_90_pct`, CBO December 2024 | 13.0% over | 30% to 33% over |
| `ss_cover_state_local` | 0.9% under | the same |

**All three get further from CBO.** The real-policy checks go from 30.6% to between 30.9% and 31.2% on
average, and one of them leaves the group within 15%. No option check moves.

I make the change anyway, because the amount to be taxed is the part that can be checked. CBO says that
these estimates rest on its own projection of earnings
([option of 2022](https://www.cbo.gov/budget-options/58630)), and the new amounts give CBO's own receipts
back. Today's smaller gaps come from two errors that offset each other: too little pay to tax, and too
little taken off it. What is taken off is what will be left to explain. Measured on CBO's own pay above the
maximum, CBO's yearly amounts for ending the maximum are 59% of the new tax in 2028 and 52% in 2036. For
the 90% maximum they are 63% in 2026 and 51% in 2034. The calculator keeps 60% and 74% to 75% in every
year. So CBO takes off a share that grows over the ten years, and CBO's pages do not say why. Setting the
response to match would be tuning, so it stays as it is.

**The cross-check** (ending the maximum, 2026 to 2035):

| | Today | Expected |
|---|--:|--:|
| Beside Tax-Simulator, after responses, fiscal years | 28.6% smaller | 16% to 18% smaller |
| Beside Tax-Calculator, before responses, calendar years | 5.0% larger | 22% to 24% larger |

**Also.** Three of Build's five starting packages end the maximum and move by as much as its page.

**Nothing else moves.** All other pages and rows have to be the same to the last digit.

## 4. What would show a mistake

- **The parts add up.** The pay above a level of zero is all covered earnings, and the pay above the
  maximum is CBO's share of it, in every year and on every projection.
- **CBO's receipts come back.** The tax below the maximum, timed by the calculator's own rule, stays
  within 1.5% of CBO's projected receipts and the government's own share.
- **A maximum at the Joint Committee's level covers 90% of earnings**, within half a point, in the year it
  is set for.
- **The tax above $250,000** becomes the one of ending the maximum once the maximum passes $250,000.
- **What other taxes lose, as a share of the new tax, does not change** for the three designs.
- **A page outside its range** is a miss and gets reported as one.

## 5. Outcome (added on December 28, 2026)

One run, `fdcec21d`. All five pages, all four comparisons and both figures of the cross-check are inside
the ranges of section 3. The other 69 pages and 127 comparisons are the same to the last digit.

**Pages**, in billions for 2026 to 2035:

| Page | Before | After | First year | Last year |
|---|--:|--:|--:|--:|
| End the maximum | -1,714.8 | -2,003.8 | 87.2 to 98.0 | 207.6 to 247.0 |
| Tax above $250,000 | -1,491.4 | -1,745.1 | 65.3 to 73.4 | 204.8 to 243.7 |
| Maximum at 90% of earnings | -875.1 | -1,022.5 | 43.5 to 48.8 | 105.9 to 126.0 |
| Rate to 13.4% | -394.0 | -394.5 | nothing before 2028 | 98.4 to 98.5 |
| New state and local workers | -130.6 | -130.6 | nothing before 2027 | the same |

**Comparisons:**

| Comparison | CBO | Before | After |
|---|--:|--:|--:|
| `ss_eliminate_cap` | -1,893.3 | 6.1% under | 10.4% over |
| `ss_donut_250k` | -1,426.8 | 5.9% under | 9.5% over |
| `ss_cap_90_pct` | -727.6 | 13.0% over | 31.3% over |
| `ss_cover_state_local` | -148.8 | 0.9% under | 0.9% under |

**All three got worse**, as expected. The real-policy checks go from 30.6% to 31.0% on average over 61. 24
of them are within 15% (25 before) and 32 within 25% (33 before), because the 90% maximum leaves both
groups. The amounts left out one at a time go from 40.1% to 41.5% over 18. No option check moved, and no
limit changes. The 90% maximum has a note on its gap again, as a draft.

**The cross-check.** For ending the maximum the calculator is 16.6% smaller than Tax-Simulator after
responses (28.6% before) and 22.8% larger than Tax-Calculator before responses (5.0% before).

**The checks of section 4.**

- The parts add up in every year and on all three projections.
- The tax below the maximum is 0.9% to 1.2% above CBO's receipts in every year from 2026 to 2036. Section
  2 has 0.8% to 1.1%, because I used 78% there for the part of a year's tax that arrives in its own fiscal
  year. The calculator works it out from the table and has 78.5% now, where it had 78.3%.
- $305,100 covers 90.1%, 90.3% and 90.4% of earnings on the three projections.
- The tax above $250,000 becomes the one of ending the maximum in 2035, when the maximum passes it.
- What other taxes lose is the same share of the new tax in every year, to a hundredth of a point.

**Year by year beside CBO.** The comparisons on CBO's own years:

| | First year | Second year | Tenth year | The later nine |
|---|--:|--:|--:|--:|
| End the maximum, from 2027 | 104.0 against 54.4 | 1.3% over | 14.0% over | 8.0% over |
| Tax above $250,000, from 2025 | 68.0 against 35.7 | 1.0% under | 13.8% over | 7.5% over |
| Maximum at 90% of earnings, from 2025 | 47.4 against 22.5 | 17.6% over | 41.0% over | 28.8% over |

The first two agree with CBO in the second year and grow away from it after that. On the pay that CBO
projects, its amounts for ending the maximum keep 59.5% of the new tax in the second year and 52.4% in the
tenth. For the tax above $250,000 they keep 58.6% and 50.6%, and for the 90% maximum 62.6% and 51.1%. The
calculator keeps 60% and 58% of the first two in both years, and 74% and 72% of the third. Section 3 says
74% to 75% for the third, which is right for the page. Its comparison runs on the older projection.

**Two things the plan did not say right.** The totals of three starting packages in Build move with the
page only in the calculator's own scores, which Build leads with. The sum of list prices beside them holds
CBO's figure and stays. And the texts to correct were more than the four pages: the table of comparisons in
`docs/METHODOLOGY.md` had four rows with figures of earlier methods, three of them on the maximum. Two
tests hold that table and the one with an amount left out at a time from now on.

**CBO's next projection.** The rehearsal with a made-up edition runs through, and all four pages follow it.

**What is still open.** Why CBO takes off a share that grows over the ten years, why it takes more off the
90% maximum than the tax rates of the people who would pay explain, and why its first years are about half
of the calculator's. CBO's pages do not say, and I set nothing to match them.
