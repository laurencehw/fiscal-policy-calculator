# The four temporary deductions on the families, the law and the limits of each year

Written on January 1, 2027, 14:00 UTC, before any score was computed with the new method. I had counted who
could claim on the household file of 2025, seen that $178 billion of the $250 billion that older people deduct
there falls on income that is taxed, measured how fast incomes grow, and read today's figures. Nothing else.

## 1. What is wrong

Four pages price keeping a deduction of the 2025 law after 2028: for tips, for overtime, for the interest on car
loans and for people of 65 and over. A tax year costs what people deducted for 2025, times a growth, times the tax
that a deducted dollar saves (`temporary_deductions.py`). Five things in that are wrong.

- **The tax saved is the one of an earlier year.** It puts the law of 2025 on the incomes of 2023 and keeps the
  result through 2035. Incomes rise faster than the tax brackets, so a deducted dollar saves more later.
- **The income limits do not bite harder as incomes rise.** The law fixes them in dollars. The deduction for older
  people starts to shrink at $75,000 of income ($150,000 for couples), the one for car loans at $100,000
  ($200,000) and the other two at $150,000 ($300,000). On the household file the incomes of families with pay are
  26% higher in 2032 than in 2025, and those of older people 19%. The pages keep what each claim is worth.
- **Shares of claims are used as shares of dollars.** The Treasury writes that 68%, 26% and 6% of the filers who
  claim the deduction for older people have less than $100,000, up to $200,000 and more. Above $200,000 only
  couples get any of it, and at most half of $12,000. The pages give that band 6% of the dollars, and the highest
  tax rate.
- **The credits are left out.** A family whose tax is already covered by the child credit can save less with a
  deduction. [CLAUDE.md](../../CLAUDE.md) asks for all of today's law, with the credits paid out, for every cut that
  reaches low and middle incomes.
- **"Who pays" gives the deduction to people who cannot have it.** The table spreads each band evenly over the
  IRS's classes of 2022. So families above $500,000 get 2.8% of the tax cut for older people and 0.8% of the one
  for car loans. By law the first ends at $250,000 and the second at $250,000 or less.

The pages name the second point. The other four are not on the site.

## 2. The method

Each tax year from 2029 is worked out family by family on `microsim/year_law.py`: the household file with CBO's
people, returns and incomes of the year, and all of today's income tax of the year. A family's tax is computed twice,
without the deduction and with it, and the cost is the difference, credits included. Nothing of the law's own
amounts is indexed: 26 U.S.C. 151(d)(5)(C), 163(h)(4), 224 and 225, all read on January 1, 2027.

**People of 65 and over** deduct what the law gives them: $6,000 each, less 6% of the income above the limit. On the
file that makes $250.1 billion for 2025, on 33.6 million returns with $7,438 each. The Treasury counted $262.5
billion, 35.0 million and $7,500. Every year's cost is raised by the ratio of the two amounts, 5%. The file's shares
by income (71%, 25% and 4%) are a check and set nothing.

**Tips, overtime and car loans** are not in the household file. The Treasury says how many returns claimed in each of
three bands of income, and the average.

- Within a band, every return that could claim has the same chance. It could if it has pay. For tips it needs at
  least as much pay as it deducts, and for overtime three times as much, because the deduction is for the extra half
  of time-and-a-half pay, which is a third of it. Today the pages also count returns with almost no pay, which save
  nothing.
- Every claimant has the same amount before the income limits. That amount and the chances are such that the file has
  the Treasury's number of claims in each band for 2025, and its average.
- Later the same returns claim. What they have in tips and overtime before the income limits grows with CBO's wages,
  as today. A car loan is paid off over its term, as today. A new loan is larger by the rise in consumer prices since
  2025, where the pages kept the loans of 2025.
- Then the law's limits apply to the income of the year: $100 less for each $1,000 above the limit, and $200 for car
  loans.
- A return whose filer has no Social Security number cannot deduct tips, overtime or the amount for older people.

**"Who pays"** counts the same families, so the table and the score come from one calculation. The score is handed
over by tax year, as on the pages that are worked out on returns, so the table shows 2029, the first tax year that the
proposal changes, instead of fiscal 2030. I expect the same shares for both.

The equal chance within a band, the equal amount and the size of new car loans are assumptions. The first two are in
the pages already. All three go on the pages and into `docs/METHODOLOGY.md`.

## 3. What stays as it is

- The Treasury's counts and averages. Its year-end review of December 30, 2026 (press release sb0723) repeats all
  eight figures. On the same day the IRS wrote "over 1.5 million" for car loans, without an average, so I keep the
  Treasury's 1.4 million at $1,800.
- The part of a tax year that is paid in the next fiscal year, from the Joint Committee's estimate of the law.
- No response of behavior. People could call more of their pay tips or overtime under a permanent rule. The pages say
  that this is left out.
- The published figures. CBO's letter of August 2025 (publication 61466) is still its only estimate by provision that
  I found. Authors at Brookings used it in March 2026.
- What the four deductions take off today's tax until 2028, but for the size of new car loans. That changes the
  deductions of 2026 by less than $0.1 billion.

## 4. Checks that decide nothing

- **What older people deduct on the file for 2025**, above.
- **CBO's own total of the four deductions**: $416.3, $432.4, $449.2 and $463.9 billion for 2025 to 2028. The pages
  make it $407.4, $425.6, $446.0 and $461.8 billion. With the new amounts for older people I expect 421 to 428,
  434 to 446 and 446 to 460 for the last three.
- **Tax Foundation's figures of December 14, 2026** for the calendar years 2029 to 2036: 62.2 for tips, 179.9 for
  overtime, 172.0 for older people and 33.8 for car loans.
- **Another chance within the bands.** I run overtime and tips once with a chance that rises with pay, to see how much
  rests on the assumption. It sets nothing.

## 5. What I expect

Billions of dollars, plus adds to the deficit.

| Page, fiscal 2026 to 2035 | Today | Range | With feedback and interest, today | Range |
|---|--:|---|--:|---|
| Tips | 44.5 | 43 to 53 | 54.7 | 53 to 65 |
| Overtime | 96.8 | 92 to 110 | 119.9 | 114 to 136 |
| Older people | 236.6 | 176 to 214 | 293.7 | 217 to 265 |
| Car loans | 15.1 | 10.0 to 13.5 | 18.7 | 12.3 to 16.8 |

| Comparison, fiscal 2025 to 2034 | CBO | Today | Gap | Range | Gap |
|---|--:|--:|--:|---|---|
| `keep_tips_deduction` | 52 | 36.8 | 29.2% under | 35.5 to 43.5 | 16% to 32% under |
| `keep_overtime_deduction` | 137 | 80.7 | 41.1% under | 77 to 92 | 33% to 44% under |
| `keep_senior_deduction` | 129 | 199.2 | 54.4% over | 149 to 181 | 15% to 40% over |
| `keep_car_loan_deduction` | 66 | 12.7 | 80.7% under | 8.6 to 11.4 | 83% to 87% under |

The gap on car loans grows, and I expect it to. The real-policy checks are 26.8% off over 75 today. I expect 26.0%
to 26.8%, with 46 to 48 of them within 25% (46 today) and the same median. No other comparison and no other page's
score moves.

| "Who pays" (today 2030, then 2029), share of the tax cut by fifth of families | Lowest | Second | Middle | Fourth | Highest |
|---|--:|--:|--:|--:|--:|
| Tips, today | 0.6% | 20.7% | 26.8% | 36.3% | 15.6% |
| expected | 0 to 1% | 10 to 22% | 26 to 38% | 28 to 42% | 8 to 20% |
| Overtime, today | 0.9% | 15.9% | 18.7% | 30.4% | 34.1% |
| expected | 0 to 1% | 7 to 18% | 20 to 32% | 28 to 42% | 18 to 36% |
| Older people, today | 0.3% | 11.4% | 14.8% | 27.8% | 45.7% |
| expected | 0 to 1% | 1 to 9% | 16 to 30% | 32 to 48% | 20 to 42% |
| Car loans, today | 0.9% | 12.5% | 14.0% | 29.1% | 43.6% |
| expected | 0 to 1% | 7 to 17% | 20 to 33% | 30 to 46% | 14 to 34% |

Above $500,000 the deductions for older people and car loans are zero, and the other two under 0.2%.

## 6. Steps

1. This plan.
2. The method, with tests, and the four pages' table from the same families.
3. Texts: the pages, their assumptions, the four notes on gaps, `docs/METHODOLOGY.md`, `CLAUDE.md`, the roadmap, a
   correction, and the changelog.
4. A second reader for the code. Then the export, and the outcome in this file, misses included.

## 7. What came out

Written on January 1, 2027, after the runs. Nothing in the method was changed after the first one.

| Page, fiscal 2026 to 2035 | Before | Range | Now | With feedback and interest, before | Range | Now |
|---|--:|---|--:|--:|---|--:|
| Tips | 44.5 | 43 to 53 | 47.5 | 54.7 | 53 to 65 | 58.3 |
| Overtime | 96.8 | 92 to 110 | 97.9 | 119.9 | 114 to 136 | 121.2 |
| Older people | 236.6 | 176 to 214 | 181.9 | 293.7 | 217 to 265 | 226.4 |
| Car loans | 15.1 | 10.0 to 13.5 | 12.5 | 18.7 | 12.3 to 16.8 | 15.5 |

| Comparison, fiscal 2025 to 2034 | CBO | Before | Range | Now | Gap before | Gap now |
|---|--:|--:|---|--:|---|---|
| `keep_tips_deduction` | 52 | 36.8 | 35.5 to 43.5 | 39.1 | 29.2% under | 24.9% under |
| `keep_overtime_deduction` | 137 | 80.7 | 77 to 92 | 81.6 | 41.1% under | 40.4% under |
| `keep_senior_deduction` | 129 | 199.2 | 149 to 181 | 154.2 | 54.4% over | 19.6% over |
| `keep_car_loan_deduction` | 66 | 12.7 | 8.6 to 11.4 | 10.6 | 80.7% under | 84.0% under |

The real-policy checks are 26.3% off over 75 (26.8% before), 48 of them within 25% (46), with the same median. All of
that is inside the ranges.

**"Who pays" in 2029**, share of the tax cut by fifth of families:

| | Lowest | Second | Middle | Fourth | Highest |
|---|--:|--:|--:|--:|--:|
| Tips | 0% | 16.5% | 33.9% | 37.8% | 11.8% |
| Overtime | 0% | 14.0% | 25.6% | 35.3% | 25.1% |
| Older people | 0% | 7.5% | 22.5% | 43.0% | 27.0% |
| Car loans | 0% | 12.6% | 22.3% | 30.4% | 34.7% |

**Three misses.** The highest fifth gets 34.7% of the tax cut for car loans, where I expected at most 34%. The four
deductions together come to $420.9 billion in 2026, where I expected at least $421 billion. And I wrote that no other
page's score moves. Two do, by less than $0.05 billion over ten years, because today's law has the same larger car
loans until 2028: the tax cut of S. 4083 costs $1,522.8 billion ($1,522.9 billion before), and S. 4042 costs $5,786.0
billion as before.

**CBO's total of the four is the check that got worse.** CBO projects $416.3, $432.4, $449.2 and $463.9 billion for 2025
to 2028. The calculator has $407.4, $420.9, $435.6 and $450.4 billion, 2.1% to 3.0% less. Before it was 0.5% to 2.1%
less, because older people kept their average of 2025 and only their number grew. The test that holds this now allows
3.5%, and it allowed 2.5%.

**Beside two later estimates**, which set nothing:

| $ billions | Calculator | Tax Foundation, calendar 2029 to 2036 |
|---|--:|--:|
| Tips | 62.2 | 62.2 |
| Overtime | 120.8 | 179.9 |
| Older people | 221.7 | 172.0 |
| Car loans | 15.3 | 33.8 |

The Tax Policy Center has $167 billion for older people in fiscal 2027 to 2036, and the calculator $209.3 billion. So
keeping that deduction costs 20%, 25% and 29% more here than in the three estimates. From 2029 to 2036 Tax
Foundation's amount goes from $21.9 to $20.9 billion and the calculator's from $27.6 to $27.3 billion, so the
growth agrees and the level does not. I looked for a reason in two places and found none:

- *Who gains.* In 2026, 56% of the families with somebody of 65 or over pay less because of the deduction. The Tax
  Policy Center has nearly 41%. The IRS's count of these returns that owe tax would settle it, and I could not
  open it.
- *Their incomes.* In the IRS's table for 2022, as
  [Tax Foundation prints it](https://taxfoundation.org/blog/obbba-senior-deduction-tax-relief/), returns with a filer
  of 65 or over are 19.1% of all returns and have 22.1% of the income. The file has 20.1% and 18.8% for 2023. What is
  missing is above $1 million, where the file's records are made up and all of them are 55 years old. Nobody gets the
  deduction there.

**How much rests on the assumption inside a band.** If the chance to claim rose in line with pay, tips would cost 23%
more and overtime 15% more. If every return with any pay could claim, they would cost 6.7% and 7.2% less. The Tax
Policy Center [gives the highest fifth](https://taxpolicycenter.org/briefing-book/tips-overtime-deductions) 21% of the
deduction for tips and 47% of the one for overtime in 2026. Here they get 12% and 25%. Both pages say so.

**A label on Build.** The deduction for older people is now "strongly progressive" and was "progressive", because the
highest fifth gets 27% of it and no longer 46%.

## 8. A second reader, January 1, 2027, 15:01 UTC, before the new run

Another model went through the code and the texts of section 7. It also worked out tax year 2029 for older people and
for overtime in a script of its own, without `temporary_deductions.py`: $27.624 and $13.100 billion, the same as the
calculator's. I checked each of its findings in the code.

**Four change a number on the site.** None of them was found by looking at a comparison.

1. **Anyone can have a car loan.** The code gave claims only to returns with wages. 26 U.S.C. 163(h)(4) asks for a loan
   and a car and for no pay, and 27 million returns have no wages. The reader has $0.04 billion less over ten years
   without that condition.
2. **Tips count in a business of one's own as well** (26 U.S.C. 224(c)). The code looked at wages alone. For tips, pay is
   now wages plus the profit of a person's own business. The one for overtime is for employees only.
3. **How much of a tax year arrives in the next fiscal year.** The share was the Joint Committee's amount for fiscal
   2029 over the one for fiscal 2028. That is right if the last two tax years are equally large. They are not, above
   all for car loans, which build up. The pages on rates and credits allow for that (`receipts_timing.py`), and these
   four now use the same formula. The growth between the two tax years is the calculator's own, because the
   committee's fiscal years 2026 and 2027 still hold the late start of 2025. The share goes from 65% to 64% for tips
   and from 54% to 48% for car loans, and it stays at 35% for overtime. Older people have the average of the three by
   the money of the last tax year, 44% (46% before).
4. **Families with a car loan were counted too often.** The loans of up to seven years were averaged before the count.
   A family that saves something on its newest loan counted for all of them. Each loan is now a claim of its own. Each
   year's loans are also as many as those of 2025 and no longer grow in number with the returns, and the loans made in
   December, which cost no interest before January, are counted from then on.

The third one raises the cost for older people, away from the three published estimates.

**What I expect.** Billions of dollars, plus adds to the deficit.

| Page, fiscal 2026 to 2035 | First run | Range now | With feedback and interest, first run | Range now |
|---|--:|---|--:|---|
| Tips | 47.5 | 47.1 to 48.2 | 58.3 | 57.8 to 59.2 |
| Overtime | 97.9 | 97.8 to 98.1 | 121.2 | 121.0 to 121.5 |
| Older people | 181.9 | 182.0 to 182.6 | 226.4 | 226.5 to 227.3 |
| Car loans | 12.5 | 12.4 to 12.7 | 15.5 | 15.4 to 15.8 |

| Comparison, fiscal 2025 to 2034 | First run | Range now |
|---|--:|---|
| `keep_tips_deduction` | 39.1 | 38.8 to 39.8 |
| `keep_overtime_deduction` | 81.6 | 81.5 to 81.8 |
| `keep_senior_deduction` | 154.2 | 154.4 to 155.0 |
| `keep_car_loan_deduction` | 10.6 | 10.5 to 10.9 |

The real-policy checks stay at 26.3%. In "Who pays" no fifth's share moves by more than one point for tips and two for
car loans, and the families that pay less because of a car loan go from 3.0% to between 2.7% and 3.1%.

**Two change no number on the site.**

- A scoring window that opens in fiscal 2029 took the year before as if the change were already in force. The change
  is now in force from 2029 on, whatever year the window opens.
- Dependents who file a return of their own, such as students with a job, get about 1% of the tax cut for tips,
  overtime and car loans. The table of families has no row for them, so their part is spread over all groups in
  proportion. The pages now say so.

**Texts.** The draft note for older people said that the cost is raised until the number of claims matches. It is raised
until the dollars match: the file has $249.7 billion where the Treasury counted $262.5 billion, and 33.6 million
returns where it counted 35.0 million. `README.md` still had the old way of splitting these four, and the methods
document spoke of fiscal years where these tables show a tax year. The methods page gets a part on these deductions.

**Left as they are.**

- The 5% is put on the cost and not on each family's deduction. Most of it is a number of returns, 4.3 of the 5.1
  points, and more returns like those on the file cost in proportion. Put on each deduction, the page would cost $0.6
  billion less.
- The view with economic feedback counts 40 cents of each dollar as spent, CBO's figure for the middle third of
  households. By family it would be 39 to 43 cents. That view has its own plan.
- The file does not show couples who file separately. The law gives them none of the first three.
- Scores that reach past 2036 stop with a message, as on the other pages that need CBO's tax brackets.

## 9. What came out of the new run

Written on January 1, 2027, after the run. Nothing was changed after it.

| Page, fiscal 2026 to 2035 | First run | Range | Now | With feedback and interest, first run | Range | Now |
|---|--:|---|--:|--:|---|--:|
| Tips | 47.5 | 47.1 to 48.2 | **46.7** | 58.3 | 57.8 to 59.2 | **57.3** |
| Overtime | 97.9 | 97.8 to 98.1 | 97.9 | 121.2 | 121.0 to 121.5 | 121.3 |
| Older people | 181.9 | 182.0 to 182.6 | 182.3 | 226.4 | 226.5 to 227.3 | 227.1 |
| Car loans | 12.5 | 12.4 to 12.7 | 12.5 | 15.5 | 15.4 to 15.8 | 15.6 |

| Comparison, fiscal 2025 to 2034 | CBO | First run | Range | Now | Gap now |
|---|--:|--:|---|--:|---|
| `keep_tips_deduction` | 52 | 39.1 | 38.8 to 39.8 | **38.4** | 26.1% under |
| `keep_overtime_deduction` | 137 | 81.6 | 81.5 to 81.8 | 81.6 | 40.4% under |
| `keep_senior_deduction` | 129 | 154.2 | 154.4 to 155.0 | 154.7 | 19.9% over |
| `keep_car_loan_deduction` | 66 | 10.6 | 10.5 to 10.9 | 10.6 | 83.9% under |

**Tips came out below the range, and further from CBO.** I had expected that people who work for themselves save
about as much as others with the same deduction. On the file many of them have too little income to owe any tax, so
what goes to them saves less, and the whole costs 2% less. The law lets them claim, so they stay in. For the same
reason the real-policy checks are 26.4% off on average and not 26.3%, and 47 of them are within 25% and not 48.

**The late share for tips is 63%.** Section 8 said 64%, from a growth of wages that I had guessed. CBO's wages grow
by 5% from 2027 to 2028.

**"Who pays" in 2029** now, share of the tax cut by fifth of families:

| | Lowest | Second | Middle | Fourth | Highest |
|---|--:|--:|--:|--:|--:|
| Tips | 0% | 16.7% | 33.7% | 37.5% | 12.1% |
| Overtime | 0% | 14.0% | 25.6% | 35.3% | 25.1% |
| Older people | 0% | 7.5% | 22.5% | 43.0% | 27.0% |
| Car loans | 0% | 12.1% | 21.1% | 31.3% | 35.5% |

No share moved by more than the plan allowed. The families that pay less because of a car loan are 3.0%, inside the
range: each loan now counts for itself, and there are more of them, because loans made in December count from January.
Dependents get 1.1% of the tax cut for tips, 1.0% for overtime and for car loans, and 0.3% for older people.

**Why car loans cost less than before this work.** The pages said that the income limit is the reason, and the reader
asked for the evidence. Without the limit in any year the page would be at $17.0 billion. It was at $15.1 billion, so
the limit explains all of the fall. Larger new loans and rising incomes push the other way.

**The other checks** are as in section 7, with these changes. The four together are 2.1% to 3.0% under CBO's total, as
before. In the calendar years 2029 to 2036 tips cost $60.9 billion (Tax Foundation: $62.2 billion) and car loans $15.2
billion ($33.8 billion). Older people cost $209.7 billion in fiscal 2027 to 2036, 26% more than the Tax Policy Center
has. If the chance to claim tips rose in line with pay, they would cost 25% more.
