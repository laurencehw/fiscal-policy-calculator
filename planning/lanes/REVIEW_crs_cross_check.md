# Lane REVIEW-CRS-cross-check: the calculator beside two open-source models

*Registered on December 27, 2026, against `claude/less-upkeep` @ `812ae282`, in this lane's first
commit, before any score below was computed and before the report's figures were opened for it. The
scores go in a second commit, the report's figures in a third, and the outcome at the end.*

## 1. What this is for

The Congressional Research Service ran two open-source tax models on eleven options and set their
answers side by side: *A Comparison of Two Open-Source Tax Microsimulation Models*,
[R49052](https://www.everycrsreport.com/reports/R49052.html), July 30, 2026. The models are the Yale
Budget Lab's Tax-Simulator and the Policy Simulation Library's Tax-Calculator, each on its own default
settings.

It is useful here for three reasons.

* **Tax cuts.** No option check is a tax cut, because CBO's *Options* volumes only list ways to reduce
  the deficit. Several of these options are cuts.
* **Today's law.** The estimates are for 2026 to 2035 on the law after the 2025 act. Most option checks
  are on older law.
* **Two answers to one question.** Where the two models disagree with each other, a gap of the same
  size says little about the calculator.

## 2. What it is not

* **Not a blind test.** The report was opened on December 22, 2026, to read its 39.6% option for the
  plan on [income classes](REVIEW_income_class_split.md), and the other results are on the same page.
  That plan says they were not compared. The session that writes this plan does not have them. It read
  the options' definitions through a tool that was told to leave out every result.
* **Not an official score.** Both models come from research groups, and the report runs them as they
  come. A gap here is a difference between models.
* **Not a source for any input.** No rate, response or amount in the calculator is set from these
  figures.
* **Not part of the three kinds of check.** It is shown on its own, enters no average and no limit, and
  the count of comparisons stays what it is.

## 3. The options, and which ones the calculator can score

An option is scored only if the calculator can express it today, with no new code and no typed-in
amount for the effect. The definitions are the report's.

| # | Option, from January 1, 2026 | Scored? |
|---|---|---|
| 1 | The top rate goes from 37% to 39.6% | Known already. Shown, and marked as read before |
| 2 | All seven ordinary rates go down by 2 points | **Yes** |
| 3 | Long-term gains and qualified dividends are taxed as ordinary income | No. The calculator changes a gains rate by the same number of points in every bracket it reaches, and here the number differs by bracket |
| 4 | The top rate on long-term gains and qualified dividends goes from 20% to 18% | **Yes** |
| 5 | The deduction for business income (section 199A) goes from 20% to 25% | No. The calculator has only CBO's amount for the deduction as it is |
| 6 | The SALT cap is $10,000 for everyone in 2026 to 2029, and does not depend on income | **Yes** |
| 7 | Married couples get twice the SALT cap and twice the phase-down threshold, and the cap of 2029 stays | No. The calculator's cap is one amount for single filers and couples |
| 8 | The thresholds of the net investment income tax go up and then rise with prices | No. The calculator has no such base by threshold |
| 9 | That tax also covers the active income of owners of partnerships and S corporations | No. The calculator repeats CBO's published amount, so a comparison would test CBO |
| 10 | The child and dependent care credit becomes refundable | No. The calculator does not model this credit |
| 11 | All earnings are subject to the 12.4% Social Security tax | **Yes** |

## 4. The method, fixed now

**The calculator's side.** Fiscal years 2026 to 2035, a start on January 1, 2026, CBO's February 2026
projection and today's law, on the code of this branch.

* Option 2: a change of −2 points in the rate on all ordinary taxable income (`TaxPolicy`, threshold 0).
* Option 4: a change of −2 points in the 20% bracket (`CapitalGainsPolicy`, threshold at the floor of
  that bracket in the module's table).
* Option 6: the deduction under today's caps less the deduction under a cap of $10,000
  (`TaxExpenditurePolicy`, `salt_reform_path` = the permanent $10,000 cap). From 2030 the two are the
  same.
* Option 11: `create_ss_eliminate_cap`, the policy behind the live page, starting in 2026.

**Which of the calculator's figures faces which model.** The calculator gives a figure before and
after its responses. The report says that Tax-Simulator lets realized gains respond, with an
elasticity of −0.62, and holds total pay fixed when the employer's payroll tax rises. It says that
Tax-Calculator has neither by default, and it names no other response in either model. So:

| Option | Against Tax-Simulator | Against Tax-Calculator |
|---|---|---|
| 2 | before the response | before the response |
| 4 | after the response | before the response |
| 6 | the score, which has no response | the same |
| 11 | after the offset for lower wages | before the offset |

The score that a page would show, after the response, stands beside them for every option.

**Years.** Tax-Calculator reports calendar years, Tax-Simulator fiscal years. The calculator counts a
whole tax year of income tax in the fiscal year of the same number, so for options 2, 4 and 6 its
years are Tax-Calculator's. For option 11 it leaves out the last quarter of 2035. I expect
Tax-Simulator's totals to be smaller than Tax-Calculator's for this reason alone, by up to 5%.

**What is reported.** For each option: the calculator's figures, both models', the gap to each, and
the gap between the two models. No average.

## 5. What I expect

Gaps are the calculator's figure over the model's, less one. Written before computing.

| Option | Against Tax-Simulator | Against Tax-Calculator | Why |
|---|---|---|---|
| 2 | −8% to +15% | −10% to +12% | On CBO's one-point rise in all rates the calculator was between 0.3% and 18% above CBO |
| 4 | −55% to −15% | −20% to +20% | The calculator's response is stronger (0.72 at a rate of 22%), and a cut at the top gets most of its cost back, so what is left is a small difference between two larger amounts |
| 6 | −20% to +40% | −20% to +40% | On SALT the calculator was within 7% of JCT, CBO and Penn Wharton, and 40% above Tax Foundation |
| 11 | −35% to −5% | −20% to +12% | The calculator's offset follows CBO's rule and takes back 31% of the gross amount. Lower wages alone take back about 15% |

A gap of more than 15% against both models, where the two are within 5% of each other, is a reason to
look for the cause in a plan of its own.

## 6. What changes on the site

* **The Audit page** gets a short section after the blind tests, with the five options, both models and
  the calculator, and a sentence on what kind of evidence it is.
* **`docs/VALIDATION.md`** gets the same table and this plan's link.
* No proposal's score, no comparison, no average and no limit moves.

## 7. The calculator's answers (December 27, 2026, before the report's figures were opened)

`fiscal_model/validation/cross_check.py`, fiscal 2026 to 2035, billions of dollars. Plus adds to the
deficit.

| # | Option | Before responses | After responses |
|---|---|--:|--:|
| 1 | Top rate to 39.6% (read before) | −435.5 | −333.7 |
| 2 | All ordinary rates down 2 points | +3,010.3 | +2,750.7 |
| 4 | Top gains rate to 18% | +210.0 | +45.0 |
| 6 | SALT cap of $10,000 in 2026 to 2029 | −158.6 | −158.6 |
| 11 | Social Security tax on all earnings | −2,941.8 | −2,023.2 |

* **Option 1** takes the floor of the top bracket from the law, for each filing status and year. The
  plan of December 22 had 411.3 before the response and 316.6 after it. I could not reproduce that
  figure. With floors typed in 2023 dollars that rise with incomes, the calculator gives 402.0 and
  308.7. The option says that the brackets stay as they are, so the law's floors are the right ones.
* **Option 4** after its response is 21% of what it is before. The first year is a gain to the
  Treasury of $15.8 billion, because sellers bring sales forward when the rate falls. A gap on so small
  a net amount can be large in percent and small in dollars.

## 8. The report's figures and the outcome (December 27, 2026)

Table 2 of the report was opened after section 7 was committed and pushed. Its rows are in
`fiscal_model/data_files/validation/crs_r49052.csv`, and every row adds up to its printed total. Billions of
dollars, 2026 to 2035, plus adds to the deficit. "Expected" is the range from section 5.

| # | Option | Model | The model | The calculator | Gap | Expected | |
|---|---|---|--:|--:|--:|---|---|
| 1 | Top rate to 39.6% (read before) | Tax-Simulator | −459.4 | −435.5 before | −5.2% | | |
| | | Tax-Calculator | −465.0 | −435.5 before | −6.3% | | |
| 2 | All ordinary rates down 2 points | Tax-Simulator | +2,893.7 | +3,010.3 before | +4.0% | −8% to +15% | inside |
| | | Tax-Calculator | +2,926.7 | +3,010.3 before | +2.9% | −10% to +12% | inside |
| 4 | Top gains rate to 18% | Tax-Simulator | +220.2 | +45.0 after | −79.6% | −55% to −15% | **missed** |
| | | Tax-Calculator | +122.3 | +210.0 before | +71.7% | −20% to +20% | **missed** |
| 6 | SALT cap of $10,000 in 2026 to 2029 | Tax-Simulator | −155.4 | −158.6 | +2.0% | −20% to +40% | inside |
| | | Tax-Calculator | −163.9 | −158.6 | −3.2% | −20% to +40% | inside |
| 11 | Social Security tax on all earnings | Tax-Simulator | −2,402.4 | −2,023.2 after | −15.8% | −35% to −5% | inside |
| | | Tax-Calculator | −2,862.0 | −2,941.8 before | +2.8% | −20% to +12% | inside |

**Six of the eight new gaps are inside the range written down for them. Both misses are on the gains
option.** On three of the five options the calculator is within 7% of both models.

**The score a page would show**, after the calculator's responses, is further from both models on
option 1 (27.4% and 28.2% smaller) and close on option 2 (4.9% and 6.0% smaller). On option 11 it is
15.8% and 29.3% smaller. The report names no response to an ordinary rate in either model.

**The gains option.** The two models are 80% apart from each other, further than on any other option the
calculator can score. The report puts that down mainly to the gains data, which both models bring forward
from 2015, and says that giving the two models the same response would widen the difference. The calculator
starts from the IRS's 2023 table by tax rate. Before its response it gives 210.0, between the two.
After it, 45.0 is left, because the response takes back 79% of the cost. Tax-Simulator's 220.2 is already
net of a response, so that it lies close to the calculator's 210.0 is no agreement.

Which of them is right cannot be read from this report. One published figure bears on it: JCT's estimate
of a 2-point *rise* on *every* gains rate is 103.3 over 2025 to 2034, after its response (CBO's Option 47
of December 2024, an option check, where the calculator gives 92.5). Tax-Simulator's figure for the top rate
alone is more than twice that. Nothing is changed.

**Social Security.** Before the offset the calculator is 4.5% above the payroll part of Tax-Simulator's
figure (2,814.0) and 1.5% above that of Tax-Calculator (2,899.5). What sets the totals apart is the loss
of tax as taxed pay falls. Tax-Simulator loses 15% of the payroll part, Tax-Calculator 1% and the calculator
31%. Section 5 calls the calculator's share CBO's rule, which is too strong: CBO describes such an offset
and does not print its size, and the 31% is worked out in `payroll.py` from that description.

**Two things the plan expected.** Tax-Simulator's totals are 1.2%, 1.1% and 5.2% smaller than
Tax-Calculator's on options 1, 2 and 6, about what a fiscal year does to them. And no gap is above 15%
against both models on an option where the two agree within 5%, so there is no case for a search of its own.

**What did not change.** No score, comparison, average or limit moves. The report is no source for any
input, and `tests/test_cross_check.py` fails if a comparison takes a figure from it.
