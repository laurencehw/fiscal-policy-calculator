# Income above a threshold, from CBO's own brackets

*Registered on December 28, 2026, before any code was written. Branch `claude/income-above-threshold`,
on top of `claude/payroll-arrival` (pull request 457).*

This is the second item on the [roadmap](../ROADMAP.md).

## 1. What is wrong

A change of an income tax rate is worth its points times the income above the threshold. Four pages,
eleven option checks, Tailor and Ask rest on that income, and it has three faults.

1. **The wrong returns are counted.** The calculator picks the returns whose *adjusted gross income* is
   above the threshold and then sets their *taxable income* against it. Somebody with $420,000 of
   income and $390,000 of taxable income counts as minus $10,000 above a $400,000 threshold. The IRS's
   returns, sorted by taxable income, have more above every threshold in 2023:

   | Threshold | Counted today | On the returns | More |
   |--:|--:|--:|--:|
   | $50,000 | $5,883B | $6,349B | 7.9% |
   | $400,000 | $1,479B | $1,605B | 8.5% |
   | $1,000,000 | $811B | $891B | 9.9% |
   | $5,000,000 | $316B | $333B | 5.2% |

   The number of taxpayers has the opposite fault: 3.8 million are said to be above $400,000 of taxable
   income, and 2.9 million are.
2. **All income grows at one rate.** The income of 2023 is raised by the growth of all taxable income,
   69% by 2035. CBO projects that the income in the top bracket grows by 91%, and that the income in
   the brackets from 24% to 35% about doubles, because incomes rise faster than the brackets do. For a
   bracket of the law the floor is also divided by the growth of the total, which includes 9% more
   returns by 2035, so it lies too low. The two faults have opposite signs.
3. **The people who respond are those of 2023.** How much income a higher rate drives away depends on
   how much of it is taxed in the top bracket. The calculator reads that from the brackets of 2023 for
   every year, also in projections where the 2017 rates end after 2025 and a new top bracket begins at
   another amount.

CBO publishes the income taxed in each of the seven brackets for every year. The calculator has it on
file and has never used it for a page ([BT5](BT5_bracket_income_base.md)).

## 2. Method

One set of returns gives the income above a floor, the people who respond, and the minimum tax. It is
the set that pull request 452 uses for the minimum tax: the IRS's returns of 2023, taken to each year
with CBO's incomes and its number of returns, under the law of that year
(`amt_on_rate_changes.py`).

1. **CBO's brackets set the amounts.** The income that the returns have in bracket `k` is multiplied by
   `CBO's income in bracket k / the returns' income in bracket k`, for each year. With floors `f`, the
   income above an amount `L` is

   ```
   sum over k of  factor_k x sum over returns of  count x max(0, min(income, f_(k+1)) - max(L, f_k))
   ```

   A change that covers whole brackets then rests on CBO's figures alone. The returns only say how the
   income of one bracket is spread, when a threshold lies inside it or above the last floor. Without
   any factor the returns come within 5% of CBO in six brackets for 2023, and 8% under it in the top
   one.
2. **The threshold.** A bracket of the law starts where CBO's tables put it in that year. A typed
   amount is in 2023 dollars and keeps rising with incomes. It rises with CBO's adjusted gross income
   per return, as the returns themselves do, so the same people stay above it. Today it is the growth
   of taxable income per return, which the deductions of the 2025 law hold down for four years.
3. **The response.** The two elasticities stay as they are: 0.25 for people whose income ends in the
   top bracket and 0.03 for everybody else. Who is in the top bracket, and with how much income, is
   read from the same returns for each year, under that year's law.
4. **Years without brackets, and older projections.** A year CBO's table does not have (2019 and 2020
   for the options of 2018) takes the nearest one, moved by the growth of incomes. An option priced
   before 2024 keeps the incomes and prices CBO projected at the time, as registered in
   [`REVIEW_older_projections.md`](REVIEW_older_projections.md).
5. **The page on S. 4042.** Its two higher rates get the same factors and the same response, after the
   larger standard deduction as today.
6. **Treasury's 39.6% rate** is priced on the law of early 2024. Its floors are handed over in the
   dollars of each year, where today they are divided by the growth of all taxable income.

## 3. What stays

The elasticities, the share of a year's tax that arrives by September, the way the minimum tax takes
part of a change back, surtaxes (they are on adjusted gross income), and the choice that a typed
threshold rises with incomes at all, which is Laurence's to change.

## 4. Sources

All are in the repository. CBO, *Revenue Projections, by Category*, "Taxable Ordinary Income by
Bracket", and *Tax Parameters and Effective Marginal Tax Rates* (publication 53724), editions of June
2024, January 2025 and February 2026. IRS, *Statistics of Income*, Publication 1304, tables 1.1, 1.2,
3.3 and 3.5 for 2023.

## 5. What was known before this plan

- The published amounts of all eleven comparisons, and the readings on CBO's brackets in
  [BT5](BT5_bracket_income_base.md).
- **A trial.** I worked the method out by hand, outside the repository, before writing this, to be able
  to state ranges. The expected values below come from it. So the ranges test whether the code does
  what the method says. They are no blind prediction of how close the comparisons come.
- The method was settled before that trial, with one exception. For the path of a typed threshold I
  looked at both readings. The page on the 39.6% rate is at -515.7 with taxable income per return and
  at -513.5 with adjusted gross income per return. No published figure depends on the choice.
- The three sealed options of the Tax Foundation were not looked at. They are run after the code is
  final and only recorded.

## 6. Ranges

Ten-year totals in billions of dollars, fiscal years 2026 to 2035. Plus adds to the deficit.

| Page | Today | Expected | Range |
|---|--:|--:|--:|
| `top-rate-39-6` | -432.8 | -513.5 | -525 to -502 |
| `top-rate-45` | -961.1 | -1,149.0 | -1,175 to -1,123 |
| `middle-class-rate-cut-2pp` | 1,491.3 | 1,596.2 | 1,570 to 1,622 |
| `across-the-board-rate-cut-5pp` | 5,992.5 | 6,131.4 | 6,050 to 6,210 |
| `keep-your-pay-act` | 5,837.4 | about 5,748 | 5,710 to 5,790 |

No trial was run for the last one. Its higher rates bring in 1,097.1 today, and the range comes from
the factors of the two top brackets, 1.02 in 2026 and 1.10 in 2035.

Comparisons, as the calculator's distance from the published amount:

| Row | Published | Today | Expected | Range |
|---|--:|--:|--:|--:|
| `biden_high_income_tax` | 245.9 | -40.0% | -30.5% | -33% to -28% |
| `illustrative_1pp_all` | 1,081.3 | -7.6% | -3.5% | -5% to -2% |
| `cbo_opt45_all_rates_1pp` | 1,185.3 | -11.0% | -6.9% | -8.5% to -5.5% |
| `cbo_opt45_top4_brackets_2pp` | 569.5 | -8.6% | -4.4% | -6% to -3% |
| `cbo2019_opt1_all_rates_1pp` | 905.4 | -0.8% | +1.0% | -0.5% to +2.5% |
| `cbo2019_opt1_top4_brackets_1pp` | 222.9 | +5.9% | +5.9% | +4.5% to +7.5% |
| `cbo2019_opt1_top2_brackets_1pp` | 123.4 | -1.4% | +1.6% | 0% to +3% |
| `cbo2021_opt1_all_rates_1pp` | 884.0 | -3.7% | -0.3% | -2% to +1% |
| `cbo2021_opt1_top4_brackets_1pp` | 203.3 | +5.3% | +5.7% | +4% to +7% |
| `cbo2021_opt1_top2_brackets_1pp` | 113.8 | -0.2% | +1.4% | 0% to +3% |
| `cbo2023_opt13_top4_brackets_2pp` | 501.9 | +1.4% | +4.9% | +3.5% to +6.5% |

The average of the eleven should go from 7.8% to about 6.0%, and that of all option checks from 8.3%
to about 7.9%. Four of the eleven should get worse, by up to 3.5 points. Every other page and
comparison stays the same to the last digit. In the cross-check with two open-source models the top
rate goes from -328.3 to about -375 and the two-point cut from 2,732.3 to about 2,796, in fiscal years.

## 7. Checks

- One more point on bracket `k` and all above it, before the minimum tax, is one percent of the sum of
  CBO's brackets from `k` up, for every `k`, year and edition.
- The income above a floor falls without a jump as the floor rises, also across a bracket's floor.
- A threshold of zero gives CBO's total. Two changes that share a floor add up.
- The first table in section 1 is held by a test, and so is the match of the returns with CBO in 2023.
- A typed threshold has the same share of returns above it in 2023 and in 2035, within a tenth.
- What a page says about its working (the number of taxpayers, the income above the threshold) adds up
  to its score.
- Tailor's first answer does not get slower by more than a tenth of a second.

## 8. Outcome, December 28, 2026

All five pages and all eleven comparisons ended inside their ranges. The expected values came from a
trial by hand, so this says that the code does what the method says, and nothing about how good the
method is.

**Pages**, fiscal years 2026 to 2035:

| Page | Before | Expected | After |
|---|--:|--:|--:|
| `top-rate-39-6` | -432.8 | -513.5 | -513.5 |
| `top-rate-45` | -961.1 | -1,149.0 | -1,149.0 |
| `middle-class-rate-cut-2pp` | 1,491.3 | 1,596.2 | 1,596.2 |
| `across-the-board-rate-cut-5pp` | 5,992.5 | 6,131.4 | 6,131.4 |
| `keep-your-pay-act` | 5,837.4 | about 5,748 | 5,736.2 |

**Comparisons**, as the calculator's distance from the published amount:

| Row | Before | After | |
|---|--:|--:|---|
| `biden_high_income_tax` | -40.0% | -30.5% | closer |
| `illustrative_1pp_all` | -7.6% | -3.5% | closer |
| `cbo_opt45_all_rates_1pp` | -11.0% | -6.9% | closer |
| `cbo_opt45_top4_brackets_2pp` | -8.6% | -4.4% | closer |
| `cbo2021_opt1_all_rates_1pp` | -3.7% | -0.3% | closer |
| `cbo2019_opt1_all_rates_1pp` | -0.8% | +1.0% | further |
| `cbo2019_opt1_top4_brackets_1pp` | +5.9% | +5.9% | further, by less than 0.1 |
| `cbo2019_opt1_top2_brackets_1pp` | -1.4% | +1.6% | further |
| `cbo2021_opt1_top4_brackets_1pp` | +5.3% | +5.7% | further |
| `cbo2021_opt1_top2_brackets_1pp` | -0.2% | +1.4% | further |
| `cbo2023_opt13_top4_brackets_2pp` | +1.4% | +4.9% | further |
| `tf2026_keep_your_pay_act` | -10.6% | -12.1% | further |

The eleven average 6.0% (7.8% before), and all 45 option checks 7.9% (8.3% before), with 40 within 15%
and 42 within 25% as before. The 61 real-policy checks average 30.6% (30.5% before). Two accuracy limits
get tighter: 15% to 10% for the average of the option checks, and 10% to 8% for income tax rates.

**What the plan got wrong.**

- It said that every other comparison stays the same. `tf2026_keep_your_pay_act` moves, because its page
  does.
- It said that four of the eleven would get worse. Six did. The largest step is 3.5 points, as it said.

**The checks of section 7** are tests in `tests/test_rate_base.py`, except the last one, which I measured.
The first rate change that Tailor scores takes 0.28 to 0.36 seconds (0.23 to 0.24 before) and each new
threshold 0.02 seconds (0.013 before).

**The cross-check with two open-source models.** After responses the top rate is at -375.4 and the
two-point cut at 2,795.6, as expected. Before responses the top rate is 6.4% above Tax-Simulator and 9.2%
above Tax-Calculator (8.7% and 6.3% below before). The two-point cut is 0.3% and 2.8% above them (1.4%
below and 1.1% above before).

**Treasury's 39.6% rate, by year.** For 2027 to 2034 the calculator has $144.3 billion before anyone
responds and before the minimum tax, and Treasury has $139.3 billion. It is 12% above Treasury in 2027
and 1% below in 2034. Before this change every one of those years was within 6%, so the better total does
not come from those years. What is left of the gap is three things. $46.6 billion is in fiscal 2025 and
2026, because Treasury's proposal reached back to the start of 2024. $30.0 billion is the minimum tax,
worked out for groups of returns. $3.3 billion is the response. Together that is $5.0 billion more than
the gap, the amount by which the calculator starts above Treasury in the later years.

**The Keep Your Pay Act's two higher rates** raise $1,198.3 billion (1,097.1 before). Tax Foundation has
$1,070.2 billion and Penn Wharton $1,445.8 billion.

**What stays open at the top.** CBO's volume of December 2026 has two more points on the two highest
brackets raising $353.3 billion over 2027 to 2036. The calculator has $449.2 billion, 27% more. With two
points on the top four brackets it is 17% above CBO, and with a point on every rate 1% above. CBO keeps
65% of the amount before anyone responds, where its volumes of 2018 and 2020 kept 79% and 78%. The
calculator keeps 82%, 81% and 79%. CBO's page does not say what changed. These readings are not blind,
because the amounts were in the repository when the method was chosen.

**The blind tests.** They were scored once the code was final, and nothing was changed after that. The cut
of the top rate to 35% is 49.8% under Tax Foundation (57.8% before), and the rise to 50% is 27.3% over
(6.9% before). The rise in the gains rate stays 93.2% under. The average of the three goes from 52.6% to
56.8%. A point of the top rate is worth $157.0 billion here, up or down. For Tax Foundation it is worth
$312.7 billion in the cut and $123.4 billion in the rise, so no single base fits both.

**Why the returns have too much income in 2025 to 2028.** They leave out what the 2025 law lets older people
and people with tips, overtime or a new car deduct. CBO's own line for those deductions is $432 billion in
2026. The factors correct the base for it. The part that the minimum tax takes back is still worked out on
the returns alone.

**Found on the way.** On the pages for S. 4083 and S. 4042, 20 million returns take the 2025 law's deduction
for older people, where Treasury counted 35 million claims. With Treasury's amount the two pages would cost
0.5% and 0.2% less. Why the count is so low has not been worked out. The roadmap has it.

**What this does not touch.** A surtax on all income takes its base from the IRS's classes of 2023, and all
of them grow at the rate of total income. CBO's table for the ordinary rates has 8% more in the top bracket
than the IRS's returns in 2023 and 11% more in 2035. CBO prints no such table for total income, so the
surtax pages have no such correction.
