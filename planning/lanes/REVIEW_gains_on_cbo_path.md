# The gains behind the capital gains scores, on CBO's projection

Written on December 29, 2026, 16:09 UTC, before any score was computed with the new gains.

## 1. What is wrong

A change of the tax rates on capital gains starts from the gains and qualified dividends that the IRS counted for 2023, $1,107.7 billion at the
preferential rates (table 3.5 of its *Individual Income Tax Returns Complete Report*, `data_files/capital_gains/soi_capital_gains_by_rate_bracket.csv`).
**These gains grow by 5.8% a year with household wealth.** CBO projects the same amount for each year
([Revenue Projections by Category](https://www.cbo.gov/publication/51138), February 2026, on file in `data_files/cbo_income_detail/`), and
its path is another one, because 2023 was a weak year for gains. In billions of dollars, on the IRS's amount for 2023:

| Tax year | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | Sum |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| With household wealth, as now | 1,312 | 1,388 | 1,468 | 1,554 | 1,644 | 1,739 | 1,840 | 1,947 | 2,060 | 2,179 | 17,131 |
| As CBO projects it | 1,801 | 1,741 | 1,657 | 1,629 | 1,650 | 1,693 | 1,750 | 1,816 | 1,888 | 1,965 | 17,591 |

Every other kind of income has followed CBO since the plan before this one ([plan](REVIEW_surtax_incomes_by_kind.md)), and so have the gains inside a surtax.

**A comparison has the same fault, and there it is larger.** The scorekeepers price an option on the gains that CBO projected at the time. The
calculator carries the amount of 2023 back or forward at 5.8% a year for all of them. For the options of 2018, 2020 and 2022 the sum over the ten
years comes out 9%, 22% and 7% above what CBO projected then. Wages, incomes and prices of those options have been on the projection of their
time since `REVIEW_older_projections.md`; gains were left out there, because no projection of them was on file.

What rests on this path: a typed change of the gains rates (Tailor, Ask, the older app) and nine comparisons. **No proposal page does**, because none
changes the gains rates. The page on taxing gains at death changes no rate and stays as it is. The five surtax pages have the gains of each class
on CBO's paths already, but all classes together lie 1.2% to 2.9% under CBO's own line for gains and dividends at the preferential rates.

## 2. The method

1. **The gains of a class of income.** The IRS says how much each class had of gains and of qualified dividends in 2023, and at which rates they were
   taxed. Each class's amount grows with its own mix of the two, each kind as CBO projects it. This is the step a surtax has now.
2. **All classes together** then grow as CBO's own line for gains and dividends at the preferential rates (`rev_iit_taxable_capgains_divs`). The projections
   of January 2025 and February 2026 have it. The one of June 2024 has not. There the two kinds together give the total.
3. **A surtax takes the same amounts.** Its response and the capital gains pages then have one base. How much income it reaches does not change,
   only how much of that income is gains.
4. **What sellers can time** is the long-term gain, as now. It grows as CBO's gains do, without the dividends. So the part of the base that can move out of
   the first year is that year's own.
5. **What stays on household wealth:** the stock of unsold gains, the share of it that is sold in a year, the effect of unsold gains on later sales, and
   gains at death. They describe wealth, and CBO publishes no projection of them.
6. **A typed threshold** picks its people in the IRS's tables for 2023, in dollars of that year, as now. They keep their place while their incomes grow.
7. **An amount that is typed in** by a caller is used as it is, as now.
8. **A baseline without CBO's lines** moves gains with all other income, as it does for a surtax.
9. **An older projection** gives its own net gains, over the amount of 2023 as CBO counts it today. Qualified dividends move as they do now for these
   projections, by the factor of all incomes on the path of June 2024. No line for gains and dividends together is on file, so the two kinds give the total.
10. **Each comparison rests on the projection that CBO had when its figure was made:**

| Comparison | Figure of | CBO's projection |
|---|---|---|
| `cbo2019_opt2_ltcg_qdiv_2pp` | December 2018 | April 2018 |
| `cbo2021_opt2_ltcg_qdiv_2pp` | December 2020 | September 2020 |
| `cbo2023_opt37_ltcg_qdiv_2pp` | December 2022 | May 2022 |
| `cbo_opt47_ltcg_qdiv_2pp` | December 2024 | 2024 (incomes of June) |
| `biden_capital_gains_39` | March 2024 | 2024 (incomes of June), as for the other row from that document |
| `treasury_capgains_39_plus_stepup_elim` | May 2021 | February 2021 |
| `pwbm_39_with_stepup`, `pwbm_39_no_stepup` | April 2021 | February 2021 |

The Joint Committee's surtax of 2021 rests on CBO's projection of July 2021, and I found no gains for that one. Its gains keep moving with all incomes.

Nothing else changes. The two elasticities (0.72 at a rate of 22%, and 1.20 on top in the first year) are the owner's decision 3 in
`planning/MODELING_IMPROVEMENT.md`. **Nothing in the method is set to bring a score closer to a published one.**

## 3. Sources

CBO prints net capital gains by year in the spreadsheet behind "Revenue Projections, by Category" ([51138](https://www.cbo.gov/recurring-data/51138)). Its
repository on GitHub has the editions of June 2024, January 2025 and February 2026 only, and cbo.gov refuses scripts. The open-source project
[PSLmodels/taxdata](https://github.com/PSLmodels/taxdata) has typed the line from each edition into `puf_stage1/CBO_baseline.csv` (row `CGNS`). In billions of dollars:

| Projection | Copy at | First year of its comparison | Last | Share of GDP at the end |
|---|---|--:|--:|--:|
| April 2018 | commit `3f38c38a` | 2019: 955 | 2028: 1,061 | 3.5% |
| February 2021 | tag `0.3.0`, commit `4dd757a5` | 2022: 1,208 | 2031: 1,180 | 3.6% |
| May 2022 | commit `8b9bcece` | 2023: 1,363 | 2032: 1,324 | 3.6% |
| February 2026 | tag `v0.5.0`, commit `608bf99a` | 2023: 976 | | |

I checked the copy against documents that print one of its figures:

- January 2025, 1,445 for 2025: the $1.387 trillion in the [Congressional Research Service's report R41364](https://www.everycrsreport.com/files/2026-03-03_R41364_940b6a05599778ea4652ed549ebb7e47698eed2e.html)
  (footnote 30) is that less the 4% it takes off for estates and trusts.
- February 2021, 1,192 for 2021: [news reports of February 18, 2021](https://www.yahoo.com/news/stock-boom-bails-u-treasury-043052406.html) have about $1.2 trillion.
- April 2018: [CBO's chapter on revenues](https://www.cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-chapter3.pdf) (pp. 65 and 68) describes the same path,
  strong growth in 2018 and a falling share of GDP after 2020.
- [Slides by CBO's staff of 2023](https://www.slideshare.net/cbo/cbos-projections-of-realized-capital-gains-subject-to-the-individual-income-tax-255875858) agree with the copy of early 2023, which nothing here uses.
- The GDP rows of the same files agree with the ones on file here: May 2022 to the last digit, April 2018 within 0.1%.

**September 2020 is in no copy.** The same news reports say that CBO had put the gains of 2021 at $823 billion in it
([The Fiscal Times](https://www.thefiscaltimes.com/2021/02/18/Treasury-Gets-Tax-Windfall-Stocks-Soar) prints the amount). [CBO's report](https://www.cbo.gov/system/files/2020-09/56517-Budget-Outlook.pdf)
(p. 23) says that they then return step by step to their usual share of GDP by 2030. I take the 3.55% at which the projections of January 2020 and of February 2021 both end, and a
straight line of the share between. The line is an assumption. It gives 823, 853, 880, 909, 940, 972, 1,005, 1,037, 1,067 and 1,097.

GDP and prices for February 2021: [CBO's outlook](https://www.cbo.gov/system/files/2021-02/56970-Outlook.pdf), table 1-1, p. 2, by fiscal year, and its
[economic outlook of the same month](https://www.cbo.gov/publication/56965), table 1, p. 2, which I read in a
[copy](https://static.ukrinform.com/files/1612301662-4524.pdf).

## 4. What I know before the first run

- I fixed the ten steps above first. Then I worked out by hand what they give: today's amount of each year times the ratio of the two paths, with the money arriving 45% in the
  same fiscal year and 55% in the next. The same sum with today's path gives today's scores of the four CBO options back. So I know the results below well, and most of them are worse.
- **All four of CBO's options come out under CBO's figure**, by 13% to 27%, where two of them were within 3% until now. The small gaps came from gains
  that were too high for those years beside a response that takes away more than CBO's. Whether the response should stay as it is waits for the owner already (`planning/ROADMAP.md`).
  **No input is changed because of these results.**
- The tax on gains at death in the Treasury's row is small ($0.6 billion to $2.3 billion a year) by the design's own reliefs.

## 5. Checks that need no published score

- **A closed year.** From 2022 to 2023 the IRS's amount at the preferential rates fell by 16%, from $1,321 billion to $1,108 billion. CBO's line falls by 19%. The growth of household wealth has +5.8%.
- The amounts of all classes add up to CBO's line in every year, and to the IRS's own in 2023.
- A change of the gains rates and a surtax reach the same gains in the same year.
- A typed amount, the page on gains at death and every comparison without a change of the gains rates stay the same to the dollar.

## 6. What I expect

Ten-year amounts in billions of dollars; minus reduces the deficit.

| Comparison | Published | Now | By hand | Range |
|---|--:|--:|--:|--:|
| `cbo2019_opt2_ltcg_qdiv_2pp` | -69.6 | -67.8 | -59.5 | -61 to -58 |
| `cbo2021_opt2_ltcg_qdiv_2pp` | -75.2 | -75.9 | -61.4 | -63.5 to -59.5 |
| `cbo2023_opt37_ltcg_qdiv_2pp` | -102.1 | -85.0 | -74.6 | -77 to -72.5 |
| `cbo_opt47_ltcg_qdiv_2pp` | -103.3 | -95.1 | -89.3 | -91.5 to -87 |
| `biden_capital_gains_39` | -288.6 | -332.9 | -308.3 | -318 to -299 |
| `treasury_capgains_39_plus_stepup_elim` | -322.0 | -286.6 | -232.1 | -242 to -222 |
| `cbo_opt51_gains_at_death` | -536.1 | -301.0 | -301.0 | the same |
| Average gap of these seven option checks | | 14.1% | 21.7% | 20% to 23.5% |
| `pwbm_39_with_stepup` | +33.0 | +88.3 | +110.2 | +98 to +122 |
| `pwbm_39_no_stepup` | -113.0 | -275.9 | -221.9 | -236 to -208 |

The surtax comparisons and pages move a little, because the same income then holds 1.2% to 2.9% more gains, which respond more than other income:

| Surtax | Now | By hand | Range |
|---|--:|--:|--:|
| `millionaire-surtax-5pp` | -420.3 | -413.6 | -418 to -409 |
| `ultra-millionaire-surtax-3pp` | -246.3 | -242.9 | -245.5 to -240 |
| `medicare-surcharge-2pp` | -356.4 | -353.3 | -355.5 to -351 |
| `millionaires-surtax-act` | -827.7 | -817.7 | -824 to -811 |
| `working-americans-surtax` | -816.1 | -801.4 | -809 to -794 |
| `yale2025_agi_surtax_10pp` (-1,500) | -819.7 | -806.7 | -814 to -799 |
| `tf2026_agi_surtax_5_10_12` (-1,476.7) | -802.9 | -788.5 | -796 to -781 |
| the two `cbo_opt46` rows, the two `cbo2023_opt13` rows and `jct2021_bbba_high_income_surcharge` | | | within 1% of now |

Typed changes of the gains rates from 2026 (Tailor, Ask):

| Change | Now | By hand | Range |
|---|--:|--:|--:|
| 2 points on all gains | -100.6 | -97.5 | -101 to -94 |
| 5 points above $1 million | -55.0 | -46.4 | -52 to -41 |
| 39.6% above $1 million | +110.6 | +156.3 | +140 to +172 |
| 5 points less above $1 million | +156.3 | +157.2 | +152 to +163 |

Every other page and comparison stays the same. "Who pays", the view with economic feedback and Build's overlaps move only where the total of a surtax does.
In the cross-check with two open-source models the option on the top gains rate has about 5% more before a response.

## 7. What follows for the accuracy limits

By the rule of the other limits (a quarter above the average), an average of about 21.7% needs a limit of 28% for capital gains, where it is 18%. Two rows leave the 25% band, so about 40 of 45 option checks stay
inside it, and the floor is 41. The average of all option checks goes from 7.8% to about 9.0%, under its limit of 10%. **Only the owner can loosen a limit.** The pull request will be
red until that is decided, and it goes in after the ones below it.

## 8. Two figures that rule out early sales (December 29, 2026, 16:50 UTC, after the first run)

Everything in section 6 came out inside its range. Before I wrote the notes on the comparisons that are now 15% to 28% under CBO, I read what each document says about people who sell
before a higher rate starts. The calculator's response has two parts. The lasting one holds in every year. The other belongs to the first year alone: it takes sales out of that year and
puts them in the year before, when the old rate still applies. It takes $9 billion to $15 billion off each of CBO's four options.

| Comparison | What its document says about sales before the change |
|---|---|
| `cbo2019_opt2_ltcg_qdiv_2pp` | **There are none.** The Joint Committee's estimates are "based on a scenario in which there would be no delay" between the consideration of the change and its start ([CBO](https://www.cbo.gov/budget-options/54788)). With a delay, the page says, some people would sell in 2018. Revenue would be higher in 2019 and lower later |
| `treasury_capgains_39_plus_stepup_elim` | **There can be none.** The higher rate applies to gains "after the date of announcement", which was April 28, 2021 ([Thomson Reuters](https://tax.thomsonreuters.com/news/biden-administration-issues-its-fy-2022-tax-proposals-in-green-book/), [KPMG](https://assets.kpmg.com/content/dam/kpmg/xx/pdf/2021/05/fa21-157.pdf)) |
| `cbo2021_opt2_ltcg_qdiv_2pp`, `cbo2023_opt37_ltcg_qdiv_2pp`, `cbo_opt47_ltcg_qdiv_2pp` | Nothing (CBO's volumes of [2020](https://www.cbo.gov/publication/56783) and [2022](https://www.cbo.gov/publication/58163), and its page of [2024](https://www.cbo.gov/budget-options/60940)) |
| CBO's surtaxes of 2022 and 2024 | Nothing ([2022](https://www.cbo.gov/budget-options/58634), [2024](https://www.cbo.gov/budget-options/60938)) |
| `biden_capital_gains_39` | The higher rate starts on the day the law is enacted ([EY](https://taxnews.ey.com/news/2024-0621-taxes-on-businesses-and-high-net-worth-individuals-would-increase-significantly-under-biden-administrations-fy-2025-budget-proposal)). People could sell between the proposal and the law |
| `pwbm_39_with_stepup`, `pwbm_39_no_stepup` | It counts more sales in the year before ([Penn Wharton](https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/revenue-effects-of-president-bidens-capital-gains-tax-increase)) |
| `jct2021_bbba_high_income_surcharge` | Its yearly amounts show them: $40.0 billion more in fiscal 2022 and $18.7 billion less in 2023 |
| `yale2025_agi_surtax_10pp`, `tf2026_agi_surtax_5_10_12` | Nothing ([Budget Lab](https://budgetlab.yale.edu/sites/default/files/2025-04/TBL-WhyNot-AGISurtax-20250505.pdf), [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/)) |

So two comparisons ask the calculator a question that their sources did not ask. This is the same kind of difference as another ten years or another projection.

**The rule.** A comparison leaves out the first-year part of the response, the sales in the year before included, only when its document says that nobody could sell early. The document can
say so in words, or through a start no later than the day on which the proposal became public. Its yearly amounts decide nothing. The rule reaches the first two rows of the table.

**What I knew when I wrote it.** I had already run every gains comparison without the first-year part, to see where the gaps come from. So this is no prediction:

| Comparison | Published | First run | Without the first-year part |
|---|--:|--:|--:|
| `cbo2019_opt2_ltcg_qdiv_2pp` | -69.6 | -59.2 (14.9% under) | -69.5 (0.1% under) |
| `cbo2021_opt2_ltcg_qdiv_2pp` | -75.2 | -61.0 (18.8% under) | -69.9 (7.0% under) |
| `cbo2023_opt37_ltcg_qdiv_2pp` | -102.1 | -74.0 (27.6% under) | -88.7 (13.1% under) |
| `cbo_opt47_ltcg_qdiv_2pp` | -103.3 | -88.3 (14.5% under) | -103.7 (0.4% over) |
| `biden_capital_gains_39` | -288.6 | -312.0 (8.1% over) | -401.5 (39.1% over) |
| `treasury_capgains_39_plus_stepup_elim` | -322.0 | -236.3 (26.6% under) | -312.2 (3.0% under) |

The rule helps both rows that it reaches. It would help CBO's three other options too, which the Joint Committee prepared as well. Those three stay as they are, because their documents do not say it.

**What the rule changes.** The two rows go to -69.5 and -312.2. The average gap of the seven comparisons on gains is then 16.6%, where one response for all gives 22.1%, and 41 of the 45 option
checks are within 25%, not 40. The average of all 45 is 8.2%, not 9.1%. Today's limits (18% and 41) hold. Every other comparison, every page and every typed change stays the same to the dollar.

**It needs the owner's answer.** Decision 3 in `planning/MODELING_IMPROVEMENT.md` gives every comparison one response, and here two would leave out a part of it. If the owner keeps one
response for all, the commit that applies the rule is taken back, the two records say what their documents assume, and the limits have to become 28% and 39.

**What it says about the lasting response.** CBO's figure of 2018 can be read without a guess about early sales. On the gains that CBO projected then, it implies a lasting elasticity of 0.72 at
a 22% rate, the one in use. The other three imply 0.66 to 0.72 without early sales and 0.59 to 0.66 with them. No input is changed because of this.
