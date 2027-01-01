# The credits' scores on the families of each year

Written on January 1, 2027, 00:36 UTC, before any score was computed with the new families. I had counted the
families below and read today's figures, nothing else.

## 1. What is wrong

Four pages and five comparisons price a credit family by family: the child credit of 2021, the American Family
Act, the credit for workers without children, and the two credits in S. 4042. They take the families from
`credits_current_law.families_in`. It raises the incomes of 2023 at one rate and leaves the weights alone. Since
[the household file has CBO's people and incomes of each year](REVIEW_families_of_each_year.md), the "Who pays"
tables of other pages, the change in work and the second estimate no longer use those families. Three things in
them are wrong.

- **The number of families without children stays at the one of 2023.** CBO expects more adults every year, above
  all older ones. Only the children follow CBO.
- **Every income grows with CBO's wages per return.** CBO has a path for each kind of income, and it expects the
  highest incomes to gain share. So pay in the lower half grows more slowly than the average.
- **The growth starts from a figure that CBO only expected.** It is CBO's wages per return of the year over its
  estimate for 2023, put on the incomes that were counted for 2023.

| In the scores of a credit | 2026: today | New | 2035: today | New |
|---|--:|--:|--:|--:|
| Families without children, millions | 133.4 | 139.5 | 133.4 | 152.5 |
| Workers without children who earn under $20,000, millions: aged 25 to 64 | 7.8 | 8.9 | 5.7 | 6.5 |
| the same under 25 | 5.2 | 5.8 | 3.7 | 4.1 |
| the same from 65 | 3.4 | 4.1 | 2.7 | 3.7 |
| Children, millions | 71.5 | 71.5 | 65.7 | 65.7 |
| Children whose parents earn too little for $1,700 a child as a refund, millions | 15.7 | 16.3 | 9.9 | 10.3 |
| Children above the income where the credit of 2021 began to fall, millions | 18.2 | 17.8 | 24.2 | 24.2 |

## 2. The method

`families_in(year)` takes the families from `microsim/families_by_year.households_in(year)`, without the returns
that dependents file for themselves, and with the columns that a credit reads. They have CBO's children, adults and
returns, its amount of each kind of income and its shares of the top 1% to 50%. They need no second reweighting for
children, so the three modules (`credits_current_law.py`, `monthly_child_credit.py`, `keep_your_pay.py`) stop doing
one. Nothing else changes: the amounts of a proposal, today's credits, the rules on Social Security numbers, who
claims, and the fiscal year in which a credit is paid stay as they are.

The sources are the ones of the earlier plan. Nothing new is fetched.

## 3. What stays as it is

- **The older mode behind the archived page on the 2017 child credit** (`credits_microdata.py`). It compares two laws
  that have both ended, on incomes that grow 3% a year. Its page, its comparison (`ctc_extension`) and the amount
  left out for `biden_ctc_2021` don't move.
- **The tax that a credit comes off.** In these scores it has the year's brackets and standard deductions. It leaves
  out the deductions beside the standard one, such as the one for business income and the ones for tips and overtime
  until 2028, which make that tax smaller for some families. "Who pays" counts them. I will run the four pages once
  with the whole law (`year_law.calculator_in`) to see what that is worth, and write it down. It is not adopted here.

## 4. Two checks that decide nothing

- **Today's earned income credit**, all families, for each year from 2023 to 2035, with today's families and with
  the new ones, beside CBO's amount of it in the February 2026 projection (`rev_iit_eitc`: $66.0B in 2023, $72.2B in
  2026, $77.6B in 2035). CBO's grows by 18% to 2035. I expect today's families to fall behind it by 2% to 12%, and
  the new ones to end within 8% of it.
- **Today's child credit** beside CBO's. The ten years to 2035 come to $1,337.0B with the credit for other
  dependents, where CBO has $1,345.2B. I expect $1,318B to $1,336B.

## 5. What I expect

Ten-year amounts in billions of dollars. Plus raises the deficit.

| Page | Now | Range |
|---|--:|--:|
| Workers without children (`eitc-childless-expansion`) | 140.4 | 151 to 168 |
| with economic feedback | 198.1 | 212 to 238 |
| Child credit of 2021 (`ctc-expansion-2021`) | 606.2 | 608 to 628 |
| with economic feedback | 865.6 | 864 to 900 |
| American Family Act (`american-family-act-child-credit`) | 1,471.6 | 1,472 to 1,502 |
| with economic feedback | 2,033.1 | 2,030 to 2,080 |
| S. 4042 (`keep-your-pay-act`) | 5,770.9 | 5,776 to 5,816 |
| with economic feedback | 7,559.7 | 7,560 to 7,630 |
| its child credit | 1,384.2 | 1,385 to 1,414 |
| its credit for workers without children | 81.0 | 87 to 98 |
| its deduction and its rates | 5,502.9 and -1,197.2 | the same |

| Comparison | Published | Now | Gap | Range | Gap |
|---|--:|--:|--:|--:|--:|
| `biden_eitc_childless` | 162.6 | 153.0 | -5.9% | 165 to 184 | +1% to +13% |
| `eitc_childless_2021_indexed` | 143.2 | 156.0 | +8.9% | 168 to 188 | +17% to +31% |
| `ctc_2021_current_law` | 553.2 | 550.6 | -0.5% | 551 to 573 | 0% to +4% |
| `tpc2026_american_family_act` | 1,353.5 | 1,473.5 | +8.9% | 1,474 to 1,504 | +9% to +11% |
| `tf2026_keep_your_pay_act` | 6,712.5 | 5,934.2 | -11.6% | 5,940 to 5,982 | -11.5% to -10.9% |

So one comparison gets clearly worse, and that is no reason to hold on to the older families. The average of the
73 real-policy checks goes from 27.2% to between 27.2% and 27.7%. The 47 option checks and the 12 tuned ones don't
move.

- **"Who pays" on the four pages, 2026.** No fifth and no dollar class moves by more than 3 points. The fifths end
  where they do on the other pages ($14,900, $38,500, $69,600 and $128,800 in place of $13,500, $38,100, $67,300
  and $126,300).
- **The note under those tables** says that about 14 million families have no income that counts for tax and that
  they are about 40% of the lowest fifth. I expect 11 to 14 million and 32% to 40%.
- **Labels** for who gains, and Build's measured overlaps: no change. One starting package has the child credit of
  2021, and its total moves with that page.
- **Figures inside the texts beside the comparisons** (how many would gain, the smaller options of Tax Foundation,
  the amounts with students or with today's rules) move in the same direction by up to a fifth.

No other page and no other comparison moves. If one does, the change is wrong.

## 6. Steps

1. This plan, committed.
2. The change, the two checks, and a run of every page and comparison, set beside the ranges.
3. Texts, tests, the correction entry, the export.
4. The outcome, here.

## 7. The outcome

Written on January 1, 2027, after the run. All 21 ranges for scores, parts and comparisons held, and no other page
and no other comparison moved. What I expected of "Who pays" was wrong in one place.

| Page | Before | Now | Range |
|---|--:|--:|--:|
| Workers without children | 140.4 | 156.9 | 151 to 168 |
| with economic feedback | 198.1 | 219.7 | 212 to 238 |
| Child credit of 2021 | 606.2 | 614.6 | 608 to 628 |
| with economic feedback | 865.6 | 877.2 | 864 to 900 |
| American Family Act | 1,471.6 | 1,476.0 | 1,472 to 1,502 |
| with economic feedback | 2,033.1 | 2,039.7 | 2,030 to 2,080 |
| S. 4042 | 5,770.9 | 5,786.0 | 5,776 to 5,816 |
| with economic feedback | 7,559.7 | 7,580.3 | 7,560 to 7,630 |
| its child credit | 1,384.2 | 1,389.5 | 1,385 to 1,414 |
| its credit for workers without children | 81.0 | 90.8 | 87 to 98 |

| Comparison | Published | Before | Gap | Now | Gap | Range |
|---|--:|--:|--:|--:|--:|--:|
| `biden_eitc_childless` | 162.6 | 153.0 | -5.9% | 170.1 | +4.6% | 165 to 184 |
| `eitc_childless_2021_indexed` | 143.2 | 156.0 | +8.9% | 174.9 | +22.2% | 168 to 188 |
| `ctc_2021_current_law` | 553.2 | 550.6 | -0.5% | 558.6 | +1.0% | 551 to 573 |
| `tpc2026_american_family_act` | 1,353.5 | 1,473.5 | +8.9% | 1,478.5 | +9.2% | 1,474 to 1,504 |
| `tf2026_keep_your_pay_act` | 6,712.5 | 5,934.2 | -11.6% | 5,950.7 | -11.3% | 5,940 to 5,982 |

The average gap of the 73 real-policy checks rises from 27.2% to 27.4%, the middle one from 16.8% to 20.1%, and 32
of them are within 15% where 33 were. The credit for workers without children is the reason for all three. It is
now 22% above Tax Foundation's estimate and 5% above the Treasury's for nearly the same credit, so the two
published figures are further apart than mine is from the Treasury's. A run for the credit that was paid in 2021
comes out 18% above what the IRS paid. None of this is a reason to change an input.

**What I got wrong.** I expected no fifth of a "Who pays" table to move by more than 3 points. The lowest fifth got
35.6% of the larger credit for workers without children and now gets 49.0%. Its share of the child credit of 2021
goes from 15.1% to 18.9% and its share of the American Family Act from 11.5% to 14.7%. I had written down in the same
line that the lowest fifth would end at $14,900 in place of $13,500, and had not worked out what that does. Many
workers who gain most earn just that much. The dollar classes, whose limits are fixed, moved by at most 2.1 points.

**The note under those tables.** About 12 million families have no income that counts for tax, and they are a third
of the lowest fifth. Both are in their ranges.

**The checks that decide nothing.**

- CBO's earned income credit grows by 17.6% from 2023 to 2035. On the old families today's credit grew by 8.2%, and
  it ended 8.0% behind. On the new ones it grows by 12.3% and ends 4.5% behind. In 2026 it is ahead: 12.4% above
  2023, where CBO has 9.4%.
- Today's credits for children and other dependents come to $1,330.6B over the ten years, where CBO has $1,345.2B. That
  is inside the range, and a little further from CBO than the $1,337.0B of before.
- The White House counted 19 million workers and couples who would gain from the credit in the budget of 2025. The
  file had 17 million, and now it has 19 million.

**All of today's law behind the tax.** With `year_law.calculator_in` the child credit of 2021 would cost 0.8% more in
2026, 0.3% in 2030 and 0.4% in 2035, the American Family Act 0.5%, 0.1% and 0.1%, and the credit for workers without
children the same as now. Less tax is then left for today's credit to come off. It is not adopted here, and the
methods document says so.

**How long a page takes.** `households_in(year)` also fills in every deduction, which these scores don't read, and made
a page take three to four times as long. So `families_by_year.without_deductions_in` stops after the weights and the
incomes. It gives the same scores to the last digit.

## 8. A second reader, and one change of the method

Written on January 1, 2027, 01:24 UTC. Gemini 4 Neon High read the code and the texts, and nobody told it where a
fault might be. It found eleven. I checked each of them.

**In the code, to be corrected before this is live.**

- The file says which part of a family's gains is taxed at the lower rates, between 78% and 89% of them by income.
  `credit_columns` leaves that column out, so in the credits' scores all gains were taxed at those rates. That was so
  before this plan too. With the column the child credits cost $0.008B less over ten years and the credit for workers
  without children the same. No printed figure should move.
- For 2023 `families_in` gave out the stored table itself, so a change to it would have reached every later year.
  Nothing makes one. It will give out a copy.

**In the code, left as it is.**

- CBO's projection of February 2024 has no table of outlays on file, which benefits grow with. So the credits can no
  longer be scored on it, and the code says why it stops. No page and no comparison asks for it.
- The income limits of the rates on gains and those of the minimum tax are the ones of 2025 in these scores. With the
  year's own the child credits would cost $0.002B more over ten years.
- The law pays no earned income credit to a family whose investment income is above a limit
  ([26 U.S.C. 32(i)](https://www.law.cornell.edu/uscode/text/26/32)). The household calculator leaves that out
  everywhere. In 2026 it adds 0.1% to the cost of the credit for workers without children. That goes on the roadmap.

**In the texts, to be corrected.**

- Beside the American Family Act's comparison stood what the score would be with CBO's amount of today's credit,
  taken from the page's score. The page starts the law a year later than the Tax Policy Center does. On the center's
  terms it is 8.2% over and not 8.0%.
- On the same page the families are ranked once as the center ranks them, and there the taxed part of Social Security
  was counted twice. The top fifth gets 2% of the money and not 1%. That was so before this plan too.
- Several texts said that "the same steps" give the credit paid in 2021. That run takes the families of 2023 back two
  years at one rate, with CBO's number of children, because the new families only go forward.
- The architecture document still had the old families, the roadmap an old gap, and the methods document the wrong
  year for the wages behind the archived page on the 2017 credit. They are CBO's of 2026.

**Two doubts, settled.** The larger share of the lowest fifth does come mostly from where the fifth ends. At a fixed
limit its share of the credit for workers without children moves by 3 points at most: below $13,500 of income from
43.2% to 40.2%, and below $14,900 from 51.6% to 53.0%. And the shares of the top incomes in 2036 are CBO's own. They
are equal to those of 2035 because CBO prints one decimal.
