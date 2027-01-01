# The families behind "Who pays" with CBO's incomes and people of each year

Written on December 30, 2026, 03:10 UTC, before any table, overlap or total was computed with the new families.

## 1. What is wrong

"Who pays", the second estimate, the change in work and Build's overlaps take their families from one file of
households. Its incomes and weights are those of 2023, and `microsim/year_law.py` raises them to the year of a
table. Since [the returns behind the scores](REVIEW_incomes_of_each_year.md) have CBO's own amounts of each year,
the two no longer agree, and four things in the file are wrong.

- **The growth starts from a figure that CBO only expected.** It is CBO's amount of the year over CBO's amount of
  2023. CBO's file has 2022 as counted and 2023 as a projection. The household file has what the IRS counted for
  2023, so the difference between the two stays in every later year.
- **The highest incomes grow too little.** CBO projects the share of the top 1%, 5%, 10%, 25% and 50% of returns.
  The file grows each kind of income alike for everybody.
- **The number of children grows with the number of returns.** CBO expects fewer children every year and many more
  older people. Every weight in the file grows alike.
- **Deductions grow with the average income.** In the scores they follow the income of each class.

| | 2026: file | CBO | New way | 2035: file | CBO | New way |
|---|--:|--:|--:|--:|--:|--:|
| Returns, millions | 163.0 | 169.5 | 167.2 | 172.9 | 179.7 | 177.3 |
| Wages, $B | 11,756 | 11,880 | 11,787 | 16,507 | 16,761 | 16,629 |
| Business income, rents and estates, $B | 1,810 | 1,951 | 2,085 | 2,651 | 2,871 | 3,069 |
| Interest and other dividends, $B | 598 | 356 | 355 | 881 | 527 | 525 |
| Pensions and withdrawals, $B | 1,956 | 1,980 | 1,964 | 2,409 | 2,451 | 2,431 |
| All income on returns, $B | 18,912 | 18,826 | 18,998 | 25,957 | 25,839 | 26,201 |
| Share of the top 1% of returns, % | 21.7 | 23.3 | 23.0 | 20.7 | 22.8 | 22.5 |
| Share of the top 10% of returns, % | 48.4 | 50.4 | 49.8 | 47.4 | 49.9 | 49.2 |
| Children under 18, millions | 75.3 | 71.5 | 71.5 | 79.8 | 65.7 | 65.7 |
| Filers and spouses of 65 and over, 2023 = 100 | 103 | 109 | 109 | 109 | 127 | 127 |

The new way is that of section 2. It keeps the distance between the file and the IRS that the file has in 2023: 1.4%
fewer returns, 0.8% less in wages, 6.9% more business income, and a share of the top 1% that is 0.3 points lower.

CBO's amounts are lined up with the IRS's definitions as in the scores (`income_classes.growth_on`). The people are
those of its [demographic projections](https://www.cbo.gov/publication/57059) of January 2026.

## 2. The method

The year 2023 stays as it is. For a later year:

1. **People.** A family with children gets a new weight so that each age band has as many children as CBO projects.
   That is the rule the credits' scores use already (`with_projected_children`). Filers and spouses of 18 to 64 and
   of 65 and over grow in number as CBO projects these ages. Two factors for families without children bring that
   about, one for those with somebody of 65 or more and one for the others. Dependents who file a return of their
   own go with the ages 18 to 64.
2. **Returns.** Their number is CBO's of the year, over the IRS's of 2023, times the file's own number of 2023. The
   people alone give 2.4% fewer in 2026 and 3.5% fewer in 2035. Families with children nearly all file already, so
   the other returns go to people without children, all of whose returns grow by one factor. The families that file
   nothing make room for them, so the number of people stays.
3. **Incomes.** Each kind has CBO's national amount of the year, over the IRS's of 2023, times the file's own amount
   of 2023. The top 1%, 5%, 10%, 25% and 50% of returns have CBO's shares of all income, over the IRS's of 2023,
   times the file's own. One factor for each kind and one for each of the six groups of returns do that. The factor
   of a return changes gradually with its rank: it is a group's own at the group's middle, and between two middles
   it moves in proportion to the logarithm of the rank. So no gap opens in the incomes where a group begins.
4. **Social Security benefits** in all grow with CBO's outlays, as now. With more older people, each gets less of
   that growth. The taxed part of each family is worked out again.
5. **Deductions** follow the income of the family's class of 2023, and the deduction for business income the
   business income of that class, both as in the scores (`growth_by_class`).
6. A file in place of the default one, as for payroll taxes, takes the same factors, found once on the default one.
7. The change in work, the thirds of households and the average rates on pay take the weights and the pay of the
   year. They took those of 2023, which made no difference while every weight and every wage grew alike. A payroll
   tax keeps its own rule for pay, which grows with CBO's average wage for everybody.

Two new columns come from a file that is on hand and pinned already: CBO's number of people of 18 to 64 and of 65
and over (`scripts/fetch_cbo_population.py`).

Typed thresholds keep rising with CBO's income per return. Nothing in the method is set to bring a table closer to a
published one.

## 3. The checks that decided

I tried the ways below on the file's incomes and on today's law. None of these figures is a score or a "Who pays"
table. "Spread" is how far the file's income in the seven tax brackets lies from CBO's on average, once their common
distance is taken out.

| 2026 / 2030 / 2035 | CBO | Now | Each class as in the scores | CBO's people, the groups in steps | CBO's people, gradual |
|---|--:|--:|--:|--:|--:|
| Spread over the tax brackets, % | | 3.9 / 5.4 / 6.0 | 1.5 / 1.4 / 2.3 | 1.4 / 1.2 / 2.2 | 1.7 / 1.6 / 2.5 |
| Tax before credits against CBO's, % | | −0.6 / −1.0 / −0.9 | +1.3 / +0.3 / +0.9 | +1.6 / +1.0 / +2.0 | +1.7 / +1.1 / +2.1 |
| Share of the top 1%, % | 23.3 / 22.6 / 22.8 | 21.7 / 20.8 / 20.7 | 22.8 / 22.1 / 22.2 | 23.0 / 22.3 / 22.4 | 23.0 / 22.3 / 22.5 |
| Child credit, $B | 126 / 133 / 142 | 144 / 159 / 182 | 148 / 164 / 187 | 135 / 140 / 148 | 135 / 140 / 148 |
| Earned income credit, $B | 72 / 75 / 78 | 75 / 80 / 86 | 80 / 86 / 90 | 75 / 76 / 75 | 75 / 76 / 75 |
| Taxed Social Security against CBO's, % | | +1.4 / +2.0 / +2.3 | +2.3 / +2.9 / +4.1 | +0.9 / +1.2 / +2.7 | +0.8 / +1.1 / +2.6 |
| Returns above $1 million, millions | | 1.05 / 1.39 / 1.80 | 1.13 / 1.47 / 1.93 | 1.25 / 1.66 / 1.85 | 1.19 / 1.49 / 1.96 |

- CBO's own amounts bring the brackets more than twice as close, whichever way they are spread.
- CBO's people bring the child credit closer to CBO's, by $9B in 2026 and $34B in 2035, and the earned income credit
  by $5B in 2035.
- The way of the scores, where a class keeps its own growth, does not go together with CBO's people. With fewer
  children and more older people the top 1% then has 21.8% of all income in 2030 and in 2035, where CBO has 22.6%
  and 22.8%. So the factors for the groups of returns are worked out on the file itself.
- With steps, nobody who lives on wages would have an income between about $760,000 and $830,000 in 2026, because
  everybody above the line of the top 1% grows by 9% more than those under it. The number of returns above $1
  million would then be 8% over the number behind the scores in 2026 (1.15 million) and 15% over it in 2030 (1.44).
  With the gradual factor it is 3% over in both years and 2% in 2035 (1.93). That decided between the last two
  columns. The spread is a little larger for it.
- Another way to find more returns is to take them from everybody who files nothing. The earned income credit then
  falls to $69B in 2030 and $67B in 2035, further from CBO's.

What gets worse: today's tax before credits is 1% to 2% over CBO's instead of 1% under. The returns behind the
scores show the same, by 0.4% to 1.1%, and I have found no reason for it. The number of people who itemize falls
from 21.6 to 20.1 million in 2026, where CBO has 21.9 and the scores' returns have 21.0.

## 4. What it touches

- **No score and no comparison of a score.** The credits' scores have families of their own, whose incomes all grow
  with wages per return and whose numbers of returns stay those of 2023. They come next, in a pull request of their
  own.
- **The 21 pages** whose "Who pays" table comes from the household file, in fifths, tenths and classes of income.
- **The second estimate** of 11 pages, ten times the file's total for one year. Four others rest on the credits' own
  families and stay.
- **The total with economic feedback** of the 24 pages where households decide the spending or the work.
- **Build**: the nine overlaps measured on the file, and the labels of who pays.
- **Published tables**: the two for 2026 and the one for 2025. The other five are compared on the incomes of 2023
  and stay to the last digit.
- **The older app** and the API show the same tables.

## 5. What I expect

The ranges come from the file's inputs, which I have looked at in both versions: the number of families, income by
kind, taxable income, state taxes, mortgage interest and itemizers in eleven classes of income and in fifths, and
the income inside each tax bracket. For 2026 they say:

| Income in 2026 | Families | Taxed at ordinary rates | State and local taxes | Mortgage interest |
|---|--:|--:|--:|--:|
| $75,000 to $100,000 | +8% | +11% | +6% | +7% |
| $100,000 to $200,000 | −5% | −4% | −6% | −6% |
| $200,000 to $500,000 | −3% | −3% | −5% | −4% |
| $500,000 to $1 million | −7% | −6% | −5% | −9% |
| $1 million and more | +13% | +13% | +13% | +18% |

A table's total and split should move as the inputs of its tax do, weighted with the split it has now. Above a high
threshold income moves by more than all income. Families are in fifths by their income, so a fifth moves by less
than a class of dollars.

| Page, first year | Figure | Now | Expected |
|---|---|--:|---|
| 5 points off every bracket | Total, $B | −532.0 | −532 to −548 |
| | Highest fifth, % | 67.2 | 67.2 to 68.5 |
| | $1 million and more, % | 17.4 | 18.5 to 20.4 |
| 2 points off above $50,000 | Total, $B | −140.9 | −140 to −146 |
| | Highest fifth, % | 94.7 | 94.5 to 95.5 |
| | $1 million and more, % | 28.7 | 30.5 to 33.5 |
| The 2017 law's rates | Total, $B | −320.0 | −318 to −330 |
| | Highest fifth, % | 78.6 | 78.5 to 79.7 |
| | $1 million and more, % | 18.1 | 19.3 to 21.3 |
| 39.6% top rate | Total, $B | 49.7 | 53 to 56.5 |
| | $1 million and more, % | 86.1 | 87 to 89.3 |
| 45% top rate | Total, $B | 115.6 | 126 to 135 |
| | $1 million and more, % | 97.6 | 97.3 to 98.5 |
| 5 points on income above $1 million | Total, $B | 103.9 | 110 to 119 |
| 3 points for the highest incomes | Total, $B | 53.3 | 56.5 to 61 |
| 2 points on incomes above $400,000 | Total, $B | 63.2 | 65.5 to 69.5 |
| | $1 million and more, % | 87.9 | 88.7 to 90.5 |
| Millionaires Surtax Act, 2027 | Total, $B | 205.1 | 221 to 237 |
| Working Americans' surtax | Total, $B | 216.7 | 231 to 246 |
| Working Americans' tax cut | Total, $B | −125.5 | −129 to −139 |
| | Second, third and fourth fifth, % | 13.1, 47.7, 38.9 | 12.7 to 15, 46 to 49, 36.5 to 39.5 |
| Child credit extended (archived) | Total, $B | −73.5 | −66.5 to −71.5 |
| | Highest fifth, % | 44.0 | 43 to 45.5 |
| End of the SALT cap | Total, $B | −69.6 | −71.5 to −77.5 |
| | $1 million and more, % | 68.0 | 70.3 to 73.5 |
| $40,000 cap kept, 2030 | Total, $B | −36.8 | −33.2 to −36.4 |
| | Highest fifth, % | 85.7 | 84.9 to 86.7 |
| End of the SALT deduction | Total, $B | 48.1 | 44.3 to 47.3 |
| | Highest fifth, % | 84.9 | 84.3 to 86 |
| End of the mortgage deduction | Total, $B | 40.1 | 37.2 to 39.7 |
| | Highest fifth, % | 86.2 | 85.5 to 87.2 |
| Tax on investment income widened, 2028 | Total, $B | 30.4 | 34 to 38.5 |
| | $1 million and more, % | 74.0 | 75 to 78 |
| Higher payroll tax rate, 2035 | Total, $B | 124.9 | 116.5 to 123 |
| | Lowest and second fifth, % | 0.9, 7.2 | 0.8 to 1.2, 6.6 to 7.3 |
| | Highest fifth, % | 50.7 | 50.3 to 52.5 |
| Social Security maximum at 90% of pay | Total, $B | 105.2 | 100 to 105.5 |
| | $1 million and more, % | 13.2 | 13.9 to 15.5 |
| End of that maximum | Total, $B | 267.3 | 257 to 268 |
| | $1 million and more, % | 48.6 | 49.3 to 52 |
| Tax above $250,000 of pay | Total, $B | 205.4 | 197 to 206 |
| | $1 million and more, % | 60.3 | 60.8 to 63.7 |

- **Second estimates** are ten times these totals, with the sign of a score. The surtaxes, the two top rates and the
  archived child credit move most.
- **The total with economic feedback.** Pay above high thresholds rises by a tenth, so the change in work does too
  on the pages about high incomes. The taxes and cuts there bring back less, or cost less, with feedback than
  without, by amounts that move by a tenth. In billions of dollars:

| Page | Now | Expected |
|---|--:|---|
| 39.6% top rate | −639.3 | −633 to −638 |
| 45% top rate | −1,428.3 | −1,414 to −1,423 |
| 2 points on incomes above $400,000 | −506.8 | −503 to −506 |
| 5 points on income above $1 million | −620.9 | −616 to −620 |
| Millionaires Surtax Act | −1,148.6 | −1,142 to −1,147 |
| 3 points for the highest incomes | −348.9 | −347 to −349 |
| Working Americans' surtax | −1,141.1 | −1,135 to −1,139.5 |
| Working Americans' tax cut | 2,029.5 | 2,030 to 2,037 |
| American Family Act | 2,035.0 | 2,030 to 2,035 |
| Child credit of 2021 | 867.1 | 863 to 867 |
| End of the SALT cap | 1,353.3 | 1,348 to 1,354 |

  The other 13 pages move by less than 0.5%. Of all 24, the 45% rate and the 39.6% rate are the likeliest to move by
  more.
- **Overlaps on Build**: each by at most 1.5 points. The largest, −16.2% between the 39.6% rate and ending the SALT
  cap, can move most.
- **Labels on Build**: none changes. The five-point cut is the likeliest to: its highest fifth gets 5.2 points more
  than its share of income, and 5 is the limit.
- **Published tables**, average gap in points: ending the SALT deduction 0.75 now, 0.6 to 1.1; ending the mortgage
  deduction 0.44, 0.3 to 0.8; payroll taxes of 2025 0.82, 0.6 to 1.1.
- **What today's law takes from pay in 2026**: of the last dollar 22.1% now, 22.2% to 22.9%; on average 11.3% now,
  11.3% to 11.8%.
- **Time**: the families of a new year take a quarter of a second now. They may take up to a tenth of a second more.

## 6. What stays open

- The credits' scores keep their own families until the next pull request.
- The file's business income is 7% over the IRS's net amount, because returns with a loss are left out. That share
  stays.
- How fast incomes grow inside the top 1% is an assumption. CBO projects the share of the group and nothing about
  how it is spread there.
- Who among the families that file nothing begins to file is one, too.

## 7. A correction before the first run (December 30, 2026, 03:18 UTC)

The module is written, and no table, overlap or total has been computed with it. On the inputs it gives what I tried
before, with one exception. My trials for 2026 left out the deductions for tips, overtime and car loans, which end with
2028. The families of today have them, so the two sides of my comparison differed by about $140B of taxable income.

In section 3 this touches the four new ways alike and so not the choice between them. For 2026 the gradual way gives a
spread of 2.0% (not 1.7%) and a tax before credits 0.9% over CBO's (not 1.7%). In section 5 it touches the pages on
ordinary rates and the tax cut for 2026, whose ranges become:

| Page, 2026 | Figure | Now | Expected |
|---|---|--:|---|
| 5 points off every bracket | Total, $B | −532.0 | −528 to −540 |
| | Highest fifth, % | 67.2 | 67.6 to 69.2 |
| 2 points off above $50,000 | Total, $B | −140.9 | −138.5 to −145 |
| | Highest fifth, % | 94.7 | 94.5 to 95.7 |
| The 2017 law's rates | Total, $B | −320.0 | −315 to −327 |
| | Highest fifth, % | 78.6 | 78.7 to 80.1 |
| Working Americans' tax cut | Total, $B | −125.5 | −124 to −135 |

The label of the five-point cut on Build now looks safer. The highest fifth's share of the cut should rise by about a
point, and its share of all income by about half a point. Everything else stays as written.

## 8. Outcome, December 31, 2026, 22:12 UTC

**No score moved and no comparison of a score, as section 4 said: the 135 comparisons and the 76 pages are the same to the last digit. Of the 81 ranges 70 held and 11 were missed.** The table shows the run
after the correction of section 7 and after one more, which is told below. In bold: outside its range.

| Page | What | Before | Range | Result |
|---|---|--:|--:|--:|
| `across-the-board-rate-cut-5pp` | total, $B | -532.0 | -540 to -528 | -535.8 |
| `across-the-board-rate-cut-5pp` | highest fifth, % | 67.2 | 67.6 to 69.2 | 68.5 |
| `across-the-board-rate-cut-5pp` | $1 million and more, % | 17.4 | 18.5 to 20.4 | 20.0 |
| `middle-class-rate-cut-2pp` | total, $B | -140.9 | -145 to -138.5 | -142.6 |
| `middle-class-rate-cut-2pp` | highest fifth, % | 94.7 | 94.5 to 95.7 | 95.5 |
| `middle-class-rate-cut-2pp` | $1 million and more, % | 28.7 | 30.5 to 33.5 | 32.2 |
| `tcja-rates-only` | total, $B | -320.0 | -327 to -315 | -319.0 |
| `tcja-rates-only` | highest fifth, % | 78.6 | 78.7 to 80.1 | 79.6 |
| `tcja-rates-only` | $1 million and more, % | 18.1 | 19.3 to 21.3 | 20.6 |
| `top-rate-39-6` | total, $B | 49.7 | 53 to 56.5 | 54.9 |
| `top-rate-39-6` | $1 million and more, % | 86.1 | 87 to 89.3 | 88.0 |
| `top-rate-45` | total, $B | 115.6 | 126 to 135 | 129.7 |
| `top-rate-45` | $1 million and more, % | 97.5 | 97.3 to 98.5 | 97.7 |
| `millionaire-surtax-5pp` | total, $B | 103.9 | 110 to 119 | 111.5 |
| `ultra-millionaire-surtax-3pp` | total, $B | 53.3 | 56.5 to 61 | 57.0 |
| `medicare-surcharge-2pp` | total, $B | 63.2 | 65.5 to 69.5 | 67.3 |
| `medicare-surcharge-2pp` | $1 million and more, % | 87.9 | 88.7 to 90.5 | 89.4 |
| `millionaires-surtax-act` | total, $B | 205.1 | 221 to 237 | 222.4 |
| `working-americans-surtax` | total, $B | 216.7 | 231 to 246 | 232.4 |
| `working-americans-tax-cut` | total, $B | -125.5 | -135 to -124 | -129.4 |
| `working-americans-tax-cut` | second fifth, % | 13.1 | 12.7 to 15 | 14.5 |
| `working-americans-tax-cut` | third fifth, % | 47.7 | 46 to 49 | **44.8** |
| `working-americans-tax-cut` | fourth fifth, % | 38.9 | 36.5 to 39.5 | **40.1** |
| `ctc-extension` | total, $B | -73.5 | -71.5 to -66.5 | -67.6 |
| `ctc-extension` | highest fifth, % | 44.0 | 43 to 45.5 | 44.5 |
| `salt-cap-repeal` | total, $B | -69.6 | -77.5 to -71.5 | -75.2 |
| `salt-cap-repeal` | $1 million and more, % | 68.0 | 70.3 to 73.5 | 72.8 |
| `salt-cap-40k-permanent` | total, $B | -36.8 | -36.4 to -33.2 | -33.7 |
| `salt-cap-40k-permanent` | highest fifth, % | 85.7 | 84.9 to 86.7 | **86.7** |
| `salt-deduction-eliminate` | total, $B | 48.1 | 44.3 to 47.3 | 44.6 |
| `salt-deduction-eliminate` | highest fifth, % | 84.9 | 84.3 to 86 | 85.8 |
| `mortgage-deduction-eliminate` | total, $B | 40.1 | 37.2 to 39.7 | 37.9 |
| `mortgage-deduction-eliminate` | highest fifth, % | 86.2 | 85.5 to 87.2 | 86.8 |
| `niit-expand` | total, $B | 30.4 | 34 to 38.5 | **30.2** |
| `niit-expand` | $1 million and more, % | 74.0 | 75 to 78 | **74.8** |
| `ss-payroll-rate-13-4` | total, $B | 124.9 | 116.5 to 123 | 122.8 |
| `ss-payroll-rate-13-4` | lowest fifth, % | 0.9 | 0.8 to 1.2 | 1.2 |
| `ss-payroll-rate-13-4` | second fifth, % | 7.2 | 6.6 to 7.3 | **8.0** |
| `ss-payroll-rate-13-4` | highest fifth, % | 50.7 | 50.3 to 52.5 | 50.6 |
| `ss-cap-90pct` | total, $B | 105.2 | 100 to 105.5 | **105.7** |
| `ss-cap-90pct` | $1 million and more, % | 13.2 | 13.9 to 15.5 | 15.2 |
| `ss-cap-eliminate` | total, $B | 267.3 | 257 to 268 | **268.0** |
| `ss-cap-eliminate` | $1 million and more, % | 48.6 | 49.3 to 52 | 51.4 |
| `ss-donut-250k` | total, $B | 205.4 | 197 to 206 | 205.8 |
| `ss-donut-250k` | $1 million and more, % | 60.2 | 60.8 to 63.7 | 63.5 |

Totals over ten years with economic feedback, $B:

| Page | Before | Range | Result |
|---|--:|--:|--:|
| `american-family-act-child-credit` | 2,035.0 | 2,030 to 2,035 | 2,033.1 |
| `ctc-expansion-2021` | 867.1 | 863 to 867 | 865.6 |
| `salt-cap-repeal` | 1,353.3 | 1,348 to 1,354 | 1,353.7 |
| `top-rate-39-6` | -639.3 | -638 to -633 | -636.5 |
| `top-rate-45` | -1,428.3 | -1,423 to -1,414 | -1,419.3 |
| `medicare-surcharge-2pp` | -506.8 | -506 to -503 | -504.8 |
| `millionaire-surtax-5pp` | -620.9 | -620 to -616 | -616.8 |
| `millionaires-surtax-act` | -1,148.6 | -1,147 to -1,142 | **-1,141.8** |
| `ultra-millionaire-surtax-3pp` | -348.9 | -349 to -347 | -347.2 |
| `working-americans-tax-cut` | 2,029.5 | 2,030 to 2,037 | 2,032.7 |
| `working-americans-surtax` | -1,141.1 | -1,139.5 to -1,135 | **-1,134.6** |

Pages whose total with economic feedback was to move by less than 0.5%: `ctc-extension` 0.0%, `eitc-childless-expansion` **+1.4%**, `salt-cap-40k-permanent` +0.2%, `salt-deduction-eliminate` +0.3%, `mortgage-deduction-eliminate` +0.1%, `tcja-rates-only` +0.1%, `middle-class-rate-cut-2pp` 0.0%, `across-the-board-rate-cut-5pp` 0.0%, `keep-your-pay-act` 0.0%, `ss-cap-90pct` 0.0%, `ss-cap-eliminate` 0.0%, `ss-donut-250k` 0.0%, `ss-payroll-rate-13-4` 0.0%.

Overlaps on Build, each expected within 1.5 points of its old value:

| Pair | Before | Range | Result |
|---|--:|--:|--:|
| `mortgage-deduction-eliminate` with `charitable-deduction-cap` | -1.3 | -2.8 to 0.2 | -1.5 |
| `salt-cap-40k-permanent` with `charitable-deduction-cap` | 0.0 | -1.5 to 1.5 | 0.1 |
| `salt-cap-repeal` with `charitable-deduction-cap` | -1.2 | -2.7 to 0.3 | -1.0 |
| `salt-deduction-eliminate` with `charitable-deduction-cap` | -0.6 | -2.1 to 0.9 | -0.6 |
| `top-rate-39-6` with `charitable-deduction-cap` | 4.5 | 3.0 to 6.0 | 4.1 |
| `top-rate-39-6` with `mortgage-deduction-eliminate` | 1.0 | -0.5 to 2.5 | 1.0 |
| `top-rate-39-6` with `salt-cap-40k-permanent` | 0.0 | -1.5 to 1.5 | 0.0 |
| `top-rate-39-6` with `salt-cap-repeal` | -16.2 | -17.7 to -14.7 | -14.8 |
| `top-rate-39-6` with `salt-deduction-eliminate` | 0.4 | -1.1 to 1.9 | 0.4 |

Average gap to a published table, share points:

| Table | Before | Range | Result |
|---|--:|--:|--:|
| `jct_salt_deduction_2026` | 0.75 | 0.6 to 1.1 | 0.68 |
| `jct_mortgage_interest_2026` | 0.44 | 0.3 to 0.8 | 0.74 |
| `treasury_payroll_taxes_2025` | 0.82 | 0.6 to 1.1 | 0.71 |

**Why these missed.** Each reason is measured with both versions of the code.

- *The tax cut of S. 4083, third and fourth fifth.* Before, the line between the second and the third fifth lay at $39,400 on 1.9 million families with one and the same income, people who told the survey $35,000,
  and all of them counted in the third. Now it lies beside them. There are also fewer families with children in the third fifth. The fourth fifth now runs from $69,400 to $128,200 (before: $70,900 to
  $132,000). With the old limits its share would be 39.0%, inside the range.
- *The SALT cap at $40,000.* The highest fifth has 86.71%, and the range ended at 86.7%.
- *The 3.8% tax on more business income.* My range let profits grow with CBO's business income. The page takes the profits of 2023 and raises them with the average wage, which this change leaves alone.
- *The payroll tax rate, second fifth.* The same families with one income as in the first item.
- *The Social Security maximum at 90% and its end.* 9.48 million families pay in place of 9.42 million, because more people without children file. The two totals are $0.2B and less than $0.1B over their ranges.
- *The credit for workers without children, with economic feedback.* Among the main earners in the third tenth of pay, what is kept of one more dollar falls by 5.5% in place of 4.1%.
- *The two surtaxes of bills, with economic feedback.* The highest tenth of earners keep 2.70% and 2.73% less of one more dollar in place of 2.37% and 2.45%, and have 36% of all pay in place of 34.4%. Both
  totals lie outside by $0.4B at most.

**A second correction, found by a test after the first run.** The number of people who file nothing was solved so that the number of families stayed. It has to be solved so that the filers and their husbands
and wives of under 65 and of 65 and over keep CBO's numbers. Adults had been 0.2% to 0.35% too many. The correction moved a fifth's share by 0.2 points at most.

**What the file has now.** 158.4 million returns in 2023, 167.2 in 2026, 172.0 in 2030 and 177.3 in 2035, and 186.4, 192.0, 196.6 and 202.0 million families. From 2023 to 2026 wages per return grow by 13.4%
(16.1% before), business income by 19.0% (30.4%) and Social Security benefits by 14.5% (23.1%), and all income by 16.7%. With CBO's number of people of each age alone, 2.4% fewer returns than CBO's would be
filed in 2026 and 3.5% fewer in 2035. So more of the families without children file a return, all at one rate. That is an assumption, because CBO does not say who the new filers are.

**Checks.** No label of a proposal on Build changed. A page is worked out as fast as before (0.52 to 0.59 seconds for all its views). Of the published tables, the one on ending the deduction for mortgage interest
is matched less well than before, the other two a little better.

**Still open.** Today's income tax before credits on the household file is 0.9% over CBO's in 2026 and 2.1% in 2035, and I found no reason. In 2026 a million families of the file lie just
under $30,000, because they said $28,000 for 2023, and a limit between two fifths or two classes moves all of them at once. The payroll tables still take pay and profits of 2023, raised with the average wage. The scores of the credits still raise all incomes at one rate on the number of families of 2023, which is the next piece in the roadmap.

No input was changed because of these results.

## 9. Four faults that a second reader found (December 31, 2026, 22:52 UTC)

Gemini 4 Neon High read the code of this change without knowing where it might be wrong. It showed four faults in it, each with a number. I checked them in the code. This section was written before the corrected code ran.

1. **The change in work of a score on another projection** was worked out on the families of the projection in use, and the answer was kept under the other name. No page and no comparison does that, so nothing moves.
2. **Tips, overtime and car loans, whose families.** The part of its income that a family takes off is worked out so that all families together take off what the Treasury counts. It was worked out again for each file with other
   weights, although the text beside it says that every file takes the factors of the default file. The payroll tables use such a file. Now the default file sets the part once for each year. In the payroll tables these deductions
   fall by $3.3 billion of $156 billion on Gemini's count, which can only touch today's income tax there.
3. **Tips, overtime and car loans, on which families.** The Treasury counts them on tax returns. $0.7 billion of the $155.8 billion went to families that file nothing. Now all of it goes to returns, as on the returns behind the
   scores. Today's income tax of 2026 falls by less than $0.1 billion.
4. **Years before 2023.** The text says that they are worked out on 2023. The code did not do that by itself, but every caller did.

I expect no table to move by more than 0.1 points in any share, no total with economic feedback by more than $0.2 billion, and no overlap by more than 0.05 points. No score can move.

It also found two notes on pages that give the results of the checks with the Joint Committee as they were before this change, and I missed them. They are corrected with the texts.

**The result (December 31, 2026, 23:05 UTC).** Everything stayed inside what I expected. No score and no comparison of a score moved. No share of a table moved by more than 0.01 points, no table's own total by more than $0.06 billion, no
total with economic feedback by more than $0.04 billion, and no overlap at all. Today's income tax of 2026 fell by $0.08 billion. None of the 81 ranges of section 5 changes side, and the table of section 8 reads the same but for the last digit of
a few lines. On point 2 I had the direction wrong: in the payroll tables these deductions rise by $3.3 billion, to $159.2 billion on returns, because the default file's part is the larger one. The two notes now read 20% for the SALT deduction, with
every class of income within 3 points of the Joint Committee, and 31% for mortgage interest, within 4 points.

**After the export (January 1, 2027, 00:13 UTC).** Two things that I had not expected, found by tests that read the export.

- *Overlaps on Build.* Build adds the overlaps of pairs. A test holds the sum for each set of three or four proposals to within 5% of a run of the whole set, and it names the sets that miss. There are two now, where there was one. Ending the SALT
  cap, the top rate of 39.6% and ending the deduction for mortgage interest come to -$38.7 billion together, a small rest of $2,214 billion that they move, and the pairs miss it by $2.9 billion. Both sets stay far inside the other limit of the test,
  0.5% of what their parts move (0.13% and 0.24%).
- *The lowest tenth of families* ends at $1,384 of income in 2026, where it ended at $19. CBO's number of returns leaves fewer families that file nothing. The page said that the limit is so low because many families have no income that
  counts for tax. Now it says "little or no income", and it says so up to a limit of $5,000. Of the families in the lowest tenth about half get Social Security, in 2026 as in 2035.
