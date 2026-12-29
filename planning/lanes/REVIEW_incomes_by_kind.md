# The household file's incomes after 2023, each kind on its own path

Written on December 29, 2026, 12:20 UTC, before any table was computed with the new incomes.

## 1. What is wrong

"Who pays", the second estimate, the change in work and Build's overlaps take their families from one file of households.
Its incomes are for 2023 and are raised to the year of a table. Two things about them are wrong.

**Taxed Social Security counts twice.** The tables by fifths rank households by income before taxes. That income is the total
on the tax return with all Social Security benefits added. Since the household file was rebuilt on December 27, 2026, the
total on the return holds the taxed part of the benefits already
([plan](REVIEW_household_file.md)), and the line that adds the benefits stayed as it was. In the incomes of 2023 the taxed part is $375B. It counts twice for
20.7 million households, $18,100 on average for each, on incomes of $121,800. They stand too high in the ranking and
everybody else too low.

A retired couple with $100,000 from a pension and $50,000 of benefits has an income of $150,000. $42,500 of the benefits are
taxed, so the tables rank them at $192,500.

**Every kind of income grows at one rate.** The file takes the growth of CBO's income per return for all of them. CBO itself
projects each kind, and between 2023 and 2026 they part ways ([CBO, Revenue Projections by Category](https://www.cbo.gov/publication/51138),
February 2026, in `data_files/cbo_income_detail/`):

| Per return, 2023 = 100 | 2026 | 2030 | 2035 |
|---|--:|--:|--:|
| All income on returns, the one rate in use | 119 | 133 | 154 |
| Wages | 112 | 128 | 149 |
| Business income, rents, estates and trusts | 110 | 128 | 152 |
| Interest and other dividends | 121 | 152 | 169 |
| Qualified dividends | 110 | 112 | 144 |
| Capital gains | 169 | 149 | 167 |
| Pensions and withdrawals | 139 | 145 | 163 |
| Social Security benefits, all of them | 120 | 145 | 177 |

So in the law of 2026 the file has $1,267B of gains and dividends in taxable income where CBO projects $1,845B, and $12,995B of other
income where CBO projects $12,400B. The highest incomes consist of gains more than any others, and they grow too little.

## 2. The method

1. **Ranking.** A household's income is what its returns report and the benefits that are not taxed. The untaxed part comes from
   the rule in [26 U.S.C. 86](https://www.law.cornell.edu/uscode/text/26/86), which the calculator has for the S. 4083 page.
2. **Each kind grows as CBO projects that kind**, per return, from 2023 to the year of the table. Rents, estates and trusts go with business
   income, where CBO counts them (Schedule E). Unemployment benefits, a thousandth of all income, go with wages, which is an assumption.
3. **Social Security benefits** grow with CBO's outlays on them, per return. CBO's own line for returns has only the taxed part, which grows
   faster because the law's thresholds of $25,000 and $32,000 stay. The taxed part of each family is worked out again from the
   new incomes. A calendar year takes three quarters of its fiscal year and one of the next. The outlays of 2023 and 2024 are actual ones
   ($1,348.0B and $1,454.4B, CBO's historical table of February 2026).
4. **One more factor for every kind but the benefits**, so that the average income on a return still grows as CBO projects. It is about 1.9% in 2026,
   0.9% in 2030 and 0.5% in 2035. The file needs it because its mix is not the IRS's: it has 116% of the wages that the IRS counts
   for 2023 and 63% of the pensions and 71% of the net gains, which grow most. In each class of income its total is right.
5. **Deductions** keep the one rate, as in the scores of the pages on deductions.
6. The three deductions for tips, overtime and car loans go by the income of 2025. The file's incomes of 2025 come from the same steps now.
7. The change in work takes incomes and pay in the dollars of the year. It divided them by the one rate until now.
8. The Treasury's table of payroll taxes for 2025 is compared with incomes of 2025, like the tables of 2026 with those of 2026. Tables for 2019 and 2021 stay on 2023.

A threshold that somebody types in is in 2023 dollars and rises with average income. That is the scores' rule and stays.

**A check of step 4 before any result.** For each class of income of 2023, I put CBO's growth of each kind on the IRS's own mix of kinds in that class
(Table 1.4), and compared it with what the steps above give the file. For 2026:

| Income in 2023 | One rate | The IRS's mix | This method |
|---|--:|--:|--:|
| $50,000 to $75,000 | 1.19 | 1.16 | 1.18 |
| $75,000 to $100,000 | 1.19 | 1.18 | 1.17 |
| $100,000 to $200,000 | 1.19 | 1.18 | 1.17 |
| $200,000 to $500,000 | 1.19 | 1.17 | 1.17 |
| $500,000 to $1 million | 1.19 | 1.18 | 1.17 |
| $1 million to $2 million | 1.19 | 1.20 | 1.22 |
| $2 million to $5 million | 1.19 | 1.23 | 1.24 |
| $5 million to $10 million | 1.19 | 1.26 | 1.27 |
| $10 million and more | 1.19 | 1.36 | 1.32 |

Nothing in the method is set to bring a table closer to a published one, and no kind's growth is chosen by its effect.

## 3. What it touches

- **No score and no comparison of a score.** The scores of the credits have families of their own, whose incomes all grow with wages per return. Pay is 97% of
  the income of families with children under $200,000, and 96% for workers without children under $30,000, so they stay. The scores of deductions, rates and the
  minimum tax rest on the IRS's returns, whose incomes also grow at one rate. That is a gap of its own and goes on the roadmap.
- **The 21 pages** whose "Who pays" table comes from the household file, in the fifths, the tenths and the classes of income.
- **The second estimate** of 15 pages, ten times the file's total for one year.
- **The total with economic feedback** of the 24 pages where households decide the spending or the work.
- **Build**: the seven overlaps measured on the file, the labels of who pays, and what follows from them for the starting packages.
- **Published tables**: the two for 2026 and the one for 2025. The other five are compared on the incomes of 2023, tax return by tax return,
  so neither change reaches them.

## 4. What I expect

The ranges come from the table of growth above. The income of returns with less than $1 million falls by 1% to 2% against today's file. That of returns with more than $10 million rises by
11%, and that between by 2% to 6%. Incomes taxed at the ordinary rates fall by about 2% before deductions and 2.6% after them. The amount above a high
threshold moves more than the income itself. The first change moves working families up in the ranking and retired ones down. The second moves them the other
way, by less.

| Page, first year | Figure | Now | Expected |
|---|---|--:|---|
| 5 points off every bracket | Total, $B | −553.0 | −532 to −546 |
| | Highest fifth, % | 67.5 | 67.5 to 69 |
| | $1 million and more, % | 18.3 | 18 to 19.2 |
| 2 points off above $50,000 | Total, $B | −149.3 | −140 to −147 |
| | Highest fifth, % | 94.3 | 94 to 95.3 |
| 39.6% top rate | Total, $B | 52.5 | 49 to 51.8 |
| | $1 million and more, % | 85.7 | 85.5 to 87.5 |
| 45% top rate | Total, $B | 121.5 | 113 to 119 |
| The 2017 law's rates | Total, $B | −335.5 | −318 to −331 |
| | Highest fifth, % | 78.6 | 78.5 to 80 |
| 5 points on income above $1 million | Total, $B | 91.8 | 99 to 107 |
| 3 points for the highest incomes | Total, $B | 47.1 | 50.5 to 55 |
| 2 points on incomes above $400,000 | Total, $B | 58.2 | 60 to 64.5 |
| | $1 million and more, % | 87.7 | 88 to 90 |
| Millionaires Surtax Act, 2027 | Total, $B | 189.0 | 199 to 211 |
| Working Americans' surtax | Total, $B | 192.6 | 208 to 223 |
| Working Americans' tax cut | Total, $B | −126.2 | −123 to −128 |
| | Second, third and fourth fifth, % | 13.5, 46.9, 39.3 | 12.5 to 14.5, 45 to 48, 37.5 to 41.5 |
| Child credit extended (archived) | Highest fifth, % | 45.4 | 45 to 46.7 |
| End of the SALT cap | Total, $B | −70.4 | −68.5 to −72 |
| | $1 million and more, % | 67.9 | 67 to 70 |
| $40,000 cap kept, 2030 | Total, $B | −37.8 | −36.8 to −38.4 |
| | Highest fifth, % | 85.9 | 85.8 to 87.5 |
| End of the SALT deduction | Total, $B | 49.8 | 48.8 to 50.5 |
| | Highest fifth, % | 85.1 | 85.1 to 86.6 |
| End of the mortgage deduction | Total, $B | 40.9 | 39.9 to 41.2 |
| | Highest fifth, % | 86.2 | 86.2 to 87.6 |
| Higher payroll tax rate, 2035 | Highest fifth, % | 52.1 | 52 to 53.8 |
| | Second fifth, % | 7.0 | 6.2 to 7 |
| Social Security maximum at 90% of pay | $200,000 to $500,000, % | 49.8 | 49.8 to 53 |
| | $1 million and more, % | 14.2 | 12.8 to 14.5 |
| End of that maximum | $1 million and more, % | 49.6 | 48 to 50.5 |
| Tax above $250,000 of pay | $1 million and more, % | 61.5 | 60 to 62.5 |
| Tax on investment income widened, 2028 | $1 million and more, % | 74.6 | 74 to 76.5 |

- **Second estimates** are ten times these totals. The four surtaxes move most, by 5% to 15%.
- **The total with economic feedback** moves by less than 0.5% on every page, except by up to 0.7% on the cut of 5 points.
- **Overlaps on Build**: each by at most 1.5 points.
- **Labels on Build**: none changes. The one on ending the mortgage deduction is half a point under a limit and is the likeliest to.
- **Published tables**, average gap in points: ending the SALT deduction 0.69 now, 0.5 to 1.0; ending the mortgage deduction 0.45, 0.3 to 0.8;
  payroll taxes of 2025 0.79, 0.6 to 1.0.
- **Beside CBO, 2026**: gains and dividends in taxable income $1,560B to $1,680B (CBO $1,845B), other taxable income within 3.5% of CBO's, the tax before credits within
  2.5% of CBO's in 2026, 2030 and 2035 (within 1% now). The taxed part of Social Security grows by 39% to 43% per return to 2026 (CBO 35%).

The two changes are run one after the other, the ranking first, and the outcome says what each did.

## 5. What stays open

- The mix of kinds in the file is not the IRS's in 2023 (step 4). At the top, wages also stand for business income. Matching it is a change of the file itself.
- The number of older people grows faster than the number of returns. The file raises everybody's benefits and pensions instead.
- The gains of a family that had some in 2023 grow by the whole 69%. In fact more families may have some.

## 6. A correction to this plan

Written on December 29, 2026, 12:23 UTC, after the ranking was changed and before any income was.

**Section 1 is wrong about where the double count shows.** No table on the site ranks households. The fifths, tenths and classes of the 21 pages rank
families by the total on their tax return, which has the taxed benefits once. I ran the 21 tables with the ranking corrected, and nothing in them moved. The
household ranking is used in one place on the site: the view with economic feedback sorts households into thirds to
work out how much of a tax change is spent. It also takes the same income to work out how much people's income changes. So the first change can
move the total with economic feedback of the 24 pages in section 3, and no table. In the library, the option `unit="household"` has it too.

The ranges for the fifths in section 4 had a part for that change. Without it only the second one is left: pay grows more slowly than the income at which a
fifth begins, so working families move down a little in the ranking and retired ones up. These ranges take the place of the ones in section 4. The
others there don't rest on the ranking and stay.

| Page, first year | Figure | Now | Expected |
|---|---|--:|---|
| 5 points off every bracket | Highest fifth, % | 67.5 | 66.8 to 68.3 |
| 2 points off above $50,000 | Highest fifth, % | 94.3 | 93.8 to 94.8 |
| The 2017 law's rates | Highest fifth, % | 78.6 | 77.9 to 79.3 |
| Child credit extended (archived) | Highest fifth, % | 45.4 | 43.6 to 45.2 |
| Working Americans' tax cut | Second, third and fourth fifth, % | 13.5, 46.9, 39.3 | 13.3 to 14.8, 46 to 48.5, 37 to 39.5 |
| $40,000 cap kept, 2030 | Highest fifth, % | 85.9 | 84.8 to 86.2 |
| End of the SALT deduction | Highest fifth, % | 85.1 | 84.2 to 85.5 |
| End of the mortgage deduction | Highest fifth, % | 86.2 | 85.3 to 86.6 |
| Higher payroll tax rate, 2035 | Highest fifth, % | 52.1 | 51 to 52.2 |
| | Second fifth, % | 7.0 | 6.9 to 7.5 |

The first change alone moves the total with economic feedback of a page by less than 0.3%.

## 7. The thirds of households go by the year's incomes

Written on December 29, 2026, 12:36 UTC, after the first run with the new incomes and before this change.

The view with economic feedback sorts households into thirds by income before tax, and each third spends its own share of a change in tax. The code
sorts them by their incomes of 2023. As long as every income grew at one rate, that gave the same order as the incomes of the year of the tax
change. Now it doesn't, so the households are sorted by the incomes of that year. Earners are sorted by their own pay, which grows at one
rate for everybody, so their groups stay.

I expect the total with economic feedback of every page to move by less than 0.1% because of it.

## 8. Outcome

Written on December 29, 2026, 13:30 UTC, after the export. Figures outside their range are bold. The ranges are those of section 4, and
of section 6 where it replaced them.

**No score moved, and no comparison of a score.** The scores of the site's 75 pages and the 133 comparisons are what they were.

| Page, first year | Figure | Before | Expected | Now |
|---|---|--:|---|--:|
| 5 points off every bracket | Total, $B | −553.0 | −532 to −546 | −539.4 |
|  | Highest fifth, % | 67.5 | 66.8 to 68.3 | 67.4 |
|  | $1 million and more, % | 18.3 | 18 to 19.2 | **17.5** |
| 2 points off above $50,000 | Total, $B | −149.3 | −140 to −147 | −142.5 |
|  | Highest fifth, % | 94.3 | 93.8 to 94.8 | 94.7 |
| 39.6% top rate | Total, $B | 52.5 | 49 to 51.8 | 49.7 |
|  | $1 million and more, % | 85.7 | 85.5 to 87.5 | **84.9** |
| 45% top rate | Total, $B | 121.5 | 113 to 119 | 114.8 |
| The 2017 law's rates | Total, $B | −335.5 | −318 to −331 | −323.6 |
|  | Highest fifth, % | 78.6 | 77.9 to 79.3 | 78.6 |
| 5 points on income above $1 million | Total, $B | 91.8 | 99 to 107 | 102.1 |
| 3 points for the highest incomes | Total, $B | 47.1 | 50.5 to 55 | 52.5 |
| 2 points on incomes above $400,000 | Total, $B | 58.2 | 60 to 64.5 | 61.9 |
|  | $1 million and more, % | 87.7 | 88 to 90 | 88.4 |
| Millionaires Surtax Act, 2027 | Total, $B | 189.0 | 199 to 211 | 203.8 |
| Working Americans' surtax | Total, $B | 192.6 | 208 to 223 | 214.5 |
| Working Americans' tax cut | Total, $B | −126.2 | −123 to −128 | **−129.3** |
|  | Second fifth, % | 13.5 | 13.3 to 14.8 | 13.4 |
|  | Third fifth, % | 46.9 | 46 to 48.5 | 46.1 |
|  | Fourth fifth, % | 39.3 | 37 to 39.5 | **40.0** |
| Child credit extended (archived) | Highest fifth, % | 45.4 | 43.6 to 45.2 | **45.3** |
| End of the SALT cap | Total, $B | −70.4 | −68.5 to −72 | −68.9 |
|  | $1 million and more, % | 67.9 | 67 to 70 | 68.4 |
| $40,000 cap kept, 2030 | Total, $B | −37.8 | −36.8 to −38.4 | −38.1 |
|  | Highest fifth, % | 85.9 | 84.8 to 86.2 | 86.1 |
| End of the SALT deduction | Total, $B | 49.8 | 48.8 to 50.5 | 49.7 |
|  | Highest fifth, % | 85.1 | 84.2 to 85.5 | 85.3 |
| End of the mortgage deduction | Total, $B | 40.9 | 39.9 to 41.2 | 40.6 |
|  | Highest fifth, % | 86.2 | 85.3 to 86.6 | 86.3 |
| Higher payroll tax rate, 2035 | Highest fifth, % | 52.1 | 51 to 52.2 | 51.3 |
|  | Second fifth, % | 7.0 | 6.9 to 7.5 | 7.3 |
| Social Security maximum at 90% of pay | $200,000 to $500,000, % | 49.8 | 49.8 to 53 | 51.5 |
|  | $1 million and more, % | 14.2 | 12.8 to 14.5 | 13.5 |
| End of that maximum | $1 million and more, % | 49.6 | 48 to 50.5 | **48.0** |
| Tax above $250,000 of pay | $1 million and more, % | 61.5 | 60 to 62.5 | **59.5** |
| Tax on investment income widened, 2028 | $1 million and more, % | 74.6 | 74 to 76.5 | 74.2 |

| Other figures | Expected | Now |
|---|---|--:|
| Second estimates of the surtaxes | 5% to 15% higher | 6% to 11% higher |
| Total with economic feedback, largest move | 0.5%, and 0.7% for the cut of 5 points | 0.42%, and 0.06% |
| because of the ranking alone | less than 0.3% | 0.01% |
| because of the thirds alone (section 7) | less than 0.1% | 0.02% |
| Overlaps on Build, largest move | 1.5 points | 0.05 points |
| Labels of who pays on Build | none | none |
| Published table, end of the SALT deduction, average gap | 0.5 to 1.0 | 0.67 |
| End of the mortgage deduction | 0.3 to 0.8 | 0.46 |
| Payroll taxes of 2025 | 0.6 to 1.0 | 0.75 |
| Gains and dividends in taxable income, 2026 | $1,560B to $1,680B | $1,608B |
| Other taxable income beside CBO, 2026 | within 3.5% | 1.9% over |
| Tax before credits beside CBO, 2026, 2030 and 2035 | within 2.5% | 0.7%, 0.9% and 0.9% under |
| Taxed Social Security per return to 2026 | 39% to 43% | 39.5% |

**Seven of the 36 figures in the first table missed their range**, two of them by less than 0.1.

- **The class with $1 million and more** has a smaller share than I expected of four changes that reach ordinary income or pay. I expected the
  higher incomes at the top to raise it. In 2026 the class has $158B more income than with one rate, but $301B more gains and dividends and $136B less in wages.
  What it pays at the ordinary rates is on $2,096B instead of $2,234B, and a change of those rates doesn't reach the rest. Pay grows more slowly than all income, so
  fewer families pass a line that stays at $1 million: 1.05 million of them instead of 1.10.
- **The Working Americans' tax cut** costs more. The cut ends at an income that rises with the average. Pay now grows more slowly
  than that, so 65.9 million families gain instead of 65.0, and by $1,962 instead of $1,943. The fourth fifth gets most of it.
- **The archived child credit.** Its highest fifth has 45.25%, and the range ended at 45.2%.

**What the two changes did.** The double count moved no total with economic feedback by more than 0.01%. The rest comes from the incomes.

**The surtaxes: a finding about the scores.** Before the table is scaled, the file gives $102.1B for 5 points above $1 million in 2026, where the score has $88.2B. All five
surtax pages have such a gap now:

| Page, first year | Score's amount, $B | The file, one rate | The file, by kind |
|---|--:|--:|--:|
| 5 points on income above $1 million | 88.2 | 91.8 | 102.1 |
| 3 points for the highest incomes | 47.1 | 47.1 | 52.5 |
| 2 points on incomes above $400,000 | 55.4 | 58.2 | 61.9 |
| Millionaires Surtax Act, 2027 | 189.1 | 189.0 | 203.8 |
| Working Americans' surtax | 192.3 | 192.6 | 214.5 |

The two were within 5% of each other while both let all income grow at one rate. The scores still do. Only their behavioral response has the gains on their own
path. So the surtaxes are probably scored too low, above all in the first years, when CBO expects the most gains. That needs a plan of its own, because it
moves scores and comparisons, and it is on the roadmap.

**Beside CBO.** The file has 13% less in gains and dividends than CBO projects for 2026, and it had 31% less with one rate. For 2023 it has 9% less. The
rest is the mix of the file itself (section 5).

**A gap in the rehearsal.** When the household calculation fails, a page falls back to a rougher table and only a warning says so. The rehearsal of
CBO's next projection did not look for that warning, and this change adds a new way to fail. It looks for it now, and finds none.
