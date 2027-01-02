# How the calculator compares with published estimates

The calculator's scores stand here beside figures that others have published: the Congressional
Budget Office (CBO), the Joint Committee on Taxation (JCT), the Treasury and the Social Security
Administration, and research groups such as the Tax Policy Center, Penn Wharton, Tax Foundation and
the Committee for a Responsible Federal Budget where no agency scored the policy. Every comparison is
listed, the ones that came out badly included.

A script writes the tables and today's figures from the comparisons themselves. The site shows the
same comparisons on its [Audit page](https://fiscal.lwilsesamson.com/audit), with a note on the reason
for most of the larger gaps. How each score is worked out is in [METHODOLOGY.md](METHODOLOGY.md).

Amounts are in billions of dollars over the ten years that a row names. Plus adds to the deficit and
minus reduces it. A gap compares the size of the two figures: "15.7% smaller" means that the
calculator has 84.3% of the published amount.

## Today's figures

<!-- accuracy figures: written by scripts/build_current_evidence.py, not by hand -->
| Kind of check (its name in the code) | Comparisons | Average gap | Median gap | Within 15% | Within 25% |
|---|--:|--:|--:|--:|--:|
| Option checks (`out_of_sample`) | 54 | 8.7% | 5.8% | 47 | 49 |
| Real-policy checks (`reconstruction`) | 79 | 26.3% | 15.6% | 37 | 50 |
| Tuned to match (`fitted`) | 8 | 10.9% | 0.2% | 6 | 6 |

- **Comparisons that left the real-policy checks.** With the 3 withdrawn ones put back at the gap they had, the average is 35.2% over 82. Another 3 stopped being tests, because their amount turned out to be a published one or one set from an existing figure. With those put back instead, it is 26.4% over 82.
- **Gaps above 100%.** 3 of the 79 real-policy checks miss by more than their whole figure: `pwbm_39_with_stepup` (235.9%), `jct2024_buyback_tax_4pct` (115.6%), `pwbm_39_no_stepup` (115.0%). Without them the average is 21.2%.
- **Published figures.** Of the 141 comparisons that count, 135 use a figure that a document prints for the policy. Over those alone, the real-policy checks average 26.2% (76 of them) and the tuned ones 16.5% (5).
- **One amount left out at a time.** Worked out again without their own figure, 18 policies come out 43.0% off on average. Only 3 of them had a typed-in amount to take away, and those average 68.2%.
- **"Who pays".** Against nine published tables, the average gap is 0.5 share points for the 2017 law's rates, 1.4 for its child credit, 2.6 for the 2021 payments and credits, 3.9 for ending the SALT cap, 0.7 for ending the SALT deduction, 0.7 for ending the one for mortgage interest, 0.9 for ending the one for gifts, 0.7 for today's payroll taxes, and 3.4 for a higher Social Security maximum.

| Option checks, by kind of policy | Comparisons | Average gap | Largest gap |
|---|--:|--:|--:|
| Capital gains changes | 7 | 18.6% | 43.9% |
| Changes to deductions and exclusions | 4 | 14.7% | 33.8% |
| Income surtaxes | 5 | 11.5% | 42.5% |
| Corporate rate changes | 4 | 8.7% | 13.4% |
| Carbon taxes | 7 | 7.2% | 13.2% |
| Income tax rate changes | 11 | 5.6% | 27.5% |
| Payroll tax changes | 8 | 5.0% | 6.6% |
| Discretionary spending changes | 5 | 4.6% | 10.8% |
| Spending laws | 3 | 4.2% | 9.8% |
<!-- end of the accuracy figures -->

## Three kinds of comparison

They answer different questions, so they are never averaged together, and no single figure stands for
the calculator's accuracy.

- **Option checks** show how well it predicts. Each option, proposal or law was written down with its
  source, in a commit of its own, before the calculator first scored it. The misses were studied
  afterward to improve the calculator, so this is a practice set and no blind test.
- **Real-policy checks** are proposals, tariffs and laws. The calculator works each score out from data
  or published inputs, and nothing in it is set to reach the figure beside it. That figure was often
  known when the method was written, so a small gap here is weaker evidence than a prediction.
- **Tuned to match** shows nothing about accuracy. The amount is a published one, or was set from an
  existing figure, so it comes close because of how it was made.

[Blind tests](#blind-tests) are the strictest kind. There are few of them, and no average counts them.

### What a gap can come from

- **The law and the forecast.** An estimate made before July 2025 assumes that most of the 2017 tax law
  ends after 2025, and a later one that it stays. Each row runs on the law and the CBO projection of
  its figure as far as they are on file ([the rules](#the-rules)).
- **What the figure covers.** Some published figures count a little more than the calculator scores.
  Those rows are named under their table.
- **How people and companies respond.** The calculator's responses are in
  [METHODOLOGY.md](METHODOLOGY.md#behavioral-response). An agency may use others and often does not
  print them.
- **The data.** The IRS's tables arrive about two years late. The calculator raises them to the years
  it scores with CBO's projections.

## Option checks

They are 47 options from five editions of CBO's *Options for Reducing the Deficit* (2018, 2020, 2022,
2024 and 2026), three Treasury proposals, a surcharge that the House passed in 2021 and parts of three
enacted laws. What to know before quoting their average:

<!-- option checks, notes: written by scripts/build_current_evidence.py, not by hand -->
- **The 54 checks are 26 different designs,** because CBO prices the same option again in later volumes. Averaged by design, the gap is 10.7%.
- **None of the 54 is a tax cut.**
- **The corporate checks use a factor set from Tax Foundation's and Penn Wharton's estimates** ([Corporate Tax](METHODOLOGY.md#corporate-tax)). Without it the average is 11.0%, with 43 of 54 within 15% and 46 within 25%.
- **The three largest gaps** are 43.9% (CBO Option 51: Tax Accrued Gains at Death), 42.5% (2021 House Bill: 5% Surtax Above $10 Million, 8% Above $25 Million), 33.8% (CBO 2026 Option 40: Limit What Itemized Deductions Are Worth to 22%). The next one is 29.3%.
- All 54 have the published sign, and all 54 are within a factor of two of the published figure.
<!-- end of option checks, notes -->

### Every option check

<!-- option checks: written by scripts/build_current_evidence.py, not by hand -->
#### Income surtaxes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 46: 1pp AGI Surtax Above $20K | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,440.1 | -1,345.4 | 6.6% smaller |
| CBO Option 46: 2pp AGI Surtax Above $100K | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,051.0 | -994.0 | 5.4% smaller |
| CBO 2022 Option 13: 1pp AGI Surtax Above the Standard Deduction | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -1,329.1 | -1,333.4 | 0.3% larger |
| CBO 2022 Option 13: 2pp AGI Surtax Above the Fourth Bracket | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -773.8 | -793.2 | 2.5% larger |
| 2021 House Bill: 5% Surtax Above $10 Million, 8% Above $25 Million | [Joint Committee on Taxation](https://www.jct.gov/publications/2021/jcx-46-21/) | FY2022-2031 (July 2021) | -227.8 | -131.0 | 42.5% smaller |

Published for a slightly different policy:

- **2021 House Bill: 5% Surtax Above $10 Million, 8% Above $25 Million.** The tax also applied to estates and trusts, from $200,000 of income. The calculator reads the returns of people only.

#### Income tax rate changes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Treasury: Top Rate to 39.6% (on 2024 Law) | [U.S. Treasury](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2024) | -245.9 | -178.4 | 27.5% smaller |
| 1pp Rate Increase (All Brackets) | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -1,081.3 | -1,047.2 | 3.2% smaller |
| CBO Option 45: All Ordinary Rates +1pp | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,185.3 | -1,109.5 | 6.4% smaller |
| CBO Option 45: Top Four Brackets +2pp | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -569.5 | -552.4 | 3.0% smaller |
| CBO 2018 Option 1: All Ordinary Rates +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -905.4 | -915.4 | 1.1% larger |
| CBO 2018 Option 1: Top Four Brackets +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -222.9 | -237.1 | 6.4% larger |
| CBO 2018 Option 1: Top Two Brackets +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -123.4 | -124.5 | 0.9% larger |
| CBO 2020 Option 1: All Ordinary Rates +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -884.0 | -883.3 | 0.1% smaller |
| CBO 2020 Option 1: Top Four Brackets +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -203.3 | -216.8 | 6.6% larger |
| CBO 2020 Option 1: Top Two Brackets +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -113.8 | -114.4 | 0.6% larger |
| CBO 2022 Option 13: Top Four Brackets +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -501.9 | -532.0 | 6.0% larger |

#### Capital gains changes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Biden Capital Gains at Ordinary Rates (FY2025 Green Book) | [U.S. Treasury](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2024) | -288.6 | -331.9 | 15.0% larger |
| Treasury: 39.6% + Eliminate Step-Up | [U.S. Treasury](https://home.treasury.gov/system/files/131/General-Explanations-FY2022.pdf) | FY2022-2031 (February 2021) | -322.0 | -332.8 | 3.3% larger |
| CBO Option 47: LTCG and Qualified Dividends +2pp | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -103.3 | -86.8 | 16.0% smaller |
| CBO Option 51: Tax Accrued Gains at Death | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -536.1 | -301.0 | 43.9% smaller |
| CBO 2018 Option 2: LTCG and Qualified Dividends +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -69.6 | -68.1 | 2.1% smaller |
| CBO 2020 Option 2: LTCG and Qualified Dividends +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -75.2 | -59.5 | 20.9% smaller |
| CBO 2022 Option 37: LTCG and Qualified Dividends +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/58163) | FY2023-2032 (May 2022) | -102.1 | -72.2 | 29.3% smaller |

#### Corporate rate changes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 64: Corporate Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -135.7 | -144.9 | 6.8% larger |
| CBO 2018 Option 24: Corporate Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -96.3 | -109.2 | 13.4% larger |
| CBO 2020 Option 19: Corporate Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -99.3 | -89.4 | 10.0% smaller |
| CBO 2022 Option 50: Corporate Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/58163) | FY2023-2032 (May 2022) | -129.3 | -135.3 | 4.7% larger |

#### Spending laws

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Social Security Fairness Act: WEP/GPO repeal (direct spending) | [Congressional Budget Office](https://www.cbo.gov/system/files/2024-09/hr82.pdf) | FY2025-2034 (February 2026) | +195.7 | +214.8 | 9.8% larger |
| Fiscal Responsibility Act 2023: discretionary caps (outlays) | [Congressional Budget Office](https://www.cbo.gov/system/files/2023-05/hr3746_Letter_McCarthy.pdf) | FY2024-2033 (February 2026) | -1,331.8 | -1,299.0 | 2.5% smaller |
| IIJA 2021: discretionary spending component (outlays) | [Congressional Budget Office](https://www.cbo.gov/system/files/2021-08/hr3684_infrastructure.pdf) | FY2022-2031 (February 2026) | +415.4 | +414.3 | 0.3% smaller |

#### Discretionary spending changes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 37: Cut International Affairs Funding 25% | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -187.0 | -186.9 | 0.0% |
| CBO Option 38: End National Community Service Funding | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -10.3 | -10.6 | 2.6% larger |
| CBO Option 39: Tighten Pell Grant Eligibility | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -22.1 | -20.3 | 8.1% smaller |
| CBO Option 42: Cut Selected Nondefense Discretionary Spending | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -339.0 | -333.3 | 1.7% smaller |
| CBO Option 43: Cut Certain State and Local Grants | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -66.7 | -73.9 | 10.8% larger |

#### Payroll tax changes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 61: New 1% Payroll Tax on All Earnings | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,281.5 | -1,353.1 | 5.6% larger |
| CBO Option 61: New 2% Payroll Tax on All Earnings | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -2,540.0 | -2,695.1 | 6.1% larger |
| CBO 2018 Option 18: Medicare HI Payroll Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -898.3 | -858.3 | 4.4% smaller |
| CBO 2018 Option 18: Medicare HI Payroll Rate +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/54667) | FY2019-2028 (April 2018) | -1,786.5 | -1,700.6 | 4.8% smaller |
| CBO 2020 Option 15: Medicare HI Payroll Rate +1pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -877.5 | -850.1 | 3.1% smaller |
| CBO 2020 Option 15: Medicare HI Payroll Rate +2pp | [Joint Committee on Taxation](https://www.cbo.gov/publication/56783) | FY2021-2030 (September 2020) | -1,736.3 | -1,684.1 | 3.0% smaller |
| CBO 2022 Option 15: New 1% Payroll Tax on Earnings | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -1,135.7 | -1,205.9 | 6.2% larger |
| CBO 2022 Option 15: New 2% Payroll Tax on Earnings | [Joint Committee on Taxation](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -2,252.7 | -2,402.0 | 6.6% larger |

#### Changes to deductions and exclusions

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 56: Limit the Income-Tax Exclusion for Employer Health Benefits | [Congressional Budget Office](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -697.0 | -701.8 | 0.7% larger |
| CBO 2022 Option 6: Limit the Income-Tax Exclusion for Employer Health Benefits | [Congressional Budget Office](https://www.cbo.gov/publication/58164) | FY2023-2032 (May 2022) | -651.4 | -556.0 | 14.6% smaller |
| CBO 2026 Option 40: End All Itemized Deductions | [Joint Committee on Taxation](https://www.cbo.gov/budget-options/62987) | FY2027-2036 (February 2026) | -1,242.1 | -1,362.3 | 9.7% larger |
| CBO 2026 Option 40: Limit What Itemized Deductions Are Worth to 22% | [Joint Committee on Taxation](https://www.cbo.gov/budget-options/62987) | FY2027-2036 (February 2026) | -711.2 | -471.1 | 33.8% smaller |

#### Carbon taxes

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| CBO Option 73: Carbon Tax of $25 a Ton, Rising 5% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/60962) | FY2025-2034 (February 2024) | -919.3 | -959.7 | 4.4% larger |
| CBO Option 73: Carbon Tax of $25 a Ton, Rising 2% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/60962) | FY2025-2034 (February 2024) | -813.6 | -848.3 | 4.3% larger |
| CBO Option 73: Carbon Tax of $15 a Ton, Rising 8% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/60962) | FY2025-2034 (February 2024) | -645.4 | -679.3 | 5.3% larger |
| CBO 2018 Option 35: Carbon Tax of $25 a Ton, Rising 2% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/54821) | FY2019-2028 (April 2018) | -1,099.0 | -1,025.9 | 6.7% smaller |
| CBO 2020 Option 28: Carbon Tax of $25 a Ton, Rising 5% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/56873) | FY2021-2030 (September 2020) | -1,032.5 | -1,069.6 | 3.6% larger |
| CBO 2022 Option 17: Carbon Tax of $25 a Ton, Rising 5% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/58638) | FY2023-2032 (May 2022) | -865.4 | -979.7 | 13.2% larger |
| CBO 2022 Option 17: Carbon Tax of $25 a Ton, Rising 2% a Year | [Congressional Budget Office](https://www.cbo.gov/budget-options/58638) | FY2023-2032 (May 2022) | -768.9 | -867.9 | 12.9% larger |
<!-- end of option checks -->

## Real-policy checks

<!-- real-policy checks by area: written by scripts/build_current_evidence.py, not by hand -->
| Area | Comparisons | Average gap | Largest gap | Calculator's figure larger | Smaller |
|---|--:|--:|--:|--:|--:|
| The 2017 and 2025 tax laws | 13 | 9.7% | 34.4% | 2 | 11 |
| Surtaxes, larger deductions and a limit on the tax people owe | 8 | 31.2% | 83.9% | 2 | 6 |
| Tax credits | 6 | 11.4% | 23.6% | 4 | 2 |
| Tax breaks | 8 | 24.3% | 55.0% | 4 | 4 |
| Capital gains | 2 | 175.5% | 235.9% | 2 | 0 |
| The minimum tax | 3 | 66.3% | 75.7% | 0 | 3 |
| The estate tax | 3 | 15.5% | 22.9% | 0 | 3 |
| Payroll taxes and Social Security | 5 | 14.3% | 31.4% | 4 | 1 |
| Companies | 10 | 37.7% | 115.6% | 3 | 7 |
| Tariffs | 10 | 17.8% | 67.4% | 8 | 2 |
| Drug prices | 3 | 43.5% | 80.1% | 0 | 3 |
| Money for the IRS | 3 | 13.5% | 30.1% | 2 | 1 |
| Energy and climate | 5 | 9.6% | 31.7% | 3 | 2 |

All 79 have the published sign, and 70 of the 79 are within a factor of two of the published figure.
<!-- end of real-policy checks by area -->

### Which way the gaps go

<!-- which way the gaps go: written by scripts/build_current_evidence.py, not by hand -->
The calculator's figure is the smaller one for:

- **The minimum tax**: 51% to 72% in 2 rows. One figure counts the relief inside a whole law, whose lower tax rates push more people into this tax. The other is Tax Foundation's, for ending a tax that CBO expects to raise far less.
- **Surtaxes on the highest incomes**: 38% to 42% in 3 rows. Capital gains respond more here than in the Budget Lab at Yale's model, which accounts for all of the gap to its figure and more.
- **Gains at death, without a new tax rate**: 44% to 55% in 2 rows. Estimates of how much gain there is to tax at death are far apart, and the calculator adds nothing for assets that people would sell earlier.
- **The estate tax with another exemption**: 22% to 31% in 3 rows. The counts of estates by size probably have too little wealth between $7 million and $15 million, and the other rules of the 2021 bill are not scored.
- **The 2017 tax law, worked out on tax returns**: 7% to 15% in 3 rows. The Budget Lab at Yale also works from tax returns and gets about the same total for the whole law. No document was found that says why CBO's estimate is higher.

It is the larger one for:

- **Social Security taxes above the maximum**: 9% to 31% in 3 rows. CBO takes a growing part off the tax over the ten years and does not say why.
- **A new tax on all wages**: 6% to 7% in 4 rows.
- **CBO's carbon taxes since 2020**: 4% to 13% in 7 rows. Over ten years CBO's amounts are 26% to 34% under the tax on the emissions that are left, and the calculator takes 23% to 25% off for other taxes. Tax Foundation's estimate and CBO's of 2018 are missed in the other direction.
<!-- end of which way the gaps go -->

### Every real-policy check

<!-- real-policy checks: written by scripts/build_current_evidence.py, not by hand -->
#### The 2017 and 2025 tax laws

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Full TCJA extension (individual and estate provisions) | [Congressional Budget Office](https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf) | FY2025-2034 (February 2024) | +3,423.0 | +2,903.1 | 15.2% smaller |
| TCJA extension without SALT cap | [Committee for a Responsible Federal Budget](https://www.crfb.org/blogs/salt-cap-expiration-could-be-costly-mistake) | FY2026-2035 (January 2025) | +5,100.0 | +4,736.9 | 7.1% smaller |
| Extend rate cuts only (no other provisions) | [CBO](https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html) | FY2025-2034 (February 2024) | +2,158.7 | +1,971.0 | 8.7% smaller |
| P.L. 119-21: Extension and limited enhancement of reduced rates | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +2,193.4 | +2,125.0 | 3.1% smaller |
| P.L. 119-21: Extension and enhancement of increased standard deduction | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +1,424.7 | +1,202.1 | 15.6% smaller |
| P.L. 119-21: Termination of deduction for personal exemptions other than temporary senior deduction | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | -1,807.1 | -1,752.7 | 3.0% smaller |
| P.L. 119-21: Extension and enhancement of increased child tax credit | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +816.8 | +814.2 | 0.3% smaller |
| P.L. 119-21: Extension and enhancement of deduction for qualified business income | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +736.5 | +733.8 | 0.4% smaller |
| P.L. 119-21: Extension and enhancement of increased estate and gift tax exemption amounts | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +211.7 | +146.2 | 30.9% smaller |
| P.L. 119-21: Extension of increased alternative minimum tax exemption amounts, modification of phaseout thresholds, and increased threshold phaseout rate | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +1,362.8 | +1,393.0 | 2.2% larger |
| P.L. 119-21: Limitation on individual deductions for certain State and local taxes | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | -946.2 | -911.7 | 3.7% smaller |
| P.L. 119-21: Full expensing for certain business property | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | +362.6 | +487.3 | 34.4% larger |
| P.L. 119-21: 0.5 percent floor on deduction of contributions made by individuals | [Joint Committee on Taxation](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (January 2025) | -63.1 | -62.4 | 1.1% smaller |

Published for a slightly different policy:

- **Full TCJA extension (individual and estate provisions).** CBO's figure also covers a few smaller provisions for individuals that the calculator leaves out. The Congressional Research Service's table of the major parts leaves them out too, and its parts add up to $32B less.
- **P.L. 119-21: Extension and enhancement of deduction for qualified business income.** The law also lets the deduction phase out over a wider range of income and sets a minimum of $400. The calculator leaves both out.

Close because larger gaps cancel:

- **P.L. 119-21: 0.5 percent floor on deduction of contributions made by individuals.** The small gap says less than it seems to. The calculator is 21% higher than the Joint Committee for fiscal 2026 to 2029 and 14% lower for 2030 to 2034, so errors of both signs cancel over the ten years.

#### Surtaxes, larger deductions and a limit on the tax people owe

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Keep the tips deduction after 2028 | [CBO/JCT (pub. 61466, cost of extension)](https://www.cbo.gov/publication/61466) | FY2025-2034 (February 2026) | +52.0 | +34.8 | 33.0% smaller |
| Keep the overtime deduction after 2028 | [CBO/JCT (pub. 61466, cost of extension)](https://www.cbo.gov/publication/61466) | FY2025-2034 (February 2026) | +137.0 | +104.3 | 23.8% smaller |
| Keep the senior deduction after 2028 | [CBO/JCT (pub. 61466, cost of extension)](https://www.cbo.gov/publication/61466) | FY2025-2034 (February 2026) | +129.0 | +154.7 | 19.9% larger |
| Keep the car-loan interest deduction after 2028 | [CBO/JCT (pub. 61466, cost of extension)](https://www.cbo.gov/publication/61466) | FY2025-2034 (February 2026) | +66.0 | +10.6 | 83.9% smaller |
| 10% surtax on income above $1 million, as the Budget Lab priced it | [The Budget Lab at Yale](https://budgetlab.yale.edu/sites/default/files/2025-04/TBL-WhyNot-AGISurtax-20250505.pdf) | FY2026-2035 (February 2026) | -1,500.0 | -926.0 | 38.3% smaller |
| Surtax of 5% to 12% on income above $1 million, S. 4083 | [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/) | CY2026-2035 (February 2026) | -1,476.7 | -912.0 | 38.2% smaller |
| No income tax below $46,000 and a limit above it, S. 4083 | [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/) | CY2026-2035 (February 2026) | +1,563.0 | +1,578.5 | 1.0% larger |
| $75,000 standard deduction, larger credits and higher top rates, S. 4042 | [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/) | CY2026-2035 (February 2026) | +6,712.5 | +5,950.7 | 11.3% smaller |

#### Tax credits

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Extend current CTC beyond 2025 | [Tax Policy Center](https://taxpolicycenter.org/sites/default/files/2025-05/Options-to-Reform-the-Child-Tax-Credit-in-the-2025-Tax-Debate.pdf) | FY2025-2034 (February 2026) | +692.8 | +640.3 | 7.6% smaller |
| Biden childless EITC expansion | [Treasury FY2025 Green Book (report p. 242)](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2026) | +162.6 | +170.1 | 4.6% larger |
| Restore the 2021 child credit, against today's law | [Tax Foundation (4 December 2026), Table 1](https://taxfoundation.org/blog/child-tax-credit-expansion-cost/) | CY2027-2036 (February 2026) | +553.2 | +558.6 | 1.0% larger |
| Bring back the 2021 credit for workers without children | [Tax Foundation (15 December 2026), Table 1](https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/) | CY2027-2036 (February 2026) | +143.2 | +174.9 | 22.2% larger |
| Monthly child credit of the American Family Act, H.R. 2763 | [Tax Policy Center (17 December 2026), Table 1](https://www.urban.org/sites/default/files/2026-12/Review-of-Child-Tax-Credit-And-Earned-Income-Tax-Credit-Legislation-in-the-119th-Congress-and-a-Look-Ahead.pdf) | FY2026-2035 (February 2026) | +1,353.5 | +1,478.5 | 9.2% larger |
| Repeal premium tax credits | Reference figure, no published score | FY2026-2035 (February 2026) | -1,100.0 | -840.8 | 23.6% smaller |

#### Tax breaks

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Eliminate mortgage interest deduction | [Tax Foundation, Options 3.0, Option 25 (range anchor)](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-home-mortgage-interest-deduction/) | CY2027-2036 (February 2026) | -367.9 (published from -495.0 to -367.9) | -316.2 | 14.0% smaller, $51.7B outside the range |
| Repeal SALT $10K cap | [Penn Wharton Budget Model, Table 3 (Feb 2024)](https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect) | FY2025-2034 (February 2024) | +1,169.0 | +1,198.7 | 2.5% larger |
| Eliminate SALT deduction entirely | [CBO pub. 60557, Option 49 (report p. 59)](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,621.0 | -1,672.8 | 3.2% larger |
| Cap charitable deduction at 28% | Reference figure, no published score | FY2026-2035 (February 2026) | -200.0 | -122.6 | 38.7% smaller |
| Limit the employer health exclusion to the median premium | [CBO, Options 2027-2036, Option 41, third alternative](https://www.cbo.gov/budget-options/62988) | FY2027-2036 (February 2026) | -825.7 | -756.6 | 8.4% smaller |
| Tax gains at death with no exemption | [CBO, Options 2027-2036, Option 47, second alternative](https://www.cbo.gov/budget-options/62994) | FY2027-2036 (February 2026) | -757.5 | -340.6 | 55.0% smaller |
| Repeal the SALT cap in force today | [Tax Foundation, Options 3.0, Option 28](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/) | CY2027-2036 (February 2026) | +916.3 | +1,243.1 | 35.7% larger |
| End the SALT deduction on today's law | [Tax Foundation, Options 3.0, Option 27](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction/) | CY2027-2036 (February 2026) | -207.2 | -282.9 | 36.6% larger |

#### Capital gains

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| 39.6% capital gains rate with step-up at death (Penn Wharton) | [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/revenue-effects-of-president-bidens-capital-gains-tax-increase) | FY2022-2031 (February 2021) | +33.0 | +110.8 | 235.9% larger |
| 39.6% capital gains rate without step-up (Penn Wharton) | [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/revenue-effects-of-president-bidens-capital-gains-tax-increase) | FY2022-2031 (February 2021) | -113.0 | -243.0 | 115.0% larger |

#### The minimum tax

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Extend TCJA AMT relief | [CRS R48286 Table 1 (transcribing CBO 60114/60271)](https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html) | FY2025-2034 (February 2026) | +1,357.1 | +669.1 | 50.7% smaller |
| Repeal corporate AMT (CAMT) | [Joint Committee on Taxation (JCX-18-22)](https://www.jct.gov/getattachment/efcca154-9fc1-4e72-83c0-d78b9e7372eb/x-18-22.pdf) | FY2022-2031 (February 2026) | +222.2 | +53.9 | 75.7% smaller |
| Repeal the individual AMT, against today's law | [Tax Foundation, Options 3.0, Option 38](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-individual-alternative-minimum-tax/) | CY2027-2036 (February 2026) | +271.1 | +74.6 | 72.5% smaller |

Published for a slightly different policy:

- **Extend TCJA AMT relief.** The published figure is one part of a full extension of the 2017 law, with that law's lower tax rates in place, which push more people into the AMT. The calculator scores the AMT relief alone. On one set of tax returns, the relief comes to $415B alone and to $1,219B inside the law.

#### The estate tax

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Extend TCJA estate exemption (~$14M) | [CBO](https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html) | FY2025-2034 (February 2024) | +167.0 | +129.7 | 22.3% smaller |
| 2021 estate tax bill ($3.5M exemption, rates of 45% to 65%) | [JCT letter on the 'For the 99.5 Percent Act' (24 March 2021)](https://www.sanders.senate.gov/wp-content/uploads/For-the-99.5-Act-JCT-Score.pdf) | FY2022-2031 (January 2025) | -429.6 | -331.0 | 22.9% smaller |
| Eliminate the estate and gift taxes | [Tax Foundation, Options 3.0, Option 83](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-estate-and-gift-tax/) | FY2027-2036 (February 2026) | +407.2 | +402.7 | 1.1% smaller |

Published for a slightly different policy:

- **2021 estate tax bill ($3.5M exemption, rates of 45% to 65%).** JCT's total covers the whole bill. The bill also ends the step-up for assets in some trusts, limits valuation discounts, sets a ten-year minimum term for grantor-retained annuity trusts and changes the gift and generation-skipping taxes. The calculator scores the exemption and the rates only, and JCT prints no line for those alone.

#### Payroll taxes and Social Security

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| SS cap to cover 90% of wages | [CBO, Options 2025-2034, Option 62 alternative 1](https://www.cbo.gov/budget-options/60955) | FY2025-2034 (February 2024) | -727.6 | -955.8 | 31.4% larger |
| SS tax on wages above $250K | [CBO, Options 2025-2034, Option 62 alternative 2](https://www.cbo.gov/publication/60557) | FY2025-2034 (February 2024) | -1,426.8 | -1,552.9 | 8.8% larger |
| Eliminate SS wage cap | [CBO, Options 2027-2036, Option 49 (no additional benefits)](https://www.cbo.gov/budget-options/62996) | FY2027-2036 (February 2026) | -1,893.3 | -2,091.9 | 10.5% larger |
| Social Security COLA on the chained CPI | [CBO (pub. 60557), Option 27, Social Security line](https://www.cbo.gov/budget-options/60919) | FY2025-2034 (February 2026) | -204.2 | -245.3 | 20.1% larger |
| Cover newly hired state and local workers | [CBO/JCT (pub. 60557), Option 63](https://www.cbo.gov/budget-options/60952) | FY2025-2034 (February 2026) | -148.8 | -148.0 | 0.6% smaller |

#### Companies

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Biden Corporate Rate to 28% | [U.S. Treasury](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2024) | -1,349.9 | -955.3 | 29.2% smaller |
| Biden Corporate Rate to 28% (FY2022 Green Book) | [U.S. Treasury, Office of Tax Analysis](https://home.treasury.gov/system/files/131/General-Explanations-FY2022.pdf) | FY2022-2031 (February 2021) | -857.8 | -653.9 | 23.8% smaller |
| Trump Corporate Rate to 15% | [Tax Foundation / Penn Wharton Budget Model](https://taxfoundation.org/blog/trump-corporate-tax-cut/) | FY2025-2034 (February 2024) | +673.1 (published from +595.0 to +673.1) | +928.6 | 38.0% larger, $255.5B outside the range |
| Raise the corporate rate to 28% | [Tax Foundation, Options 3.0, Option 49](https://taxfoundation.org/tax-reform-guide/option/raise-the-corporate-income-tax-rate-to-28/) | FY2027-2036 (February 2026) | -1,410.0 | -959.2 | 32.0% smaller |
| Cut the corporate rate to 15% | [Tax Foundation, Options 3.0, Option 48](https://taxfoundation.org/tax-reform-guide/option/lower-the-corporate-income-tax-rate-to-15/) | FY2027-2036 (February 2026) | +1,104.6 | +932.4 | 15.6% smaller |
| Tax foreign profits at the full corporate rate | [CBO, Options 2027-2036, Option 52 (estimated by JCT)](https://www.cbo.gov/budget-options/62999) | FY2027-2036 (February 2026) | -467.6 | -298.7 | 36.1% smaller |
| End the FDII export deduction | [Tax Foundation, Options 3.0, Option 64](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-foreign-derived-deduction-eligible-income/) | FY2027-2036 (February 2026) | -166.6 | -222.6 | 33.6% larger |
| Repeal the FDII deduction | [U.S. Treasury, General Explanations of the Administration's FY2025 Revenue Proposals (Green Book)](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2026) | -158.0 | -110.7 | 29.9% smaller |
| Adopt OECD Pillar Two (15% global minimum) | Reference figure, no published score | FY2025-2034 (February 2026) | -80.0 (published from -102.6 to +56.5) | -61.2 | 23.5% smaller, inside the range |
| Tax on stock buybacks from 1% to 4%, in the 2025 budget | [Joint Committee on Taxation](https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf) | FY2025-2034 (February 2026) | -79.0 | -170.3 | 115.6% larger |

Published for a slightly different policy:

- **Biden Corporate Rate to 28%.** Treasury's figure also counts what the higher rate does to the tax on companies' foreign income, whose effective rate would rise to 14 percent (report p. 2), and prints no amount without that part. The calculator scores the higher corporate rate alone.
- **Tax on stock buybacks from 1% to 4%, in the 2025 budget.** The proposal also taxes more of the buybacks of foreign companies, the ones that run through a foreign subsidiary of their American business. The calculator scores the higher rate alone.

#### Tariffs

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| End the tariffs added since January 2025 | [Tax Foundation (tariff tracker, Table 5)](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/) | CY2026-2035 (February 2026) | +1,426.1 | +1,550.5 | 8.7% larger |
| End the July 2026 tariffs on 60 economies | [Tax Foundation (tariff tracker, Table 5)](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/) | CY2026-2035 (February 2026) | +571.6 | +623.7 | 9.1% larger |
| End the metals tariffs added since 2025 | [Tax Foundation (tariff tracker, Table 5)](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/) | CY2026-2035 (February 2026) | +311.0 | +520.5 | 67.4% larger |
| End the car, truck and parts tariffs | [Tax Foundation (tariff tracker, Table 5)](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/) | CY2026-2035 (February 2026) | +362.0 | +350.0 | 3.3% smaller |
| Raise tariffs on all imports by 2 points | [CBO, Options for Reducing the Deficit: 2027 to 2036, Option 63](https://www.cbo.gov/budget-options/63010) | FY2027-2036 (February 2026) | -470.7 | -457.1 | 2.9% smaller |
| 10% tariff on all imports | [Tax Foundation (Fiscal Fact 861)](https://taxfoundation.org/wp-content/uploads/2025/04/FF861.pdf) | CY2025-2034 (February 2026) | -2,171.1 | -2,376.6 | 9.5% larger |
| 60% tariff on China | [Committee for a Responsible Federal Budget](https://www.crfb.org/blogs/options-raise-tariff-revenue) | FY2026-2035 (February 2026) | -650.0 | -677.0 | 4.1% larger |
| 25% tariff on cars and parts, as announced | [Tax Foundation](https://www.wita.org/?p=52233) | CY2025-2034 (February 2026) | -404.7 | -413.0 | 2.0% larger |
| 25% tariff on steel and aluminum, as announced | [Tax Foundation](https://www.wita.org/?p=52233) | CY2025-2034 (February 2026) | -123.9 | -144.7 | 16.8% larger |
| April 2025 tariffs by country, as announced | [CRFB, 'How Much Will Trump's New Tariffs Raise?' (a published range across three modelers)](https://www.crfb.org/blogs/how-much-will-trumps-new-tariffs-raise) | FY2025-2034 (February 2026) | -1,500.0 (published from -1,800.0 to -1,400.0) | -2,309.5 | 54.0% larger, $509.5B outside the range |

Published for a slightly different policy:

- **End the tariffs added since January 2025.** The two do not cover the same tariffs. Tax Foundation's total also counts the tariffs on drugs, drones, polysilicon and quartz, and the Section 122 tariffs that ended in July 2026. In its table of duties, before anything comes off for other taxes, they are $173.0B of $2,018.1B. Without them the gap would be about 19%.

#### Drug prices

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Medicare drug negotiation in the 2022 law | [CBO, estimate of Public Law 117-169 (September 2022)](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf) | FY2022-2031 (February 2026) | -98.5 | -94.9 | 3.7% smaller |
| A $35 insulin cap for private insurance, as in the Senate's 2022 bill | [CBO, estimate of the Senate's INSULIN Act of 2022 (July 2022)](https://www.cbo.gov/publication/58299) | FY2023-2032 (February 2026) | +7.3 | +1.5 | 80.1% smaller |
| A $35 insulin cap for Medicare and private insurance, as in the House's 2022 bill | [CBO, estimate of H.R. 6833 (March 2022)](https://www.cbo.gov/publication/57957) | FY2022-2031 (February 2026) | +11.4 | +6.1 | 46.6% smaller |

Published for a slightly different policy:

- **A $35 insulin cap for private insurance, as in the Senate's 2022 bill.** The bill did more than cap what patients pay. From 2024 it tied the cap to insulins whose prices HHS had certified and barred rebates on them, which CBO said would raise net prices and premiums. The calculator scores the cap alone.

#### Money for the IRS

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| The 2022 law's $80B for the IRS | [CBO, estimate of Public Law 117-169 (September 2022)](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf) | FY2022-2031 (February 2024) | -100.8 | -107.5 | 6.7% larger |
| The 2025 budget's extra money for the IRS | [President's budget for fiscal 2025, Table S-6](https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf) | FY2025-2034 (February 2024) | -236.7 | -165.5 | 30.1% smaller |
| Give the IRS $83.7B again, over FY2027-2032 | [Committee for a Responsible Federal Budget](https://www.crfb.org/blogs/bill-would-raise-revenue-improving-tax-compliance) | FY2026-2035 (February 2026) | -100.0 (published from -200.0 to -100.0) | -103.7 | 3.7% larger, inside the range |

#### Energy and climate

| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Halve the clean-electricity credits, end the ones for clean fuel and stored carbon | [Tax Foundation, Options 3.0, Option 75](https://taxfoundation.org/tax-reform-guide/option/reform-green-energy-tax-credits/) | CY2027-2036 (February 2026) | -123.7 | -124.4 | 0.6% larger |
| Repeal IRA clean-energy tax credits | [Tax Foundation (May 2025 testimony)](https://taxfoundation.org/testimony/inflation-reduction-act-ira-green-energy-tax-credits/) | FY2025-2034 (February 2026) | -851.0 | -1,120.6 | 31.7% larger |
| Carbon tax at $50/ton with a 5% escalator | [Tax Foundation (November 2019)](https://taxfoundation.org/carbon-tax/) | CY2020-2029 (February 2026) | -1,877.0 | -1,763.2 | 6.1% smaller |
| Carbon tax of $25 a ton from 2027, rising 5% a year above inflation | [CBO, Options for Reducing the Deficit: 2027 to 2036, Option 61](https://www.cbo.gov/budget-options/63008) | FY2027-2036 (February 2026) | -980.6 | -1,034.2 | 5.5% larger |
| End the credits for new, used and commercial clean vehicles | [Joint Committee on Taxation (JCX-35-25)](https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf) | FY2025-2034 (February 2026) | -189.8 | -182.0 | 4.1% smaller |

Published for a slightly different policy:

- **Halve the clean-electricity credits, end the ones for clean fuel and stored carbon.** Tax Foundation also ends the extra credit for plants in certain places and the rules on wages. The calculator has no amount for either and halves the whole cost, the older credits for plants begun before 2025 included.
- **Repeal IRA clean-energy tax credits.** In Tax Foundation's estimate some costs go on for up to ten years, because plants that already run keep the credit for the electricity they make. The calculator ends the credits for them too.
- **Carbon tax at $50/ton with a 5% escalator.** Tax Foundation's tax also applies at the border: imported goods pay for the carbon in them, and exported goods get a credit. Its page does not say how much of the money comes from that. The calculator leaves it out.
<!-- end of real-policy checks -->

## Tuned to match

The calculator's amount for each of these is a published one, or was set from an existing figure. Where
no document prints that figure, the table says so.

<!-- tuned to match: written by scripts/build_current_evidence.py, not by hand -->
| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Biden 2021 ARP-style CTC (permanent) | [CBO/JCT 2021](https://www.cbo.gov/system/files/2021-12/57673-BBBA-GrahamSmith-Letter.pdf) | FY2022-2031 (February 2026) | +1,600.0 | +1,600.0 | 0.0% |
| Expand NIIT to pass-through income | [CBO, Options 2027-2036, Option 56](https://www.cbo.gov/budget-options/63003) | FY2027-2036 (February 2026) | -342.2 | -342.2 | 0.0% |
| Repeal individual AMT (post-2025) | Reference figure, no published score | FY2026-2035 (February 2026) | +450.0 | +450.9 | 0.2% larger |
| Extend enhanced PTCs (ARPA/IRA) | [CBO/JCT pub. 61734 (September 2025)](https://www.cbo.gov/system/files/2025-09/61734-Health.pdf) | FY2026-2035 (February 2026) | +350.0 | +349.8 | 0.1% smaller |
| Cap employer health exclusion at $50K | Reference figure, no published score | FY2026-2035 (February 2026) | -450.0 | -449.5 | 0.1% smaller |
| Eliminate step-up in basis | Reference figure, no published score | FY2026-2035 (February 2026) | -500.0 | -479.9 | 4.0% smaller |
| Biden GILTI reform (country-by-country, 21%) | [U.S. Treasury, General Explanations of the Administration's FY2025 Revenue Proposals (Green Book)](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2026) | -373.9 | -230.3 | 38.4% smaller |
| Biden international package (GILTI + FDII + UTPR) | [U.S. Treasury, General Explanations of the Administration's FY2025 Revenue Proposals (Green Book)](https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf) | FY2025-2034 (February 2026) | -632.2 | -353.7 | 44.1% smaller |
<!-- end of tuned to match -->

## Withdrawn comparisons

Three comparisons have left the list. A comparison is withdrawn when no document prints its figure, or
when another row makes the same check, and never because of its gap.

- **Two more points on capital gains and dividends (CBO, 2018).** The same option is also an option
  check. Keeping both would count one result twice.
- **Expand Medicare drug negotiation to 50 drugs.** No document was found that prints a score of this
  policy by itself.
- **International reference pricing for Medicare drugs.** No document was found that prints a score of
  it. The closest one, [CBO's of H.R. 3 in December 2019](https://www.cbo.gov/publication/55936),
  covers fewer drugs and starts from an older law.

## One amount left out at a time

A score that rests on a typed-in amount can be checked by taking the amount away and working it out
again from the rest of the calculator. Most of the policies below have no such amount left. For them
the figure is the same as above, and only the ones with a star show what this test is for.

<!-- one amount left out: written by scripts/build_current_evidence.py, not by hand -->
| Part of the calculator | Policies | Average gap | Each of them |
|---|--:|--:|---|
| Payroll taxes | 3 | 16.9% | SS cap to cover 90% of wages 31.4%; SS tax on wages above $250K 8.8%; Eliminate SS wage cap 10.5% |
| Estate tax | 3 | 15.5% | Extend TCJA estate exemption (~$14M) 22.3%; 2021 estate tax bill ($3.5M exemption, rates of 45% to 65%) 22.9%; Eliminate the estate and gift taxes 1.1% |
| Minimum tax | 2 | 71.1% | Extend TCJA AMT relief 50.7%; Repeal individual AMT (post-2025) 91.5%* |
| Tax credits | 3 | 10.6% | Biden 2021 ARP-style CTC (permanent) 19.8%*; Extend current CTC beyond 2025 7.6%; Biden childless EITC expansion 4.6% |
| Tax breaks | 5 | 30.3% | Cap employer health exclusion at $50K 93.2%*; Eliminate mortgage interest deduction 14.0%; Repeal SALT $10K cap 2.5%; Eliminate SALT deduction entirely 3.2%; Cap charitable deduction at 28% 38.7% |
| Capital gains | 2 | 175.5% | 39.6% capital gains rate with step-up at death (Penn Wharton) 235.9%; 39.6% capital gains rate without step-up (Penn Wharton) 115.0% |

\* These had a typed-in amount to take away.

Over all 18 the average gap is 43.0% and the median 21.0%, and 8 are within 15%. Another 12 policies can't be worked out this way.
<!-- end of one amount left out -->

## "Who pays"

Nine published tables split a tax, or a change of one, that the household calculation can run by itself.
The calculator runs the two laws that a table compares and sets the two splits side by side. Nothing in
it is set to match them. The laws, the way groups are matched and the gaps expected were written down
before the first run ([the first four](../planning/lanes/REVIEW_distribution_sources.md),
[the two on payroll taxes](../planning/lanes/REVIEW_who_pays_payroll.md)). For the two on the deductions
of 2026 for state and local taxes and for mortgage interest the calculator's own split was written down
first and the table was opened afterwards. They joined the list once the gaps were known
([sections 13 and 14](../planning/lanes/REVIEW_end_two_deductions.md)). The table for the deduction of
gifts had been read before, and the gap expected of it was written down before the first run
([section 9](../planning/lanes/REVIEW_gift_limit.md)).

<!-- who pays: written by scripts/build_current_evidence.py, not by hand -->
| Tax change | Published table | Average gap | Largest gap | In a different group |
|---|---|--:|---|--:|
| End the $10,000 SALT cap | Joint Committee on Taxation, [Background on the Itemized Deduction for State and Local Taxes (JCX-35-19), Table 4](https://www.jct.gov/getattachment/e1a1f68c-f946-4d17-bf02-156690094d9f/x-35-19-5206.pdf), 2019 | 3.9 | -12.7, $1,000,000 and over | 13.8% |
| The 2017 law's tax rates | Joint Committee on Taxation, [Distributional Effects of Public Law 115-97 (JCX-10-19), Tables 3 and 4](https://www.jct.gov/CMSPages/GetFile.aspx?guid=b7441bb5-d3b6-40bb-be8e-46992abedfa8), 2019 | 0.5 | +1.2, $75,000 to $100,000 | 2.6% |
| The 2017 law's child tax credit | Joint Committee on Taxation, [Distributional Effects of Public Law 115-97 (JCX-10-19), Tables 3 and 4](https://www.jct.gov/CMSPages/GetFile.aspx?guid=b7441bb5-d3b6-40bb-be8e-46992abedfa8), 2019 | 1.4 | -6.3, $200,000 to $500,000 | 7.6% |
| The American Rescue Plan's payments and credits | Urban-Brookings Tax Policy Center, [Major Individual Income Tax Provisions in H.R. 1319, The American Rescue Plan Act of 2021, As Passed by the Senate, Table T21-0039](https://taxpolicycenter.org/model-estimates/american-rescue-plan-act-2021-senate-version-february-2021/t21-0039-major-individual), 2021 | 2.6 | -5.6, Highest fifth | 6.6% |
| Raise the Social Security maximum to $300,000 | Penn Wharton Budget Model, [Policy Options: Raising the Social Security Taxable Maximum, Table 3](https://budgetmodel.wharton.upenn.edu/estimates/2019-11-18-increase-payroll-taxes/charts.html), 2021 | 3.4 | +7.3, 95th to 99th percentile | 12.0% |
| Today's payroll taxes | U.S. Treasury, Office of Tax Analysis, [Distribution of Families, Cash Income, and Federal Taxes under 2025 Current Law, payroll taxes](https://home.treasury.gov/system/files/131/Distribution-of-Tax-Burden-Current-Law-2025.pdf), 2025 | 0.7 | -1.2, Second tenth | 3.5% |
| End the deduction for state and local taxes | Joint Committee on Taxation, [Estimates of Federal Tax Expenditures for Fiscal Years 2026-2030 (JCX-56-26), Tables 2 and 3](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf), 2026 | 0.7 | +2.8, $1,000,000 and over | 4.1% |
| End the deduction for mortgage interest | Joint Committee on Taxation, [Estimates of Federal Tax Expenditures for Fiscal Years 2026-2030 (JCX-56-26), Tables 2 and 3](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf), 2026 | 0.7 | -3.4, $200,000 to $500,000 | 4.5% |
| End the deduction for gifts to charity | Joint Committee on Taxation, [Estimates of Federal Tax Expenditures for Fiscal Years 2026-2030 (JCX-56-26), Tables 2 and 3](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf), 2026 | 0.9 | -2.9, $500,000 to $1,000,000 | 5.6% |
<!-- end of who pays -->

Gaps are the calculated share less the published one, in percentage points of the whole change. An
average gap falls as a table is cut into more groups. The last column does not: it is the part of the
change that would have to move to another group for the two splits to match.

The household file has the incomes of 2023. For a table of a later year it takes CBO's numbers of
children, adults and tax returns, CBO's amount of each kind of income and shares of the highest incomes,
and the law of the year. A table of an earlier year is set
beside 2023. Groups are
matched by counting down from the highest incomes, because one dollar cutoff would hold different people
in the two. The two tables on payroll taxes name their groups by shares of all families and are matched
that way.

- **The SALT cap is the weakest.** The calculation puts 43% of the change below $500,000 of income, where
  the committee's table has 29%, and too little above $1 million. No sure reason was found. Part may be the years: the table is for
  2019 and the file's deductions are for 2023, and in between
  [most states](https://taxfoundation.org/blog/199a-deduction-pass-through-business-big-beautiful-bill/)
  began to let owners of a business pay their state tax through the business, where the cap does not
  apply. The two SALT pages on the site say so beside their tables.
- **The three deductions of 2026 are close.** The 4.3 million returns with the highest incomes have 19% of
  what the deduction for state and local taxes is worth here, and 20% in the committee's table. For
  mortgage interest they have 29% here and 27% there, and for gifts to charity 62% and 67%. Both sides have
  the law and the incomes of 2026. A split says nothing about the amount. The deduction for gifts is worth
  $77.0 billion on both sides, and what the other two cost in a year is a sixth to a fifth
  lower here than in the committee's list ([plan](../planning/lanes/REVIEW_gift_rules.md)).
- **The higher Social Security maximum is the other weak one.** The calculation sees the tax higher up.
  Penn Wharton does not say what it counts as income or how it ranks people. The household file ranks
  families by adjusted gross income.
- **Not tested.** Four pages show a published split and not a calculated one: the 2017-law extension
  with and without the SALT cap, and the corporate rate at 28% and at 15%. For the limit on gifts a table
  of the whole deduction was found, the one above, and none of the limit. The table for the investment tax
  on active owners goes by the IRS's count of S corporation profits and has not been compared with a
  published one. A credit, rate or capital gains change that looks like none of the nine is untested too.
- **The deductions for tips and overtime.** Their tables come from the families behind the scores. The
  Tax Policy Center [gives the highest fifth of
  families](https://taxpolicycenter.org/briefing-book/tips-overtime-deductions) 21% of the one for tips and
  47% of the one for overtime in 2026, by a broader measure of income. The calculator gives them 23% and
  36% in 2029. I have not seen the rest of those two tables.

### Each table, group by group

<!-- who pays, group by group: written by scripts/build_current_evidence.py, not by hand -->
#### End the $10,000 SALT cap

| Group | Published | Calculator |
|---|--:|--:|
| Under $50,000 | -0.0% | 0.5% |
| $50,000 to $75,000 | 0.1% | 0.9% |
| $75,000 to $100,000 | 0.4% | 1.5% |
| $100,000 to $200,000 | 5.2% | 12.0% |
| $200,000 to $500,000 | 23.5% | 28.1% |
| $500,000 to $1,000,000 | 18.6% | 17.6% |
| $1,000,000 and over | 52.2% | 39.5% |

#### The 2017 law's tax rates

| Group | Published | Calculator |
|---|--:|--:|
| Under $10,000 | 0.0% | -0.0% |
| $10,000 to $20,000 | 0.0% | -0.0% |
| $20,000 to $30,000 | 0.1% | 0.0% |
| $30,000 to $40,000 | 0.7% | 0.6% |
| $40,000 to $50,000 | 1.4% | 1.4% |
| $50,000 to $75,000 | 6.2% | 7.0% |
| $75,000 to $100,000 | 7.4% | 8.6% |
| $100,000 to $200,000 | 30.8% | 31.4% |
| $200,000 to $500,000 | 29.1% | 28.4% |
| $500,000 to $1,000,000 | 9.4% | 8.3% |
| $1,000,000 and over | 14.9% | 14.2% |

#### The 2017 law's child tax credit

| Group | Published | Calculator |
|---|--:|--:|
| Under $10,000 | 0.1% | -0.0% |
| $10,000 to $20,000 | 1.5% | 0.4% |
| $20,000 to $30,000 | 3.7% | 4.9% |
| $30,000 to $40,000 | 5.3% | 7.6% |
| $40,000 to $50,000 | 6.5% | 7.2% |
| $50,000 to $75,000 | 14.8% | 14.7% |
| $75,000 to $100,000 | 11.6% | 11.7% |
| $100,000 to $200,000 | 36.1% | 39.4% |
| $200,000 to $500,000 | 20.4% | 14.1% |
| $500,000 to $1,000,000 | 0.1% | -0.0% |
| $1,000,000 and over | 0.0% | -0.0% |

#### The American Rescue Plan's payments and credits

| Group | Published | Calculator |
|---|--:|--:|
| Lowest fifth | 23.6% | 27.5% |
| Second fifth | 23.7% | 26.2% |
| Middle fifth | 22.6% | 22.8% |
| Fourth fifth | 21.1% | 20.1% |
| Highest fifth | 8.9% | 3.3% |

#### Raise the Social Security maximum to $300,000

| Group | Published | Calculator |
|---|--:|--:|
| Lowest three fifths | 0.0% | 0.0% |
| Fourth fifth | 1.0% | 0.0% |
| 80th to 90th percentile | 6.0% | 1.7% |
| 90th to 95th percentile | 20.0% | 13.3% |
| 95th to 99th percentile | 53.0% | 60.3% |
| 99th to 99.9th percentile | 18.0% | 22.3% |
| Highest 0.1% | 2.0% | 2.3% |

#### Today's payroll taxes

| Group | Published | Calculator |
|---|--:|--:|
| Lowest tenth | 0.4% | 0.0% |
| Second tenth | 2.3% | 1.1% |
| Third tenth | 3.9% | 2.9% |
| Fourth tenth | 4.7% | 4.7% |
| Fifth tenth | 5.7% | 6.5% |
| Sixth tenth | 7.1% | 8.3% |
| Seventh tenth | 9.7% | 10.5% |
| Eighth tenth | 13.2% | 13.9% |
| Ninth tenth | 19.0% | 19.2% |
| Highest tenth | 34.0% | 33.0% |

#### End the deduction for state and local taxes

| Group | Published | Calculator |
|---|--:|--:|
| Under $15,000 | 0.0% | 0.0% |
| $15,000 to $30,000 | 0.0% | 0.0% |
| $30,000 to $40,000 | 0.1% | 0.0% |
| $40,000 to $50,000 | 0.1% | 0.1% |
| $50,000 to $60,000 | 0.2% | 0.4% |
| $60,000 to $80,000 | 0.7% | 1.3% |
| $80,000 to $100,000 | 1.5% | 1.5% |
| $100,000 to $150,000 | 7.9% | 8.5% |
| $150,000 to $200,000 | 9.7% | 8.8% |
| $200,000 to $500,000 | 60.1% | 59.1% |
| $500,000 to $1,000,000 | 17.3% | 15.2% |
| $1,000,000 and over | 2.3% | 5.1% |

#### End the deduction for mortgage interest

| Group | Published | Calculator |
|---|--:|--:|
| Under $15,000 | 0.0% | 0.0% |
| $15,000 to $30,000 | 0.0% | 0.0% |
| $30,000 to $40,000 | 0.1% | 0.0% |
| $40,000 to $50,000 | 0.1% | 0.0% |
| $50,000 to $60,000 | 0.2% | 0.2% |
| $60,000 to $80,000 | 0.7% | 1.0% |
| $80,000 to $100,000 | 1.6% | 1.5% |
| $100,000 to $150,000 | 8.1% | 8.0% |
| $150,000 to $200,000 | 9.6% | 8.9% |
| $200,000 to $500,000 | 52.4% | 49.0% |
| $500,000 to $1,000,000 | 17.8% | 18.6% |
| $1,000,000 and over | 9.3% | 12.7% |

#### End the deduction for gifts to charity

| Group | Published | Calculator |
|---|--:|--:|
| Under $15,000 | 0.0% | 0.0% |
| $15,000 to $30,000 | 0.1% | 0.0% |
| $30,000 to $40,000 | 0.2% | 0.0% |
| $40,000 to $50,000 | 0.3% | 0.1% |
| $50,000 to $60,000 | 0.4% | 0.4% |
| $60,000 to $80,000 | 1.1% | 1.5% |
| $80,000 to $100,000 | 1.5% | 1.9% |
| $100,000 to $150,000 | 4.8% | 6.2% |
| $150,000 to $200,000 | 5.2% | 6.5% |
| $200,000 to $500,000 | 19.5% | 21.7% |
| $500,000 to $1,000,000 | 11.3% | 8.4% |
| $1,000,000 and over | 55.6% | 53.4% |
<!-- end of who pays, group by group -->

## Checks that no average counts

### Blind tests

A blind test is a published score that was entered and locked before the calculator ran on it. A miss
is recorded and never used to fix the calculator. A row that is read for a fix leaves the tests, and its
result stays on the [Audit page](https://fiscal.lwilsesamson.com/audit#sealed). The published figures
below are all from Tax Foundation's options for tax reform.

<!-- blind tests: written by scripts/build_current_evidence.py, not by hand -->
| Policy | Published by | Years | Published | Calculator | Gap |
|---|---|---|--:|--:|--:|
| Tax Foundation Option 1: Lower the Top Marginal Individual Income Tax Rate to 35 Percent | [Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/lower-the-top-marginal-individual-income-tax-rate-to-35/) | CY2027-2036 | +625.3 | +311.2 | 50.2% smaller |
| Tax Foundation Option 4: Raise the Top Marginal Individual Income Tax Rate to 50 Percent | [Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/raise-the-top-marginal-individual-income-tax-rate-to-50/) | CY2027-2036 | -1,603.8 | -2,023.0 | 26.1% larger |
| Tax Foundation Option 8: Raise the Top Tax Rate on Capital Gains and Dividends to 30 Percent | [Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/raise-the-top-tax-rate-on-capital-gains-and-dividends-to-30/) | CY2027-2036 | -362.5 | +6.4 | 101.8%, other sign |
<!-- end of blind tests -->

CBO's volume of December 2026 was a blind test of another kind. The rules were locked before CBO
published it, and the calculator ran once, on December 11, 2026, on every option it could express. Over
the 14 that repeat a design from an earlier volume the average gap was 16.8%, where 15% or less had been
predicted. Three surtaxes had been entered on taxable income, and CBO names adjusted gross income. With
that corrected it was 13.1%. The [Audit page](https://fiscal.lwilsesamson.com/audit#cbo-2027) keeps every
row as it was on that day.

### Credits paid to families

In each class of income the household file has the IRS's number of returns with a child credit, and of
workers without children who get the earned income credit. What the IRS paid out sets nothing in it, so
the two can be compared. The amounts were known when the file was made, so this is no blind test. The
credit of 2021 for workers without children comes out too high. One reason is that many more people had
unemployment pay in 2021 than in 2023, the year of the file's incomes, and that pay lowers this credit.
How much of the gap that explains is not known.

<!-- credits paid to families: written by scripts/build_current_evidence.py, not by hand -->
| Credit | IRS | Household file | Gap | Largest gap in a group |
|---|--:|--:|--:|---|
| The child credit of 2021 ([IRS, Statistics of Income, preliminary data for 2021, table 1](https://www.irs.gov/pub/irs-soi/soi-a-inpre-id2303.pdf)) | $211.8B | $216.0B | 2.0% larger | 5.8% larger (by income: $200,000 to $250,000) |
| The child credit of 2023 ([IRS, Statistics of Income, table 3.3 for 2023](https://www.irs.gov/statistics/soi-tax-stats-individual-statistical-tables-by-size-of-adjusted-gross-income)) | $119.0B | $122.6B | 3.1% larger | 6.5% larger (by how it is paid: Taken off the tax) |
| The earned income credit of 2023 ([IRS, Statistics of Income, table 2.5 for 2023, as printed in CRS R43805](https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html)) | $66.3B | $67.1B | 1.3% larger | 16.7% larger (by number of children: Three or more) |
| The earned income credit of 2021 for workers without children ([IRS data for 2021, as printed by the Tax Policy Center in September 2024, table 2A](https://taxpolicycenter.org/sites/default/files/2024-10/Final_2021_expanded_EITC_brief%20reformatted%2009052024.pdf)) | $12.4B | $14.7B | 18.0% larger | 49.2% larger (by age: 65 and over) |
<!-- end of credits paid to families -->

### Economic feedback

The view with economic feedback uses responses that CBO printed. CBO's own estimates for three laws, and
of one law's effect on work, set nothing in it. Each comparison but the last starts from CBO's figures
for the law and not from the calculator's, so it tests the feedback alone. The last one tests what goes
into the step on work: the change in tax rates that the calculator finds itself. The table names what goes in.

<!-- economic feedback: written by scripts/build_current_evidence.py, not by hand -->
| Law | What changes | CBO | Calculator |
|---|---|--:|--:|
| The 2025 tax and spending law, as the House passed it, 2025 to 2034 ([CBO, dynamic estimate of H.R. 1, June 2025](https://www.cbo.gov/system/files/2025-06/hr0001-dynamic-estimate.pdf)). Goes in: CBO's score of $2,416 billion and its change in hours | What the changed economy returns to the budget | +$85B | +$232B |
|  | Interest on the debt that is there anyway | +$441B | +$448B |
|  | Added to the deficit by both | +$356B | +$216B |
|  | Real GDP, average change | +0.50% | +0.43% |
|  | 10-year interest rate, average change | +0.14 points | +0.17 points |
| The 2017 tax law, 2018 to 2028 ([CBO, The Budget and Economic Outlook: 2018 to 2028, appendix B](https://www.cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-appendixb.pdf)). Goes in: CBO's yearly score, $1,843 billion in all, its potential output and its hours | What the changed economy returns to the budget | +$571B | +$365B |
|  | Interest, less what the smaller deficit saves | +$110B | +$222B |
|  | Added to the deficit by both | -$461B | -$143B |
|  | Real GDP, average change | +0.73% | +0.77% |
|  | 10-year interest rate, average change of the first five years | +0.22 points | +0.16 points |
| The spending caps of 2023, 2024 to 2033 ([CBO, How Caps on Discretionary Funding Would Affect the Economy, July 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf)). Goes in: CBO's yearly score, $3,194 billion of savings | What the changed economy returns to the budget | -$13B | -$52B |
|  | Interest, less what the smaller return costs | -$255B | -$472B |
|  | Added to the deficit by both | -$242B | -$420B |
|  | Real GDP in 2024 | -0.50% | -0.50% |
|  | Real GDP in 2033 | +0.20% | +0.15% |
| Work under the 2025 law, 2025 to 2034 ([CBO, working paper 2026-06, June 2026](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf)). Goes in: CBO's change in the federal income tax in 2026: 2.7 points less on one more dollar of pay and 2.0 points less on all income | Hours worked, average change | +0.56% | +0.60% |
| Tax on pay under the 2025 law, 2026 ([CBO, working paper 2026-06, June 2026](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf)). Goes in: the law before it and the law itself, on the returns behind the scores | Income tax on one more dollar of pay | -2.70 points | -3.27 points |
|  | Income tax over all income | -2.00 points | -2.33 points |
|  | Hours worked with these two, average change over 2025 to 2034 | +0.56% | +0.73% |
<!-- end of economic feedback -->

### Beside two open-source models

In July 2026 the Congressional Research Service ran eleven options through two open-source tax models
and set their answers side by side
([R49052](https://www.everycrsreport.com/reports/R49052.html), Table 2). Tax-Simulator belongs to the
Yale Budget Lab and Tax-Calculator to the Policy Simulation Library. The calculator can express five of
the eleven. How it would score them, which of its figures faces which model, a range for every gap and
its own answers were committed before the report's results were opened, except for the 39.6% top rate,
whose results had been read earlier
([plan and outcome](../planning/lanes/REVIEW_crs_cross_check.md)).

This is a comparison between models. Neither gives an official score, so these rows are not one of the
three kinds of check, they enter no average and no limit, and nothing in the calculator is set from
them.

The table is in billions of dollars over 2026 to 2035, and plus adds to the deficit. A gap is the
calculator's figure over the model's, less one. It takes the figure before responses, except where
Tax-Simulator has a response of its own: more sales of assets when their tax falls, and lower wages when
employers pay more payroll tax. Tax-Simulator counts fiscal years and Tax-Calculator calendar years.

<!-- two other models: written by scripts/build_current_evidence.py, not by hand -->
| Option | Tax-Simulator, fiscal years 2026 to 2035 | Calculator, same years | Gap | Tax-Calculator, calendar years 2026 to 2035 | Calculator, same years | Gap | The two models apart |
|---|--:|--:|--:|--:|--:|--:|--:|
| Raise the top rate from 37% to 39.6% | -459.4 | -489.0 (before) | +6.4% | -465.0 | -507.6 (before) | +9.2% | 1.2% |
| Lower all seven ordinary rates by 2 points | +2,893.7 | +2,900.2 (before) | +0.2% | +2,926.7 | +3,008.2 (before) | +2.8% | 1.1% |
| Lower the top rate on long-term gains and qualified dividends from 20% to 18% | +220.2 | +50.4 (after) | -77.1% | +122.3 | +219.3 (before) | +79.4% | 80.0% |
| Hold the SALT cap at $10,000 in 2026 to 2029 | -155.4 | -129.5 (before) | -16.7% | -163.9 | -129.5 (before) | -21.0% | 5.5% |
| Subject all earnings to the 12.4% Social Security tax | -2,402.4 | -2,005.1 (after) | -16.5% | -2,862.0 | -3,514.9 (before) | +22.8% | 19.1% |

Not scored:

- **Tax long-term gains and qualified dividends as ordinary income.** The calculator changes a gains rate by the same number of points in every bracket it reaches, and here the number differs by bracket.
- **Raise the deduction for business income (section 199A) from 20% to 25%.** The calculator has only CBO's amount for the deduction as it is.
- **Double the SALT cap for married couples and keep the cap of 2029.** The calculator's cap is one amount for single filers and couples.
- **Raise the income thresholds of the net investment income tax.** The calculator does not count that tax's base by threshold.
- **Extend the net investment income tax to active business income.** The calculator repeats CBO's published amount, so a comparison would test CBO.
- **Make the child and dependent care credit refundable.** The calculator does not model this credit.
<!-- end of the two other models -->

## The rules

1. **The figure is written down first.** For an option check, the amount, its source and its years go in
   with one commit, and the calculator first runs against them in a later one
   ([`preregistered.py`](../fiscal_model/validation/preregistered.py)). The documents were public
   before that. What the rule shows is that the figure did not change afterward. A new real-policy check
   has a plan with the gap it expects, committed before the first run.
2. **Nothing is tuned.** No rate, response or amount is set to reach a published score. A row is a test
   only when its amount is worked out from data or published inputs. If an amount turns out to be a copy
   of a published one, or to have been set from an existing figure, the row moves to "Tuned to match".
3. **A figure is published only if a document prints it for that policy.** The table, the page and the
   years are on file for each
   ([`benchmark_sources.py`](../fiscal_model/validation/benchmark_sources.py)). Where a search found
   none, the site says so and names the closest published figures.
4. **A wrong figure is corrected in the open.** The old amount, the new one and the reason stay on file
   ([`target_revisions.py`](../fiscal_model/validation/target_revisions.py)). The corrected figure goes
   in with one commit and is first compared in a later one.
5. **No row leaves because of its gap.** [Today's figures](#todays-figures) also give the average with
   the rows that left put back.
6. **A row runs on the ten years of its figure.** Two published tables open with a year in which little
   or nothing happens yet, and those rows start a year later.
7. **A row runs on the forecast of its figure's time.** The tables name the CBO projection of each row.
   The options of CBO's 2024 volume use the one behind that volume. Older ones take the part that
   matters to them from the projection of their own time: corporate receipts for the corporate options,
   wages, incomes and prices for the options on income tax rates, surtaxes and payroll taxes, and gains
   for those on the tax rates on capital gains. The carbon taxes take the emissions and energy prices
   that the Energy Information Administration had at the time, CBO's inflation, and the Joint Committee
   on Taxation's percentages for what other taxes lose. CBO's
   tables of incomes from those years are not on file, so an older income is the one of the 2024
   projection, times the growth of the economy that the older projection had since its last completed
   year, over the growth that the 2024 projection has since the same year
   ([`projections_by_date.py`](../fiscal_model/projections_by_date.py)). CBO's own scores give a check
   on that rule. One more point on every rate raises 1% of ordinary taxable income before anybody
   responds. The scores in the volumes of 2024, 2022 and 2020 are 12.4%, 12.9% and 13.1% below that
   amount once each takes the incomes of its own projection. CBO's options of 2022 and 2024 on employer
   health coverage take the cost of the exclusion, the premiums and the prices that CBO projected at the
   time. Two figures on capital gains leave no time to sell before
   the higher rate starts: CBO's of 2018 says so, and the Treasury's of 2021 is for a rate that starts on
   the day of the announcement. Their rows leave out the sales that people make a year early, which every
   other row and page counts.
8. **Where documents print a range, the row keeps it.** The amount it is compared with is chosen on the
   documents and never on the calculator's figure. The averages use the gap to that amount, and the
   table also says how far the calculator is from the nearer end of the range.
9. **Limits stop a change that makes the checks worse.** The workflow
   [`validation-dashboard.yml`](../.github/workflows/validation-dashboard.yml) runs
   `python scripts/cold_holdout.py --max-mean-error 10 --min-within-25pct 48` as a blocking step, then a
   limit for each kind of policy, and one for the policies with an amount left out. For the option
   checks, a limit on an average is at most a quarter above it, rounded up, and the one on the number
   within 25% is one below it. A limit is never loosened without the site's owner.

## Where the published figures come from

<!-- sources of the figures: written by scripts/build_current_evidence.py, not by hand -->
| The figure it is compared with | Comparisons |
|---|--:|
| A document prints it for this policy | 119 |
| A document prints it for a slightly different policy | 12 |
| Documents print several for this policy, and it is one of them | 4 |
| No document prints it, and it is an older reference amount | 6 |

For 34 of these 141 comparisons, the figure has been corrected since it was first entered.
<!-- end of sources of the figures -->

## How the option checks' average has changed

| 2026 | What changed | Cases | Average gap |
|------|--------------|------:|------------:|
| Sep 1 | Options from CBO's 2024 volume join the first few cases (PR #72) | 23 | 43.4% |
| Sep 1 | Parts of three enacted laws join, one case is withdrawn and one target corrected (#74, #75) | 25 | 52.6% |
| Sep 2 | Spending is paid out over several years, and the 2021 infrastructure law follows CBO's own schedule (#85, #88) | 25 | 34.4% |
| Sep 2 | Capital gains get a new base, a new response and a new estimate of gains at death (#95) | 25 | 31.3% |
| Sep 2 | CBO's option to tax employer health premiums joins (#100) | 26 | 31.0% |
| Sep 5 | The tax on gains at death leaves out what no such proposal taxes, one option is indexed and one target corrected (#105, #107, #108) | 26 | 18.0% |
| Sep 5 | New bases for the payroll, corporate and capital gains taxes (#113, #114, #116) | 26 | 15.9% |
| Sep 5 | The corporate base follows CBO's receipts (#121) | 26 | 15.2% |
| Sep 6 | Thresholds by filing status, estates by size, and one Treasury row on its own years (#126, #127, #132) | 26 | 15.0% |
| Sep 10 | Incomes grow to each year, and adjusted gross income is used where the source names it (#144, #146) | 26 | 14.7% |
| Sep 11 | A new count of the people who die each year (#151) | 26 | 14.5% |
| Sep 11 | The infrastructure law on its own ten years (#160) | 26 | 13.8% |
| Sep 11 | Four cases withdrawn because no document prints their target, and one target replaced (#162) | 22 | 11.3% |
| Sep 11 | The baseline reads CBO's own tables (#159) | 22 | 11.6% |
| Sep 11 | Tax brackets by year (#165) | 22 | 11.8% |
| Sep 11 | 22 options from CBO's 2018, 2020 and 2022 volumes join (#169) | 44 | 18.0% |
| Sep 13 | The older corporate options use the forecasts of their own years (#173) | 44 | 15.2% |
| Nov 5 | Incomes grow along CBO's own income path (#246) | 44 | 15.1% |
| Nov 17 | The corporate factor (#260) | 44 | 12.2% |
| Nov 25 | The response to a rate change depends on the bracket (#283) | 44 | 10.6% |
| Nov 26 | A capital gains rate change reaches only the brackets it names (#292) | 44 | 10.5% |
| Dec 22 | People and income above a threshold are counted separately, and Treasury's 39.6% top rate is scored on the law Treasury used (#397) | 44 | 11.5% |
| Dec 27 | Gains inside a surtax respond as on the capital gains pages, a surtax's threshold follows its source, and the House's 2021 surcharge joins (#434) | 45 | 12.7% |
| Dec 27 | Income-tax money counts in the fiscal year it arrives in, most people respond less to a rate change, the minimum tax takes its part back, and sales made a year early are taxed (#452) | 45 | 12.5% |
| Dec 28 | Two cases move to the years of their own figure, and the budget caps start from CBO's amount for each year (#454) | 45 | 11.8% |
| Dec 28 | 16 options from CBO's 2018, 2020 and 2022 volumes and the House's 2021 surcharge take the wages and incomes CBO projected at the time (#455) | 45 | 9.3% |
| Dec 28 | What a payroll tax costs in other taxes comes from the tax rates of the people who pay it, and employers owe half of four Medicare options (#456) | 45 | 8.3% |
| Dec 28 | The income that a change of rates falls on comes from CBO's own tax brackets (#458) | 45 | 7.9% |
| Dec 29 | Two designs of option 40 in CBO's volume of December 2026 join, scored before its amounts were opened (#478) | 47 | 8.6% |
| Dec 29 | Each kind of income above a surtax's threshold grows as CBO projects it (#482) | 47 | 8.5% |
| Dec 29 | Changes to the tax rates on gains run on the gains that CBO projects, and two rows leave out early sales as their figures do (#483) | 47 | 8.9% |
| Dec 31 | The tax returns behind surtaxes, gains and deductions have the incomes that CBO projects for each year (#486) | 47 | 8.9% |
| Jan 1, 2027 | Three designs of CBO's carbon tax of December 2024 join, because that tax now comes from emissions and energy prices (#490) | 50 | 8.8% |
| Jan 1 | Four designs of CBO's carbon tax from its volumes of 2018, 2020 and 2022 join, the three of 2024 take the percentages for other taxes of their time, and a carbon tax's money arrives as that of two taxes on coal (#492) | 54 | 8.7% |

Part of this is which cases are counted. The step from 26 cases to 22 changed targets and not one
score, and the steps to 44 and to 47 raised the average because the new cases were harder. Several
steps made single cases worse. [The record](../planning/VALIDATION_RECORD.md) tells each step in full until
December 28, 2026, and the [changelog](CHANGELOG.md) goes on from there.

## Running the checks

```bash
python scripts/cold_holdout.py                  # the option checks, row by row
python scripts/run_validation_dashboard.py      # every comparison by kind
python scripts/run_loo.py --donor-matrix        # one amount left out at a time
python scripts/distribution_tests.py            # "Who pays", group by group
python scripts/sealed_battery.py                # the blind tests
python scripts/build_current_evidence.py        # writes the tables of this document
python scripts/generate_validation_appendix.py --output appendix.md   # an appendix for a paper
```

To set a rate change of your own beside a published figure:

```python
from fiscal_model.validation.compare import quick_validate

# One more percentage point on every ordinary bracket, against CBO's Option 45
result = quick_validate(
    rate_change=0.01,
    income_threshold=0,
    expected_10yr=-1185.3,
    policy_name="One point on every bracket",
)

print(result.get_summary())
# One point on every bracket: Official $-1,185B vs Model $-1,360B (-14.8%) [Acceptable] ✓
```

`quick_validate` runs on CBO's newest projection. The option check on the same policy runs on the
projection that CBO used for it and comes much closer.

## The record

This document says what is true today. Its older text, with every step until December 28, 2026, is in
[planning/VALIDATION_RECORD.md](../planning/VALIDATION_RECORD.md). An earlier analysis of the largest
gaps is in [VALIDATION_NOTES.md](VALIDATION_NOTES.md). Each piece of work has its plan and its outcome in
[`planning/lanes/`](../planning/lanes/), and corrections of what the site said are on its
[Changes page](https://fiscal.lwilsesamson.com/changes).
