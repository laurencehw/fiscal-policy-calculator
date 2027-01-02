# Who claims the deductions for tips and overtime, by pay

Written on January 2, 2027, 12:39 UTC, before any table by pay, chance or score was computed. I had read today's
figures, the documents named below, and the number of people in three of the survey's months who were asked about
their pay (about 10,000 a month, 56% of them paid by the hour). Nothing else.

## 1. What is wrong

Two pages price keeping a deduction of the 2025 law after 2028, for tips and for the premium part of overtime pay
([plan](REVIEW_temporary_deductions.md)). The Treasury has counted the claims for 2025 in three bands of income. Inside a
band every return with enough pay has the same chance of a claim, and every claim is equally large. Both are
assumptions, and both are wrong in a known direction:

- **Tips** are common in jobs with low pay, where a deducted dollar saves little tax or none.
- **Overtime** pay goes to people paid by the hour who work full weeks. They are rare among the lowest paid, who work
  part time, and among the highest paid, who have salaries. Overtime is also worth more to somebody with a higher hourly wage.

The roadmap said that the Census Bureau's survey could replace the assumptions. It asks a quarter of its households about
pay, hours and occupation. For tips I found something better today: a table that the Treasury made from tax returns.

## 2. Sources

All read on January 2, 2027.

| What | Where | What I take |
|---|---|---|
| Current Population Survey, 11 monthly files of 2025 (October had no survey) | https://www2.census.gov/programs-surveys/cps/datasets/2025/basic/ | Weekly pay, hourly wage, hours worked last week, occupation, weights of the people who were asked about pay |
| The layout of these files | `2025_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt` in the same folder | Where each item stands |
| Treasury, proposed rule on occupations with tips, September 22, 2025, Table A (Office of Tax Analysis, tax year 2023) | https://www.federalregister.gov/documents/2025/09/22/2025-18278/ and its copy https://public-inspection.federalregister.gov/2025-18278.pdf | For each of 68 occupations: the share of employees with at least $100 of reported tips, and their tips as a share of their wages |
| Census Bureau, occupation codes with their SOC codes | https://www2.census.gov/programs-surveys/cps/methodology/Occupation%20Codes.pdf | Which code of the survey is which occupation of the table |
| Treasury, press release sb0553, July 2, 2026 | https://home.treasury.gov/news/press-releases/sb0553 | The claims of 2025, as today |
| 26 U.S.C. 224 and 225 | read on January 1 | The largest deduction: $25,000 of tips on a return, $12,500 of overtime ($25,000 for couples) |

The owner allowed the eleven monthly files on January 2. They stay out of the repository. Two small tables go in: the
Treasury's Table A as printed, and one line for each twentieth of workers by pay.

## 3. The method

**Workers by pay.** Employees in the survey are ranked by usual weekly pay, overtime and tips included, and cut into 20
groups of the same size. Everybody with pay in the household file of 2025 is ranked by the pay of the year and cut in the
same way. A person in the file gets the figures of the group with the same rank. So low pay for a year counts the same
whether it comes from few hours or from few weeks, which is an assumption.

**Tips.** In each group the chance of tips is the average of the Treasury's shares over the occupations of its people. The
size of a claim, as a share of pay, is the average of the Treasury's second figure, weighted by the pay of the people with
tips. An occupation counts where the survey has a code for it. Where the survey's code is much wider than the occupation
(casino cashiers among all cashiers, drivers who sell among all truck drivers, tattoo artists among all artists) it is left out. Where
one code holds two occupations of the table, it takes the one with the larger share of all tips.

**Overtime.** In each group the chance goes with the share of people who are paid by the hour and worked more than 40 hours
in their main job in the week of the survey. The size of a claim, as a share of pay, is half the hourly wage for every hour
above 40, over the weekly pay of these people. Farm workers are left out, because federal law does not give them overtime pay. So are
people with a salary, although some of them can have overtime pay: the survey does not say who. Two assumptions: everybody
who gets overtime pay gets it in the same share of weeks, and hours above 40 are paid at time and a half.

**On the returns.**
- Each earner of a return has a chance and a size of their own, and either of a couple can claim. Profit from a business of
  one's own counts as pay for tips, as today, and is taken to be the filer's.
- In each of the Treasury's three bands all chances are multiplied by one number, so that the claims are the Treasury's. No chance goes
  above 1. All sizes are multiplied by one number, so that the average claim is the Treasury's after the law's limits.
- The largest deduction that the law allows now counts. With equal claims it did not matter.
- The rest stays: the same returns claim later, tips and overtime grow with CBO's wages, the limits are in dollars, a Social
  Security number is needed, and the tax of a family is computed twice under all of today's law.

**Car loans and older people stay as they are.** The survey has no question on car loans.

**What this does not touch.** For 2025 to 2028 the deductions are part of today's law in the household file and on the returns
behind other scores (`additional_deductions.py`). There the claims are still spread in proportion to income inside a band. To
change that moves many more pages, so it gets its own step on the roadmap.

## 4. Checks that decide nothing

1. The survey's total of overtime premiums for 2025 beside the Treasury's claims (29.0 million of $3,100, which is $90 billion).
2. Tips by occupation in the survey, worked out from Table A, beside the table's own column of each occupation's share of all
   tips. And their total beside the Treasury's claims (7.5 million of $7,000, which is $53 billion).
3. The scores with other readings of the survey:
   - overtime by the survey's own question on who usually gets overtime pay, tips or commissions, outside sales and the
     Treasury's occupations, salaried people included;
   - only people whose pay the Census Bureau did not fill in;
   - a chance that rises with the square root of the share in one week;
   - tips by the survey's question inside the Treasury's occupations;
   - ten groups of pay in place of 20.
4. The part of both tax cuts that goes to the highest fifth of families, beside the Tax Policy Center's figures (21% of the one
   for tips and 47% of the one for overtime in 2026). Today the pages have 12% and 25%.

The estimates of the Tax Policy Center, Tax Foundation, CBO, the Yale Budget Lab and the Census Bureau's working paper SEHSD-WP2026-20
set nothing. None of them may change the method after the run.

## 5. What I expect

Ten-year totals for fiscal 2026 to 2035. Today a dollar of tips saves about 10.6 cents of tax in 2029 and a dollar of overtime 12.8 cents.
I expect 8.5 to 11 cents for tips, because most of them go to single people with $15,000 to $45,000 of pay, and 14 to 17
cents for overtime, because most of it goes to people with $45,000 to $100,000.

| Page or comparison | Today | Expected |
|---|--:|--:|
| `tips-deduction-permanent` | +$46.7B | +$37B to +$49B |
| The same with economic feedback | +$57.3B | +$45B to +$60B |
| `overtime-deduction-permanent` | +$97.9B | +$105B to +$130B |
| The same with economic feedback | +$121.3B | +$130B to +$161B |
| `keep_tips_deduction`, beside CBO's 52.0 | 38.4, 26.1% under | 23% to 42% under |
| `keep_overtime_deduction`, beside CBO's 137.0 | 81.6, 40.4% under | 21% to 37% under |
| Real-policy checks, 79 | 26.4% | 26.2% to 26.6% |
| Highest fifth of families, tips | 12% | 8% to 20% |
| Highest fifth of families, overtime | 25% | 28% to 42% |
| Weeks with overtime pay, for somebody who gets it (check 1) | not worked out | 20% to 50% |

Build's labels for who gains from the two pages can move with "Who pays". No starting package holds either page. No other page and no
other comparison should move. If one does, that is a mistake to find.

## 6. Steps

1. This plan, committed.
2. `scripts/build_tips_overtime_by_pay.py`, which reads the survey and writes the table by pay. The Treasury's table typed in, with the
   survey's code for each occupation.
3. The change in `temporary_deductions.py`, with tests. The run. The checks of section 4.
4. Every text that says "the same chance": the two pages, the methods, the notes on the two gaps, the roadmap, Ask's notes and the rules in
   `CLAUDE.md`. The two notes on gaps were approved by the owner, so new words need a new approval.
5. The export, the outcome in this plan, and a pull request.

## 7. What came out (January 2, 2027)

The method ran once, as section 3 has it. One choice was added while the code was written, before any score was read: no claim
is larger than the pay allows, which is all of the pay for tips and a third of it for overtime. It binds in the lowest of the 20
groups alone, where the survey has people with long weeks and very little usual pay.

| Page or comparison | Before | Expected | Came out |
|---|--:|--:|--:|
| `tips-deduction-permanent` | +$46.7B | +$37B to +$49B | **+$42.2B** |
| The same with economic feedback | +$57.3B | +$45B to +$60B | +$51.8B |
| `overtime-deduction-permanent` | +$97.9B | +$105B to +$130B | **+$125.0B** |
| The same with economic feedback | +$121.3B | +$130B to +$161B | +$154.9B |
| `keep_tips_deduction`, beside CBO's 52.0 | 38.4, 26.1% under | 23% to 42% under | 34.8, 33.0% under |
| `keep_overtime_deduction`, beside CBO's 137.0 | 81.6, 40.4% under | 21% to 37% under | 104.3, 23.8% under |
| Real-policy checks, 79 | 26.4% | 26.2% to 26.6% | 26.3% |
| Highest fifth of families, tips | 12% | 8% to 20% | **23%, outside** |
| Highest fifth of families, overtime | 25% | 28% to 42% | 36% |
| Weeks with overtime pay, for somebody who gets it | not worked out | 20% to 50% | 35% |

A dollar of tips saves 9.7 cents of tax in 2029, and a dollar of overtime 16.3 cents. Both lie in the ranges. Older people and car
loans did not move.

**The miss.** More of the tax cut for tips goes to the highest fifth of families than I expected. I had thought of people with tips as
low earners, and left out how many of them live with somebody who earns more. Ranked by the income on the return, 92% of what the highest fifth
gets goes to couples, and 61% is the claim of the one who earns less. Claims above $100,000 of income are also larger: $12,400 on
average up to $200,000 and $12,800 above, against $6,400 below. The Tax Policy Center has 21%, by a broader measure of income and for
2026.

**The checks that decide nothing.**

1. The extra half of overtime pay comes to $83.5 billion in the survey, 7% under the Treasury's claims. 10.2 million people had some in an
   average week.
2. Tips by the survey and Table A come to $52.5 billion for 3.9 million employees, and the Treasury's claims to $52.5 billion for 7.5
   million returns. The totals agree and the numbers of people don't. Table A counts only people with one job, and the survey's figure has
   nobody with a business of their own. By occupation, waiters have 44% of the tips here and 51% in Table A, bartenders 18% and 15%.
3. Other readings, by what they do to the cost of tax year 2030:

   | Reading | Tips | Overtime |
   |---|--:|--:|
   | The survey's own question on who usually gets such pay | +10% | +4% |
   | Only people whose pay the Census Bureau did not fill in | -5% | 0% |
   | The square root of the chance | 0% | 0% |
   | Salaried people with long weeks too | | 0% |
   | Ten groups and not 20 | 0% | -1% |

4. Without the Treasury's bands the survey would put 86%, 10% and 4% of the claims for tips below $100,000, up to $200,000 and above. The
   Treasury has 90%, 9% and 1%. For overtime it would be 62%, 26% and 12%, where the Treasury has 75%, 21% and 4%. Nobody above the
   income limit of the law has a reason to claim, which explains a part of the last figure.

**An assumption that section 3 did not name.** People who owe no income tax claim as often as others with the same pay. I worked its
size out after the run. 47% of the claims for tips of 2025 are on returns without taxable income, and 6% of those for overtime. If only the
other returns had claimed, tips would cost 26% more in tax year 2030 and overtime 1% more. That would also close about half of the gap to
CBO's estimate for tips, which is no reason to change it. Two facts speak for it. The Budget Lab at Yale
([June 2024](https://budgetlab.yale.edu/news/240624/no-tax-tips-act-background-tipped-workers)) found that 37% of people in jobs with tips owed no
income tax before credits for 2022, when the standard deduction was lower. And the Treasury counted 7.5 million claims, where the survey has 3.9
million people with tips in an average month, so few people can have left the deduction out. The page on tips now gives the size.

**What else is assumed.** People with the same pay have the same chance. Everybody who gets overtime pay gets it in the same share of weeks.
The size of claims follows the survey's pay, and no table of claims by size was found. Pay that is relabeled is left out, as before.

**Labels.** In Build the page on overtime goes from "strong progressive" to "progressive", because less of it goes to low incomes. No starting
package holds either page.
