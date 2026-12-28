# "Who pays" on the payroll tax pages

Written on December 28, 2026, before any new table was made. The branch starts from the household file of
pull request 464. No score moves in this piece of work. Only the split by income does, on five pages:
ending the Social Security maximum, taxing pay above $250,000, raising the maximum to 90% of earnings,
raising the rate to 13.4%, and the investment income tax on active owners.

## 1. What is wrong today

The table takes wages to be 70% of income at every level. It has the IRS's income classes of 2022, gives
every return in a class the class's average income, and counts that return as one earner.

1. **It puts too much pay at the top.** Above $1 million of income it counts about $1.8 trillion of wages.
   The IRS counted $755 billion for 2023. The self-employment tax on those returns, $7.8 billion, can't come
   from more than $270 billion of earnings.
2. **It misses the people just above the maximum.** An average return in the class from $200,000 to
   $500,000 has wages below or barely above the maximum. Many people in that class are paid more than that.
3. **It counts no returns that pay more**, because an average return stands for all of them.
4. **For the investment income tax it takes profits to be 30% of income above the threshold.** The IRS
   counts the profits of S corporations by income class.

The pages say that the table puts too much of the tax on the highest incomes. They don't say how much.

The best measure of what is wrong is a tax that exists. Since 2013 Medicare takes an extra 0.9% of pay above
$200,000, or $250,000 for a couple, from employees and the self-employed. The IRS prints that tax by income
class. Divided by 0.9% it is the pay above those thresholds:

| Income in 2023 | IRS, $ billions | share | the household file as it is | share |
|---|--:|--:|--:|--:|
| below $200,000 | 22 | 1% | 0 | 0% |
| $200,000 to $500,000 | 466 | 27% | 423 | 18% |
| $500,000 to $1 million | 477 | 27% | 590 | 26% |
| $1 million and more | 787 | 45% | 1,290 | 56% |
| all | 1,751 | | 2,302 | |

So the household file can't simply take the table's place. It also has too much pay at the top. Its wages are
within 1% of the IRS's from $15,000 to $50,000 of income, 12% too high from $100,000 to $200,000, 15% from
$200,000 to $500,000 and 30% from $500,000 to $1.5 million. Above that they are 1.6 to 2.7 times the IRS's.
Business income and pensions are missing in their place. Below $30,000 the file has too little
self-employment: the IRS collects two to six times the tax that the file's earnings would owe.

## 2. The sources

All are counts for 2023.

- **Wages by income class**: the number of returns with wages and their amount, and the same for the profits
  of S corporations. IRS, Statistics of Income, *Individual Income Tax Returns Complete Report 2023*
  (Publication 1304), table 1.4 ([workbook](https://www.irs.gov/pub/irs-soi/23in14ar.xls)). I can't open an
  Excel file of the IRS from here. I take the figures from
  [PolicyEngine's public copy](https://github.com/PolicyEngine/policyengine-us-data) of the IRS's tables.
  That copy also has table 1.1, which is on file here: the number of returns and the income agree in all 18
  classes I compared.
- **Self-employment tax and the extra Medicare tax by income class**: table 3.3 of the same report, on file.
- **What workers put into retirement plans before tax.** It owes payroll taxes and is not in the wages of
  table 1.4. IRS statistics of Form W-2 for 2023 by income, as the Congressional Research Service prints them
  ([IF13363](https://www.everycrsreport.com/reports/IF13363.html), December 1, 2026, table 2): $480 billion in
  all, $208 billion of it on returns with $200,000 and more. The legal limit was
  [$22,500](https://www.irs.gov/retirement-plans/cola-increases-for-dollar-limitations-on-benefits-and-contributions).
  People over 50 could add $7,500, which I leave out.
- **Pay above the maximum**, for the check in section 4: Social Security's table of wage earners by level of
  pay for 2023, on file, with $1,698 billion above $160,200, and $304 billion that self-employed people
  earned above it (`REVIEW_pay_above_maximum.md`).
- **The investment income tax**: the Treasury found in 2016 that S corporations' active owners had $277
  billion of the $341 billion that neither this tax nor payroll taxes reached in 2013
  ([table A](https://home.treasury.gov/system/files/131/NIIT-SECA-Coverage.pdf)).

## 3. The method

**The returns are weighted again, for these tables only.** In every class of income from $1 to $1.5 million
the weights change as little as they can until the class has

- the couples' returns, the other returns and the total income it had before,
- the IRS's number of returns with wages, and their wages,
- the IRS's self-employment tax, and
- from $200,000 up, the number of returns that owe the extra Medicare tax and the pay it is taken from.

Above $1.5 million the file's records are made up from IRS counts, with pay as a fixed share of income. There
the pay itself is set: as many returns have pay as owe the extra tax, and one factor for each class brings
that pay to the IRS's amount. Families that file nothing keep their weights.

**Pay** is wages, plus what a worker puts into a retirement plan, plus 92.35% of self-employment earnings, as
the law counts them. Workers in a class put in the same share of their wages, up to the limit. In a couple the
file doesn't say who is self-employed. I take it to be the partner with lower wages. In the Census survey
behind the file, that partner has 51% of couples' self-employment earnings, 35% belong to couples with equal
wages, mostly none, and 14% to the partner with higher wages.

**The tax.** Each person owes the change of the rate on the pay between the limits that the score uses for
that year. The limits are carried back to 2023 with the average wage. Workers bear both halves, as today.
Families are grouped by their income in 2023, and one factor brings the table to the score, as on the other
pages that use the household file. The table can then say how many families pay more.

**The investment income tax on active owners.** In each class of income the IRS counts how many returns have
profits from an S corporation, and how much. I take that share of the class's returns to have the average
profit, and tax it as far as income is above $200,000, or $250,000 for a couple. Those limits don't rise with
prices, so they are carried back to 2023 too. Partners are taken to be spread like the owners of S
corporations, which had 81% of the income in question in 2013.

**What stays.** Every score. The page on covering state and local workers still has no table, because the file
doesn't say who is outside Social Security. The Medicare surcharge page is priced as a surtax and keeps its
table. No other page reads the new weights.

### What I did not choose

- *Holding the extra Medicare tax back as a check.* It is the only count of high pay by income, and it is what
  two of the five pages are about. It is an input, so it can't show that the tables are right. The three
  checks below can.
- *Matching the file itself to the IRS's wages.* It would move the pages on credits and their scores. That
  needs its own plan.
- *Taking off what other taxes lose.* These tables show the change before anybody responds, like all others.

## 4. Checks

1. **Social Security's count.** With the new weights the file has a total of pay above $160,200. Social
   Security counts $2.0 trillion: $1,698 billion of wages and $304 billion of self-employment. No part of
   that sets a weight.
2. **Penn Wharton Budget Model, December 2019**: who would pay if the maximum went from $140,900 to $300,000
   in 2021, by income
   ([table 3](https://budgetmodel.wharton.upenn.edu/estimates/2019-11-18-increase-payroll-taxes/charts.html)).
3. **U.S. Treasury, June 2024**: who pays the payroll taxes of 2025, by tenth of families
   ([table](https://home.treasury.gov/system/files/131/Distribution-of-Tax-Burden-Current-Law-2025.pdf)). The
   Treasury ranks families by cash income adjusted for the size of the family, and I rank them by adjusted
   gross income. Part of any gap is that.

The second and third join the four published tables that the calculator is compared with. I have read both
tables. Nothing in the method will be changed because of them.

## 5. What I expect

By hand, from the counts in sections 1 and 2.

**Share of the tax by income, in percent**

| Page | | below $200,000 | $200,000 to $500,000 | $500,000 to $1 million | $1 million and more |
|---|---|--:|--:|--:|--:|
| End the maximum | today | 0 | 7 | 20 | 73 |
| | expected | 0.5 to 4 | 25 to 34 | 23 to 30 | 37 to 47 |
| Pay above $250,000 | today | 0 | 0 | 18 | 82 |
| | expected | 0 to 2 | 17 to 25 | 25 to 32 | 45 to 55 |
| Maximum at 90% of earnings | today | 0 | 32 | 46 | 22 |
| | expected | 1 to 6 | 60 to 71 | 17 to 26 | 7 to 13 |
| Investment income tax on owners | today | 0 | 11 | 20 | 70 |
| | expected | 0 | 8 to 14 | 15 to 20 | 67 to 76 |

**The rate of 13.4%**, share of each fifth of families, lowest first: today 2.2, 7.4, 13.9, 24.6 and 52.0.
Expected 0.7 to 2, 5.5 to 8, 13 to 16, 22 to 25 and 51 to 56. The groups change as well: today they are fifths
of returns, and the new ones have the families that file nothing.

**The checks**

| Check | Expected |
|---|---|
| Pay above $160,200 in 2023, against $2,002 billion | $1,850 to $2,150 billion |
| People paid more than that (Social Security has 10.9 million wage earners) | 10.5 to 12.5 million |
| Penn Wharton, average gap over seven groups | 1 to 4 share points |
| Treasury, average gap over tenths | 0.5 to 1.5 share points |

**What doesn't move**: the 73 scores, the 131 comparisons, the four published tables compared today, and the
labels that pick Build's packages.

## 6. The first run, and a change for the two lowest classes (December 28, 2026, later)

**The first run.** The weights could be found in every class. With them the file has 11.0 million people paid
more than $160,200 and $1,889 billion above it, and both are in the ranges of section 5. Three tables were made
with the method above:

| Share of the tax, percent | below $200,000 | $200,000 to $500,000 | $500,000 to $1 million | $1 million and more |
|---|--:|--:|--:|--:|
| End the maximum | 1.3 | 29.1 | 25.5 | 44.1 |
| Pay above $250,000 | 0.0 | 18.3 | 26.5 | 55.2 |
| Maximum at 90% of earnings | 3.3 | 59.5 | 26.7 | 10.5 |

Three of the twelve shares are just outside their range: 55.2 (up to 55), 59.5 (from 60) and 26.7 (up to 26).
Nothing is changed because of them. Then the program stopped at the page on the investment income tax. It
divided by the file's returns without any income, and there are none. The table for the rate of 13.4% has not
been made yet.

**What is wrong.** In the two classes below $10,000 of income a few records got far too much weight. A person
with wages of $11,000 and a business loss of $9,000 went from standing for 294 returns to 348,000, and one with
wages of $10,000 and a loss of $9,999 from 451 to 403,000. Up from $10,000 no weight grows more than 11 times.
The reason is that the IRS counts wages of $4,853 for each return with wages in the class from $1 to $5,000,
nearly the top of the class. Much of that belongs to people whose business lost money. The survey has ten such
returns below $10,000.

**The change.** In those two classes the amount of wages is no longer matched. The couples, the other returns,
the income, the number of returns with wages and the self-employment tax still are. The pay on these returns
will then be too low by about $12 billion, a tenth of a percent of all pay. None of it is above any limit, so the
three tables above can't move. The fifths of the 13.4% page can, and the ranges for them stay as they are.

**What would change this again.** If a weight below $10,000 still grows more than the 11 times that happen above,
the match starts at $10,000 and the two classes keep the weights they had.

## 7. Outcome (December 28, 2026)

**The weights.** Every class of income has the counts of section 3, with the change of section 6 below $10,000.
There the largest growth of a weight is now 10.7 times, and it is 11.2 times in the classes above, so the match
stays as section 6 has it. All pay comes to $11,371 billion. The couples, the other returns, the income of each
class and the families that file nothing are as they were. Among the other returns, the ones of somebody's
dependent weigh a little less than before. The tables leave those out, so they have 0.4% more families than the
tables of the other pages (175.2 million in 2023 against 174.5 million).

**The tables**, in percent of the tax:

| Page | | below $200,000 | $200,000 to $500,000 | $500,000 to $1 million | $1 million and more | families that pay more |
|---|---|--:|--:|--:|--:|--:|
| End the maximum | before | 0 | 7.3 | 19.8 | 72.9 | not counted |
| | now | **1.3** | **29.1** | **25.5** | **44.1** | 5.2% |
| Pay above $250,000 | before | 0 | 0 | 17.8 | 82.2 | not counted |
| | now | **0.0** | **18.3** | **26.5** | **55.2** | 2.8% |
| Maximum at 90% of earnings | before | 0 | 32.2 | 45.8 | 22.0 | not counted |
| | now | **3.3** | **59.5** | **26.7** | **10.5** | 5.2% |
| Investment income tax on owners | before | 0 | 10.7 | 19.5 | 69.8 | not counted |
| | now | **0.1** | **11.4** | **17.9** | **70.5** | 1.0% |

| The rate of 13.4%, by fifth of families | lowest | second | third | fourth | highest | families that pay more |
|---|--:|--:|--:|--:|--:|--:|
| before | 2.2 | 7.4 | 13.9 | 24.6 | 52.0 | not counted |
| now | **0.6** | **7.1** | **15.1** | **25.2** | **52.0** | 76.0% |

**The ranges.** Of these 21 shares six are outside the range of section 5, none by more than a point: 55.2
(up to 55), 59.5 (from 60), 26.7 (up to 26), 0.6 (from 0.7), 25.2 (up to 25), and 0.1 where I expected nothing.
The last one comes from single owners with incomes just below $200,000, because the limit in dollars of 2023 is
lower than that. I had overlooked it. Nothing was changed because of any of them.

**The checks**, all in their ranges:

| Check | Expected | Found |
|---|---|--:|
| Pay above $160,200 in 2023, against $2,002 billion | $1,850 to $2,150 billion | $1,889 billion |
| People paid more than that (10.9 million wage earners) | 10.5 to 12.5 million | 11.0 million |
| Penn Wharton, average gap over seven groups | 1 to 4 share points | 3.4 |
| Treasury, average gap over tenths | 0.5 to 1.5 share points | 0.8 |

| Raising the maximum to $300,000, percent of the tax | Penn Wharton | calculated |
|---|--:|--:|
| lowest four fifths | 1 | 0.0 |
| 80th to 90th percentile | 6 | 1.7 |
| 90th to 95th | 20 | 13.4 |
| 95th to 99th | 53 | 60.5 |
| 99th to 99.9th | 18 | 22.1 |
| highest 0.1% | 2 | 2.3 |

The calculation sees this tax higher up than Penn Wharton does. Its paper doesn't say what it counts as income.
In the household file, ranked by adjusted gross income, the fourth fifth of families ends at $112,000, and nobody
in it is paid the $155,000 where this tax begins. So 1% of the tax can't fall there. The three pages on the
maximum say that their shares from about $110,000 to $250,000 may be too low.

In the Treasury's table every tenth is within 2 points. The lowest three tenths get 3.1% of the tax here and 6.6%
there. Part of that is the ranking, as section 4 said.

**What did not move.** The 73 scores, with economic feedback too, the 131 comparisons, the gaps to the four tables
compared before (3.6, 0.2, 1.4 and 2.8), and the labels that pick Build's packages.

**What I learned about the old table.** Its text said that it put too much of the tax on the highest incomes. For
ending the maximum that was 29 points of the tax. Its own total was close to the score all the same, $299 billion
for a score of $282 billion, so a total that fits the score says nothing about the split.

**What is still open.** The file doesn't say who works for a state or a city outside Social Security, so that page
has no table. Partners are taken to be spread like the owners of S corporations. Workers over 50 can put more into
a retirement plan than the limit used here. And the household file itself still has too much pay and too little
business income at high incomes. The pages on credits rest on it, and bringing its kinds of income to the IRS's
amounts is a piece of work of its own.
