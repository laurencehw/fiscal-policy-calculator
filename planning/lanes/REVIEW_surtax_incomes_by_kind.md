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

## 8. Outcome (December 29, 2026)

Every range is met: the five pages, their first tax years, the seven comparisons and the average of the option checks. The other 126 comparisons, the other pages and every table of
shares stayed as they were.

| Page | Before | Now | Tax before the response | Response | First tax year |
|---|--:|--:|--:|--:|--:|
| 5 points above $1 million of taxable income | -402.6 | **-420.3** | 1,056.7 | 636.4 | 100.0 |
| 3 points above $2 million | -235.6 | **-246.3** | 553.6 | 307.3 | 53.3 |
| 2 points above $400,000 of taxable income | -358.0 | **-356.4** | 652.1 | 295.7 | 60.0 |
| Millionaires Surtax Act, 10 points, from 2027 | -779.0 | **-827.7** | 2,021.9 | 1,194.2 | 205.1 |
| Working Americans' Tax Cut Act, the surtax | -781.3 | **-816.1** | 2,268.3 | 1,452.2 | 216.5 |

| Comparison | Published | Before | Now |
|---|--:|--:|--:|
| CBO 2024, 1 point above $20,000 and $40,000 | -1,440.1 | -1,343.6 (6.7% under) | -1,361.0 (5.5% under) |
| CBO 2024, 2 points above $100,000 and $200,000 | -1,051.0 | -970.5 (7.7% under) | -975.5 (7.2% under) |
| CBO 2022, 1 point above the standard deduction | -1,329.1 | -1,327.6 (0.1% under) | -1,338.8 (0.7% over) |
| CBO 2022, 2 points from the fourth bracket | -773.8 | -758.5 (2.0% under) | -755.9 (2.3% under) |
| House bill of 2021 | -227.8 | -118.7 (47.9% under) | -120.5 (47.1% under) |
| Budget Lab at Yale, 10 points above $1 million | -1,500.0 | -788.3 (47.4% under) | -819.7 (45.4% under) |
| Tax Foundation, the surtax of S. 4083 | -1,476.7 | -771.1 (47.8% under) | -802.9 (45.6% under) |

The five option checks on surtaxes average 12.6% (12.9% before), so the limit of 15% stays. Two comparisons moved away from their figures, both by less than a point.

**When the money comes.** The tax of the first years was too low, as the household file had shown. But the response of the first year now falls on more gains and takes that money back: in fiscal 2027 the four
pages that start in 2026 bring in $6B to $23B less than before. What the scores gain comes after 2028, when gains and dividends grow by 2.6% a year on CBO's path and by 5.8% on the old one, so that people's
response takes less. In 2035 the page for 5 points above $1 million brings in $57.1B, where it had $50.2B.

**Two pages differ from the rest.** For 2 points above $400,000 the tax rose by $14.3B and the response by $15.9B, because gains are only a quarter of that tax, where they are about a third of the others. Its total
with economic feedback fell by 1.2%, its score by 0.4%. The Millionaires Surtax Act rose most, by 6.2%. It starts in 2027, when gains and dividends are $1,700B where the old path had $1,388B. In 2026 the two
are $1,750B and $1,312B, so a surtax that starts then loses more to the response of its first year. The Budget Lab's design, with the same rate and threshold from 2026 on, rose by 4.0%.

**The method on years that are over.** It is nearer in all nine cells, and its average miss is 6.9% where one rate for all income misses by 38.4%. So it is adopted.

| Income above | 2021 to 2022: one rate, by kind | 2022 to 2023 | 2021 to 2023 |
|---|--:|--:|--:|
| $1 million | 28.4%, 5.3% | 15.1%, 4.6% | 47.4%, 10.9% |
| $2 million | 33.7%, 5.3% | 17.8%, 5.1% | 57.3%, 11.6% |
| $10 million | 45.5%, 4.2% | 22.4%, 4.6% | 77.7%, 11.0% |

Every miss is too high. Section 2 expected trouble from people whose income is mostly gains, but most of it comes from pay. Returns with $1 million or more had 11.7% less in wages in 2022 than in 2021, while all wages rose
by 5.8%. Either their pay moves with the stock market, or people whose gains fell left the group and took their pay along; the tables can't tell. The method lets a kind of income grow alike in every class, so it
misses both. From 2022 to 2023 wages are the largest part again, then business income.

**CBO's own view of the top**, opened after the method's own shares were worked out:

| Share of the top 1% of returns | 2023 | 2026 | 2030 | 2035 |
|---|--:|--:|--:|--:|
| This method | 20.8% | 22.0% | 21.1% | 21.0% |
| CBO, February 2026 | 22.1% | 23.5% | 22.8% | 23.0% |

The method does what I expected of it: 1.1 points more in 2026 and within 0.4 points of 2023 from 2030 on. CBO has the share rise by 1.4 points to 2026 and stay 0.7 to 0.9 points above 2023. So the
method covers most of the rise to 2026 and a fifth to a third of the one that lasts, and the surtax pages are probably still somewhat low. The pages say this. CBO's level is higher in 2023 already, and its file gives
no reason. No input was changed because of any of it. Whether CBO's path of these shares should be one is a question for the roadmap.

**What the plan left out or had wrong.**

- Step 6 needs the consumer prices of each projection. Those that CBO published in July 2021 were not on file, so the first run of the House bill stopped there and the report showed a zero. They come from table 2 of
  [CBO's own report](https://www.cbo.gov/system/files/2021-07/57218-Outlook.pdf) and are a source that section 3 doesn't name.
- Step 2 calls the total CBO's. It is the IRS's total of 2023 raised by CBO's growth, which is 0.4% below CBO's amount.
- The $1,121B in section 7 holds gains taxed at 25% and 28% as well. The base of the capital gains pages is $1,107.7B, and only that grows.
- Step 5 says that a dollar of gains responds as on the capital gains pages. From the second year on it does, within 1%. In the first year it loses 6.6% more, because gains grow faster than
  dividends to 2026 and only long-term gains can be sold early.

**What followed.** The Act's page and its comparison are now less than 1% apart, so the note that explained their difference is gone. The code that moved a threshold back to 2023 had no use left and went out, with every
score the same to the last digit. Three gap notes got new figures. CBO's next projection was rehearsed with nothing missing, and the first score of a surtax takes 57 milliseconds, where it took 34.

**After pull request #478 (21:02 UTC).** Two more option checks went in before this change, neither on a
surtax. The option checks are now 47 and average 8.5%, and 8.6% without this change.
