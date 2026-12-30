# Roadmap

This is the one list of what comes next for the Fiscal Policy Calculator, last reviewed on December 30,
2026. The other documents in this folder are records of finished work. What has changed is in the
[changelog](../docs/CHANGELOG.md), today's accuracy figures are in the
[README](../README.md#how-close-the-estimates-come), and open pull requests are on GitHub.

## Next, in this order

Each item is one pull request. One that can move a score starts with a plan in [`lanes/`](lanes/) that
is committed before anything is computed. [CLAUDE.md](../CLAUDE.md) has the rules.

1. **The household file on CBO's own incomes of each year.** "Who pays", Build's overlaps and the change in
   work raise each kind of income from the IRS's amount of 2023 by CBO's growth since that year. But CBO's
   amounts for 2023 were an estimate. It had $287 billion of interest and ordinary dividends, and the IRS
   counted $482 billion. The tax returns behind the scores now take CBO's own amounts for each year, and the
   file can take the same ones ([plan](lanes/REVIEW_incomes_of_each_year.md), sections 1 and 2). Its
   deductions also grow at one rate, where the returns have a rate for each class of income.
2. **One rate of growth in the credits' scores.** The scores of the child credit, of the credit for workers
   without children and of the credits in S. 4042 raise all incomes at one rate, CBO's wages per return, and
   leave the number of families without children at its level of 2023 (`credits_current_law.py`). "Who pays"
   has a rate for each kind of income and CBO's growing number of returns
   ([plan](lanes/REVIEW_incomes_of_each_year.md), section 7).
3. **The carbon tax.** Both pages repeat one amount in all ten years, and its response was set by hand to
   give a round total. The amount should come from emissions data instead, and the clean-energy credits
   typed into `climate.py` need a source. Its comparison is the last one that runs on other years than its
   published figure (`tests/test_comparison_years.py`). It comes third because the data have to be fetched
   from www.eia.gov first.

## On a date

- **January 1, 2027.** The tariff on upholstered furniture is set to rise to 30% and the one on kitchen
  cabinets to 50%. The scores already count that. If the President delays it again,
  `data_files/trade/tariffs_in_force.csv` changes, and so do the five live tariff pages.
- **January 3, 2027.** The 119th Congress ends. The Bill tracker marks its open bills as expired by
  itself. Bills of the new Congress join the list one at a time, after someone has opened CBO's
  estimate for each.
- **January 15, 2027.** A court in Boston was asked to rule by this day on a Treasury rule that ends
  refunds of the child credit and the earned income credit for some immigrants, from tax year 2026. A
  second suit is in Washington. The four pages on these credits name the rule and leave it out. Once the
  courts have ruled, its effect on today's credits needs a plan of its own
  ([plan](lanes/REVIEW_who_can_claim.md)).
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
- **Outside figures.** 51 entries in `data_files/published_estimates/` wait for a check
  (`pending_check`) and stay off the site until then.
- **Smaller questions.**
  - Should the lasting response of capital gains stay at 0.72 at a 22% tax rate? That is the Treasury's. The
    Joint Committee's is 0.68, and the eight studies that CRS compares run from 0.22 to 0.98
    ([sources](lanes/REVIEW_gains_response_source.md)). CBO has priced two more points on all gains in five
    volumes, with the Joint Committee's estimates. If nobody sells early they imply 0.66 to 0.72. The one of
    2018 says that nobody does, and it implies 0.71 ([plan](lanes/REVIEW_gains_on_cbo_path.md), sections 8
    and 9).
  - Should the extra response of the first year stay at 1.20? It is an assumption. CBO's four later figures
    for two more points are closer without it. In the two newest the yearly amount steps up by about 30% in
    the fourth year, and no document found says why. The Treasury's figure of 2024 for a rate of 39.6% above
    $1 million is closer with it (the same sections).
  - Should a typed income threshold stay fixed in dollars, or rise with incomes as it does now? Fixed at
    $400,000, the 39.6% page would read $649 billion where it reads $514 billion.
  - Is Senate bill S. 4298 the right successor for the page on doubling the IRS's enforcement money?
  - Should comparisons without a published figure stay in the averages?
  - Should the Generations page get a payroll tax control whose money goes somewhere?

## Known gaps, smaller

Each is described where it was found, in [`lanes/`](lanes/) or in a comment beside the code.

- **Responses without a source.** The extra response of capital gains in the first year (1.20 at a 22%
  tax rate), employer health insurance (0.20) and retirement contributions (0.30)
  in `tax_expenditures_core.py`, and how strongly pay moves into untaxed benefits under a payroll tax
  (0.25 in `payroll.py`). That one is the same for everybody, while an income tax moves people below the
  top bracket much less (0.03).
- **People in the top brackets.** For two more points on the two highest brackets the calculator is 26%
  above CBO's volume of December 2026 and within 1% of those of 2018 and 2020 for one point. CBO's
  figure keeps 65% of the amount before anyone responds, where the two older ones kept 78% and 79%. Its
  page on the option does not say what changed
  ([plan](lanes/REVIEW_income_above_threshold.md)).
- **What the 2017 law costs.** Worked out on tax returns, extending it comes to 15% less than CBO's
  estimate. CBO's own tables of the tax under both laws point to the smaller figure, and no document
  found so far explains the difference. The older law's minimum tax comes to $59 billion for 2026 where
  CBO projects $76 billion ([plan](lanes/REVIEW_law_of_2017_from_returns.md)).
- **The relief from the minimum tax.** The archived page prices it alone, and its comparison stays with
  that, although CBO counted it inside the whole law. The 2025 law's line is counted inside its law and
  comes out 2% over the Joint Committee. From CBO's projection of 2024 to the one of 2025 it grows by 12%
  on the tax returns, and the official estimates hardly moved
  ([plan](lanes/REVIEW_minimum_tax_inside_law.md)).
- **What the 2025 law does to tax rates and work.** CBO prints both for the whole law
  ([working paper 2026-06](https://www.cbo.gov/publication/62267), pp. 6 and 7). `law_of_2017.py` has
  that law's amounts too, and nothing compares the two yet.
- **How many people have a kind of income.** The household file has the IRS's amount of each kind in every
  class of income. But 12 million of its returns have a profit from the owner's own business, where the IRS
  counts 21 million, and 91 million have interest, where the IRS counts 55 million
  ([plan](lanes/REVIEW_income_mix.md), section 9).
- **Heavy families in the household file.** From $500,000 to $1 million the survey has 628 returns, and
  after the match they count for as much as 237 equal ones. One couple stands for 53,000. It drew a high
  state tax, so what that class itemizes for state and local taxes is 19% above the IRS's amount. The
  added records above it share out their draws, and the same could be tried here
  ([plan](lanes/REVIEW_income_mix.md), section 9).
- **The number of families.** The file has 174 million of them, people who file nothing included. The
  Treasury counts 189 million for 2025, and the Joint Committee 192 million for 2026.
- **Large families in the household file.** Those with three or more children get 17% more of the earned
  income credit of 2023 than the IRS paid them, those with two get 5% less and those with one 2% less. The
  rule on Social Security numbers explains a small part of the excess. Matching the IRS's returns by the
  number of children moved the child credit of 2021 away from what the IRS paid. That was before the file
  knew who has a number, so it can be tried again ([plan](lanes/REVIEW_workers_without_children.md)).
- **Who has a Social Security number.** The file works it out from other answers
  ([plan](lanes/REVIEW_who_can_claim.md)). The rule on the child's number saves $6 billion over nine tax
  years here, where the Joint Committee and CBO expected $12 billion over ten years, so too few children
  may be without one. Couples in which only one has a number are missing, and so is the rule on numbers for
  the deductions for tips, overtime and older people.
- **Who claims a credit.** The pages take everybody who qualifies to claim it. Two credits of 2021 come
  out 2% and 18% above what the IRS paid that way, and closer if only people who file a return claim.
  The IRS and the Census Bureau print
  [who claimed one of them](https://irs.gov/pub/irs-soi/24rpeitcunderclaimsty2021census.pdf)
  ([plan](lanes/REVIEW_workers_without_children.md)).
- **The 3.8% tax on investment income.** On the household file it comes to $56 billion for 2023. The IRS
  counted $39 billion, and CBO has $36 billion ([plan](lanes/REVIEW_income_mix.md), section 9). The tax
  leaves out the gain from selling a business that the owner works in, and the file cannot tell which gains
  those are.
- **The work of owners.** The view with economic feedback counts wages as pay for work, and not the part of
  a business profit that pays for the owner's own work. No source for that part is on file. CBO rests its
  own responses on earnings and does not say whether they include such profits (working paper 2026-06).
- **What the four temporary deductions save.** The scores of the pages on tips, overtime, car loans and
  older people take the tax saved by a deducted dollar from the calculator's own amounts for 2025 and the
  incomes of 2023 (`scripts/build_deduction_inputs.py`). "Who pays" has the law and the incomes of each
  year.
- **Children of 17 in the household file.** It has 3.8 million, and CBO counts 4.4 million. The credit
  pages give those families more weight and the file does not.
- **The same number of children in every year.** Two pages keep it: the archived one on the 2017 law's
  child credit, and the one on the Working Americans' Tax Cut Act, for each return. CBO projects 8% fewer
  children in 2035 than in 2026. With that the second would cost about 1% less.
- **Deductions of the 2025 law in the tax returns.** The returns behind a change of the income tax rates
  leave out what older people and people with tips, overtime or a new car deduct until 2028. CBO's income
  by bracket corrects the base for it. The part that the minimum tax takes back is still worked out
  without them.
- **Older people in two bills.** On the pages for S. 4083 and S. 4042, 21 million returns take the 2025
  law's deduction for people of 65 and over, $159 billion of it in 2025. Treasury counted 35 million
  claims worth $262 billion (`data_files/deductions/claims_ty2025.csv`). The number comes from the
  average standard deduction in each class of income, and why it is so low has not been worked out. With
  Treasury's amount the two pages would cost 0.5% and 0.2% less.
- **What CBO takes off a tax on high pay.** On the pay that CBO itself projects, its amounts for ending the
  Social Security maximum leave 59.5% of the new tax in the second year and 52.4% in the tenth. For a
  maximum at 90% of earnings they leave 62.6% and 51.1%. The calculator keeps 60% and 72% to 74%. Its
  first years are also twice as large as CBO's. Those two things are the gap for all three designs, and
  nothing found so far explains either ([plan](lanes/REVIEW_pay_above_maximum.md)).
- **How self-employed people's pay is spread.** Social Security prints how much they earn above the maximum,
  and no table by level was found. They are taken to be spread like wage earners. Ending the maximum does
  not depend on it, and the other two designs do.
- **Interest in the view with economic feedback.** For the 2017 law and the spending caps of 2023 the
  calculation makes interest about twice as large as CBO did, and nothing found so far explains it. For
  the 2025 law it is close ([plan](lanes/REVIEW_economic_feedback.md)).
- **Work on 38 pages.** The view with economic feedback counts a change in work only where the household
  file can run both laws, or where CBO has studied the whole law. The other pages say that they count
  none. CBO has published responses for some benefits as well (working paper 2026-06, table 3), and no
  page uses them yet.
- **Gains at death.** The yearly amount is well below what CBO's option implies. The owner decided in
  November 2026 to keep it.
- **The first money of a tax change.** For one step from a deduction to a cap, CBO's own yearly amounts
  start more slowly than the calculator's shares say: $98 billion in the first two years, where the
  shares give $116 billion ([plan](lanes/REVIEW_income_tax_timing.md), section 8).
- **The lasting response of capital gains.** It is 0.72 at a 22% rate, which the Congressional Research
  Service gives as the Treasury's. It gives 0.68 for the Joint Committee. The owner froze the choice in
  September 2026.
- **Older projections of premiums, and of gains in July 2021.** One option check on employer health coverage
  comes from an older volume of CBO's and still runs on 2024's amounts, because CBO's projection of premiums
  at the time is not on file ([plan](lanes/REVIEW_older_projections.md)). The Joint Committee's surtax of
  2021 rests on CBO's projection of that July, and no amount of gains was found for it. There gains move
  with all incomes ([plan](lanes/REVIEW_gains_on_cbo_path.md), section 2).
- **The income above a surtax's threshold.** CBO prints what the top 1% of returns have of all income, and
  the surtax pages start from that. It prints no table by level above it, so how the income of the top 1% is
  spread over $1 million, $2 million and $10 million comes from the IRS's classes of 2023
  ([plan](lanes/REVIEW_incomes_of_each_year.md), section 2). - **Today's tax on the returns.** On the
  returns behind the pages on deductions, today's income tax before credits is 0.6% to 1.1% over CBO's
  projection in every year from 2023 to 2036. Why has not been worked out
  ([plan](lanes/REVIEW_incomes_of_each_year.md), section 9).
- **Estates and trusts.** Surtaxes reach them, and the calculator reads the returns of people only.
- **Gifts on the SALT pages.** Their fitted deductions go past the law's limit of 60% of income on a few
  returns, above all at very high incomes. The household file stops there, and those pages do not yet.
- **The American Family Act's page.** It is 8.9% over the Tax Policy Center, which also pays families
  without a Social Security number. The same steps come within 2% of what the IRS paid in 2021, so the
  families in the file don't explain it ([plan](lanes/REVIEW_children_on_returns.md)).
- **What the two largest itemized deductions cost.** The calculator is 21% under the Joint Committee for
  state and local taxes and 23% under it for mortgage interest, both for fiscal 2026 to 2030, and 23% under
  the Treasury for state and local taxes in 2031 to 2035. CBO projects 22.6 million returns that itemize in
  2030 and 28.0 million in 2035, and the calculator has 12.3 and 13.3 million. No document was found that
  says why ([plan](lanes/REVIEW_gift_rules.md)). It is not the method in general. With the 2017 law
  extended, and so a $10,000 cap in every year, an end to the deduction for mortgage interest raises $316
  billion here and $323 billion at Yale's Budget Lab. On today's law the published figures are higher, and
  the difference is in the years with the larger cap ([plan](lanes/REVIEW_end_two_deductions.md), section
  16).
- **A limit on what itemized deductions are worth.** The calculator has $408 billion for CBO's limit of
  22%, and CBO has $711 billion. The people such a limit reaches have the highest incomes. How much they
  deduct after 2023 is the first thing to look at ([plan](lanes/REVIEW_end_two_deductions.md), section 11).
- **The limit on what a gift is worth.** The page on a 28% limit repeats an amount that was set from a
  figure nobody has traced. The tax returns behind the pages on state and local taxes know gifts now, so
  the limit can be worked out on them. The household file gives about half of the page's amount.
- **Corporate credits.** One factor set from published estimates stands for them. A calculation from
  the limit in the law (section 38(c)) could replace it.
- **Spending.** CBO's own rates for how fast money is spent, account by account, have not been compared
  with the ones in `spending_outlays.py`.
- **Error ranges.** They are symmetric. CBO measures its errors by sign, by year and by size
  ([CBO's accuracy report](https://www.cbo.gov/publication/62933)).
- **Drugs and coverage.** A lower price does not raise the use of a drug, because no source for the size
  was found. The share for employer coverage when premium credits end comes from CBO's estimate of
  extending them, which is a different change.
- **Packages.** The calculator's total applies the overlaps that were measured and adds the rest. The
  one of repealing the AMT with other changes to the income tax is not measured.
- **Archived pages.** Five of them repeat one yearly amount in all ten years.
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
| [VALIDATION_RECORD.md](VALIDATION_RECORD.md), [VALIDATION_NOTES.md](../docs/VALIDATION_NOTES.md) | How the comparisons with published estimates got where they are, step by step, and an earlier analysis of the largest gaps |
| [METHODOLOGY_RECORD.md](METHODOLOGY_RECORD.md) | The older chapters of the document on methods: what each method replaced, what was tried, and what each step did to the scores |
| [LAUNCH_READINESS.md](LAUNCH_READINESS.md) | April 2026: a review before launch |
| [FEASIBILITY_CHECKLISTS.md](FEASIBILITY_CHECKLISTS.md), [MANUSCRIPT_95_PLUS.md](MANUSCRIPT_95_PLUS.md) | Spring 2026: what a citable research tool would take |
| [NEXT_STEPS.md](NEXT_STEPS.md) | April to September 2026: next steps and the scores by kind of check |
| [VALIDATION_EXPANSION.md](VALIDATION_EXPANSION.md), [MODELING_IMPROVEMENT.md](MODELING_IMPROVEMENT.md) | September 2026: building the option checks, and seven rounds of work on the methods |
| [HIGH_STAKES_ACCURACY.md](HIGH_STAKES_ACCURACY.md) | September 2026: the numbers people quote |
| [ROUTE_TO_8_5.md](ROUTE_TO_8_5.md), [ROUTE_TO_9.md](ROUTE_TO_9.md) | September and October 2026: two reviews and the work that followed |
| [PRIORITY5_AND_CHARTS.md](PRIORITY5_AND_CHARTS.md), [WORKBENCH_UX.md](WORKBENCH_UX.md) | November 2026: charts on the proposal pages, and the website |
| [BUDGET_ANATOMY.md](BUDGET_ANATOMY.md) | December 2026: the page on how the budget adds up |
