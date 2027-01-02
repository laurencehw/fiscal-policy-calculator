# The last two pages with one typed amount

Written on January 2, 2027, 06:38 UTC, before any code. Two numbers were known when I wrote it. I had multiplied the IRS's figure for
2023 by CBO's projection of profits, which gives $67 billion over fiscal 2026 to 2035, and I had read CBO's ten yearly amounts
for the premium credits, which add up to $349.8 billion.

## 1. What is wrong

**Ending the minimum tax on large companies** (`amt-repeal-corporate`, +$217.0 billion). The page carries $18.1 billion for
fiscal 2026, set so that ten years come to what the Joint Committee on Taxation expected in 2022. That estimate was for
2022 to 2031, and it was made before anybody had paid the tax. The IRS published its first tables last fall, for tax year 2023.
They show $5.3 billion, where the Joint Committee had $34.7 billion for fiscal 2023 and $34.3 billion for 2024.

**Bringing the larger premium credits back** (`aca-ptc-extend-enhanced`, +$365.7 billion). The page carries $30.5 billion for fiscal
2026, raised with the economy and set to reach CBO's $350 billion. CBO and the Joint Committee print an amount for every year. The
page is 30% above them in the first year and 4.5% above them over ten.

## 2. Sources

| What | Document | Opened |
|---|---|---|
| Ten yearly amounts for the larger credits | CBO and the Joint Committee, letter of September 18, 2025 (publication 61734), Table 1, p. 13 | yes |
| No law brought the credits back | Congressional Research Service, R44425, December 10, 2026 | through a helper |
| Minimum tax of 2023: $5,274,199 thousand on 5,933 returns | IRS, Publication 5108 (Rev. 9-2026), Form 4626, Part II, line 13, pp. 180 and 181 | through a helper, and to be opened before the figure goes in |
| Small companies reported the tax by mistake for 2023 | IRS notice of December 18, 2024 | through a helper |
| Ten yearly amounts of 2022 | Joint Committee on Taxation, JCX-18-22 | yes |
| The tax of 2023 was paid in fiscal 2024, because the IRS waived penalties | CBO, *The Budget and Economic Outlook: 2024 to 2034*, p. 30 | yes |
| 15 listed companies said in their reports for 2024 that they paid it, and the five that gave an amount paid $572 million | Belnap and Hoopes, Bloomberg Tax, March 17, 2026 | yes |
| One Treasury notice (2025-28) costs $10.3 billion over ten years | Joint Committee, in a Senate Finance fact sheet of February 9, 2026 | through a helper |
| Repeal costs $360.9 billion over 2027 to 2036 | Tax Foundation, Option 74, July 2026 | yes |

## 3. The larger premium credits

The page takes CBO and the Joint Committee's ten amounts as they are printed, one for each fiscal year. After 2035 they grow as CBO's
own projection of the credits does. That is a copy, and the page, the comparison and the methods say so.

Working the cost out would not test anything. Nine tenths of it goes to people who would sign up because of the larger credits
(publication 60437, Table 3). How many they are, what credit they would get and how many would leave an employer's plan are all
printed by CBO as parts of its score of this same policy.

The page gets one more limit: CBO assumed that the credits would not lapse. They ended on December 31, 2025, so a law passed now
would cost nothing in fiscal 2026.

## 4. The minimum tax on large companies

- **Start:** what the IRS counted for tax year 2023, all returns. The mistakes of small companies are in it.
- **Other years:** the tax stays the same share of companies' profits in CBO's projection (`corp_profits_adj`). This is an assumption.
- **Timing:** three quarters of a tax year's amount arrive in the same fiscal year, as on the page on bonus depreciation. Companies
  owe this tax in four installments, and three fall before October.
- **No response, and no credit.** What a company pays can be taken off its regular tax in later years. The IRS has no year with such a
  credit yet, so the page counts none and says that this makes the cost too large.
- **What pulls the other way:** the 2025 law lets companies write off research at once, which lowers their regular tax and brings
  more of them under the minimum tax. Treasury notices of 2025 and 2026 eased it again. I found no yearly estimate of either, so
  neither is counted, and the page says so.

I considered keeping the Joint Committee's yearly amounts. They are a score of the same policy and not an input, and the only year
with data contradicts them.

## 5. What I expect

| | Today | Expected |
|---|--:|--:|
| `aca-ptc-extend-enhanced` | +$365.7B | +$349.8B, and $465B to $480B with economic feedback ($493.3B today) |
| `amt-repeal-corporate` | +$217.0B | +$60B to +$75B, and $80B to $100B with economic feedback ($284.7B today) |
| Comparison `extend_enhanced_ptc` | 4.5% off, tuned | 0.1% off, a repeated published figure |
| Comparison `repeal_corporate_amt` | 2.0% off, tuned | 70% to 80% under the Joint Committee, a real-policy check |
| Real-policy checks | 26.3% over 77 | 26.7% to 27.1% over 78 |
| Tuned to match | 10.4% over 9 | 10.5% to 11.5% over 8 |

No other page moves. The shares on "Who pays" stay, because they don't depend on the amount. Build's starting packages don't hold
either page, and their cards stay unless the smaller cost brings one in.

The comparison with the Joint Committee gets worse, and it stays in the average. It sets what companies have paid beside what was
expected in 2022. Tax Foundation's figure is named on the page and joins no average, because I knew it before this plan.

## 6. Outcome for the larger premium credits (January 2, 2027)

The two pages get a pull request each, because the second one waits for the IRS's tables. This is the first.

| | Expected | Came out |
|---|--:|--:|
| `aca-ptc-extend-enhanced` | +$349.8B | +$349.8B |
| With economic feedback | +$465B to +$480B | +$467.4B |
| Comparison `extend_enhanced_ptc` | 0.1% off, a repeated published figure | 0.05% off, a repeated published figure |

- The first year is $23.4 billion and was $30.5 billion. Fiscal 2026 begins in October 2025, when the larger credits were still the law,
  so it holds nine months of the change.
- The tuned rows average 9.9% over 9 (10.4% before). Only this row moved, and it is a copy now, so the lower average says nothing about the
  calculator.
- The row still counts among the ones that left the real-policy checks, with the 4.5% it had on that day.
- No other page, comparison or label moved in the export. Build's starting packages and their cards are the same.
- I opened publication 60437 again for the share of the cost that goes to people who would sign up: $368.5 billion of $415 billion (Table 3,
  p. 10).
- `estimate_ptc_cost` had raised the first year of every change by 4% a year, also for ending the credits, which has an amount for each year.
  It adds up the years now. Nothing on the site uses it.

## 7. Before the code for the minimum tax (January 2, 2027, 12:02 UTC)

The owner allowed five IRS files for tax year 2023, and I read them. Nothing is scored yet. What they add to section 4:

- **The IRS prints the tax twice.** Table 11 of the *Corporation Income Tax Returns Complete Report* and Schedule J in Publication 5108
  (p. 17) have $5,387,400 thousand on 6,738 returns. Part II of Form 4626 (pp. 180 and 181) has $5,274,199 thousand on 5,933 returns.
  The first is the tax as it stands in what companies owed. The second is the same line on the forms they attached, and some attached
  none. I take the first. It is 2.1% higher, which adds about $1.4 billion over ten years.
- **A file of its own.** The table for 2019 to 2022 that the corporate rate pages read stays as it is. Its newest year sets their
  credit factor, and a rule says that the factor is not reset (`REVIEW_corporate_receipts.md`).
- **Calendar years.** CBO's profits are for fiscal years. A tax year takes three quarters of its own fiscal year and a quarter of the next.
- **The comparison** covers fiscal 2022 to 2031 and runs on the projection that all comparisons use. The tax began with 2023, so 2022
  has nothing.
- **A check on "the same share of profits".** Companies that print an amount in their annual reports paid $1.09 billion for 2023,
  $1.14 billion for 2024 and $0.97 billion for 2025 (Ethington, Hoopes and Thornock, Tax Policy Network, July 13, 2026). Nine, nine and
  seven companies are in these sums, so they say little about the level. They don't show a rise. CBO's profits grow 12% between the
  same years. This sets no input.
- **No official projection.** I looked for one in CBO's outlook of February 2026, as far as I could read it, in its report of August 2026
  on revenue projections, in its report of December 2026 on accuracy, and in the budget's chapter on receipts of April 2026. None prints
  what this tax is expected to bring in.

The ranges in section 5 stay as they are.

## 8. Outcome for the minimum tax (January 2, 2027)

| | Expected | Came out |
|---|--:|--:|
| `amt-repeal-corporate` | +$60B to +$75B | +$66.3B |
| With economic feedback | +$80B to +$100B | +$86.9B |
| Comparison `repeal_corporate_amt` | 70% to 80% under the Joint Committee | 75.7% under, a real-policy check |
| Real-policy checks | 26.7% to 27.1% over 78 | 26.4% over 79 |
| Tuned to match | 10.5% to 11.5% over 8 | 10.9% over 8 |

- **The real-policy average is below the range** because it started lower. Two rows had moved and one had joined since I wrote the
  range, and it stood at 25.8% over 78 before this change. This row adds 0.6 points, as expected.
- **Section 7 says that there is no official projection, and that is wrong.** The Treasury printed one on September 12, 2024: about
  $250 billion over 2025 to 2034 and $20 billion in 2025, from about 100 companies (press release JY2574). A plan of September 2026
  had already named it (`R5_h3b_corporate.md`). I found it after the first run. It is a score of the tax, made before these returns had
  been counted, so it sets nothing. The page and the methods name it. What section 7 says of the four reports it lists holds.
- **"Owed" became "reported".** I opened the IRS's page on small companies. It says that some of them reported the tax for 2023 although
  they may not owe it, and that the amount stands on the line that Table 11 adds up. So part of the $5.4 billion may be refunded. No
  document found says how much.
- **The typed amount was the last one on a page.** No page rests on a single typed-in yearly amount any more. Four older comparisons
  still do: `repeal_individual_amt`, `biden_ctc_2021`, `cap_employer_health` and `eliminate_step_up`.
- Companies' profits joined the table of CBO's forecast (`scripts/fetch_cbo_baseline.py`), from the same file as before. No other
  line of the table moved.
