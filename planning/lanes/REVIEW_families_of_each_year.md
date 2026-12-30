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
