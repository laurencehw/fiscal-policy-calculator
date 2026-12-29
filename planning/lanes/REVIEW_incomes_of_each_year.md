# The incomes of each year are CBO's own

Written on December 29, 2026, 23:20 UTC, before any score was computed with the new incomes.

## 1. What is wrong

The surtaxes, the changes of the rates on gains and the pages on deductions start from the tax returns that the IRS counted for 2023. The calculator
carries those returns to each year of a score with growth rates from CBO's projection. There are two faults in that.

**Growth is counted from an estimate.** I took CBO's amounts for 2023 to be a count, because the projection of February 2026 is three years younger than
that ([plan](REVIEW_surtax_incomes_by_kind.md), section 2: "A projection made less than three years after the year of the tables had to guess that year").
CBO's file says otherwise. Its first column is "the most recent actual year" and every later one a projection, and the first column is 2022. In 2022 CBO's lines are the
IRS's own totals. In 2023 they are not, and the calculator puts CBO's growth since its estimate on the IRS's count:

| In billions of dollars | IRS, 2022 | CBO, 2022 | IRS, 2023 | CBO, 2023 |
|---|--:|--:|--:|--:|
| Tax returns (millions) | 161.3 | 161.3 | 160.6 | 164.7 |
| All income (AGI) | 14,834 | 14,822 | 15,286 | 15,347 |
| Wages | 9,769 | 9,739 | 10,235 | 10,260 |
| Business income | 1,583 | 1,557 | 1,496 | 1,701 |
| Interest and ordinary dividends | 233 | 233 | 482 | 287 |
| Qualified dividends | 313 | 313 | 336 | 343 |
| Capital gains | 1,254 | 1,286 | 946 | 981 |
| Share of the top 1% of returns (the IRS's worked out from its table 1.1) | 22.7% | 22.9% | 20.8% | 22.1% |

**The returns behind the pages on deductions let all income grow at one rate.** To 2026 that is 19% per return. CBO's wages per return grow 12% in those three years, so
a family that lives on its pay is carried 6% too high, and the highest incomes, nearly half of them gains and dividends, too low.

What rests on these returns and classes: the five surtax pages, a typed change of the gains rates, the pages on state and local taxes and on mortgage interest, the two pages
on S. 4083 and S. 4042 (with its rates), the archived pages on the 2017 law, a small part of the rate and payroll pages (the minimum tax, and what a payroll tax costs in income tax), and
their comparisons.

## 2. The method

1. **The returns of a year have what CBO projects for that year:** its number of returns, its total income, its amount of each of seven kinds of income, and its shares of the
   top 1%, 5%, 10%, 25% and 50% of returns. All of it is in the file that the calculator has (`data_files/cbo_income_detail/`). What CBO thought of 2023 no longer enters.
2. **One line-up of definitions.** CBO's lines and the IRS's tables define a few amounts a little differently. Their ratio in 2022, the last year that CBO's file has as counted,
   holds in every year and for every projection: wages 1.003, business income 1.016, interest 1.000, qualified dividends 1.000, gains 0.975, pensions 1.000,
   taxed benefits 0.998, all income 1.001, returns 1.000, taxable income 0.974, gains and dividends at the preferential rates 0.947, and between 0.989 and 1.011 for the shares.
3. **A class of income keeps its place among all returns.** Its income per return grows with its own mix of kinds, each on CBO's path. One factor for each of the six groups that CBO's shares
   describe (the top 1%, the next 4%, 5%, 15% and 25%, and the lower half) then moves the groups toward their shares. A class that lies in two groups takes the average of the two factors, weighted with its income.
   Every kind adds up to CBO's amount, and so does all income. Because of the averages the shares are met within a few tenths of a point, and not exactly.
4. **Gains and dividends at the preferential rates** of a class follow the same steps, and all classes together have CBO's amount, in the IRS's definition. That is 3% less than now in the projections of
   2025 and 2026. (The IRS's amount at 0, 15 and 20% is 5.3% under CBO's line in 2022. Gains taxed at 25% and 28% are 1.5 points of that. I don't know what the rest is.)
5. **The returns behind the deductions** take the same growth for the class they belong to, for all income, for gains and for business income.
6. **Taxes, gifts, mortgage interest and other itemized deductions keep their share of the income of their class.** Now they are a share of an income that grows at one rate.
7. **Social Security benefits** on the page on S. 4083 grow with CBO's outlays for them, as in the household file. All taxed benefits together stay on CBO's line, as now.
8. **The 2017 law** is worked out on the same returns. Its own two rates of growth, one for gains and one for the rest, go.
9. **A typed threshold** stays in 2023 dollars and rises with CBO's income per return since CBO's own 2023, as now, so no proposal changes with this. The amounts of the law stay CBO's.
10. **An older projection** (2018 to 2022) has no shares and no kinds on file. As now it takes those of June 2024, moved by what the older projection expected for all incomes, with its own gains where they are on file.
    For the shares of a year before 2022 it takes those of 2022: June 2024 has 2021 as counted, a year of record gains that no older projection expected.
11. A year after the last one on file keeps the last shares.

What stays: how a class divides by filing status, how incomes are spread inside it, at which rates its gains are taxed, all responses, CBO's income in each tax bracket behind a change of the rates, and the
household file. That file has the same first fault. It gets the same amounts in its own piece of work after this one, because nearly every table of "Who pays" moves with it.

**Nothing in the method is set to bring a score closer to a published one.** An earlier plan (`REVIEW_surtax_incomes_by_kind.md`, sections 5 and 8) used CBO's share of the top 1% as a check and said that no input
would change because of it. Here it becomes an input. The reason is the check in section 4 below, which is on another line of CBO's and which I had not made then, and no score.

## 3. Sources

- CBO, [Revenue Projections, by Category](https://www.cbo.gov/publication/51138): the editions of June 2024, January 2025 and February 2026, on file with commit and checksum (`data_files/cbo_income_detail/PROVENANCE.csv`).
  The notes on the first column and on the number of returns ("Based on returns filed in 2022, including dependents, plus estimates of future additional filers") are in the schema file of
  [US-CBO/cbo-data](https://github.com/US-CBO/cbo-data) at the same commit.
- IRS, tables 1.1, 1.4 and 3.5 for 2022 and 2023, on file in `data_files/irs_soi/` and `data_files/capital_gains/`. For the check on deductions also table 2.1 for 2021 to 2023, in PolicyEngine's copy.

No new file and no new assumption. That one ratio of definitions holds in every year is a simplification, and `docs/METHODOLOGY.md` will say so.

## 4. The checks that decided, all without a published score

**CBO's own income by tax bracket.** A change of the ordinary rates rests on CBO's taxable income in each of the seven brackets, and one factor per bracket ties the returns to it (`rate_base.py`). The closer
the seven factors are to each other, the better the returns are spread over the brackets. This is their spread around the factor for all brackets together, weighted with income:

| Projection and year | One rate, as now | Each kind of income by its growth | The same with the shares by their growth | **CBO's own amounts** |
|---|--:|--:|--:|--:|
| February 2026: 2024 | 5.9% | 4.8% | 4.1% | **1.2%** |
| 2026 | 5.2% | 6.9% | 5.5% | **1.9%** |
| 2030 | 6.0% | 6.6% | 4.4% | **1.2%** |
| 2035 | 6.4% | 7.2% | 4.0% | **2.1%** |
| January 2025: 2026 | 3.7% | 4.0% | 2.8% | **2.1%** |
| 2030 | 2.8% | 4.3% | 2.9% | **2.4%** |
| 2034 | 2.9% | 4.8% | 2.6% | **3.1%** |
| June 2024: 2026 | 4.8% | 5.5% | 3.7% | **2.5%** |
| 2030 | 3.6% | 5.7% | 4.2% | **2.9%** |
| 2034 | 3.5% | 6.0% | 4.2% | **3.3%** |

In 15 of 16 years that I looked at, CBO's own amounts come closer than today's way. The exception is the last year of January 2025. The step that `planning/ROADMAP.md` had in mind, growth by kind and nothing else, is farther off than
today's way almost everywhere. Without the shares, or with the IRS's number of returns, CBO's own amounts fit worse in most years.

**Other lines of CBO's, February 2026.** The deduction for business income of all returns comes out 1% under CBO's in 2026 (7% under now) and 1% under in 2035 (13% now). Two lines get a little worse:
4% fewer people itemize than CBO has for 2026 (2% more now), and the tax before credits is 3.0% over CBO's in 2026 (2.7% now) and 1.6% over in 2035 (0.5% now). The returns deduct less than CBO has, as before,
and the missing deductions no longer hide behind missing high incomes.

**Deductions on years that are over.** Of what people with more than $200,000 deduct, these parts belong to people with more than $1 million in 2023, worked out from the returns of 2021:

| Deduction | Counted | A share of their class's income | One rate per return, as now |
|---|--:|--:|--:|
| State income tax | 54.0% | 57.8% | 64.7% |
| Gifts | 61.7% | 65.1% | 72.4% |
| Mortgage interest | 10.6% | 11.1% | 14.1% |
| Real estate tax | 25.1% | 22.9% | 27.9% |

**More checks for the finished code.** In 2022 the classes and returns have the IRS's totals of 2022 within the ratios of step 2. In every year on file each kind, all income, the number of returns and the gains at the preferential rates add up to CBO's,
and the shares are within half a point. A surtax, a change of the gains rates and the returns behind the deductions have the same income in each class. A score that reads neither the classes nor the returns stays the same to the dollar.

## 5. What I know before the first run

I have seen incomes, shares and brackets under the new method, and no score. I do know the direction of most of them:

- In 2026 a class above $1 million has 6% to 15% more income per return than now behind the deductions, and 1% to 5% more behind the surtaxes. The classes under $100,000 have 6% to 8% less behind the deductions. There are 2.6% more returns.
- Most surtax comparisons lie under their published figure and will come closer. The comparisons on ending the cap on state and local taxes lie over it or near it and will move away, and the page on S. 4083 will pass
  the Tax Foundation's figure. The two gains comparisons of Penn Wharton's get worse.
- How much each page moves with 1% more income on every return (for example 2.0% for the cap on state and local taxes, minus 2.5% for S. 4083), and who gets its money by class of income, from the site's own tables.

The ranges below are worked out by hand from that: each class's change in income, times how strongly its part of the score follows income, plus the larger number of returns. **No input is changed because of these results.**

## 6. What I expect

Ten-year amounts in billions of dollars; minus reduces the deficit.

| Page | Now | By hand | Range |
|---|--:|--:|--:|
| `millionaire-surtax-5pp` | -414.3 | -463 | -443 to -481 |
| `ultra-millionaire-surtax-3pp` | -243.2 | -269 | -258 to -278 |
| `medicare-surcharge-2pp` | -353.9 | -389 | -375 to -404 |
| `millionaires-surtax-act` | -818.1 | -916 | -875 to -958 |
| `working-americans-surtax` | -802.5 | -887 | -850 to -924 |
| `salt-cap-repeal` | 1,050.6 | 1,109 | 1,077 to 1,145 |
| `salt-cap-40k-permanent` | 233.0 | 218 | 205 to 231 |
| `salt-deduction-eliminate` | -319.2 | -302 | -318 to -287 |
| `mortgage-deduction-eliminate` | -314.2 | -299 | -314 to -284 |
| `working-americans-tax-cut` | 1,418.8 | 1,653 | 1,575 to 1,731 |
| `keep-your-pay-act` | 5,802.4 | 5,884 | 5,628 to 6,093 |
| `tcja-full-extension` | 3,353.1 | 3,398 | 3,303 to 3,487 |
| `tcja-extension-no-salt-cap` | 4,695.0 | 4,760 | 4,648 to 4,883 |
| `tcja-rates-only` | 2,293.0 | 2,298 | 2,247 to 2,350 |
| `across-the-board-rate-cut-5pp` | 6,098.3 | 6,090 | 6,037 to 6,129 |
| `middle-class-rate-cut-2pp` | 1,593.8 | 1,580 | 1,546 to 1,610 |
| `top-rate-39-6` | -513.4 | -513 | -516 to -511 |
| `top-rate-45` | -1,148.7 | -1,175 | -1,206 to -1,143 |
| `custom-policy` | 333.6 | 334 | 327 to 340 |
| The five payroll pages (90% of pay, above $250,000, no maximum, state and local, 13.4%) | -1,022.1, -1,744.0, -2,002.5, -130.6, -394.4 | the same | within 0.7% |
| Every other page | | the same | the same to the dollar |

Typed changes of the gains rates from 2026 on: two points on all gains -95.9, by hand -93, range -95 to -91. Five points above $1 million -47.7, by hand -47, range -49.5 to -45.5. 39.6% above $1 million +151.0, by hand 150, range 143 to 158.

| Comparison | Published | Now | By hand | Range |
|---|--:|--:|--:|--:|
| `cbo_opt46_agi_surtax_1pp_20k` | -1,440.1 | -1,360.4 | -1,367 | -1,401 to -1,333 |
| `cbo_opt46_agi_surtax_2pp_100k` | -1,051.0 | -974.4 | -1,000 | -1,033 to -965 |
| `cbo2023_opt13_agi_surtax_1pp_stdded` | -1,329.1 | -1,346.4 | -1,353 | -1,387 to -1,319 |
| `cbo2023_opt13_agi_surtax_2pp_bracket4` | -773.8 | -758.5 | -778 | -804 to -751 |
| `jct2021_bbba_high_income_surcharge` | -227.8 | -119.3 | -130 | -136 to -123 |
| `yale2025_agi_surtax_10pp` | -1,500.0 | -807.7 | -905 | -945 to -864 |
| `tf2026_agi_surtax_5_10_12` | -1,476.7 | -788.4 | -871 | -907 to -836 |
| `cbo2019_opt2_ltcg_qdiv_2pp` | -69.6 | -69.5 | -70.3 | -72 to -69 |
| `cbo2021_opt2_ltcg_qdiv_2pp` | -75.2 | -61.0 | -61.7 | -63.5 to -60.5 |
| `cbo2023_opt37_ltcg_qdiv_2pp` | -102.1 | -74.0 | -74.9 | -77 to -73.5 |
| `cbo_opt47_ltcg_qdiv_2pp` | -103.3 | -88.3 | -89.4 | -92 to -87.5 |
| `biden_capital_gains_39` | -288.6 | -312.0 | -331 | -340 to -321 |
| `treasury_capgains_39_plus_stepup_elim` | -322.0 | -312.2 | -327 | -337 to -316 |
| `pwbm_39_with_stepup` | +33.0 | +105.7 | +113 | +107 to +120 |
| `pwbm_39_no_stepup` | -113.0 | -225.6 | -236 | -247 to -226 |
| `cbo2027_opt40_end_itemized_deductions` | -1,242.1 | -1,183.1 | -1,157 | -1,207 to -1,106 |
| `cbo2027_opt40_itemized_worth_22pct` | -711.2 | -397.0 | -413 | -433 to -393 |
| `biden_high_income_tax` | -245.9 | -171.0 | -173 | -180 to -168 |
| The eleven other changes of rates, and all option checks on payroll | | | the same | within 0.7% |
| `repeal_salt_cap` | 1,169.0 | 1,147.9 | 1,238 | 1,171 to 1,297 |
| `eliminate_salt` | -1,621.0 | -1,641.4 | -1,742 | -1,822 to -1,641 |
| `salt_cap_repeal_current_law` | 916.3 | 1,207.6 | 1,272 | 1,238 to 1,316 |
| `salt_deduction_repeal_current_law` | -207.2 | -298.8 | -283 | -297 to -269 |
| `eliminate_mortgage` | -367.9 | -329.0 | -314 | -329 to -298 |
| `tf2026_income_tax_limit` | 1,563.0 | 1,470.2 | 1,713 | 1,632 to 1,794 |
| `tf2026_keep_your_pay_act` | 6,712.5 | 5,966.3 | 6,050 | 5,787 to 6,265 |
| `tcja_full_extension` | 3,423.0 | 2,881.8 | 2,922 | 2,839 to 3,011 |
| `tcja_no_salt_cap` | 5,100.0 | 4,694.6 | 4,760 | 4,648 to 4,883 |
| `tcja_rates_only` | 2,158.7 | 1,942.1 | 1,944 | 1,893 to 2,000 |
| `pl119_21_rate_extension` | 2,193.4 | 2,095.1 | 2,099 | 2,053 to 2,147 |
| `pl119_21_standard_deduction` | 1,424.7 | 1,169.5 | 1,193 | 1,170 to 1,216 |
| `pl119_21_personal_exemption_termination` | -1,807.1 | -1,765.0 | -1,770 | -1,818 to -1,730 |
| `pl119_21_child_tax_credit` | 816.8 | 826.0 | 822 | 801 to 843 |
| `pl119_21_qbi_199a` | 736.5 | 715.5 | 737 | 708 to 766 |
| `pl119_21_amt_exemption` | 1,362.8 | 1,447.6 | 1,469 | 1,419 to 1,520 |
| `pl119_21_salt_cap_40k` | -946.2 | -895.2 | -908 | -940 to -877 |
| `pl119_21_gift_floor` | -63.1 | -62.1 | -62.7 | -65 to -60 |
| The real-policy checks on Social Security | | | the same | within 0.7% |
| Every other comparison | | | the same | the same to the dollar |

**Accuracy limits.** I expect the option checks on surtaxes at 11% to 12% off on average (12.7% now, limit 15%), on gains at 16.5% to 18% (16.6%, limit 18%), on deductions at 15% to 17% (15.8%, limit 20%), all 47 at 8.7% to 9.2% (8.9%), and
42 of them within 25%, which is the floor. If a limit is broken, Laurence decides.

**Blind tests.** The three of the Tax Foundation's (a top rate of 35%, one of 50%, gains at 30%) rest on these classes and returns and can move. I will report their new readings and use them for nothing. Of CBO's five
that are still blind, the payroll tax of 2 points can move by a few tenths of a percent. I will not run it.

**Everything beside the score.** "Who pays" keeps its shares, because the household file stays. A table that is scaled to the score moves with it. The totals with economic feedback move by about as much as the scores.

## 7. Found on the way

- The scores of the child credits, the credit for workers without children and the credits in S. 4042 raise all incomes with CBO's wages per return and leave the number of families without children at 2023's
  (`credits_current_law.families_in`), while "Who pays" has CBO's growing number. That is another piece of work and goes on the list in `planning/ROADMAP.md`.
- CBO's projection of itemized deductions grows faster than incomes after 2029. The returns do not have that, before or after this change.

## 8. December 29, 23:50 UTC, after the first run: the gains of older projections are lined up with the copy they come from

I found this in the tests, after I had seen the scores. The gains of the projections of 2018 to 2022 come from another copy of CBO's figures ([plan](REVIEW_gains_on_cbo_path.md), section 3). For 2022 that copy has
$1,282.6 billion in the projection of February 2026, where CBO's own line has $1,286.0 billion. Step 2 takes the ratio to the IRS's count from CBO's own line. A path from the copy needs the ratio of the copy: 0.978 in place
of 0.975. Until now each older path was set beside the same copy's 2023, so that the difference between the two sources cancelled, and it should go on cancelling.

This raises the gains behind six comparisons by 0.3%, and I know in which direction each of them moves. The three with two more points on all gains (`cbo2019_opt2`, `cbo2021_opt2`, `cbo2023_opt37`) lie 2% to 29% under their
figures and come closer by 0.2 to 0.3 points. `treasury_capgains_39_plus_stepup_elim` lies 3.1% over and moves away by about as much. The two surtaxes of option 13 move by less than 0.1%. No page moves. The average gap of
the seven checks on gains goes from 18.7% to about 18.6%, which is over the limit of 18% either way.
