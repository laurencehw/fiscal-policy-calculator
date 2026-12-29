# The income that a surtax reaches, each kind on its own path

Written on December 29, 2026, 13:55 UTC, before any score was computed with the new incomes.

## 1. What is wrong

A surtax falls on all income above a threshold. The calculator reads that income from the IRS's tables for 2023, by class of income
and filing status, and carries it to each year of the score. Two things in this step are wrong.

**All income above a threshold grows at one rate.** It is the growth of all income on returns, and CBO projects each kind apart
([Revenue Projections by Category](https://www.cbo.gov/publication/51138), February 2026, in `data_files/cbo_income_detail/`).
Between 2023 and 2026 wages per return grow by 12% and capital gains by 69%, because 2023 was a weak year for gains. The highest
incomes have more gains than any others:

| Income in 2023 | Gains and qualified dividends, share | Growth per return to 2026 on its own mix | The one rate |
|---|--:|--:|--:|
| $200,000 to $500,000 | 6% | 17% | 19% |
| $500,000 to $1 million | 11% | 18% | 19% |
| $1 million to $2 million | 17% | 20% | 19% |
| $2 million to $5 million | 23% | 23% | 19% |
| $5 million to $10 million | 29% | 26% | 19% |
| $10 million and more | 47% | 36% | 19% |

**The gains are counted twice in different amounts.** The tax before anybody responds has the gains of 2023 at the one rate, and
the response has them on the path of the capital gains pages, which is 5.8% a year with household wealth. In 2026 that is 23%, 18% and,
in CBO's projection, 63% above 2023 for gains and dividends together.

The household file, where each family grows by its own kinds since the plan before this one
([plan](REVIEW_incomes_by_kind.md), section 8), gives 8% to 16% more than the scores of the five live surtaxes in their first year.

A smaller fault shows up on older projections. The calculator counts growth from the projection's own amount for 2023. The one of
June 2024, which most option checks run on, had $1,398B of capital gains for 2023 and the IRS counted $981B. Growth from a projected
amount, put on the counted one, gives less than CBO expected.

## 2. The method

1. **The tables in a later year.** Each class and filing status of the IRS's 2023 tables is carried to each year. The number of
   returns grows as CBO projects it, by one rate for all, as now. The average income of a class grows with the class's own mix of
   kinds (IRS, table 1.4), each on CBO's path per return: wages with unemployment benefits; business income with partnerships, S corporations,
   rents and estates; interest and other dividends; qualified dividends; capital gains net of losses; pensions and withdrawals; and
   taxed Social Security. What a class has beside these kinds (3.7% of the income in the top class, less in the others above $100,000) grows
   as the class does. The table has no filing status, so each status in a class gets the class's mix, as for gains now.
2. **One factor for all classes**, so that all income in the tables is CBO's total for the year. I expect it within 1% of 1.
3. **Growth from what was counted.** Where a projection was made less than three years after the year of the tables, its amount for that year was itself a
   projection. Its growth is then counted from the amount in the first projection on file that was made later. This concerns incomes. The number
   of returns keeps the projection's own growth.
4. **Taxable income.** The deductions per return of every class grow by one factor, set so that all taxable income is CBO's. Until
   now taxable income grew at one rate, which put a part of the 2025 law's deductions for tips, overtime, car loans and older people on
   the highest incomes.
5. **The response has the same gains as the tax.** The amounts by rate, the long-term part and the national total are those of the year. The
   elasticities, the extra response of the first year and the effect of unsold gains on later sales stay as on the capital gains pages.
6. **The law of the year.** The start of the top bracket and the rates below it come from the projection's schedule for the year that is scored,
   as for a change of the ordinary rates. Until now they were those of 2023.
7. **A typed threshold** is in 2023 dollars and rises with adjusted gross income per return, on both measures of income, as for a change of the
   ordinary rates and in "Who pays". A surtax on taxable income used taxable income per return.
8. **Older projections** (2018 to 2022) move every kind by the one factor that moves all incomes now, because their own paths by kind are not on file.
9. **A baseline without CBO's detail** keeps one rate for all income.

Nothing else changes: how a class is split at a threshold, the two elasticities of other income, when the money arrives, and the parts that are left
out. Nothing in the method is set to bring a score closer to a published one.

What stays out: inside a class everybody's income grows alike. People whose income is mostly gains grow more than their neighbors, and some of them cross
a threshold that this method keeps them under. The household file has that.

## 3. Sources

- IRS, *Individual Income Tax Returns Complete Report* (Publication 1304), table 1.4, for 2021, 2022 and 2023. Scripts are refused the workbooks, so the
  amounts come from the public copy that `scripts/build_pay_by_income.py` reads already, at the same commit and SHA-256, and are written only if
  the copy's table 1.1 agrees with the one on file.
- CBO's projections by category, on file for the three editions. In the IRS's tables for 2022 each kind adds up to CBO's line: wages 9,739.0 and 9,739, interest and
  other dividends 232.7 and 233, qualified dividends 313.2 and 313, pensions 1,349.5 and 1,350, taxed benefits 458.5 and 459. CBO's gains also hold
  the sale of business property ($32B in 2022) and its business income holds farms (-$25B).

## 4. What I know before the first run

- The present scores and their two parts, below, and the household file's first years.
- The growth of each kind and the mix of each class, from which I worked out the ranges by hand.
- The gap of every comparison today. Counting growth from what was counted raises the income of the comparisons on the projection of June 2024 by
  1.7%, and they are all under their published figures. So I know that this step brings most of them closer. It is right whatever it does to them, because CBO's
  option was priced on CBO's own total for the year.

## 5. Two checks that need no published score

**The method on years that are over.** With the IRS's tables for 2021 and 2022 I carry the classes to 2022 and 2023, with the IRS's own national totals for each kind,
and compare the income above $1 million, $2 million and $10 million with what the IRS counted there. That tests the step from kinds to classes, once with one rate for all
income and once kind by kind. I have not looked at the classes of 2021 and 2022. I expect the new method to be nearer in at least eight of the nine cells and its
average miss to be under half of the old one's. **If it is not nearer on average, the method is not adopted.**

**CBO's own view of the top.** CBO's file has the share of all income that the top 1%, 5% and 10% of returns will have in each year. I have not opened these lines. With one rate
the shares never change. I expect the new method to put the top 1% about 1.1 points higher in 2026 than in 2023 and within 0.4 points of 2023 from 2030 on. I will report how CBO's
path compares. No input is changed because of it.

## 6. What I expect

Ten years, FY2026 to FY2035, $ billions. The first number in brackets is the tax before anybody responds, the second is the response.

| Page | Now | Expected |
|---|--:|--:|
| 5 points above $1 million of taxable income | -402.6 (1,013.0, 610.4) | -410 to -445 |
| 3 points above $2 million | -235.6 (528.5, 292.9) | -242 to -266 |
| 2 points above $400,000 of taxable income | -358.0 (637.8, 279.8) | -354 to -380 |
| Millionaires Surtax Act, 10 points, from 2027 | -779.0 (1,960.1, 1,181.1) | -800 to -880 |
| Working Americans' Tax Cut Act, the surtax | -781.3 (2,171.1, 1,389.9) | -795 to -875 |

So the five pages rise by about 2% to 10%, less than the first year alone suggests. Three things work against each other. The tax before the response rises by 9% to 13% in
2026 and by about 2% after 2030. The response rises as well, by about a third for the gains of 2026, the year in which it is largest. And after 2030 gains
grow more slowly in CBO's projection than on the path in use, so the response falls a little.

| Tax before the response, first tax year | Score now | Household file | Expected |
|---|--:|--:|--:|
| 5 points above $1 million | 88.2 | 102.1 | 95 to 102 |
| 3 points above $2 million | 47.1 | 52.5 | 51 to 56 |
| 2 points above $400,000 | 55.4 | 61.9 | 58 to 63 |
| Millionaires Surtax Act (2027) | 189.1 | 203.8 | 199 to 212 |
| Working Americans' surtax | 192.3 | 214.5 | 206 to 221 |

| Comparison | Published | Now | Expected | Expected gap |
|---|--:|--:|--:|--:|
| CBO 2024, 1 point above $20,000 and $40,000 | -1,440.1 | -1,343.6 (6.7% under) | -1,350 to -1,400 | 3% to 6% under |
| CBO 2024, 2 points above $100,000 and $200,000 | -1,051.0 | -970.5 (7.7% under) | -965 to -1,025 | 2% to 8% under |
| CBO 2022, 1 point above the standard deduction | -1,329.1 | -1,327.6 (0.1% under) | -1,330 to -1,375 | 0% to 3% over |
| CBO 2022, 2 points from the fourth bracket | -773.8 | -758.5 (2.0% under) | -745 to -800 | 4% under to 3% over |
| House bill of 2021, 5% above $10 million, 8% above $25 million | -227.8 | -118.7 (47.9% under) | -95 to -135 | 41% to 58% under |
| Budget Lab at Yale, 10 points above $1 million | -1,500.0 | -788.3 (47.4% under) | -805 to -875 | 42% to 46% under |
| Tax Foundation, the surtax of S. 4083 | -1,476.7 | -771.1 (47.8% under) | -790 to -860 | 42% to 47% under |

The five option checks on surtaxes average 12.9% now, and I expect 10.5% to 14.5%. Their limit is 15%. If they go above it, the limit stays and the owner decides. The
House bill may well come out farther from its figure: on that projection gains are a third to two fifths higher from 2022 to 2024 than the calculator has them, and the response to a surtax
of 8 points takes more from an extra dollar of gains than the tax brings.

Everything else on the list stays: the other 126 comparisons, the other 70 pages, and every table of shares in "Who pays". The dollar amounts in the tables of the five pages follow the
score of their first year. The totals with economic feedback move with the scores. In Build only the two acts of Congress are listed.

## 7. Found on the way, left for a plan of its own

The capital gains pages take the IRS's gains of 2023 ($1,121B at the preferential rates) and let them grow by 5.8% a year with household wealth. That gives $1,328B for 2026, where CBO
projects $1,845B. Over 2026 to 2035 the two paths add up to nearly the same, 2.7% apart, so the ten-year scores are close while the first years are too low and the last ones too high. On the
projection of June 2024 the difference is larger. It moves pages and comparisons of its own and goes on the roadmap.
