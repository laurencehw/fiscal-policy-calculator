# Roadmap

This is the one list of what comes next for the Fiscal Policy Calculator, last reviewed on December 27,
2026. The other documents in this folder are records of finished work. What has changed is in the
[changelog](../docs/CHANGELOG.md), today's accuracy figures are in the
[README](../README.md#how-close-the-estimates-come), and open pull requests are on GitHub.

## Next, in this order

Each item is one pull request. One that can move a score starts with a plan in [`lanes/`](lanes/) that
is committed before anything is computed. [CLAUDE.md](../CLAUDE.md) has the rules.

**In hand: pages on proposals the new Congress may debate**, one pull request each. The Millionaires
Surtax Act is the first ([plan](lanes/REVIEW_congress_surtax.md)), and the Working Americans' Tax Cut
Act the second, with no income tax on the first $46,000 and a surtax to pay for it
([plan](lanes/REVIEW_congress_exemption.md)). The third is the American Family Act's monthly child credit
([plan](lanes/REVIEW_congress_child_credit.md)), and the fourth the Keep Your Pay Act, with a larger
standard deduction, that child credit, a wider EITC and higher top rates
([plan](lanes/REVIEW_congress_keep_your_pay.md)). The fifth is an end to permanent bonus depreciation
([plan](lanes/REVIEW_congress_bonus_depreciation.md)), and the sixth a 4% tax on stock buybacks
([plan](lanes/REVIEW_congress_buyback_tax.md)). The calculator's own answer is written down before
anybody else's is opened.

1. **When income-tax money arrives, and how much ordinary earners respond.** Two faults, in one plan,
   because each hides the other. A score counts a whole tax year in the fiscal year of the same number.
   CBO and Penn Wharton book part of it in the next one, which makes the calculator's ten-year totals 7%
   to 10% larger where it was measured ([SALT](lanes/REVIEW_salt_method.md)). And the response of wages
   takes 8.6% off a one-point rise in every rate, where the Joint Committee's own example of 2015
   implies 1% to 3%. Section 11 of the [surtax plan](lanes/REVIEW_congress_surtax.md) has the documents
   for both. A score that the calculator is compared with cannot be the source of either. Timing is also
   most of the distance to Penn Wharton on the Keep Your Pay Act
   ([plan](lanes/REVIEW_congress_keep_your_pay.md), section 11).
2. **The household file.** It has 77.7 million itemizers where CBO counts 15.3 million, and its incomes
   are for 2023. Families that file no return, people who earn more than the Social Security cap and
   business income are thin or missing. With these repaired, the parts of the 2017 law could be priced
   from households, and the four "Who pays" checks run again. CBO publishes its own tax-filing units
   (`US-CBO/CPS-tax-filing-units` on GitHub), which may help. The file also has too little of today's
   child credit below $50,000 of income and too much above $100,000, which is most of the gap on the
   American Family Act's page ([plan](lanes/REVIEW_congress_child_credit.md), section 8). The Working
   Americans' Tax Cut Act keeps the survey's number of children per return in every year. With CBO's
   falling number its cost would be about 1% lower.
3. **Comparisons on the years of their published figure.** Seventeen still run on other years
   (`tests/test_comparison_years.py`). Two of them, on capital gains, also use a typed-in $100 billion
   of gains a year.
4. **The carbon tax.** Both pages repeat one amount in all ten years, and its response was set by hand
   to give a round total. The amount should come from emissions data instead, and the clean-energy
   credits typed into `climate.py` need a source.
5. **Income above a threshold.** Returns are chosen by adjusted gross income, and the threshold is then
   taken from taxable income. That is worth 3% to 5% of a score up to $1 million, and 15% at $5
   million. A statutory bracket is also divided by the growth of the country's income where the growth
   of income per return is what counts, which puts it 9% too low by 2035. Surtaxes have that right.
6. **The view with economic feedback.** The tax rate on extra output (25%), the interest rate (4%) and
   the size of the economy ($28 trillion) in `models/macro_adapter_frbus.py` have no source, and there
   is no long-run effect of borrowing and work together. CBO's estimate that each dollar borrowed takes
   33 cents of private investment is a start
   ([CBO, 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), p. 9).
7. **The older library engine.** Remove `EconomicModel`, `score_policy(dynamic=True)` and
   `policy_to_scenario`, which books a spending change as receipts. No page uses them.
8. **Shorter documents.** `docs/VALIDATION.md` and `docs/METHODOLOGY.md` are each over 200 KB, because
   they mix today's method with the record of how it got there. The record can move out, as it did
   from `CLAUDE.md` and the README.

## On a date

- **January 1, 2027.** The tariff on upholstered furniture is set to rise to 30% and the one on kitchen
  cabinets to 50%. The scores already count that. If the President delays it again,
  `data_files/trade/tariffs_in_force.csv` changes, and so do the five live tariff pages.
- **January 3, 2027.** The 119th Congress ends. The Bill tracker marks its open bills as expired by
  itself. Bills of the new Congress join the list one at a time, after someone has opened CBO's
  estimate for each.
- **Early in 2027.** CBO publishes its projections for 2027 to 2037. The steps are in
  [`docs/BASELINE_ROLLOVER.md`](../docs/BASELINE_ROLLOVER.md). Run `scripts/rehearse_new_edition.py`
  again in the weeks before.

## Waiting for the owner

- **A DOI.** Switch the repository on in Zenodo and publish a release. The steps are in
  [`docs/DATA_RELEASES.md`](../docs/DATA_RELEASES.md).
- **Readers.** Try the site with two or three people first, then the rest of the ten in the
  [reader test](../docs/READER_TEST_PROTOCOL.md). The same goes for one or two instructors.
- **Modelers.** Ask the groups whose estimates are quoted to check the entries about their own work.
  Journalists come after that.
- **The new Congress.** The six proposals above were picked without the owner. Any of them can be
  dropped before its pull request merges.
- **The first version.** The Streamlit app is about 26,000 lines, and about 100 test files read it. The
  site still takes some functions from `fiscal_model/ui/`, so they would have to move before the rest
  could go.
- **Outside figures.** 41 entries in `data_files/published_estimates/` wait for a check
  (`pending_check`) and stay off the site until then.
- **Smaller questions.**
  - Should a typed income threshold stay fixed in dollars, or rise with incomes as it does now?
  - Is Senate bill S. 4298 the right successor for the page on doubling the IRS's enforcement money?
  - Should comparisons without a published figure stay in the averages?
  - Should the Generations page get a payroll tax control whose money goes somewhere?

## Known gaps, smaller

Each is described where it was found, in [`lanes/`](lanes/) or in a comment beside the code.

- **Responses without a source.** Employer health insurance (0.20) and retirement contributions (0.30)
  in `tax_expenditures_core.py`, and the shares for work and avoidance in `payroll.py`.
- **Gains at death.** The yearly amount is well below what CBO's option implies. The owner decided in
  November 2026 to keep it.
- **Sales brought forward.** People sell before a tax on gains rises. The scores count the sales that
  are then missing and leave out the tax paid on them the year before, about $50 billion for the
  Millionaires Surtax Act.
- **Estates and trusts.** Surtaxes reach them, and the calculator reads the returns of people only.
- **Corporate credits.** One factor set from published estimates stands for them. A calculation from
  the limit in the law (section 38(c)) could replace it.
- **Spending.** CBO's own rates for how fast money is spent, account by account, have not been compared
  with the ones in `spending_outlays.py`.
- **Error ranges.** They are symmetric. CBO measures its errors by sign, by year and by size
  ([CBO's accuracy report](https://www.cbo.gov/publication/62933)).
- **Drugs and coverage.** A lower price does not raise the use of a drug, because no source for the size
  was found. The share for employer coverage when premium credits end comes from CBO's estimate of
  extending them, which is a different change.
- **Packages.** The calculator's total applies the overlaps that were measured and adds the rest. Not
  measured are those of ending the mortgage deduction, ending the SALT deduction and repealing the AMT.
- **Archived pages.** Seven of them repeat one yearly amount in all ten years.
- **Tax cuts.** No option check is a tax cut.
- **States.** The States page counts only people who itemized in 2022.
- **A gate that is loose.** The limit for amounts left out one at a time is 75%, far above the average.
  It could be tightened.

## Records

They are kept because code, tests and the changelog point at them. Nothing in them is current.

| Document | What it was |
|---|---|
| [`lanes/`](lanes/) | The plan and the outcome of each piece of work, one file each |
| [`memos/`](memos/) | One file for each question that needed research |
| [HISTORY.md](HISTORY.md) | The long record that used to sit in `CLAUDE.md` and the README |
| [LAUNCH_READINESS.md](LAUNCH_READINESS.md) | April 2026: a review before launch |
| [FEASIBILITY_CHECKLISTS.md](FEASIBILITY_CHECKLISTS.md), [MANUSCRIPT_95_PLUS.md](MANUSCRIPT_95_PLUS.md) | Spring 2026: what a citable research tool would take |
| [NEXT_STEPS.md](NEXT_STEPS.md) | April to September 2026: next steps and the scores by kind of check |
| [VALIDATION_EXPANSION.md](VALIDATION_EXPANSION.md), [MODELING_IMPROVEMENT.md](MODELING_IMPROVEMENT.md) | September 2026: building the option checks, and seven rounds of work on the methods |
| [HIGH_STAKES_ACCURACY.md](HIGH_STAKES_ACCURACY.md) | September 2026: the numbers people quote |
| [ROUTE_TO_8_5.md](ROUTE_TO_8_5.md), [ROUTE_TO_9.md](ROUTE_TO_9.md) | September and October 2026: two reviews and the work that followed |
| [PRIORITY5_AND_CHARTS.md](PRIORITY5_AND_CHARTS.md), [WORKBENCH_UX.md](WORKBENCH_UX.md) | November 2026: charts on the proposal pages, and the website |
| [BUDGET_ANATOMY.md](BUDGET_ANATOMY.md) | December 2026: the page on how the budget adds up |
