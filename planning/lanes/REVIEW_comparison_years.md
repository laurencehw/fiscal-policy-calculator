# Comparisons on the years of their published figure

Written on December 27, 2026, before any of these runs was made. First item of
[`planning/ROADMAP.md`](../ROADMAP.md). It starts from the branch of the household file
([plan](REVIEW_household_file.md)).

## 1. What is wrong today

A comparison sets the calculator's ten-year score beside a published ten-year figure. Most of the 131
comparisons run on the ten years that their figure covers. Seventeen do not, and
`tests/test_comparison_years.py` lists them. Incomes and prices grow, so a later decade has larger
amounts, and a part of each gap is then the years and says nothing about the method. It can make a gap
look larger or smaller than it is.

**The list is not complete, because eight comparisons do not record the years of their figure.** Two of
those are withdrawn ones. Three are the tariff on cars, the tariff on steel and the IRS's money, where the
sources as noted here do not say which ten years they mean. The last three run on other years than their
figure. They are the comparisons on capital gains that carry a typed-in amount of gains. Two of them, Penn
Wharton's scores of a 39.6% rate above $1 million, use $100 billion a year for all ten years. The IRS has
$839.6 billion of gains and dividends above $1 million in 2022 and $670.8 billion in 2023. The third
repeats an option of CBO's from 2018 that is already an option check on the IRS's own amounts.

**One option check runs on other terms than the two beside it.** CBO's option 13 of December 2022 has
three alternatives. Two of them run on fiscal years 2023 to 2032 and on CBO's projection of February 2024,
the oldest one here with incomes by class. The first, one more point on every rate
(`illustrative_1pp_all`), runs on 2025 to 2034 and on the projection of February 2026.

## 2. The rule

1. A comparison runs on the ten years that its figure covers, and the policy starts in the year that the
   source says. No year is chosen for the gap that it leaves.
2. The projection stays the one that each comparison names, with two exceptions that the years force. The
   first alternative of option 13 takes the projection of the other two. The corporate rate of 28% in
   Treasury's 2021 book needs receipts from 2022 on, and the projection of February 2024 begins in 2025.
   It takes CBO's projection of February 2021, the last one before Treasury's book of May 2021.
3. Every comparison with a published figure records the years of that figure, or says that the source does
   not print them. A test fails where one does neither, because that is how three stayed out of sight.
4. The two Penn Wharton comparisons read the IRS's gains and dividends above $1 million, like the option
   checks on gains. The typed amount goes.
5. A comparison that repeats another one is withdrawn, with its gap on record. `cbo_2pp_all_brackets` is
   the same option as the option check `cbo2019_opt2_ltcg_qdiv_2pp`. On the IRS's amounts and on the same
   years the two would be one calculation counted twice, in two kinds of check. Its gap is below the
   average of its kind, so the average gets a little worse without it.
6. Where the years differ in name only, the comparison stays as it is and the test says why. That is two:
   the repeal of two Social Security rules, where CBO's table begins in 2024 and has nothing in that year
   (`ssfa_wep_gpo_repeal_outlays`), and the estate tax bill of 2021, where the Joint Committee prints $0.2
   billion for 2021 (`biden_estate_reform`).
7. A comparison with a reference figure that no document prints has no years to match. Five are on the
   list for that reason (`cap_charitable`, `cap_employer_health`, `eliminate_step_up`,
   `pillar_two_adoption`, `repeal_ptc`), and the test now leaves such figures out.
8. The carbon tax (`carbon_tax_50`) stays until its own piece of work, which is next on the roadmap,
   because its amount has to come from emissions first.

The option checks follow the protocol of the earlier ones: the new years are registered in
`validation/preregistered.py` in one commit and first scored in a later one. The registered rule is
`FY2022_TARGET_WINDOW_RULE`. No published figure changes.

## 3. What can move, and how far

Billions of dollars over ten years. Plus adds to the deficit. Two results were already printed in the
repository's own texts before this plan, and they are marked.

| comparison (kind of check) | published | its years | today, on | today's gap | expected | expected gap |
|---|--:|---|--:|--:|--:|--:|
| `ctc_extension` (real policy) | +692.8 | FY2025-2034 | +700.6, FY2026-2035 | 1.1% | +626.6 (known) | 9.6% |
| `extend_tcja_amt` (real policy) | +1,357.1 | FY2025-2034 | +776.2, FY2026-2035 | 42.8% | +669.0 (known) | 50.7% |
| `eliminate_mortgage` (real policy) | −367.9 | CY2027-2036 | −245.0, CY2026-2035 | 33.4% | −244 to −257 | 30% to 34% |
| `biden_corporate_28_fy2022` (real policy) | −857.8 | FY2022-2031 | −955.3, FY2025-2034 | 11.4% | −630 to −690 | 19% to 27% |
| `universal_insulin_cap` (real policy) | +11.4 | FY2022-2031 | +7.0, FY2025-2034 | 39.0% | +5.5 to +7.0 | 38% to 52% |
| `pwbm_39_with_stepup` (real policy) | +33.0 | FY2022-2031 | +18.7, FY2025-2034 | 43.4% | +60 to +220 | 80% to 570% |
| `pwbm_39_no_stepup` (real policy) | −113.0 | FY2022-2031 | −28.7, FY2025-2034 | 74.6% | −180 to −280 | 60% to 150% |
| `cbo_2pp_all_brackets` (real policy) | −70.0 | FY2019-2028 | −81.8, FY2025-2034 | 16.9% | withdrawn | |
| `fra_2023_discretionary_caps` (option check) | −1,331.8 | FY2024-2033 | −1,169.5, FY2025-2034 | 12.2% | −1,080 to −1,120 | 16% to 19% |
| `illustrative_1pp_all` (option check) | −1,081.3 | FY2023-2032 | −1,334.7, FY2025-2034 | 23.4% | −925 to −985 | 9% to 15% |
| `repeal_corporate_amt` (tuned) | +220.0 | FY2022-2031 | +219.5, FY2025-2034 | 0.2% | no change | 0.2% |
| `biden_ctc_2021` (tuned) | +1,600.0 | FY2022-2031 | +1,600.0, FY2025-2034 | 0.0% | no change | 0.0% |

**Where the ranges come from.** The corporate figure is CBO's receipts of February 2021 for 2022 to 2031,
$3,490.7 billion, times what a dollar of receipts gives in today's run, within 5%. The budget caps lose the
outlays of 2034 and gain the smaller ones of 2024. The one-point option is the same option of December
2024, which gives −$1,054.9 billion on 2025 to 2034, two years earlier. The two Penn Wharton rows come from
the response at a 43.4% rate and the IRS's amounts, and the first of them is a small difference between
two large amounts, so its range is wide.

**What I expect the averages to do.**

| kind of check | today | expected |
|---|--:|--:|
| Option checks, 45 | 12.5%, 33 within 15%, 39 within 25% | 12.1% to 12.7%, 32 to 34 and 39 |
| Real-policy checks, 62 now and 61 after | 27.1% | 28% to 38% |
| Tuned to match, 22 | 8.3% | the same |
| Spending laws, 3 option checks | 7.4% | 8.7% to 9.7%, under its limit of 10% |
| Income tax rates, 11 option checks | 14.6% | 13.3% to 13.9% |

So the real-policy checks get worse, and most of that is one comparison. A gap of several hundred percent
on a figure of $33 billion will be printed as it is. The text beside the average has to say how much of it
is that one row, because a reader would otherwise take it for a fault everywhere.

**Pages.** No page's score moves, since no page reads the years of its comparison. The pages with one of
these comparisons as their own show another gap, and the error ranges on the pages about income tax rates
can change, because they come from the option checks.

**Limits in the checks that run on GitHub.** Two could be reached: the 10% for spending laws, and the 75%
for amounts left out one at a time, which stands at 28.0% over 19 policies and holds the two Penn Wharton
rows. If a limit is broken, it stays as it is and the question goes to the owner.

## 4. Sources

- CBO's receipts of February 2021: `US-CBO/eval-projections`, commit
  `4e60aeb13d48d40519b82a9a5a62b8f2f279c1fb`, `input_data/baselines.csv`, corporate income taxes. By fiscal
  year from 2022: 252.0, 304.0, 328.4, 355.4, 365.3, 361.0, 368.6, 377.5, 385.5, 393.0.
- Gains and dividends above $1 million: IRS, Statistics of Income, Table 3.5, already in
  `data_files/capital_gains/`.
- Penn Wharton Budget Model, [April 23, 2021](https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/revenue-effects-of-president-bidens-capital-gains-tax-increase),
  by year. With step-up −15, −7, −3, 0, −2, −2, −2, −1, −1, −1. Without it −4, 7, 11, 14, 13, 13, 14, 14, 15, 16.
- The first year of the 2022 insulin bill: CBO's table by year (publication 57957).

## 5. Order of the work

1. This plan.
2. The registration of the two option checks.
3. The runs, each option check first scored here, and the test that every published figure has its years.
4. The gap notes, the limitations and every text that names these comparisons or their years.
5. The outcome in this file, the changelog, and a correction for the figures that were live.
6. The export, as its own commit.

## 6. December 28, 2026: the budget caps, with the amount that CBO prints for each year

Written after the runs of section 3 and before the one that it describes.

**What the runs showed.** On its own ten years the comparison with the budget caps of 2023 is 17.5% under
CBO's figure, where it was 12.2% under on later ones. The range here was 16% to 19%, so that is what the
plan expected. The years were right to change, and they uncovered what is left. The calculator takes
CBO's cut in budget authority for 2024, $112.3 billion, and lets it grow by 2% a year. The law sets a
second cap, for 2025, which makes the cut $135.9 billion, a fifth larger.

**CBO prints the amount for every year.** Table 3 of its letter of May 30, 2023 has the change in
discretionary budget authority under the caps, in billions of dollars from 2024 to 2033: 112.3, 135.9,
139.1, 142.4, 145.6, 149.2, 152.8, 156.5, 160.2 and 164.2 less, 1,458.2 together. The published figure of
the comparison is the change in outlays in the same table, 1,331.8 less. The first set goes into a
calculation of how fast money is spent, and the second is its answer.

**The rule exists already.** Since September 2026 the infrastructure law of 2021 has run on the budget
authority that CBO's estimate prints for each year (`IIJA_AUTHORIZATION_PATH_RULE` in
`validation/preregistered.py`), because one amount with 2% growth misstated what that law provides. The
budget caps are the other law here with such a table. The third spending law, the repeal of two Social
Security rules, pays benefits, and CBO prints only the outlays, which are the figure it is compared with.
The five options for smaller budgets keep one amount and 2% growth. That is how the calculator takes an
amount that somebody types in, so those five test the growth as well.

**This is a change made after a result got worse, and it will make it better.** So it is a third version
of the comparison (`fra_2023_discretionary_caps.v3`), registered in this commit and first scored in a later
one. The second version stays in the file with its 17.5%.

**Expected.** I can work it out by hand from the shares that the calculator uses for this kind of money:
54% is spent in the first year, 80% by the second, 86%, 94% and then 98%. That gives 1,303 billion dollars
less, 2.2% under CBO's figure. It is arithmetic and no prediction. If the run gives another amount than
that, something is wrong with one of the two. With it the option checks go from 12.2% to 11.9% on average
and the three spending laws from 9.2% to 4.1%.

**What the comparison says afterwards.** The law's own amounts go in, so it tests only how fast the
calculator lets the money be spent. Its text will say that.

## 7. Outcome, December 28, 2026

**Every comparison with a published figure now runs on the ten years of that figure, except the carbon
tax.** No score on a proposal page moved.

| comparison (kind of check) | published | expected | result | gap before | gap now | in the range? |
|---|--:|--:|--:|--:|--:|---|
| `ctc_extension` (real policy) | +692.8 | +626.6 (known) | +626.6 | 1.1% over | 9.6% under | yes |
| `extend_tcja_amt` (real policy) | +1,357.1 | +669.0 (known) | +669.1 | 42.8% under | 50.7% under | yes |
| `eliminate_mortgage` (real policy) | −367.9 | −244 to −257 | −245.0 | 33.4% under | 33.4% under | yes |
| `biden_corporate_28_fy2022` (real policy) | −857.8 | −630 to −690 | −653.9 | 11.4% over | 23.8% under | yes |
| `universal_insulin_cap` (real policy) | +11.4 | +5.5 to +7.0 | +6.1 | 39.0% under | 46.6% under | yes |
| `pwbm_39_with_stepup` (real policy) | +33.0 | +60 to +220 | +88.3 | 43.4% under | 167.5% over | yes |
| `pwbm_39_no_stepup` (real policy) | −113.0 | −180 to −280 | −275.9 | 74.6% under | 144.2% over | yes |
| `fra_2023_discretionary_caps.v2` (option check) | −1,331.8 | −1,080 to −1,120 | −1,098.3 | 12.2% under | 17.5% under | yes |
| `fra_2023_discretionary_caps.v3` (option check) | −1,331.8 | −1,303, by hand | −1,299.0 | 17.5% under | 2.5% under | close, see below |
| `illustrative_1pp_all` (option check) | −1,081.3 | −925 to −985 | −1,021.2 | 23.4% over | 5.6% under | **no** |
| `repeal_corporate_amt` (tuned) | +220.0 | no change | +226.6 | 0.2% under | 3.0% over | **no** |
| `biden_ctc_2021` (tuned) | +1,600.0 | no change | +1,600.0 | 0.0% | 0.0% | yes |

`cbo_2pp_all_brackets` is withdrawn, with its gap of 16.9% on the record.

**The two misses.**

- One more point on every rate raises $36 billion more than the top of my range. I took the range from
  the same option two years later, which gives −$1,054.9 billion on 2025 to 2034, and carried it back.
  That left out the minimum tax. The 2017 law keeps most people clear of it until 2026, so on the
  earlier years less of the money is taken back.
- The amount for repealing the corporate minimum tax had been set to give $220 billion on 2025 to 2034,
  and it grows with the economy. The economy grew faster after 2022 than CBO expects it to grow after
  2025, so on the figure's own years the same first amount gives more. I had not looked at that.

**The budget caps by hand.** The run gives $4 billion less than my arithmetic, because I had rounded the
yearly shares to whole percents. With the calculator's own shares the arithmetic gives the run's figure.

**The averages.**

| kind of check | before | expected | result |
|---|--:|--:|--:|
| Option checks, 45 | 12.5%, 33 within 15%, 39 within 25% | 12.1% to 12.7%, or 11.9% with the caps' third version | 11.8%, 34 and 39 |
| Real-policy checks, 61 | 27.1% over 62 | 28% to 38% | 31.0% |
| Tuned to match, 22 | 8.3% | the same | 8.5% |
| Spending laws, 3 option checks | 7.4% | 8.7% to 9.7%, or 4.1% with the third version | 4.2% |
| Income tax rates, 11 option checks | 14.6% | 13.3% to 13.9% | 13.0% |
| One amount left out at a time | 28.0% over 19 | under the limit of 75% | 40.8% over 18 |

Income tax rates came out better than expected for the same reason as the one-point option. Three
real-policy checks now miss by more than their whole figure: the two of Penn Wharton and the 4% tax on
stock buybacks (115.6%). Without them the average is 25.2%, and Accuracy, the README and
`docs/VALIDATION.md` say so beside the average.

**What the two Penn Wharton rows show.** They agree with Penn Wharton on the direction, and the amounts are
larger. In the first two years people here hold back more of the sales that they can time. After that, with
gains taxed at death, the calculator raises between $27.7 billion and $48.2 billion a year, where Penn Wharton
has between $11 billion and $16 billion. The response is the one that the option checks on gains use, and
nothing was changed for these rows.

**The corporate rate on another projection.** On the receipts that CBO expected in July 2021 the 28% rate
would be 15.6% under Treasury's figure. The plan named the February projection before the run, because it
is the last one before Treasury's book of May 2021, so it stays.

**The limits.** None was reached. The one for spending laws goes from 10% to 6%, by the rule that sets
them all. None was loosened.

**What I had not planned.**

- The third version of the budget caps (section 6).
- A test that works out again every amount that the reasons for these gaps quote. It found one wrong
  rounding of mine, $18.9 billion for $19.0 billion.
- A test on the error ranges recorded that one class of option checks, the spending laws, had fewer than
  half of its rows inside its own average. With the new results none has, so the test now names the
  three classes with exactly half.
- The site called a withdrawn row one whose figure is not a score of the policy. This one is withdrawn
  because it repeats another, so those texts name both reasons now.
- Three of the figures are now copied out with the page, table and row of their document.
- Once the years matched, the page on the 2017 law's AMT relief said that the two figures answer the same
  question. They do not. CBO counts the relief inside a full extension of the law, whose lower rates push
  more people into the AMT, and the calculator scores it alone. The record of the figure says so now, and
  the page, Compare and Accuracy take it from there. The Joint Committee's row for the 2025 law has the
  same note.

**Still open.**

- The carbon tax (`carbon_tax_50`), which is next on the roadmap.
- The documents behind the tariffs on cars and steel and behind the IRS's money do not say which ten years
  they cover, so nobody can tell whether those three match.
- Penn Wharton's page does not give the elasticity behind its two figures.
