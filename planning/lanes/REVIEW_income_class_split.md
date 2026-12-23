# Lane `REVIEW_income_class_split`: divide an income class by dollars as well as by filers

**Status:** built. Sections 1 to 9 were committed before any code (`59626346`) and are unchanged since. The outturn is at the end.
**Opened:** 2026-12-22, on Laurence's go-ahead to fix the high-earner score found in the project review of the same day.
**Found by:** a consistency check. Raising the threshold of a tax increase from $450,000 to $500,000 raised its score. No row of any scorecard was read to find it.
**Touches:** `fiscal_model/data/irs_soi.py`, a new `fiscal_model/data/class_density.py`, the Treasury top-rate row in `fiscal_model/validation/`, their tests, and the text and data that quote the three presets that move.

A scratch version of the split was run before this document was written, on commit `ead7d570`. Every expected number in sections 2 and 5 comes from it, and the committed code has to reproduce them. The re-asked Treasury row in section 4 has **not** been run, in scratch or otherwise. Its rule is fixed here first.

---

## 1. What is wrong

The rate path finds filers above a threshold in IRS SOI Table 1.1, which reports counts and dollars by class of adjusted gross income. When a threshold falls inside a class, `IRSSOIData._shares_above_threshold` returns one number for both the filers kept and the dollars kept:

```python
share = (ceiling - threshold) / (ceiling - floor)
return share, share
```

So the filers kept above $400,000 in the $200,000 to $500,000 class are given that class's average income, $287,872. That is below the threshold they are supposed to exceed. The static base is `dollars kept - threshold x filers kept`, so each of them subtracts $112,000 from the base.

The straddled class's average falls below the threshold at 875 of the 1,422 thresholds tested between $1,000 and $10 million. PR #180 corrected the same rule for the open-ended class ($10 million or more) on 8 October and left the closed classes alone. `tests/test_payroll_distribution_and_top_tail.py::test_thresholds_below_the_top_floor_are_unchanged` then pinned the old answer.

The error also inflates the behavioral response. The response scales with `z / (z - threshold)`, where `z` is the average income above the threshold, and a `z` that is too low makes that ratio too large. At $400,000 the response is 34.6% of the static score and should be 24.0%.

## 2. Evidence that uses no published score

**2.1 A higher threshold cannot raise more.** For a flat increase of 2.6 points, the static score is 2.6% of income above the threshold, which can only fall as the threshold rises. Over 939 thresholds from $1,000 to $40 million, the shipped static score rises in 65 of 938 steps, first at $179,000. At $500,000 it is 16.1% above its value at a lower threshold. The net score rises in 88 steps and is 35.5% above. With the split corrected, neither rises at any step.

**2.2 CBO's own income by bracket.** CBO's February 2026 revenue projections print ordinary taxable income by statutory bracket. Against that series over 2027 to 2036, the static base moves as follows. Lanes BT3 and BT5 measured the first column in December and recorded no cause for it.

| Brackets | Shipped base against CBO | Corrected |
|---|--:|--:|
| Top two (35%, 37%) | -29.8% | -8.1% |
| Next two (24%, 32%) | +10.3% | -0.6% |
| Bottom three | +2.6% | -0.7% |

**2.3 The household file.** The calibrated CPS file behind the "Who pays" tables has 3.83 million returns above $400,000, with $2,760 billion of AGI over that line. The corrected split gives 3.82 million returns and $2,762 billion. The shipped one gives 6.23 million and $2,297 billion.

**2.4 Two other modules already do this.** `tax_expenditure_distributions.py` and `amt.py` place filers inside a closed class with a bounded Pareto matched to that class's own mean, and `microsim/top_tail.py` rescales its draws to the same mean. The rate path is the one that kept the straight line.

## 3. The change

One mechanism, and no outside constant.

Inside a closed class with floor `L > 0` and ceiling `U`, filers follow a density proportional to `x^(-a-1)`. The index `a` is the one value that gives the class its own average AGI. The two shares above a threshold `t` are then the two integrals of that density:

```
filers kept  = I(-a-1; t, U) / I(-a-1; L, U)
dollars kept = I(-a;   t, U) / I(-a;   L, U)        I(p; b, c) = integral of x^p from b to c
```

Any sign of `a` is allowed, because in the low classes the density rises with income. For 2023 the index is 1.88 in the $200,000 to $500,000 class, 1.81 in $500,000 to $1 million, 1.38 in $5 million to $10 million and 0.46 in $75,000 to $100,000. All 17 closed classes solve in 2021, 2022 and 2023, and so do the 68 status-by-class cells of 2023.

**The index is fitted to each filing status's own count and mean** when the base is split by status, which is what the open class already does. The alternative, one index per class applied to all four statuses, would keep one identity exact (a uniform threshold on the split base equals the pooled base to the cent) but can leave single filers with an average below the threshold near the top of a class, which is the defect being fixed. The identity stays exact at class boundaries. Inside a class it now holds within 0.16% (worst at $160,500; 0.01% at $250,000 to $450,000).

**What keeps the old rule:** the "no adjusted gross income" class, whose floor is zero and whose average is negative, and any cell whose average does not lie inside its class. No cell in the shipped tables is in the second group.

## 4. The Treasury row

`biden_high_income_tax` compares the calculator with Treasury's -$245.9 billion for the FY2025 Budget's top-rate proposal. Today it reads -$242.7 billion, 1.3% away. With the split corrected and the row otherwise unchanged it would read -$385.1 billion, 56.6% too high.

**4.1 The row has been asking a different question from its target.** Treasury scored a rate *level*: "increase the top marginal tax rate to 39.6 percent" above $450,000 (joint), $425,000 (head of household), $400,000 (single) and $225,000 (separate), from tax year 2024, on the law of early 2024. Under that law the 2017 rates ended after 2025 and the 39.6% bracket came back by itself. So the proposal changed rates like this:

| Tax years | Between the proposal's floor and the top bracket | In the top bracket |
|---|---|---|
| 2024, 2025 | 4.6 points (35% bracket), 7.6 points where joint and separate filers are still in the 32% bracket | 2.6 points |
| 2026 on | 6.6 points (33% bracket), 4.6 points (35% bracket) | **0** |

The row prices 2.6 points on all income above the floor in all ten years. That is far too much from 2026 on. The 1.3% agreement came from a base that was too small offsetting a rate change that lasted too long.

`R2_RETIREMENT_RULE` does not allow the row to be withdrawn: its target is published. The rule for a target that is right and a shape that is not is a new manifest row with the shape input corrected and the target unchanged, as was done for `iija_2021_discretionary` and `treasury_capgains_39_plus_stepup_elim`. The SALT rows already score each benchmark on the law its own document used.

**4.2 The rule, fixed now.** The new row is `biden_high_income_tax.v3`. Target -$245.9 billion, unchanged.

> A record whose source sets a rate *level* is scored as the difference between that level and the statutory rate its own baseline law charges, bracket by bracket and tax year by tax year, on ordinary taxable income above the source's own amount for each filing status, and never less than zero. The law is CBO's statutory schedule (publication 53724) in the edition published nearest before the source, and the row is scored on that edition's baseline. Amounts are indexed the way the source says. The fiscal year scored reads the tax year of the same number, as every row that reads the schedule already does.

For this record that means the February 2024 edition (the Green Book is dated March 2024), amounts indexed by the chained CPI after 2024, and fiscal years 2025 to 2034. Each year is priced as two or three plain one-year `TaxPolicy` changes whose floors are that year's dollars divided by the edition's own taxable-income growth since 2023. The engine then supplies the base, the ordinary-income share and the response exactly as it does for every other rate row. No rate, amount, index, edition or year is chosen against an error.

Two timing choices would move the reading and are **not** taken. Both will be printed beside the first run: the calendar overlap (a fiscal year as a quarter of one tax year and three quarters of the next), and tax years 2024 to 2033 standing for fiscal years 2025 to 2034, which counts the retroactive year.

**4.3 Hand estimate, before any run.** About $44 billion in FY2025, $13 billion in FY2026 and $19 billion by FY2034, for a total near **-$185 billion**, with a band of -$150 billion to -$225 billion. That is 25% under Treasury (band 8% to 39%). It is a regression from the published 1.3% and is registered as one. The first run is reported whatever it says.

**4.4 Today's-law comparison, for context only.** The Congressional Research Service ([R49052](https://www.everycrsreport.com/reports/R49052.html), July 2026) ran two open-source models on a 39.6% rate in the top bracket alone, from 2026 to 2035 on current law, each on its own default settings: $459 billion (Yale Budget Lab) and $465 billion (PSL Tax-Calculator). The report does not say how much taxpayer response those defaults include. The calculator's score for that bracket goes from $366.3 billion to $411.3 billion before the response, and from $269.1 billion to $316.6 billion after it. This is not a target and joins no tier. The report's other ten options have not been compared, on purpose: they are the next blind test.

## 5. Expected numbers

**5.1 Presets, FY2026 to 2035.** Three of 61 move. The other 58 are unchanged to the cent.

| Preset | Now | Expected | Change |
|---|--:|--:|--:|
| `top-rate-39-6` (39.6% above $400,000) | -231.4 | **-418.1** | +81% |
| `medicare-surcharge-2pp` | -336.4 | **-505.6** | +50% |
| `top-rate-45` | -881.9 | **-979.7** | +11% |

**5.2 A sweep: 2.6 points above each threshold, FY2026 to 2035, static / net.**

| Threshold | Now | Expected |
|---|--:|--:|
| $250,000 | 673.4 / 472.8 | 769.2 / 583.1 |
| $300,000 | 499.0 / 331.6 | 671.3 / 508.2 |
| $350,000 | 392.5 / 252.6 | 601.8 / 455.8 |
| $400,000 | 354.0 / 231.4 | 550.4 / 418.1 |
| $450,000 | 383.4 / 267.9 | 511.3 / 389.6 |
| $500,000 | 480.8 / 367.3 | unchanged |
| $700,000 | 329.7 / 242.4 | 377.0 / 289.8 |
| $900,000 | 284.5 / 212.9 | 320.5 / 247.7 |
| $1,000,000 | 301.6 / 233.4 | unchanged |

**5.3 The 44 option checks.** Nine move, counting the Treasury row. The other 35 are unchanged.

| Row | Published | Now | Expected | Gap now | Gap expected |
|---|--:|--:|--:|--:|--:|
| `cbo2019_opt1_top2_brackets_1pp` | -123.4 | -101.6 | -122.5 | -17.7% | **-0.7%** |
| `cbo_opt45_top4_brackets_2pp` | -569.5 | -521.0 | -565.6 | -8.5% | **-0.7%** |
| `cbo2023_opt13_agi_surtax_1pp_stdded` | -1,329.1 | -1,361.9 | -1,362.4 | +2.5% | +2.5% |
| `cbo2019_opt1_top4_brackets_1pp` | -222.9 | -216.5 | -233.9 | -2.9% | +4.9% |
| `cbo2023_opt13_top4_brackets_2pp` | -501.9 | -494.3 | -533.4 | -1.5% | +6.3% |
| `cbo2023_opt13_agi_surtax_2pp_bracket4` | -773.8 | -803.1 | -835.3 | +3.8% | +7.9% |
| `cbo2021_opt1_top2_brackets_1pp` | -113.8 | -107.9 | -130.4 | -5.2% | +14.6% |
| `cbo2021_opt1_top4_brackets_1pp` | -203.3 | -232.6 | -253.7 | +14.4% | +24.8% |
| `biden_high_income_tax` | -245.9 | -242.7 | section 4 | -1.3% | section 4 |

Two rows improve, one is flat and five get worse. The five that get worse all end too high. BT5 saw the same thing when it priced these rows on CBO's own bracket income: with the base right, what is left is a response at the top that is smaller than the one CBO and JCT use. That response is a separate lane and is not touched here.

| Average gap | Now | Expected |
|---|--:|--:|
| Ordinary rate changes, 10 rows without Treasury's | 9.8% | 10.0% |
| Ordinary rate changes, 11 rows | 9.0% | about 11.4% (band 9.8% to 12.6%) |
| AGI surtaxes, 4 rows | 5.5% | 6.5% |
| All 44 | 10.5% | about 11.2% |

Rows within 25% go from 41 to 40 or 41, depending on the Treasury row.

**5.4 Everything else.** `run_loo.py --donor-matrix` is byte-identical. No tuned row, real-policy check, distribution table or package overlap moves, because none of them reads this function. The share of AGI that a change above $400,000 reaches in `EconomicModel` (not shown on any page) goes from 0.3133 to 0.2806.

**5.5 The blind tests.** Two of the three sealed Tax Foundation rows (`tf3_opt1_top_rate_35`, `tf3_opt4_top_rate_50`) have thresholds inside a class, so they will move. Neither was read to find or design this change and the sealed battery has not been run with it. It is run **once**, after the code is final, and both readings are reported here under sealed rule 3. The archived CBO 2027 result is not recomputed. Its current, not-blind readings of option 37 go from -294.4 to -395.3 (published -353.3) for the top two brackets and from -665.6 to -738.5 (published -763.5) for the top four.

## 6. Gates

No CI gate is loosened. The class ceiling for ordinary rate changes is 12, and the Treasury row can be up to 32% away before that class breaks it. If the first run is further away than that, the pull request stays red on that gate and the question goes to Laurence. It is not closed by moving the gate, the rule in 4.2 or the row.

## 7. What would show this lane is wrong

- Any preset outside 5.1, or any option check outside 5.3, moves by more than $0.05 billion.
- A listed figure lands more than $0.1 billion from its expected value.
- Any rise is left on the grid in 2.1, static or net.
- The top-two-bracket base is more than 10% from CBO's.
- The donor matrix changes.
- The Treasury row lands outside -$150 billion to -$225 billion. That is a missed prediction, to be reported as one.

## 8. Left alone, with sizes

- **Capital gains inside a class.** `data/capital_gains.py::_share_of_class_above` divides a class's gains in a straight line too. Gains need one more assumption, how their share of income rises inside a class, so this is its own lane. It is worth at most 2% of the ordinary base at any threshold tested, and more on the narrow band the Treasury row prices.
- **AGI against taxable income.** Filers are selected by AGI and the threshold is then subtracted from taxable income. Filers whose AGI is just above the line and whose taxable income is below it subtract from the base. Worth 3% to 5% of the static score up to $1 million, 7% at $2 million and 15% at $5 million.
- **The fallback distribution tables.** `distribution_effects.py` and `distribution_grouping.py` divide classes in a straight line for policies that have no household-level path. Income-tax rate changes on the site use the household file, so none of their tables is affected.
- **What "39.6% above $400,000" means.** The preset adds 2.6 points to all income above $400,000. Read literally, the proposal takes the rate *to* 39.6%, which is 4.6 points for income still in the 35% bracket. The preset keeps its definition here. The builder written for section 4 can price the literal reading, and the outturn will print it.
- **The size of the response at the top.** See 5.3.

## 9. Order of commits

1. This document.
2. The manifest row `biden_high_income_tax.v3` and the rule in 4.2, scored by nothing.
3. The split and its tests.
4. The Treasury row's new shape, and its first run.
5. Evidence file, site data, classroom text, documents and the erratum.
6. The outturn, including the sealed readings.

---

## Outturn

2026-12-22, on the final code. Dollar figures are billions over ten years unless a line says otherwise.

### 1. The split did what was registered

| Registered | Found |
|---|---|
| Three presets move (5.1) | -418.1, -505.6 and -979.7, as registered. The other 58 are unchanged, conventional and dynamic. |
| Nine thresholds (5.2) | All nine as registered, to the rounding. |
| Nine option checks move (5.3) | Nine. The eight with a registered figure land on it to the decimal. |
| No rise on the grid (2.1) | 0 rises in 938 steps, static and net, and with the base split by filing status. There were 65 static and 88 net. |
| Base within 10% of CBO's (2.2) | -8.1%, -0.6% and -0.7%, as registered. |
| Household file (2.3) | 3.82 million returns above $400,000 with $2,762 billion over the line, as registered. |
| Donor matrix (5.4) | Byte-identical. No tuned row, real-policy check, distribution table or overlap share moved. |

One dollar figure outside the list moved with the 39.6% preset: Build's overlap with SALT repeal is a fixed share of that score, so it went from 37.8 to 68.3.

### 2. The Treasury row's first run: -150.6 against -245.9, 38.8% low

It landed on the edge of the registered band (-150 to -225) and well short of the hand estimate of -185. The hand estimate was too high in all three years it named: 44, 13 and 19 for FY2025, FY2026 and FY2034, where the run gives 40.0, 10.2 and 14.8.

Treasury's yearly figures are in [Table S-6 of the FY2025 Budget](https://govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf). They were read after the first run and set nothing.

| Fiscal years | Treasury | Calculator, before the response | Calculator, after it |
|---|--:|--:|--:|
| 2025 and 2026 | 106.6 | 66.8 | 50.2 |
| 2027 to 2034 | 139.3 | 137.1 | 100.4 |
| All ten | 245.9 | 203.8 | 150.6 |

- **59% of the gap is in the first two years.** The proposal reached back to the start of tax year 2024, so two years of the higher rate reach the Treasury mostly in FY2025. The rule in 4.2 counts nothing from 2024.
- **The rest is the size of the response.** From FY2027 each year is within 5% of Treasury before any response. The calculator then takes off 27% for the response, and that is the gap. Treasury does not print its base or its response, so a larger base with a larger response would fit its figure as well.

Readings printed beside the first run and not taken: 156.4 with fiscal years split a quarter and three quarters between tax years (36.4% low), 174.0 with tax years 2024 to 2033 (29.3% low), and 344.8 with the old shape (40.2% high). Counting all of 2024 and most of 2034 would give about 185. That one was noticed after the yearly table was read, so it is not proposed as a rule here.

### 3. Averages, and the limit

| Average gap | Before | Registered | Found |
|---|--:|--:|--:|
| Ordinary rate changes, 10 rows without Treasury's | 9.8% | 10.0% | 10.0% |
| Ordinary rate changes, 11 rows | 9.0% | about 11.4% (9.8% to 12.6%) | **12.6%** |
| AGI surtaxes, 4 rows | 5.5% | 6.5% | 6.5% |
| All 44 | 10.5% | about 11.2% | **11.5%** |

Rows within 25% go from 41 to 40, which is the floor CI requires, so there is no slack left on that gate. Rows within 15% go from 34 to 33.

One test was re-aimed. `test_correction_report_runs` checks that leaving capital gains out of the base brings the ordinary rows closer to their targets, and it did so by looking at the Treasury row alone. In that report, which prices every row on today's baseline, the Treasury row now sits nearer its target on the wrong base (13.7% against 32.7%). So the test checks the average of the rows, which falls from 51.4% to 37.5% with the right base.

Section 6 said a Treasury row more than 32% away would break the class limit of 12, and that the question would then go to Laurence. It did. Laurence chose to raise the limit to 16, which is the workflow's own formula (the class average times 1.25, rounded up). The pooled limit of 15, the rule in 4.2 and the row did not change. The reason is written beside the number in `validation-dashboard.yml`.

### 4. The blind tests

| Sealed row | Published | Before | After |
|---|--:|--:|--:|
| `tf3_opt1_top_rate_35` | +625.3 | +230.1 (63.2% off) | +263.8 (57.8% off) |
| `tf3_opt4_top_rate_50` | -1,603.8 | -1,495.8 (6.7% low) | -1,714.5 (6.9% high) |
| `tf3_opt8_cg_top_rate_30` | -362.5 | -24.8 (93.2% low) | unchanged |
| Average of the three | | 54.4% | 52.6% |

Neither income-tax row was read to find or design this change, so both stay in the battery under rule 3. The first reading with the new code came from the site export, after the code was final. A second export, after wording edits, repeated it with the same result. The test suite builds the report to check its structure, and CI prints it. No line of the model changed between those runs.

The two rows price the same base in opposite directions. Per point the calculator now gives $132 billion both ways after the response (it was $115 billion). Tax Foundation has $313 billion a point for the cut and $123 billion for the rise, so a calculator that gives the same amount per point in both directions cannot match both.

The archived CBO 2027 result was not recomputed. Its current, not-blind readings of option 37 are -395.3 for the top two brackets and -738.5 for the top four, as registered.

### 5. Text that was wrong and is corrected here

- Six proposal pages said the income threshold stays fixed in dollars. The model reads it in 2023 dollars and raises it with incomes (`ERR-2026-007`). Tailor now says so beside the threshold menu.
- Ask scaled Treasury's -$245.9 billion to answer questions about other high-income rate changes. That figure was measured against a law that has since been replaced, so Ask no longer scales it.
- Three classroom exercises quoted the old scores. A new test ties their figures to the model.
- The table of other models said the household pilot "runs larger than the headline on tax rises". That held on the 39.6% page alone, because its headline was too low. The sentence now reads the two figures.
- The gap note on `cbo2019_opt1_top2_brackets_1pp` blamed the bracket floors. The split closed that gap (17.7% to 0.7%), so the note is gone. Two rows now need notes, `biden_high_income_tax` and `cbo2021_opt1_top4_brackets_1pp`. Laurence approved the wording of both on 2026-12-22, and they were published right after this lane merged.

### 6. Left alone, with sizes (adds to section 8)

- **What a typed threshold means over ten years.** The model lets it rise with incomes. Held fixed in dollars, the 39.6% preset reads 509.4 instead of 418.1, the 45% preset 1,180.4 instead of 979.7, the Medicare surcharge 616.1 instead of 505.6, and 5 points above $1 million 978.3 instead of 820.4. Indexing the threshold for inflation, as the tax brackets are, would fall between the two. This is a choice about what the site means, so it goes to Laurence.
- **"39.6% above $400,000" read literally** is 479.3 on today's law, against the preset's 418.1.
- **The size of the response.** Against CBO's option 37, the calculator's response is too small in the top two brackets (24% of the score before it, where CBO's figures imply 38%) and too large in the next two (26% against 12%). The Treasury row from FY2026 prices the band just below the top bracket, and there too the calculator's response looks large. A response that rises more steeply with income is the natural next test, in its own lane.
- **The first year against the "Who pays" table.** The 39.6% page scores $45.8 billion for FY2026 before the response, and its table shows $31.4 billion, because the table uses 2023 incomes. The review lists that as its own step.
- **A second estimate of the Treasury base.** The same legs priced on the household file give 235.0 before the response, against 203.8 here.
