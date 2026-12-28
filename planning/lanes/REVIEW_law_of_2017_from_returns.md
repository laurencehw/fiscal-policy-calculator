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
