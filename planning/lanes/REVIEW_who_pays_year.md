# "Who pays" on the tax law and the incomes of the year it shows

Written on December 29, 2026, 09:18 UTC, before any new table was worked out. This is the item "Who pays" on the law of its
year in [`planning/ROADMAP.md`](../ROADMAP.md). It starts from the branch of pull request 477.

## 1. What is wrong today

The site splits 21 of its scores with a calculation on families, made from the Census Bureau's survey of 2023 incomes.
**Most of these tables set the tax law of 2025 on the incomes of 2023.** From 2023 to 2025 income per return grows by 14%
(CBO, February 2026), so the law is too generous for those incomes: the standard deduction of a couple, $30,000, should be about
$26,300 beside them, and the top rate should start at $660,000 instead of $751,600.

| Pages | The law their tables compare | What is wrong with it |
|---|---|---|
| eight on rates and on added taxes above a typed threshold, one of them archived, and the archived child credit | 2025's, from before the law of July 2025 | too generous for incomes of 2023, and without the new cap on state and local taxes, the new minimum tax, the limit in the top bracket, the two rules on gifts and the deduction for people of 65 and over |
| two on the cap on state and local taxes and two on ending a deduction | the same, with the cap of 2026 or 2030 | the cap is in dollars of 2026 or 2030 and the incomes are those of 2023, so too few people reach it |
| the surtax bills S. 4306 and S. 4083 | the bill's thresholds, lowered to 2023 incomes | the rest of the law, which matters little here |
| the tax cut of S. 4083 | the rates, the standard deduction and the child credit of 2026, lowered to 2023 incomes | the old cap of $10,000 and none of the new deductions |
| five on payroll taxes and the tax on investment income | the year's own limits, lowered to pay of 2023 | nothing in the split |

All 21 print their income cutoffs in dollars of 2023 beside amounts for 2026, 2027, 2028, 2030 or 2035.

Four other places use the same calculation:

- **"With economic feedback".** What people keep of one more dollar of pay comes from the law of 2025 with incomes of 2023.
- **The second estimate under "Other scoring models"** takes one year at incomes of 2023 and counts it ten times. It also leaves out
  everybody's itemized deductions, so it differs from the total that the page's own "Who pays" section quotes for the same calculation.
- **Build's overlaps** hold the cap on state and local taxes at $10,000, which is the law from 2030 on. Up to 2029 it is about $40,000.
- **The comparison with eight published tables** runs like the pages, with the law of 2025 also for the tables of 2019 and 2021.

## 2. What I had seen before writing this

- The two pages on ending a deduction, on the rates, the standard deduction and the child credit of 2026 lowered to the file's incomes:
  the top fifth would pay 86% for state and local taxes and 87% for mortgage interest, and the average gaps to the Joint
  Committee's table over six rows would be 1.2 and 1.1 points instead of 3.1 and 2.1
  ([`REVIEW_end_two_deductions.md`](REVIEW_end_two_deductions.md), sections 13 and 14). Those runs had none of the new
  deductions and limits.
- Today's 21 tables, CBO's tax parameters by year, and CBO's and the IRS's totals of the income tax. No other table on a new law.

## 3. The method

**The families.** Deductions are filled in at the incomes of 2023, where the IRS's tables are. Then every kind of income and every
deduction of a family is multiplied by CBO's growth of income per return from 2023 to the year, and its weight by the growth
of returns. The scores of the pages on deductions use the same two numbers.

**The law** is today's law of the year, in that year's own dollars. One calculator for one year has all of it:

- CBO's rates, brackets, standard deduction, additions for age, the smaller deduction of dependents, the child credit and the earned
  income credit for each number of children;
- the brackets for gains and dividends and the minimum tax as in `salt_itemizers.py`: 2023's gains brackets raised with prices, CBO's
  exemption and phase-out, and from 2026 the faster phase-out of the law of July 2025;
- the cap on state and local taxes of the year, with its smaller amount at high incomes;
- from 2026 the limit that takes 2/37 of itemized deductions in the top bracket, the floor of 0.5% of income under itemized gifts, and
  up to $1,000 of gifts ($2,000 for couples) beside the standard deduction, for each return's own gifts;
- from 2025 to 2028 the deduction for people of 65 and over;
- two deductions that the survey does not show, at the average of a family's class, as the scores have them: the one for business income by
  class of income and filing status (IRS, 2023), and up to 2028 the ones for tips, overtime and car loans together by three bands
  of income (the Treasury's claims for 2025), over families without anybody of 65 or more.

What is fixed in dollars by law stays fixed: the thresholds of the tax on investment income, the child credit's phase-out, the floor
of the cap.

**A proposal** then states only what it changes, in the year's dollars. A threshold typed in 2023 dollars rises with income per
return, as in its score. The amounts of a bill are the bill's own. The archived page on the rates of 2017 compares today's rates with
those that would have come back, both of the year.

**The year** is the one the table shows. Cutoffs, averages, tax rates and the calculation's own total are all for that year. The payroll
tables keep their split. Their pay is raised with CBO's average wage and their incomes like everybody's.

**The published tables.** The two for 2026 are compared with 2026. The four on the income tax of 2019 and 2021 are compared with 2023, the
file's own year, when the 2017 law's rates, child credit and $10,000 cap applied as in 2019. The two on payroll taxes keep their years.

**The economic view** keeps counting in 2023 dollars. Only the tax of each family changes: it is worked out on the year's incomes and law and
divided by the growth of incomes.

**The second estimate** becomes the total of the page's own "Who pays" calculation, times the years. It still says nothing about pages on an
itemized deduction, whose amounts come from the same IRS tables as the score.

**Build's overlaps** add up the ten tax years 2026 to 2035, each with its own law and incomes. Because each year now has its own cap, the
overlap of the page that keeps the $40,000 cap can be measured too.

**Sources.** Nothing new is typed in. All amounts are already in the repository, with their documents: CBO's tax parameters and income projection of
February 2026, the IRS's tables of 2023, the Treasury's claims for 2025, and the statute for amounts that are fixed in dollars.

## 4. What stays, and what is left out

- **No score moves**, and no error range, target or comparison of a score.
- The credits scored family by family and the page on S. 4042 have tables on their own year already. The five tables made from IRS classes and
  the published ones stay.
- `marginal_values.csv`, from which the four temporary deductions are scored, still uses the law of 2025 with incomes of 2023. Changing it moves scores, so
  it needs a plan of its own. The States page stays as it is.
- Left out of the law: the $500 credit for other dependents, credits for education, energy and foreign taxes. They are the same on both sides of
  every table.
- All incomes of a family grow at one rate. CBO expects gains to grow faster than wages, so the file has too few of them in 2026.

## 5. What I expect

**The tables.** The shares of the total in percent. The class of $1 million and more is in dollars of 2023 today and in the year's own dollars
afterwards, so it holds more people. That alone moves its share up.

| Page | Top fifth now | expected | $1 million and more now | expected |
|---|--:|---|--:|---|
| Rates down 5 points | 72.1 | 69.5 to 72 | 15.5 | 15 to 18.5 |
| Rates down 2 points above $50,000 | 94.1 | 92 to 94.5 | 25.4 | 25 to 30 |
| The 2017 law's rates alone | 79.6 | 76.5 to 79.5 | 17.0 | 16 to 20 |
| Child credit extended (archived) | 47.9 | 45.5 to 49.5 | 0 | 0 |
| 39.6% top rate | 100 | 100 | 79.4 | 82 to 87 |
| 45% top rate | 100 | 100 | 93.1 | 95 to 98 |
| 2 points on incomes above $400,000 | 100 | 100 | 82.7 | 85 to 89 |
| Added taxes from $1 million and up, four pages | 100 | 100 | 99.8 to 100 | 99.9 to 100 |
| No cap on state and local taxes | 99.9 | 99 to 100 | 68.8 | 62 to 72 |
| The $40,000 cap kept, 2030 | 91.5 | 84.5 to 89.5 | 0 | 0 to 1 |
| No deduction for state and local taxes | 88.1 | 85 to 87.5 | 3.8 | 3.5 to 6.5 |
| No deduction for mortgage interest | 87.3 | 85.5 to 88 | 7.7 | 8 to 12 |
| Tax cut of S. 4083 | 1.6 | 1 to 2.5 | 0 | 0 |
| Payroll taxes and the tax on investment income, five pages | | the same to 0.1 point | | higher |

For the tax cut of S. 4083 the second, third and fourth fifths have 13.1, 46.0 and 39.3 now. I expect each within 1.5 points of that. The new
deduction for older people lowers what they can save.

*Why.* Beside incomes, today's calculation has a standard deduction 11% and brackets 16% higher than the law of 2026. With the right ones more
of the income in the middle is taxed, so a cut of all rates gives the middle more. The cap on state and local taxes binds further down, so
its pages reach more people below the top fifth. High rates and surtaxes start at the same place among incomes as before.

**The calculation's own total** for the year, which the page quotes before it scales the table to the score, in billions for 2026 unless said:

| Page | Now, at 2023 incomes | expected | The score's amount for the year |
|---|--:|---|--:|
| Rates down 5 points | −544.7 | −630 to −690 | −528.8 |
| Rates down 2 points above $50,000 | −129.9 | −145 to −168 | −140.6 |
| 39.6% top rate | 45.2 | 52 to 59 | 52.3 |
| 45% top rate | 105.4 | 123 to 136 | 124.4 |
| No cap on state and local taxes | −56.1 | −68 to −86 | −68.2 |
| The $40,000 cap kept, 2030 | −30.3 | −42 to −52 | −37.7 |
| No deduction for state and local taxes | 45.3 | 56 to 66 | 50.6 |
| No deduction for mortgage interest | 33.7 | 43 to 50 | 40.4 |
| Tax cut of S. 4083 | −124.1 | −136 to −152 | −113.9 |

So for the cut of all rates and for S. 4083 the page will show a second figure a fifth to a third above its score. The incomes of 2023 have hidden that
until now.

**The eight published tables**, average gap in points of the total:

| Table | Now | expected |
|---|--:|---|
| The 2017 law's rates, 2019 | 0.2 | 0.2 to 1.0 |
| Its child credit, 2019 | 1.4 | 0.8 to 2.2 |
| Payments and credits of 2021 | 2.8 | 2.0 to 3.5 |
| Ending the SALT cap, 2019 | 3.6 | 3.4 to 4.8 |
| Ending the SALT deduction, 2026 | 1.6 | 0.6 to 1.3 |
| Ending the mortgage deduction, 2026 | 1.1 | 0.5 to 1.0 |
| Payroll taxes of 2025, and a higher Social Security maximum | 0.8 and 3.5 | the same |

The table on the end of the cap probably gets worse. With the smaller standard deduction of 2023 more families below $500,000 itemize, and the file
already has too many of them who gain.

**The income tax itself.** The calculator was never held against the total of the income tax. I expect the tax before credits, with the minimum tax, within
−3% and +8% of CBO's $2,274.8B for 2023 and $2,754.2B for 2026, and 14 to 17 million itemized returns in 2023 (CBO has 15.1 million) and
21 to 25 million in 2026 (CBO has 21.9 million, the Joint Committee 23.0 million).

**The economic view.** What a changed economy returns to the budget moves by less than a quarter or by less than $10B over ten years, whichever is more, on each
page. On the four pages about itemized deductions that amount is small and its sign may change. The check beside CBO's paper on work moves by less than a tenth
of itself, and the three others not at all.

**The second estimate** rises by 5% to 30% on the pages on rates, on added taxes and on the two bills, because of the incomes of 2026, and by up to 8% either way
on the credits, whose amounts are fixed in dollars.

**Build's overlaps**, in percent of the page named first:

| Pair | Now | expected |
|---|--:|---|
| 39.6% rate, no SALT cap | −10.4 | −8 to −12 |
| 39.6% rate, limit on gifts | +5.3 | +4 to +6 |
| 39.6% rate, no mortgage deduction | +1.2 | +0.5 to +1.7 |
| 39.6% rate, no SALT deduction | +0.7 | +0.3 to +1.3 |
| No mortgage deduction, limit on gifts | −1.8 | −0.8 to −2.6 |
| No SALT cap, limit on gifts | −0.7 | −0.2 to −1.6 |
| No SALT deduction, limit on gifts | −1.5 | −0.5 to −2.5 |
| 39.6% rate, $40,000 cap kept | not measured | 0 to −2 |
| $40,000 cap kept, limit on gifts | not measured | −2 to +2 |

**The labels on Build.** None changes. The closest is the page that ends the deduction for state and local taxes: its top fifth is 28 points above a proportional
tax, and the label needs 25.

## 6. What would show that the method is wrong

- If all incomes and all dollar amounts of the law are multiplied by one number, no share may move. A test holds that.
- For 2025 the year's calculator has to have the brackets, gains brackets and minimum tax that the IRS published, which the household calculator has
  typed in. A test holds that too.
- If the income tax for 2023 misses CBO's or the IRS's total by more than 10%, something is wrong in the file or in the law, and I look for it before
  anything is exported.
- If the gap to either of the two tables for 2026 grows, the reason for this piece of work is gone, and I say so.

Nothing in the method is changed to bring a comparison closer.

## 7. Outcome

Written on December 29, 2026, 10:58 UTC, after the export. The method is the one of section 3, and nothing in it was changed after the first run.

**No score moved**, and none of the 133 comparisons of a score: every page and every row of the export equals the one before.

**The tables.** Shares of the total in percent, now:

| Page | Top fifth | Expected | $1 million and more | Expected |
|---|--:|---|--:|---|
| Rates down 5 points | 72.04 | 69.5 to 72 | 17.2 | 15 to 18.5 |
| Rates down 2 points above $50,000 | 94.4 | 92 to 94.5 | 28.4 | 25 to 30 |
| The 2017 law's rates alone | 78.6 | 76.5 to 79.5 | 18.2 | 16 to 20 |
| Child credit extended (archived) | **45.4** | 45.5 to 49.5 | 0 | 0 |
| 39.6% top rate | 100 | 100 | 85.7 | 82 to 87 |
| 45% top rate | 100 | 100 | 97.3 | 95 to 98 |
| 2 points on incomes above $400,000 | 100 | 100 | 87.7 | 85 to 89 |
| Added taxes from $1 million and up, four pages | 100 | 100 | 100 | 99.9 to 100 |
| No cap on state and local taxes | 99.9 | 99 to 100 | 67.9 | 62 to 72 |
| The $40,000 cap kept, 2030 | 85.9 | 84.5 to 89.5 | 0 | 0 to 1 |
| No deduction for state and local taxes | 85.1 | 85 to 87.5 | 3.8 | 3.5 to 6.5 |
| No deduction for mortgage interest | 86.2 | 85.5 to 88 | 9.0 | 8 to 12 |
| Tax cut of S. 4083 | **0.3** | 1 to 2.5 | 0 | 0 |

The fifths of the five pages on payroll taxes and investment income are the same to 0.1 point. The second, third and fourth fifths of S. 4083's
tax cut have 13.5, 46.9 and 39.3.

**The calculation's own total** was where I missed most. Five of nine came out below their range, and closer to the score than I had expected. The amounts
are billions of dollars of tax a year, and minus is less tax:

| Page | Own total | Expected | The score's amount for the year |
|---|--:|---|--:|
| Rates down 5 points | −647.9 | −630 to −690 | −528.8 |
| Rates down 2 points above $50,000 | −152.7 | −145 to −168 | −140.6 |
| 39.6% top rate | 52.6 | 52 to 59 | 52.3 |
| 45% top rate | **121.5** | 123 to 136 | 124.4 |
| No cap on state and local taxes | −70.4 | −68 to −86 | −68.2 |
| The $40,000 cap kept, 2030 | **−37.8** | −42 to −52 | −37.7 |
| No deduction for state and local taxes | **49.8** | 56 to 66 | 50.6 |
| No deduction for mortgage interest | **40.9** | 43 to 50 | 40.4 |
| Tax cut of S. 4083 | **−126.2** | −136 to −152 | −113.9 |

For the four pages on itemized deductions the two calculations now agree within 4%. They share the IRS's deductions by class of income, so this
is a check on the household file and not on the scores.

**The eight published tables**, average gap in points of the total:

| Table | Before | Now | Expected |
|---|--:|--:|---|
| The 2017 law's rates, 2019 | 0.2 | 0.5 | 0.2 to 1.0 |
| Its child credit, 2019 | 1.4 | 1.4 | 0.8 to 2.2 |
| Payments and credits of 2021 | 2.8 | 2.8 | 2.0 to 3.5 |
| Ending the SALT cap, 2019 | 3.6 | 4.3 | 3.4 to 4.8 |
| Ending the SALT deduction, 2026 | 1.6 | 0.7 | 0.6 to 1.3 |
| Ending the mortgage deduction, 2026 | 1.1 | **0.4** | 0.5 to 1.0 |
| Payroll taxes of 2025, and a higher Social Security maximum | 0.8 and 3.5 | 0.8 and 3.5 | the same |

Two of them got worse. For the end of the SALT cap the calculation gives families below $500,000 44% of the tax cut (42% before), where the Joint
Committee gives them 29%.

**The income tax itself** (section 6). None of the four signs of a wrong method showed:

- Multiplying all incomes and all amounts of the law by one number moves no share. The one exception is the child credit's phase-out, whose steps of
  $1,000 are typed in. It can move a family's tax by up to $50.
- For 2025 the brackets and the minimum tax are the typed ones to the dollar, and the brackets for gains are within 0.15%.
- The tax before credits is $2,272.2B for 2023 (CBO $2,274.8B), $2,767.4B for 2026 ($2,754.2B), $3,284.1B for 2030 ($3,298.8B) and $4,030.1B for
  2035 ($4,034.0B). In every class above $50,000 the tax of 2023 is between 0% and 6% over the IRS's. The calculator leaves out some credits, so it
  should be a little over.
- The gaps to both tables for 2026 fell.

There are 15.2 million itemized returns in 2023 (CBO has 15.1) and 21.8 million in 2026 (21.9), but 12.3 million in 2030 (22.6) and 13.3 million in 2035
(28.0). CBO lets deductions grow faster than incomes after 2029, and here they grow with incomes. The scores of these pages have the same gap.

**The economic view.** A page's total with feedback moves by at most $13.7B. The feedback moves by less than a quarter or $10B on every page but two: it
falls from $66.9B to $49.2B for S. 4083's tax cut (27%), and rises from $0.8B to $11.1B for the end of the deduction for state and local taxes. The
check beside CBO's paper on work moves from 0.601% to 0.609% (CBO 0.56%), and the other three do not move.

**The second estimate** missed on five of 15 pages. I expected 5% to 30% more on rates, added taxes and the two bills, and got 3% for the 45% rate, 2%
for S. 4042 and 2% less for S. 4083's tax cut. I expected up to 8% either way on the credits, and got 10% more for the archived child credit and 18%
less for workers without children.

**Build's overlaps** are all inside their ranges:

| Pair | Before | Now |
|---|--:|--:|
| 39.6% rate, no SALT cap | −10.4 | −10.4 |
| 39.6% rate, limit on gifts | +5.3 | +4.6 |
| 39.6% rate, no mortgage deduction | +1.2 | +1.0 |
| 39.6% rate, no SALT deduction | +0.7 | +0.5 |
| No mortgage deduction, limit on gifts | −1.8 | −1.2 |
| No SALT cap, limit on gifts | −0.7 | −0.7 |
| No SALT deduction, limit on gifts | −1.5 | −0.6 |
| 39.6% rate, $40,000 cap kept | not measured | −0.01 |
| $40,000 cap kept, limit on gifts | not measured | +0.06 |

Build does not list the page that keeps the $40,000 cap, so its two overlaps are in the export and nowhere on the site. Thirteen sets of three or four
of these proposals were scored together. Eleven are within 0.8% of what the pairs add up to. The other two nearly cancel, so a small difference is a
large part of the sum: the 39.6% rate with no SALT cap and no mortgage deduction loses $22.4B of tax together and $25.3B by pairs. That is 13% of the
total and 0.13% of what the three move. `tests/test_package_joint_export.py` names both sets and holds them to 0.5% of what their parts move.

**The labels on Build.** I expected none to change, and two did. The top fifth pays 85.1% of an end to the deduction for state and local taxes and 86.2% of
one to the deduction for mortgage interest. A proportional tax would put 61.7% on it, so the two are 23.4 and 24.5 points above, and "strongly progressive" needs
25. They are "progressive" now. The limit was not moved for them. CBO's shares for 2019, 78% and 84% of households' tax breaks beside a line of
48%, would still give the higher label. Because of it the Egalitarian starting package no longer ends the deduction for state and local taxes. It has eight
proposals and still passes its target at list prices, by 4%. The other four packages have the same proposals as before.

**Speed.** The table, the economic view and the second estimate of one page take about 0.53 seconds here, where they took about 0.66.

**What this turned up and did not fix.**

- A change of the tax rates is added after the credits and the minimum tax. For 5 points less in every bracket that gives −$647.9B. With the points
  taken off the brackets themselves the same families give −$554.9B, close to the score's −$528.8B. The roadmap has it as a piece of work of its own.
- All incomes grow at one rate, so taxable gains and dividends are $1,267B in 2026 where CBO has $1,845B, and other taxable income is $12,995B where CBO
  has $12,400B.
- The tax on investment income comes to $50.8B for 2023, and CBO has $35.9B. It is in no table's change, only in the tax rates before and after.
- The minimum tax adds about $1B a year to the regular tax, and CBO has $5B to $8B.
- The household calculator puts no limit on investment income for the earned income credit.
- On the household file the 28% limit on what a gift is worth raises about half of what its page says.
- The four temporary deductions are still scored with the calculator's typed law of 2025 (section 4).
