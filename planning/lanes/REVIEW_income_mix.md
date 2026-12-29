# What the income in the household file consists of

Written on December 29, 2026, 18:30 UTC, before any tax, table or score was computed with the new file.

## 1. What is wrong

"Who pays", the second estimate, the change in work, Build's overlaps and some scores take their families from one file of households.
In each class of income it has as many returns and as much income as the IRS counts for 2023. What that income consists of was
never compared with the IRS until the lane on [the kinds of income](REVIEW_incomes_by_kind.md) found it wrong and left it open.

**In each class of income too much of the money is wages.** Returns of 2023 with an income above zero, in billions of dollars:

| Kind of income | File | IRS | File as % of IRS | $1 million and more: file | IRS |
|---|--:|--:|--:|--:|--:|
| Wages, with unemployment benefits | 11,814 | 10,211 | 116 | 1,429 | 755 |
| Business, rents, estates and trusts | 845 | 1,586 | 53 | 85 | 715 |
| Interest and other dividends | 468 | 476 | 98 | 335 | 200 |
| Qualified dividends | 388 | 334 | 116 | 183 | 141 |
| Net capital gains | 675 | 936 | 72 | 506 | 639 |
| Pensions and withdrawals from accounts | 866 | 1,366 | 63 | 3 | 27 |
| Taxed Social Security | 374 | 527 | 71 | 1 | 6 |

The IRS's figures are those of its Table 1.4 ([2023](https://www.irs.gov/pub/irs-soi/23in14ar.xls)), which the surtax pages use already. There are two reasons.

- **Below $1.5 million** the file is the Census Bureau's survey. People report too little of their pensions, benefits, gains and profits to it. The
  weights that give each class the IRS's returns and income then make up for it with wages.
- **From $1.5 million up** the records are made up. Their share of gains and dividends is the IRS's for the class. All the rest is wages and interest, in the
  proportion of incomes above $10 million. They have no business income, no pensions and no benefits.

What follows from it:

- 40 million people of 65 and over are on returns in the file. The IRS counts 44.3 million on the forms of 2023
  ([Publication 4801](https://www.irs.gov/pub/irs-pdf/p4801.pdf), age boxes for the filer and the spouse).
- Gains and pensions grow most until 2026, and the file has too few of them. So its incomes need one more factor, 1.9% in 2026, to grow as CBO projects.
- Gains and dividends in taxable income are $1,608B in 2026 where CBO projects $1,845B.
- Pay stands for profits at the top. A tax on high incomes then seems to change more people's work than it does.

## 2. The method

1. **The amounts to meet.** For each of the IRS's classes of income, the share of each kind in the class (Table 1.4) times its income. Shares, because the
   kinds add up to a little more or less than the income: a few lines of the form and the adjustments are in no kind.
2. **The survey's classes, up to $1 million.** The weights already meet the IRS's returns and income by filing status in each class, and five more numbers of returns. Now they
   also meet the class's business income, interest, qualified dividends, net gains, pensions and taxed benefits. Wages are what is left. A kind is asked for
   where the IRS's amount is above zero and at least 20 of the survey's rows have it, the limit that the numbers of returns have. The weights move as little as they can, as before.
3. **Made-up records from $1 million up.** The survey has 608 returns between $500,000 and $1 million, 201 between $1 million and $1.5 million, and 28 above. With the amounts of step 2
   the 201 would count for about 21. So the limit below which a class is made up goes from 20 rows to 300. Each made-up record has the whole mix of its
   class: wages, business, interest, dividends, gains, pensions and benefits. Their business income is taken to come from owners who are active in the business, so it is not investment income. That is an assumption, and it only reaches the 3.8% tax.
4. **The incomes of the made-up records** are spread evenly over their class, on the same logarithmic scale as the random draws now. Otherwise one more class
   would reshuffle the draws of the others, and the change would show in the surtax tables as noise.
5. **Gains taxed like wages.** The rates of 0%, 15% and 20% do not reach all net gains. The IRS prints what they were charged on ([Table 3.5](https://www.irs.gov/pub/irs-soi/23in35tr.xls)). Less qualified dividends, that is
   83% to 88% of net gains in every class from $50,000 up. The rest is gains on things held for a year or less, gains with a limit of 25% or 28% of their own, and gains that deductions use up. The file gets a column with the part at the
   lower rates, by class. Below $50,000, where deductions use up most gains before a rate applies, it takes the share of the class from $50,000 to $75,000. The rest is taxed like wages, counts as investment income and
   grows with gains.
6. **Families that file nothing.** The new weights put more older people on returns and fewer others. What is left of the survey's families files nothing, and without a rule
   there would be 66 million people of 65 and over, where CBO counts 58.0 million. Families with children have a rule already (as many children as CBO
   counts). For the others the rule is the survey's own number of families: those that file nothing make up what the returns leave of it, once for families
   with a filer or spouse of 65 or more and once for the rest.
7. **Other years.** Nothing changes in the method. The one more factor is worked out again, and gains at both kinds of rates grow with CBO's gains.
8. **The payroll tables** keep their own second weighting to the IRS's wages, self-employment tax and extra Medicare tax. The made-up records, whose pay it scales, begin
   at $1 million there too.

**Not changed:** the change in work goes by wages, as in [its plan](REVIEW_economic_feedback.md). CBO's paper weights by earnings without saying whether an owner's profits count
([working paper 2026-06](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf), pp. 6 and 7). See section 7. The deduction for business income stays the average of a class.
The numbers of returns with each kind of income are not asked for. They check the result.

Nothing in the method is set to bring a table or a score closer to a published one, and none of the kinds is left out or put in for its effect.

## 3. What I have seen before writing this

To see whether such weights exist I ran steps 1, 2 and 3 for the weights alone, and counted people and returns. I computed no tax, no table and no score from them.

- Every class has a solution. The largest change of a weight in a class is by a factor of 2.9 to 11.5. In the class from $500,000 to $1 million the 628 rows count for 233 (439 now), in that from $200,000 to $500,000
  the 5,501 rows count for 3,126 (3,822 now).
- Returns with each kind, in millions (file now, new file, IRS): wages 133.5, 129.5, 128.6; pensions or withdrawals 25.7, 29.4, 29.5 (the IRS's number is that of pensions, and 16.7 have withdrawals from an account, partly on the same returns); Social Security 28.6, 32.6, 32.1; taxed Social Security 21.8, 26.3, 25.7; gains
  11.9, 13.1, 12.4; dividends 29.6, 30.5, 33.7. Two numbers stay far off: returns with interest (89.3, 90.5, 55.3) and with a profit from a business (12.2, 12.3, 21.4).
- People of 65 and over on returns: 46.6 million, 2.3 million more than the IRS counts.
- With step 6 the file has 174.4 million families in 2023 (176.3 now). 23.5 million of them file nothing (25.4 now): 1.6 million with children, 8.4 million with an older person (14.3 now) and 13.4 million others (10.1 now).
  The last number is 1.4 times what the weights leave over.

From published figures alone, the IRS's mix of 2023 with CBO's growth of each kind gives an income per return that is 0.4% under CBO's in 2026, 0.1% over it in 2030 and 0.6% over it in 2035. That is what the one more factor should come to.

## 4. What it touches

I took the household file away and ran every page and every comparison to see which ones need it.

- **Scores of 14 pages**: three child credits, the credit for workers without children, the two tax cuts of S. 4042 and S. 4083, the three pages on the 2017 law, and five payroll tax pages.
  Four more, on tips, overtime, car loans and older people, take a table that is made from it (`marginal_values.csv`).
- **24 comparisons**, all of them real-policy checks. **No option check and no blind test reads the file.**
- **"Who pays"** on 21 pages, the **second estimate** of 15, the **total with economic feedback** of 24, the **seven overlaps** and the **labels** in Build that come from the file.
- The eight **published tables**, the four amounts beside what the IRS paid out, the check on work under the 2025 law, and one option of the cross-check with two open models (ending the Social Security maximum).

## 5. What I expect

**How I got there.** In 2023 a class keeps its income, so its tax changes only through the kinds. Between $200,000 and $1 million about $64B more is taxed at the lower rates, and 6 million more people on returns have the larger standard deduction from 65.
Above $1.5 million the amounts at the lower and at the ordinary rates stay, because the IRS's share was in use already. By 2026 incomes above $10 million grow by 3% more than now, those between $75,000 and $1 million by up to
1% more, and those under $50,000 by 1% to 2.5% less ([the table there](REVIEW_incomes_by_kind.md), section 2, has the IRS's mix beside today's). The amounts of a class above a threshold move more than its income.
Pay above $1 million falls by about half, and all pay by 14%. So the share of all pay that a tax on high incomes reaches falls by a quarter to a half, and with it the change in work.
The bottom of the ranking has 1.9 million families fewer, so each fifth begins a little higher.

**Scores, ten years, $ billions**

| Page | Now | Expected |
|---|--:|---|
| American Family Act child credit | 1,485.4 | 1,470 to 1,500 |
| Child credit of 2021 | 616.3 | 607 to 626 |
| Child credit extended (archived) | 714.8 | 707 to 722 |
| Credit for workers without children | 125.4 | 124 to 131.5 |
| Keep Your Pay Act (S. 4042) | 5,807.0 | 5,775 to 5,840 |
| Working Americans' tax cut (S. 4083) | 1,419.6 | 1,405 to 1,434 |
| 2017 law extended, all | 3,354.5 | 3,338 to 3,371 |
| 2017 law extended, no SALT cap | 4,696.4 | 4,675 to 4,718 |
| 2017 law's rates | 2,293.2 | 2,284 to 2,302 |
| End of the Social Security maximum | −2,003.7 | −1,986 to −2,006 |
| Maximum at 90% of pay | −1,022.3 | −1,012 to −1,025 |
| Tax above $250,000 of pay | −1,745.1 | −1,729 to −1,748 |
| Payroll tax rate of 13.4% | −394.4 | −391 to −396 |
| State and local workers covered | −130.6 | −129.5 to −131.5 |
| Deduction for older people kept | 222.1 | 214 to 230 |
| Deduction for overtime kept | 97.6 | 96 to 99.5 |
| Deduction for tips kept | 45.0 | 44.2 to 45.8 |
| Deduction for car loan interest kept | 15.2 | 14.9 to 15.6 |

The other 58 pages keep their score.

**Comparisons.** Each moves as its score does, so no gap changes by more than 1.5 points, except the four deductions, up to 4 points. The average of the real-policy checks is 27.0% now and I expect 26.7% to 27.4%. Two sit just above the 15% from which a gap needs a note,
`tcja_full_extension` (15.8%) and `biden_eitc_childless` (15.8%), and may fall under it. The averages of the option checks stay.

**"Who pays"**

| Page, first year | Figure | Now | Expected |
|---|---|--:|---|
| 5 points off every bracket | Total, $B | −539.4 | −527 to −538 |
| | Highest fifth, % | 67.4 | 66.2 to 67.8 |
| | $1 million and more, % | 17.5 | 17 to 18.3 |
| 2 points off above $50,000 | Total, $B | −142.5 | −138.5 to −143 |
| | Highest fifth, % | 94.7 | 94 to 95.2 |
| 39.6% top rate | Total, $B | 49.7 | 48.2 to 50.5 |
| | $1 million and more, % | 84.9 | 84.8 to 87 |
| 45% top rate | Total, $B | 114.8 | 113 to 118 |
| The 2017 law's rates | Total, $B | −323.6 | −316 to −325 |
| | Highest fifth, % | 78.6 | 77.5 to 79 |
| 5 points on income above $1 million | Total, $B | 102.1 | 101.5 to 105 |
| 3 points for the highest incomes | Total, $B | 52.5 | 52.3 to 55 |
| 2 points on incomes above $400,000 | Total, $B | 61.9 | 61.3 to 64 |
| | $1 million and more, % | 88.4 | 87.5 to 89.5 |
| Millionaires Surtax Act, 2027 | Total, $B | 203.8 | 202.5 to 210 |
| Working Americans' surtax | Total, $B | 214.5 | 214 to 223 |
| Working Americans' tax cut | Total, $B | −129.3 | −127 to −132 |
| | Second, third and fourth fifth, % | 13.4, 46.1, 40.0 | 12.8 to 15.2, 45 to 47.5, 37.8 to 41 |
| Child credit extended (archived) | Highest fifth, % | 45.2 | 44 to 45.8 |
| End of the SALT cap | Total, $B | −68.9 | −67.5 to −70.5 |
| | $1 million and more, % | 68.4 | 67.3 to 70 |
| $40,000 cap kept, 2030 | Total, $B | −38.1 | −37.2 to −39 |
| | Highest fifth, % | 86.0 | 85 to 86.7 |
| End of the SALT deduction | Total, $B | 49.7 | 48.5 to 50.2 |
| | Highest fifth, % | 85.3 | 84.5 to 86 |
| End of the mortgage deduction | Total, $B | 40.6 | 39.5 to 41 |
| | Highest fifth, % | 86.3 | 85.4 to 87 |
| Higher payroll tax rate, 2035 | Highest fifth, % | 51.3 | 50 to 51.8 |
| | Second fifth, % | 7.3 | 7 to 8 |
| Maximum at 90% of pay | $200,000 to $500,000, % | 51.5 | 50 to 53 |
| | $1 million and more, % | 13.5 | 12.5 to 15 |
| End of that maximum | $1 million and more, % | 48.0 | 47 to 49.5 |
| Tax above $250,000 of pay | $1 million and more, % | 59.5 | 58 to 61 |
| Tax on investment income widened, 2028 | $1 million and more, % | 74.2 | 73.4 to 75 |

The fifths begin at $13,700, $40,000, $70,400 and $131,300 in 2026 and should begin at $14,000 to $16,500, $39,500 to $41,500, $70,000 to $72,500 and $131,500 to $134,500.
Second estimates are ten times the totals. Four more pages have one without a table from this file: the American Family Act (1,496), the child credit of 2021 (851) and S. 4042 (5,068), which I expect within 2% of that,
and the credit for workers without children (131), within 6%.

**Total with economic feedback, ten years, $ billions**

| Page | Change in hours by 2035, % | Expected | Total now | Expected |
|---|--:|---|--:|---|
| 5 points on income above $1 million | −0.154 | −0.075 to −0.105 | −493.8 | −509 to −521 |
| 3 points for the highest incomes | −0.066 | −0.029 to −0.041 | −298.0 | −305 to −312 |
| 2 points on incomes above $400,000 | −0.120 | −0.08 to −0.097 | −426.2 | −433 to −441 |
| Millionaires Surtax Act | −0.266 | −0.13 to −0.18 | −980.4 | −1,004 to −1,023 |
| Working Americans' surtax | −0.266 | −0.125 to −0.175 | −967.9 | −996 to −1,018 |
| 39.6% top rate | −0.156 | −0.088 to −0.118 | −626.1 | −638 to −652 |
| 45% top rate | −0.359 | −0.18 to −0.25 | −1,399.1 | −1,434 to −1,462 |
| End of the Social Security maximum | −0.954 | −0.77 to −0.87 | −2,342.8 | −2,355 to −2,408 |
| Tax above $250,000 of pay | −0.954 | −0.77 to −0.87 | −2,020.2 | −2,038 to −2,097 |
| Maximum at 90% of pay | −0.337 | −0.30 to −0.345 | −1,233.5 | −1,222 to −1,248 |
| 5 points off every bracket | 1.038 | 1.02 to 1.07 | 7,660.4 | 7,645 to 7,672 |
| The 2017 law's rates | 0.858 | 0.82 to 0.89 | 2,759.6 | 2,742 to 2,777 |
| 2 points off above $50,000 | 0.434 | 0.41 to 0.445 | 1,954.2 | 1,947 to 1,965 |
| End of the SALT cap | 0.091 | 0.05 to 0.09 | 1,305.8 | 1,305 to 1,320 |

The other ten move with their scores, by at most 1.5%, and the credit for workers without children by up to 5%.

**Build.** Each of the seven overlaps moves by at most 1 point. Three labels are close to a limit: 5 points off every bracket (5.4 points over a proportional change, limit 5), the $40,000 cap kept (24.6, limit 25) and the end of the mortgage
deduction (24.4, limit 25). Any of them may change. The limits stay, and a starting package follows its labels.

**Published tables**, average gap in points, now and expected: SALT cap 4.3, 3.6 to 5; rates of 2017 0.5, 0.3 to 0.9; child credit of 2017 1.4, 1.1 to 1.7; payments and credits of 2021 2.8, 2.4 to 3.2; end of the SALT deduction 0.7, 0.5 to 1.1;
end of the mortgage deduction 0.5, 0.3 to 0.9; payroll taxes of 2025 0.8, 0.6 to 1.1; higher Social Security maximum 3.5, 3 to 4.

**Beside the IRS and CBO**, $ billions:

| | Now | Expected | IRS or CBO |
|---|--:|---|--:|
| One more factor in 2026, 2030, 2035, % | 1.9, 1.0, 0.6 | 0 to 1, −0.6 to 0.4, −1.1 to 0 | none needed |
| Gains and dividends in taxable income, 2023 | 1,035 | 1,085 to 1,115 | 1,135 |
| the same in 2026 | 1,608 | 1,680 to 1,745 | 1,845 |
| the same in 2030 | 1,503 | 1,560 to 1,625 | 1,691 |
| the same in 2035 | 1,815 | 1,870 to 1,945 | 2,012 |
| Other taxable income, 2026 | 12,633 | 12,430 to 12,560 | 12,400 |
| Tax before credits, 2023 | 2,272 | 2,245 to 2,272 | 2,275 |
| the same in 2026, 2030, 2035 | 2,736, 3,270, 4,000 | 2,700 to 2,750, 3,230 to 3,290, 3,945 to 4,020 | 2,754, 3,299, 4,034 |
| Tax by class of 2023 from $50,000 up, against the IRS | 0% to 6% over | 1.5% under to 6.5% over | |
| Returns that itemize, 2023, 2026, 2030, 2035, millions | 15.2, 21.9, 12.3, 13.3 | each at most 0.8 fewer or 0.2 more | |
| Child credit of 2021 | 217.0 | 214 to 220 | 211.8 |
| Child credit of 2023 | 122.4 | 121 to 124 | 119.0 |
| Earned income credit of 2023 | 66.2 | 64.5 to 68 | 66.3 |
| Earned income credit of 2021, workers without children | 13.3 | 12.8 to 14 | 12.4 |

The change in hours under the 2025 law is 0.61% now against CBO's 0.56% and should be 0.60% to 0.63%.

## 6. How I will run it

One commit for each step, and the tables after each: the even spread (4), the made-up records with their mix and the split of their gains (3 and 5), the survey's classes (2 and 5), the families that file nothing (6). The outcome says what each did. No input is changed because of these results.

## 7. What stays open

- **An owner's own work.** Part of a profit is pay for the owner's work. The change in work leaves all of it out, so for taxes on high incomes it is probably too small now where it was too large before.
  What part is pay would have to come from a source.
- **The number of families.** The Treasury counts 189 million families for 2025 (its table is in `data_files/distribution/treasury_2025_extension.csv`). This file has fewer, because it follows the survey's families.
- **Returns with interest** are far too many in the survey, with small amounts, and those with a business profit far too few, with large ones.
- Older people on returns are 2.3 million more than the IRS counts, because the survey's older people who report a pension stand in for those who don't.
- Every made-up record has the average mix of its class, so two people with the same high income pay the same tax.

## 8. After the first step: the deductions of the made-up records

Written on December 29, 2026, 18:43 UTC, after step 4 of the method was run alone and before anything else was.

**What the first step showed.** Nothing changed in it but how the made-up incomes are spread, and still the tax of returns with $10 million and more went from 5% to 11% above the IRS's.
The reason is their gifts. Those returns gave $65.6 billion in the file before, give $41.0 billion after the step, and give $49.9 billion at the IRS. Every return draws its gifts, its state and
local taxes and its interest from the distributions behind the SALT pages. These have such long tails that a few draws decide a total. In a class of 200 made-up records, 90 of 100 sets of draws give between 0.45
and 2 times the fitted deductions other than taxes from $10 million up, and between 0.8 and 1.3 times the fitted taxes. One more made-up class gives all of them new draws. So the tables on
high incomes would move by luck again.

**What changes.** Every made-up record keeps its draw. But in each class and filing status, their state and local taxes and their other deductions are scaled so that they add up to the total of the fitted
distribution. The survey's returns keep theirs, because hundreds or thousands of them share a class. This is a step of its own, after the first one.

**What I expect.** Gifts of returns with $1 million and more come close to the IRS's $95.0 billion (106.4 before, 82.0 after the first step), and their state and local taxes to its $106.6 billion.
The ranges of section 5 were written for average deductions, and they stay as they are.

**Step 5 of the method, more exactly** (written on December 29, 2026, 18:48 UTC, before it was run). Section 2 gives the part of net gains at the lower rates as 83% to 88%. That counts the gains with limits of 25% and 28%, which its own next
sentence puts with the rest. And the kinds of Table 1.4 add up to 1% to 4% less than the income of the classes from $1 million up, so as shares of income they are a little larger than printed, and so would
be the gains at the lower rates. The file should have what Table 3.5 prints at the rates of 0%, 15% and 20% in each class. So the part is that amount less the file's dividends, over the file's net gains:
78% to 89% in the classes from $50,000 up.

**The interest of the made-up records too** (written on December 29, 2026, 18:51 UTC, after the step with the mix from $1 million up was run, and before this is). Luck also decides who of them has a mortgage and how large its
interest is, and the scaling above does not reach that. The itemizers with $1 million and more had $8.0 billion of interest in the old file, $8.5 billion after the scaling and $10.0 billion once the class from $1 million was made up as well.
The IRS counts $8.2 billion. So the 100 made-up records of a class and status now share out their draws: each takes the place, in even steps, that its draw has among theirs. This goes for all four draws, taxes, other
deductions, whether there is a mortgage, and its interest. The scaling stays. I expect the interest to come within a tenth of the IRS's, and the table on the end of the mortgage deduction to follow.

**The children** (written on December 29, 2026, 19:08 UTC, after step 2 of the method was run for the survey's returns, and before this and step 6 are). The ten-year cost of the American Family Act rose to $1,527.5 billion, above
the range of section 5, and that of the 2021 child credit to $646.5 billion, above its range too. I looked for the reason. The file has as many children under 18 as CBO counts. The returns have theirs first, and families that file nothing
have the rest. The returns lost 1.2 million children in steps 1 to 4, and so 1.2 million more are in families without a return, most of them without any income, who gain most from a credit that is paid out in full. Two things took them from the returns:

- The made-up records have no children. That was so from $1.5 million up, and now it is so from $1 million up.
- The weights that meet the pensions and benefits of a class give more weight to older people, who have no children at home. Returns between $500,000 and $1 million had 1.00 dependents each and now have 0.79.

The IRS's table by state and size of income ([Historic Table 2](https://www.irs.gov/pub/irs-soi/22in55cmcsv.csv), tax year 2022) counts the people on returns. Less the filers and their spouses, they are 0.95 per return from $1 million up, 0.99 between $500,000 and $1 million
and 0.89 between $200,000 and $500,000. In the file they were 0.44, 1.00 and 0.85 before this lane, and are 0, 0.79 and 0.84 now. Below $200,000 the old and the new file are within 4% of the IRS from $25,000 up.
So the old file was right below $1.5 million, and the new weights are not.

**What changes.** The children under 18 on the returns of each class stay as many as they are when the class is matched by status, income and credits alone. This is one more amount for the same solution, like the returns of dependents, which stay as many as they are too.
And a made-up record has the average number of children, of each age, that the survey's families of its status have from $500,000 up, where its state comes from: 0.95 under 18 for couples and 0.10 for others. Nothing in the tax at these incomes
depends on them. They count among the children on returns.

**What I expect.** No more children in families without a return than the old file had (1.55 million), and probably fewer, because the made-up records now bring about 0.6 million. The two credits come back into their ranges or close to them. This brings the first one closer to the Tax Policy Center's
estimate too, which is not the reason for it: the count of children is wrong without it. The ranges of section 5 stay as they are. The IRS's table sets nothing. It checks the result.

**Whole children** (written on December 29, 2026, 19:11 UTC, after the last change was run, and before this one is). With an average number of children, 1.14 dependents for each couple, the page on the 2017 law's rates fell by a fifth and the deduction for business income by half.
The calculation of that law sorts families into those with no, one, two, and three or more children, and fractions fit none of these. So the families with the highest incomes dropped out of it. Now each made-up record has the children of one of the
survey's families of its status from $500,000 up, taken in even steps from all of them, so that the average stays the same. The pages on the 2017 law should come back to within 0.5% of step 3.
