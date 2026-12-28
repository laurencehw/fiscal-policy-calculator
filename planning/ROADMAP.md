# Roadmap

This is the one list of what comes next for the Fiscal Policy Calculator, last reviewed on December 28,
2026. The other documents in this folder are records of finished work. What has changed is in the
[changelog](../docs/CHANGELOG.md), today's accuracy figures are in the
[README](../README.md#how-close-the-estimates-come), and open pull requests are on GitHub.

## Next, in this order

Each item is one pull request. One that can move a score starts with a plan in [`lanes/`](lanes/) that
is committed before anything is computed. [CLAUDE.md](../CLAUDE.md) has the rules.

1. **When the tax above the Social Security maximum arrives.** The first fiscal year takes nine months
   of a year's tax. Pay passes the maximum late in the calendar year, so that is more than twice what
   CBO has for the first year. On two of the three proposals it hides that the later years are 5% to 7%
   below CBO. Social Security's table of wages can say how much has arrived by the end of September. That
   will not explain all of it, because CBO's tax of 1% on all wages, which has no maximum, starts slowly
   too: its first year is 48% of its second, and the calculator's 73%
   ([plan](lanes/REVIEW_payroll_offset.md)).
2. **The carbon tax.** Both pages repeat one amount in all ten years, and its response was set by hand
   to give a round total. The amount should come from emissions data instead, and the clean-energy
   credits typed into `climate.py` need a source. Its comparison is the last one that runs on other
   years than its published figure (`tests/test_comparison_years.py`).
3. **Income above a threshold.** Returns are chosen by adjusted gross income, and the threshold is then
   taken from taxable income. That is worth 3% to 5% of a score up to $1 million, and 15% at $5
   million. A statutory bracket is also divided by the growth of the country's income where the growth
   of income per return is what counts, which puts it 9% too low by 2035. Surtaxes have that right. A
   base built from CBO's own income by bracket is in the code and switched off
   ([plan](lanes/BT5_bracket_income_base.md)). On average the option checks are about as far off on it
   (8.1%) as on today's base (7.8%). It brings one more point on every rate closer in each of CBO's
   volumes that it can price, and moves most rises for the upper brackets further away.
4. **The view with economic feedback.** The tax rate on extra output (25%), the interest rate (4%) and
   the size of the economy ($28 trillion) in `models/macro_adapter_frbus.py` have no source, and there
   is no long-run effect of borrowing and work together. CBO's estimate that each dollar borrowed takes
   33 cents of private investment is a start
   ([CBO, 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), p. 9).
5. **The older library engine.** Remove `EconomicModel`, `score_policy(dynamic=True)` and
   `policy_to_scenario`, which books a spending change as receipts. No page uses them.
6. **The 2017 law from households.** Its parts carry CBO's and CRS's amounts, so no comparison tests
   them. The household file could price them now that it has the right returns, itemizers and income in
   each class ([plan](lanes/REVIEW_household_file.md)). Two things are in the way. It has 61% of the
   pensions and 34% of the business income that CBO counts, with wages in their place, and the
   household calculator has no deduction for business income.
7. **Shorter documents.** `docs/VALIDATION.md` and `docs/METHODOLOGY.md` are each over 200 KB, because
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
- **The new Congress.** The six proposals that it may debate have pages: a surtax on high incomes, two
  halves of a tax cut paid for by another surtax, a monthly child credit, a larger standard deduction
  with that credit, an end to permanent bonus depreciation, and a 4% tax on stock buybacks. They were
  picked without the owner, who may want others.
- **The first version.** The Streamlit app is about 26,000 lines, and about 100 test files read it. The
  site still takes some functions from `fiscal_model/ui/`, so they would have to move before the rest
  could go.
- **Outside figures.** 46 entries in `data_files/published_estimates/` wait for a check
  (`pending_check`) and stay off the site until then.
- **Smaller questions.**
  - Should a typed income threshold stay fixed in dollars, or rise with incomes as it does now?
  - Is Senate bill S. 4298 the right successor for the page on doubling the IRS's enforcement money?
  - Should comparisons without a published figure stay in the averages?
  - Should the Generations page get a payroll tax control whose money goes somewhere?

## Known gaps, smaller

Each is described where it was found, in [`lanes/`](lanes/) or in a comment beside the code.

- **Responses without a source.** Employer health insurance (0.20) and retirement contributions (0.30)
  in `tax_expenditures_core.py`, and how strongly pay moves into untaxed benefits under a payroll tax
  (0.25 in `payroll.py`). That one is the same for everybody, while an income tax moves people below the
  top bracket much less (0.03).
- **Wages above the Social Security maximum.** Social Security's table leaves out self-employment. Before
  anything comes off, ending the maximum raises 8% less here in 2027 than in the actuaries' table, and
  15% less in 2036 ([plan](lanes/REVIEW_payroll_offset.md)).
- **"Who pays" for payroll taxes.** The tables take wages as 70% of income in every class. The household
  file has each person's own wages now.
- **Gains at death.** The yearly amount is well below what CBO's option implies. The owner decided in
  November 2026 to keep it.
- **The first money of a tax change.** For one step from a deduction to a cap, CBO's own yearly amounts
  start more slowly than the calculator's shares say: $98 billion in the first two years, where the
  shares give $115 billion ([plan](lanes/REVIEW_income_tax_timing.md), section 8).
- **The lasting response of capital gains.** It is 0.72 at a 22% rate, which the Congressional Research
  Service gives as the Treasury's. It gives 0.68 for the Joint Committee. The owner froze the choice in
  September 2026.
- **Older projections of gains and premiums.** Three option checks on capital gains and one on employer
  health coverage come from CBO's volumes of 2018, 2020 and 2022 and still run on 2024's amounts. CBO's
  projections of those two at the time are not on file ([plan](lanes/REVIEW_older_projections.md)).
- **Estates and trusts.** Surtaxes reach them, and the calculator reads the returns of people only.
- **Children in the Working Americans' Tax Cut Act.** Its page keeps the survey's number of children per
  return in every year. With CBO's falling number the cost would be about 1% lower.
- **Gifts on the SALT pages.** Their fitted deductions go past the law's limit of 60% of income on a few
  returns, above all at very high incomes. The household file stops there, and those pages do not yet.
- **The American Family Act's page.** It is 8.6% over the Tax Policy Center, and too little of today's
  credit in the file no longer explains that ([plan](lanes/REVIEW_household_file.md)).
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
