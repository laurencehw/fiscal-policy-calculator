# Roadmap

This is the one list of what comes next for the Fiscal Policy Calculator, last reviewed on January 2,
2027. The other documents in this folder are records of finished work. What has changed is in the
[changelog](../docs/CHANGELOG.md), today's accuracy figures are in the
[README](../README.md#how-close-the-estimates-come), and open pull requests are on GitHub.

## Next, in this order

Each item is one pull request. One that can move a score starts with a plan in [`lanes/`](lanes/) that
is committed before anything is computed. [CLAUDE.md](../CLAUDE.md) has the rules.

1. **The last two typed amounts.** Ending the minimum tax on large companies carries $18.1 billion for fiscal
   2026, and bringing the larger premium credits back $30.5 billion. Each was set so that ten years come to a
   published total ([plan](lanes/REVIEW_rehearsal_january.md)). The newest published score of the first is two
   thirds larger (Tax Foundation, July 2026), and Treasury guidance has eased that tax since 2022. Each page needs
   yearly amounts from a document, or a method on data.
2. **Ending the clean-energy credits that are left.** The three pages on these credits answer for the law before
   July 2025. What each credit still costs under today's law is on file, from the Treasury's list of December
   2026: $364 billion over fiscal 2026 to 2035. A live page needs a design first, with or without the plants that
   already run. Tax Foundation has a score of a smaller step on today's law to compare with (July 2026, Option 75).
3. **Responses without a source.** The ones for employer health insurance, retirement contributions and payroll
   taxes, as listed under the smaller gaps below.

## On a date

- **January 2027.** The tariff on upholstered furniture was due to rise to 30% on January 1 and the one on
  kitchen cabinets to 50%. The scores count that, and on that day I found no report of a new delay. A notice from
  Customs should confirm it. If the step was delayed after all, `data_files/trade/tariffs_in_force.csv` changes,
  and so do the five live tariff pages.
- **January 3, 2027.** The 119th Congress ends. The Bill tracker marks its open bills as expired by
  itself. Bills of the new Congress join the list one at a time, after someone has opened CBO's
  estimate for each.
- **January 15, 2027.** A court in Boston was asked to rule by this day on a Treasury rule that ends
  refunds of the child credit and the earned income credit for some immigrants, from tax year 2026. A
  second suit is in Washington. The four pages on these credits name the rule and leave it out. Once the
  courts have ruled, its effect on today's credits needs a plan of its own
  ([plan](lanes/REVIEW_who_can_claim.md)).
- **About March 2027.** The IRS posts its tables of returns for tax year 2024. Those of 2023 came in March
  2026. On that day the year goes into `IRS_TABLES_POSTED` in `fiscal_model/data/freshness.py`, and a check
  then says that the tables on file are out of date. The scores and the household file start from 2023, so
  moving them to 2024 needs a plan of its own.
- **Early in 2027.** CBO publishes its projections for 2027 to 2037. The steps are in
  [`docs/BASELINE_ROLLOVER.md`](../docs/BASELINE_ROLLOVER.md). The last rehearsal was on January 2. Run
  `scripts/rehearse_new_edition.py` again if a method changes before that day.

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
  tax rate), employer health insurance (0.20, on no page and in three comparisons) and retirement
  contributions (0.30, on no page) in `tax_expenditures_core.py`, and how strongly pay moves into untaxed benefits under a payroll tax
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
- **A limit on deductions.** From a limit of 22% on all itemized deductions the calculator raises a third
  less than CBO ($471 billion and $711 billion over fiscal 2027 to 2036), and from one of 28% a third more than
  Tax Foundation. How much people with the highest incomes deduct after 2023 is the first thing to look at
  ([plan](lanes/REVIEW_end_two_deductions.md), section 11). No table was found of how unequal gifts
  are inside a class of income, or of how many people have both large gifts and large gains. Both matter for
  the page on gifts ([plan](lanes/REVIEW_gift_limit.md)).
- **The ceiling on gifts in the older scores.** Nobody may deduct gifts of more than 60% of income. The page on
  gifts and the two option checks on all itemized deductions have that, and the pages on state and local taxes and on
  mortgage interest don't. With it the deduction for state and local taxes would cost 0.5% more in 2026 and 1.2%
  more in 2031 (the same plan).
- **Who spends the clean-energy credits.** The view with economic feedback counts them like benefits, of which 70
  cents on the dollar are spent. Companies get most of this money, and on the pages about taxes on companies
  the view uses 29 cents ([plan](lanes/REVIEW_clean_energy_credits.md), section 8).
- **The credits for homes.** For solar panels and the like the Treasury's list has $38 billion over fiscal 2027 to
  2034, and the Joint Committee's score of ending that credit $78 billion. No document found says why (the
  same plan).
- **How many people have a kind of income.** The household file has the IRS's amount of each kind in every
  class of income. But 12 million of its returns have a profit from the owner's own business, where the IRS
  counts 21 million, and 91 million have interest, where the IRS counts 55 million
  ([plan](lanes/REVIEW_income_mix.md), section 9).
- **Heavy families in the household file.** From $500,000 to $1 million the survey has 628 returns, and
  after the match they count for as much as 237 equal ones. One couple stands for 53,000. It drew a high
  state tax, so what that class itemizes for state and local taxes is 19% above the IRS's amount. The
  added records above it share out their draws, and the same could be tried here
  ([plan](lanes/REVIEW_income_mix.md), section 9).
- **The number of families.** The file has 174 million of them for 2023 and 179 million for 2026, people
  who file nothing included. The Treasury counts 189 million for 2025, and the Joint Committee 192 million for 2026.
- **Large families in the household file.** Those with three or more children get 17% more of the earned
  income credit of 2023 than the IRS paid them, those with two get 5% less and those with one 2% less. The
  rule on Social Security numbers explains a small part of the excess. Matching the IRS's returns by the
  number of children moved the child credit of 2021 away from what the IRS paid. That was before the file
  knew who has a number, so it can be tried again ([plan](lanes/REVIEW_workers_without_children.md)).
- **Who has a Social Security number.** The file works it out from other answers
  ([plan](lanes/REVIEW_who_can_claim.md)). The rule on the child's number saves $6 billion over nine tax
  years here, where the Joint Committee and CBO expected $12 billion over ten years, so too few children
  may be without one. Couples in which only one has a number are missing. In today's law of 2025 to 2028 the
  deductions for tips, overtime and older people lack the rule on numbers, and the pages that keep them
  after 2028 have it.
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
- **Children of 17 in the household file.** The file of 2023 has 3.8 million, and CBO counts 4.4 million.
  For later years those families get more weight.
- **The tax behind the credits' scores.** It has the standard deduction and none of the others. With all of
  today's law, as in "Who pays", the child credit of 2021 would cost 0.8% more in 2026 and the American
  Family Act 0.5% ([plan](lanes/REVIEW_families_in_credit_scores.md), section 7).
- **Investment income and the earned income credit.** The law pays no earned income credit to a family whose
  investment income is above a limit ([26 U.S.C. 32(i)](https://www.law.cornell.edu/uscode/text/26/32)). The
  household calculator leaves that out. It adds 0.1% to the larger credit for workers without children, and
  what it adds to today's has not been worked out (the same plan, section 8).
- **The same number of children in every year.** Two pages keep it: the archived one on the 2017 law's
  child credit, and the one on the Working Americans' Tax Cut Act, for each return. CBO projects 8% fewer
  children in 2035 than in 2026. With that the second would cost about 1% less.
- **Deductions of the 2025 law in the tax returns.** The returns behind a change of the income tax rates
  leave out what older people and people with tips, overtime or a new car deduct until 2028. CBO's income
  by bracket corrects the base for it. The part that the minimum tax takes back is still worked out
  without them.
- **Who claims tips and overtime.** Inside the Treasury's three bands of income everyone has the same chance
  and every claim the same size. The Tax Policy Center gives the highest fifth of families nearly twice the
  share of both deductions. The Census Bureau's monthly survey asks who usually gets overtime pay, tips or
  commissions, which could replace the assumption ([plan](lanes/REVIEW_temporary_deductions.md)).
- **The deduction for older people.** Keeping it costs 20% to 29% more here than in the estimates of CBO, the
  Tax Policy Center and Tax Foundation, and no reason was found (the same plan).
- **Today's deductions for tips, overtime and car loans.** For 2025 to 2028 `additional_deductions.py` still
  takes the Treasury's shares of claims as shares of dollars, and spreads them by income inside a band.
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
  ([plan](lanes/REVIEW_incomes_of_each_year.md), section 2).
- **Today's tax on the returns.** On the returns behind the pages on deductions, today's income tax before
  credits is 0.4% to 1.1% over CBO's projection in every year from 2023 to 2036. Why has not been worked
  out ([plan](lanes/REVIEW_incomes_of_each_year.md), section 9).
- **Estates and trusts.** Surtaxes reach them, and the calculator reads the returns of people only.
- **The American Family Act's page.** It is 9.2% over the Tax Policy Center, which also pays families
  without a Social Security number. A run for 2021 comes within 2% of what the IRS paid, so the
  families in the file don't explain it ([plan](lanes/REVIEW_children_on_returns.md)).
- **What the two largest itemized deductions cost.** The calculator is 19% under the Joint Committee for
  state and local taxes and 22% under it for mortgage interest, both for fiscal 2026 to 2030, and 24% under
  the Treasury for state and local taxes in 2031 to 2035. CBO projects 22.6 million returns that itemize in
  2030 and 28.0 million in 2035, and the calculator has 12.3 and 13.3 million. No document was found that
  says why ([plan](lanes/REVIEW_gift_rules.md)). It is not the method in general. With the 2017 law
  extended, and so a $10,000 cap in every year, an end to the deduction for mortgage interest raises $316
  billion here and $323 billion at Yale's Budget Lab. On today's law the published figures are higher, and
  the difference is in the years with the larger cap ([plan](lanes/REVIEW_end_two_deductions.md), section
  16).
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
