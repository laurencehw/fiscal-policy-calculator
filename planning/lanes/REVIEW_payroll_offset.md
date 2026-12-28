# What a payroll tax costs in other taxes

*Registered on December 28, 2026, before any of it was run. Branch
`claude/medicare-employer-half`, on top of `claude/older-projections` (pull request 455).*

This began as the first item on the [roadmap](../ROADMAP.md): four of CBO's older options split a higher
Medicare tax between employers and employees, and the calculator treats it as if employees paid all of
it. The rule that would supply the missing half turned out to need work of its own.

## 1. What is wrong

A payroll tax lowers other taxes in two ways. Employers keep what a worker costs them unchanged, so
what they pay in new tax comes out of pay, and less income and payroll tax is owed on it. And pay
moves into forms that are not taxed. `payroll.py` takes both off with one rule, and the rule has five
faults.

1. **One tax rate is used for everybody and every year.** It is 31%, typed in. CBO's report of
   January 2019 gives that figure for 2028, under the law of that time, in which the 2017 tax cuts
   ended ([CBO 54911](https://www.cbo.gov/publication/54911)). CBO has since printed the rate for every
   year with each projection. For today's law it is 27.2% in 2026 and 28.6% in 2036, and those numbers are
   already on file (`tp_emtr_labor_combined`).
2. **It is the wrong average for one of the two losses.** The 31% is the tax on a dollar of all labor
   income, and that includes benefits that are not taxed. It suits lower pay in general. When a dollar
   of wages becomes a dollar of benefits, what is lost is the tax on wages. The same report has that rate
   too: 32.9% in 2018, when the average over all labor income was 27.1% (Table B-1, p. 41). The code's
   comment says the opposite.
3. **People above the Social Security maximum pay other rates.** Their last dollar owes more income tax
   than the average dollar, and only the Medicare part of the payroll tax. Three pages tax exactly those
   wages with the average rate.
4. **People respond to a tax that their next dollar does not owe.** Raising the maximum to cover 90% of
   earnings adds a fixed amount to the tax of everybody above the new maximum. They owe 55% of the
   new tax by Social Security's table of wages for 2025. Moving a dollar of their pay into benefits
   saves none of it. The rule has them move pay all the same. Under a higher Social Security rate the
   same holds for everybody above the maximum, who owe 18%.
5. **The new tax is not taken off the lower pay itself.** When a 12.4% tax makes pay fall, the 12.4% is
   lost on that part as well. This matters for the changes to the maximum and hardly at all for a
   one-point tax.

There is also a double count. The two options that follow the Social Security actuaries' yearly paths
take off Social Security tax on lower pay, and the actuaries have done so already: in their table a rise
of one point brings in 0.95 points (`ocact_provisions_2026_annual.csv`, E1.10, 2037).

And then the four comparisons this began with.

| Comparison | What CBO's page says | What is run |
|---|---|---|
| `cbo2019_opt18_hi_payroll_1pp`, `_2pp` | Half on employers and half on employees; total compensation stays the same, so other pay falls ([CBO, option 18](https://www.cbo.gov/budget-options/54804)) | All on employees |
| `cbo2021_opt15_hi_payroll_1pp`, `_2pp` | Half on each ([CBO, option 15](https://www.cbo.gov/budget-options/56860)) | All on employees |

CBO's options of 2022 and 2024 are paid by employees alone, so those four are right as they are.

## 2. Method

One statement of CBO's carries all of it: total compensation does not change. For each dollar of new
tax, this is what other taxes lose.

    lost = s * f * (m + n*t)
         + n * E * [ (1 - s) / (1 - m + e)  +  s / (1 + e) ] * (m + t)

| Letter | Meaning |
|---|---|
| `s` | The employers' share of the new tax |
| `f` | How much of each dollar that employers pay comes out of taxed wages |
| `m` | Income tax and both halves of the payroll tax on the last dollar of wages; `e` is the employers' half in it |
| `t` | The rate of the new tax |
| `n` | 1 if the new tax reaches the last dollar of the person's wages, 0 if not |
| `E` | How strongly pay moves into untaxed forms. It stays at 0.25, an assumption, and this plan does not touch it |

The first line is lower pay. The second is pay that moves into benefits. What a worker keeps of a dollar
of cost paid as wages is `(1 - m + e) / (1 + e)`. The employees' half of a new tax lowers the top of that
fraction, and the employers' half raises the bottom, so the second moves less pay. Both lines are
averages over the people who pay, weighted by what they pay.

**The tax on the last dollar, by who is reached:**

| Who | Income tax | Payroll tax, both halves | `f` |
|---|---|---|---|
| Everybody, for a tax on all wages | CBO's yearly rate on labor income, times 21.9 / 18.5 | CBO's yearly rate, times 11.0 / 8.7 | 27.1 / 32.9 |
| Below the maximum | Worked out here | 15.3%, or 2.9% in jobs outside Social Security | 27.1 / 32.9 |
| Above the maximum | Worked out here | 2.9%, and 0.9% more above $200,000 ($250,000 for a couple) | `1 / (1 + e + n*s*t)` |

- The four ratios are Table B-1's rates on reported wages over its rates on all labor income, for 2018.
  With them `f * m` comes within a tenth of a point of CBO's own yearly rate.
- Below the maximum the cost is spread over wages and benefits. CBO's 2018 page has both of them fall.
  The actuaries' 0.95 fits a share of about four fifths in wages. If all of it came out of wages, their
  table would read 0.94.
- Above the maximum all of it comes out of wages, and employers save their own tax on the wages that
  fall. That nothing comes out of benefits is an assumption: a health plan costs the same for
  everybody, and pension rules stop counting pay at a limit.
- For a comparison on a projection older than June 2024, the rates are June 2024's, which has the same
  law. Years before 2024 take 2024's.

**Income tax on the last dollar, worked out here.** CBO prints no rate by earnings that fits.

1. Whose wages: the household file gets one more column, the wages of the second spouse, from the same
   Census survey. The Social Security maximum is each person's, and the file has only the couple's sum.
   The file has 10.4 million people above the 2023 maximum, and Social Security's table has 10.9 million.
2. Which rate: the income tax of the returns behind the SALT and AMT calculations, with 1% less wages,
   in each year and on the law of the projection. It is a curve by income for each filing status. It
   includes the AMT and the older law's limits on deductions. It leaves out credits and the income limit
   on the SALT cap.
3. How they are averaged: by classes of a person's own wages, with Social Security's table for the
   weights, the one that prices the tax itself. The file's own weights would not do. It counts business
   income as wages at the top, so above $500,000 it has twice the wages that Social Security has.

For the two options on the actuaries' paths, the first line leaves out Social Security tax, which is
in the paths.

**The four comparisons.** `CBOScore` gets a field for the employers' share. The rule and the four rows are
entered in one commit and first scored in a later one, as for every input of an option check.

**What I did not choose.** The Joint Committee publishes a yearly offset of 22% to 25% for excise taxes and
tariffs. CBO says that the number for excise taxes is not the one for payroll taxes
([CBO, 2009](https://cbo.gov/sites/default/files/cbofiles/ftpdocs/96xx/doc9618/01-13-25percentoffset.pdf),
p. 5). By hand it would also put the four Medicare rows within 2% of CBO, which is a reason to stay
away from it.

## 3. What I expect

I know the direction of nearly all of this in advance. The ratios of the tax on all wages are printed, so
those eight rows can be worked out by hand. For the rest I took a guess at the income tax rate from the
brackets: 31% to 35.5% above the maximum, 32.5% to 36.5% above $250,000, 23% to 29% between the maximum
and the 90% level, 14% to 21% below the maximum, and one and a half to three points more under the older law.

**Pages**, in billions for 2026 to 2035:

| Page | Today | Expected |
|---|--:|--:|
| End the maximum (`ss-cap-eliminate`) | -2,023.4 | -1,880 to -1,730 |
| Tax above $250,000 (`ss-donut-250k`) | -1,794.7 | -1,635 to -1,505 |
| Maximum at 90% of earnings (`ss-cap-90pct`) | -835.8 | -945 to -885 |
| New state and local workers (`ss-cover-state-local`) | -110.2 | -138 to -126 |
| Rate to 13.4% (`ss-payroll-rate-13-4`) | -349.8 | -408 to -378 |
| A 1% tax on all wages typed into Ask | -1,447.5 | -1,443 to -1,435 |

**Comparisons** (over means a larger amount than the published one):

| Comparison | Gap today | Expected |
|---|--:|--:|
| `cbo2019_opt18_hi_payroll_1pp`, `_2pp` | 12% over, both | 3% to 6% under |
| `cbo2021_opt15_hi_payroll_1pp`, `_2pp` | 14% and 15% over | 2% to 5% under |
| `cbo2023_opt15_new_payroll_1pct`, `_2pct` | 8% over, both | 6% to 7% over |
| `cbo_opt61_new_payroll_tax_1pct`, `_2pct` | 8% over, both | 5% to 6.5% over |
| `ss_eliminate_cap` | 10.9% over | 3% over to 5% under |
| `ss_donut_250k` | 17.1% over | 4% over to 5% under |
| `ss_cap_90_pct` | 10.5% over | 15% to 22% over |
| `ss_cover_state_local` | 16.5% under | 4% over to 4% under |

The eight payroll checks average 10.7% today and should come to about 5%, which takes all 45 option checks
from 9.3% to about 8.3%. The real-policy checks should stay near 31%. One comparison gets clearly worse,
the 90% maximum. The rule there is right about who responds, so the gap will be reported as it is.

That most rows come closer proves little, because I could see it coming. The reasons to do this are
the definitions in CBO's report and the arithmetic of who pays.

**Nothing else moves.** The net investment income tax keeps CBO's own figure. All other pages and rows
have to be the same to the last digit.

## 4. What would show a mistake

- **CBO's rate on all wages.** The curve and the household file, run for everybody's wages, should come
  within two and a half points of CBO's rate on wages (income tax alone, 21.8% in 2026 on today's law and
  24.5% on the older one). The curve leaves credits out, so it cannot match exactly.
- **The statute.** Above $1 million the rate has to be close to 37%, or 39.6% under the older law. A
  few points more or less can come from the AMT.
- **CBO's own offset.** In its December 2026 volume CBO says that its main table for ending the maximum
  counts lost income tax, and that a table in the appendix leaves it out
  ([CBO, option 49](https://www.cbo.gov/budget-options/62996)). The difference is CBO's income tax loss for
  exactly these wages. I have not looked it up, and will after the first run. It is a check and changes
  nothing.
- **A page outside its range** is a miss and gets reported as one.

## 5. Outcome (added on December 28, 2026)

Run once, at commit `d044d1c6`. Nothing in the method was changed after it. The five pages and the twelve
comparisons are inside their ranges, and nothing else moved: the other 69 pages and 119 comparisons
are the same to the last digit.

**Pages**, in billions for 2026 to 2035:

| Page | Before | Expected | Result |
|---|--:|--:|--:|
| End the maximum | -2,023.4 | -1,880 to -1,730 | **-1,766.2** |
| Tax above $250,000 | -1,794.7 | -1,635 to -1,505 | **-1,552.5** |
| Maximum at 90% of earnings | -835.8 | -945 to -885 | **-902.8** |
| New state and local workers | -110.2 | -138 to -126 | **-130.6** |
| Rate to 13.4% | -349.8 | -408 to -378 | **-390.6** |
| A 1% tax on all wages typed into Ask | -1,447.5 | -1,443 to -1,435 | **-1,438.7** |

**Comparisons:**

| Comparison | Gap before | Expected | Result |
|---|--:|--:|--:|
| `cbo2019_opt18_hi_payroll_1pp` | 12.2% over | 3% to 6% under | **4.4%** under |
| `cbo2019_opt18_hi_payroll_2pp` | 12.3% over | 3% to 6% under | **4.8%** under |
| `cbo2021_opt15_hi_payroll_1pp` | 14.5% over | 2% to 5% under | **3.1%** under |
| `cbo2021_opt15_hi_payroll_2pp` | 15.2% over | 2% to 5% under | **3.0%** under |
| `cbo2023_opt15_new_payroll_1pct` | 7.8% over | 6% to 7% over | **6.2%** over |
| `cbo2023_opt15_new_payroll_2pct` | 8.2% over | 6% to 7% over | **6.6%** over |
| `cbo_opt61_new_payroll_tax_1pct` | 7.5% over | 5% to 6.5% over | **5.6%** over |
| `cbo_opt61_new_payroll_tax_2pct` | 8.1% over | 5% to 6.5% over | **6.1%** over |
| `ss_eliminate_cap` | 10.9% over | 3% over to 5% under | **3.3%** under |
| `ss_donut_250k` | 17.1% over | 4% over to 5% under | **2.1%** under |
| `ss_cap_90_pct` | 10.5% over | 15% to 22% over | **16.5%** over |
| `ss_cover_state_local` | 16.5% under | 4% over to 4% under | **0.9%** under |

The eight payroll checks average 5.0% (10.7% before) and all 45 option checks 8.3% (9.3%). The real-policy
checks average 30.5% (31.0%).

### The checks from section 4

- **CBO's rate on all wages.** The income tax worked out here for everybody's wages is within 0.55 points
  of CBO's rate on wages in every year of the February 2026 projection, 0.61 on January 2025's and 0.24 on
  June 2024's. I had allowed two and a half.
- **The statute.** Above $1 million the rate is 37.0% on today's law and 40.0% on the older one.
- **My guesses at the rates** hold for today's law: 34% to 35% above the maximum, 35% to 36% above $250,000,
  28% to 29% between the maximum and the 90% level, and 18% to 19% below the maximum. Under the older law I
  had guessed one and a half to three points more. Between the maximum and the 90% level it is four.
- **CBO's own offset could not be read.** The table in the appendix gives the change in revenue for
  2056 and 2100 alone. What CBO takes off in these ten years is still unknown.

### Two of the close totals are partly two differences that cancel

I looked at the three proposals on the maximum year by year, because close totals need the most doubt.

| | First year, here and CBO | The nine years after it | Growth from the second year, here and CBO |
|---|--:|--:|--:|
| End the maximum | 118.6 and 54.4 | 6.9% under | 3.6% and 2.6% |
| Tax above $250,000 | 78.4 and 35.7 | 5.2% under | 7.3% and 5.8% |
| Maximum at 90% of earnings | 56.7 and 22.5 | 12.2% over | 3.9% and 1.8% |

The first fiscal year takes nine months of a year's tax. Pay passes the maximum late in the calendar year, so
less than that arrives by the end of September. That is not all of it. CBO's tax of 1% on all wages, which has
no maximum, starts slowly too: its first year is 48% of its second, and the calculator's 73%. With CBO's first
year the first two would be 5% to 7% under and the third still 12% over. The calculator had this fault before,
and this work does not mend it. It goes on the roadmap, and the pages say it.

**Wages above the maximum may be too few.** The Social Security actuaries' own table for ending the maximum
comes to $284 billion in 2027 and $428 billion in 2036 (E2.1, calendar years, with some lower pay taken off
already). The calculator has $262 billion and $365 billion before it takes anything off, 8% and 15% less.
Social Security's table of wages leaves out self-employment, and its shape is held as it was in 2025.

### What this does not show

That eleven rows came closer is weak evidence, as section 3 said it would be. What the change rests on is
CBO's definitions and the arithmetic of who pays. How strongly pay moves into benefits (0.25) is an
assumption for everybody, and the results lean on it: with 0.40, CBO's 1% tax of 2024 would be 4.0% under
where it is 5.6% over.

### Texts and limits

- The pages on ending the maximum and on the tax above $250,000 say that their totals agree with CBO better
  than their years do. The page on the 90% maximum says that its amounts grow about twice as fast as CBO's.
- Three notes on gaps came out (`cbo2021_opt15_hi_payroll_2pp`, `ss_cover_state_local` and `ss_donut_250k`),
  because the gaps are below 15% now. One on `ss_cap_90_pct` is new and waits for the owner.
- The limit for payroll checks comes down from 14% to 7%. No limit was loosened.
- The cross-check with two open-source models has the calculator 26.5% below Tax-Simulator for ending the
  maximum, after responses (15.8% before). The three take different losses off: 40% of the new tax here,
  15% there and 1% in Tax-Calculator. Before any response they are within 5% of each other.
- ERR-2026-041 is the correction notice.
