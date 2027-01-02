# What employer health coverage costs the income tax

Written January 2, 2027, before anything was computed. It is step 2 of the
[roadmap](../ROADMAP.md), responses without a source, and its item on older projections of premiums.
Branch `claude/employer-health-cost`, on top of pull request 498.

## 1. What is wrong

Four things, all on the exclusion for employer health coverage.

1. **The live page starts from an amount that a limit would not save.** `employer_health_limit.py` takes the
   Joint Committee's income tax cost of the exclusion ($255.1B in 2026, $327.3B in 2030). That committee
   measures each tax break against the next best thing a taxpayer could claim, and its own example is this
   exclusion: without it, people could deduct the premiums as medical expenses
   ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), p. 11 and p. 13, note 28). That makes the
   amount smaller. Under a limit most of the exclusion stays. Only the part above the limit counts as income,
   and it is seldom large enough to pass the floor of 7.5% of income for that deduction. So the page is
   too low.
2. **Two option checks use another method than the page.** They run on `tax_expenditures_core.py`, with
   $250 billion a year typed in without a source or a year, and with a response of 0.20 for which no document
   was found.
3. **Their good match is known to be luck.** `BT2_employer_health_premium_path.md` and
   `BT6_employer_health_level_dating.md` found that two errors offset each other there. The methods say that
   the page's own method is 28.1% under the same option of December 2024, where the check shows 12.8%.
4. **The response of 0.30 for retirement contributions** has no source either. Nothing that is scored reads it.

## 2. What the documents say

| What | Document | Amounts |
|---|---|---|
| The whole exclusion, income and payroll tax together, by fiscal year, $ billions. The Joint Committee's staff made it for CBO | [CBO 57962](https://www.cbo.gov/publication/57962), June 2022, Table A-2, p. 17 | 2022 to 2032: 312, 326, 346, 368, 420, 457, 483, 510, 539, 569, 601 |
| The same | [CBO 51298](https://www.cbo.gov/system/files/2024-06/51298-2024-06-healthinsurance.pdf), June 2024, Table 2, p. 3 | 2024 to 2034: 384, 414, 477, 518, 542, 567, 594, 623, 653, 683, 714 |
| The same | [CBO 62539](https://www.cbo.gov/publication/62539), July 2026, Table A-1 | 2026 to 2036: 471, 508, 540, 572, 603, 636, 670, 705, 743, 784, 827 (on file) |
| The two parts, by fiscal year. Without the medical deduction | The Treasury's lists for [fiscal 2026](https://home.treasury.gov/policy-issues/tax-policy/tax-expenditures) (November 2024, line 127, note 6) and fiscal 2028 (December 2026, line 128, note 5). Both spreadsheets are on file since pull request 495 | 2030: $404.7B and $207.5B on the older list, $370.6B and $226.3B on the newer one |
| Spending per person in private insurance, which CBO uses for premiums, grows 5% a year | 57962, p. 6 (2022 to 2032); [59273](https://www.cbo.gov/publication/59273), September 2023, p. 11 (2023 to 2033); 62539, p. 15 (2026 to 2036) | 5% in all three |
| The limits and the 75th percentiles | CBO's options of [December 2022](https://www.cbo.gov/budget-options/58627), of December 2024 (publication 60557, p. 66) and of [December 2026](https://www.cbo.gov/budget-options/62988) | 2022: $8,900 and $21,600 in 2026, $11,200 and $27,600. 2024: $10,000 and $24,400 in 2028, $12,700 and $31,300. 2026: $12,000 and $29,100 in 2030, $15,200 and $37,500 |

- **The Treasury's two parts add up to CBO's whole.** They come to 102% of it in 2026, 99% in 2030 and 96% in
  2036 on the newer list, and to 100% in 2026, 103% in 2030 and 104% in 2034 on the older one. With the Joint
  Committee's income tax amount in place of the Treasury's, 2026 comes to 94%.
- **The Joint Committee's older lists miss a change in the law.** The rates of the 2017 law were to end after
  2025. CBO's whole rises by 14% in fiscal 2026 in the projection of 2022 and by 15% in the one of 2024, and the
  Treasury's income tax part by 18%. The Joint Committee's amounts rise by 3% (JCX-22-22, p. 41) and by 2%
  (JCX-48-24, p. 29). It does not say why.
- **One printed total does not fit.** On the Treasury's list for fiscal 2026 the years 2025 to 2034 of this
  line add up to $3,908.9B, and its total says $3,436.4B. The years are used, because they fit CBO's
  projection.

## 3. The method

The cost of the exclusion to the income tax in a fiscal year is

```
CBO's projection of the whole exclusion × the Treasury's income tax part / its income and payroll tax parts
```

Everything else on the page stays: the curves of premiums, their growth of 5%, the limits that rise with
chained CPI, three quarters of a calendar year in its own fiscal year, no response.

- **The two older options** run on the same code, each with the projection, the list and the percentiles of
  its time. Both take the split from the Treasury's list of November 2024, the oldest on file, which rests on
  the same law (the rates of 2017 end after 2025).
- **Prices.** The option of 2024 takes chained CPI from CBO's projection of February 2024. For the one of
  2022 only the CPI-U of May 2022 is on file. It is turned into chained CPI with the gap between the two in the
  projection of February 2024.
- **The split is the same for every dollar of premium.** People with costly plans probably have higher rates,
  and more of them are above the Social Security maximum. That is not counted.
- **No response** is taken off or added, as on the page today. CBO says that part of the pay moves into taxed
  wages and gives no size. The payroll tax on those wages stays out, and so do contributions to health
  accounts. Both make the score too small, and the page says so.
- **Retirement contributions.** The 0.30 goes. A factory that no page uses then counts no response, as the
  SALT scores do where CBO names one without a size.
- **`cap_employer_health`** keeps its typed amount and the 0.20. It is a tuned row, shows nothing about
  accuracy, and whether it stays is a question that waits for the owner (pull request 410).

**Payroll taxes.** How strongly pay moves into untaxed benefits (0.25) stays an assumption. CBO's options
describe the response and give no size for it ([December 2022](https://www.cbo.gov/budget-options/58636)).

## 4. What I knew before I wrote this

I had read CBO's figures for all three options long ago, and the results of BT2 and BT6. Today I also worked
the new cost out by hand for all of them, before choosing it. It brings the page and the option of 2024 closer
to CBO and takes the one of 2022 further away. The choice rests on the Joint Committee's own description of its
amounts and on the sum in section 2, and I would make it if it took all three further away. Nothing else is
changed after the first run, whatever it shows.

## 5. What can move, and where I expect it

Ten-year amounts in billions of dollars. A minus lowers the deficit.

| | Now | Expected | Published |
|---|--:|--:|--:|
| The page `cap-employer-health-exclusion`, fiscal 2026 to 2035 | −524.8 | −590 to −625 | |
| The same with economic feedback | −578.4 | −650 to −690 | |
| Row `employer_health_limit_median`, 2027 to 2036 | −656.0 (20.6% under) | −740 to −775 (6% to 10% under) | −825.7 |
| Row `cbo_opt56_employer_health_income_only`, 2025 to 2034 | −608.1 (12.8% under) | −680 to −730 (2% under to 5% over) | −697.0 |
| Row `cbo2023_opt6_employer_health_income_only`, 2023 to 2032 | −659.9 (1.3% over) | −555 to −600 (8% to 15% under) | −651.4 |
| Option checks on deductions and exclusions, 4 | 14.4% | 12% to 17% | |
| All option checks, 54 | 8.7% | 8.5% to 8.9% | |
| Real-policy checks, 78 | 26.0% | 25.7% to 25.9% | |

- **No limit on accuracy has to change.** The one for deductions is 18%.
- **Every other page and comparison stays.** Build's packages move only through this page's score.
- **The page's range.** The two option checks will score by the page's method, so the sentence that they use an
  older one goes. Whether the page then gets a range follows from the existing rule.

**A side check that counts in no average.** CBO also priced limits on both taxes. With CBO's whole exclusion
and no split, the same shares give, by hand: for the limits at the median $840B to $900B in the volume of 2022
(CBO's revenue: $911.6B), $1,030B to $1,090B in the one of 2024 (not read yet), $1,180B to $1,240B in the
one of 2026 ($1,220.2B). For the limits at the 75th percentile $430B to $470B ($513.7B), $525B to $565B (not read
yet) and $600B to $640B ($688.5B).

## 6. Outcome, January 2, 2027

Everything ran once, and nothing in the method was changed after it. Ten-year amounts in billions of dollars.

| | Before | Now | Expected | Published |
|---|--:|--:|--:|--:|
| The page `cap-employer-health-exclusion`, fiscal 2026 to 2035 | −524.8 | −604.3 | −590 to −625 | |
| The same with economic feedback | −632.8 | −728.5 | see below | |
| Row `employer_health_limit_median` | −656.0 | −756.6 (8.4% under) | −740 to −775 | −825.7 |
| Row `cbo_opt56_employer_health_income_only` | −608.1 | −701.8 (0.7% over) | −680 to −730 | −697.0 |
| Row `cbo2023_opt6_employer_health_income_only` | −659.9 | −556.6 (14.5% under) | −555 to −600 | −651.4 |
| Option checks on deductions and exclusions, 4 | 14.4% | 14.7% | 12% to 17% | |
| All option checks, 54 | 8.7% | 8.7% | 8.5% to 8.9% | |
| Real-policy checks, 78 | 26.0% | 25.8% | 25.7% to 25.9% | |

- **One expectation rested on an old figure.** Section 5 has −578.4 for the page with economic feedback. That came
  from an older plan. The site had −632.8, and the range of −650 to −690 was therefore too low. The new figure is
  15% above the old one, as it is without feedback.
- **CBO's own sentence about 2032.** In the volume of 2022 it says that 29% of premiums would be below its limits
  at the median by 2032, and 50% below those at the 75th percentile. The curves have 26.3% and 51.5%.
- **The page has a range now.** Its class has four option checks of three designs, and all of them change a deduction
  or an exclusion the way the page does.

**The side check on both taxes**, which counts in no average. It is CBO's whole exclusion times the same shares.

| Volume | Limits at | Here | Expected | CBO's revenue | Gap |
|---|---|--:|--:|--:|--:|
| 2026 | the median | 1,208.6 | 1,180 to 1,240 | 1,220.2 | 1.0% under |
| 2026 | the 75th percentile | 642.7 | 600 to 640 | 688.5 | 6.7% under |
| 2024 | the median | 1,059.2 | 1,030 to 1,090 | 985 | 7.5% over |
| 2024 | the 75th percentile | 563.8 | 525 to 565 | 534 | 5.6% over |
| 2022 | the median | 843.6 | 840 to 900 | 911.6 | 7.5% under |
| 2022 | the 75th percentile | 446.2 | 430 to 470 | 513.7 | 13.1% under |

One of the six lies just outside its range: the limits at the 75th percentile in the volume of 2026.

Beside CBO, the limit at the median comes out about 7 points lower on the income tax alone than on both taxes, in each of the
three volumes (8.4% under and 1.0% under, 0.7% over and 7.5% over, 14.5% under and 7.5% under). The payroll tax on
wages that replace coverage works that way: it adds to CBO's revenue only where the coverage itself stays free of
payroll tax. I can't show that it is the reason. What separates the three volumes from each other is the same with one tax
or two, so it does not lie in the split.

- **Build.** Two starting packages hold this limit at CBO's figure, so their totals stay. With the calculator's own
  scores they come to $79.5B more than before.
- **Everything else stays**, apart from the ranges of the three pages that share the class of option checks. They move by less
  than $1B.

**What is left open.** The score leaves out contributions to health accounts and the payroll tax on wages that
replace coverage. Both would make it larger. CBO's estimates on both taxes could join as comparisons. That needs a
plan of its own, with the targets registered first.

## 7. A second reader, January 2, 2027

Gemini worked the three ten-year amounts out again from the data files, with code of its own, and got the same
totals: −$604.3B for the page, −$701.8B for the option of December 2024 and −$556.6B for the one of December 2022. It
also found one fault in the code and some texts that no longer fit. I checked each finding before changing anything.

**The prices of the oldest option are a year off.** The tax law moves an amount with the chained CPI of the year before.
CBO's tax parameters work that way, and the page and the option of 2024 take their prices from there. The option of
2022 takes the growth of consumer prices in the same calendar years instead. It should take it one year earlier, as
`projections_by_date.py` does for the tax brackets. This corrects the code and is not a new method. The result is known
before the run, because the reader worked it out: the row `cbo2023_opt6_employer_health_income_only` goes from −556.6 to
−556.0, and its gap from 14.5% to 14.6%. The page and the two other rows must stay as they are.

It came out that way: −556.0 and 14.6%. In the side check on both taxes, the limits of the volume of 2022 are now 7.6% under
CBO's revenue at the median and 13.3% at the 75th percentile.

**Corrected with it, without any effect on a score:**

- Asking for the cost of the exclusion in fiscal 2022 or 2023 stopped with an unclear error, because the Treasury's list on
  file begins with 2024. It now says which year is missing. No page and no comparison asks for those years.
- The record of the row `employer_health_limit_median` still named the Joint Committee's cost and gave −$500.9B for
  CBO's option of 2024. The record of that option still named the old module.
- `docs/BASELINE_ROLLOVER.md` still named the Joint Committee's list as the source for employer health coverage.
- The equation in the methods reference used one name for the share of a fiscal year and the share of a calendar year.
- The Joint Committee's example is on page 11 of JCX-56-26 alone. CBO's publication of September 2023 is number 59273.
- Found beside it: the methods reference still said that the amounts for the larger premium credits were set by
  hand. Since pull request 497 they are CBO's.
