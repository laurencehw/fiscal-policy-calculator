# When the money of a carbon tax arrives

Plan of January 1, 2027. I wrote it before I opened the tables that section 2 names, and before any new
score. I knew CBO's amounts for its carbon taxes, and that they point to a smaller share than today's.

## 1. What is wrong

`carbon_tax.py` counts 75% of a calendar year's tax in the same fiscal year and the rest in the next. The
page calls that an assumption: nine of the twelve months are in the fiscal year. In all seven designs that
CBO priced between 2018 and 2024 its first fiscal year holds 64% to 67% of its second, and the
calculator's 72% to 75%. Those figures can't set the share, because the method is tested on them.

## 2. The rule for a source

The Joint Committee on Taxation prints what each tax law changes in every fiscal year. A few times Congress
extended a federal tax on a fuel for exactly one calendar year. Then the first fiscal year's part of the
whole is the share that is needed. Nothing else moves between the two years: no growth, no new rate, no
response that builds up. The committee also takes off what other taxes lose, as for a carbon tax.

The share is the sum of the first fiscal year's amounts over the sum of all amounts, over every line that

1. is in the committee's table for a law signed between 2010 and 2026,
2. changes a federal excise tax on crude oil, petroleum products, natural gas or coal,
3. runs from January 1 to December 31 of one year, and
4. is printed in millions of dollars for each fiscal year.

If fewer than two lines qualify, the one-year changes of the taxes on other goods (beer, wine and spirits)
join them. I take the share that comes out, above or below 75%. Lines that start on another day are
listed and not used. I have opened none of these tables for this. From memory the law of December 2019
has such a line for crude oil and one for coal, both for 2020, and the law of December 2020 one for coal.

**A check that sets nothing.** Two taxes on goods began on January 1 and stayed: the one on crude oil from
2023 (law of August 2022) and the one on medical devices from 2013 (law of March 2010). I set their first
fiscal year over their second beside CBO's 64% to 67%.

Only the carbon tax takes the new share. Corporate taxes, tariffs, payroll taxes and the buyback tax have
their own.

## 3. What I expect

A share between 65% and 75%. Ten-year amounts in billions of dollars, and minus lowers the deficit.

| Page | Today | At 75% to 65% | With economic feedback, today | At 75% to 65% |
|---|--:|--:|--:|--:|
| $50 a ton | -1,684.1 | -1,684 to -1,664 | -2,219.0 | -2,219 to -2,192 |
| $25 a ton | -901.6 | -902 to -890 | -1,186.4 | -1,187 to -1,170 |

Every comparison that counts fiscal years falls by at most 1.3%. At 65% the seven option checks on carbon
taxes would be about 7.3% off on average (8.2% today): the one of 2018 gets worse and the other six get better.
The row for CBO's tax of December 2026 would be about 3.9% over (5.1%). Tax Foundation's row counts calendar
years and does not move. Option checks together: 8.7% or 8.8%. Real-policy checks: 26.3%. No other page
and no package moves. Build has no carbon tax.

## 4. The order

1. This plan.
2. The lines, with document, page and dates, in `fiscal_model/data_files/energy/fuel_taxes_of_one_year.csv`,
   and the share read from it.
3. First scores, texts, the outcome here.
4. Export.

## 5. Outcome

Opened and first scored on January 1, 2027, after the commit with this plan.

**The lines.** Two qualify, and both are for the larger tax on coal that pays for the Black Lung Disability
Trust Fund. Amounts are in millions of dollars.

| Year | Law | Table | First fiscal year | Next | Share |
|---|---|---|--:|--:|--:|
| 2020 | Public Law 116-94 | JCX-54R-19, p. 4 | 121 | 41 | 75% |
| 2021 | Public Law 116-260 | JCX-24-20, p. 4 | 119 | 28 | 81% |
| Together | | | 240 | 69 | **78%** |

The table of 2019 has a line for the tax on crude oil too, but without amounts.

**Not used.** The credits for alternative fuels of 2021 are paid on claims and are no tax on one of the four
fuels. Their line (JCX-24-20, p. 4) has 204 and 75, which is 73%, and with it the share would be 76%.
For 2020 alone, lower taxes on beer, wine and spirits have 72%, 70% and 67% (JCX-54R-19, p. 5).

**The check.** The tax on crude oil from January 2023 has 902, 1,230 and 1,271 in its first three fiscal years
(JCX-18-22, p. 3), so the first is 73% of the second. Without the growth of 3.3% that is a share of 75%. The
tax on medical devices of 2013 has $1.8 billion and $2.7 billion (JCX-17-10, p. 2), or 67%. Its repeal from
January 2020 has 1,589 and 2,202 (JCX-54R-19, p. 1), or 72%, which is a share of 75%.

**My range was wrong.** I expected 65% to 75%, because of CBO's carbon taxes. The share is 78%, so both pages
moved the other way. In all three of the committee's lines for a fuel the share is three quarters or more.
CBO's low first years stay unexplained.

| Page | Before | I expected | It gives | With feedback, before | I expected | It gives |
|---|--:|--:|--:|--:|--:|--:|
| $50 a ton | -1,684.1 | -1,684 to -1,664 | -1,689.5 | -2,219.0 | -2,219 to -2,192 | -2,227.4 |
| $25 a ton | -901.6 | -902 to -890 | -904.5 | -1,186.4 | -1,187 to -1,170 | -1,190.9 |

| Comparison | Before | Now |
|---|--:|--:|
| CBO 2018, $25, 2% a year | 6.7% under | 6.4% under |
| CBO 2020, $25, 5% a year | 3.8% over | 4.2% over |
| CBO 2022, $25, 5% and 2% a year | 13.0% and 12.7% over | 13.4% and 13.1% over |
| CBO 2024, the three designs | 6.9%, 6.8% and 7.8% over | 7.3%, 7.1% and 8.2% over |
| CBO December 2026, $25 | 5.1% over | 5.5% over |
| Tax Foundation 2019, $50 | 6.1% under | the same, it counts calendar years |

The seven option checks on carbon taxes are 8.5% off on average (8.2% before), under their limit of 9%. All
54 are 8.9% off (8.8%). The real-policy checks stay at 26.3%. No other page and no package moved.
