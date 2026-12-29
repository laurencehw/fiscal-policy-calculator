# The 2017 tax law, worked out from tax returns

Written on December 28, 2026, before any score was run. Second item of [`planning/ROADMAP.md`](../ROADMAP.md).
It starts from the branch of pull request 461.

## 1. What is wrong today

The pages on extending the 2017 tax law repeat amounts that CBO and the Joint Committee on Taxation published
in May 2024. So the calculator has no estimate of its own for the largest tax law of the last decade, and ten
comparisons on it test nothing: three for the 2017 law, two for its estate tax exemption and five lines of the
2025 law that made it permanent.

The amounts also cannot follow anything. They stay as they are on another projection of incomes, for another
set of years, or when only some parts of the law are extended.

The roadmap names two obstacles, and both belong to the household file: too little business income and no
deduction for it. The tax returns that price the deduction for state and local taxes
(`fiscal_model/salt_itemizers.py`) have neither problem. They are the IRS's returns of 2023 in 15 income classes
and 4 filing statuses, with the deduction for business income of each class. They already know the older law's
brackets, exemptions, limit on itemized deductions and minimum tax.

## 2. The sources

**What goes into the calculation**

- **The older law as it would have returned in 2026:** CBO's table of tax parameters with the projections of
  February 2024 and January 2025, both on file.
- **Returns:** the IRS's tables for 2023, as fitted in `salt_itemizer_fit_2023.csv`.
- **Incomes:** CBO's detailed income tax projections of June 2024 and January 2025, both on file.
- **Children and other dependents by income:** the household file, and CBO's number of children by year.
- **Work costs and other small deductions that the 2017 law ended:** the IRS's table for 2017 by income class
  (`soi_2017_state_itemizers.csv`), the last year that has them.
- **When the money arrives:** the Joint Committee's table for the 2017 law (JCX-67-17). I add its line for the
  deduction for business income: 53.6 and 53.2 in fiscal 2024 and 2025, and 24.2 in 2026.
- **The estate tax:** `estate_receipts.py`, on CBO's receipts and the Tax Policy Center's counts of estates.

**What the result is compared with.** I had read all of these before I wrote this plan, so none is a blind test.

| published estimate | years | individual | estate | both |
|---|---|--:|--:|--:|
| [CBO and the Joint Committee](https://www.cbo.gov/publication/60114), May 2024 | FY2025–34 | 3,256 | 167 | 3,423 |
| [Penn Wharton](https://budgetmodel.wharton.upenn.edu/p/2024-05-22-tcja-extenders/), May 2024 | 2025–34 | 3,245 | 143 | 3,388 |
| [Tax Foundation](https://taxfoundation.org/research/all/federal/tax-cuts-and-jobs-act-tcja-permanent-analysis/), February 2025 | 2025–34 | 3,618 | 240 | 3,858 |
| [Treasury](https://home.treasury.gov/system/files/131/The-Cost-and-Distribution-of-Extending-Expiring-Provisions-of-TCJA-01102025.pdf), January 2025 | FY2026–35 | 3,931 | 223 | 4,154 |

CBO's estimate by part is in [CRS report R48286](https://www.everycrsreport.com/reports/R48286.html), and the 2025
law by part in the Joint Committee's [JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/). Both are on file.

**The order of the parts.** What a part costs depends on the parts that are counted before it. CRS says so and does
not name the order. [Yale's Budget Lab](https://budgetlab.yale.edu/research/full-extension-conventional-revenue-score)
lists the parts in the same order as CRS, says that the order is CBO's, and counts each part on top of the ones
above it. So I take CRS's rows as the order.

## 3. The method

1. **Two laws on the same returns.** For each tax year the income tax is worked out on the older law and then once
   more after each part of the 2017 law. The order is CBO's: tax rates, child credit, minimum tax, standard deduction,
   itemized deductions, personal exemptions, business income. A part costs the difference between two steps.
   An extension of only some parts has a stack of its own.
2. **Every return pays the higher of the regular tax and the minimum tax,** after the larger deduction.
3. **Incomes.** Capital gains and dividends grow with CBO's projection of them, and all other income with the rest of
   CBO's adjusted gross income. The number of returns grows with CBO's count. Together they give CBO's total for each year.
4. **Families.** Each income class and filing status has the household file's shares of returns with no, one, two and
   three or more children, and its number of other dependents. Children follow CBO's population. A return that
   somebody else claims has no exemption of its own.
5. **Itemized deductions.** Under the older law state and local taxes count in full, and itemizers deduct work costs and
   the like as a share of income, as in their class in 2017. Neither counts for the minimum tax. The older law's
   limit takes back 3% of the income above its line.
6. **The child credit** is $1,000 on the older law and $2,000 on the 2017 law, with $500 for another dependent, each
   with its own income limits and refund rule. It is taken off the tax that is left at that step.
7. **Responses.** The lower rates have the response of the pages about rates: 0.25 in the top bracket and 0.03 below
   it. No other part has one.
8. **Timing.** Rates, the standard deduction and the exemptions arrive as withheld tax, the others as in the Joint
   Committee's table.
9. **The estate exemption** comes from `estate_receipts.py`: twice the older law's exemption, at the same rate.
10. **The projection.** The pages run on January 2025, the last projection with the older law in it, for fiscal
    2026 to 2035. CBO's comparisons run on February 2024, and the lines of the 2025 law on January 2025.
11. **The 2025 law's lines** are worked out with the 2025 law's own amounts, in the Joint Committee's order: rates,
    standard deduction, personal exemptions with the new deduction for older people, child credit, business income.
    The estate line has the $15 million exemption.

**Left out, and named on the page:** the limit on losses of business owners, the lower limit on mortgages, the rules for
casualty losses, moving costs and gifts, and people who turn wages or company profits into business income. CBO's
total has $31.5B beyond the parts that CRS lists. Returns below $15,000 of income are left out too, as on the SALT pages.

If a year takes too long to work out on a visit, a script writes the parts by year to a file, and a test works one year
out again.

## 4. What stays

- `ctc-extension` and `amt-extend-tcja-relief` keep their own methods. Each extends one part alone, and the minimum tax
  needs the number of people who pay it under the older law, on which these returns are weak (section 6). The two
  comparisons for the minimum tax stay too.
- No rate, response or amount is set from a published score.
- CBO's rows, CRS's rows and Penn Wharton's cost of the SALT cap stay on file as figures to compare with. The
  calculation stops reading them.

## 5. What I expect

Billions of dollars over ten years. A plus adds to the deficit.

| page, FY2026–35 | now | expected |
|---|--:|--:|
| `tcja-full-extension` | +3,893.4 | +3,500 to +4,250 |
| `tcja-extension-no-salt-cap` | +5,119.3 | +4,600 to +5,550 |
| `tcja-rates-only` | +2,453.6 | +2,350 to +2,900 |
| `estate-extend-tcja` | +167.0 | +110 to +150 |

With economic feedback each total moves with its score. No other page moves.

| comparison | published | now | expected |
|---|--:|--:|--:|
| `tcja_full_extension` | 3,423.0 | 0.2% under, copied | 12% under to 5% over |
| `tcja_no_salt_cap` | 5,100.0 | 0.4% over, copied | 10% under to 9% over |
| `tcja_rates_only` | 2,158.7 | 0.2% under, copied | 5% under to 15% over |
| `extend_tcja_exemption` | 167.0 | equal, copied | 35% to 12% under |
| `pl119_21_rate_extension` | 2,193.4 | 1.8% under, copied | 5% under to 15% over |
| `pl119_21_standard_deduction` | 1,424.7 | 12.3% under, copied | 15% under to 10% over |
| `pl119_21_personal_exemption_termination` | −1,807.1 | 5.1% smaller, copied | 12% smaller to 12% larger |
| `pl119_21_child_tax_credit` | 816.8 | 10.2% under, copied | 15% under to 8% over |
| `pl119_21_qbi_199a` | 736.5 | 7.3% under, copied | 12% under to 10% over |
| `pl119_21_estate_gift_exemption` | 211.7 | 22.1% under, copied | 41% to 22% under |

By part, beside CRS's figures for FY2025–34: rates 2,050 to 2,480 (2,158.7), child credit 620 to 800 (735.3), minimum tax
950 to 1,400 (1,357.1), standard deduction 1,100 to 1,350 (1,251.0), itemized deductions −900 to −1,250 (−1,244.3),
exemptions −1,550 to −1,850 (−1,717.5), business income 620 to 760 (684.2).

**How the ranges came about.** I multiplied CBO's income in each bracket by the change of its rate, took off what the
minimum tax takes back, and looked at how much smaller this method's itemized deductions and minimum tax were than CBO's
in [`REVIEW_salt_method.md`](REVIEW_salt_method.md). The estate module already says that its counts give less than CBO.

**The averages.** The ten rows stop being tuned rows and become real-policy checks, 61 of them now and 71 then. If
they land in the middle of these ranges, the average gap of the real-policy checks goes from 31.0% to about 28%, and the
change will say that rows joined. The tuned ones go from 22 to 12.

## 6. What would show that the method is wrong

CBO prints its whole calculation of the income tax for 2025, on the 2017 law, and for 2026, on the older one. These are
levels of a tax, not scores of a proposal, and I check them first:

- Taxable income or the tax before credits is more than 5% off CBO's in either year.
- The personal exemptions of 2026 are more than 5% off CBO's $1,606B.
- The number of itemizers in 2026 is more than a tenth off CBO's 57.8 million.
- The child credit is more than a tenth off CBO's $126.6B in 2025 or $45.2B in 2026.
- The minimum tax of 2026 is known to be too small: $50B, where CBO has $83B. If the work costs that are added here do
  not bring it within a quarter, the page says that the part for the minimum tax is weak.

A miss is reported. Nothing is scaled to these figures unless a section below says so before the first score.

## 7. Details settled before the first score (December 28, 2026)

I wrote the calculation of the two laws and ran only the checks of section 6. No part of the law and no page has been
scored yet.

**The levels.** Billions of dollars for calendar years, and millions of returns. The method leaves out returns below
$15,000. The rows for the exemptions and the child credit add what the household file has for them ($131B and $2B).

| | here | CBO, February 2024 | gap | here | CBO, January 2025 | gap |
|---|--:|--:|--:|--:|--:|--:|
| 2025, on the 2017 law: taxable income | 13,611 | 13,507 | +0.8% | 13,929 | 13,866 | +0.5% |
| tax before credits | 2,578 | 2,589 | −0.4% | 2,650 | 2,656 | −0.2% |
| child credit | 115 | 127 | −9% | 116 | 119 | −3% |
| minimum tax | 0.0 | 6.7 | | 0.0 | 5.5 | |
| 2026, on the older law: taxable income | 13,436 | 13,247 | +1.4% | 13,839 | 13,797 | +0.3% |
| tax before credits | 2,897 | 2,892 | +0.2% | 3,005 | 3,016 | −0.4% |
| personal exemptions | 1,495 | 1,606 | −6.9% | 1,494 | 1,565 | −4.5% |
| returns that itemize | 59.2 | 57.8 | +2% | 61.1 | 56.2 | +9% |
| child credit | 36 | 45 | −20% | 36 | 41 | −14% |
| minimum tax | 59 | 83 | −29% | 62 | 76 | −18% |

**Three of them miss the limits of section 6,** which name the February 2024 figures.

- *Exemptions, 6.9% against a limit of 5%.* CBO's 2024 projection had 168.4 million returns for 2023, and the IRS
  counted 160.6 million. Its January 2025 projection had 164.6 million, and against that one the gap is 4.5%. I also set
  the people on a return beside the IRS's own count, which the plan did not name: the IRS's
  [state table for 2022](https://www.irs.gov/pub/irs-soi/22in55cmcsv.csv) has the number of individuals by income class
  (column N2). From $25,000 up, every class here is within 2.3% of it.
- *The older child credit, 20% against a limit of a tenth.* The IRS's table 3.3 for 2023 has $115.1B of child credits on
  returns above $15,000, and the method gives $114.6B for that year. So the number of children is about right. Where they
  are is not: below $25,000 the method has $6.8B where the IRS has $9.7B, and between $75,000 and $200,000 it has $48.9B
  where the IRS has $44.4B. The older credit is worth nothing on most returns above $110,000, so it feels this most. With
  the IRS's amounts by class the older credit would be $2.3B larger, and the gap 9% on the newer projection. What a part
  costs is the difference between two credits, and that is $80B here against $78B in CBO's newer tables.
- *The minimum tax, 29% against a limit of a quarter.* The method has only the state and local taxes, the work costs and
  the exemptions that the minimum tax adds back, and no other item. The page will say that this part is weak.

**I scale nothing.** Children could be moved between classes to give the IRS's credits, but among heads of household
with $15,000 to $20,000 more than all of them would need a child. This is a finding for the household file.

**Details of the method that the plan left open:**

1. *Who responds to the rates.* Only returns that pay the regular tax both before and after the rates change. The older
   minimum tax is still in place at that step, and its own rate does not change.
2. *The child credit.* A return's income stands in for its earnings in the rule on refunds. Couples who file separately
   have no children here.
3. *When the business deduction arrives.* The Joint Committee's table of 2017
   ([JCX-67-17](https://www.jct.gov/getattachment/2f1d880c-ca26-429d-9044-63ac084d07cd/x-67-17-5053.pdf), row B.1) gives
   54% in the year itself, worked out like the other rows.
4. *The 2025 law's first year.* Its standard deduction, child credit and deduction for older people start with 2025. It
   passed in July and the withholding tables for 2025 stayed as they were, so all of that year's money arrives in fiscal
   2026.
5. *Older people.* For the 2025 law's lines the returns are split by age, as on the pages about the standard deduction,
   and their deduction is part of the line for the exemptions, as in the Joint Committee's table.
6. *Part of the law.* A policy that extends some parts stacks only those, in the same order.
7. *CBO's other $31.5B.* No row stands for it any more. The comparison with CBO's total will say that CBO's figure covers
   more.

## 8. The first run, and one change for the 2025 law's lines (December 28, 2026)

**The parts beside CRS's table.** Billions of dollars over fiscal 2025 to 2034, on CBO's 2024 projection. Plus is a cost.

| | here | CRS R48286 | gap | range of section 5 |
|---|--:|--:|--:|---|
| rates | 1,945 | 2,159 | −10% | 2,050 to 2,480: missed |
| child credit | 652 | 735 | −11% | 620 to 800 |
| minimum tax | 1,326 | 1,357 | −2% | 950 to 1,400 |
| standard deduction | 1,011 | 1,251 | −19% | 1,100 to 1,350: missed |
| limits on itemized deductions | −1,024 | −1,244 | −18% | −900 to −1,250 |
| end of the exemptions | −1,857 | −1,718 | 8% larger | −1,550 to −1,850: missed by 7 |
| business income | 700 | 684 | +2% | 620 to 760 |
| **the seven together** | **2,753** | **3,225** | **−15%** | |

With 110 to 150 for the estate tax the whole law comes to about 2,880, some 16% under CBO's 3,423. The plan's range ended
at 12% under. The page's ten years (2026 to 2035, on the 2025 projection) come to about 3,330 with the estate tax, below
the 3,500 to 4,250 I expected. Without the cap on state and local taxes they come to about 4,670, and the rates alone to
2,297. Those two were expected at 4,600 to 5,550 and at 2,350 to 2,900.

**Why the whole law comes out lower.** I looked for an error and found none.

- *CBO's own tables of the two laws point to the smaller figure.* Its tax less all credits, refunds included, is $2,333B
  in 2025 and $2,717B in 2026 (June 2024 file). Take out a year of growth, 4% to 4.5%, and the end of the law is worth
  $280B to $290B for 2026. The method gives $313B. The path that CBO published with the Joint Committee's estimate has
  $355B for fiscal 2028, where the method has $306B. This is my own subtraction, and CBO does not print it.
- *Yale's Budget Lab gets the same total.* It counts the parts in the same order on its own returns. For fiscal 2028 to
  2032 its seven parts add up to $1,585B and mine to $1,615B, 2% more, and every single year is within 3%. By part the
  differences are −6% (rates), −13% (child credit), +5% (minimum tax), −12% (standard deduction), −12% (itemized
  deductions), −5% (exemptions) and +18% (business income).

So two calculations on returns agree with each other and with CBO's tables of both laws, and the Joint Committee's
estimate is about 15% above them. I found no document that explains the difference.

**Why the standard deduction comes out lower still.** Two reasons can be measured, and neither changes the method.

- CBO counts 5% more returns for 2023 than the IRS did (168.4 against 160.6 million). With as many here, and the same
  income, this part would be 6% larger. The seven parts together would not move ($312.9B against $312.8B for 2026).
- Returns below $15,000 are left out. In the household file the larger deduction saves them $1.4B in 2026 and $2.8B in
  2034, about 2% of this part. Most of it goes to people who are on somebody else's return.

**The 2025 law's lines.** On the 2025 projection, fiscal 2025 to 2034, in the order of the Joint Committee's table:

| | here | JCX-35-25 | gap | range of section 5 |
|---|--:|--:|--:|---|
| rates | 2,098 | 2,193 | −4% | 5% under to 15% over |
| standard deduction | 900 | 1,425 | −37% | 15% under to 10% over: missed |
| end of the exemptions | −1,352 | −1,807 | 25% smaller | 12% smaller to 12% larger: missed |
| child credit | 827 | 817 | +1% | 15% under to 8% over |
| business income | 743 | 737 | +1% | 12% under to 10% over |

The table lists the larger exemption from the minimum tax seventh, after these five. I took the list for the order of the
estimates. With the older minimum tax still in place, a larger deduction saves many families nothing, and the end of
the exemptions costs them nothing: at this point the minimum tax takes a fifth off the first line and a quarter off the
second.

**The Joint Committee's own figures say that its lines were not estimated that way.** Two of its estimates have the same
parts. In the one of May 2024 the minimum tax comes first: CRS writes that it was scored before these provisions, while
in the 2017 table it was scored after them. Over fiscal 2030 to 2034, when both laws are fully in place:

| billions of dollars | May 2024 (CRS R48286) | JCX-35-25 | ratio |
|---|--:|--:|--:|
| standard deduction | 779 | 875 | 1.12 |
| end of the exemptions | 1,049 | 1,156 | 1.10 |
| minimum tax | 891 | 861 | 0.97 |

The 2025 law raises the standard deduction 1.13 times as far above the older one as the 2017 law did. So its line is what
the 2024 estimate would be with the larger amounts, and an older minimum tax in the way would have made it smaller than
the 2024 one. The line for the minimum tax is as large as when it was scored first, a little less because the 2025 law
takes the exemption away faster.

**The change.** For the 2025 law's lines the larger exemption from the minimum tax now comes second, right after the
rates, as in the estimate of 2024. The other parts keep the table's order. This is an inference from the published
figures, because the table does not say how its lines were stacked, and the pages will say so. I looked for it because of
the gaps, and I had already seen one year both ways (for 2026 the deduction is worth $93B with the older minimum tax in
place and $119B without it, and the exemptions $131B and $170B). So the second run is no blind test. The minimum tax's
own line stays on the calculator's page for it, as section 4 says.

I expect the standard deduction 15% to 22% under the Joint Committee's figure and the exemptions from 6% smaller to 2%
larger. The other three lines should move by less than 2%. Nothing else in this section changes the method, and the
misses above stand.

## 9. Outcome (December 28, 2026)

**The pages**, fiscal 2026 to 2035:

| page | before | expected | result | |
|---|--:|--:|--:|---|
| `tcja-full-extension` | +3,893.4 | +3,500 to +4,250 | **+3,350.4** | below the range |
| `tcja-extension-no-salt-cap` | +5,119.3 | +4,600 to +5,550 | **+4,692.4** | inside |
| `tcja-rates-only` | +2,453.6 | +2,350 to +2,900 | **+2,294.8** | below the range |
| `estate-extend-tcja` | +167.0 | +110 to +150 | **+158.3** | above the range |

With economic feedback they read 4,259.2, 6,005.3, 2,770.9 and 203.0. No other page moved.

**The comparisons**, each on the years of its published figure:

| comparison | published | expected | result | gap | |
|---|--:|--:|--:|--:|---|
| `tcja_full_extension` | 3,423.0 | 12% under to 5% over | 2,879.7 | 15.9% under | below the range |
| `tcja_no_salt_cap` | 5,100.0 | 10% under to 9% over | 4,691.9 | 8.0% under | inside |
| `tcja_rates_only` | 2,158.7 | 5% under to 15% over | 1,943.6 | 10.0% under | below the range |
| `extend_tcja_exemption` | 167.0 | 35% to 12% under | 129.7 | 22.3% under | inside |
| `pl119_21_rate_extension` | 2,193.4 | 5% under to 15% over | 2,096.8 | 4.4% under | inside |
| `pl119_21_standard_deduction` | 1,424.7 | 15% under to 10% over | 1,173.1 | 17.7% under | below the range |
| `pl119_21_personal_exemption_termination` | −1,807.1 | 12% smaller to 12% larger | −1,759.7 | 2.6% smaller | inside |
| `pl119_21_child_tax_credit` | 816.8 | 15% under to 8% over | 827.2 | 1.3% over | inside |
| `pl119_21_qbi_199a` | 736.5 | 12% under to 10% over | 715.5 | 2.9% under | inside |
| `pl119_21_estate_gift_exemption` | 211.7 | 41% to 22% under | 146.2 | 30.9% under | inside |

By part, beside CRS's figures for fiscal 2025 to 2034, four of the seven landed inside their ranges: the child credit
(651.8), the minimum tax (1,325.4), the itemized deductions (−1,023.5) and business income (699.9). The rates (1,943.6)
and the standard deduction (1,009.3) came out below theirs, and the end of the exemptions (−1,856.4) is $6B larger than
its range.

**Why the misses.** The whole law, its rates and the standard deduction are the lower amounts that section 8 looks into
without finding an error. The estate page is above its range because I scaled the range of its comparison. The comparison
ends in 2034 and has eight years of receipts, and the page has nine.

**The second run**, for the 2025 law's lines. The standard deduction and the exemptions are inside the ranges of section
8. The deduction for business income moved by 3.7%, where I had expected less than 2%, because the deductions before it
in the new order leave it less income that is taxed.

**What the plan did not have.**

- Three of the Joint Committee's lines have money in fiscal 2025 (JCX-35-25, p. 1): $7.5B for the standard deduction,
  $9.3B for the exemptions, where the new deduction for older people is, and $7.0B for business income. The method counts
  none before October 2025, because withholding stayed as it was until January 2026.
- Some windows reach past the last year of CBO's projection. Each part then keeps its average growth over the last three
  years.
- "Who pays" on the page without the SALT cap puts two published tables together. Weighed by the money of the first fiscal
  year, the cap had 65% of the weight of the rest, because the parts of the law arrive at different speeds. It is weighed
  by what each costs for one year of incomes now, which gives 36%. A test of the table's total found this.
- The share for the deduction for business income, 54% in the first fiscal year, leaves out $1.9B that the Joint
  Committee's table has two years later.
- The rehearsal of CBO's next projection stopped at the new table of parts. The two documents on the Keep Your Pay Act
  name no projection, because their years are the page's today, and in the rehearsal the page had moved on a year. A
  document names its projection and the year in which the policy begins now, or it gets no column of the calculator's
  own. The rehearsal showed an older fault too: the page on ending 100% bonus depreciation would have lost its view with
  economic feedback, because the next tables begin in 2024 and that view reads the GDP of 2023. Both are fixed.

**The averages.** The real-policy checks read 28.3% over 71, where they read 31.0% over 61, and none of the 61 moved. The
tuned ones read 10.5% over 12, where they read 8.5% over 22. Of the 18 policies with an amount left out, the estate
exemption went from 19.2% over to 22.3% under, and four typed-in amounts are left.

**What is still open.**

- Why the official estimate is 19% above this one, when CBO's own tables of both laws point to the smaller figure.
- The older minimum tax comes to $62B for 2026 where CBO projects $76B.
- The comparison `extend_tcja_amt` still prices the relief from the minimum tax alone, and CBO counted it inside the whole
  law. This module could price it there. That is a change of its own.
- The household file has too few children in returns below $25,000 of income and too many between $75,000 and $200,000.

**Correction (December 28, 2026, later the same day).** Section 8 says that the method gives $313B for 2026. That sum
added the response to the lower rates, which makes them cost less, where it should have taken it off. The method gives
$294B, and $303B before people respond. CBO's own tables point to $280B to $290B. No score, comparison or page used the
wrong sum. It was found while the children in the household file were matched to tax returns
([plan](REVIEW_children_on_returns.md)).
